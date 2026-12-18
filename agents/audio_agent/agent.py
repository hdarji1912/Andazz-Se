"""AudioAgent: Amazon Transcribe ingestion + Strands Agent culinary speech extraction."""

from __future__ import annotations

import json
import logging
import time
import urllib.request
from typing import Any, Dict, List, Optional

from strands import Agent

from agents.config.settings import (
    AgentSettings,
    create_bedrock_model,
    create_boto3_session,
    get_agent_settings,
)
from agents.shared.exceptions import TranscriptionError
from agents.shared.prompts import AUDIO_AGENT_SYSTEM_PROMPT
from agents.shared.schemas import AudioAgentOutput, TranscriptSegment

logger = logging.getLogger(__name__)


class AudioAgent:
    """Extracts ingredients, vague measures, actions, and timestamps from cooking audio."""

    def __init__(
        self,
        settings: Optional[AgentSettings] = None,
        model: Any = None,
        transcribe_client: Any = None,
        s3_client: Any = None,
    ):
        self.settings = settings or get_agent_settings()
        self.model = model
        self.transcribe_client = transcribe_client
        self.s3_client = s3_client

    def _get_transcribe_client(self) -> Any:
        if self.transcribe_client is not None:
            return self.transcribe_client
        session = create_boto3_session(self.settings.transcribe_region)
        return session.client("transcribe")

    def _get_s3_client(self) -> Any:
        if self.s3_client is not None:
            return self.s3_client
        session = create_boto3_session(self.settings.aws_region)
        return session.client("s3")

    def _build_agent(self) -> Agent:
        bedrock_model = self.model or create_bedrock_model(self.settings)
        return Agent(
            model=bedrock_model,
            system_prompt=AUDIO_AGENT_SYSTEM_PROMPT,
        )

    @staticmethod
    def parse_transcribe_segments(transcribe_json: Dict[str, Any]) -> tuple[str, List[TranscriptSegment]]:
        """Parse verbatim transcript and time-stamped segments from Amazon Transcribe JSON."""
        results = transcribe_json.get("results", {})
        transcripts = results.get("transcripts", [])
        full_text = " ".join(t.get("transcript", "").strip() for t in transcripts if t.get("transcript")).strip()

        segments: List[TranscriptSegment] = []
        raw_segments = results.get("audio_segments") or []
        if raw_segments:
            for seg in raw_segments:
                text = (seg.get("transcript") or "").strip()
                if text:
                    segments.append(
                        TranscriptSegment(
                            start_seconds=float(seg.get("start_time", 0.0)),
                            end_seconds=float(seg.get("end_time", 0.0)),
                            text=text,
                            speaker_label=seg.get("speaker_label"),
                        )
                    )
            return full_text, segments

        # Fallback: reconstruct sentence-like segments from word-level `items`
        current_words: List[str] = []
        seg_start: Optional[float] = None
        seg_end: float = 0.0

        for item in results.get("items", []):
            alts = item.get("alternatives") or []
            token = (alts[0].get("content") if alts else "") or ""
            item_type = item.get("type")

            if item_type == "pronunciation":
                start_t = float(item.get("start_time", 0.0))
                end_t = float(item.get("end_time", start_t))
                if seg_start is None:
                    seg_start = start_t
                seg_end = end_t
                current_words.append(token)
            elif item_type == "punctuation" and current_words:
                current_words[-1] = f"{current_words[-1]}{token}"
                if token in {".", "।", "?", "!"}:
                    segments.append(
                        TranscriptSegment(
                            start_seconds=seg_start or 0.0,
                            end_seconds=seg_end,
                            text=" ".join(current_words),
                        )
                    )
                    current_words = []
                    seg_start = None

        if current_words:
            segments.append(
                TranscriptSegment(
                    start_seconds=seg_start or 0.0,
                    end_seconds=seg_end,
                    text=" ".join(current_words),
                )
            )

        return full_text, segments

    def transcribe_s3_audio(
        self,
        job_name: str,
        s3_uri: str,
        media_format: str = "wav",
        language_code: str = "hi-IN",
        poll_interval_seconds: float = 3.0,
        max_wait_seconds: float = 240.0,
    ) -> Dict[str, Any]:
        """Run an Amazon Transcribe batch job on an S3 audio URI and return the raw JSON payload."""
        client = self._get_transcribe_client()
        try:
            client.start_transcription_job(
                TranscriptionJobName=job_name,
                LanguageCode=language_code,
                MediaFormat=media_format,
                Media={"MediaFileUri": s3_uri},
            )
        except Exception as exc:  # noqa: BLE001
            raise TranscriptionError("TRANSCRIBE_START_FAILED", f"Failed to start Transcribe job: {exc}") from exc

        deadline = time.monotonic() + max_wait_seconds
        while True:
            resp = client.get_transcription_job(TranscriptionJobName=job_name)
            job = resp.get("TranscriptionJob", {})
            status = job.get("TranscriptionJobStatus")
            if status == "COMPLETED":
                uri = job.get("Transcript", {}).get("TranscriptFileUri", "")
                if not uri:
                    raise TranscriptionError("TRANSCRIPT_MISSING", "Completed job returned no TranscriptFileUri.")
                if uri.startswith("s3://"):
                    bucket, key = uri[5:].split("/", 1)
                    obj = self._get_s3_client().get_object(Bucket=bucket, Key=key)
                    return json.loads(obj["Body"].read().decode("utf-8"))
                with urllib.request.urlopen(uri, timeout=15) as handle:  # noqa: S310
                    return json.loads(handle.read().decode("utf-8"))

            if status == "FAILED":
                reason = job.get("FailureReason", "Unknown failure")
                raise TranscriptionError("TRANSCRIBE_FAILED", f"Amazon Transcribe failed: {reason}")

            if time.monotonic() >= deadline:
                raise TranscriptionError("TRANSCRIBE_TIMEOUT", "Amazon Transcribe job timed out.")
            time.sleep(poll_interval_seconds)

    def run(
        self,
        transcript_text: Optional[str] = None,
        transcribe_json: Optional[Dict[str, Any]] = None,
        s3_audio_uri: Optional[str] = None,
        job_name: Optional[str] = None,
        media_format: str = "wav",
        language_code: str = "hi-IN",
    ) -> AudioAgentOutput:
        """Analyze cooking speech from raw text, Transcribe JSON, or S3 audio URI."""
        segments: List[TranscriptSegment] = []

        if transcribe_json is None and s3_audio_uri:
            resolved_job = job_name or f"andaaz-audio-{int(time.time())}"
            transcribe_json = self.transcribe_s3_audio(
                job_name=resolved_job,
                s3_uri=s3_audio_uri,
                media_format=media_format,
                language_code=language_code,
            )

        if transcribe_json is not None:
            parsed_text, segments = self.parse_transcribe_segments(transcribe_json)
            transcript_text = transcript_text or parsed_text

        cleaned = (transcript_text or "").strip()
        if not cleaned:
            raise TranscriptionError("EMPTY_TRANSCRIPT", "No spoken transcript available for AudioAgent.")

        prompt_lines = [
            f"Language: {language_code}",
            f"Transcript:\n{cleaned}",
        ]
        if segments:
            seg_str = "\n".join(
                f"[{s.start_seconds:.2f}s - {s.end_seconds:.2f}s] {s.text}" for s in segments
            )
            prompt_lines.append(f"\nTimestamped Segments:\n{seg_str}")

        agent = self._build_agent()
        result = agent("\n".join(prompt_lines), structured_output_model=AudioAgentOutput)
        structured = getattr(result, "structured_output", None)
        if structured is None:
            raise TranscriptionError("AUDIO_AGENT_INVALID_OUTPUT", "AudioAgent returned no structured output.")

        output = (
            structured
            if isinstance(structured, AudioAgentOutput)
            else AudioAgentOutput.model_validate(structured)
        )
        if not output.segments and segments:
            output.segments = segments
        output.full_transcript = output.full_transcript or cleaned
        output.language_code = language_code
        return output
