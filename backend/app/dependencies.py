"""FastAPI dependency providers for AWS services and pipeline."""

from __future__ import annotations

from fastapi import Depends

from app.config import Settings, get_settings
from app.services.dynamodb_service import DynamoDBService
from app.services.pipeline import RecipePipeline
from app.services.s3_service import S3Service


def get_s3_service(settings: Settings = Depends(get_settings)) -> S3Service:
    """Provide S3Service configured from environment settings."""
    return S3Service(settings=settings)


def get_db_service(settings: Settings = Depends(get_settings)) -> DynamoDBService:
    """Provide DynamoDBService configured from environment settings."""
    return DynamoDBService(settings=settings)


def get_pipeline(
    settings: Settings = Depends(get_settings),
    s3_service: S3Service = Depends(get_s3_service),
    db_service: DynamoDBService = Depends(get_db_service),
) -> RecipePipeline:
    """Provide RecipePipeline configured with active service instances."""
    return RecipePipeline(
        settings=settings,
        s3_service=s3_service,
        db_service=db_service,
    )
