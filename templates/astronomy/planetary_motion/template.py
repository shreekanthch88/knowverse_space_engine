"""Keplerian two-body elliptical orbit template."""

from __future__ import annotations

import math
from typing import Any

from backend.app.schemas.common import RenderProfile
from backend.app.schemas.template import TemplateManifest
from templates.base import ScientificTemplate


class PlanetaryMotionTemplate(ScientificTemplate):
    """Separates exact two-body ellipse parameters from normalized visual geometry."""

    def __init__(self, manifest: TemplateManifest) -> None:
        super().__init__(manifest)

    def build_scene_config(
        self,
        parameters: dict[str, Any],
        *,
        render_profile: RenderProfile = RenderProfile.PREVIEW,
    ) -> dict[str, Any]:
        a = float(parameters["semi_major_axis_au"])
        e = float(parameters["eccentricity"])
        m_star = float(parameters["star_mass_solar"])

        b = round(a * math.sqrt(1.0 - e * e), 5)
        c = round(a * e, 5)
        perihelion = round(a * (1.0 - e), 5)
        aphelion = round(a * (1.0 + e), 5)
        period_yr = round(math.sqrt((a ** 3) / m_star), 5)

        visual_scale = 5.0 / a
        return {
            "rendering_status": "declarative_config_only_no_render_engine",
            "render_profile": render_profile.value,
            "scientific_model": {
                "semi_major_axis_au": a,
                "semi_minor_axis_au": b,
                "focal_offset_au": c,
                "eccentricity": e,
                "star_mass_solar": m_star,
                "perihelion_au": perihelion,
                "aphelion_au": aphelion,
                "orbital_period_years": period_yr,
            },
            "visual_elements": {
                "ellipse_semi_major_units": round(a * visual_scale, 4),
                "ellipse_semi_minor_units": round(b * visual_scale, 4),
                "star_location_units": [round(-c * visual_scale, 4), 0.0, 0.0],
                "show_focus_markers": parameters["show_focus_markers"],
            },
            "animation_specs": [
                {
                    "object_name": "Planet",
                    "trajectory_type": "elliptical_orbit",
                    "semi_major_units": round(a * visual_scale, 4),
                    "semi_minor_units": round(b * visual_scale, 4),
                }
            ],
            "labels": list(self.manifest.labels),
            "duration_seconds": self.manifest.recommended_duration_seconds,
            "fps": self.manifest.recommended_fps,
        }
