"""Solar System template separating Keplerian AU/year data from compressed visual radii."""

from __future__ import annotations

import math
from typing import Any

from backend.app.schemas.common import RenderProfile
from backend.app.schemas.template import TemplateManifest
from templates.base import ScientificTemplate

# Nominal semi-major axes (AU) and visual color hints for the 8 major planets
_PLANETS: tuple[tuple[str, float, float, str], ...] = (
    ("Mercury", 0.387, 0.14, "#A6A29A"),
    ("Venus", 0.723, 0.22, "#E3BB76"),
    ("Earth", 1.000, 0.24, "#3B82F6"),
    ("Mars", 1.524, 0.18, "#C1440E"),
    ("Jupiter", 5.204, 0.58, "#D8CA9D"),
    ("Saturn", 9.582, 0.48, "#EAD6B8"),
    ("Uranus", 19.201, 0.34, "#7DE3F4"),
    ("Neptune", 30.047, 0.33, "#4B70DD"),
)


class SolarSystemTemplate(ScientificTemplate):
    """Emits declarative scientific + visual config for a solar system overview."""

    def __init__(self, manifest: TemplateManifest) -> None:
        super().__init__(manifest)

    def build_scene_config(
        self,
        parameters: dict[str, Any],
        *,
        render_profile: RenderProfile = RenderProfile.PREVIEW,
    ) -> dict[str, Any]:
        count = int(parameters["planet_count"])
        years_per_sec = float(parameters["time_scale_years_per_sec"])
        scale_mode = str(parameters["distance_scale_mode"])
        duration = self.manifest.recommended_duration_seconds

        scientific_planets: list[dict[str, Any]] = []
        visual_planets: list[dict[str, Any]] = []
        animations: list[dict[str, Any]] = []

        for idx, (name, a_au, visual_radius, color) in enumerate(_PLANETS[:count], start=1):
            period_yr = round(math.sqrt(a_au ** 3), 4)
            angular_deg_per_sec = round((360.0 / period_yr) * years_per_sec, 4)
            visual_orbit_r = (
                round(1.8 + idx * 1.45, 3)
                if scale_mode == "uniform_spaced"
                else round(1.8 + math.log1p(a_au * 2.2) * 2.8, 3)
            )

            scientific_planets.append(
                {
                    "name": name,
                    "semi_major_axis_au": a_au,
                    "kepler_period_years": period_yr,
                }
            )
            visual_planets.append(
                {
                    "name": name,
                    "visual_orbit_radius_units": visual_orbit_r,
                    "visual_body_radius_units": visual_radius,
                    "color_hex": color,
                    "not_to_scale": True,
                }
            )
            animations.append(
                {
                    "object_name": name,
                    "trajectory_type": "circular_orbit",
                    "radius_units": visual_orbit_r,
                    "start_angle_degrees": (idx * 37) % 360,
                    "end_angle_degrees": round(((idx * 37) % 360) + angular_deg_per_sec * duration, 2),
                }
            )

        return {
            "rendering_status": "declarative_config_only_no_render_engine",
            "render_profile": render_profile.value,
            "scientific_model": {
                "law": "kepler_third_law_circularized",
                "distance_unit": "AU",
                "time_unit": "earth_years",
                "planets": scientific_planets,
            },
            "visual_elements": {
                "star": {"name": "Sun", "visual_radius_units": 1.1, "not_to_scale": True},
                "planets": visual_planets,
                "show_orbit_paths": parameters["show_orbit_paths"],
                "show_asteroid_belt": parameters["show_asteroid_belt"] and count >= 5,
                "distance_scale_mode": scale_mode,
            },
            "animation_specs": animations,
            "labels": list(self.manifest.labels),
            "duration_seconds": duration,
            "fps": self.manifest.recommended_fps,
        }
