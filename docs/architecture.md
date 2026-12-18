# Andaaz Se — AWS Serverless & Multimodal Architecture

## System Architecture

```mermaid
flowchart LR
    User["User Browser"] -->|HTTPS| CF["CloudFront + OAC"]
    CF -->|Private Read| WebS3["Frontend S3 Bucket (Private)"]
    User -->|"REST API (CORS)"| APIGW["API Gateway HTTP API v2"]
    APIGW --> ApiLambda["API Lambda (FastAPI + Mangum)"]
    ApiLambda -->|"1. Pre-signed PUT"| AudioS3["Audio S3 Bucket (Private + SSE)"]
    User -->|"2. Direct PUT Audio"| AudioS3
    ApiLambda -->|"3. Recipe Job CRUD"| DDB["DynamoDB (AndaazSeRecipes)"]
    ApiLambda -->|"4. Enqueue Job"| SQS["SQS Processing Queue"]
    SQS -->|Batch=1| WorkerLambda["Worker Lambda"]
    SQS -->|"Max 3 Retries"| DLQ["SQS Dead Letter Queue"]
    WorkerLambda -->|"5. Speech-to-Text"| Transcribe["Amazon Transcribe (gu-IN / hi-IN)"]
    Transcribe -->|"6. Transcript JSON"| AudioS3
    WorkerLambda -->|"7. Strands Agents"| Bedrock["Amazon Bedrock"]
    WorkerLambda -->|"8. READY / FAILED"| DDB
    Monitoring["CloudWatch Logs, Alarms & AWS Budgets"] -.-> ApiLambda & WorkerLambda & SQS
```

---

## AWS Resource Inventory (Managed by Terraform)

| Module | AWS Resources | Purpose |
|---|---|---|
| `modules/frontend` | Private S3 bucket, SSE-S3, Public Access Block | Stores React `dist/` bundle |
| `modules/cloudfront` | CloudFront Distribution, OAC, S3 Bucket Policy | HTTPS delivery + React Router SPA fallback (`403/404 -> /index.html`) |
| `modules/s3` | Private Audio S3 bucket, CORS, TLS bucket policy, Lifecycle | Stores voice notes (`7d` expiry) & Transcribe JSON (`30d` expiry) |
| `modules/dynamodb` | On-Demand Table (`PK`, `SK`), `RecipeIdIndex`, `OwnerCreatedAtIndex`, PITR | Stores recipe state, transcripts, ingredients, Andaz Meter |
| `modules/sqs` | Processing Queue (`visibility = 360s`) + DLQ (`14d` retention) | Buffers async transcription & AI jobs reliably |
| `modules/bedrock` | `aws_bedrock_foundation_models` check + scoped IAM policy | Restricts Bedrock invocation to configured `bedrock_model_id` |
| `modules/iam` | `lambda_api` role, `lambda_worker` role, GitHub OIDC provider & role | Least-privilege IAM separation (only Worker can call Bedrock/Transcribe) |
| `modules/lambda_api` | Python 3.12 Lambda (`app.main.handler`) + Log Group | Serves FastAPI endpoints via Mangum |
| `modules/lambda_worker` | Python 3.12 Lambda (`app.worker.lambda_handler`) + SQS ESM | Runs Transcribe + Strands Agents + DynamoDB updates |
| `modules/api_gateway` | HTTP API v2 + `$default` throttling + Access Logs | Public HTTPS API frontend integration |
| `modules/monitoring` | CloudWatch Alarms (API errors, Worker errors, DLQ depth, age), SNS, Budget | Failure & cost alerting |

---

## Request, Audio Processing & AI Flows

1. **Upload Flow:** Browser calls `POST /upload-url` → API Lambda validates extension/size, creates `UPLOADING` record in DynamoDB, returns short-lived S3 pre-signed PUT URL → Browser uploads audio directly to private S3.
2. **Async Queue Flow:** Browser calls `POST /recipes/process` → API Lambda verifies audio exists in S3, transitions status to `UPLOADED` idempotently, and enqueues `{ recipe_id, owner_id, s3_key, language }` onto SQS.
3. **Worker & AI Flow:** Worker Lambda receives SQS message → marks `TRANSCRIBING` via DynamoDB `ConditionExpression` → runs Amazon Transcribe (`gu-IN` / `hi-IN`) → saves verbatim transcript (`TRANSCRIBED`) → runs Strands Agent + Amazon Bedrock (`UNDERSTANDING`) → validates zero-hallucination constraints & computes Andaz Meter → saves `READY` record (or `FAILED` with safe error code).
4. **Multimodal Extension (`agents/`):** For video + audio recipes, `agents/orchestrator/main.py` coordinates `AudioAgent`, `VisionAgent` (FFmpeg frames + Bedrock multimodal), `TimestampAgent`, `MeasurementAgent` (`Weight = Volume * Density`), and `RecipeAgent`.

---

## IAM Security Model

- **`lambda_api` role:** S3 `PutObject`/`GetObject`/`DeleteObject` on audio bucket, DynamoDB CRUD/Query on `RecipesTable`, `sqs:SendMessage` on processing queue. **Zero Bedrock or Transcribe access.**
- **`lambda_worker` role:** `sqs:ReceiveMessage`/`DeleteMessage`, S3 read/write on audio bucket, DynamoDB `GetItem`/`UpdateItem`/`Query`, `transcribe:StartTranscriptionJob`/`GetTranscriptionJob`, and `bedrock:InvokeModel*` scoped strictly to `var.bedrock_model_id`.
- **GitHub Actions OIDC:** Uses `sts:AssumeRoleWithWebIdentity` restricted to `repo:hdarji1912/Andazz-Se:ref:refs/heads/<branch>`—zero static IAM keys.
