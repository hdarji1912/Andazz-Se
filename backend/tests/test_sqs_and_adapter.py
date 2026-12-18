"""Tests for SQS async dispatch, worker SQS event parsing, and MultimodalBackendAdapter."""

from __future__ import annotations

import json
from types import SimpleNamespace

from agents.shared.schemas import (
    MeasurementConfidence,
    MultimodalRecipeIngredient,
    MultimodalRecipeResult,
    MultimodalRecipeStep,
)

from app.config import Settings
from app.models.recipe import MeasurementStatus, ProcessRecipeRequest, SupportedLanguage
from app.routes.recipes import _invoke_async_worker
from app.services.multimodal_adapter import MultimodalBackendAdapter
from app.worker import lambda_handler


def test_invoke_async_worker_sends_sqs_message_when_queue_configured(monkeypatch):
    sent_messages = []

    class FakeSqsClient:
        def send_message(self, QueueUrl, MessageBody):
            sent_messages.append({"QueueUrl": QueueUrl, "MessageBody": MessageBody})
            return {"MessageId": "msg-1"}

    monkeypatch.setattr("app.routes.recipes.boto3.client", lambda svc, region_name=None: FakeSqsClient())

    settings = Settings(
        aws_region="ap-south-1",
        sqs_queue_url="https://sqs.ap-south-1.amazonaws.com/123456789012/andaaz-se-dev-recipe-queue",
    )
    payload = ProcessRecipeRequest(
        recipe_id="rec-12345678",
        s3_key="uploads/family-kitchen/rec-12345678.wav",
        language=SupportedLanguage.GUJARATI,
        owner_id="family-kitchen",
    )

    _invoke_async_worker(settings=settings, payload=payload, background_tasks=SimpleNamespace(), pipeline=SimpleNamespace())

    assert len(sent_messages) == 1
    assert sent_messages[0]["QueueUrl"] == settings.sqs_queue_url
    parsed = json.loads(sent_messages[0]["MessageBody"])
    assert parsed["recipe_id"] == "rec-12345678"
    assert parsed["language"] == "gu-IN"


def test_worker_lambda_handler_processes_sqs_records(monkeypatch):
    ran_calls = []

    class FakePipeline:
        def __init__(self, settings=None):
            self.db = SimpleNamespace(get_recipe=lambda _id: None)

        def run(self, recipe_id, owner_id, s3_key, language):
            ran_calls.append(
                {
                    "recipe_id": recipe_id,
                    "owner_id": owner_id,
                    "s3_key": s3_key,
                    "language": language,
                }
            )

    monkeypatch.setattr("app.worker.RecipePipeline", FakePipeline)

    event = {
        "Records": [
            {
                "eventSource": "aws:sqs",
                "messageId": "msg-101",
                "body": json.dumps(
                    {
                        "recipe_id": "rec-99999999",
                        "owner_id": "nani-kitchen",
                        "s3_key": "uploads/nani-kitchen/rec-99999999.wav",
                        "language": "hi-IN",
                    }
                ),
            }
        ]
    }

    res = lambda_handler(event, None)
    assert res == {"batchItemFailures": []}
    assert len(ran_calls) == 1
    assert ran_calls[0]["recipe_id"] == "rec-99999999"
    assert ran_calls[0]["language"] == SupportedLanguage.HINDI


def test_multimodal_backend_adapter_maps_to_andaz_meter():
    fake_mm_result = MultimodalRecipeResult(
        title="Gujarati Dal Dhokli",
        source_language="gu-IN",
        original_transcript="Ek chamach haldar ane thodu mithu.",
        ingredients=[
            MultimodalRecipeIngredient(
                name="Turmeric",
                original_phrase="ek chamach haldar",
                confidence=MeasurementConfidence.ESTIMATED,
                estimated_weight_g_min=3.1,
                estimated_weight_g_max=9.3,
                assumption_explanation="Indian spoon varies 5-15 ml.",
                needs_user_confirmation=True,
            ),
            MultimodalRecipeIngredient(
                name="Salt",
                original_phrase="thodu mithu",
                confidence=MeasurementConfidence.AMBIGUOUS,
                needs_user_confirmation=True,
            ),
        ],
        steps=[
            MultimodalRecipeStep(
                step=1,
                instruction="Add turmeric and salt to boiling dal.",
                original_spoken_instruction="Ek chamach haldar ane thodu mithu.",
                visual_evidence="Spoon adding turmeric at 4.0s",
            )
        ],
        review_required=True,
        notes=["Confirm salt to taste."],
    )

    fake_orchestrator = SimpleNamespace(process=lambda **_kwargs: fake_mm_result)
    adapter = MultimodalBackendAdapter(orchestrator=fake_orchestrator)

    draft, meter, raw = adapter.extract_to_backend_models(
        transcript_text="Ek chamach haldar ane thodu mithu.",
        language=SupportedLanguage.GUJARATI,
    )

    assert raw.title == "Gujarati Dal Dhokli"
    assert draft.ingredients[0].status == MeasurementStatus.ESTIMATED
    assert draft.ingredients[1].status == MeasurementStatus.NOT_SPECIFIED
    assert meter.estimated_count == 1
    assert meter.not_specified_count == 1
    assert meter.needs_confirmation_count == 2
