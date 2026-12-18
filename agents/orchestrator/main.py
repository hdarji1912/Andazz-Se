"""Orchestrator coordinating Audio, Vision, Timestamp, Measurement, and Recipe agents."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from agents.audio_agent.agent import AudioAgent
from agents.config.settings import AgentSettings, get_agent_settings
from agents.measurement_agent.agent import MeasurementAgent
from agents.recipe_agent.agent import RecipeAgent
from agents.shared.schemas import (
    MultimodalRecipeResult,
    VideoFrameReference,
)
from agents.timestamp_agent.agent import TimestampAgent
from agents.vision_agent.agent import VisionAgent

logger = logging.getLogger(__name__)


class MultimodalRecipeOrchestrator:
    """End-to-end multimodal orchestration pipeline using Strands Agents & Amazon Bedrock."""

    def __init__(
        self,
        settings: Optional[AgentSettings] = None,
        audio_agent: Optional[AudioAgent] = None,
        vision_agent: Optional[VisionAgent] = None,
        timestamp_agent: Optional[TimestampAgent] = None,
        measurement_agent: Optional[MeasurementAgent] = None,
        recipe_agent: Optional[RecipeAgent] = None,
    ):
        self.settings = settings or get_agent_settings()
        self.audio_agent = audio_agent or AudioAgent(settings=self.settings)
        self.vision_agent = vision_agent or VisionAgent(settings=self.settings)
        self.timestamp_agent = timestamp_agent or TimestampAgent(settings=self.settings)
        self.measurement_agent = measurement_agent or MeasurementAgent(settings=self.settings)
        self.recipe_agent = recipe_agent or RecipeAgent(settings=self.settings)

    def process(
        self,
        transcript_text: Optional[str] = None,
        transcribe_json: Optional[Dict[str, Any]] = None,
        s3_audio_uri: Optional[str] = None,
        video_path: Optional[str] = None,
        frames: Optional[List[VideoFrameReference]] = None,
        language_code: str = "hi-IN",
    ) -> MultimodalRecipeResult:
        """Execute the 8-step multimodal processing sequence."""
        logger.info("Starting MultimodalRecipeOrchestrator language=%s", language_code)

        # Steps 1-2: Audio transcription & culinary speech extraction
        audio_output = self.audio_agent.run(
            transcript_text=transcript_text,
            transcribe_json=transcribe_json,
            s3_audio_uri=s3_audio_uri,
            language_code=language_code,
        )

        # Step 3: Video frame extraction & multimodal visual analysis
        vision_output = self.vision_agent.run(
            frames=frames,
            video_path=video_path,
        )

        # Steps 4-5: Timestamp extraction & audio-visual alignment
        timestamp_output = self.timestamp_agent.run(
            audio_output=audio_output,
            vision_output=vision_output,
        )

        # Steps 6-7: Deterministic measurement estimation & validation
        measurement_output = self.measurement_agent.run(
            audio_output=audio_output,
            timestamp_output=timestamp_output,
        )

        # Step 8: Synthesize final editable recipe
        final_recipe = self.recipe_agent.run(
            audio_output=audio_output,
            vision_output=vision_output,
            timestamp_output=timestamp_output,
            measurement_output=measurement_output,
        )

        logger.info("Completed MultimodalRecipeOrchestrator title=%s", final_recipe.title)
        return final_recipe
