"""AWS Lambda entrypoint for asynchronous audio transcription & Bedrock extraction."""

from __future__ import annotations

import logging
from typing import Any, Dict

from app.config import get_settings
from app.models.recipe import SupportedLanguage
from app.services.pipeline import RecipePipeline

settings = get_settings()
logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
logger = logging.getLogger(__name__)


def lambda_handler(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """Handle async invocation from API Lambda or S3 event notifications."""
    logger.info("Worker Lambda invoked with event keys=%s", list(event.keys()))
    pipeline = RecipePipeline(settings=settings)

    # Direct async Lambda invocation from POST /recipes/process
    if "recipe_id" in event and "s3_key" in event:
        language = SupportedLanguage(event.get("language", SupportedLanguage.HINDI.value))
        pipeline.run(
            recipe_id=event["recipe_id"],
            owner_id=event.get("owner_id", "family-kitchen"),
            s3_key=event["s3_key"],
            language=language,
        )
        return {"status": "processed", "recipe_id": event["recipe_id"]}

    # Optional S3 ObjectCreated event fallback
    records = event.get("Records", [])
    processed_ids = []
    for record in records:
        s3_info = record.get("s3", {})
        key = s3_info.get("object", {}).get("key", "")
        if not key:
            continue
        # Key format: uploads/<owner_id>/<recipe_id>.<ext>
        parts = key.split("/")
        if len(parts) >= 3:
            owner_id = parts[-2]
            filename = parts[-1]
            recipe_id = filename.rsplit(".", 1)[0]
            existing = pipeline.db.get_recipe(recipe_id)
            lang = existing.source_language if existing else SupportedLanguage.HINDI
            pipeline.run(recipe_id=recipe_id, owner_id=owner_id, s3_key=key, language=lang)
            processed_ids.append(recipe_id)

    return {"status": "processed", "recipe_ids": processed_ids}
