"""FastAPI API & end-to-end pipeline tests using moto S3 + DynamoDB."""

from __future__ import annotations

import json
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.agents.recipe_agent import RecipeAgentService
from app.config import get_settings
from app.dependencies import get_db_service, get_pipeline, get_s3_service
from app.main import create_app
from app.models.recipe import (
    CookingStep,
    ExtractedRecipeDraft,
    Ingredient,
    MeasurementStatus,
    ProcessingStatus,
    SupportedLanguage,
)
from app.services.dynamodb_service import DynamoDBService
from app.services.pipeline import RecipePipeline
from app.services.s3_service import S3Service
from app.services.transcribe_service import TranscribeService


class StubTranscribeClient:
    """Test double for boto3 Transcribe client writing real transcript JSON to moto S3."""

    def __init__(self, s3_client, bucket: str, transcript_text: str, should_fail: bool = False):
        self.s3_client = s3_client
        self.bucket = bucket
        self.transcript_text = transcript_text
        self.should_fail = should_fail
        self.jobs = {}

    def start_transcription_job(self, **kwargs):
        job_name = kwargs["TranscriptionJobName"]
        output_key = kwargs["OutputKey"]
        self.jobs[job_name] = output_key
        if not self.should_fail:
            payload = {
                "jobName": job_name,
                "results": {"transcripts": [{"transcript": self.transcript_text}]},
            }
            self.s3_client.put_object(
                Bucket=self.bucket,
                Key=output_key,
                Body=json.dumps(payload).encode("utf-8"),
                ContentType="application/json",
            )
        return {"TranscriptionJob": {"TranscriptionJobName": job_name}}

    def get_transcription_job(self, TranscriptionJobName: str):
        if self.should_fail:
            return {
                "TranscriptionJob": {
                    "TranscriptionJobName": TranscriptionJobName,
                    "TranscriptionJobStatus": "FAILED",
                    "FailureReason": "Unsupported audio stream",
                }
            }
        return {
            "TranscriptionJob": {
                "TranscriptionJobName": TranscriptionJobName,
                "TranscriptionJobStatus": "COMPLETED",
            }
        }


def build_test_client(aws_resources, transcript_text: str, transcribe_should_fail: bool = False):
    settings = aws_resources["settings"]
    s3_client = aws_resources["s3"]
    table = aws_resources["table"]

    s3_service = S3Service(settings=settings, client=s3_client)
    db_service = DynamoDBService(settings=settings, table=table)
    transcribe_client = StubTranscribeClient(
        s3_client=s3_client,
        bucket=settings.s3_bucket_name,
        transcript_text=transcript_text,
        should_fail=transcribe_should_fail,
    )
    transcribe_service = TranscribeService(
        settings=settings,
        client=transcribe_client,
        s3_service=s3_service,
    )

    agent_service = RecipeAgentService(settings=settings)
    draft_fixture = ExtractedRecipeDraft(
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
                name="Turmeric",
                quantity=None,
                unit=None,
                status=MeasurementStatus.NOT_SPECIFIED,
                original_phrase="thodu haldar",
            ),
            Ingredient(
                name="Besan",
                quantity="2",
                unit="mutthi",
                status=MeasurementStatus.ESTIMATED,
                original_phrase="do mutthi besan",
            ),
        ],
        steps=[
            CookingStep(
                step=1,
                instruction="Knead soft dough and roast until golden spots appear.",
                time_minutes=None,
                visual_or_sensory_cue="Jab tak achha colour aa jaye",
                original_phrase="jab tak achha colour aa jaye",
            )
        ],
        unclear_notes=["Confirm turmeric quantity ('thodu haldar')."],
    )
    agent_service._build_agent = lambda: (
        lambda _prompt, structured_output_model=None: SimpleNamespace(structured_output=draft_fixture)
    )

    pipeline = RecipePipeline(
        settings=settings,
        s3_service=s3_service,
        transcribe_service=transcribe_service,
        db_service=db_service,
        agent_service=agent_service,
    )

    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_s3_service] = lambda: s3_service
    app.dependency_overrides[get_db_service] = lambda: db_service
    app.dependency_overrides[get_pipeline] = lambda: pipeline

    return TestClient(app), s3_client, settings


def test_health_endpoint(aws_resources):
    client, _, _ = build_test_client(aws_resources, "")
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["status"] == "healthy"


def test_end_to_end_audio_to_recipe_workflow(aws_resources):
    transcript = "Be cup lot, thodu haldar, do mutthi besan nakhine jab tak achha colour aa jaye tya sudhi seko."
    client, s3_client, settings = build_test_client(aws_resources, transcript)

    # 1. Request pre-signed S3 URL
    upload_res = client.post(
        "/upload-url",
        json={
            "filename": "thepla.wav",
            "content_type": "audio/wav",
            "file_size_bytes": 12000,
            "language": "gu-IN",
            "owner_id": "dadi-kitchen",
        },
    )
    assert upload_res.status_code == 201
    upload_data = upload_res.json()["data"]
    recipe_id = upload_data["recipe_id"]
    s3_key = upload_data["s3_key"]
    assert upload_data["status"] == ProcessingStatus.UPLOADING.value

    # 2. Simulate direct browser upload to S3
    s3_client.put_object(
        Bucket=settings.s3_bucket_name,
        Key=s3_key,
        Body=b"RIFF....WAVEfmt ",
        ContentType="audio/wav",
    )

    # 3. Trigger async processing (runs BackgroundTasks synchronously inside TestClient)
    proc_res = client.post(
        "/recipes/process",
        json={
            "recipe_id": recipe_id,
            "s3_key": s3_key,
            "language": "gu-IN",
            "owner_id": "dadi-kitchen",
        },
    )
    assert proc_res.status_code == 202

    # Idempotent repeat call must not fail or create duplicate recipes
    dup_res = client.post(
        "/recipes/process",
        json={
            "recipe_id": recipe_id,
            "s3_key": s3_key,
            "language": "gu-IN",
            "owner_id": "dadi-kitchen",
        },
    )
    assert dup_res.status_code == 202

    # 4. Poll status -> READY
    status_res = client.get(f"/recipes/{recipe_id}/status")
    assert status_res.status_code == 200
    assert status_res.json()["data"]["status"] == "READY"

    # 5. Retrieve structured recipe
    get_res = client.get(f"/recipes/{recipe_id}")
    assert get_res.status_code == 200
    recipe = get_res.json()["data"]
    assert recipe["title"] == "Gujarati Thepla"
    assert recipe["transcript"] == transcript
    assert recipe["andaz_meter"]["explicit_count"] == 1
    assert recipe["andaz_meter"]["estimated_count"] == 1
    assert recipe["andaz_meter"]["not_specified_count"] == 1
    assert recipe["steps"][0]["time_minutes"] is None

    # 6. Edit recipe to confirm turmeric -> Andaz Meter updates automatically
    update_res = client.put(
        f"/recipes/{recipe_id}",
        json={
            "title": "Dadi's Methi Thepla",
            "ingredients": [
                {
                    "name": "Wheat flour",
                    "quantity": "2",
                    "unit": "cups",
                    "status": "explicit",
                    "original_phrase": "be cup lot",
                },
                {
                    "name": "Turmeric",
                    "quantity": "0.5",
                    "unit": "tsp",
                    "status": "explicit",
                    "original_phrase": "thodu haldar",
                },
            ],
        },
    )
    assert update_res.status_code == 200
    updated = update_res.json()["data"]
    assert updated["title"] == "Dadi's Methi Thepla"
    assert updated["andaz_meter"]["explicit_count"] == 2
    assert updated["andaz_meter"]["needs_confirmation_count"] == 0
    assert updated["review_required"] is False

    # 7. List recipes (only 1, no duplicates)
    list_res = client.get("/recipes", params={"owner_id": "dadi-kitchen"})
    assert list_res.status_code == 200
    assert len(list_res.json()["data"]) == 1

    # 8. Delete recipe
    del_res = client.delete(f"/recipes/{recipe_id}")
    assert del_res.status_code == 200
    assert client.get(f"/recipes/{recipe_id}").status_code == 404


def test_transcribe_failure_marks_recipe_failed(aws_resources):
    client, s3_client, settings = build_test_client(
        aws_resources, "", transcribe_should_fail=True
    )

    upload_res = client.post(
        "/upload-url",
        json={
            "filename": "corrupt.wav",
            "content_type": "audio/wav",
            "file_size_bytes": 1000,
            "language": "hi-IN",
        },
    )
    data = upload_res.json()["data"]
    s3_client.put_object(
        Bucket=settings.s3_bucket_name,
        Key=data["s3_key"],
        Body=b"bad-bytes",
        ContentType="audio/wav",
    )

    proc_res = client.post(
        "/recipes/process",
        json={
            "recipe_id": data["recipe_id"],
            "s3_key": data["s3_key"],
            "language": "hi-IN",
        },
    )
    assert proc_res.status_code == 202

    status_res = client.get(f"/recipes/{data['recipe_id']}/status")
    assert status_res.status_code == 200
    status_payload = status_res.json()["data"]
    assert status_payload["status"] == "FAILED"
    assert status_payload["error_code"] == "TRANSCRIBE_JOB_FAILED"


def test_upload_validation_error_returns_structured_400(aws_resources):
    client, _, _ = build_test_client(aws_resources, "")
    res = client.post(
        "/upload-url",
        json={
            "filename": "notes.pdf",
            "content_type": "application/pdf",
            "file_size_bytes": 500,
            "language": "hi-IN",
        },
    )
    assert res.status_code == 400
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "UNSUPPORTED_AUDIO_FORMAT"
