# Andaaz Se REST API Reference

All endpoints return a consistent JSON envelope:

```json
{
  "success": true,
  "data": { ... },
  "message": "...",
  "error": null
}
```

Error responses use `"success": false` with structured `"error": { "code": "...", "message": "..." }`. Internal AWS stack traces or credentials are never exposed.

---

## Endpoints

### `GET /health`
Returns service health and environment status (`200 OK`).

### `POST /upload-url`
Validates audio metadata (`wav`, `mp3`, `mp4`, `m4a`, `flac`, `ogg`, `amr`, max 25 MB), creates an initial `UPLOADING` record in DynamoDB, and returns a short-lived S3 pre-signed PUT URL.

Request:
```json
{
  "filename": "thepla.wav",
  "content_type": "audio/wav",
  "file_size_bytes": 245760,
  "language": "gu-IN",
  "owner_id": "family-kitchen"
}
```

### `POST /recipes/process`
Verifies the audio object exists in S3, transitions status to `UPLOADED`, and triggers the async Worker Lambda (or FastAPI `BackgroundTasks` locally) (`202 Accepted`). Idempotent for already-processing or completed recipes.

Request:
```json
{
  "recipe_id": "a1b2c3d4e5f60718",
  "s3_key": "uploads/family-kitchen/a1b2c3d4e5f60718.wav",
  "language": "gu-IN",
  "owner_id": "family-kitchen"
}
```

### `GET /recipes/{id}/status`
Lightweight polling endpoint returning `{ recipe_id, status, source_language, title, error_message, error_code, created_at, updated_at }`.

### `GET /recipes`
Lists recipes for `owner_id` (query parameter or `X-User-Id` header, defaulting to `family-kitchen`) sorted newest-first using DynamoDB `OwnerCreatedAtIndex`.

### `GET /recipes/{id}`
Returns the full `RecipeRecord` including `transcript`, `ingredients`, `steps`, `unclear_notes`, and `andaz_meter`.

### `PUT /recipes/{id}`
Updates editable recipe fields (`title`, `source_language`, `servings`, `prep_time_minutes`, `cook_time_minutes`, `ingredients`, `steps`, `unclear_notes`, `transcript`) and automatically recalculates `andaz_meter` and `review_required`.

### `DELETE /recipes/{id}`
Deletes the recipe record from DynamoDB and cleans up associated audio and transcript JSON files in S3.
