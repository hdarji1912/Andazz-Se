"""Domain schemas for Andaaz Se recipes, processing states, and Andaz Meter."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Generic, List, Optional, TypeVar

from pydantic import BaseModel, Field, field_validator, model_validator


class ProcessingStatus(str, Enum):
    """Lifecycle states for asynchronous recipe processing."""

    UPLOADING = "UPLOADING"
    UPLOADED = "UPLOADED"
    TRANSCRIBING = "TRANSCRIBING"
    TRANSCRIBED = "TRANSCRIBED"
    UNDERSTANDING = "UNDERSTANDING"
    READY = "READY"
    FAILED = "FAILED"


class SupportedLanguage(str, Enum):
    """Speech languages supported by Amazon Transcribe in Andaaz Se MVP."""

    GUJARATI = "gu-IN"
    HINDI = "hi-IN"


class MeasurementStatus(str, Enum):
    """Information-completeness classification for the Andaz Meter."""

    EXPLICIT = "explicit"
    ESTIMATED = "estimated"
    NOT_SPECIFIED = "not_specified"


SUPPORTED_AUDIO_EXTENSIONS = {
    "wav": "audio/wav",
    "mp3": "audio/mpeg",
    "mp4": "audio/mp4",
    "m4a": "audio/mp4",
    "flac": "audio/flac",
    "ogg": "audio/ogg",
    "amr": "audio/amr",
}

MEDIA_FORMAT_BY_EXTENSION = {
    "wav": "wav",
    "mp3": "mp3",
    "mp4": "mp4",
    "m4a": "m4a",
    "flac": "flac",
    "ogg": "ogg",
    "amr": "amr",
}

DEFAULT_OWNER_ID = "family-kitchen"
OWNER_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{3,64}$")


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def normalize_owner_id(owner_id: Optional[str]) -> str:
    """Validate and normalize an owner identifier."""
    candidate = (owner_id or DEFAULT_OWNER_ID).strip()
    if not OWNER_ID_PATTERN.match(candidate):
        raise ValueError("owner_id must be 3-64 characters of letters, numbers, hyphens, or underscores.")
    return candidate


class Ingredient(BaseModel):
    """Structured ingredient preserving explicit vs. traditional approximate measurements."""

    name: str = Field(..., min_length=1, max_length=160)
    quantity: Optional[str] = Field(default=None, max_length=64)
    unit: Optional[str] = Field(default=None, max_length=64)
    status: MeasurementStatus = Field(default=MeasurementStatus.NOT_SPECIFIED)
    original_phrase: str = Field(default="", max_length=256)
    estimated_quantity: Optional[str] = Field(default=None, max_length=64)
    estimated_unit: Optional[str] = Field(default=None, max_length=64)
    needs_confirmation: bool = Field(default=False)
    notes: Optional[str] = Field(default=None, max_length=300)

    @field_validator("quantity", "estimated_quantity", mode="before")
    @classmethod
    def coerce_quantity_to_str(cls, value: Any) -> Optional[str]:
        if value is None:
            return None
        text = str(value).strip()
        return text if text else None

    @field_validator("status", mode="before")
    @classmethod
    def normalize_status_alias(cls, value: Any) -> Any:
        if isinstance(value, str):
            cleaned = value.strip().lower()
            if cleaned in {"unspecified", "missing", "unknown", "unclear", "andaaz"}:
                return MeasurementStatus.NOT_SPECIFIED
            if cleaned in {"approx", "approximate", "inferred"}:
                return MeasurementStatus.ESTIMATED
            return cleaned
        return value

    @model_validator(mode="after")
    def enforce_uncertainty_rules(self) -> "Ingredient":
        # Never present missing values as explicit
        if self.quantity is None and self.status == MeasurementStatus.EXPLICIT:
            self.status = MeasurementStatus.NOT_SPECIFIED

        if self.status != MeasurementStatus.EXPLICIT:
            self.needs_confirmation = True
        else:
            # Explicit entries with clear quantity do not require confirmation unless explicitly flagged
            self.needs_confirmation = bool(self.needs_confirmation and self.quantity is None)
        return self


class CookingStep(BaseModel):
    """Ordered cooking instruction with optional explicit timing and sensory cues."""

    step: int = Field(..., ge=1)
    instruction: str = Field(..., min_length=1, max_length=1000)
    time_minutes: Optional[int] = Field(default=None, ge=0, le=1440)
    time_status: MeasurementStatus = Field(default=MeasurementStatus.NOT_SPECIFIED)
    visual_or_sensory_cue: Optional[str] = Field(default=None, max_length=256)
    original_phrase: Optional[str] = Field(default=None, max_length=400)
    needs_confirmation: bool = Field(default=False)

    @model_validator(mode="after")
    def sync_time_status(self) -> "CookingStep":
        if self.time_minutes is None and self.time_status == MeasurementStatus.EXPLICIT:
            self.time_status = MeasurementStatus.NOT_SPECIFIED
        if self.time_minutes is not None and self.time_status == MeasurementStatus.NOT_SPECIFIED:
            self.time_status = MeasurementStatus.EXPLICIT
        if self.time_status == MeasurementStatus.ESTIMATED:
            self.needs_confirmation = True
        return self


class AndazMeterSummary(BaseModel):
    """Information-completeness indicator distinguishing explicit vs. andaaz details."""

    explicit_count: int = Field(default=0, ge=0)
    estimated_count: int = Field(default=0, ge=0)
    not_specified_count: int = Field(default=0, ge=0)
    needs_confirmation_count: int = Field(default=0, ge=0)
    total_items: int = Field(default=0, ge=0)
    completeness_label: str = Field(default="Awaiting Details")
    summary_note: str = Field(default="")


class ExtractedRecipeDraft(BaseModel):
    """Strict structured output target produced by the Strands Agent + Bedrock."""

    title: str = Field(..., min_length=1, max_length=180)
    source_language: SupportedLanguage
    servings: Optional[str] = Field(default=None, max_length=64)
    prep_time_minutes: Optional[int] = Field(default=None, ge=0, le=1440)
    cook_time_minutes: Optional[int] = Field(default=None, ge=0, le=1440)
    ingredients: List[Ingredient] = Field(default_factory=list)
    steps: List[CookingStep] = Field(default_factory=list)
    unclear_notes: List[str] = Field(default_factory=list)
    review_required: bool = Field(default=True)


class RecipeRecord(BaseModel):
    """Complete recipe document persisted in DynamoDB and returned by API."""

    recipe_id: str
    owner_id: str = DEFAULT_OWNER_ID
    title: str = "Untitled Family Recipe"
    source_language: SupportedLanguage = SupportedLanguage.HINDI
    status: ProcessingStatus = ProcessingStatus.UPLOADING
    s3_key: Optional[str] = None
    media_format: Optional[str] = None
    transcript: Optional[str] = None
    servings: Optional[str] = None
    prep_time_minutes: Optional[int] = None
    cook_time_minutes: Optional[int] = None
    ingredients: List[Ingredient] = Field(default_factory=list)
    steps: List[CookingStep] = Field(default_factory=list)
    unclear_notes: List[str] = Field(default_factory=list)
    andaz_meter: AndazMeterSummary = Field(default_factory=AndazMeterSummary)
    review_required: bool = True
    error_message: Optional[str] = None
    error_code: Optional[str] = None
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


class UploadUrlRequest(BaseModel):
    """Request to generate a short-lived S3 pre-signed PUT URL."""

    filename: str = Field(..., min_length=1, max_length=255)
    content_type: str = Field(..., min_length=3, max_length=120)
    file_size_bytes: int = Field(..., ge=1)
    language: SupportedLanguage = SupportedLanguage.HINDI
    owner_id: str = Field(default=DEFAULT_OWNER_ID)

    @field_validator("owner_id")
    @classmethod
    def check_owner_id(cls, value: str) -> str:
        return normalize_owner_id(value)


class UploadUrlResponse(BaseModel):
    """Pre-signed S3 upload URL metadata."""

    recipe_id: str
    upload_url: str
    s3_key: str
    expires_in: int
    status: ProcessingStatus
    media_format: str


class ProcessRecipeRequest(BaseModel):
    """Trigger asynchronous transcription and AI extraction for an uploaded audio file."""

    recipe_id: str = Field(..., min_length=8, max_length=128)
    s3_key: str = Field(..., min_length=3, max_length=512)
    language: SupportedLanguage = SupportedLanguage.HINDI
    owner_id: str = Field(default=DEFAULT_OWNER_ID)

    @field_validator("owner_id")
    @classmethod
    def check_owner_id(cls, value: str) -> str:
        return normalize_owner_id(value)


class ProcessingStatusResponse(BaseModel):
    """Lightweight status payload for frontend polling."""

    recipe_id: str
    status: ProcessingStatus
    source_language: SupportedLanguage
    title: str
    error_message: Optional[str] = None
    error_code: Optional[str] = None
    created_at: str
    updated_at: str


class RecipeUpdateRequest(BaseModel):
    """Editable recipe fields submitted by the user after reviewing Andaz Meter."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=180)
    source_language: Optional[SupportedLanguage] = None
    servings: Optional[str] = Field(default=None, max_length=64)
    prep_time_minutes: Optional[int] = Field(default=None, ge=0, le=1440)
    cook_time_minutes: Optional[int] = Field(default=None, ge=0, le=1440)
    ingredients: Optional[List[Ingredient]] = None
    steps: Optional[List[CookingStep]] = None
    unclear_notes: Optional[List[str]] = None
    transcript: Optional[str] = None
    review_required: Optional[bool] = None


T = TypeVar("T")


class ApiError(BaseModel):
    """Standardized error detail."""

    code: str
    message: str
    details: Optional[Any] = None


class ApiResponse(BaseModel, Generic[T]):
    """Consistent API response envelope."""

    success: bool = True
    data: Optional[T] = None
    message: Optional[str] = None
    error: Optional[ApiError] = None
