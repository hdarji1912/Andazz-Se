"""Route for generating short-lived S3 pre-signed upload URLs."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from app.config import Settings, get_settings
from app.dependencies import get_db_service, get_s3_service
from app.models.recipe import (
    ApiError,
    ApiResponse,
    ProcessingStatus,
    RecipeRecord,
    UploadUrlRequest,
    UploadUrlResponse,
)
from app.services.dynamodb_service import DatabaseError, DynamoDBService
from app.services.s3_service import S3Service, S3StorageError
from app.utils.validation import AudioValidationError, validate_audio_upload

router = APIRouter(tags=["Upload"])


@router.post(
    "/upload-url",
    response_model=ApiResponse[UploadUrlResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_upload_url(
    payload: UploadUrlRequest,
    settings: Settings = Depends(get_settings),
    s3_service: S3Service = Depends(get_s3_service),
    db_service: DynamoDBService = Depends(get_db_service),
) -> ApiResponse[UploadUrlResponse]:
    """Validate audio metadata, create initial recipe job, and issue a pre-signed S3 PUT URL."""
    try:
        ext, media_format = validate_audio_upload(
            filename=payload.filename,
            content_type=payload.content_type,
            file_size_bytes=payload.file_size_bytes,
            max_size_bytes=settings.max_audio_file_size_bytes,
        )
    except AudioValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ApiError(code=exc.code, message=exc.message).model_dump(),
        ) from exc

    recipe_id = uuid.uuid4().hex[:16]

    try:
        presigned = s3_service.generate_presigned_upload_url(
            owner_id=payload.owner_id,
            recipe_id=recipe_id,
            extension=ext,
            content_type=payload.content_type,
        )
    except S3StorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=ApiError(code=exc.code, message=exc.message).model_dump(),
        ) from exc

    initial_record = RecipeRecord(
        recipe_id=recipe_id,
        owner_id=payload.owner_id,
        title="Voice Note Recipe",
        source_language=payload.language,
        status=ProcessingStatus.UPLOADING,
        s3_key=presigned["s3_key"],
        media_format=media_format,
    )

    try:
        db_service.create_recipe(initial_record)
    except DatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=ApiError(code=exc.code, message=exc.message).model_dump(),
        ) from exc

    response_data = UploadUrlResponse(
        recipe_id=recipe_id,
        upload_url=presigned["upload_url"],
        s3_key=presigned["s3_key"],
        expires_in=presigned["expires_in"],
        status=ProcessingStatus.UPLOADING,
        media_format=media_format,
    )
    return ApiResponse(
        success=True,
        data=response_data,
        message="Pre-signed upload URL generated.",
    )
