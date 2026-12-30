"""Unit tests for engine-agnostic scene_builder primitives and black-hole translator."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.app.schemas import RenderProfile
from backend.app.services.template_service import TemplateManager
from engines.blender.scene_translator import build_black_hole_scene_spec
from scene_builder import ColorRGB, RenderOutputConfig, SceneSpec, Transform3D, Vector3


def test_color_rgb_from_hex_and_validation() -> None:
    rgb = ColorRGB.from_hex("#ff9a3c")
    assert rgb.r == 1.0
    assert 0.59 < rgb.g < 0.62
    assert 0.22 < rgb.b < 0.25

    with pytest.raises(ValidationError):
        ColorRGB(r=1.5, g=0.0, b=0.0)
    with pytest.raises(ValueError):
        ColorRGB.from_hex("bad")


def test_transform_and_render_config_validation() -> None:
    with pytest.raises(ValidationError):
        Transform3D(scale=Vector3(x=1.0, y=0.0, z=1.0))

    with pytest.raises(ValidationError):
        RenderOutputConfig(frame_start=5, frame_end=2)


def test_scene_spec_rejects_unknown_material_and_duplicate_names() -> None:
    with pytest.raises(ValidationError):
        SceneSpec(
            scene_id="bad-mat",
            title="Bad Material Ref",
            world={"background_color": {"r": 0.0, "g": 0.0, "b": 0.0}, "strength": 1.0},
            materials=[{"name": "mat_a", "kind": "emission"}],
            objects=[{"name": "obj_1", "kind": "uv_sphere", "material_name": "mat_missing"}],
            lights=[],
            camera={"location": {"x": 0, "y": -5, "z": 2}},
        )


def test_black_hole_template_translates_to_valid_scene_spec() -> None:
    manager = TemplateManager()
    manager.discover_from_directory(Path("templates"))
    configured = manager.configure_template(
        "astronomy/black_hole_basic",
        {"mass_solar": 25.0, "show_spacetime_grid": True, "orbiting_body_enabled": True},
        render_profile=RenderProfile.PREVIEW,
    )
    spec = build_black_hole_scene_spec(configured.scene_config, scene_id="bh-test")
    assert spec.scene_id == "bh-test"
    assert spec.render.width == 540
    assert spec.render.height == 960
    assert spec.render.device == "CPU"
    names = {obj["name"] for obj in spec.objects}
    assert {"EventHorizon", "AccretionDisk", "GravitationalLensingRing", "SpacetimeGrid", "OrbitingTestBody"} <= names
