"""REST API routes for the programmatic 2D SVG Motion Graphics Engine (Phase 6)."""

from __future__ import annotations

from fastapi import APIRouter, Query
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict

from engines.motion_graphics.schemas import OverlayCompositionSpec
from engines.motion_graphics.svg_builder import (
    build_black_hole_overlay_spec,
    render_overlay_svg,
)

router = APIRouter(prefix="/engines/motion-graphics", tags=["motion-graphics"])


class RenderedOverlayResponse(BaseModel):
    """Structured SVG response paired with alignment metadata."""

    model_config = ConfigDict(extra="forbid")

    overlay_id: str
    width: int
    height: int
    safe_box: tuple[float, float, float, float]
    element_count: int
    svg: str


@router.post(
    "/render-svg",
    response_model=RenderedOverlayResponse,
    summary="Validate an overlay spec and render standalone SVG XML",
)
async def render_svg_overlay(spec: OverlayCompositionSpec) -> RenderedOverlayResponse:
    svg_xml = render_overlay_svg(spec)
    count = (
        len(spec.titles)
        + len(spec.labels)
        + len(spec.arrows)
        + len(spec.legends)
        + len(spec.graphs)
        + len(spec.diagrams)
        + len(spec.transitions)
    )
    return RenderedOverlayResponse(
        overlay_id=spec.overlay_id,
        width=spec.canvas.width,
        height=spec.canvas.height,
        safe_box=spec.canvas.safe_box,
        element_count=count,
        svg=svg_xml,
    )


@router.get(
    "/black-hole/overlay",
    summary="Generate the resolution-aligned black-hole scientific overlay SVG",
)
async def get_black_hole_overlay(
    width: int = Query(default=1080, ge=160, le=7680),
    height: int = Query(default=1920, ge=160, le=7680),
) -> Response:
    spec = build_black_hole_overlay_spec(width=width, height=height)
    return Response(content=render_overlay_svg(spec), media_type="image/svg+xml")
