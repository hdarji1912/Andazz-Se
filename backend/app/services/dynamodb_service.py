"""Amazon DynamoDB persistence layer using Query + GSIs (no full-table Scans)."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import BotoCoreError, ClientError, NoCredentialsError

from app.config import Settings, get_settings
from app.models.recipe import (
    ProcessingStatus,
    RecipeRecord,
    utc_now_iso,
)

logger = logging.getLogger(__name__)

RECIPE_ID_INDEX = "RecipeIdIndex"
OWNER_CREATED_AT_INDEX = "OwnerCreatedAtIndex"


class DatabaseError(RuntimeError):
    """Domain error raised for DynamoDB persistence operations."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class DynamoDBService:
    """Single-table DynamoDB repository for Andaaz Se recipes."""

    def __init__(self, settings: Optional[Settings] = None, table: Any = None):
        self.settings = settings or get_settings()
        if table is not None:
            self.table = table
        else:
            kwargs: Dict[str, Any] = {"region_name": self.settings.aws_region}
            if self.settings.dynamodb_endpoint_url:
                kwargs["endpoint_url"] = self.settings.dynamodb_endpoint_url
            resource = boto3.resource("dynamodb", **kwargs)
            self.table = resource.Table(self.settings.dynamodb_table_name)

    @staticmethod
    def pk_for_owner(owner_id: str) -> str:
        return f"USER#{owner_id}"

    @staticmethod
    def sk_for_recipe(recipe_id: str) -> str:
        return f"RECIPE#{recipe_id}"

    @classmethod
    def _record_to_item(cls, record: RecipeRecord) -> Dict[str, Any]:
        data = record.model_dump(mode="json")
        data["PK"] = cls.pk_for_owner(record.owner_id)
        data["SK"] = cls.sk_for_recipe(record.recipe_id)
        return data

    @staticmethod
    def _item_to_record(item: Dict[str, Any]) -> RecipeRecord:
        cleaned = {k: v for k, v in item.items() if k not in {"PK", "SK"}}
        return RecipeRecord.model_validate(cleaned)

    def create_recipe(self, record: RecipeRecord) -> RecipeRecord:
        """Insert a new recipe record atomically if it does not already exist."""
        item = self._record_to_item(record)
        try:
            self.table.put_item(
                Item=item,
                ConditionExpression="attribute_not_exists(PK) AND attribute_not_exists(SK)",
            )
            return record
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code == "ConditionalCheckFailedException":
                raise DatabaseError("RECIPE_ALREADY_EXISTS", "A recipe with this ID already exists.") from exc
            if code in {"UnrecognizedClientException", "InvalidClientTokenId", "ExpiredTokenException", "AccessDeniedException"}:
                logger.warning("AWS credentials/permissions error during create_recipe: %s", code)
                raise DatabaseError(
                    "AWS_CREDENTIALS_ERROR",
                    "AWS credentials or DynamoDB access are not configured. Set valid AWS credentials in backend/.env or configure a local DynamoDB endpoint.",
                ) from exc
            logger.exception("DynamoDB create_recipe failed recipe_id=%s", record.recipe_id)
            raise DatabaseError("DB_WRITE_FAILED", "Could not save recipe record.") from exc
        except (NoCredentialsError, BotoCoreError) as exc:
            logger.exception("DynamoDB unavailable during create_recipe")
            raise DatabaseError(
                "DB_UNAVAILABLE",
                "Database service is unavailable. Verify AWS credentials and DynamoDB configuration.",
            ) from exc

    def get_recipe(self, recipe_id: str) -> Optional[RecipeRecord]:
        """Fetch a single recipe by recipe_id via GSI1 (RecipeIdIndex)."""
        try:
            response = self.table.query(
                IndexName=RECIPE_ID_INDEX,
                KeyConditionExpression=Key("recipe_id").eq(recipe_id),
                Limit=1,
            )
            items = response.get("Items", [])
            if not items:
                return None
            return self._item_to_record(items[0])
        except (ClientError, BotoCoreError) as exc:
            logger.exception("DynamoDB get_recipe failed recipe_id=%s", recipe_id)
            raise DatabaseError("DB_READ_FAILED", "Could not retrieve recipe.") from exc

    def list_recipes(self, owner_id: str, limit: int = 50) -> List[RecipeRecord]:
        """List recipes for a given owner ordered newest-first via GSI2 (OwnerCreatedAtIndex)."""
        try:
            response = self.table.query(
                IndexName=OWNER_CREATED_AT_INDEX,
                KeyConditionExpression=Key("PK").eq(self.pk_for_owner(owner_id)),
                ScanIndexForward=False,
                Limit=limit,
            )
            return [self._item_to_record(item) for item in response.get("Items", [])]
        except (ClientError, BotoCoreError) as exc:
            logger.exception("DynamoDB list_recipes failed owner_id=%s", owner_id)
            raise DatabaseError("DB_LIST_FAILED", "Could not list saved recipes.") from exc

    def transition_status(
        self,
        recipe_id: str,
        owner_id: str,
        to_status: ProcessingStatus,
        expected_statuses: Optional[List[ProcessingStatus]] = None,
        extra_fields: Optional[Dict[str, Any]] = None,
    ) -> Optional[RecipeRecord]:
        """Atomically transition processing status with optional conditional guard."""
        updates: Dict[str, Any] = {
            "status": to_status.value,
            "updated_at": utc_now_iso(),
        }
        if extra_fields:
            updates.update(extra_fields)

        expr_names: Dict[str, str] = {}
        expr_values: Dict[str, Any] = {}
        set_clauses: List[str] = []

        for idx, (key, value) in enumerate(updates.items()):
            name_token = f"#upd_k{idx}"
            val_token = f":upd_v{idx}"
            expr_names[name_token] = key
            expr_values[val_token] = value
            set_clauses.append(f"{name_token} = {val_token}")

        kwargs: Dict[str, Any] = {
            "Key": {"PK": self.pk_for_owner(owner_id), "SK": self.sk_for_recipe(recipe_id)},
            "UpdateExpression": "SET " + ", ".join(set_clauses),
            "ExpressionAttributeNames": expr_names,
            "ExpressionAttributeValues": expr_values,
            "ReturnValues": "ALL_NEW",
        }

        if expected_statuses:
            expr_names["#cond_status"] = "status"
            cond_tokens = []
            for idx, st in enumerate(expected_statuses):
                tok = f":cond_s{idx}"
                expr_values[tok] = st.value
                cond_tokens.append(tok)
            kwargs["ConditionExpression"] = f"#cond_status IN ({', '.join(cond_tokens)})"

        try:
            response = self.table.update_item(**kwargs)
            return self._item_to_record(response["Attributes"])
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code == "ConditionalCheckFailedException":
                return None
            logger.exception("DynamoDB transition_status failed recipe_id=%s", recipe_id)
            raise DatabaseError("DB_UPDATE_FAILED", "Could not update processing status.") from exc
        except BotoCoreError as exc:
            logger.exception("DynamoDB unavailable during transition_status")
            raise DatabaseError("DB_UNAVAILABLE", "Database service is temporarily unavailable.") from exc

    def save_recipe_fields(self, recipe_id: str, owner_id: str, fields: Dict[str, Any]) -> RecipeRecord:
        """Update arbitrary editable recipe fields on an existing record."""
        updates = dict(fields)
        updates["updated_at"] = utc_now_iso()

        expr_names: Dict[str, str] = {}
        expr_values: Dict[str, Any] = {}
        set_clauses: List[str] = []

        for idx, (key, value) in enumerate(updates.items()):
            name_token = f"#f{idx}"
            val_token = f":val{idx}"
            expr_names[name_token] = key
            expr_values[val_token] = value
            set_clauses.append(f"{name_token} = {val_token}")

        try:
            response = self.table.update_item(
                Key={"PK": self.pk_for_owner(owner_id), "SK": self.sk_for_recipe(recipe_id)},
                UpdateExpression="SET " + ", ".join(set_clauses),
                ConditionExpression="attribute_exists(PK) AND attribute_exists(SK)",
                ExpressionAttributeNames=expr_names,
                ExpressionAttributeValues=expr_values,
                ReturnValues="ALL_NEW",
            )
            return self._item_to_record(response["Attributes"])
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code == "ConditionalCheckFailedException":
                raise DatabaseError("RECIPE_NOT_FOUND", "Recipe not found.") from exc
            logger.exception("DynamoDB save_recipe_fields failed recipe_id=%s", recipe_id)
            raise DatabaseError("DB_UPDATE_FAILED", "Could not update recipe.") from exc
        except BotoCoreError as exc:
            logger.exception("DynamoDB unavailable during save_recipe_fields")
            raise DatabaseError("DB_UNAVAILABLE", "Database service is temporarily unavailable.") from exc

    def delete_recipe(self, recipe_id: str, owner_id: str) -> bool:
        """Delete a recipe item by primary key."""
        try:
            self.table.delete_item(
                Key={"PK": self.pk_for_owner(owner_id), "SK": self.sk_for_recipe(recipe_id)},
                ConditionExpression="attribute_exists(PK) AND attribute_exists(SK)",
            )
            return True
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code == "ConditionalCheckFailedException":
                return False
            logger.exception("DynamoDB delete_recipe failed recipe_id=%s", recipe_id)
            raise DatabaseError("DB_DELETE_FAILED", "Could not delete recipe.") from exc
        except BotoCoreError as exc:
            logger.exception("DynamoDB unavailable during delete_recipe")
            raise DatabaseError("DB_UNAVAILABLE", "Database service is temporarily unavailable.") from exc
