"""MeasurementAgent: Strands Agent + deterministic culinary density conversion tools."""

from __future__ import annotations

import json
from typing import Any, Optional

from strands import Agent

from agents.config.settings import AgentSettings, create_bedrock_model, get_agent_settings
from agents.measurement_agent.tools import (
    calculate_ingredient_measurement,
    lookup_ingredient_density,
)
from agents.shared.exceptions import MeasurementConversionError
from agents.shared.prompts import MEASUREMENT_AGENT_SYSTEM_PROMPT
from agents.shared.schemas import (
    AudioAgentOutput,
    MeasurementAgentOutput,
    TimestampAgentOutput,
)


class MeasurementAgent:
    """Converts vague and traditional cooking quantities into density-based ranges."""

    def __init__(self, settings: Optional[AgentSettings] = None, model: Any = None):
        self.settings = settings or get_agent_settings()
        self.model = model

    def _build_agent(self) -> Agent:
        bedrock_model = self.model or create_bedrock_model(self.settings)
        return Agent(
            model=bedrock_model,
            tools=[calculate_ingredient_measurement, lookup_ingredient_density],
            system_prompt=MEASUREMENT_AGENT_SYSTEM_PROMPT,
        )

    def run(
        self,
        audio_output: AudioAgentOutput,
        timestamp_output: Optional[TimestampAgentOutput] = None,
    ) -> MeasurementAgentOutput:
        """Estimate standardized measurements for every ingredient mention."""
        if not audio_output.ingredients:
            return MeasurementAgentOutput(measurements=[])

        visual_hints = {}
        if timestamp_output:
            for ev in timestamp_output.aligned_events:
                visual_hints[ev.ingredient_or_action.lower()] = ev.visual_evidence

        items = [
            {
                "ingredient_name": ing.ingredient_name,
                "spoken_phrase": ing.spoken_quantity_phrase,
                "visual_clue": visual_hints.get(ing.ingredient_name.lower()),
            }
            for ing in audio_output.ingredients
        ]

        prompt = (
            "Call `calculate_ingredient_measurement` for each ingredient below and return "
            "the full MeasurementAgentOutput.\n\n"
            f"Ingredients:\n{json.dumps(items, indent=2)}"
        )

        agent = self._build_agent()
        result = agent(prompt, structured_output_model=MeasurementAgentOutput)
        structured = getattr(result, "structured_output", None)
        if structured is None:
            raise MeasurementConversionError(
                "MEASUREMENT_AGENT_INVALID_OUTPUT",
                "MeasurementAgent returned no structured output.",
            )

        return (
            structured
            if isinstance(structured, MeasurementAgentOutput)
            else MeasurementAgentOutput.model_validate(structured)
        )
