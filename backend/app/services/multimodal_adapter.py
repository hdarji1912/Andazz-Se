"""Thin integration adapter connecting FastAPI backend to root-level multimodal agents/."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

# Ensure repository root (containing `agents/`) is importable when launched from `backend/`
_REPO_ROOT = str(Path(__file__).resolve().parents[3])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from agents.config.settings import AgentSettings  # noqa: E402
from agents.orchestrator.main import MultimodalRecipeOrchestrator  # noqa: E402
from agents.shared.schemas import MeasurementConfidence, MultimodalRecipeResult  # noqa: E402

from app.config import Settings, get_settings  # noqa: E402
from app.models.recipe import (  # noqa: E402
    AndazMeterSummary,
    CookingStep,
    ExtractedRecipeDraft,
    Ingredient,
    MeasurementStatus,
    SupportedLanguage,
)
from app.utils.validation import compute_andaz_meter, enforce_no_hallucinated_values  # noqa: E402


def _map_confidence_to_andaz(confidence: MeasurementConfidence) -> MeasurementStatus:
    if confidence == MeasurementConfidence.MEASURED:
        return MeasurementStatus.EXPLICIT
    if confidence == MeasurementConfidence.ESTIMATED:
        return MeasurementStatus.ESTIMATED
    return MeasurementStatus.NOT_SPECIFIED


class MultimodalBackendAdapter:
    """Bridges the standalone `agents/` MultimodalRecipeOrchestrator with backend schemas."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        orchestrator: Optional[MultimodalRecipeOrchestrator] = None,
    ):
        self.settings = settings or get_settings()
        if orchestrator is not None:
            self.orchestrator = orchestrator
        else:
            agent_cfg = AgentSettings(
                aws_region=self.settings.aws_region,
                bedrock_region=self.settings.bedrock_region,
                bedrock_model_id=self.settings.bedrock_model_id,
                bedrock_vision_model_id=self.settings.bedrock_model_id,
                bedrock_temperature=self.settings.bedrock_temperature,
                bedrock_max_tokens=self.settings.bedrock_max_tokens,
                transcribe_region=self.settings.transcribe_region,
                s3_bucket_name=self.settings.s3_bucket_name,
                dynamodb_table_name=self.settings.dynamodb_table_name,
                sqs_queue_url=self.settings.sqs_queue_url,
            )
            self.orchestrator = MultimodalRecipeOrchestrator(settings=agent_cfg)

    def extract_to_backend_models(
        self,
        transcript_text: Optional[str] = None,
        transcribe_json: Optional[Dict[str, Any]] = None,
        video_path: Optional[str] = None,
        language: SupportedLanguage = SupportedLanguage.HINDI,
    ) -> Tuple[ExtractedRecipeDraft, AndazMeterSummary, MultimodalRecipeResult]:
        """Run root multimodal orchestrator and map output to backend recipe & Andaz Meter."""
        mm_result = self.orchestrator.process(
            transcript_text=transcript_text,
            transcribe_json=transcribe_json,
            video_path=video_path,
            language_code=language.value,
        )

        ingredients = []
        for item in mm_result.ingredients:
            status = _map_confidence_to_andaz(item.confidence)
            est_qty = (
                f"{item.estimated_weight_g_min:g}-{item.estimated_weight_g_max:g}"
                if item.estimated_weight_g_min is not None and item.estimated_weight_g_max is not None
                else None
            )
            ingredients.append(
                Ingredient(
                    name=item.name,
                    quantity=est_qty if status == MeasurementStatus.EXPLICIT else None,
                    unit="g" if status == MeasurementStatus.EXPLICIT and est_qty else None,
                    status=status,
                    original_phrase=item.original_phrase,
                    estimated_quantity=est_qty,
                    estimated_unit="g" if est_qty else None,
                    needs_confirmation=item.needs_user_confirmation,
                    notes=item.assumption_explanation or None,
                )
            )

        steps = [
            CookingStep(
                step=s.step,
                instruction=s.instruction,
                time_minutes=None,
                visual_or_sensory_cue=s.visual_evidence,
                original_phrase=s.original_spoken_instruction or None,
            )
            for s in mm_result.steps
        ]

        draft = enforce_no_hallucinated_values(
            ExtractedRecipeDraft(
                title=mm_result.title,
                source_language=language,
                ingredients=ingredients,
                steps=steps,
                unclear_notes=mm_result.notes,
                review_required=mm_result.review_required,
            )
        )
        meter = compute_andaz_meter(draft.ingredients)
        return draft, meter, mm_result
