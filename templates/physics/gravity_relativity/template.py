"""Gravity and relativity reference calculation + embedding grid analogy template."""

from __future__ import annotations

import math
from typing import Any

from fastapi import status

from backend.app.core.exceptions import KnowverseError
from backend.app.schemas.common import RenderProfile
from backend.app.schemas.template import TemplateManifest
from templates.base import ScientificTemplate

_GM_EARTH_M3_S2 = 3.986004418e14
_SPEED_OF_LIGHT_M_S = 299_792_458.0


class GravityRelativityTemplate(ScientificTemplate):
    """Computes escape velocity, r_s, and time-dilation factor separate from grid visualization."""

    def __init__(self, manifest: TemplateManifest) -> None:
        super().__init__(manifest)

    def build_scene_config(
        self,
        parameters: dict[str, Any],
        *,
        render_profile: RenderProfile = RenderProfile.PREVIEW,
    ) -> dict[str, Any]:
        mass_earth = float(parameters["mass_earth_masses"])
        radius_km = float(parameters["radius_km"])
        gm = _GM_EARTH_M3_S2 * mass_earth
        r_m = radius_km * 1000.0

        r_s_m = (2.0 * gm) / (_SPEED_OF_LIGHT_M_S ** 2)
        if r_m <= r_s_m:
            raise KnowverseError(
                f"radius_km ({radius_km}) must exceed Schwarzschild radius ({r_s_m / 1000.0:.6f} km).",
                code="RADIUS_INSIDE_HORIZON",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        escape_vel_km_s = round(math.sqrt((2.0 * gm) / r_m) / 1000.0, 4)
        time_dilation_factor = round(math.sqrt(1.0 - (r_s_m / r_m)), 12)
        well_depth_units = round(min(4.5, max(0.4, math.log10(1.0 + escape_vel_km_s))), 3)

        return {
            "rendering_status": "declarative_config_only_no_render_engine",
            "render_profile": render_profile.value,
            "scientific_model": {
                "mass_earth_masses": mass_earth,
                "reference_radius_km": radius_km,
                "schwarzschild_radius_km": round(r_s_m / 1000.0, 8),
                "escape_velocity_km_s": escape_vel_km_s,
                "time_dilation_factor_dtau_dt": time_dilation_factor,
            },
            "visual_elements": {
                "embedding_grid": {
                    "kind": "gravity_grid",
                    "well_depth_units": well_depth_units,
                    "is_analogy_only": True,
                },
                "show_clock_comparison": parameters["show_clock_comparison"],
            },
            "animation_specs": [
                {"object_name": "TestParticle", "trajectory_type": "linear_fall_illustrative"}
            ],
            "labels": list(self.manifest.labels),
            "duration_seconds": self.manifest.recommended_duration_seconds,
            "fps": self.manifest.recommended_fps,
        }
