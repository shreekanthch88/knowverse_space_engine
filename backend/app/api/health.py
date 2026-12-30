"""Health check endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.app.core.config import Settings, get_settings
from backend.app.schemas.common import HealthResponse

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Service health check",
    description="Returns service health status, brand metadata, version, and environment.",
)
async def get_health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return a lightweight health payload with no external service dependencies."""
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        brand=settings.brand,
        version=settings.app_version,
        environment=settings.environment,
        phase="phase_1_foundation",
    )
