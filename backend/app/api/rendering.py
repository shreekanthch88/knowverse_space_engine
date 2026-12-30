"""REST API routes for headless Blender engine status, planning, and rendering (Phase 4)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from backend.app.api.deps import get_blender_adapter, get_template_manager
from backend.app.schemas.common import RenderProfile
from backend.app.services.template_service import TemplateManager
from engines.blender.adapter import BlenderAdapter, BlenderAvailability, BlenderRenderResult
from engines.blender.scene_translator import build_black_hole_scene_spec
from scene_builder.scene_spec import RenderEngineName, SceneSpec

router = APIRouter(prefix="/engines/blender", tags=["blender"])


class BlackHoleRenderRequest(BaseModel):
    """Request to build a SceneSpec or trigger a headless Blender render."""

    model_config = ConfigDict(extra="forbid")

    job_id: str = Field(default="black-hole-preview-001", min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$")
    render_profile: RenderProfile = Field(default=RenderProfile.PREVIEW)
    frame_end: int = Field(default=1, ge=1, le=300)
    engine: RenderEngineName | None = Field(default=None)
    save_blend: bool = Field(default=False)
    parameters: dict[str, Any] = Field(default_factory=dict)


class BlenderPlanResponse(BaseModel):
    """Preview of the generated SceneSpec and exact CLI command without executing Blender."""

    model_config = ConfigDict(extra="forbid")

    blender_available: bool
    blender_version: str | None = None
    command_preview: list[str]
    scene_spec: SceneSpec


@router.get(
    "/status",
    response_model=BlenderAvailability,
    summary="Check whether headless Blender is available on this host",
)
async def get_blender_status(
    adapter: BlenderAdapter = Depends(get_blender_adapter),
) -> BlenderAvailability:
    return adapter.detect()


@router.post(
    "/black-hole/plan",
    response_model=BlenderPlanResponse,
    summary="Generate a Blender SceneSpec and CLI command preview without rendering",
)
async def plan_black_hole_scene(
    payload: BlackHoleRenderRequest,
    adapter: BlenderAdapter = Depends(get_blender_adapter),
    template_manager: TemplateManager = Depends(get_template_manager),
) -> BlenderPlanResponse:
    configured = template_manager.configure_template(
        "astronomy/black_hole_basic",
        payload.parameters,
        render_profile=payload.render_profile,
    )
    spec = build_black_hole_scene_spec(
        configured.scene_config,
        scene_id=payload.job_id,
        render_profile=payload.render_profile,
        frame_end=payload.frame_end,
        engine=payload.engine,
    )
    availability = adapter.detect()
    cmd = adapter.build_command(
        blender_executable=availability.executable or "blender",
        spec_path=Path("renders") / payload.job_id / "scene_spec.json",
        output_dir=Path("renders") / payload.job_id / "frames",
        save_blend_path=(Path("renders") / payload.job_id / f"{spec.scene_id}.blend") if payload.save_blend else None,
    )
    return BlenderPlanResponse(
        blender_available=availability.available,
        blender_version=availability.version,
        command_preview=cmd,
        scene_spec=spec,
    )


@router.post(
    "/black-hole/render",
    response_model=BlenderRenderResult,
    summary="Run a real headless Blender render (returns 503 if Blender is not installed)",
)
async def render_black_hole_scene(
    payload: BlackHoleRenderRequest,
    adapter: BlenderAdapter = Depends(get_blender_adapter),
    template_manager: TemplateManager = Depends(get_template_manager),
) -> BlenderRenderResult:
    configured = template_manager.configure_template(
        "astronomy/black_hole_basic",
        payload.parameters,
        render_profile=payload.render_profile,
    )
    spec = build_black_hole_scene_spec(
        configured.scene_config,
        scene_id=payload.job_id,
        render_profile=payload.render_profile,
        frame_end=payload.frame_end,
        engine=payload.engine,
    )
    return adapter.render(spec, job_id=payload.job_id, save_blend=payload.save_blend)
