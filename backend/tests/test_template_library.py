"""Independent unit tests for every Phase 11 scientific template."""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from backend.app.core.exceptions import KnowverseError
from backend.app.schemas import RenderProfile, RepresentationLevel
from backend.app.services.template_service import TemplateManager


def _load_manager() -> TemplateManager:
    mgr = TemplateManager()
    mgr.discover_from_directory(Path("templates"))
    return mgr


def test_solar_system_template() -> None:
    mgr = _load_manager()
    res = mgr.configure_template(
        "astronomy/solar_system",
        {"planet_count": 8, "distance_scale_mode": "logarithmic_compressed"},
        render_profile=RenderProfile.PREVIEW,
    )
    assert res.template_id == "astronomy/solar_system"
    assert res.scientific_disclosure.representation_level == RepresentationLevel.APPROXIMATE_SIMULATION
    assert res.scientific_disclosure.reviewed is False

    planets = res.scene_config["scientific_model"]["planets"]
    assert len(planets) == 8
    earth = next(p for p in planets if p["name"] == "Earth")
    assert math.isclose(earth["semi_major_axis_au"], 1.0, abs_tol=1e-6)
    assert math.isclose(earth["kepler_period_years"], 1.0, abs_tol=1e-3)
    assert all(vp["not_to_scale"] is True for vp in res.scene_config["visual_elements"]["planets"])

    with pytest.raises(KnowverseError):
        mgr.configure_template("astronomy/solar_system", {"planet_count": 12})


def test_planetary_motion_template() -> None:
    mgr = _load_manager()
    res = mgr.configure_template(
        "astronomy/planetary_motion",
        {"semi_major_axis_au": 1.0, "eccentricity": 0.5, "star_mass_solar": 1.0},
    )
    model = res.scene_config["scientific_model"]
    assert math.isclose(model["perihelion_au"], 0.5, abs_tol=1e-5)
    assert math.isclose(model["aphelion_au"], 1.5, abs_tol=1e-5)
    assert math.isclose(model["orbital_period_years"], 1.0, abs_tol=1e-5)
    assert res.scientific_disclosure.representation_level == RepresentationLevel.MATHEMATICAL_MODEL
    with pytest.raises(KnowverseError):
        mgr.configure_template("astronomy/planetary_motion", {"eccentricity": 1.2})


def test_dna_helix_template() -> None:
    mgr = _load_manager()
    res = mgr.configure_template("biology/dna_helix", {"sequence_strand": "ATGCGC"})
    model = res.scene_config["scientific_model"]
    assert model["complementary_strand"] == "TACGCG"
    assert math.isclose(model["gc_content_percent"], 66.67, abs_tol=0.02)
    assert res.scene_config["visual_elements"]["base_pairs"][0]["hydrogen_bonds"] == 2
    assert res.scene_config["visual_elements"]["base_pairs"][2]["hydrogen_bonds"] == 3
    with pytest.raises(KnowverseError) as exc:
        mgr.configure_template("biology/dna_helix", {"sequence_strand": "ATGX"})
    assert exc.value.code == "INVALID_DNA_SEQUENCE"


def test_cell_structure_template() -> None:
    mgr = _load_manager()
    res = mgr.configure_template(
        "biology/cell_structure",
        {"cell_diameter_um": 20.0, "show_mitochondria": False, "cutaway_mode": "half_section"},
    )
    org_names = {o["name"] for o in res.scene_config["visual_elements"]["organelles"]}
    assert "Nucleus" in org_names
    assert "Mitochondria" not in org_names
    assert res.scene_config["scientific_model"]["nominal_nucleus_diameter_um"] == 6.0
    assert res.scientific_disclosure.representation_level == RepresentationLevel.ARTISTIC_REPRESENTATION


def test_atomic_structure_template() -> None:
    mgr = _load_manager()
    res = mgr.configure_template("physics/atomic_structure", {"atomic_number": 6})
    model = res.scene_config["scientific_model"]
    assert model["symbol"] == "C"
    assert model["shell_configuration"] == [2, 4]
    assert res.scene_config["visual_elements"]["nucleus_not_to_scale"] is True
    with pytest.raises(KnowverseError):
        mgr.configure_template("physics/atomic_structure", {"atomic_number": 50})


def test_gravity_relativity_template() -> None:
    mgr = _load_manager()
    res = mgr.configure_template(
        "physics/gravity_relativity",
        {"mass_earth_masses": 1.0, "radius_km": 6371.0},
    )
    model = res.scene_config["scientific_model"]
    # Earth escape velocity ~ 11.186 km/s
    assert 11.1 < model["escape_velocity_km_s"] < 11.3
    assert 0.99999999 < model["time_dilation_factor_dtau_dt"] < 1.0
    assert res.scene_config["visual_elements"]["embedding_grid"]["is_analogy_only"] is True
    with pytest.raises(KnowverseError) as exc:
        mgr.configure_template(
            "physics/gravity_relativity",
            {"mass_earth_masses": 1_000_000.0, "radius_km": 5.0},
        )
    assert exc.value.code == "RADIUS_INSIDE_HORIZON"


def test_molecular_reactions_template_conserves_atoms() -> None:
    mgr = _load_manager()
    for preset in ("water_synthesis", "methane_combustion", "acid_base_neutralization"):
        res = mgr.configure_template(
            "chemistry/molecular_reactions",
            {"reaction_preset": preset, "molar_scale": 2},
        )
        model = res.scene_config["scientific_model"]
        assert model["atoms_conserved"] is True
        assert model["reactant_atom_counts"] == model["product_atom_counts"]
        assert model["thermal_type"] == "exothermic"


def test_all_eight_templates_discovered_across_four_families() -> None:
    mgr = _load_manager()
    listing = mgr.list_templates()
    ids = {item.template_id for item in listing}
    expected = {
        "astronomy/black_hole_basic",
        "astronomy/solar_system",
        "astronomy/planetary_motion",
        "biology/dna_helix",
        "biology/cell_structure",
        "physics/atomic_structure",
        "physics/gravity_relativity",
        "chemistry/molecular_reactions",
    }
    assert expected <= ids
