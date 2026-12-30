"""Safe, XML-escaped programmatic SVG builder for scientific motion graphics."""

from __future__ import annotations

import html
import math

from engines.motion_graphics.schemas import (
    CalloutArrowElement,
    CanvasSpec,
    DiagramElement,
    ElementAnimation,
    GraphElement,
    LegendElement,
    LegendItem,
    OverlayCompositionSpec,
    ScientificLabelElement,
    TitleCardElement,
    TransitionGraphicElement,
    TransitionStyle,
    TypographyStyle,
)


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


def _animation_tags(anim: ElementAnimation) -> str:
    if anim.effect == "none":
        return ""
    begin = f"{anim.start_seconds:.2f}s"
    dur = f"{anim.duration_seconds:.2f}s"
    if anim.effect == "fade_in":
        return (
            f'<animate attributeName="opacity" from="0" to="1" '
            f'begin="{begin}" dur="{dur}" fill="freeze" />'
        )
    if anim.effect == "slide_up":
        return (
            f'<animate attributeName="opacity" from="0" to="1" begin="{begin}" dur="{dur}" fill="freeze" />'
            f'<animateTransform attributeName="transform" type="translate" '
            f'from="0 28" to="0 0" begin="{begin}" dur="{dur}" fill="freeze" />'
        )
    if anim.effect == "draw_in":
        return (
            f'<animate attributeName="opacity" from="0" to="1" '
            f'begin="{begin}" dur="{dur}" fill="freeze" />'
        )
    return ""


def _render_title(item: TitleCardElement) -> str:
    style = item.style
    parts = [f'<g id="{_esc(item.element_id)}">']
    parts.append(_animation_tags(item.animation))
    if item.eyebrow:
        parts.append(
            f'<text x="{item.x:.1f}" y="{item.y - style.font_size * 0.95:.1f}" '
            f'font-family="{_esc(style.font_family)}" font-size="{max(16.0, style.font_size * 0.36):.1f}" '
            f'font-weight="700" fill="{item.accent_color}" letter-spacing="4" '
            f'text-anchor="{style.text_anchor}">{_esc(item.eyebrow)}</text>'
        )
    parts.append(
        f'<text x="{item.x:.1f}" y="{item.y:.1f}" '
        f'font-family="{_esc(style.font_family)}" font-size="{style.font_size:.1f}" '
        f'font-weight="{style.font_weight}" fill="{style.color}" '
        f'letter-spacing="{style.letter_spacing:.1f}" '
        f'text-anchor="{style.text_anchor}">{_esc(item.title)}</text>'
    )
    if item.subtitle:
        parts.append(
            f'<text x="{item.x:.1f}" y="{item.y + style.font_size * 0.72:.1f}" '
            f'font-family="{_esc(style.font_family)}" font-size="{max(18.0, style.font_size * 0.45):.1f}" '
            f'font-weight="normal" fill="#CBD5E1" '
            f'text-anchor="{style.text_anchor}">{_esc(item.subtitle)}</text>'
        )
    parts.append("</g>")
    return "\n  ".join(parts)


def _render_label(item: ScientificLabelElement) -> str:
    style = item.style
    max_len = max(len(item.text), len(item.subtext or ""))
    pad_x = 18.0
    pill_w = max(120.0, max_len * style.font_size * 0.56 + pad_x * 2)
    pill_h = style.font_size * (2.85 if item.subtext else 1.85)
    parts = [f'<g id="{_esc(item.element_id)}">']
    parts.append(_animation_tags(item.animation))
    if item.badge_color:
        stroke_attr = f' stroke="{item.border_color}" stroke-width="2"' if item.border_color else ""
        parts.append(
            f'<rect x="{item.x:.1f}" y="{item.y:.1f}" width="{pill_w:.1f}" height="{pill_h:.1f}" '
            f'rx="10" fill="{item.badge_color}" fill-opacity="0.86"{stroke_attr} />'
        )
    parts.append(
        f'<text x="{item.x + pad_x:.1f}" y="{item.y + style.font_size * 1.18:.1f}" '
        f'font-family="{_esc(style.font_family)}" font-size="{style.font_size:.1f}" '
        f'font-weight="{style.font_weight}" fill="{style.color}">{_esc(item.text)}</text>'
    )
    if item.subtext:
        parts.append(
            f'<text x="{item.x + pad_x:.1f}" y="{item.y + style.font_size * 2.25:.1f}" '
            f'font-family="{_esc(style.font_family)}" font-size="{max(14.0, style.font_size * 0.68):.1f}" '
            f'fill="#CBD5E1">{_esc(item.subtext)}</text>'
        )
    parts.append("</g>")
    return "\n  ".join(parts)


def _render_arrow(arrow: CalloutArrowElement) -> str:
    dash = ' stroke-dasharray="10 7"' if arrow.dashed else ""
    parts = [f'<g id="{_esc(arrow.element_id)}">']
    parts.append(_animation_tags(arrow.animation))
    parts.append(
        f'<line x1="{arrow.x1:.1f}" y1="{arrow.y1:.1f}" x2="{arrow.x2:.1f}" y2="{arrow.y2:.1f}" '
        f'stroke="{arrow.color}" stroke-width="{arrow.stroke_width:.1f}"{dash} '
        f'marker-end="url(#kv-arrowhead)" />'
    )
    parts.append(
        f'<circle cx="{arrow.x2:.1f}" cy="{arrow.y2:.1f}" r="5" fill="{arrow.color}" />'
    )
    parts.append("</g>")
    return "\n  ".join(parts)


def _render_legend(legend: LegendElement) -> str:
    row_h = 34.0
    box_h = 56.0 + len(legend.items) * row_h
    parts = [f'<g id="{_esc(legend.element_id)}">']
    parts.append(_animation_tags(legend.animation))
    parts.append(
        f'<rect x="{legend.x:.1f}" y="{legend.y:.1f}" width="{legend.width:.1f}" height="{box_h:.1f}" '
        f'rx="12" fill="#0F172A" fill-opacity="0.84" stroke="#334155" stroke-width="2" />'
    )
    parts.append(
        f'<text x="{legend.x + 18:.1f}" y="{legend.y + 32:.1f}" '
        f'font-family="Inter, Arial, sans-serif" font-size="22" font-weight="700" '
        f'fill="#F8FAFC">{_esc(legend.title)}</text>'
    )
    for idx, item in enumerate(legend.items):
        ry = legend.y + 62 + idx * row_h
        parts.append(
            f'<rect x="{legend.x + 18:.1f}" y="{ry - 14:.1f}" width="18" height="18" rx="4" fill="{item.color}" />'
        )
        parts.append(
            f'<text x="{legend.x + 48:.1f}" y="{ry:.1f}" '
            f'font-family="Inter, Arial, sans-serif" font-size="19" fill="#E2E8F0">{_esc(item.label)}</text>'
        )
    parts.append("</g>")
    return "\n  ".join(parts)


def _render_graph(graph: GraphElement) -> str:
    pad = 44.0
    plot_w = graph.width - pad * 1.5
    plot_h = graph.height - pad * 1.8
    ox = graph.x + pad
    oy = graph.y + pad * 0.9

    xs = [p.x for p in graph.points]
    ys = [p.y for p in graph.points]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    dx = max(1e-9, max_x - min_x)
    dy = max(1e-9, max_y - min_y)

    coords = []
    for p in graph.points:
        px = ox + ((p.x - min_x) / dx) * plot_w
        py = oy + plot_h - ((p.y - min_y) / dy) * plot_h
        coords.append(f"{px:.1f},{py:.1f}")

    parts = [f'<g id="{_esc(graph.element_id)}">']
    parts.append(_animation_tags(graph.animation))
    parts.append(
        f'<rect x="{graph.x:.1f}" y="{graph.y:.1f}" width="{graph.width:.1f}" height="{graph.height:.1f}" '
        f'rx="12" fill="#0F172A" fill-opacity="0.86" stroke="#334155" stroke-width="2" />'
    )
    parts.append(
        f'<text x="{graph.x + 18:.1f}" y="{graph.y + 28:.1f}" '
        f'font-family="Inter, Arial, sans-serif" font-size="19" font-weight="700" fill="#F8FAFC">{_esc(graph.title)}</text>'
    )
    parts.append(
        f'<line x1="{ox:.1f}" y1="{oy:.1f}" x2="{ox:.1f}" y2="{oy + plot_h:.1f}" stroke="#64748B" stroke-width="2" />'
    )
    parts.append(
        f'<line x1="{ox:.1f}" y1="{oy + plot_h:.1f}" x2="{ox + plot_w:.1f}" y2="{oy + plot_h:.1f}" stroke="#64748B" stroke-width="2" />'
    )
    parts.append(
        f'<polyline points="{" ".join(coords)}" fill="none" stroke="{graph.line_color}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" />'
    )
    parts.append(
        f'<text x="{ox + plot_w / 2:.1f}" y="{graph.y + graph.height - 10:.1f}" '
        f'font-family="Inter, Arial, sans-serif" font-size="15" fill="#94A3B8" text-anchor="middle">{_esc(graph.x_label)}</text>'
    )
    parts.append(
        f'<text x="{graph.x + 16:.1f}" y="{oy + plot_h / 2:.1f}" '
        f'font-family="Inter, Arial, sans-serif" font-size="15" fill="#94A3B8" text-anchor="middle" '
        f'transform="rotate(-90 {graph.x + 16:.1f} {oy + plot_h / 2:.1f})">{_esc(graph.y_label)}</text>'
    )
    parts.append("</g>")
    return "\n  ".join(parts)


def _render_diagram(diagram: DiagramElement) -> str:
    node_map = {n.node_id: n for n in diagram.nodes}
    parts = [f'<g id="{_esc(diagram.element_id)}">']
    parts.append(_animation_tags(diagram.animation))
    for edge in diagram.edges:
        src = node_map[edge.source_id]
        dst = node_map[edge.target_id]
        parts.append(
            f'<line x1="{src.cx:.1f}" y1="{src.cy:.1f}" x2="{dst.cx:.1f}" y2="{dst.cy:.1f}" '
            f'stroke="{edge.color}" stroke-width="3" marker-end="url(#kv-arrowhead)" />'
        )
    for node in diagram.nodes:
        parts.append(
            f'<circle cx="{node.cx:.1f}" cy="{node.cy:.1f}" r="{node.radius:.1f}" '
            f'fill="#0F172A" stroke="{node.color}" stroke-width="3" />'
        )
        parts.append(
            f'<text x="{node.cx:.1f}" y="{node.cy + 6:.1f}" '
            f'font-family="Inter, Arial, sans-serif" font-size="18" font-weight="600" '
            f'fill="#F8FAFC" text-anchor="middle">{_esc(node.label)}</text>'
        )
    parts.append("</g>")
    return "\n  ".join(parts)


def _render_transition(tr: TransitionGraphicElement, canvas: CanvasSpec) -> str:
    begin = f"{tr.start_seconds:.2f}s"
    dur = f"{tr.duration_seconds:.2f}s"
    if tr.style == TransitionStyle.FADE_BLACK:
        return (
            f'<rect id="{_esc(tr.element_id)}" x="0" y="0" width="{canvas.width}" height="{canvas.height}" '
            f'fill="{tr.color}" opacity="1">'
            f'<animate attributeName="opacity" from="1" to="0" begin="{begin}" dur="{dur}" fill="freeze" />'
            f"</rect>"
        )
    if tr.style == TransitionStyle.WIPE_HORIZONTAL:
        return (
            f'<rect id="{_esc(tr.element_id)}" x="0" y="0" width="{canvas.width}" height="{canvas.height}" '
            f'fill="{tr.color}">'
            f'<animate attributeName="width" from="{canvas.width}" to="0" begin="{begin}" dur="{dur}" fill="freeze" />'
            f"</rect>"
        )
    max_r = round(math.hypot(canvas.width, canvas.height), 1)
    return (
        f'<circle id="{_esc(tr.element_id)}" cx="{canvas.width / 2:.1f}" cy="{canvas.height / 2:.1f}" '
        f'r="{max_r}" fill="none" stroke="{tr.color}" stroke-width="{max_r * 2:.1f}">'
        f'<animate attributeName="stroke-width" from="{max_r * 2:.1f}" to="0" begin="{begin}" dur="{dur}" fill="freeze" />'
        f"</circle>"
    )


def render_overlay_svg(spec: OverlayCompositionSpec) -> str:
    """Render a validated OverlayCompositionSpec into standalone SVG 1.1 XML."""
    w, h = spec.canvas.width, spec.canvas.height
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" id="{_esc(spec.overlay_id)}">',
        "  <defs>",
        '    <marker id="kv-arrowhead" markerWidth="10" markerHeight="7" refX="9" refY="3.5" orient="auto">',
        '      <polygon points="0 0, 10 3.5, 0 7" fill="#38BDF8" />',
        "    </marker>",
        "  </defs>",
    ]
    if spec.canvas.background_color:
        lines.append(
            f'  <rect x="0" y="0" width="{w}" height="{h}" fill="{spec.canvas.background_color}" />'
        )
    for item in spec.diagrams:
        lines.append(f"  {_render_diagram(item)}")
    for item in spec.graphs:
        lines.append(f"  {_render_graph(item)}")
    for item in spec.arrows:
        lines.append(f"  {_render_arrow(item)}")
    for item in spec.labels:
        lines.append(f"  {_render_label(item)}")
    for item in spec.legends:
        lines.append(f"  {_render_legend(item)}")
    for item in spec.titles:
        lines.append(f"  {_render_title(item)}")
    if spec.footer_disclaimer:
        lines.append(
            f'  <text x="{w / 2:.1f}" y="{h - max(36.0, h * 0.03):.1f}" '
            f'font-family="Inter, Arial, sans-serif" font-size="{max(14.0, w * 0.019):.1f}" '
            f'fill="#94A3B8" text-anchor="middle">{_esc(spec.footer_disclaimer)}</text>'
        )
    for tr in spec.transitions:
        lines.append(f"  {_render_transition(tr, spec.canvas)}")
    lines.append("</svg>")
    return "\n".join(lines)


def build_black_hole_overlay_spec(
    *,
    width: int = 1080,
    height: int = 1920,
    overlay_id: str = "black-hole-overlay-v1",
) -> OverlayCompositionSpec:
    """Build a resolution-aligned scientific overlay for the black-hole PoC."""
    sx = width / 1080.0
    sy = height / 1920.0
    scale = min(sx, sy)

    return OverlayCompositionSpec(
        overlay_id=overlay_id,
        canvas=CanvasSpec(width=width, height=height, background_color=None),
        titles=[
            TitleCardElement(
                element_id="title-main",
                eyebrow="KNOWVERSE • EXPLORE BEYOND THE KNOWN.",
                title="BLACK HOLE",
                subtitle="Gravitational Lensing & Accretion Disk",
                x=round(540 * sx, 1),
                y=round(230 * sy, 1),
                style=TypographyStyle(font_size=max(20.0, round(68 * scale, 1)), font_weight="800", text_anchor="middle"),
                animation=ElementAnimation(effect="slide_up", start_seconds=0.2, duration_seconds=0.9),
            )
        ],
        arrows=[
            CalloutArrowElement(
                element_id="arrow-horizon",
                x1=round(350 * sx, 1),
                y1=round(710 * sy, 1),
                x2=round(490 * sx, 1),
                y2=round(905 * sy, 1),
                color="#38BDF8",
                stroke_width=max(1.5, round(3.0 * scale, 1)),
            ),
            CalloutArrowElement(
                element_id="arrow-disk",
                x1=round(760 * sx, 1),
                y1=round(1150 * sy, 1),
                x2=round(660 * sx, 1),
                y2=round(990 * sy, 1),
                color="#FF9A3C",
                stroke_width=max(1.5, round(3.0 * scale, 1)),
            ),
        ],
        labels=[
            ScientificLabelElement(
                element_id="label-horizon",
                text="Event Horizon",
                subtext="Schwarzschild r_s (non-rotating)",
                x=round(80 * sx, 1),
                y=round(650 * sy, 1),
                style=TypographyStyle(font_size=max(12.0, round(26 * scale, 1))),
                border_color="#38BDF8",
                animation=ElementAnimation(effect="fade_in", start_seconds=0.8, duration_seconds=0.7),
            ),
            ScientificLabelElement(
                element_id="label-disk",
                text="Accretion Disk",
                subtext="Illustrative plasma glow",
                x=round(610 * sx, 1),
                y=round(1150 * sy, 1),
                style=TypographyStyle(font_size=max(12.0, round(26 * scale, 1))),
                border_color="#FF9A3C",
                animation=ElementAnimation(effect="fade_in", start_seconds=1.1, duration_seconds=0.7),
            ),
        ],
        legends=[
            LegendElement(
                element_id="legend-main",
                title="Visual Key",
                x=round(70 * sx, 1),
                y=round(1450 * sy, 1),
                width=max(200.0, round(380 * sx, 1)),
                items=[
                    LegendItem(label="Accretion Disk (Stylized)", color="#FF9A3C"),
                    LegendItem(label="Event Horizon Reference", color="#38BDF8"),
                    LegendItem(label="Curved Space-Time Grid", color="#60A5FA"),
                ],
                animation=ElementAnimation(effect="fade_in", start_seconds=0.6, duration_seconds=0.5),
            )
        ],
        footer_disclaimer="ILLUSTRATIVE SCIENTIFIC VISUALISATION — NOT OBSERVATIONAL FOOTAGE",
    )
