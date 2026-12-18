"""Audio validation, quantity normalization, and Andaz Meter computation."""

from __future__ import annotations

import os
import re
from typing import Dict, Optional, Tuple

from app.models.recipe import (
    MEDIA_FORMAT_BY_EXTENSION,
    SUPPORTED_AUDIO_EXTENSIONS,
    AndazMeterSummary,
    ExtractedRecipeDraft,
    Ingredient,
    MeasurementStatus,
)

ALLOWED_AUDIO_MIME_TYPES = {
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/vnd.wave",
    "audio/mpeg",
    "audio/mp3",
    "audio/mp4",
    "audio/x-m4a",
    "audio/m4a",
    "audio/aac",
    "audio/flac",
    "audio/x-flac",
    "audio/ogg",
    "application/ogg",
    "audio/amr",
}

VAGUE_PHRASE_PATTERNS = [
    r"\bthoda(\s+sa|\s+si)?\b",
    r"\bthodu(\s+sa)?\b",
    r"\bandaaz(\s+se)?\b",
    r"\bandaz(\s+se)?\b",
    r"\bswad\s+(anusar|mujab|ke\s+hisab\s+se)\b",
    r"\bzarurat\s+ke\s+hisab\s+se\b",
    r"\bjarur\s+mujab\b",
    r"\bto\s+taste\b",
    r"\bas\s+needed\b",
    r"\blittle\s+bit\b",
    r"\bsome\b",
    r"\bapprox\b",
]

NON_STANDARD_UNIT_PATTERNS = [
    r"\bmutthi\b",
    r"\bmuthhi\b",
    r"\bhandful\b",
    r"\bchutki\b",
    r"\bpinch\b",
    r"\bkatori\b",
    r"\bglass\b",
]

SPOKEN_NUMBER_WORDS: Dict[str, str] = {
    "ek": "1",
    "one": "1",
    "be": "2",
    "do": "2",
    "two": "2",
    "tran": "3",
    "teen": "3",
    "three": "3",
    "char": "4",
    "four": "4",
    "paanch": "5",
    "panch": "5",
    "five": "5",
    "aadha": "0.5",
    "ardho": "0.5",
    "ardhu": "0.5",
    "half": "0.5",
    "quarter": "0.25",
    "pa": "0.25",
    "dedh": "1.5",
    "dhai": "2.5",
}

STANDARD_UNIT_ALIASES: Dict[str, str] = {
    "cup": "cup",
    "cups": "cups",
    "chamach": "spoon",
    "chammach": "spoon",
    "chamchi": "teaspoon",
    "spoon": "spoon",
    "spoons": "spoons",
    "tbsp": "tbsp",
    "tablespoon": "tablespoon",
    "tablespoons": "tablespoons",
    "tsp": "tsp",
    "teaspoon": "teaspoon",
    "teaspoons": "teaspoons",
    "gram": "g",
    "grams": "g",
    "g": "g",
    "kg": "kg",
    "ml": "ml",
    "liter": "L",
    "litre": "L",
    "l": "L",
}


class AudioValidationError(ValueError):
    """Raised when uploaded audio fails format or size checks."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def validate_audio_upload(
    filename: str,
    content_type: str,
    file_size_bytes: int,
    max_size_bytes: int,
) -> Tuple[str, str]:
    """Validate audio extension, MIME type, and file size.

    Returns (extension, transcribe_media_format).
    """
    clean_name = os.path.basename(filename or "").strip()
    if not clean_name or "." not in clean_name:
        raise AudioValidationError(
            "INVALID_FILENAME",
            "Please provide an audio filename with a supported extension (wav, mp3, m4a, mp4, flac, ogg, amr).",
        )

    ext = clean_name.rsplit(".", 1)[-1].lower()
    if ext not in SUPPORTED_AUDIO_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_AUDIO_EXTENSIONS.keys()))
        raise AudioValidationError(
            "UNSUPPORTED_AUDIO_FORMAT",
            f"Unsupported audio format '.{ext}'. Supported formats: {supported}.",
        )

    normalized_ct = (content_type or "").split(";")[0].strip().lower()
    if normalized_ct not in ALLOWED_AUDIO_MIME_TYPES:
        raise AudioValidationError(
            "UNSUPPORTED_CONTENT_TYPE",
            f"Unsupported audio content type '{normalized_ct}'.",
        )

    if file_size_bytes <= 0:
        raise AudioValidationError("EMPTY_AUDIO", "The audio file appears to be empty.")

    if file_size_bytes > max_size_bytes:
        max_mb = max_size_bytes // (1024 * 1024)
        raise AudioValidationError(
            "FILE_TOO_LARGE",
            f"Audio file exceeds the maximum allowed size of {max_mb} MB.",
        )

    return ext, MEDIA_FORMAT_BY_EXTENSION[ext]


def analyze_quantity_phrase(phrase: str) -> dict:
    """Analyze a spoken quantity expression without inventing missing measurements.

    Returns a dictionary with:
    - quantity: Optional[str]
    - unit: Optional[str]
    - status: MeasurementStatus value ('explicit', 'estimated', or 'not_specified')
    - original_phrase: str
    - needs_confirmation: bool
    - note: Optional[str]
    """
    raw = (phrase or "").strip()
    lower = raw.lower()

    if not raw:
        return {
            "quantity": None,
            "unit": None,
            "status": MeasurementStatus.NOT_SPECIFIED.value,
            "original_phrase": "",
            "needs_confirmation": True,
            "note": "No quantity spoken; needs user confirmation.",
        }

    # Check explicitly vague phrases first (e.g., "thoda sa", "swad anusar", "zarurat ke hisab se")
    for pattern in VAGUE_PHRASE_PATTERNS:
        if re.search(pattern, lower):
            return {
                "quantity": None,
                "unit": None,
                "status": MeasurementStatus.NOT_SPECIFIED.value,
                "original_phrase": raw,
                "needs_confirmation": True,
                "note": "Traditional approximate expression preserved; confirm exact measure if desired.",
            }

    # Extract numeric or spoken number token
    quantity: Optional[str] = None
    num_match = re.search(r"\b(\d+(?:\.\d+)?(?:/\d+)?)\b", lower)
    if num_match:
        quantity = num_match.group(1)
    else:
        for word, digit in SPOKEN_NUMBER_WORDS.items():
            if re.search(rf"\b{re.escape(word)}\b", lower):
                quantity = digit
                break

    # Check non-standard traditional units (e.g., "do mutthi", "ek chutki", "ek katori")
    for unit_pattern in NON_STANDARD_UNIT_PATTERNS:
        match = re.search(unit_pattern, lower)
        if match:
            unit_token = match.group(0)
            return {
                "quantity": quantity,
                "unit": unit_token,
                "status": MeasurementStatus.ESTIMATED.value,
                "original_phrase": raw,
                "needs_confirmation": True,
                "note": f"Traditional measure '{unit_token}' varies by hand or utensil size; confirm quantity.",
            }

    # Check standardized units
    matched_unit: Optional[str] = None
    for alias, normalized in STANDARD_UNIT_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", lower):
            matched_unit = normalized
            break

    if quantity is not None and matched_unit is not None:
        return {
            "quantity": quantity,
            "unit": matched_unit,
            "status": MeasurementStatus.EXPLICIT.value,
            "original_phrase": raw,
            "needs_confirmation": False,
            "note": None,
        }

    if quantity is not None:
        return {
            "quantity": quantity,
            "unit": None,
            "status": MeasurementStatus.ESTIMATED.value,
            "original_phrase": raw,
            "needs_confirmation": True,
            "note": "Count mentioned without a standard unit; confirm unit.",
        }

    return {
        "quantity": None,
        "unit": None,
        "status": MeasurementStatus.NOT_SPECIFIED.value,
        "original_phrase": raw,
        "needs_confirmation": True,
        "note": "Quantity could not be determined from spoken expression.",
    }


def compute_andaz_meter(ingredients: list[Ingredient]) -> AndazMeterSummary:
    """Compute information-completeness summary for the Andaz Meter.

    This is strictly a measurement-completeness indicator, NOT an AI accuracy score.
    """
    total = len(ingredients)
    if total == 0:
        return AndazMeterSummary(
            explicit_count=0,
            estimated_count=0,
            not_specified_count=0,
            needs_confirmation_count=0,
            total_items=0,
            completeness_label="Awaiting Details",
            summary_note="Add or extract ingredients to view the Andaz Meter breakdown.",
        )

    explicit = sum(1 for item in ingredients if item.status == MeasurementStatus.EXPLICIT)
    estimated = sum(1 for item in ingredients if item.status == MeasurementStatus.ESTIMATED)
    not_specified = sum(1 for item in ingredients if item.status == MeasurementStatus.NOT_SPECIFIED)
    needs_confirmation = sum(1 for item in ingredients if item.needs_confirmation)

    if needs_confirmation == 0:
        label = "Fully Measured"
    elif explicit == 0:
        label = "Pure Traditional Andaaz"
    elif explicit >= needs_confirmation:
        label = "Balanced Explicit & Andaaz"
    else:
        label = "Mostly Traditional Andaaz"

    summary_note = (
        f"{explicit} explicit measurement{'s' if explicit != 1 else ''}, "
        f"{estimated} estimated traditional unit{'s' if estimated != 1 else ''}, and "
        f"{not_specified} unspecified expression{'s' if not_specified != 1 else ''}."
    )

    return AndazMeterSummary(
        explicit_count=explicit,
        estimated_count=estimated,
        not_specified_count=not_specified,
        needs_confirmation_count=needs_confirmation,
        total_items=total,
        completeness_label=label,
        summary_note=summary_note,
    )


def enforce_no_hallucinated_values(draft: ExtractedRecipeDraft) -> ExtractedRecipeDraft:
    """Audit extracted recipe draft to enforce uncertainty rules and step numbering."""
    cleaned_ingredients: list[Ingredient] = []
    for ing in draft.ingredients:
        phrase_analysis = analyze_quantity_phrase(ing.original_phrase) if ing.original_phrase else None

        # If original_phrase clearly contains a vague phrase like "thoda sa",
        # prevent an LLM from silently inventing a concrete quantity in `quantity`.
        if phrase_analysis and phrase_analysis["status"] == MeasurementStatus.NOT_SPECIFIED.value:
            if ing.quantity is not None and ing.status == MeasurementStatus.EXPLICIT:
                ing.estimated_quantity = ing.estimated_quantity or ing.quantity
                ing.estimated_unit = ing.estimated_unit or ing.unit
                ing.quantity = None
                ing.unit = None
                ing.status = MeasurementStatus.NOT_SPECIFIED
                ing.needs_confirmation = True
        elif phrase_analysis and phrase_analysis["status"] == MeasurementStatus.ESTIMATED.value:
            if ing.status == MeasurementStatus.EXPLICIT:
                ing.status = MeasurementStatus.ESTIMATED
                ing.needs_confirmation = True

        if ing.status != MeasurementStatus.EXPLICIT:
            ing.needs_confirmation = True

        cleaned_ingredients.append(ing)

    cleaned_steps = []
    for idx, step in enumerate(draft.steps, start=1):
        step.step = idx
        if step.time_minutes is None:
            step.time_status = MeasurementStatus.NOT_SPECIFIED
        cleaned_steps.append(step)

    any_uncertain = any(i.needs_confirmation for i in cleaned_ingredients) or bool(draft.unclear_notes)
    draft.ingredients = cleaned_ingredients
    draft.steps = cleaned_steps
    draft.review_required = any_uncertain or draft.review_required
    return draft
