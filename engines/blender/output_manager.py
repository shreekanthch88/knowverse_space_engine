"""Render output directory and report management."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from fastapi import status

from backend.app.core.exceptions import KnowverseError
from scene_builder.scene_spec import SceneSpec

_SAFE_ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$")


class RenderOutputManager:
    """Manages per-job output directories, input specs, and render reports."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = Path(base_dir).resolve()

    def _validate_id(self, value: str, label: str) -> str:
        if not _SAFE_ID_RE.match(value) or ".." in value:
            raise KnowverseError(
                f"Invalid {label} '{value}'.",
                code="INVALID_RENDER_ID",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return value

    def prepare_job_dir(self, job_id: str) -> Path:
        safe_id = self._validate_id(job_id, "job_id")
        job_dir = (self.base_dir / safe_id).resolve()
        if not job_dir.is_relative_to(self.base_dir) or job_dir == self.base_dir:
            raise KnowverseError(
                "Invalid render output path.",
                code="INVALID_RENDER_ID",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        (job_dir / "frames").mkdir(parents=True, exist_ok=True)
        return job_dir

    def write_scene_spec(self, job_dir: Path, spec: SceneSpec) -> Path:
        spec_path = job_dir / "scene_spec.json"
        spec_path.write_text(spec.model_dump_json(indent=2), encoding="utf-8")
        return spec_path

    def write_render_report(self, job_dir: Path, report: dict[str, Any]) -> Path:
        report_path = job_dir / "render_report.json"
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report_path

    def collect_rendered_frames(self, job_dir: Path) -> list[Path]:
        frames_dir = job_dir / "frames"
        if not frames_dir.is_dir():
            return []
        return sorted(
            path
            for path in frames_dir.iterdir()
            if path.is_file() and path.suffix.lower() in {".png", ".jpg", ".jpeg"} and path.stat().st_size > 0
        )
