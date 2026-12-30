"""REST API routes for Scientific Template discovery, inspection, and configuration."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from backend.app.api.deps import get_template_manager
from backend.app.schemas.common import SubjectFamily
from backend.app.schemas.template import (
    TemplateConfigurationResult,
    TemplateConfigureRequest,
    TemplateManifest,
    TemplateSummary,
)
from backend.app.services.template_service import TemplateManager

router = APIRouter(prefix="/templates", tags=["templates"])


@router.get(
    "",
    response_model=list[TemplateSummary],
    summary="Discover available scientific templates",
)
async def list_templates(
    subject_family: SubjectFamily | None = Query(default=None),
    tag: str | None = Query(default=None),
    all_versions: bool = Query(default=False),
    manager: TemplateManager = Depends(get_template_manager),
) -> list[TemplateSummary]:
    return manager.list_templates(
        subject_family=subject_family,
        tag=tag,
        all_versions=all_versions,
    )


@router.get(
    "/{subject}/{slug}/versions",
    response_model=list[str],
    summary="List registered semantic versions for a template",
)
async def list_template_versions(
    subject: str,
    slug: str,
    manager: TemplateManager = Depends(get_template_manager),
) -> list[str]:
    return manager.list_versions(f"{subject}/{slug}")


@router.get(
    "/{subject}/{slug}",
    response_model=TemplateManifest,
    summary="Fetch a template manifest (latest version by default)",
)
async def get_template_manifest(
    subject: str,
    slug: str,
    version: str | None = Query(default=None, pattern=r"^\d+\.\d+\.\d+$"),
    manager: TemplateManager = Depends(get_template_manager),
) -> TemplateManifest:
    return manager.get_manifest(f"{subject}/{slug}", version=version)


@router.post(
    "/{subject}/{slug}/configure",
    response_model=TemplateConfigurationResult,
    summary="Validate template parameters and generate declarative scene configuration",
)
async def configure_template(
    subject: str,
    slug: str,
    payload: TemplateConfigureRequest,
    manager: TemplateManager = Depends(get_template_manager),
) -> TemplateConfigurationResult:
    return manager.configure_template(
        f"{subject}/{slug}",
        payload.parameters,
        version=payload.version,
        render_profile=payload.render_profile,
    )
