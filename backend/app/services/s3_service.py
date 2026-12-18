"""Amazon S3 service for private audio uploads and transcript storage."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, Optional

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


class S3StorageError(RuntimeError):
    """Domain error raised for S3 storage operations."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class S3Service:
    """Wrapper around boto3 S3 client enforcing private buckets and short-lived URLs."""

    def __init__(self, settings: Optional[Settings] = None, client: Any = None):
        self.settings = settings or get_settings()
        if client is not None:
            self.client = client
        else:
            kwargs: Dict[str, Any] = {
                "region_name": self.settings.aws_region,
                "config": Config(signature_version="s3v4"),
            }
            if self.settings.s3_endpoint_url:
                kwargs["endpoint_url"] = self.settings.s3_endpoint_url
            self.client = boto3.client("s3", **kwargs)

    def build_audio_key(self, owner_id: str, recipe_id: str, extension: str) -> str:
        """Build deterministic private S3 key for an audio upload."""
        prefix = self.settings.s3_upload_prefix.strip("/")
        return f"{prefix}/{owner_id}/{recipe_id}.{extension.lower()}"

    def build_transcript_key(self, recipe_id: str) -> str:
        """Build deterministic private S3 key for Transcribe output JSON."""
        prefix = self.settings.s3_transcript_prefix.strip("/")
        return f"{prefix}/{recipe_id}.json"

    def generate_presigned_upload_url(
        self,
        owner_id: str,
        recipe_id: str,
        extension: str,
        content_type: str,
    ) -> Dict[str, Any]:
        """Generate a short-lived pre-signed PUT URL for direct browser-to-S3 upload."""
        s3_key = self.build_audio_key(owner_id, recipe_id, extension)
        expires_in = self.settings.presigned_url_expiration_seconds
        try:
            url = self.client.generate_presigned_url(
                ClientMethod="put_object",
                Params={
                    "Bucket": self.settings.s3_bucket_name,
                    "Key": s3_key,
                    "ContentType": content_type,
                },
                ExpiresIn=expires_in,
            )
            return {
                "upload_url": url,
                "s3_key": s3_key,
                "expires_in": expires_in,
            }
        except (ClientError, BotoCoreError) as exc:
            logger.exception("Failed to generate S3 presigned URL for recipe_id=%s", recipe_id)
            raise S3StorageError("S3_PRESIGN_FAILED", "Could not initialize secure audio upload.") from exc

    def verify_uploaded_audio(self, s3_key: str) -> int:
        """Verify that the uploaded audio object exists in S3 and is within size limits."""
        try:
            head = self.client.head_object(Bucket=self.settings.s3_bucket_name, Key=s3_key)
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code", "")
            if error_code in {"404", "NoSuchKey", "NotFound"}:
                raise S3StorageError(
                    "AUDIO_NOT_UPLOADED",
                    "Uploaded audio file was not found in storage. Please upload again.",
                ) from exc
            logger.exception("Failed to inspect S3 object key=%s", s3_key)
            raise S3StorageError("S3_HEAD_FAILED", "Could not verify uploaded audio file.") from exc
        except BotoCoreError as exc:
            logger.exception("BotoCoreError inspecting S3 object key=%s", s3_key)
            raise S3StorageError("S3_UNAVAILABLE", "Storage service is currently unavailable.") from exc

        size_bytes = int(head.get("ContentLength", 0))
        if size_bytes <= 0:
            raise S3StorageError("EMPTY_AUDIO", "Uploaded audio file is empty.")
        if size_bytes > self.settings.max_audio_file_size_bytes:
            raise S3StorageError("FILE_TOO_LARGE", "Uploaded audio exceeds maximum allowed size.")
        return size_bytes

    def read_json_object(self, s3_key: str) -> Dict[str, Any]:
        """Read and parse a JSON object stored in our private S3 bucket."""
        try:
            response = self.client.get_object(Bucket=self.settings.s3_bucket_name, Key=s3_key)
            raw_bytes = response["Body"].read()
            return json.loads(raw_bytes.decode("utf-8"))
        except (ClientError, BotoCoreError, json.JSONDecodeError) as exc:
            logger.exception("Failed reading JSON object from S3 key=%s", s3_key)
            raise S3StorageError("S3_READ_FAILED", "Could not retrieve transcript output from storage.") from exc

    def delete_object_if_exists(self, s3_key: Optional[str]) -> None:
        """Delete an S3 object safely during recipe cleanup."""
        if not s3_key:
            return
        try:
            self.client.delete_object(Bucket=self.settings.s3_bucket_name, Key=s3_key)
        except (ClientError, BotoCoreError):
            logger.warning("Best-effort S3 delete failed for key=%s", s3_key)
