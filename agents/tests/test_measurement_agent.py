"""Unit tests for deterministic MeasurementAgent density math and confidence rules."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from agents.measurement_agent.agent import MeasurementAgent
from agents.measurement_agent.tools import (
    calculate_ingredient_measurement,
    compute_weight_from_volume,
)
from agents.shared.schemas import (
    AudioAgentOutput,
    AudioIngredientMention,
    MeasurementAgentOutput,
    MeasurementConfidence,
)


def test_weight_formula_volume_times_density():
    # Weight (g) = Volume (ml) * Density (g/ml)
    assert compute_weight_from_volume(10.0, 0.92) == 9.2
    assert compute_weight_from_volume(5.0, 1.20) == 6.0


@pytest.mark.parametrize(
    ("ingredient", "phrase", "expected_confidence"),
    [
        ("Salt", "A little salt", MeasurementConfidence.AMBIGUOUS),
        ("Turmeric", "One spoon turmeric", MeasurementConfidence.ESTIMATED),
        ("Coriander", "A handful of coriander", MeasurementConfidence.ESTIMATED),
        ("Milk", "A splash of milk", MeasurementConfidence.ESTIMATED),
        ("Pepper", "A pinch of pepper", MeasurementConfidence.ESTIMATED),
        ("Cooking oil", "A little cooking oil", MeasurementConfidence.AMBIGUOUS),
        ("Water", "200 ml water", MeasurementConfidence.MEASURED),
    ],
)
def test_calculate_ingredient_measurement_examples(ingredient, phrase, expected_confidence):
    res = calculate_ingredient_measurement(ingredient, phrase)
    assert res["confidence"] == expected_confidence.value
    assert res["estimated_volume_ml_min"] is not None
    assert res["estimated_weight_g_min"] is not None
    assert res["density_g_per_ml"] > 0

    # Verify Weight (g) = Volume (ml) * Density (g/ml) holds deterministically
    expected_min_g = round(res["estimated_volume_ml_min"] * res["density_g_per_ml"], 2)
    assert res["estimated_weight_g_min"] == expected_min_g

    if expected_confidence != MeasurementConfidence.MEASURED:
        assert res["needs_user_confirmation"] is True


def test_spoon_size_uncertainty_distinguishes_generic_spoon_vs_teaspoon():
    generic = calculate_ingredient_measurement("Turmeric", "One spoon turmeric")
    tsp = calculate_ingredient_measurement("Turmeric", "One teaspoon turmeric")
    assert generic["estimated_volume_ml_max"] > generic["estimated_volume_ml_min"]
    assert generic["confidence"] == MeasurementConfidence.ESTIMATED.value
    assert tsp["confidence"] == MeasurementConfidence.MEASURED.value


def test_measurement_agent_run_with_stubbed_agent(monkeypatch):
    audio_out = AudioAgentOutput(
        language_code="hi-IN",
        full_transcript="A little salt and one spoon turmeric.",
        ingredients=[
            AudioIngredientMention(ingredient_name="Salt", spoken_quantity_phrase="A little salt", is_vague=True),
            AudioIngredientMention(ingredient_name="Turmeric", spoken_quantity_phrase="One spoon turmeric", is_vague=True),
        ],
    )
    computed = [
        calculate_ingredient_measurement("Salt", "A little salt"),
        calculate_ingredient_measurement("Turmeric", "One spoon turmeric"),
    ]
    expected = MeasurementAgentOutput.model_validate({"measurements": computed})

    m_agent = MeasurementAgent()
    monkeypatch.setattr(
        m_agent,
        "_build_agent",
        lambda: (lambda _prompt, structured_output_model=None: SimpleNamespace(structured_output=expected)),
    )

    result = m_agent.run(audio_output=audio_out)
    assert len(result.measurements) == 2
    assert result.measurements[0].confidence == MeasurementConfidence.AMBIGUOUS
    assert result.measurements[1].confidence == MeasurementConfidence.ESTIMATED
