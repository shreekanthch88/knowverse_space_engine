"""Top-level API router aggregating versioned route modules."""

from __future__ import annotations

from fastapi import APIRouter

from backend.app.api.composition import router as composition_router
from backend.app.api.health import router as health_router
from backend.app.api.motion_graphics import router as motion_graphics_router
from backend.app.api.projects import router as projects_router
from backend.app.api.quality_control import router as qc_router
from backend.app.api.render_jobs import router as render_jobs_router
from backend.app.api.rendering import router as rendering_router
from backend.app.api.templates import router as templates_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(projects_router)
api_router.include_router(templates_router)
api_router.include_router(rendering_router)
api_router.include_router(motion_graphics_router)
api_router.include_router(composition_router)
api_router.include_router(render_jobs_router)
api_router.include_router(qc_router)
