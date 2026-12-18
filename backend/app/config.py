"""Environment-driven application configuration."""

from functools import lru_cache
from typing import List

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = Field(default="development")
    app_name: str = Field(default="Andaaz Se API")
    log_level: str = Field(default="INFO")
    cors_origins: str = Field(default="http://localhost:5173,http://127.0.0.1:5173")

    aws_region: str = Field(default="ap-south-1")

    s3_bucket_name: str = Field(default="andaaz-se-audio-dev")
    s3_upload_prefix: str = Field(default="uploads/")
    s3_transcript_prefix: str = Field(default="transcripts/")
    presigned_url_expiration_seconds: int = Field(default=300, ge=60, le=3600)
    max_audio_file_size_mb: int = Field(default=25, ge=1, le=100)
    s3_endpoint_url: str = Field(default="")

    dynamodb_table_name: str = Field(default="AndaazSeRecipes")
    dynamodb_endpoint_url: str = Field(default="")

    transcribe_region: str = Field(default="ap-south-1")
    transcribe_poll_interval_seconds: int = Field(default=3, ge=1, le=30)
    transcribe_max_wait_seconds: int = Field(default=240, ge=15, le=900)

    bedrock_region: str = Field(default="us-east-1")
    bedrock_model_id: str = Field(default="us.anthropic.claude-3-5-sonnet-20241022-v2:0")
    bedrock_temperature: float = Field(default=0.1, ge=0.0, le=1.0)
    bedrock_max_tokens: int = Field(default=4096, ge=256, le=16384)

    # Async processing dispatch (SQS queue in Terraform; Worker Lambda or BackgroundTasks fallback)
    sqs_queue_url: str = Field(default="")
    worker_function_name: str = Field(default="")

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_audio_file_size_bytes(self) -> int:
        """Convert max audio file size from MB to bytes."""
        return self.max_audio_file_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
