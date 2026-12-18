"""VisionAgent: FFmpeg frame extraction + Strands Bedrock multimodal visual analysis."""

from __future__ import annotations

import logging
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any, List, Optional

from strands import Agent

from agents.config.settings import AgentSettings, create_bedrock_model, get_agent_settings
from agents.shared.exceptions import FFmpegExtractionError, VisionAnalysisError
from agents.shared.prompts import VISION_AGENT_SYSTEM_PROMPT
from agents.shared.schemas import VideoFrameReference, VisionAgentOutput

logger = logging.getLogger(__name__)


class VisionAgent:
    """Extracts video frames via FFmpeg and analyzes utensils/quantities via Bedrock multimodal."""

    def __init__(
        self,
        settings: Optional[AgentSettings] = None,
        model: Any = None,
    ):
        self.settings = settings or get_agent_settings()
        self.model = model

    def _build_agent(self) -> Agent:
        bedrock_model = self.model or create_bedrock_model(
            self.settings,
            model_id=self.settings.bedrock_vision_model_id,
        )
        return Agent(
            model=bedrock_model,
            system_prompt=VISION_AGENT_SYSTEM_PROMPT,
        )

    def extract_frames(
        self,
        video_path: str,
        output_dir: Optional[str] = None,
        interval_seconds: Optional[float] = None,
        max_frames: Optional[int] = None,
    ) -> List[VideoFrameReference]:
        """Extract evenly-spaced JPEG frames from a cooking video using FFmpeg."""
        if not video_path or not os.path.exists(video_path):
            raise FFmpegExtractionError("VIDEO_NOT_FOUND", f"Video file not found: {video_path}")

        interval = interval_seconds or self.settings.frame_interval_seconds
        limit = max_frames or self.settings.max_video_frames
        target_dir = output_dir or tempfile.mkdtemp(prefix="andaaz_frames_")
        os.makedirs(target_dir, exist_ok=True)

        pattern = os.path.join(target_dir, "frame_%04d.jpg")
        cmd = [
            self.settings.ffmpeg_binary,
            "-y",
            "-i",
            video_path,
            "-vf",
            f"fps=1/{interval}",
            "-frames:v",
            str(limit),
            "-q:v",
            "3",
            pattern,
        ]

        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        except FileNotFoundError as exc:
            raise FFmpegExtractionError(
                "FFMPEG_NOT_INSTALLED",
                f"FFmpeg binary '{self.settings.ffmpeg_binary}' was not found on PATH.",
            ) from exc

        if proc.returncode != 0:
            raise FFmpegExtractionError(
                "FFMPEG_FAILED",
                f"FFmpeg exited with code {proc.returncode}: {proc.stderr.strip()}",
            )

        files = sorted(Path(target_dir).glob("frame_*.jpg"))[:limit]
        frames: List[VideoFrameReference] = []
        for idx, file_path in enumerate(files):
            frames.append(
                VideoFrameReference(
                    frame_id=file_path.stem,
                    timestamp_seconds=round(idx * interval, 2),
                    local_path=str(file_path),
                )
            )
        return frames

    def run(
        self,
        frames: Optional[List[VideoFrameReference]] = None,
        video_path: Optional[str] = None,
    ) -> VisionAgentOutput:
        """Analyze video frames using a Bedrock multimodal model via Strands Agent."""
        resolved_frames = list(frames or [])
        if not resolved_frames and video_path:
            resolved_frames = self.extract_frames(video_path=video_path)

        if not resolved_frames:
            return VisionAgentOutput(
                frames_analyzed=0,
                observations=[],
                overall_notes=["No video frames were provided; visual estimation skipped."],
            )

        content_blocks: List[dict] = [
            {
                "text": (
                    "Inspect the following timestamped cooking video frames. "
                    "For each frame, identify ingredients, utensils, containers (spoon, bowl, cup, handful), "
                    "estimated visible quantity ranges, and any uncertainty notes."
                )
            }
        ]

        attached_count = 0
        for frame in resolved_frames:
            content_blocks.append(
                {"text": f"Frame ID: {frame.frame_id} | Timestamp: {frame.timestamp_seconds:.2f}s"}
            )
            if frame.local_path and os.path.exists(frame.local_path):
                with open(frame.local_path, "rb") as img_handle:
                    img_bytes = img_handle.read()
                ext = Path(frame.local_path).suffix.lstrip(".").lower()
                img_format = "png" if ext == "png" else "jpeg"
                content_blocks.append(
                    {
                        "image": {
                            "format": img_format,
                            "source": {"bytes": img_bytes},
                        }
                    }
                )
                attached_count += 1

        if attached_count == 0 and any(f.s3_key for f in resolved_frames):
            content_blocks.append(
                {"text": f"Frame S3 references: {[f.s3_key for f in resolved_frames if f.s3_key]}"}
            )

        agent = self._build_agent()
        try:
            result = agent(content_blocks, structured_output_model=VisionAgentOutput)
        except Exception as exc:  # noqa: BLE001
            raise VisionAnalysisError("VISION_AGENT_FAILED", f"VisionAgent failed: {exc}") from exc

        structured = getattr(result, "structured_output", None)
        if structured is None:
            raise VisionAnalysisError("VISION_AGENT_INVALID_OUTPUT", "VisionAgent returned no structured output.")

        output = (
            structured
            if isinstance(structured, VisionAgentOutput)
            else VisionAgentOutput.model_validate(structured)
        )
        if output.frames_analyzed == 0:
            output.frames_analyzed = len(resolved_frames)
        return output
