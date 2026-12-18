"""End-to-end orchestration unit test coordinating all 5 specialized agents."""

from __future__ import annotations

from types import SimpleNamespace

from agents.audio_agent.agent import AudioAgent
from agents.measurement_agent.agent import MeasurementAgent
from agents.measurement_agent.tools import calculate_ingredient_measurement
from agents.orchestrator.main import MultimodalRecipeOrchestrator
from agents.recipe_agent.agent import RecipeAgent
from agents.shared.schemas import (
    AlignedCookingEvent,
    AudioAgentOutput,
    AudioIngredientMention,
    AudioStepMention,
    MeasurementAgentOutput,
    MeasurementConfidence,
    MultimodalRecipeIngredient,
    MultimodalRecipeResult,
    MultimodalRecipeStep,
    TimestampAgentOutput,
    VideoFrameReference,
    VisionAgentOutput,
    VisualObservation,
)
from agents.timestamp_agent.agent import TimestampAgent
from agents.vision_agent.agent import VisionAgent


def test_multimodal_orchestrator_end_to_end(tmp_path, monkeypatch):
    frame_path = tmp_path / "frame_0001.jpg"
    frame_path.write_bytes(b"\xff\xd8\xff\xe0demo")

    audio_agent = AudioAgent()
    vision_agent = VisionAgent()
    timestamp_agent = TimestampAgent()
    measurement_agent = MeasurementAgent()
    recipe_agent = RecipeAgent()

    audio_out = AudioAgentOutput(
        language_code="hi-IN",
        full_transcript="Ek chamach haldi aur thoda sa namak daal ke bhuno.",
        ingredients=[
            AudioIngredientMention(
                ingredient_name="Turmeric",
                spoken_quantity_phrase="one spoon turmeric",
                is_vague=True,
                start_seconds=1.0,
                end_seconds=2.5,
            ),
            AudioIngredientMention(
                ingredient_name="Salt",
                spoken_quantity_phrase="a little salt",
                is_vague=True,
                start_seconds=3.0,
                end_seconds=4.5,
            ),
        ],
        instructions=[
            AudioStepMention(
                step_number=1,
                instruction_text="Add one spoon turmeric and a little salt and saute.",
                cooking_action="saute",
                start_seconds=1.0,
                end_seconds=5.0,
            )
        ],
    )
    vision_out = VisionAgentOutput(
        frames_analyzed=1,
        observations=[
            VisualObservation(
                frame_id="frame_0001",
                timestamp_seconds=1.5,
                detected_ingredients=["turmeric"],
                recognized_containers=["spoon"],
                visible_quantity_estimate="~1 teaspoon",
            )
        ],
    )
    ts_out = TimestampAgentOutput(
        aligned_events=[
            AlignedCookingEvent(
                event_index=1,
                ingredient_or_action="Turmeric",
                audio_timestamp_seconds=1.0,
                matched_frame_id="frame_0001",
                frame_timestamp_seconds=1.5,
                spoken_phrase="one spoon turmeric",
                visual_evidence="Spoon holding turmeric above pan",
                uncertain_match=False,
            )
        ],
        uncertain_alignments_count=0,
    )
    meas_out = MeasurementAgentOutput.model_validate(
        {
            "measurements": [
                calculate_ingredient_measurement("Turmeric", "one spoon turmeric", "teaspoon"),
                calculate_ingredient_measurement("Salt", "a little salt"),
            ]
        }
    )
    final_out = MultimodalRecipeResult(
        title="Spiced Tadka Base",
        source_language="hi-IN",
        original_transcript=audio_out.full_transcript,
        ingredients=[
            MultimodalRecipeIngredient(
                name="Turmeric",
                original_phrase="one spoon turmeric",
                confidence=MeasurementConfidence.ESTIMATED,
                estimated_weight_g_min=2.79,
                estimated_weight_g_max=3.41,
                timestamp_seconds=1.0,
                supporting_frame_id="frame_0001",
            ),
            MultimodalRecipeIngredient(
                name="Salt",
                original_phrase="a little salt",
                confidence=MeasurementConfidence.AMBIGUOUS,
                estimated_weight_g_min=1.5,
                estimated_weight_g_max=6.0,
                timestamp_seconds=3.0,
            ),
        ],
        steps=[
            MultimodalRecipeStep(
                step=1,
                instruction="Add turmeric and salt and saute lightly.",
                original_spoken_instruction="Ek chamach haldi aur thoda sa namak daal ke bhuno.",
                start_seconds=1.0,
                end_seconds=5.0,
                supporting_frame_ids=["frame_0001"],
                visual_evidence="Spoon holding turmeric above pan",
            )
        ],
        aligned_events=ts_out.aligned_events,
    )

    monkeypatch.setattr(audio_agent, "_build_agent", lambda: (lambda *_a, **_kw: SimpleNamespace(structured_output=audio_out)))
    monkeypatch.setattr(vision_agent, "_build_agent", lambda: (lambda *_a, **_kw: SimpleNamespace(structured_output=vision_out)))
    monkeypatch.setattr(timestamp_agent, "_build_agent", lambda: (lambda *_a, **_kw: SimpleNamespace(structured_output=ts_out)))
    monkeypatch.setattr(measurement_agent, "_build_agent", lambda: (lambda *_a, **_kw: SimpleNamespace(structured_output=meas_out)))
    monkeypatch.setattr(recipe_agent, "_build_agent", lambda: (lambda *_a, **_kw: SimpleNamespace(structured_output=final_out)))

    orchestrator = MultimodalRecipeOrchestrator(
        audio_agent=audio_agent,
        vision_agent=vision_agent,
        timestamp_agent=timestamp_agent,
        measurement_agent=measurement_agent,
        recipe_agent=recipe_agent,
    )

    recipe = orchestrator.process(
        transcript_text=audio_out.full_transcript,
        frames=[VideoFrameReference(frame_id="frame_0001", timestamp_seconds=1.5, local_path=str(frame_path))],
        language_code="hi-IN",
    )

    assert recipe.title == "Spiced Tadka Base"
    assert recipe.review_required is True
    assert len(recipe.ingredients) == 2
    assert recipe.ingredients[0].supporting_frame_id == "frame_0001"
    assert recipe.steps[0].supporting_frame_ids == ["frame_0001"]
