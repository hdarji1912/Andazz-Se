"""Asynchronous recipe processing pipeline: S3 -> Transcribe -> Strands Agent -> DynamoDB."""

from __future__ import annotations

import logging
from typing import Optional

from app.agents.recipe_agent import RecipeAgentError, RecipeAgentService
from app.config import Settings, get_settings
from app.models.recipe import ProcessingStatus, SupportedLanguage
from app.services.dynamodb_service import DatabaseError, DynamoDBService
from app.services.s3_service import S3Service, S3StorageError
from app.services.transcribe_service import TranscribeService, TranscribeServiceError

logger = logging.getLogger(__name__)


class RecipePipeline:
    """Executes the end-to-end async recipe extraction workflow with strict state tracking."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        s3_service: Optional[S3Service] = None,
        transcribe_service: Optional[TranscribeService] = None,
        db_service: Optional[DynamoDBService] = None,
        agent_service: Optional[RecipeAgentService] = None,
    ):
        self.settings = settings or get_settings()
        self.s3 = s3_service or S3Service(settings=self.settings)
        self.transcribe = transcribe_service or TranscribeService(settings=self.settings, s3_service=self.s3)
        self.db = db_service or DynamoDBService(settings=self.settings)
        self.agent = agent_service or RecipeAgentService(settings=self.settings)

    def run(
        self,
        recipe_id: str,
        owner_id: str,
        s3_key: str,
        language: SupportedLanguage,
    ) -> None:
        """Process a single uploaded audio recording safely with idempotent state transitions."""
        record = self.db.get_recipe(recipe_id)
        if record is None:
            logger.error("Pipeline aborted: recipe_id=%s not found in DynamoDB", recipe_id)
            return

        # Prevent duplicate processing if another worker already started or finished
        if record.status in {
            ProcessingStatus.TRANSCRIBING,
            ProcessingStatus.TRANSCRIBED,
            ProcessingStatus.UNDERSTANDING,
            ProcessingStatus.READY,
        }:
            logger.info("Skipping duplicate processing for recipe_id=%s status=%s", recipe_id, record.status.value)
            return

        media_format = record.media_format or s3_key.rsplit(".", 1)[-1].lower()

        try:
            # 1. Verify S3 audio exists and transition -> TRANSCRIBING
            self.s3.verify_uploaded_audio(s3_key)
            transitioned = self.db.transition_status(
                recipe_id=recipe_id,
                owner_id=owner_id,
                to_status=ProcessingStatus.TRANSCRIBING,
                expected_statuses=[ProcessingStatus.UPLOADING, ProcessingStatus.UPLOADED, ProcessingStatus.FAILED],
                extra_fields={"error_message": None, "error_code": None},
            )
            if transitioned is None:
                logger.info("Conditional transition skipped for recipe_id=%s (concurrent worker).", recipe_id)
                return

            # 2. Amazon Transcribe
            job_name = self.transcribe.start_job(
                recipe_id=recipe_id,
                s3_key=s3_key,
                media_format=media_format,
                language=language,
            )
            transcript = self.transcribe.wait_for_transcript(job_name=job_name, recipe_id=recipe_id)

            # 3. Save verbatim transcript -> TRANSCRIBED
            self.db.transition_status(
                recipe_id=recipe_id,
                owner_id=owner_id,
                to_status=ProcessingStatus.TRANSCRIBED,
                extra_fields={"transcript": transcript},
            )

            # 4. Strands Agent + Amazon Bedrock -> UNDERSTANDING
            self.db.transition_status(
                recipe_id=recipe_id,
                owner_id=owner_id,
                to_status=ProcessingStatus.UNDERSTANDING,
            )

            draft, andaz_meter = self.agent.extract_structured_recipe(
                transcript=transcript,
                source_language=language,
            )

            # 5. Persist structured recipe -> READY
            self.db.transition_status(
                recipe_id=recipe_id,
                owner_id=owner_id,
                to_status=ProcessingStatus.READY,
                extra_fields={
                    "title": draft.title,
                    "source_language": draft.source_language.value,
                    "servings": draft.servings,
                    "prep_time_minutes": draft.prep_time_minutes,
                    "cook_time_minutes": draft.cook_time_minutes,
                    "ingredients": [i.model_dump(mode="json") for i in draft.ingredients],
                    "steps": [s.model_dump(mode="json") for s in draft.steps],
                    "unclear_notes": draft.unclear_notes,
                    "andaz_meter": andaz_meter.model_dump(mode="json"),
                    "review_required": draft.review_required,
                    "error_message": None,
                    "error_code": None,
                },
            )
            logger.info("Successfully processed recipe_id=%s title=%s", recipe_id, draft.title)

        except (S3StorageError, TranscribeServiceError, RecipeAgentError, DatabaseError) as exc:
            logger.error("Pipeline failed recipe_id=%s code=%s msg=%s", recipe_id, exc.code, exc.message)
            self._mark_failed(recipe_id, owner_id, exc.code, exc.message)
        except Exception:  # noqa: BLE001
            logger.exception("Unexpected pipeline failure recipe_id=%s", recipe_id)
            self._mark_failed(
                recipe_id,
                owner_id,
                "PROCESSING_FAILED",
                "An unexpected error occurred while processing your recipe. Please try again.",
            )

    def _mark_failed(self, recipe_id: str, owner_id: str, code: str, message: str) -> None:
        try:
            self.db.transition_status(
                recipe_id=recipe_id,
                owner_id=owner_id,
                to_status=ProcessingStatus.FAILED,
                extra_fields={"error_code": code, "error_message": message},
            )
        except DatabaseError:
            logger.exception("Could not persist FAILED state for recipe_id=%s", recipe_id)
