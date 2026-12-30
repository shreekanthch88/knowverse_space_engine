"""REST API routes for FFmpeg cinematic video composition (Phase 7)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.app.api.deps import get_video_composition_service
from engines.video_composition.ffmpeg_adapter import FFmpegAvailability
from engines.video_composition.schemas import (
    CompositionPlan,
    CompositionResult,
    CompositionSpec,
    ExportPresetName,
    ExportSettings,
    get_export_preset,
)
from engines.video_composition.service import VideoCompositionService

router = APIRouter(prefix="/engines/composition", tags=["composition"])


@router.get(
    "/status",
    response_model=FFmpegAvailability,
    summary="Check whether FFmpeg and FFprobe are available on this host",
)
async def get_composition_status(
    service: VideoCompositionService = Depends(get_video_composition_service),
) -> FFmpegAvailability:
    return service.status()


@router.get(
    "/presets",
    response_model=list[ExportSettings],
    summary="List vertical (9:16) and horizontal (16:9) export presets",
)
async def list_export_presets() -> list[ExportSettings]:
    return [get_export_preset(preset) for preset in ExportPresetName]


@router.post(
    "/plan",
    response_model=CompositionPlan,
    summary="Validate composition timeline and preview FFmpeg filtergraph & command",
)
async def plan_composition(
    spec: CompositionSpec,
    service: VideoCompositionService = Depends(get_video_composition_service),
) -> CompositionPlan:
    return service.plan(spec)


@router.post(
    "/export",
    response_model=CompositionResult,
    summary="Export final MP4 via FFmpeg (returns 503 if FFmpeg is not installed)",
)
async def export_composition(
    spec: CompositionSpec,
    service: VideoCompositionService = Depends(get_video_composition_service),
) -> CompositionResult:
    return service.export(spec)
