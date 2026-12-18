# Andaaz Se

**Tagline:** *Preserving recipes, one voice note at a time.*

Andaaz Se is a serverless AI application that preserves traditional Indian family recipes spoken in **Gujarati (`gu-IN`)** and **Hindi (`hi-IN`)**. Instead of erasing spoken cooking wisdom or silently inventing measurements, Andaaz Se transcribes the recording verbatim, structures ingredients and cooking steps with **Strands Agents** and **Amazon Bedrock**, and highlights approximate phrases like *"thoda sa namak"*, *"do mutthi besan"*, and *"jab tak achha colour aa jaye"* through the **Andaz Meter**.

---

## Key Features

- **Browser Voice Recorder & Audio Uploader**: Record directly from your microphone (encoded to 16-bit PCM `.wav`) or upload `.wav`, `.mp3`, `.m4a`, `.mp4`, `.flac`, `.ogg`, or `.amr` voice notes.
- **Private Pre-signed S3 Uploads**: Audio uploads go straight from the browser to a private Amazon S3 bucket via short-lived pre-signed PUT URLs.
- **Asynchronous AWS Processing Pipeline**: Tracks lifecycle states (`UPLOADING` → `UPLOADED` → `TRANSCRIBING` → `TRANSCRIBED` → `UNDERSTANDING` → `READY` / `FAILED`) without holding an HTTP connection open.
- **Amazon Transcribe (`gu-IN` & `hi-IN`)**: Preserves original transcripts without altering speaker meaning.
- **Strands Agents + Amazon Bedrock**: Custom `@tool` functions (`extract_recipe`, `normalize_quantity`, `flag_uncertain_values`, `validate_recipe`) combined with strict Pydantic structured output and zero-hallucination post-validation.
- **The Andaz Meter**: Information-completeness indicator distinguishing **Explicit** measurements, **Estimated** traditional units (e.g., *mutthi*, *katori*), and **Unspecified** expressions (e.g., *thoda sa*), requiring user confirmation—never a fake AI accuracy percentage.
- **Editable Recipe Studio & DynamoDB Persistence**: Review, confirm, edit, search, share, and delete preserved family recipes.

---

## Repository Structure

```text
andaaz-se/
├── frontend/                  # React + Vite + Tailwind CSS UI
│   ├── src/
│   │   ├── components/        # AudioRecorder, AudioUploader, AndazMeter, RecipeCard, etc.
│   │   ├── pages/             # Landing, Dashboard, CreateRecipe, Record, Upload, Processing, Result, Edit, MyRecipes, Details
│   │   ├── services/          # Axios API client (api.js)
│   │   ├── utils/             # Audio WAV encoder, validation, formatters
│   │   └── test/              # Vitest + React Testing Library tests
├── backend/                   # FastAPI + Strands Agents + Boto3
│   ├── app/
│   │   ├── agents/            # recipe_agent.py, prompts.py, tools.py
│   │   ├── models/            # Pydantic schemas & processing enums
│   │   ├── routes/            # upload.py, recipes.py, status.py
│   │   ├── services/          # s3_service.py, transcribe_service.py, bedrock_service.py, dynamodb_service.py, pipeline.py
│   │   ├── utils/             # Audio validation, quantity analysis, Andaz Meter
│   │   ├── main.py            # FastAPI app + Mangum AWS Lambda handler
│   │   └── worker.py          # Async AWS Lambda worker handler
│   └── tests/                 # Pytest + moto AWS integration & E2E tests
├── infrastructure/            # AWS SAM template.yaml + samconfig.toml.example
├── docs/                      # architecture.md, api.md, deployment.md
├── sample-audio/              # Sample audio guide & test phrases
└── .github/workflows/ci.yml   # CI + GitHub Actions OIDC AWS SAM deployment
```

---

## Local Development Commands

### 1. Backend Setup (FastAPI + Strands Agents)

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements-dev.txt
cp .env.example .env
# Edit .env with your AWS_REGION, S3_BUCKET_NAME, DYNAMODB_TABLE_NAME, BEDROCK_MODEL_ID
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup (React + Vite + Tailwind CSS)

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open `http://localhost:5173`.

### 3. Running Automated Tests & Linters

```bash
# Backend lint & tests (uses moto for real S3/DynamoDB emulation)
cd backend
ruff check app tests
pytest -v

# Frontend unit & integration tests + production build
cd frontend
npm test
npm run build
```

---

## AWS Setup Checklist

1. **AWS Credentials**: Configure an IAM user/role locally (`aws configure`) or GitHub Actions OIDC role (`AWS_DEPLOY_ROLE_ARN`)—never commit `.env` or static keys.
2. **Amazon Bedrock Model Access**: Enable access to the configured model (default `us.anthropic.claude-3-5-sonnet-20241022-v2:0`) in `BEDROCK_REGION` (`us-east-1` by default) in the AWS Bedrock console.
3. **Supported Regions**: Ensure `AWS_REGION` / `TRANSCRIBE_REGION` supports Amazon Transcribe for `gu-IN` and `hi-IN` (e.g., `ap-south-1` Mumbai).
4. **SAM CLI**: Install AWS SAM CLI (`sam --version`) to build and deploy `infrastructure/template.yaml`.

See [docs/architecture.md](docs/architecture.md), [docs/api.md](docs/api.md), and [docs/deployment.md](docs/deployment.md) for full details.
