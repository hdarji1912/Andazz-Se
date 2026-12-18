"""TimestampAgent: aligns time-stamped spoken instructions with video frame observations."""

from __future__ import annotations

import json
from typing import Any, Optional

from strands import Agent

from agents.config.settings import AgentSettings, create_bedrock_model, get_agent_settings
from agents.shared.exceptions import AgentExecutionError
from agents.shared.prompts import TIMESTAMP_AGENT_SYSTEM_PROMPT
from agents.shared.schemas import AudioAgentOutput, TimestampAgentOutput, VisionAgentOutput


class TimestampAgent:
    """Aligns AudioAgent mentions and steps with VisionAgent frame observations."""

    def __init__(self, settings: Optional[AgentSettings] = None, model: Any = None):
        self.settings = settings or get_agent_settings()
        self.model = model

    def _build_agent(self) -> Agent:
        bedrock_model = self.model or create_bedrock_model(self.settings)
        return Agent(
            model=bedrock_model,
            system_prompt=TIMESTAMP_AGENT_SYSTEM_PROMPT,
        )

    def run(
        self,
        audio_output: AudioAgentOutput,
        vision_output: VisionAgentOutput,
    ) -> TimestampAgentOutput:
        """Match spoken cooking events against timestamped video frame observations."""
        if not vision_output.observations:
            # Audio-only graceful alignment: preserve audio timestamps and flag lack of video frames
            events = []
            for idx, ing in enumerate(audio_output.ingredients, start=1):
                events.append(
                    {
                        "event_index": idx,
                        "ingredient_or_action": ing.ingredient_name,
                        "audio_timestamp_seconds": ing.start_seconds,
                        "matched_frame_id": None,
                        "frame_timestamp_seconds": None,
                        "spoken_phrase": ing.spoken_quantity_phrase,
                        "visual_evidence": "No video frames available.",
                        "uncertain_match": True,
                        "uncertainty_reason": "Audio-only recording without supporting video frames.",
                    }
                )
            return TimestampAgentOutput.model_validate(
                {
                    "aligned_events": events,
                    "uncertain_alignments_count": len(events),
                }
            )

        prompt = (
            "Align the following AudioAgent output and VisionAgent output.\n\n"
            f"AudioAgent Output:\n{json.dumps(audio_output.model_dump(mode='json'), indent=2)}\n\n"
            f"VisionAgent Output:\n{json.dumps(vision_output.model_dump(mode='json'), indent=2)}"
        )
        agent = self._build_agent()
        result = agent(prompt, structured_output_model=TimestampAgentOutput)
        structured = getattr(result, "structured_output", None)
        if structured is None:
            raise AgentExecutionError("TIMESTAMP_AGENT_INVALID_OUTPUT", "TimestampAgent returned no structured output.")

        output = (
            structured
            if isinstance(structured, TimestampAgentOutput)
            else TimestampAgentOutput.model_validate(structured)
        )
        output.uncertain_alignments_count = sum(1 for ev in output.aligned_events if ev.uncertain_match)
        return output
