"""Environment-driven settings and Boto3 / BedrockModel factory."""

from __future__ import annotations

from functools import lru_cache
from typing import Optional

import boto3
from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from strands.models.bedrock import BedrockModel

load_dotenv()


class AgentSettings(BaseSettings):
    """Configuration for Strands Agents, Bedrock, Transcribe, S3, and FFmpeg."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    aws_region: str = Field(default="ap-south-1")
    bedrock_region: str = Field(default="ap-south-1")
    bedrock_model_id: str = Field(default="apac.anthropic.claude-3-5-sonnet-20241022-v2:0")
    bedrock_vision_model_id: str = Field(default="apac.anthropic.claude-3-5-sonnet-20241022-v2:0")
    bedrock_temperature: float = Field(default=0.1, ge=0.0, le=1.0)
    bedrock_max_tokens: int = Field(default=4096, ge=256, le=16384)

    transcribe_region: str = Field(default="ap-south-1")
    s3_bucket_name: str = Field(default="andaaz-se-audio-dev")
    dynamodb_table_name: str = Field(default="AndaazSeRecipes-dev")
    sqs_queue_url: str = Field(default="")

    ffmpeg_binary: str = Field(default="ffmpeg")
    frame_interval_seconds: float = Field(default=2.0, gt=0.1, le=60.0)
    max_video_frames: int = Field(default=12, ge=1, le=60)
    log_level: str = Field(default="INFO")


@lru_cache
def get_agent_settings() -> AgentSettings:
    """Return cached AgentSettings."""
    return AgentSettings()


def create_boto3_session(region_name: Optional[str] = None) -> boto3.Session:
    """Create a boto3 Session using IAM role / environment credentials (never hardcoded)."""
    settings = get_agent_settings()
    return boto3.Session(region_name=region_name or settings.aws_region)


def create_bedrock_model(
    settings: Optional[AgentSettings] = None,
    model_id: Optional[str] = None,
) -> BedrockModel:
    """Instantiate a Strands BedrockModel backed by IAM role / boto3 session credentials."""
    cfg = settings or get_agent_settings()
    session = create_boto3_session(region_name=cfg.bedrock_region)
    return BedrockModel(
        boto_session=session,
        model_id=model_id or cfg.bedrock_model_id,
        temperature=cfg.bedrock_temperature,
        max_tokens=cfg.bedrock_max_tokens,
    )
