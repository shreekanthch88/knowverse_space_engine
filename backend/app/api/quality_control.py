"""REST API routes for Phase 9 Quality Control."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from backend.app.api.deps import get_project_service
from backend.app.services.project_service import ProjectService
from quality_control.engine import QualityControlEngine
from quality_control.schemas import QualityReport

router = APIRouter(prefix="/qc", tags=["quality-control"])


class ProjectQCRequest(BaseModel):
    """Optional media/log paths to include in a project QC evaluation."""

    model_config = ConfigDict(extra="forbid")

    frames_dir: str | None = None
    expected_frames: int | None = Field(default=None, ge=1)
    video_path: str | None = None
    audio_path: str | None = None
    actual_width: int | None = Field(default=None, ge=1)
    actual_height: int | None = Field(default=None, ge=1)
    actual_video_duration: float | None = Field(default=None, ge=0.0)
    render_log_path: str | None = None
    black_frame_threshold: float = Field(default=5.0, ge=0.0, le=50.0)
    max_av_drift_seconds: float = Field(default=0.25, gt=0.0, le=10.0)


@router.post(
    "/projects/{project_id}/review",
    response_model=QualityReport,
    summary="Run technical QC, scientific-review checklist, and asset-licensing audit on a project",
)
async def review_project(
    project_id: str,
    payload: ProjectQCRequest = ProjectQCRequest(),
    project_service: ProjectService = Depends(get_project_service),
) -> QualityReport:
    project_response = project_service.get_project(project_id)
    engine = QualityControlEngine()
    return engine.evaluate_project(
        project_response.project,
        frames_dir=Path(payload.frames_dir) if payload.frames_dir else None,
        expected_frames=payload.expected_frames,
        video_path=Path(payload.video_path) if payload.video_path else None,
        audio_path=Path(payload.audio_path) if payload.audio_path else None,
        actual_width=payload.actual_width,
        actual_height=payload.actual_height,
        actual_video_duration=payload.actual_video_duration,
        render_log_path=Path(payload.render_log_path) if payload.render_log_path else None,
        black_frame_threshold=payload.black_frame_threshold,
        max_av_drift_seconds=payload.max_av_drift_seconds,
    )
