"""Modular FFmpeg Cinematic Video Composition Engine (Phase 7)."""

from engines.video_composition.ffmpeg_adapter import FFmpegAdapter, FFmpegAvailability
from engines.video_composition.filtergraph import (
    build_audio_filtergraph,
    build_video_filtergraph,
    compute_expected_duration_seconds,
)
from engines.video_composition.schemas import (
    AudioRole,
    AudioTrackSpec,
    CompositionPlan,
    CompositionResult,
    CompositionSpec,
    ExportPresetName,
    ExportSettings,
    MediaProbeResult,
    TransitionKind,
    VideoClipSpec,
    get_export_preset,
)
from engines.video_composition.service import VideoCompositionService

__all__ = [
    "AudioRole",
    "AudioTrackSpec",
    "CompositionPlan",
    "CompositionResult",
    "CompositionSpec",
    "ExportPresetName",
    "ExportSettings",
    "FFmpegAdapter",
    "FFmpegAvailability",
    "MediaProbeResult",
    "TransitionKind",
    "VideoClipSpec",
    "VideoCompositionService",
    "build_audio_filtergraph",
    "build_video_filtergraph",
    "compute_expected_duration_seconds",
    "get_export_preset",
]
