"""Strands Agent powered by Amazon Bedrock for structured recipe extraction."""

from __future__ import annotations

import logging
from typing import Any, Optional, Tuple

from strands import Agent

from app.agents.prompts import RECIPE_AGENT_SYSTEM_PROMPT, build_extraction_prompt
from app.agents.tools import (
    extract_recipe,
    flag_uncertain_values,
    normalize_quantity,
    validate_recipe,
)
from app.config import Settings, get_settings
from app.models.recipe import AndazMeterSummary, ExtractedRecipeDraft, SupportedLanguage
from app.services.bedrock_service import create_bedrock_model
from app.utils.validation import compute_andaz_meter, enforce_no_hallucinated_values

logger = logging.getLogger(__name__)


class RecipeAgentError(RuntimeError):
    """Raised when the Strands Recipe Agent fails to produce a valid structured recipe."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class RecipeAgentService:
    """Orchestrates the Strands Agent + BedrockModel pipeline."""

    def __init__(self, settings: Optional[Settings] = None, model: Any = None):
        self.settings = settings or get_settings()
        self.model = model

    def _build_agent(self) -> Agent:
        bedrock_model = self.model or create_bedrock_model(self.settings)
        return Agent(
            model=bedrock_model,
            tools=[
                extract_recipe,
                normalize_quantity,
                flag_uncertain_values,
                validate_recipe,
            ],
            system_prompt=RECIPE_AGENT_SYSTEM_PROMPT,
        )

    def extract_structured_recipe(
        self,
        transcript: str,
        source_language: SupportedLanguage,
    ) -> Tuple[ExtractedRecipeDraft, AndazMeterSummary]:
        """Run Strands Agent with Bedrock to extract and validate a structured recipe."""
        if not transcript or not transcript.strip():
            raise RecipeAgentError("EMPTY_TRANSCRIPT", "Cannot extract a recipe from an empty transcript.")

        agent = self._build_agent()
        prompt = build_extraction_prompt(transcript=transcript, source_language=source_language.value)

        try:
            result = agent(prompt, structured_output_model=ExtractedRecipeDraft)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Strands Agent execution failed")
            raise RecipeAgentError(
                "AI_EXTRACTION_FAILED",
                "Recipe understanding via Amazon Bedrock encountered an error. Please try again.",
            ) from exc

        structured = getattr(result, "structured_output", None)
        if structured is None:
            raise RecipeAgentError(
                "AI_INVALID_OUTPUT",
                "The AI agent did not return a structured recipe payload.",
            )

        if isinstance(structured, ExtractedRecipeDraft):
            draft = structured
        else:
            draft = ExtractedRecipeDraft.model_validate(structured)

        # Ensure source_language matches the job language if not set differently
        draft.source_language = source_language
        cleaned = enforce_no_hallucinated_values(draft)
        andaz_meter = compute_andaz_meter(cleaned.ingredients)
        return cleaned, andaz_meter
