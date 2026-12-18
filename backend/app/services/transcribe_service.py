"""Amazon Transcribe integration for Gujarati (gu-IN) and Hindi (hi-IN) audio."""

from __future__ import annotations

import json
import logging
import time
import urllib.request
from typing import Any, Dict, Optional

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from app.config import Settings, get_settings
from app.models.recipe import SupportedLanguage
from app.services.s3_service import S3Service, S3StorageError

logger = logging.getLogger(__name__)


class TranscribeServiceError(RuntimeError):
    """Domain error raised for Amazon Transcribe failures."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class TranscribeService:
    """Manages Amazon Transcribe batch jobs and verbatim transcript retrieval."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        client: Any = None,
        s3_service: Optional[S3Service] = None,
    ):
        self.settings = settings or get_settings()
        self.client = client or boto3.client("transcribe", region_name=self.settings.transcribe_region)
        self.s3_service = s3_service or S3Service(settings=self.settings)

    def start_job(
        self,
        recipe_id: str,
        s3_key: str,
        media_format: str,
        language: SupportedLanguage,
    ) -> str:
        """Start an asynchronous Amazon Transcribe job and return its job name."""
        job_name = f"andaaz-se-{recipe_id}-{int(time.time())}"
        media_uri = f"s3://{self.settings.s3_bucket_name}/{s3_key}"
        output_key = self.s3_service.build_transcript_key(recipe_id)

        try:
            self.client.start_transcription_job(
                TranscriptionJobName=job_name,
                LanguageCode=language.value,
                MediaFormat=media_format,
                Media={"MediaFileUri": media_uri},
                OutputBucketName=self.settings.s3_bucket_name,
                OutputKey=output_key,
            )
            logger.info(
                "Started Amazon Transcribe job=%s recipe_id=%s lang=%s format=%s",
                job_name,
                recipe_id,
                language.value,
                media_format,
            )
            return job_name
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code", "TranscribeClientError")
            logger.exception("Amazon Transcribe start_job failed recipe_id=%s code=%s", recipe_id, error_code)
            if error_code in {"UnrecognizedClientException", "InvalidClientTokenId", "ExpiredTokenException", "AccessDeniedException"}:
                raise TranscribeServiceError(
                    "AWS_CREDENTIALS_ERROR",
                    "Valid AWS credentials and Amazon Transcribe permissions are required to transcribe audio.",
                ) from exc
            if error_code == "BadRequestException":
                raise TranscribeServiceError(
                    "TRANSCRIBE_BAD_REQUEST",
                    "The audio format or language configuration was rejected by Amazon Transcribe.",
                ) from exc
            if error_code == "LimitExceededException":
                raise TranscribeServiceError(
                    "TRANSCRIBE_RATE_LIMIT",
                    "Transcription service is busy. Please retry in a few moments.",
                ) from exc
            raise TranscribeServiceError(
                "TRANSCRIBE_START_FAILED",
                "Unable to start speech transcription job.",
            ) from exc
        except BotoCoreError as exc:
            logger.exception("BotoCoreError starting Amazon Transcribe recipe_id=%s", recipe_id)
            raise TranscribeServiceError(
                "TRANSCRIBE_UNAVAILABLE",
                "Transcription service is temporarily unavailable.",
            ) from exc

    def wait_for_transcript(self, job_name: str, recipe_id: str) -> str:
        """Poll Amazon Transcribe until completion and return verbatim transcript text."""
        deadline = time.monotonic() + self.settings.transcribe_max_wait_seconds
        poll_interval = self.settings.transcribe_poll_interval_seconds

        while True:
            try:
                response = self.client.get_transcription_job(TranscriptionJobName=job_name)
            except (ClientError, BotoCoreError) as exc:
                logger.exception("Failed checking transcription job=%s", job_name)
                raise TranscribeServiceError(
                    "TRANSCRIBE_STATUS_FAILED",
                    "Could not check transcription status.",
                ) from exc

            job = response.get("TranscriptionJob", {})
            status = job.get("TranscriptionJobStatus")

            if status == "COMPLETED":
                return self._extract_transcript_text(job, recipe_id)

            if status == "FAILED":
                reason = job.get("FailureReason", "Unknown transcription error")
                logger.error("Amazon Transcribe job=%s failed: %s", job_name, reason)
                raise TranscribeServiceError(
                    "TRANSCRIBE_JOB_FAILED",
                    "Speech transcription could not process this recording. Please ensure clear audio and try again.",
                )

            if time.monotonic() >= deadline:
                raise TranscribeServiceError(
                    "TRANSCRIBE_TIMEOUT",
                    "Speech transcription took longer than expected. Please try a shorter clip.",
                )

            time.sleep(poll_interval)

    def _extract_transcript_text(self, job: Dict[str, Any], recipe_id: str) -> str:
        """Read transcript payload from private S3 output (or fallback URI) without altering meaning."""
        output_key = self.s3_service.build_transcript_key(recipe_id)
        payload: Optional[Dict[str, Any]] = None

        try:
            payload = self.s3_service.read_json_object(output_key)
        except S3StorageError:
            transcript_uri = job.get("Transcript", {}).get("TranscriptFileUri")
            if transcript_uri and transcript_uri.startswith("https://"):
                try:
                    with urllib.request.urlopen(transcript_uri, timeout=15) as resp:  # noqa: S310
                        payload = json.loads(resp.read().decode("utf-8"))
                except Exception as exc:  # noqa: BLE001
                    logger.exception("Failed reading TranscriptFileUri for recipe_id=%s", recipe_id)
                    raise TranscribeServiceError(
                        "TRANSCRIPT_RETRIEVAL_FAILED",
                        "Could not retrieve completed transcript.",
                    ) from exc

        if not payload:
            raise TranscribeServiceError(
                "TRANSCRIPT_RETRIEVAL_FAILED",
                "Transcription completed, but transcript output could not be retrieved.",
            )

        transcripts = payload.get("results", {}).get("transcripts", [])
        text = " ".join(item.get("transcript", "").strip() for item in transcripts if item.get("transcript")).strip()

        if not text:
            raise TranscribeServiceError(
                "EMPTY_TRANSCRIPT",
                "No speech was detected in the recording. Please record again speaking clearly.",
            )

        return text
