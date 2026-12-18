"""Strands Agent @tool definitions for Gujarati/Hindi recipe extraction and validation."""

from __future__ import annotations

import re
from typing import Any, Dict, List

from pydantic import ValidationError
from strands import tool

from app.models.recipe import ExtractedRecipeDraft, MeasurementStatus
from app.utils.validation import (
    analyze_quantity_phrase,
    compute_andaz_meter,
    enforce_no_hallucinated_values,
)

SENSORY_CUE_PATTERNS = [
    r"jab\s+tak\s+[^.,;]+",
    r"jya\s+sudhi\s+[^.,;]+",
    r"achh[aei]\s+colou?r\s+[^.,;]*",
    r"golden\s+brown",
    r"sonehri\s+rang",
    r"khushbu\s+aa(?:ne|ye)",
    r"tel\s+chhut(?:e|ne)",
    r"naram\s+lot",
]

EXPLICIT_TIME_PATTERN = re.compile(
    r"\b(\d+|ek|do|be|tran|teen|char|paanch|das|pandrah|bees)\s*(min|mins|minute|minutes|minit|hour|hours|ghanta|kalak)\b",
    re.IGNORECASE,
)


@tool
def extract_recipe(transcript: str) -> Dict[str, Any]:
    """Analyze a Gujarati/Hindi cooking transcript to surface culinary cues before structuring.

    Args:
        transcript: Verbatim transcript text from Amazon Transcribe.

    Returns:
        Dictionary of detected clauses, explicit time mentions, and sensory cooking cues.
    """
    cleaned = (transcript or "").strip()
    if not cleaned:
        return {
            "status": "empty",
            "clauses": [],
            "explicit_time_mentions": [],
            "sensory_cues": [],
            "guidance": "Transcript is empty; cannot extract recipe.",
        }

    clauses = [part.strip() for part in re.split(r"[।\.\n,;]+", cleaned) if part.strip()]
    time_mentions = [" ".join(match.groups()) for match in EXPLICIT_TIME_PATTERN.finditer(cleaned)]

    sensory_cues: List[str] = []
    for pattern in SENSORY_CUE_PATTERNS:
        for match in re.finditer(pattern, cleaned, re.IGNORECASE):
            phrase = match.group(0).strip()
            if phrase and phrase not in sensory_cues:
                sensory_cues.append(phrase)

    return {
        "status": "analyzed",
        "clause_count": len(clauses),
        "clauses": clauses,
        "explicit_time_mentions": time_mentions,
        "sensory_cues": sensory_cues,
        "guidance": (
            "Preserve original Gujarati/Hindi measurement phrases. Do not invent quantities "
            "or time_minutes unless explicitly stated."
        ),
    }


@tool
def normalize_quantity(text: str) -> Dict[str, Any]:
    """Classify and normalize a spoken quantity expression without inventing missing numbers.

    Args:
        text: Spoken quantity phrase such as 'be cup lot', 'thoda sa namak', or 'do mutthi besan'.

    Returns:
        Normalized measurement metadata with Andaz Meter status and needs_confirmation flag.
    """
    return analyze_quantity_phrase(text)


@tool
def flag_uncertain_values(recipe: Dict[str, Any]) -> Dict[str, Any]:
    """Inspect a candidate recipe dictionary to identify uncertain ingredients and un-timed steps.

    Args:
        recipe: Candidate recipe dictionary containing 'ingredients' and 'steps'.

    Returns:
        Summary of uncertain items, suggested unclear_notes, and Andaz Meter preview.
    """
    ingredients_raw = recipe.get("ingredients") or []
    steps_raw = recipe.get("steps") or []

    uncertain_ingredients: List[Dict[str, Any]] = []
    unclear_notes: List[str] = []

    for item in ingredients_raw:
        if not isinstance(item, dict):
            continue
        name = item.get("name", "Unknown ingredient")
        phrase = item.get("original_phrase", "")
        status = str(item.get("status", MeasurementStatus.NOT_SPECIFIED.value)).lower()
        quantity = item.get("quantity")

        phrase_check = analyze_quantity_phrase(phrase) if phrase else None
        is_uncertain = (
            status != MeasurementStatus.EXPLICIT.value
            or quantity is None
            or (phrase_check is not None and phrase_check["needs_confirmation"])
        )
        if is_uncertain:
            uncertain_ingredients.append(
                {
                    "name": name,
                    "original_phrase": phrase,
                    "recommended_status": (
                        phrase_check["status"] if phrase_check else MeasurementStatus.NOT_SPECIFIED.value
                    ),
                }
            )
            unclear_notes.append(
                f"Confirm measurement for '{name}'"
                + (f" (spoken: '{phrase}')" if phrase else "")
                + "."
            )

    untimed_steps: List[int] = []
    for idx, step in enumerate(steps_raw, start=1):
        if isinstance(step, dict) and step.get("time_minutes") is None:
            untimed_steps.append(step.get("step", idx))

    return {
        "uncertain_ingredients": uncertain_ingredients,
        "untimed_steps": untimed_steps,
        "unclear_notes": unclear_notes,
        "review_required": bool(uncertain_ingredients or untimed_steps),
    }


@tool
def validate_recipe(recipe: Dict[str, Any]) -> Dict[str, Any]:
    """Strictly validate a structured recipe dictionary against the Andaaz Se Pydantic schema.

    Args:
        recipe: Structured recipe dictionary ready for final validation.

    Returns:
        Validation result containing 'valid' boolean, cleaned recipe, Andaz Meter preview, or errors.
    """
    try:
        draft = ExtractedRecipeDraft.model_validate(recipe)
        cleaned = enforce_no_hallucinated_values(draft)
        andaz = compute_andaz_meter(cleaned.ingredients)
        return {
            "valid": True,
            "recipe": cleaned.model_dump(mode="json"),
            "andaz_meter": andaz.model_dump(mode="json"),
            "errors": [],
        }
    except ValidationError as exc:
        return {
            "valid": False,
            "recipe": None,
            "errors": [err["msg"] for err in exc.errors()],
        }
