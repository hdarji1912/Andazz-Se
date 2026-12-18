"""AWS Lambda entrypoint for asynchronous SQS, S3, or direct recipe processing."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List

from app.config import get_settings
from app.models.recipe import SupportedLanguage
from app.services.pipeline import RecipePipeline

settings = get_settings()
logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
logger = logging.getLogger(__name__)


def _process_payload(pipeline: RecipePipeline, payload: Dict[str, Any]) -> str:
    recipe_id = payload["recipe_id"]
    language = SupportedLanguage(payload.get("language", SupportedLanguage.HINDI.value))
    pipeline.run(
        recipe_id=recipe_id,
        owner_id=payload.get("owner_id", "family-kitchen"),
        s3_key=payload["s3_key"],
        language=language,
    )
    return recipe_id


def lambda_handler(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """Handle SQS batch messages, direct Lambda invocations, or S3 ObjectCreated events."""
    logger.info("Worker Lambda invoked with event keys=%s", list(event.keys()))
    pipeline = RecipePipeline(settings=settings)

    # 1. Direct async Lambda invocation
    if "recipe_id" in event and "s3_key" in event:
        recipe_id = _process_payload(pipeline, event)
        return {"status": "processed", "recipe_id": recipe_id}

    # 2. SQS Event Source Mapping or S3 Records
    records = event.get("Records", [])
    processed_ids: List[str] = []
    batch_item_failures: List[Dict[str, str]] = []
    has_sqs_records = False

    for record in records:
        event_source = record.get("eventSource", "")
        if event_source == "aws:sqs":
            has_sqs_records = True
            message_id = record.get("messageId", "")
            try:
                body = json.loads(record.get("body", "{}"))
                if "recipe_id" in body and "s3_key" in body:
                    processed_ids.append(_process_payload(pipeline, body))
                else:
                    logger.error("Malformed SQS body missing recipe_id/s3_key messageId=%s", message_id)
            except Exception:  # noqa: BLE001
                logger.exception("Unhandled SQS worker failure messageId=%s", message_id)
                if message_id:
                    batch_item_failures.append({"itemIdentifier": message_id})
            continue

        # Fallback: direct S3 ObjectCreated notification
        s3_info = record.get("s3", {})
        key = s3_info.get("object", {}).get("key", "")
        if not key:
            continue
        parts = key.split("/")
        if len(parts) >= 3:
            owner_id = parts[-2]
            filename = parts[-1]
            recipe_id = filename.rsplit(".", 1)[0]
            existing = pipeline.db.get_recipe(recipe_id)
            lang = existing.source_language if existing else SupportedLanguage.HINDI
            pipeline.run(recipe_id=recipe_id, owner_id=owner_id, s3_key=key, language=lang)
            processed_ids.append(recipe_id)

    if has_sqs_records:
        return {"batchItemFailures": batch_item_failures}

    return {"status": "processed", "recipe_ids": processed_ids}
