"""Amazon Bedrock model configuration wrapper for Strands Agents."""

from __future__ import annotations

import logging
from typing import Optional

from strands.models.bedrock import BedrockModel

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


class BedrockConfigurationError(RuntimeError):
    """Raised when Amazon Bedrock model configuration or invocation fails."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def create_bedrock_model(settings: Optional[Settings] = None) -> BedrockModel:
    """Create a configured Strands BedrockModel instance from environment settings."""
    cfg = settings or get_settings()
    try:
        return BedrockModel(
            model_id=cfg.bedrock_model_id,
            region_name=cfg.bedrock_region,
            temperature=cfg.bedrock_temperature,
            max_tokens=cfg.bedrock_max_tokens,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Failed initializing BedrockModel model_id=%s", cfg.bedrock_model_id)
        raise BedrockConfigurationError(
            "BEDROCK_INIT_FAILED",
            "Could not initialize Amazon Bedrock model configuration.",
        ) from exc
