"""High-level VideoCompositionService managing dry-run plans and MP4 exports."""

from __future__ import annotations

from pathlib import Path

from fastapi import status

from backend.app.core.exceptions import KnowverseError
from engines.video_composition.ffmpeg_adapter import FFmpegAdapter, FFmpegAvailability
from engines.video_composition.filtergraph import compute_expected_duration_seconds
from engines.video_composition.schemas import (
    CompositionPlan,
    CompositionResult,
    CompositionSpec,
)


class VideoCompositionService:
    """Coordinates FFmpeg availability checks, plans, and safe output paths."""

    def __init__(self, adapter: FFmpegAdapter, *, exports_dir: Path = Path("exports")) -> None:
        self.adapter = adapter
        self.exports_dir = Path(exports_dir).resolve()

    def _job_paths(self, composition_id: str) -> tuple[Path, Path]:
        if ".." in composition_id or "/" in composition_id or "\\" in composition_id:
            raise KnowverseError(
                f"Invalid composition_id '{composition_id}'.",
                code="INVALID_COMPOSITION_ID",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        job_dir = (self.exports_dir / composition_id).resolve()
        if not job_dir.is_relative_to(self.exports_dir) or job_dir == self.exports_dir:
            raise KnowverseError(
                "Invalid export directory path.",
                code="INVALID_COMPOSITION_ID",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return job_dir / f"{composition_id}.mp4", job_dir / "export_report.json"

    def status(self) -> FFmpegAvailability:
        return self.adapter.detect()

    def plan(self, spec: CompositionSpec) -> CompositionPlan:
        availability = self.adapter.detect()
        output_path, _ = self._job_paths(spec.composition_id)
        cmd, filter_complex = self.adapter.build_command(
            spec,
            output_path=output_path,
            ffmpeg_executable=availability.ffmpeg_executable or "ffmpeg",
        )
        return CompositionPlan(
            composition_id=spec.composition_id,
            ffmpeg_available=availability.ffmpeg_available,
            ffprobe_available=availability.ffprobe_available,
            expected_duration_seconds=compute_expected_duration_seconds(spec),
            aspect_ratio_label=spec.export.aspect_ratio_label,
            output_path=str(output_path),
            filter_complex=filter_complex,
            command_preview=cmd,
            spec=spec,
        )

    def export(self, spec: CompositionSpec) -> CompositionResult:
        output_path, report_path = self._job_paths(spec.composition_id)
        return self.adapter.compose(spec, output_path=output_path, report_path=report_path)
