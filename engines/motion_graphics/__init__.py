"""Programmatic SVG 2D Motion Graphics Engine (Phase 6)."""

from engines.motion_graphics.exporter import MotionGraphicsExporter
from engines.motion_graphics.schemas import (
    CalloutArrowElement,
    CanvasSpec,
    DiagramEdge,
    DiagramElement,
    DiagramNode,
    ElementAnimation,
    GraphElement,
    GraphPoint,
    LegendElement,
    LegendItem,
    OverlayCompositionSpec,
    ScientificLabelElement,
    TitleCardElement,
    TransitionGraphicElement,
    TransitionStyle,
    TypographyStyle,
)
from engines.motion_graphics.svg_builder import (
    build_black_hole_overlay_spec,
    render_overlay_svg,
)

__all__ = [
    "CalloutArrowElement",
    "CanvasSpec",
    "DiagramEdge",
    "DiagramElement",
    "DiagramNode",
    "ElementAnimation",
    "GraphElement",
    "GraphPoint",
    "LegendElement",
    "LegendItem",
    "MotionGraphicsExporter",
    "OverlayCompositionSpec",
    "ScientificLabelElement",
    "TitleCardElement",
    "TransitionGraphicElement",
    "TransitionStyle",
    "TypographyStyle",
    "build_black_hole_overlay_spec",
    "render_overlay_svg",
]
