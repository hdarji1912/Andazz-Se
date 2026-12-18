"""Unit tests for TimestampAgent audio-visual event alignment."""

from __future__ import annotations

from types import SimpleNamespace

from agents.shared.schemas import (
    AlignedCookingEvent,
    AudioAgentOutput,
    AudioIngredientMention,
    TimestampAgentOutput,
    VisionAgentOutput,
    VisualObservation,
)
from agents.timestamp_agent.agent import TimestampAgent


def test_timestamp_agent_audio_only_flags_uncertain_matches():
    audio_out = AudioAgentOutput(
        language_code="hi-IN",
        full_transcript="Thoda sa namak daalo.",
        ingredients=[
            AudioIngredientMention(
                ingredient_name="Salt",
                spoken_quantity_phrase="a little salt",
                is_vague=True,
                start_seconds=4.0,
                end_seconds=5.5,
            )
        ],
    )
    vision_out = VisionAgentOutput(frames_analyzed=0, observations=[])

    ts_agent = TimestampAgent()
    result = ts_agent.run(audio_output=audio_out, vision_output=vision_out)
    assert result.uncertain_alignments_count == 1
    assert result.aligned_events[0].uncertain_match is True


def test_timestamp_agent_aligns_audio_and_vision_frames(monkeypatch):
    audio_out = AudioAgentOutput(
        language_code="hi-IN",
        full_transcript="Ek chamach haldi daalo.",
        ingredients=[
            AudioIngredientMention(
                ingredient_name="Turmeric",
                spoken_quantity_phrase="one spoon turmeric",
                is_vague=True,
                start_seconds=2.0,
                end_seconds=3.5,
            )
        ],
    )
    vision_out = VisionAgentOutput(
        frames_analyzed=1,
        observations=[
            VisualObservation(
                frame_id="frame_0002",
                timestamp_seconds=2.5,
                detected_ingredients=["turmeric"],
                recognized_containers=["spoon"],
                action_observed="spooning turmeric into pan",
            )
        ],
    )

    ts_agent = TimestampAgent()
    expected = TimestampAgentOutput(
        aligned_events=[
            AlignedCookingEvent(
                event_index=1,
                ingredient_or_action="Turmeric",
                audio_timestamp_seconds=2.0,
                matched_frame_id="frame_0002",
                frame_timestamp_seconds=2.5,
                spoken_phrase="one spoon turmeric",
                visual_evidence="frame_0002 shows a spoon adding turmeric",
                uncertain_match=False,
            )
        ],
        uncertain_alignments_count=0,
    )
    monkeypatch.setattr(
        ts_agent,
        "_build_agent",
        lambda: (lambda _prompt, structured_output_model=None: SimpleNamespace(structured_output=expected)),
    )

    result = ts_agent.run(audio_output=audio_out, vision_output=vision_out)
    assert result.uncertain_alignments_count == 0
    assert result.aligned_events[0].matched_frame_id == "frame_0002"
