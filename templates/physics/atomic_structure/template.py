"""Atomic structure template (Z=1..20) with explicit Bohr-analogy caveat."""

from __future__ import annotations

from typing import Any

from backend.app.schemas.common import RenderProfile
from backend.app.schemas.template import TemplateManifest
from templates.base import ScientificTemplate

_ELEMENTS: dict[int, tuple[str, str]] = {
    1: ("H", "Hydrogen"), 2: ("He", "Helium"), 3: ("Li", "Lithium"), 4: ("Be", "Beryllium"),
    5: ("B", "Boron"), 6: ("C", "Carbon"), 7: ("N", "Nitrogen"), 8: ("O", "Oxygen"),
    9: ("F", "Fluorine"), 10: ("Ne", "Neon"), 11: ("Na", "Sodium"), 12: ("Mg", "Magnesium"),
    13: ("Al", "Aluminum"), 14: ("Si", "Silicon"), 15: ("P", "Phosphorus"), 16: ("S", "Sulfur"),
    17: ("Cl", "Chlorine"), 18: ("Ar", "Argon"), 19: ("K", "Potassium"), 20: ("Ca", "Calcium"),
}


def _compute_shells(atomic_number: int) -> list[int]:
    capacities = (2, 8, 8, 2)
    remaining = atomic_number
    shells: list[int] = []
    for cap in capacities:
        if remaining <= 0:
            break
        placed = min(remaining, cap)
        shells.append(placed)
        remaining -= placed
    return shells


class AtomicStructureTemplate(ScientificTemplate):
    """Emits neutral-atom shell occupancy paired with pedagogical visual hints."""

    def __init__(self, manifest: TemplateManifest) -> None:
        super().__init__(manifest)

    def build_scene_config(
        self,
        parameters: dict[str, Any],
        *,
        render_profile: RenderProfile = RenderProfile.PREVIEW,
    ) -> dict[str, Any]:
        z = int(parameters["atomic_number"])
        symbol, name = _ELEMENTS[z]
        shells = _compute_shells(z)

        visual_shells = [
            {
                "shell_index": idx + 1,
                "electron_count": count,
                "visual_radius_units": round(1.5 + idx * 1.1, 2),
                "color_hex": "#38BDF8",
            }
            for idx, count in enumerate(shells)
        ]

        return {
            "rendering_status": "declarative_config_only_no_render_engine",
            "render_profile": render_profile.value,
            "scientific_model": {
                "atomic_number": z,
                "symbol": symbol,
                "element_name": name,
                "neutral_electrons": z,
                "shell_configuration": shells,
                "model_caveat": "Simplified Bohr-like shell analogy; not a 3D Schrodinger wavefunction.",
            },
            "visual_elements": {
                "nucleus_not_to_scale": True,
                "model_style": parameters["model_style"],
                "show_orbital_rings": parameters["show_orbital_rings"],
                "shells": visual_shells,
            },
            "animation_specs": [
                {"object_name": f"Shell_{i+1}", "axis": "z", "start_degrees": 0.0, "end_degrees": 360.0 / (i + 1)}
                for i in range(len(shells))
            ],
            "labels": list(self.manifest.labels),
            "duration_seconds": self.manifest.recommended_duration_seconds,
            "fps": self.manifest.recommended_fps,
        }
