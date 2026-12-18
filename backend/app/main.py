"""FastAPI application entrypoint and AWS Lambda Mangum handler."""

from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from mangum import Mangum

from app.config import get_settings
from app.models.recipe import ApiError, ApiResponse
from app.routes import recipes, upload
from app.routes import status as status_routes

settings = get_settings()

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Create and configure the Andaaz Se FastAPI application."""
    cfg = get_settings()
    app = FastAPI(
        title=cfg.app_name,
        version="1.0.0",
        description="Preserving traditional Indian recipes from spoken Gujarati and Hindi voice notes.",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
        detail = exc.detail
        if isinstance(detail, dict) and "code" in detail and "message" in detail:
            error_obj = ApiError(**detail)
        else:
            error_obj = ApiError(code="HTTP_ERROR", message=str(detail))
        body = ApiResponse(success=False, error=error_obj).model_dump(mode="json")
        return JSONResponse(status_code=exc.status_code, content=body)

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        body = ApiResponse(
            success=False,
            error=ApiError(
                code="VALIDATION_ERROR",
                message="Invalid request payload.",
                details=exc.errors(),
            ),
        ).model_dump(mode="json")
        return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, content=body)

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled API exception: %s", type(exc).__name__)
        body = ApiResponse(
            success=False,
            error=ApiError(
                code="INTERNAL_ERROR",
                message="An unexpected server error occurred.",
            ),
        ).model_dump(mode="json")
        return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content=body)

    app.include_router(status_routes.router)
    app.include_router(upload.router)
    app.include_router(recipes.router)
    return app


app = create_app()
handler = Mangum(app, lifespan="off")
