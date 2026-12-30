"""Safe disk exporter for generated SVG motion graphics overlays."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi import status

from backend.app.core.exceptions import KnowverseError
from engines.motion_graphics.schemas import OverlayCompositionSpec
from engines.motion_graphics.svg_builder import render_overlay_svg

_SAFE_ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$")


class MotionGraphicsExporter:
    """Writes validated SVG overlays into a managed output directory."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = Path(base_dir).resolve()

    def export_svg(self, spec: OverlayCompositionSpec, *, filename: str | None = None) -> Path:
        stem = filename or f"{spec.overlay_id}.svg"
        if not _SAFE_ID_RE.match(stem) or ".." in stem:
            raise KnowverseError(
                f"Invalid SVG filename '{stem}'.",
                code="INVALID_OVERLAY_FILENAME",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if not stem.lower().endswith(".svg"):
            stem = f"{stem}.svg"
        self.base_dir.mkdir(parents=True, exist_ok=True)
        target = (self.base_dir / stem).resolve()
        if not target.is_relative_to(self.base_dir):
            raise KnowverseError(
                "Invalid SVG output path.",
                code="INVALID_OVERLAY_FILENAME",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        target.write_text(render_overlay_svg(spec), encoding="utf-8")
        return target
