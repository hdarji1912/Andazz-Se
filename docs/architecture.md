# Andaaz Se Architecture

## Serverless Overview

Andaaz Se uses a fully serverless AWS architecture designed for low idle cost, private media storage, and non-blocking asynchronous speech + AI processing.

```mermaid
flowchart LR
    UI["React Frontend (S3 + CloudFront)"] -->|"1. POST /upload-url"| APIGW["Amazon API Gateway (HTTP API)"]
    APIGW --> APILambda["API Lambda (FastAPI + Mangum)"]
    APILambda -->|"2. Create UPLOADING item"| DDB["Amazon DynamoDB (AndaazSeRecipes)"]
    APILambda -->|"3. Pre-signed PUT URL"| UI
    UI -->|"4. Direct PUT audio"| S3["Private Amazon S3 Bucket"]
    UI -->|"5. POST /recipes/process"| APIGW
    APILambda -->|"6. Async Event invoke"| Worker["Worker Lambda"]
    Worker -->|"7. Batch job (gu-IN / hi-IN)"| Transcribe["Amazon Transcribe"]
    Transcribe -->|"8. Transcript JSON"| S3
    Worker -->|"9. Extract + Validate"| Agent["Strands Agent + Amazon Bedrock"]
    Agent -->|"10. Structured Recipe + Andaz Meter"| DDB
    UI -->|"11. Poll GET /recipes/:id/status & GET /recipes/:id"| APIGW
```

---

## Asynchronous State Machine & Idempotency

Every recipe job transitions through strict DynamoDB states:

`UPLOADING` → `UPLOADED` → `TRANSCRIBING` → `TRANSCRIBED` → `UNDERSTANDING` → `READY` (or `FAILED`)

- Duplicate `POST /recipes/process` calls inspect the existing status and return `202 Accepted` idempotently without launching duplicate Transcribe jobs.
- Worker transitions use DynamoDB `ConditionExpression` guards (`#cond_status IN (...)`) so concurrent invocations cannot overwrite or duplicate active work.

---

## DynamoDB Key & GSI Design

Table: `AndaazSeRecipes-{env}` (`PAY_PER_REQUEST`, Point-in-Time Recovery enabled)

- **Primary Key**: `PK = USER#<owner_id>`, `SK = RECIPE#<recipe_id>`
- **GSI 1 (`RecipeIdIndex`)**: Partition Key `recipe_id` — enables O(1) Query lookups for `/recipes/{id}`, `/recipes/{id}/status`, `PUT`, and `DELETE` without full-table scans.
- **GSI 2 (`OwnerCreatedAtIndex`)**: Partition Key `PK`, Sort Key `created_at` — returns a user's recipes sorted newest-first via `Query(..., ScanIndexForward=False)`.

---

## The Andaz Meter

The Andaz Meter classifies each ingredient measurement into three states:

1. **`explicit`**: Concrete numeric/spoken count with a standard culinary unit (e.g., *"2 cups wheat flour"*, *"ek chamach tel"*).
2. **`estimated`**: Traditional non-standardized unit (e.g., *"do mutthi besan"*, *"ek katori dal"*) requiring user confirmation.
3. **`not_specified`**: Approximate or taste-based expression (e.g., *"thoda sa namak"*, *"zarurat ke hisab se pani"*) where `quantity` and `unit` stay `null` and `original_phrase` is preserved verbatim.

`enforce_no_hallucinated_values` audits every AI output to guarantee vague phrases never receive silently fabricated quantities or cooking times.
