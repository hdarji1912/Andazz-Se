"""Pydantic data contracts shared between Audio, Vision, Timestamp, Measurement, and Recipe agents."""

from __future__ import annotations

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class MeasurementConfidence(str, Enum):
    """Honest measurement certainty tiers."""

    MEASURED = "measured"       # Explicit standard quantity + unit
    ESTIMATED = "estimated"     # Traditional unit or visual estimate converted via density/range
    AMBIGUOUS = "ambiguous"     # Vague phrase without solid numeric bounds (e.g. "a little salt")


class TranscriptSegment(BaseModel):
    """Time-stamped speech segment from Amazon Transcribe."""

    start_seconds: float = Field(..., ge=0.0)
    end_seconds: float = Field(..., ge=0.0)
    text: str
    speaker_label: Optional[str] = None


class AudioIngredientMention(BaseModel):
    """Ingredient mention extracted from spoken cooking instructions."""

    ingredient_name: str
    spoken_quantity_phrase: str = ""
    is_vague: bool = False
    start_seconds: Optional[float] = Field(default=None, ge=0.0)
    end_seconds: Optional[float] = Field(default=None, ge=0.0)
    cooking_action: Optional[str] = None


class AudioStepMention(BaseModel):
    """Spoken instruction with timestamp bounds."""

    step_number: int = Field(..., ge=1)
    instruction_text: str
    cooking_action: Optional[str] = None
    start_seconds: Optional[float] = Field(default=None, ge=0.0)
    end_seconds: Optional[float] = Field(default=None, ge=0.0)


class AudioAgentOutput(BaseModel):
    """Structured output returned by AudioAgent."""

    language_code: str = "hi-IN"
    full_transcript: str
    segments: List[TranscriptSegment] = Field(default_factory=list)
    ingredients: List[AudioIngredientMention] = Field(default_factory=list)
    instructions: List[AudioStepMention] = Field(default_factory=list)
    cooking_actions: List[str] = Field(default_factory=list)
    vague_phrases_detected: List[str] = Field(default_factory=list)


class VideoFrameReference(BaseModel):
    """Metadata and optional bytes path for an extracted video frame."""

    frame_id: str
    timestamp_seconds: float = Field(..., ge=0.0)
    local_path: Optional[str] = None
    s3_key: Optional[str] = None


class VisualObservation(BaseModel):
    """Observation produced by VisionAgent for a specific video timestamp."""

    frame_id: str
    timestamp_seconds: float = Field(..., ge=0.0)
    detected_ingredients: List[str] = Field(default_factory=list)
    detected_utensils: List[str] = Field(default_factory=list)
    recognized_containers: List[str] = Field(default_factory=list)  # spoon, bowl, cup, handful
    visible_quantity_estimate: Optional[str] = None
    uncertainty_note: Optional[str] = None
    action_observed: Optional[str] = None


class VisionAgentOutput(BaseModel):
    """Aggregated visual findings across analyzed cooking frames."""

    frames_analyzed: int = Field(default=0, ge=0)
    observations: List[VisualObservation] = Field(default_factory=list)
    overall_notes: List[str] = Field(default_factory=list)


class AlignedCookingEvent(BaseModel):
    """Aligned audio instruction + visual frame evidence."""

    event_index: int = Field(..., ge=1)
    ingredient_or_action: str
    audio_timestamp_seconds: Optional[float] = Field(default=None, ge=0.0)
    matched_frame_id: Optional[str] = None
    frame_timestamp_seconds: Optional[float] = Field(default=None, ge=0.0)
    spoken_phrase: str = ""
    visual_evidence: str = ""
    uncertain_match: bool = False
    uncertainty_reason: Optional[str] = None


class TimestampAgentOutput(BaseModel):
    """Structured output returned by TimestampAgent."""

    aligned_events: List[AlignedCookingEvent] = Field(default_factory=list)
    uncertain_alignments_count: int = Field(default=0, ge=0)


class StandardizedMeasurement(BaseModel):
    """Deterministic conversion output for an ingredient measurement."""

    ingredient_name: str
    original_phrase: str
    confidence: MeasurementConfidence
    estimated_volume_ml_min: Optional[float] = Field(default=None, ge=0.0)
    estimated_volume_ml_max: Optional[float] = Field(default=None, ge=0.0)
    estimated_weight_g_min: Optional[float] = Field(default=None, ge=0.0)
    estimated_weight_g_max: Optional[float] = Field(default=None, ge=0.0)
    teaspoons_range: Optional[str] = None
    tablespoons_range: Optional[str] = None
    density_g_per_ml: Optional[float] = Field(default=None, gt=0.0)
    assumption_explanation: str
    needs_user_confirmation: bool = True


class MeasurementAgentOutput(BaseModel):
    """Structured measurement conversions returned by MeasurementAgent."""

    measurements: List[StandardizedMeasurement] = Field(default_factory=list)


class MultimodalRecipeIngredient(BaseModel):
    """Final editable ingredient combining spoken phrase, visual cue, and measurement estimate."""

    name: str
    original_phrase: str
    confidence: MeasurementConfidence
    estimated_weight_g_min: Optional[float] = None
    estimated_weight_g_max: Optional[float] = None
    estimated_volume_ml_min: Optional[float] = None
    estimated_volume_ml_max: Optional[float] = None
    teaspoons_range: Optional[str] = None
    tablespoons_range: Optional[str] = None
    assumption_explanation: str = ""
    timestamp_seconds: Optional[float] = None
    supporting_frame_id: Optional[str] = None
    needs_user_confirmation: bool = True


class MultimodalRecipeStep(BaseModel):
    """Final recipe step anchored to spoken instructions and video frame timestamps."""

    step: int = Field(..., ge=1)
    instruction: str
    original_spoken_instruction: str = ""
    start_seconds: Optional[float] = None
    end_seconds: Optional[float] = None
    supporting_frame_ids: List[str] = Field(default_factory=list)
    visual_evidence: Optional[str] = None


class MultimodalRecipeResult(BaseModel):
    """Complete structured output from the Multimodal Orchestrator & RecipeAgent."""

    title: str
    source_language: str = "hi-IN"
    original_transcript: str
    ingredients: List[MultimodalRecipeIngredient] = Field(default_factory=list)
    steps: List[MultimodalRecipeStep] = Field(default_factory=list)
    aligned_events: List[AlignedCookingEvent] = Field(default_factory=list)
    review_required: bool = True
    notes: List[str] = Field(default_factory=list)
