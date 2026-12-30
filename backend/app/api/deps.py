"""FastAPI dependency providers."""

from __future__ import annotations

from fastapi import Depends

from backend.app.core.config import Settings, get_settings
from backend.app.repositories.project_repository import ProjectRepository
from backend.app.services.project_service import ProjectService


def get_project_repository(
    settings: Settings = Depends(get_settings),
) -> ProjectRepository:
    """Provide a JSON-backed project repository rooted at configured projects_dir."""
    return ProjectRepository(base_dir=settings.projects_dir)


def get_project_service(
    repository: ProjectRepository = Depends(get_project_repository),
) -> ProjectService:
    """Provide the Project & Scene Manager service."""
    return ProjectService(repository=repository)
