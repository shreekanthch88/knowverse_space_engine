"""FastAPI dependency providers."""

from __future__ import annotations

from pathlib import Path

from fastapi import Depends

from backend.app.core.config import Settings, get_settings
from backend.app.repositories.project_repository import ProjectRepository
from backend.app.services.project_service import ProjectService
from backend.app.services.template_service import TemplateManager
from engines.blender.adapter import BlenderAdapter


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


def get_template_manager(
    settings: Settings = Depends(get_settings),
) -> TemplateManager:
    """Discover and return the Scientific Template Manager rooted at templates_dir."""
    manager = TemplateManager()
    manager.discover_from_directory(Path(settings.templates_dir))
    return manager


def get_blender_adapter(
    settings: Settings = Depends(get_settings),
) -> BlenderAdapter:
    """Provide the headless Blender engine adapter."""
    return BlenderAdapter(
        executable=settings.blender_executable,
        output_dir=settings.renders_dir,
        timeout_seconds=settings.blender_timeout_seconds,
    )
