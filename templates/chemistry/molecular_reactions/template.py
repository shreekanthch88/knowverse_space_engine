"""Molecular reactions template with verified atom-conserving stoichiometry."""

from __future__ import annotations

from typing import Any

from backend.app.schemas.common import RenderProfile
from backend.app.schemas.template import TemplateManifest
from templates.base import ScientificTemplate

_REACTIONS: dict[str, dict[str, Any]] = {
    "water_synthesis": {
        "equation": "2 H2 + O2 -> 2 H2O",
        "reactants": [("H2", 2, {"H": 2}), ("O2", 1, {"O": 2})],
        "products": [("H2O", 2, {"H": 2, "O": 1})],
        "approx_delta_h_kj_mol": -572.0,
        "thermal_type": "exothermic",
    },
    "methane_combustion": {
        "equation": "CH4 + 2 O2 -> CO2 + 2 H2O",
        "reactants": [("CH4", 1, {"C": 1, "H": 4}), ("O2", 2, {"O": 2})],
        "products": [("CO2", 1, {"C": 1, "O": 2}), ("H2O", 2, {"H": 2, "O": 1})],
        "approx_delta_h_kj_mol": -890.0,
        "thermal_type": "exothermic",
    },
    "acid_base_neutralization": {
        "equation": "HCl + NaOH -> NaCl + H2O",
        "reactants": [("HCl", 1, {"H": 1, "Cl": 1}), ("NaOH", 1, {"Na": 1, "O": 1, "H": 1})],
        "products": [("NaCl", 1, {"Na": 1, "Cl": 1}), ("H2O", 1, {"H": 2, "O": 1})],
        "approx_delta_h_kj_mol": -57.3,
        "thermal_type": "exothermic",
    },
}


def _count_atoms(species: list[tuple[str, int, dict[str, int]]], scale: int) -> dict[str, int]:
    totals: dict[str, int] = {}
    for _formula, coeff, comp in species:
        for elem, count in comp.items():
            totals[elem] = totals.get(elem, 0) + coeff * scale * count
    return dict(sorted(totals.items()))


class MolecularReactionsTemplate(ScientificTemplate):
    """Emits balanced stoichiometry, atom counts, and schematic energy-barrier curves."""

    def __init__(self, manifest: TemplateManifest) -> None:
        super().__init__(manifest)

    def build_scene_config(
        self,
        parameters: dict[str, Any],
        *,
        render_profile: RenderProfile = RenderProfile.PREVIEW,
    ) -> dict[str, Any]:
        preset_key = str(parameters["reaction_preset"])
        scale = int(parameters["molar_scale"])
        rxn = _REACTIONS[preset_key]

        reactant_atoms = _count_atoms(rxn["reactants"], scale)
        product_atoms = _count_atoms(rxn["products"], scale)
        atoms_conserved = reactant_atoms == product_atoms
        delta_h = round(float(rxn["approx_delta_h_kj_mol"]) * scale, 2)

        energy_curve = (
            [
                {"progress": 0.0, "relative_energy": 0.55},
                {"progress": 0.45, "relative_energy": 0.92},
                {"progress": 1.0, "relative_energy": 0.2},
            ]
            if parameters["show_energy_profile"]
            else []
        )

        return {
            "rendering_status": "declarative_config_only_no_render_engine",
            "render_profile": render_profile.value,
            "scientific_model": {
                "reaction_preset": preset_key,
                "balanced_equation": rxn["equation"],
                "molar_scale": scale,
                "reactant_atom_counts": reactant_atoms,
                "product_atom_counts": product_atoms,
                "atoms_conserved": atoms_conserved,
                "approx_delta_h_kj": delta_h,
                "thermal_type": rxn["thermal_type"],
            },
            "visual_elements": {
                "show_energy_profile": parameters["show_energy_profile"],
                "energy_profile_schematic": energy_curve,
                "stylized_ball_and_stick": True,
            },
            "animation_specs": [
                {"phase": "approach_and_collision", "start_ratio": 0.0, "end_ratio": 0.45},
                {"phase": "bond_rearrangement", "start_ratio": 0.45, "end_ratio": 0.65},
                {"phase": "product_separation", "start_ratio": 0.65, "end_ratio": 1.0},
            ],
            "labels": list(self.manifest.labels),
            "duration_seconds": self.manifest.recommended_duration_seconds,
            "fps": self.manifest.recommended_fps,
        }
