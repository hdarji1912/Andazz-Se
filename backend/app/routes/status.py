"""Health check and asynchronous recipe processing status routes."""

from __future__ import annotations

from typing import Dict

from fastapi import APIRouter, Depends, HTTPException, status

from app.config import Settings, get_settings
from app.dependencies import get_db_service
from app.models.recipe import ApiError, ApiResponse, ProcessingStatusResponse
from app.services.dynamodb_service import DatabaseError, DynamoDBService

router = APIRouter(tags=["Status"])


@router.get("/health", response_model=ApiResponse[Dict[str, str]])
def health_check(settings: Settings = Depends(get_settings)) -> ApiResponse[Dict[str, str]]:
    """Return service health metadata without leaking sensitive configuration."""
    return ApiResponse(
        success=True,
        data={
            "status": "healthy",
            "service": settings.app_name,
            "environment": settings.app_env,
        },
        message="Andaaz Se backend is operational.",
    )


@router.get(
    "/recipes/{recipe_id}/status",
    response_model=ApiResponse[ProcessingStatusResponse],
)
def get_recipe_status(
    recipe_id: str,
    db_service: DynamoDBService = Depends(get_db_service),
) -> ApiResponse[ProcessingStatusResponse]:
    """Return current asynchronous processing status for a recipe."""
    try:
        record = db_service.get_recipe(recipe_id)
    except DatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=ApiError(code=exc.code, message=exc.message).model_dump(),
        ) from exc

    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ApiError(code="RECIPE_NOT_FOUND", message="Recipe job not found.").model_dump(),
        )

    status_payload = ProcessingStatusResponse(
        recipe_id=record.recipe_id,
        status=record.status,
        source_language=record.source_language,
        title=record.title,
        error_message=record.error_message,
        error_code=record.error_code,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )
    return ApiResponse(success=True, data=status_payload)
