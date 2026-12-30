"""Starter Schwarzschild-inspired black-hole scientific template (declarative only)."""

from __future__ import annotations

from typing import Any

from backend.app.schemas.common import RenderProfile
from backend.app.schemas.template import TemplateManifest
from templates.base import ScientificTemplate

# Nominal gravitational parameter GM_sun (m^3 / s^2) and speed of light c (m / s)
_GM_SUN_M3_S2 = 1.3271244e20
_SPEED_OF_LIGHT_M_S = 299_792_458.0

_PROFILE_QUALITY_HINTS: dict[RenderProfile, dict[str, Any]] = {
    RenderProfile.PREVIEW: {
        "grid_subdivisions": 24,
        "disk_segments": 48,
        "suggested_resolution": {"width": 540, "height": 960},
    },
    RenderProfile.STANDARD: {
        "grid_subdivisions": 48,
        "disk_segments": 96,
        "suggested_resolution": {"width": 1080, "height": 1920},
    },
    RenderProfile.HIGH_QUALITY: {
        "grid_subdivisions": 96,
        "disk_segments": 192,
        "suggested_resolution": {"width": 1080, "height": 1920},
    },
}


def compute_schwarzschild_radius_km(mass_solar: float) -> float:
    """Compute textbook Schwarzschild radius r_s = 2GM/c^2 in kilometers."""
    r_s_meters = (2.0 * _GM_SUN_M3_S2 * mass_solar) / (_SPEED_OF_LIGHT_M_S ** 2)
    return round(r_s_meters / 1000.0, 4)


class BlackHoleBasicTemplate(ScientificTemplate):
    """Emits declarative scene data for an illustrative black-hole visualisation."""

    def __init__(self, manifest: TemplateManifest) -> None:
        super().__init__(manifest)

    def build_scene_config(
        self,
        parameters: dict[str, Any],
        *,
        render_profile: RenderProfile = RenderProfile.PREVIEW,
    ) -> dict[str, Any]:
        mass_solar = float(parameters["mass_solar"])
        disk_outer_rg = float(parameters["accretion_disk_radius_rg"])
        schwarzschild_radius_km = compute_schwarzschild_radius_km(mass_solar)
        gravitational_radius_km = round(schwarzschild_radius_km / 2.0, 4)
        isco_radius_km = round(3.0 * schwarzschild_radius_km, 4)

        quality = _PROFILE_QUALITY_HINTS[render_profile]

        return {
            "rendering_status": "declarative_config_only_no_render_engine",
            "environment": {
                "backdrop": "deep_space_dark",
                "starfield_enabled": True,
            },
            "scientific_model": {
                "model_type": "schwarzschild_non_rotating_reference",
                "mass_solar": mass_solar,
                "schwarzschild_radius_km": schwarzschild_radius_km,
                "gravitational_radius_km": gravitational_radius_km,
                "isco_radius_km": isco_radius_km,
                "disk_inner_radius_rg": 6.0,
                "disk_outer_radius_rg": disk_outer_rg,
            },
            "visual_elements": {
                "event_horizon": {
                    "enabled": True,
                    "visual_radius_units": 1.0,
                    "material_hint": "pure_black_absorber",
                },
                "accretion_disk": {
                    "enabled": True,
                    "inner_ratio_to_rs": 3.0,
                    "outer_ratio_to_rs": round(disk_outer_rg / 2.0, 4),
                    "glow_intensity": parameters["disk_glow_intensity"],
                    "accent_color": parameters["accent_color"],
                    "segments": quality["disk_segments"],
                },
                "gravitational_lensing_ring": {
                    "enabled": parameters["show_lensing_ring"],
                    "representation": "stylized_halo_arc",
                },
                "spacetime_grid": {
                    "enabled": parameters["show_spacetime_grid"],
                    "representation": "embedding_analogy_mesh",
                    "subdivisions": quality["grid_subdivisions"],
                },
                "orbiting_body": {
                    "enabled": parameters["orbiting_body_enabled"],
                    "trajectory_type": "circular_illustrative_orbit",
                    "orbit_radius_ratio_to_rs": round(max(4.0, disk_outer_rg / 2.5), 4),
                },
            },
            "camera": {
                "preset": parameters["camera_preset"],
                "suggested_resolution": quality["suggested_resolution"],
            },
            "labels": list(self.manifest.labels),
            "duration_seconds": self.manifest.recommended_duration_seconds,
            "fps": self.manifest.recommended_fps,
        }
