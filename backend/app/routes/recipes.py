"""Recipe processing trigger and CRUD routes."""

from __future__ import annotations

import json
import logging
from typing import List, Optional

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query, status

from app.config import Settings, get_settings
from app.dependencies import get_db_service, get_pipeline, get_s3_service
from app.models.recipe import (
    DEFAULT_OWNER_ID,
    ApiError,
    ApiResponse,
    ProcessingStatus,
    ProcessingStatusResponse,
    ProcessRecipeRequest,
    RecipeRecord,
    RecipeUpdateRequest,
    normalize_owner_id,
)
from app.services.dynamodb_service import DatabaseError, DynamoDBService
from app.services.pipeline import RecipePipeline
from app.services.s3_service import S3Service, S3StorageError
from app.utils.validation import compute_andaz_meter

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/recipes", tags=["Recipes"])


def _invoke_async_worker(
    settings: Settings,
    payload: ProcessRecipeRequest,
    background_tasks: BackgroundTasks,
    pipeline: RecipePipeline,
) -> None:
    """Enqueue async processing via SQS (Terraform), Worker Lambda (SAM), or BackgroundTasks (local)."""
    if settings.sqs_queue_url:
        sqs_client = boto3.client("sqs", region_name=settings.aws_region)
        try:
            sqs_client.send_message(
                QueueUrl=settings.sqs_queue_url,
                MessageBody=json.dumps(payload.model_dump(mode="json")),
            )
            return
        except (ClientError, BotoCoreError) as exc:
            logger.exception("Failed enqueuing recipe_id=%s to SQS queue", payload.recipe_id)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=ApiError(
                    code="QUEUE_DISPATCH_FAILED",
                    message="Could not enqueue recipe processing job.",
                ).model_dump(),
            ) from exc

    if settings.worker_function_name:
        lambda_client = boto3.client("lambda", region_name=settings.aws_region)
        try:
            lambda_client.invoke(
                FunctionName=settings.worker_function_name,
                InvocationType="Event",
                Payload=json.dumps(payload.model_dump(mode="json")).encode("utf-8"),
            )
            return
        except (ClientError, BotoCoreError) as exc:
            logger.exception("Failed invoking Worker Lambda function=%s", settings.worker_function_name)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=ApiError(
                    code="WORKER_DISPATCH_FAILED",
                    message="Could not schedule recipe processing job.",
                ).model_dump(),
            ) from exc

    background_tasks.add_task(
        pipeline.run,
        recipe_id=payload.recipe_id,
        owner_id=payload.owner_id,
        s3_key=payload.s3_key,
        language=payload.language,
    )


@router.post(
    "/process",
    response_model=ApiResponse[ProcessingStatusResponse],
    status_code=status.HTTP_202_ACCEPTED,
)
def process_recipe(
    payload: ProcessRecipeRequest,
    background_tasks: BackgroundTasks,
    settings: Settings = Depends(get_settings),
    db_service: DynamoDBService = Depends(get_db_service),
    s3_service: S3Service = Depends(get_s3_service),
    pipeline: RecipePipeline = Depends(get_pipeline),
) -> ApiResponse[ProcessingStatusResponse]:
    """Mark audio as uploaded and dispatch asynchronous transcription & Bedrock extraction."""
    try:
        record = db_service.get_recipe(payload.recipe_id)
    except DatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=ApiError(code=exc.code, message=exc.message).model_dump(),
        ) from exc

    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ApiError(code="RECIPE_NOT_FOUND", message="Recipe upload record not found.").model_dump(),
        )

    if record.owner_id != payload.owner_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ApiError(code="FORBIDDEN", message="You do not have permission to process this recipe.").model_dump(),
        )

    if record.s3_key and record.s3_key != payload.s3_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ApiError(code="S3_KEY_MISMATCH", message="Provided audio key does not match upload record.").model_dump(),
        )

    # Idempotency: if already processing or complete, return current status without duplicating work
    if record.status in {
        ProcessingStatus.UPLOADED,
        ProcessingStatus.TRANSCRIBING,
        ProcessingStatus.TRANSCRIBED,
        ProcessingStatus.UNDERSTANDING,
        ProcessingStatus.READY,
    }:
        return ApiResponse(
            success=True,
            data=ProcessingStatusResponse(
                recipe_id=record.recipe_id,
                status=record.status,
                source_language=record.source_language,
                title=record.title,
                error_message=record.error_message,
                error_code=record.error_code,
                created_at=record.created_at,
                updated_at=record.updated_at,
            ),
            message="Recipe processing already started.",
        )

    try:
        s3_service.verify_uploaded_audio(payload.s3_key)
    except S3StorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ApiError(code=exc.code, message=exc.message).model_dump(),
        ) from exc

    updated = db_service.transition_status(
        recipe_id=payload.recipe_id,
        owner_id=payload.owner_id,
        to_status=ProcessingStatus.UPLOADED,
        expected_statuses=[ProcessingStatus.UPLOADING, ProcessingStatus.FAILED],
        extra_fields={
            "source_language": payload.language.value,
            "error_message": None,
            "error_code": None,
        },
    )

    active_record = updated or record
    if updated is not None:
        _invoke_async_worker(settings=settings, payload=payload, background_tasks=background_tasks, pipeline=pipeline)

    return ApiResponse(
        success=True,
        data=ProcessingStatusResponse(
            recipe_id=active_record.recipe_id,
            status=active_record.status,
            source_language=active_record.source_language,
            title=active_record.title,
            error_message=active_record.error_message,
            error_code=active_record.error_code,
            created_at=active_record.created_at,
            updated_at=active_record.updated_at,
        ),
        message="Recipe processing queued.",
    )


@router.get("", response_model=ApiResponse[List[RecipeRecord]])
def list_recipes(
    owner_id: Optional[str] = Query(default=None),
    x_user_id: Optional[str] = Header(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    db_service: DynamoDBService = Depends(get_db_service),
) -> ApiResponse[List[RecipeRecord]]:
    """List saved recipes for the active kitchen owner ordered newest first."""
    try:
        resolved_owner = normalize_owner_id(owner_id or x_user_id or DEFAULT_OWNER_ID)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ApiError(code="INVALID_OWNER_ID", message=str(exc)).model_dump(),
        ) from exc

    try:
        items = db_service.list_recipes(owner_id=resolved_owner, limit=limit)
    except DatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=ApiError(code=exc.code, message=exc.message).model_dump(),
        ) from exc

    return ApiResponse(success=True, data=items)


@router.get("/{recipe_id}", response_model=ApiResponse[RecipeRecord])
def get_recipe(
    recipe_id: str,
    db_service: DynamoDBService = Depends(get_db_service),
) -> ApiResponse[RecipeRecord]:
    """Retrieve full structured recipe details by ID."""
    try:
        record = db_service.get_recipe(recipe_id)
    except DatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=ApiError(code=exc.code, message=exc.message).model_dump(),
        ) from exc

    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ApiError(code="RECIPE_NOT_FOUND", message="Recipe not found.").model_dump(),
        )

    return ApiResponse(success=True, data=record)


@router.put("/{recipe_id}", response_model=ApiResponse[RecipeRecord])
def update_recipe(
    recipe_id: str,
    payload: RecipeUpdateRequest,
    db_service: DynamoDBService = Depends(get_db_service),
) -> ApiResponse[RecipeRecord]:
    """Update editable recipe details and automatically recalculate Andaz Meter."""
    try:
        existing = db_service.get_recipe(recipe_id)
    except DatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=ApiError(code=exc.code, message=exc.message).model_dump(),
        ) from exc

    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ApiError(code="RECIPE_NOT_FOUND", message="Recipe not found.").model_dump(),
        )

    updates = payload.model_dump(exclude_unset=True, mode="json")
    if not updates:
        return ApiResponse(success=True, data=existing, message="No changes supplied.")

    # Recalculate Andaz Meter whenever ingredients are updated
    if payload.ingredients is not None:
        andaz = compute_andaz_meter(payload.ingredients)
        updates["andaz_meter"] = andaz.model_dump(mode="json")
        if payload.review_required is None:
            updates["review_required"] = andaz.needs_confirmation_count > 0

    try:
        updated = db_service.save_recipe_fields(
            recipe_id=recipe_id,
            owner_id=existing.owner_id,
            fields=updates,
        )
    except DatabaseError as exc:
        status_code = status.HTTP_404_NOT_FOUND if exc.code == "RECIPE_NOT_FOUND" else status.HTTP_503_SERVICE_UNAVAILABLE
        raise HTTPException(
            status_code=status_code,
            detail=ApiError(code=exc.code, message=exc.message).model_dump(),
        ) from exc

    return ApiResponse(success=True, data=updated, message="Recipe saved.")


@router.delete("/{recipe_id}", response_model=ApiResponse[dict])
def delete_recipe(
    recipe_id: str,
    db_service: DynamoDBService = Depends(get_db_service),
    s3_service: S3Service = Depends(get_s3_service),
) -> ApiResponse[dict]:
    """Delete a recipe from DynamoDB and clean up associated S3 audio/transcript objects."""
    try:
        existing = db_service.get_recipe(recipe_id)
    except DatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=ApiError(code=exc.code, message=exc.message).model_dump(),
        ) from exc

    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ApiError(code="RECIPE_NOT_FOUND", message="Recipe not found.").model_dump(),
        )

    try:
        deleted = db_service.delete_recipe(recipe_id=recipe_id, owner_id=existing.owner_id)
    except DatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=ApiError(code=exc.code, message=exc.message).model_dump(),
        ) from exc

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ApiError(code="RECIPE_NOT_FOUND", message="Recipe not found.").model_dump(),
        )

    s3_service.delete_object_if_exists(existing.s3_key)
    s3_service.delete_object_if_exists(s3_service.build_transcript_key(recipe_id))

    return ApiResponse(
        success=True,
        data={"recipe_id": recipe_id, "deleted": True},
        message="Recipe deleted.",
    )
