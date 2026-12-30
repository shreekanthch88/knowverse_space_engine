"""Eukaryotic animal cell cutaway template."""

from __future__ import annotations

import math
from typing import Any

from backend.app.schemas.common import RenderProfile
from backend.app.schemas.template import TemplateManifest
from templates.base import ScientificTemplate


class CellStructureTemplate(ScientificTemplate):
    """Separates approximate micrometer dimensions from stylized cutaway organelle layout."""

    def __init__(self, manifest: TemplateManifest) -> None:
        super().__init__(manifest)

    def build_scene_config(
        self,
        parameters: dict[str, Any],
        *,
        render_profile: RenderProfile = RenderProfile.PREVIEW,
    ) -> dict[str, Any]:
        diameter_um = float(parameters["cell_diameter_um"])
        radius_um = diameter_um / 2.0
        volume_um3 = round((4.0 / 3.0) * math.pi * (radius_um ** 3), 2)
        nucleus_diameter_um = round(diameter_um * 0.3, 2)

        organelles: list[dict[str, Any]] = [
            {"name": "PlasmaMembrane", "enabled": True, "color_hex": "#38BDF8"},
            {"name": "Nucleus", "enabled": True, "estimated_diameter_um": nucleus_diameter_um, "color_hex": "#818CF8"},
        ]
        if parameters["show_mitochondria"]:
            organelles.append({"name": "Mitochondria", "enabled": True, "count": 4, "estimated_length_um": 2.0, "color_hex": "#FB7185"})
        if parameters["show_er_golgi"]:
            organelles.append({"name": "EndoplasmicReticulum", "enabled": True, "color_hex": "#2DD4BF"})
            organelles.append({"name": "GolgiApparatus", "enabled": True, "color_hex": "#FBBF24"})

        return {
            "rendering_status": "declarative_config_only_no_render_engine",
            "render_profile": render_profile.value,
            "scientific_model": {
                "cell_type": "generalized_eukaryotic_animal_cell",
                "cell_diameter_um": diameter_um,
                "estimated_spherical_volume_um3": volume_um3,
                "nominal_nucleus_diameter_um": nucleus_diameter_um,
            },
            "visual_elements": {
                "cutaway_mode": parameters["cutaway_mode"],
                "organelles": organelles,
                "stylized_crowding_simplified": True,
            },
            "animation_specs": [
                {"object_name": "CellRoot", "axis": "z", "start_degrees": 0.0, "end_degrees": 90.0}
            ],
            "labels": list(self.manifest.labels),
            "duration_seconds": self.manifest.recommended_duration_seconds,
            "fps": self.manifest.recommended_fps,
        }
