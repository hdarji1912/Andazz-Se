"""Deterministic Python calculation tools for MeasurementAgent."""

from __future__ import annotations

import re
from typing import Any, Dict, Optional

from strands import tool

from agents.measurement_agent.ingredient_density import (
    SPOKEN_VOLUME_RANGES_ML,
    get_density_for_ingredient,
)
from agents.shared.exceptions import MeasurementConversionError
from agents.shared.schemas import MeasurementConfidence, StandardizedMeasurement

SPOKEN_NUMBERS: Dict[str, float] = {
    "a": 1.0,
    "an": 1.0,
    "one": 1.0,
    "ek": 1.0,
    "two": 2.0,
    "be": 2.0,
    "do": 2.0,
    "three": 3.0,
    "tran": 3.0,
    "teen": 3.0,
    "four": 4.0,
    "char": 4.0,
    "half": 0.5,
    "aadha": 0.5,
    "ardho": 0.5,
}

EXACT_STANDARD_UNITS = {"teaspoon", "tsp", "tablespoon", "tbsp", "cup", "cups"}


def compute_weight_from_volume(volume_ml: float, density_g_per_ml: float) -> float:
    """Deterministic formula: Weight (g) = Volume (ml) * Density (g/ml)."""
    if volume_ml < 0 or density_g_per_ml <= 0:
        raise MeasurementConversionError(
            "INVALID_MEASUREMENT_INPUT",
            "Volume must be >= 0 ml and density must be > 0 g/ml.",
        )
    return round(volume_ml * density_g_per_ml, 2)


def _extract_multiplier(phrase_lower: str) -> float:
    num_match = re.search(r"\b(\d+(?:\.\d+)?)\b", phrase_lower)
    if num_match:
        return float(num_match.group(1))
    for word, val in SPOKEN_NUMBERS.items():
        if re.search(rf"\b{re.escape(word)}\b", phrase_lower):
            return val
    return 1.0


@tool
def lookup_ingredient_density(ingredient_name: str) -> Dict[str, Any]:
    """Look up culinary density (g/ml) for an ingredient name.

    Args:
        ingredient_name: Ingredient name such as 'turmeric', 'salt', 'cooking oil', or 'coriander'.

    Returns:
        Dictionary with density_g_per_ml and note.
    """
    density, note = get_density_for_ingredient(ingredient_name)
    return {"ingredient_name": ingredient_name, "density_g_per_ml": density, "note": note}


@tool
def calculate_ingredient_measurement(
    ingredient_name: str,
    spoken_phrase: str,
    visual_clue: Optional[str] = None,
) -> Dict[str, Any]:
    """Deterministically convert a spoken/visual cooking quantity into ml, grams, tsp, and tbsp ranges.

    Uses Weight (g) = Volume (ml) * Density (g/ml) and honors spoon/container uncertainty.

    Args:
        ingredient_name: Name of the ingredient (e.g. 'Salt', 'Turmeric', 'Milk').
        spoken_phrase: Original spoken quantity phrase (e.g. 'a little salt', 'one spoon turmeric').
        visual_clue: Optional visual container clue from VisionAgent (e.g. 'small teaspoon').

    Returns:
        Dictionary matching StandardizedMeasurement fields.
    """
    phrase = (spoken_phrase or "").strip()
    lower = f"{phrase} {visual_clue or ''}".lower()
    density, density_note = get_density_for_ingredient(ingredient_name)

    # Check direct grams or ml first
    gram_match = re.search(r"\b(\d+(?:\.\d+)?)\s*(g|gm|grams?)\b", lower)
    if gram_match:
        grams = float(gram_match.group(1))
        vol_ml = round(grams / density, 2)
        tsp = round(vol_ml / 5.0, 2)
        tbsp = round(vol_ml / 15.0, 2)
        return StandardizedMeasurement(
            ingredient_name=ingredient_name,
            original_phrase=phrase,
            confidence=MeasurementConfidence.MEASURED,
            estimated_volume_ml_min=vol_ml,
            estimated_volume_ml_max=vol_ml,
            estimated_weight_g_min=grams,
            estimated_weight_g_max=grams,
            teaspoons_range=f"{tsp:.2f} tsp",
            tablespoons_range=f"{tbsp:.2f} tbsp",
            density_g_per_ml=density,
            assumption_explanation=f"Explicit gram measurement provided. {density_note}",
            needs_user_confirmation=False,
        ).model_dump(mode="json")

    ml_match = re.search(r"\b(\d+(?:\.\d+)?)\s*(ml|milliliters?)\b", lower)
    if ml_match:
        vol_ml = float(ml_match.group(1))
        grams = compute_weight_from_volume(vol_ml, density)
        return StandardizedMeasurement(
            ingredient_name=ingredient_name,
            original_phrase=phrase,
            confidence=MeasurementConfidence.MEASURED,
            estimated_volume_ml_min=vol_ml,
            estimated_volume_ml_max=vol_ml,
            estimated_weight_g_min=grams,
            estimated_weight_g_max=grams,
            teaspoons_range=f"{round(vol_ml / 5.0, 2):.2f} tsp",
            tablespoons_range=f"{round(vol_ml / 15.0, 2):.2f} tbsp",
            density_g_per_ml=density,
            assumption_explanation=f"Explicit ml measurement provided. {density_note}",
            needs_user_confirmation=False,
        ).model_dump(mode="json")

    # Match spoken volume/container tokens
    matched_unit: Optional[str] = None
    for unit_key in SPOKEN_VOLUME_RANGES_ML:
        if re.search(rf"\b{re.escape(unit_key)}\b", lower):
            matched_unit = unit_key
            break

    if matched_unit is None:
        # Fully vague / unspecified phrase without unit token (e.g. "to taste", "andaaz se")
        return StandardizedMeasurement(
            ingredient_name=ingredient_name,
            original_phrase=phrase,
            confidence=MeasurementConfidence.AMBIGUOUS,
            estimated_volume_ml_min=None,
            estimated_volume_ml_max=None,
            estimated_weight_g_min=None,
            estimated_weight_g_max=None,
            teaspoons_range=None,
            tablespoons_range=None,
            density_g_per_ml=density,
            assumption_explanation=(
                f"No measurable volume unit detected in '{phrase}'. "
                "Cannot assign an exact measurement without user confirmation."
            ),
            needs_user_confirmation=True,
        ).model_dump(mode="json")

    min_ml_unit, max_ml_unit, unit_note = SPOKEN_VOLUME_RANGES_ML[matched_unit]
    multiplier = _extract_multiplier(phrase.lower())
    has_numeric = bool(re.search(r"\b(\d+|one|ek|two|be|do|three|tran|teen|four|char|half|aadha|ardho)\b", phrase.lower()))

    vol_min = round(min_ml_unit * multiplier, 2)
    vol_max = round(max_ml_unit * multiplier, 2)
    weight_min = compute_weight_from_volume(vol_min, density)
    weight_max = compute_weight_from_volume(vol_max, density)

    tsp_min = round(vol_min / 5.0, 2)
    tsp_max = round(vol_max / 5.0, 2)
    tbsp_min = round(vol_min / 15.0, 2)
    tbsp_max = round(vol_max / 15.0, 2)

    if matched_unit in EXACT_STANDARD_UNITS and has_numeric:
        confidence = MeasurementConfidence.MEASURED
        needs_confirm = False
    elif matched_unit in {"little", "thoda", "thodu", "splash", "pinch", "chutki"}:
        confidence = MeasurementConfidence.AMBIGUOUS if matched_unit in {"little", "thoda", "thodu"} else MeasurementConfidence.ESTIMATED
        needs_confirm = True
    else:
        confidence = MeasurementConfidence.ESTIMATED
        needs_confirm = True

    return StandardizedMeasurement(
        ingredient_name=ingredient_name,
        original_phrase=phrase,
        confidence=confidence,
        estimated_volume_ml_min=vol_min,
        estimated_volume_ml_max=vol_max,
        estimated_weight_g_min=weight_min,
        estimated_weight_g_max=weight_max,
        teaspoons_range=f"{tsp_min:g}-{tsp_max:g} tsp" if tsp_min != tsp_max else f"{tsp_min:g} tsp",
        tablespoons_range=f"{tbsp_min:g}-{tbsp_max:g} tbsp" if tbsp_min != tbsp_max else f"{tbsp_min:g} tbsp",
        density_g_per_ml=density,
        assumption_explanation=f"{unit_note} {density_note}",
        needs_user_confirmation=needs_confirm,
    ).model_dump(mode="json")
