# Andaaz Se Multimodal AI Agents (`agents/`)

Standalone, production-oriented multimodal Strands Agents system for cooking audio understanding, video frame analysis, timestamp alignment, deterministic ingredient measurement conversion, and recipe synthesis.

---

## Architecture & Agent Responsibilities

1. **Audio Agent** ([audio_agent/agent.py](audio_agent/agent.py)) — Ingests Amazon Transcribe jobs/transcripts (preserving word/segment timestamps), extracts ingredients, flags vague phrases, and identifies cooking actions.
2. **Vision Agent** ([vision_agent/agent.py](vision_agent/agent.py)) — Extracts timestamped frames via FFmpeg and invokes Amazon Bedrock multimodal reasoning via Strands `ImageContent` blocks to identify ingredients, utensils, spoons, bowls, cups, handfuls, and conservative visual quantity estimates.
3. **Timestamp Agent** ([timestamp_agent/agent.py](timestamp_agent/agent.py)) — Aligns audio speech segments with video frame observations, returns supporting frame IDs, and flags uncertain matches.
4. **Measurement Agent** ([measurement_agent/agent.py](measurement_agent/agent.py)) — Uses deterministic Python tools ([measurement_agent/tools.py](measurement_agent/tools.py) + [measurement_agent/ingredient_density.py](measurement_agent/ingredient_density.py)) applying `Weight (g) = Volume (ml) × Density (g/ml)` to convert vague phrases (`"a little salt"`, `"one spoon turmeric"`, `"a handful of coriander"`, `"a splash of milk"`, `"a pinch of pepper"`, `"a little cooking oil"`) into transparent volume/weight ranges with explicit assumptions and confidence tiers (`measured`, `estimated`, `ambiguous`).
5. **Recipe Agent** ([recipe_agent/agent.py](recipe_agent/agent.py)) — Synthesizes all outputs into an editable recipe preserving original spoken phrases, timestamps, visual evidence, and confirmation flags.
6. **Orchestrator** ([orchestrator/main.py](orchestrator/main.py)) — Coordinates the 8-step sequence across all 5 agents.

---

## Installation & Environment Variables

```bash
cd agents
pip install -r requirements.txt
cp .env.example .env
```

Key environment variables (loaded via [config/settings.py](config/settings.py) using IAM role / environment credentials—never hardcode keys):
- `AWS_REGION` (default `ap-south-1`)
- `BEDROCK_REGION` (default `ap-south-1`)
- `BEDROCK_MODEL_ID` / `BEDROCK_VISION_MODEL_ID`
- `S3_BUCKET_NAME`, `DYNAMODB_TABLE_NAME`, `SQS_QUEUE_URL` (provisioned by `infrastructure/terraform/`)
- `FFMPEG_BINARY` (required on `PATH` when extracting frames from local video files)

---

## Local Execution & Backend Integration

Python interface:

```python
from agents.orchestrator.main import MultimodalRecipeOrchestrator

orchestrator = MultimodalRecipeOrchestrator()
recipe = orchestrator.process(
    transcript_text="Ek chamach haldi aur thoda sa namak daalo.",
    video_path="sample.mp4",  # optional
    language_code="hi-IN",
)
```

The FastAPI backend integrates with this package through the thin adapter at `backend/app/services/multimodal_adapter.py`, reusing the existing S3, DynamoDB, SQS, Transcribe, and Bedrock infrastructure defined in `infrastructure/terraform/`.

---

## AWS Bedrock Setup & Testing

Ensure model access is enabled in the AWS Bedrock Console for `BEDROCK_MODEL_ID` in `BEDROCK_REGION`.

Run unit tests (all AWS & Bedrock calls mocked cleanly):

```bash
pytest agents/tests -v
```
