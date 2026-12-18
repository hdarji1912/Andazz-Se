"""Domain exceptions for Andaaz Se multimodal agents."""

from __future__ import annotations


class AgentExecutionError(RuntimeError):
    """Base error raised by multimodal Strands agents."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class FFmpegExtractionError(AgentExecutionError):
    """Raised when FFmpeg frame extraction fails or FFmpeg is unavailable."""


class TranscriptionError(AgentExecutionError):
    """Raised when Amazon Transcribe ingestion or timestamp parsing fails."""


class VisionAnalysisError(AgentExecutionError):
    """Raised when multimodal video frame inspection fails."""


class MeasurementConversionError(AgentExecutionError):
    """Raised when deterministic measurement calculation receives invalid input."""
