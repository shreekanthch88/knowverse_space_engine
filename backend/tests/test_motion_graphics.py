"""Unit and API tests for the Phase 6 2D SVG Motion Graphics Engine."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app.core.exceptions import KnowverseError
from engines.motion_graphics import (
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
    MotionGraphicsExporter,
    OverlayCompositionSpec,
    ScientificLabelElement,
    TitleCardElement,
    TransitionGraphicElement,
    TransitionStyle,
    build_black_hole_overlay_spec,
    render_overlay_svg,
)


def _full_overlay_spec() -> OverlayCompositionSpec:
    return OverlayCompositionSpec(
        overlay_id="full-science-overlay",
        canvas=CanvasSpec(width=1080, height=1920),
        titles=[
            TitleCardElement(
                element_id="t1",
                eyebrow="KNOWVERSE",
                title='Relativity & <script>alert("x")</script>',
                subtitle="Explanatory Graphics",
                x=540,
                y=200,
                animation=ElementAnimation(effect="slide_up", start_seconds=0.0, duration_seconds=0.8),
            )
        ],
        labels=[
            ScientificLabelElement(
                element_id="l1",
                text="Gravitational Well",
                subtext="Embedding analogy",
                x=100,
                y=500,
            )
        ],
        arrows=[
            CalloutArrowElement(
                element_id="a1",
                x1=280,
                y1=540,
                x2=500,
                y2=800,
                dashed=True,
            )
        ],
        legends=[
            LegendElement(
                element_id="leg1",
                x=80,
                y=1500,
                items=[LegendItem(label="Disk", color="#FF9A3C")],
            )
        ],
        graphs=[
            GraphElement(
                element_id="g1",
                title="Potential Curve",
                x_label="r",
                y_label="Phi(r)",
                x=560,
                y=1460,
                width=420,
                height=260,
                points=[GraphPoint(x=1, y=-5), GraphPoint(x=2, y=-2.5), GraphPoint(x=4, y=-1.2)],
            )
        ],
        diagrams=[
            DiagramElement(
                element_id="d1",
                nodes=[
                    DiagramNode(node_id="n1", label="Mass", cx=260, cy=1050),
                    DiagramNode(node_id="n2", label="Curvature", cx=560, cy=1050),
                ],
                edges=[DiagramEdge(source_id="n1", target_id="n2")],
            )
        ],
        transitions=[
            TransitionGraphicElement(element_id="tr1", style=TransitionStyle.FADE_BLACK, duration_seconds=0.5),
            TransitionGraphicElement(element_id="tr2", style=TransitionStyle.WIPE_HORIZONTAL, start_seconds=1.0, duration_seconds=0.4),
            TransitionGraphicElement(element_id="tr3", style=TransitionStyle.IRIS_OPEN, start_seconds=2.0, duration_seconds=0.6),
        ],
        footer_disclaimer="ILLUSTRATIVE ONLY",
    )


def test_render_full_overlay_produces_valid_escaped_xml() -> None:
    spec = _full_overlay_spec()
    svg_xml = render_overlay_svg(spec)

    # XSS / XML escaping check: raw <script> tag must NOT exist
    assert "<script>" not in svg_xml
    assert "&lt;script&gt;" in svg_xml
    assert "animateTransform" in svg_xml

    root = ET.fromstring(svg_xml)
    assert root.attrib["width"] == "1080"
    assert root.attrib["height"] == "1920"
    assert root.attrib["viewBox"] == "0 0 1080 1920"


def test_overlay_bounds_and_diagram_validation() -> None:
    with pytest.raises(ValidationError):
        OverlayCompositionSpec(
            overlay_id="out-of-bounds",
            canvas=CanvasSpec(width=540, height=960),
            labels=[ScientificLabelElement(element_id="bad", text="Offscreen", x=700, y=100)],
        )

    with pytest.raises(ValidationError):
        DiagramElement(
            element_id="bad-edge",
            nodes=[DiagramNode(node_id="a", label="A", cx=100, cy=100)],
            edges=[DiagramEdge(source_id="a", target_id="missing")],
        )


def test_black_hole_overlay_scales_aligned_between_preview_and_standard() -> None:
    std = build_black_hole_overlay_spec(width=1080, height=1920)
    prv = build_black_hole_overlay_spec(width=540, height=960)

    # Exact 0.5x coordinate alignment between 1080x1920 and 540x960
    assert prv.titles[0].x == std.titles[0].x * 0.5
    assert prv.titles[0].y == std.titles[0].y * 0.5
    assert prv.arrows[0].x2 == std.arrows[0].x2 * 0.5
    assert prv.arrows[0].y2 == std.arrows[0].y2 * 0.5

    ET.fromstring(render_overlay_svg(std))
    ET.fromstring(render_overlay_svg(prv))


def test_exporter_writes_svg_and_blocks_traversal(tmp_path: Path) -> None:
    exporter = MotionGraphicsExporter(base_dir=tmp_path / "overlays")
    spec = build_black_hole_overlay_spec(width=540, height=960)

    saved = exporter.export_svg(spec)
    assert saved.is_file()
    assert saved.suffix == ".svg"
    ET.fromstring(saved.read_text(encoding="utf-8"))

    with pytest.raises(KnowverseError) as bad:
        exporter.export_svg(spec, filename="../evil.svg")
    assert bad.value.code == "INVALID_OVERLAY_FILENAME"


def test_motion_graphics_api_endpoints(client: TestClient) -> None:
    svg_res = client.get("/api/v1/engines/motion-graphics/black-hole/overlay", params={"width": 540, "height": 960})
    assert svg_res.status_code == status.HTTP_200_OK
    assert svg_res.headers["content-type"].startswith("image/svg+xml")
    root = ET.fromstring(svg_res.text)
    assert root.attrib["viewBox"] == "0 0 540 960"

    spec = _full_overlay_spec().model_dump(mode="json")
    post_res = client.post("/api/v1/engines/motion-graphics/render-svg", json=spec)
    assert post_res.status_code == status.HTTP_200_OK
    data = post_res.json()
    assert data["width"] == 1080
    assert data["height"] == 1920
    assert data["element_count"] == 9
    ET.fromstring(data["svg"])
