"""Service package for KNOWVERSE SCIENCE ENGINE."""

from backend.app.services.project_service import ProjectService
from backend.app.services.template_service import TemplateManager

__all__ = ["ProjectService", "TemplateManager"]
