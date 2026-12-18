"""Unit tests for AudioAgent with mocked Amazon Transcribe and Strands Agent."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from agents.audio_agent.agent import AudioAgent
from agents.shared.exceptions import TranscriptionError
from agents.shared.schemas import AudioAgentOutput, AudioIngredientMention, AudioStepMention


def test_parse_transcribe_word_items_into_segments():
    transcribe_payload = {
        "results": {
            "transcripts": [{"transcript": "Ek chamach haldi daalo. Thoda sa namak."}],
            "items": [
                {"type": "pronunciation", "start_time": "0.5", "end_time": "0.9", "alternatives": [{"content": "Ek"}]},
                {"type": "pronunciation", "start_time": "0.9", "end_time": "1.3", "alternatives": [{"content": "chamach"}]},
                {"type": "pronunciation", "start_time": "1.3", "end_time": "1.8", "alternatives": [{"content": "haldi"}]},
                {"type": "pronunciation", "start_time": "1.8", "end_time": "2.2", "alternatives": [{"content": "daalo"}]},
                {"type": "punctuation", "alternatives": [{"content": "."}]},
                {"type": "pronunciation", "start_time": "3.0", "end_time": "3.4", "alternatives": [{"content": "Thoda"}]},
                {"type": "pronunciation", "start_time": "3.4", "end_time": "3.7", "alternatives": [{"content": "sa"}]},
                {"type": "pronunciation", "start_time": "3.7", "end_time": "4.2", "alternatives": [{"content": "namak"}]},
                {"type": "punctuation", "alternatives": [{"content": "."}]},
            ],
        }
    }

    text, segments = AudioAgent.parse_transcribe_segments(transcribe_payload)
    assert "Ek chamach haldi" in text
    assert len(segments) == 2
    assert segments[0].start_seconds == 0.5
    assert segments[0].end_seconds == 2.2
    assert segments[1].start_seconds == 3.0


def test_audio_agent_run_extracts_ingredients_and_timestamps(monkeypatch):
    agent_instance = AudioAgent()
    expected = AudioAgentOutput(
        language_code="hi-IN",
        full_transcript="Ek chamach haldi aur thoda sa namak daalo.",
        ingredients=[
            AudioIngredientMention(
                ingredient_name="Turmeric",
                spoken_quantity_phrase="one spoon turmeric",
                is_vague=True,
                start_seconds=0.5,
                end_seconds=2.0,
                cooking_action="add",
            ),
            AudioIngredientMention(
                ingredient_name="Salt",
                spoken_quantity_phrase="a little salt",
                is_vague=True,
                start_seconds=2.5,
                end_seconds=4.0,
                cooking_action="season",
            ),
        ],
        instructions=[
            AudioStepMention(
                step_number=1,
                instruction_text="Add one spoon turmeric and a little salt.",
                cooking_action="add",
                start_seconds=0.5,
                end_seconds=4.0,
            )
        ],
        cooking_actions=["add", "season"],
        vague_phrases_detected=["one spoon turmeric", "a little salt"],
    )

    monkeypatch.setattr(
        agent_instance,
        "_build_agent",
        lambda: (lambda _prompt, structured_output_model=None: SimpleNamespace(structured_output=expected)),
    )

    result = agent_instance.run(
        transcript_text="Ek chamach haldi aur thoda sa namak daalo.",
        language_code="hi-IN",
    )
    assert len(result.ingredients) == 2
    assert result.ingredients[0].is_vague is True
    assert result.cooking_actions == ["add", "season"]


def test_audio_agent_rejects_empty_transcript():
    agent_instance = AudioAgent()
    with pytest.raises(TranscriptionError) as exc_info:
        agent_instance.run(transcript_text="   ")
    assert exc_info.value.code == "EMPTY_TRANSCRIPT"
