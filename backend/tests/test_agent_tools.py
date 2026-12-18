"""Tests for Strands Agent tools and structured recipe output validation."""

from types import SimpleNamespace

from app.agents.recipe_agent import RecipeAgentService
from app.agents.tools import (
    extract_recipe,
    flag_uncertain_values,
    normalize_quantity,
    validate_recipe,
)
from app.models.recipe import (
    CookingStep,
    ExtractedRecipeDraft,
    Ingredient,
    MeasurementStatus,
    SupportedLanguage,
)


def test_strands_tools_hindi_gujarati_mixed():
    transcript = (
        "Be cup ghau no lot lo, do mutthi besan milao, thoda sa namak "
        "aur ek chamach tel daal ke jab tak achha colour aa jaye tab tak bhuno."
    )

    extracted = extract_recipe(transcript)
    assert extracted["status"] == "analyzed"
    assert extracted["clause_count"] >= 1
    assert any("colour" in cue.lower() for cue in extracted["sensory_cues"])

    q1 = normalize_quantity("do mutthi besan")
    assert q1["status"] == "estimated"
    assert q1["needs_confirmation"] is True

    q2 = normalize_quantity("thoda sa namak")
    assert q2["status"] == "not_specified"
    assert q2["quantity"] is None

    candidate = {
        "title": "Mixed Gujarati-Hindi Besan Thepla",
        "source_language": "gu-IN",
        "ingredients": [
            {
                "name": "Wheat flour",
                "quantity": "2",
                "unit": "cups",
                "status": "explicit",
                "original_phrase": "Be cup ghau no lot",
            },
            {
                "name": "Besan",
                "quantity": "2",
                "unit": "mutthi",
                "status": "estimated",
                "original_phrase": "do mutthi besan",
            },
            {
                "name": "Salt",
                "quantity": None,
                "unit": None,
                "status": "not_specified",
                "original_phrase": "thoda sa namak",
            },
            {
                "name": "Oil",
                "quantity": "1",
                "unit": "spoon",
                "status": "explicit",
                "original_phrase": "ek chamach tel",
            },
        ],
        "steps": [
            {
                "step": 1,
                "instruction": "Roast until a nice golden color appears.",
                "time_minutes": None,
                "visual_or_sensory_cue": "Jab tak achha colour aa jaye",
                "original_phrase": "jab tak achha colour aa jaye",
            }
        ],
    }

    flagged = flag_uncertain_values(candidate)
    assert flagged["review_required"] is True
    assert len(flagged["uncertain_ingredients"]) == 2
    assert flagged["untimed_steps"] == [1]

    validated = validate_recipe(candidate)
    assert validated["valid"] is True
    assert validated["andaz_meter"]["explicit_count"] == 2
    assert validated["andaz_meter"]["estimated_count"] == 1
    assert validated["andaz_meter"]["not_specified_count"] == 1


def test_recipe_agent_service_with_stubbed_agent(monkeypatch):
    service = RecipeAgentService()

    expected_draft = ExtractedRecipeDraft(
        title="Hindi Dal Tadka",
        source_language=SupportedLanguage.HINDI,
        ingredients=[
            Ingredient(
                name="Toor dal",
                quantity="1",
                unit="katori",
                status=MeasurementStatus.ESTIMATED,
                original_phrase="ek katori toor dal",
            ),
            Ingredient(
                name="Ghee",
                quantity="1",
                unit="spoon",
                status=MeasurementStatus.EXPLICIT,
                original_phrase="ek chamach ghee",
            ),
            Ingredient(
                name="Salt",
                quantity=None,
                unit=None,
                status=MeasurementStatus.NOT_SPECIFIED,
                original_phrase="thoda sa namak",
            ),
        ],
        steps=[
            CookingStep(
                step=1,
                instruction="Boil washed toor dal with water as needed.",
                time_minutes=None,
                original_phrase="zarurat ke hisab se pani",
            ),
            CookingStep(
                step=2,
                instruction="Temper with cumin in ghee until fragrant.",
                time_minutes=None,
                visual_or_sensory_cue="Khushbu aane tak",
            ),
        ],
        unclear_notes=["Confirm exact bowl size for 'ek katori toor dal'."],
    )

    class FakeAgent:
        def __call__(self, prompt, structured_output_model=None):
            assert "ek katori toor dal" in prompt.lower()
            assert structured_output_model is ExtractedRecipeDraft
            return SimpleNamespace(structured_output=expected_draft)

    monkeypatch.setattr(service, "_build_agent", lambda: FakeAgent())

    draft, meter = service.extract_structured_recipe(
        transcript="Ek katori toor dal dho ke zarurat ke hisab se pani aur thoda sa namak daal ke ubaalo, phir ek chamach ghee mein tadka lagao.",
        source_language=SupportedLanguage.HINDI,
    )

    assert draft.title == "Hindi Dal Tadka"
    assert draft.source_language == SupportedLanguage.HINDI
    assert meter.explicit_count == 1
    assert meter.estimated_count == 1
    assert meter.not_specified_count == 1
    assert meter.needs_confirmation_count == 2
