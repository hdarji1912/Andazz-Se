"""Unit tests for VisionAgent FFmpeg extraction and Bedrock multimodal analysis."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from agents.shared.exceptions import FFmpegExtractionError
from agents.shared.schemas import VideoFrameReference, VisionAgentOutput, VisualObservation
from agents.vision_agent.agent import VisionAgent


def test_extract_frames_uses_ffmpeg_and_returns_timestamped_refs(tmp_path, monkeypatch):
    video_file = tmp_path / "cooking.mp4"
    video_file.write_bytes(b"fake-mp4-bytes")
    out_dir = tmp_path / "frames"

    def fake_run(cmd, capture_output=True, text=True, check=False):
        assert "ffmpeg" in cmd[0]
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        (out_dir / "frame_0001.jpg").write_bytes(b"\xff\xd8\xff\xe0")
        (out_dir / "frame_0002.jpg").write_bytes(b"\xff\xd8\xff\xe0")
        return SimpleNamespace(returncode=0, stderr="")

    monkeypatch.setattr("agents.vision_agent.agent.subprocess.run", fake_run)

    vision = VisionAgent()
    frames = vision.extract_frames(str(video_file), output_dir=str(out_dir), interval_seconds=2.5)
    assert len(frames) == 2
    assert frames[0].frame_id == "frame_0001"
    assert frames[0].timestamp_seconds == 0.0
    assert frames[1].timestamp_seconds == 2.5


def test_extract_frames_raises_when_video_missing():
    vision = VisionAgent()
    with pytest.raises(FFmpegExtractionError) as exc_info:
        vision.extract_frames("does-not-exist.mp4")
    assert exc_info.value.code == "VIDEO_NOT_FOUND"


def test_vision_agent_attaches_image_content_blocks(tmp_path, monkeypatch):
    img = tmp_path / "frame_0001.jpg"
    img.write_bytes(b"\xff\xd8\xff\xe0test")

    vision = VisionAgent()
    expected = VisionAgentOutput(
        frames_analyzed=1,
        observations=[
            VisualObservation(
                frame_id="frame_0001",
                timestamp_seconds=2.0,
                detected_ingredients=["turmeric", "oil"],
                detected_utensils=["teaspoon", "kadhai"],
                recognized_containers=["spoon"],
                visible_quantity_estimate="~1 small spoon turmeric",
                uncertainty_note="Spoon heap height is partially obscured.",
                action_observed="adding turmeric to warm oil",
            )
        ],
    )

    captured_blocks = []

    def fake_agent(content_blocks, structured_output_model=None):
        captured_blocks.extend(content_blocks)
        return SimpleNamespace(structured_output=expected)

    monkeypatch.setattr(vision, "_build_agent", lambda: fake_agent)

    result = vision.run(
        frames=[VideoFrameReference(frame_id="frame_0001", timestamp_seconds=2.0, local_path=str(img))]
    )
    assert result.frames_analyzed == 1
    assert any("image" in block for block in captured_blocks)
    assert result.observations[0].recognized_containers == ["spoon"]
