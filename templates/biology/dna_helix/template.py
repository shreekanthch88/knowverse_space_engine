"""B-DNA double-helix template separating pairing/dimensions from stylized geometry."""

from __future__ import annotations

import math
from typing import Any

from fastapi import status

from backend.app.core.exceptions import KnowverseError
from backend.app.schemas.common import RenderProfile
from backend.app.schemas.template import TemplateManifest
from templates.base import ScientificTemplate

_COMPLEMENT = {"A": "T", "T": "A", "G": "C", "C": "G"}
_H_BONDS = {"A": 2, "T": 2, "G": 3, "C": 3}
_BASE_COLORS = {"A": "#38BDF8", "T": "#F472B6", "G": "#34D399", "C": "#FBBF24"}


class DnaHelixTemplate(ScientificTemplate):
    """Generates validated complementary B-DNA base-pair data and helical geometry hints."""

    def __init__(self, manifest: TemplateManifest) -> None:
        super().__init__(manifest)

    def build_scene_config(
        self,
        parameters: dict[str, Any],
        *,
        render_profile: RenderProfile = RenderProfile.PREVIEW,
    ) -> dict[str, Any]:
        strand = str(parameters["sequence_strand"]).upper()
        invalid = sorted(set(strand) - set(_COMPLEMENT.keys()))
        if invalid:
            raise KnowverseError(
                f"sequence_strand may only contain A, T, G, C (found: {invalid}).",
                code="INVALID_DNA_SEQUENCE",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        bp_per_turn = 10.5
        pitch_nm = 3.4
        rise_nm = pitch_nm / bp_per_turn
        twist_deg = 360.0 / bp_per_turn
        length_nm = round(len(strand) * rise_nm, 3)

        pairs = []
        for idx, base in enumerate(strand):
            comp = _COMPLEMENT[base]
            pairs.append(
                {
                    "index": idx,
                    "strand_5to3": base,
                    "strand_3to5": comp,
                    "hydrogen_bonds": _H_BONDS[base],
                    "angle_degrees": round(idx * twist_deg, 2),
                    "y_position_nm": round(idx * rise_nm, 3),
                    "colors": [_BASE_COLORS[base], _BASE_COLORS[comp]],
                }
            )

        return {
            "rendering_status": "declarative_config_only_no_render_engine",
            "render_profile": render_profile.value,
            "scientific_model": {
                "form": "B-DNA",
                "diameter_nm": 2.0,
                "pitch_nm": pitch_nm,
                "base_pairs_per_turn": bp_per_turn,
                "rise_per_bp_nm": round(rise_nm, 4),
                "total_length_nm": length_nm,
                "complementary_strand": "".join(_COMPLEMENT[b] for b in strand),
                "gc_content_percent": round(((strand.count("G") + strand.count("C")) / len(strand)) * 100.0, 2),
            },
            "visual_elements": {
                "helix_radius_units": 1.0,
                "show_hydrogen_bonds": parameters["show_hydrogen_bonds"],
                "base_pairs": pairs,
                "total_turns": round(len(strand) / bp_per_turn, 3),
                "stylized": True,
            },
            "animation_specs": [
                {
                    "object_name": "DnaHelixRoot",
                    "axis": "z",
                    "start_degrees": 0.0,
                    "end_degrees": round(360.0 * float(parameters["rotation_turns"]), 2),
                }
            ],
            "labels": list(self.manifest.labels),
            "duration_seconds": self.manifest.recommended_duration_seconds,
            "fps": self.manifest.recommended_fps,
        }
