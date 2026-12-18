"""RecipeAgent: synthesizes Audio, Vision, Timestamp, and Measurement outputs."""

from __future__ import annotations

import json
from typing import Any, Optional

from strands import Agent

from agents.config.settings import AgentSettings, create_bedrock_model, get_agent_settings
from agents.shared.exceptions import AgentExecutionError
from agents.shared.prompts import RECIPE_AGENT_SYSTEM_PROMPT
from agents.shared.schemas import (
    AudioAgentOutput,
    MeasurementAgentOutput,
    MeasurementConfidence,
    MultimodalRecipeResult,
    TimestampAgentOutput,
    VisionAgentOutput,
)


class RecipeAgent:
    """Combines outputs of all specialized agents into an editable recipe."""

    def __init__(self, settings: Optional[AgentSettings] = None, model: Any = None):
        self.settings = settings or get_agent_settings()
        self.model = model

    def _build_agent(self) -> Agent:
        bedrock_model = self.model or create_bedrock_model(self.settings)
        return Agent(
            model=bedrock_model,
            system_prompt=RECIPE_AGENT_SYSTEM_PROMPT,
        )

    def run(
        self,
        audio_output: AudioAgentOutput,
        vision_output: VisionAgentOutput,
        timestamp_output: TimestampAgentOutput,
        measurement_output: MeasurementAgentOutput,
    ) -> MultimodalRecipeResult:
        """Synthesize final structured recipe with timestamps, visual evidence, and estimates."""
        payload = {
            "audio": audio_output.model_dump(mode="json"),
            "vision": vision_output.model_dump(mode="json"),
            "timestamps": timestamp_output.model_dump(mode="json"),
            "measurements": measurement_output.model_dump(mode="json"),
        }

        prompt = (
            "Synthesize the final structured recipe from these agent outputs. "
            "Preserve original_transcript, original spoken phrases, timestamps, "
            "frame references, and standardized measurement estimates.\n\n"
            f"{json.dumps(payload, indent=2)}"
        )

        agent = self._build_agent()
        result = agent(prompt, structured_output_model=MultimodalRecipeResult)
        structured = getattr(result, "structured_output", None)
        if structured is None:
            raise AgentExecutionError("RECIPE_AGENT_INVALID_OUTPUT", "RecipeAgent returned no structured output.")

        recipe = (
            structured
            if isinstance(structured, MultimodalRecipeResult)
            else MultimodalRecipeResult.model_validate(structured)
        )

        # Enforce confirmation rules
        for ing in recipe.ingredients:
            if ing.confidence != MeasurementConfidence.MEASURED:
                ing.needs_user_confirmation = True

        recipe.original_transcript = recipe.original_transcript or audio_output.full_transcript
        recipe.source_language = audio_output.language_code
        recipe.review_required = any(ing.needs_user_confirmation for ing in recipe.ingredients) or recipe.review_required
        return recipe
