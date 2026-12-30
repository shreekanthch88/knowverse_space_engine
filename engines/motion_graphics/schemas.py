"""Pydantic schemas for programmatic 2D SVG motion graphics and overlays."""

from __future__ import annotations

import re
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

_HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _validate_hex(value: str) -> str:
    if not _HEX_COLOR_RE.match(value):
        raise ValueError(f"Expected 6-digit hex color like '#FFFFFF', got '{value}'")
    return value.upper()


class TransitionStyle(StrEnum):
    """Supported 2D transition graphic styles."""

    WIPE_HORIZONTAL = "wipe_horizontal"
    FADE_BLACK = "fade_black"
    IRIS_OPEN = "iris_open"


class TypographyStyle(BaseModel):
    """Reusable typography settings for titles, labels, and legends."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    font_family: str = Field(default="Inter, Arial, sans-serif", min_length=1, max_length=120)
    font_size: float = Field(default=32.0, gt=6.0, le=300.0)
    font_weight: Literal["normal", "bold", "600", "700", "800"] = "600"
    color: str = Field(default="#F8FAFC")
    letter_spacing: float = Field(default=0.0, ge=-5.0, le=40.0)
    text_anchor: Literal["start", "middle", "end"] = "start"

    @field_validator("color")
    @classmethod
    def check_color(cls, value: str) -> str:
        return _validate_hex(value)


class ElementAnimation(BaseModel):
    """Declarative SMIL animation applied to an overlay SVG group."""

    model_config = ConfigDict(extra="forbid")

    effect: Literal["none", "fade_in", "slide_up", "draw_in"] = "fade_in"
    start_seconds: float = Field(default=0.0, ge=0.0, le=3600.0)
    duration_seconds: float = Field(default=0.8, gt=0.0, le=60.0)


class CanvasSpec(BaseModel):
    """Target SVG overlay canvas dimensions aligned to rendered video frames."""

    model_config = ConfigDict(extra="forbid")

    width: int = Field(default=1080, ge=160, le=7680)
    height: int = Field(default=1920, ge=160, le=7680)
    background_color: str | None = Field(
        default=None,
        description="Optional hex background color; None keeps canvas transparent for compositing.",
    )
    safe_margin_ratio: float = Field(default=0.06, ge=0.0, le=0.25)

    @field_validator("background_color")
    @classmethod
    def check_bg(cls, value: str | None) -> str | None:
        return None if value is None else _validate_hex(value)

    @property
    def safe_box(self) -> tuple[float, float, float, float]:
        mx = round(self.width * self.safe_margin_ratio, 2)
        my = round(self.height * self.safe_margin_ratio, 2)
        return (mx, my, round(self.width - mx, 2), round(self.height - my, 2))


class TitleCardElement(BaseModel):
    """Headline and optional subtitle/eyebrow badge."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    element_id: str = Field(..., min_length=1, max_length=64)
    title: str = Field(..., min_length=1, max_length=200)
    subtitle: str | None = Field(default=None, max_length=300)
    eyebrow: str | None = Field(default=None, max_length=100)
    x: float = Field(..., ge=0.0)
    y: float = Field(..., ge=0.0)
    style: TypographyStyle = Field(default_factory=lambda: TypographyStyle(font_size=56.0, font_weight="800", text_anchor="middle"))
    accent_color: str = Field(default="#FF9A3C")
    animation: ElementAnimation = Field(default_factory=ElementAnimation)

    @field_validator("accent_color")
    @classmethod
    def check_accent(cls, value: str) -> str:
        return _validate_hex(value)


class ScientificLabelElement(BaseModel):
    """Positioned explanatory label with optional subtle backdrop pill."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    element_id: str = Field(..., min_length=1, max_length=64)
    text: str = Field(..., min_length=1, max_length=160)
    subtext: str | None = Field(default=None, max_length=200)
    x: float = Field(..., ge=0.0)
    y: float = Field(..., ge=0.0)
    style: TypographyStyle = Field(default_factory=lambda: TypographyStyle(font_size=28.0, font_weight="600"))
    badge_color: str | None = Field(default="#0F172A")
    border_color: str | None = Field(default="#38BDF8")
    animation: ElementAnimation = Field(default_factory=ElementAnimation)

    @field_validator("badge_color", "border_color")
    @classmethod
    def check_colors(cls, value: str | None) -> str | None:
        return None if value is None else _validate_hex(value)


class CalloutArrowElement(BaseModel):
    """Vector arrow connecting a label origin to a target feature coordinate."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    element_id: str = Field(..., min_length=1, max_length=64)
    x1: float = Field(..., ge=0.0)
    y1: float = Field(..., ge=0.0)
    x2: float = Field(..., ge=0.0)
    y2: float = Field(..., ge=0.0)
    color: str = Field(default="#38BDF8")
    stroke_width: float = Field(default=3.0, gt=0.5, le=20.0)
    dashed: bool = Field(default=False)
    animation: ElementAnimation = Field(default_factory=lambda: ElementAnimation(effect="draw_in"))

    @field_validator("color")
    @classmethod
    def check_color(cls, value: str) -> str:
        return _validate_hex(value)


class LegendItem(BaseModel):
    """Single color-coded entry in a scientific legend box."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    label: str = Field(..., min_length=1, max_length=100)
    color: str

    @field_validator("color")
    @classmethod
    def check_color(cls, value: str) -> str:
        return _validate_hex(value)


class LegendElement(BaseModel):
    """Color-coded legend card."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    element_id: str = Field(..., min_length=1, max_length=64)
    title: str = Field(default="Legend", min_length=1, max_length=80)
    x: float = Field(..., ge=0.0)
    y: float = Field(..., ge=0.0)
    width: float = Field(default=340.0, gt=80.0, le=2000.0)
    items: list[LegendItem] = Field(..., min_length=1, max_length=12)
    animation: ElementAnimation = Field(default_factory=ElementAnimation)


class GraphPoint(BaseModel):
    """Single (x, y) data coordinate for a scientific plot."""

    model_config = ConfigDict(extra="forbid")

    x: float
    y: float


class GraphElement(BaseModel):
    """Simple scientific 2D line chart with labeled axes."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    element_id: str = Field(..., min_length=1, max_length=64)
    title: str = Field(..., min_length=1, max_length=120)
    x_label: str = Field(default="x", min_length=1, max_length=60)
    y_label: str = Field(default="y", min_length=1, max_length=60)
    x: float = Field(..., ge=0.0)
    y: float = Field(..., ge=0.0)
    width: float = Field(default=420.0, ge=120.0, le=3000.0)
    height: float = Field(default=260.0, ge=100.0, le=2000.0)
    line_color: str = Field(default="#38BDF8")
    points: list[GraphPoint] = Field(..., min_length=2)
    animation: ElementAnimation = Field(default_factory=ElementAnimation)

    @field_validator("line_color")
    @classmethod
    def check_color(cls, value: str) -> str:
        return _validate_hex(value)


class DiagramNode(BaseModel):
    """Node inside a simple vector scientific diagram."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    node_id: str = Field(..., min_length=1, max_length=40)
    label: str = Field(..., min_length=1, max_length=80)
    cx: float = Field(..., ge=0.0)
    cy: float = Field(..., ge=0.0)
    radius: float = Field(default=40.0, ge=10.0, le=300.0)
    color: str = Field(default="#38BDF8")

    @field_validator("color")
    @classmethod
    def check_color(cls, value: str) -> str:
        return _validate_hex(value)


class DiagramEdge(BaseModel):
    """Directed connector between two DiagramNodes."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    source_id: str
    target_id: str
    color: str = Field(default="#94A3B8")

    @field_validator("color")
    @classmethod
    def check_color(cls, value: str) -> str:
        return _validate_hex(value)


class DiagramElement(BaseModel):
    """Schematic node-edge scientific diagram."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    element_id: str = Field(..., min_length=1, max_length=64)
    nodes: list[DiagramNode] = Field(..., min_length=1)
    edges: list[DiagramEdge] = Field(default_factory=list)
    animation: ElementAnimation = Field(default_factory=ElementAnimation)

    @model_validator(mode="after")
    def validate_edges(self) -> DiagramElement:
        ids = {n.node_id for n in self.nodes}
        for edge in self.edges:
            if edge.source_id not in ids or edge.target_id not in ids:
                raise ValueError(
                    f"diagram edge references unknown node ({edge.source_id!r} -> {edge.target_id!r})"
                )
        return self


class TransitionGraphicElement(BaseModel):
    """Animated SVG transition overlay (wipe, fade, iris)."""

    model_config = ConfigDict(extra="forbid")

    element_id: str = Field(..., min_length=1, max_length=64)
    style: TransitionStyle = TransitionStyle.FADE_BLACK
    color: str = Field(default="#020617")
    start_seconds: float = Field(default=0.0, ge=0.0, le=3600.0)
    duration_seconds: float = Field(default=0.75, gt=0.0, le=15.0)

    @field_validator("color")
    @classmethod
    def check_color(cls, value: str) -> str:
        return _validate_hex(value)


class OverlayCompositionSpec(BaseModel):
    """Complete programmatic SVG overlay aligned to a video scene canvas."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    overlay_id: str = Field(..., min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$")
    canvas: CanvasSpec = Field(default_factory=CanvasSpec)
    titles: list[TitleCardElement] = Field(default_factory=list)
    labels: list[ScientificLabelElement] = Field(default_factory=list)
    arrows: list[CalloutArrowElement] = Field(default_factory=list)
    legends: list[LegendElement] = Field(default_factory=list)
    graphs: list[GraphElement] = Field(default_factory=list)
    diagrams: list[DiagramElement] = Field(default_factory=list)
    transitions: list[TransitionGraphicElement] = Field(default_factory=list)
    footer_disclaimer: str | None = Field(default=None, max_length=240)

    @model_validator(mode="after")
    def validate_bounds(self) -> OverlayCompositionSpec:
        w, h = self.canvas.width, self.canvas.height
        for item in self.titles:
            if item.x > w or item.y > h:
                raise ValueError(f"title '{item.element_id}' lies outside canvas {w}x{h}")
        for item in self.labels:
            if item.x > w or item.y > h:
                raise ValueError(f"label '{item.element_id}' lies outside canvas {w}x{h}")
        for arrow in self.arrows:
            if max(arrow.x1, arrow.x2) > w or max(arrow.y1, arrow.y2) > h:
                raise ValueError(f"arrow '{arrow.element_id}' lies outside canvas {w}x{h}")
        for leg in self.legends:
            if leg.x > w or leg.y > h:
                raise ValueError(f"legend '{leg.element_id}' lies outside canvas {w}x{h}")
        for graph in self.graphs:
            if graph.x + graph.width > w or graph.y + graph.height > h:
                raise ValueError(f"graph '{graph.element_id}' exceeds canvas {w}x{h}")
        return self
