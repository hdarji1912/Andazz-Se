"""Unit tests for audio validation, quantity uncertainty, and Andaz Meter."""

import pytest

from app.models.recipe import (
    CookingStep,
    ExtractedRecipeDraft,
    Ingredient,
    MeasurementStatus,
    SupportedLanguage,
)
from app.utils.validation import (
    AudioValidationError,
    analyze_quantity_phrase,
    compute_andaz_meter,
    enforce_no_hallucinated_values,
    validate_audio_upload,
)


@pytest.mark.parametrize(
    ("phrase", "expected_qty", "expected_unit", "expected_status", "expected_confirm"),
    [
        ("Add two cups of wheat flour.", "2", "cups", MeasurementStatus.EXPLICIT.value, False),
        ("Thoda sa namak.", None, None, MeasurementStatus.NOT_SPECIFIED.value, True),
        ("Do mutthi besan.", "2", "mutthi", MeasurementStatus.ESTIMATED.value, True),
        ("Ek chamach tel.", "1", "spoon", MeasurementStatus.EXPLICIT.value, False),
        ("Zarurat ke hisab se pani.", None, None, MeasurementStatus.NOT_SPECIFIED.value, True),
        ("be cup ghau no lot", "2", "cup", MeasurementStatus.EXPLICIT.value, False),
        ("thodu haldar", None, None, MeasurementStatus.NOT_SPECIFIED.value, True),
    ],
)
def test_analyze_quantity_phrases(
    phrase: str,
    expected_qty: str | None,
    expected_unit: str | None,
    expected_status: str,
    expected_confirm: bool,
):
    result = analyze_quantity_phrase(phrase)
    assert result["quantity"] == expected_qty
    assert result["unit"] == expected_unit
    assert result["status"] == expected_status
    assert result["needs_confirmation"] is expected_confirm
    assert result["original_phrase"] == phrase


def test_missing_quantities_and_times_are_never_invented():
    # Simulate an LLM erroneously marking "thoda sa namak" as explicit 1 tsp
    draft = ExtractedRecipeDraft(
        title="Gujarati Thepla",
        source_language=SupportedLanguage.GUJARATI,
        ingredients=[
            Ingredient(
                name="Wheat flour",
                quantity="2",
                unit="cups",
                status=MeasurementStatus.EXPLICIT,
                original_phrase="be cup lot",
            ),
            Ingredient(
                name="Salt",
                quantity="1",
                unit="tsp",
                status=MeasurementStatus.EXPLICIT,
                original_phrase="thoda sa namak",
            ),
            Ingredient(
                name="Besan",
                quantity="2",
                unit="mutthi",
                status=MeasurementStatus.EXPLICIT,
                original_phrase="do mutthi besan",
            ),
        ],
        steps=[
            CookingStep(
                step=1,
                instruction="Roast until golden colour appears.",
                time_minutes=None,
                visual_or_sensory_cue="Jab tak achha colour aa jaye",
                original_phrase="jab tak achha colour aa jaye",
            )
        ],
    )

    cleaned = enforce_no_hallucinated_values(draft)

    # Explicit wheat flour stays explicit
    assert cleaned.ingredients[0].status == MeasurementStatus.EXPLICIT
    assert cleaned.ingredients[0].quantity == "2"

    # Vague "thoda sa namak" is stripped back to missing quantity and flagged
    assert cleaned.ingredients[1].status == MeasurementStatus.NOT_SPECIFIED
    assert cleaned.ingredients[1].quantity is None
    assert cleaned.ingredients[1].estimated_quantity == "1"
    assert cleaned.ingredients[1].needs_confirmation is True

    # Traditional "do mutthi besan" is downgraded to estimated & needs confirmation
    assert cleaned.ingredients[2].status == MeasurementStatus.ESTIMATED
    assert cleaned.ingredients[2].needs_confirmation is True

    # Cooking step time remains None
    assert cleaned.steps[0].time_minutes is None
    assert cleaned.steps[0].time_status == MeasurementStatus.NOT_SPECIFIED
    assert cleaned.review_required is True


def test_andaz_meter_computation():
    ingredients = [
        Ingredient(name="Wheat flour", quantity="2", unit="cups", status=MeasurementStatus.EXPLICIT),
        Ingredient(name="Turmeric", quantity=None, unit=None, status=MeasurementStatus.NOT_SPECIFIED, original_phrase="thodu haldar"),
        Ingredient(name="Besan", quantity="2", unit="mutthi", status=MeasurementStatus.ESTIMATED, original_phrase="do mutthi besan"),
        Ingredient(name="Oil", quantity="2", unit="spoons", status=MeasurementStatus.EXPLICIT),
    ]
    meter = compute_andaz_meter(ingredients)
    assert meter.explicit_count == 2
    assert meter.estimated_count == 1
    assert meter.not_specified_count == 1
    assert meter.needs_confirmation_count == 2
    assert meter.total_items == 4
    assert meter.completeness_label == "Balanced Explicit & Andaaz"
    assert "%" not in meter.summary_note


@pytest.mark.parametrize(
    ("filename", "content_type", "expected_format"),
    [
        ("thepla.wav", "audio/wav", "wav"),
        ("dal.mp3", "audio/mpeg", "mp3"),
        ("voice.m4a", "audio/mp4", "m4a"),
        ("memo.ogg", "audio/ogg", "ogg"),
        ("clip.flac", "audio/flac", "flac"),
    ],
)
def test_validate_audio_upload_accepts_supported_formats(filename, content_type, expected_format):
    ext, media_format = validate_audio_upload(
        filename=filename,
        content_type=content_type,
        file_size_bytes=1024 * 50,
        max_size_bytes=25 * 1024 * 1024,
    )
    assert ext == expected_format
    assert media_format == expected_format


def test_validate_audio_upload_rejects_invalid_inputs():
    with pytest.raises(AudioValidationError) as exc_info:
        validate_audio_upload("notes.txt", "text/plain", 500, 1024 * 1024)
    assert exc_info.value.code == "UNSUPPORTED_AUDIO_FORMAT"

    with pytest.raises(AudioValidationError) as exc_info2:
        validate_audio_upload("huge.wav", "audio/wav", 30 * 1024 * 1024, 25 * 1024 * 1024)
    assert exc_info2.value.code == "FILE_TOO_LARGE"

    with pytest.raises(AudioValidationError) as exc_info3:
        validate_audio_upload("empty.wav", "audio/wav", 0, 25 * 1024 * 1024)
    assert exc_info3.value.code == "EMPTY_AUDIO"
