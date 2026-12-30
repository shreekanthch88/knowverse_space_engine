"""Top-level API router aggregating versioned route modules."""

from __future__ import annotations

from fastapi import APIRouter

from backend.app.api.health import router as health_router
from backend.app.api.projects import router as projects_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(projects_router)
