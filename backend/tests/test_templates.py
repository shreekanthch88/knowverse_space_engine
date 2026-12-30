"""Unit tests for Scientific Template Framework schemas, interface, discovery, and versioning."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from backend.app.core.exceptions import KnowverseError
from backend.app.schemas import (
    ParameterType,
    RenderProfile,
    RepresentationLevel,
    ScientificDisclosure,
    SubjectFamily,
    TemplateLicenseInfo,
    TemplateManifest,
    TemplateParameterSpec,
)
from backend.app.services.template_service import TemplateManager
from templates.astronomy.black_hole_basic.template import compute_schwarzschild_radius_km
from templates.base import DeclarativeManifestTemplate, ScientificTemplate


def _make_manifest(
    *,
    template_id: str = "physics/wave_demo",
    version: str = "1.0.0",
    subject_family: SubjectFamily = SubjectFamily.PHYSICS,
    parameters: list[TemplateParameterSpec] | None = None,
    entrypoint: str | None = None,
) -> TemplateManifest:
    return TemplateManifest(
        template_id=template_id,
        version=version,
        name="Wave Demo",
        description="Minimal declarative wave template for testing.",
        subject_family=subject_family,
        parameters=parameters
        if parameters is not None
        else [
            TemplateParameterSpec(
                name="frequency_hz",
                label="Frequency",
                param_type=ParameterType.FLOAT,
                unit="Hz",
                default=2.0,
                min_value=0.1,
                max_value=20.0,
            ),
            TemplateParameterSpec(
                name="cycles",
                label="Cycles",
                param_type=ParameterType.INTEGER,
                required=True,
                min_value=1,
                max_value=100,
            ),
            TemplateParameterSpec(
                name="show_axes",
                label="Show Axes",
                param_type=ParameterType.BOOLEAN,
                default=True,
            ),
            TemplateParameterSpec(
                name="wave_mode",
                label="Wave Mode",
                param_type=ParameterType.ENUM,
                default="sine",
                choices=["sine", "cosine"],
            ),
            TemplateParameterSpec(
                name="line_color",
                label="Line Color",
                param_type=ParameterType.COLOR_HEX,
                default="#33aaff",
            ),
        ],
        scientific_disclosure=ScientificDisclosure(
            representation_level=RepresentationLevel.MATHEMATICAL_MODEL,
            assumptions=["Idealized 1D harmonic wave"],
            units=["Hz"],
        ),
        license_info=TemplateLicenseInfo(
            author="Test Author",
            source="internal://test",
            license_name="Project Internal",
        ),
        entrypoint=entrypoint,
    )


def test_discover_real_starter_black_hole_template() -> None:
    manager = TemplateManager()
    count = manager.discover_from_directory(Path("templates"))
    assert count >= 1

    listing = manager.list_templates()
    ids = [item.template_id for item in listing]
    assert "astronomy/black_hole_basic" in ids

    result = manager.configure_template(
        "astronomy/black_hole_basic",
        {"mass_solar": 10.0, "camera_preset": "polar_overview", "accent_color": "#ffaa00"},
        render_profile=RenderProfile.PREVIEW,
    )
    assert result.template_id == "astronomy/black_hole_basic"
    assert result.version == "1.0.0"
    assert result.validated_parameters["accent_color"] == "#FFAA00"
    assert result.validated_parameters["camera_preset"] == "polar_overview"
    assert result.scientific_disclosure.representation_level == RepresentationLevel.APPROXIMATE_SIMULATION

    # Textbook Schwarzschild radius check for 10 solar masses (~29.53 km)
    r_s = result.scene_config["scientific_model"]["schwarzschild_radius_km"]
    assert math.isclose(r_s, compute_schwarzschild_radius_km(10.0), rel_tol=1e-6)
    assert 29.4 < r_s < 29.7
    assert result.scene_config["camera"]["suggested_resolution"] == {"width": 540, "height": 960}
    assert result.scene_config["rendering_status"] == "declarative_config_only_no_render_engine"


def test_manifest_validation_rejects_bad_definitions() -> None:
    # Mismatched subject_family vs template_id prefix
    with pytest.raises(ValidationError):
        _make_manifest(template_id="biology/wave_demo", subject_family=SubjectFamily.PHYSICS)

    # Bad semver
    with pytest.raises(ValidationError):
        _make_manifest(version="v1.0")

    # Duplicate parameter names
    dup = TemplateParameterSpec(
        name="amp", label="Amplitude", param_type=ParameterType.FLOAT, default=1.0
    )
    with pytest.raises(ValidationError):
        _make_manifest(parameters=[dup, dup])

    # Optional parameter without default
    with pytest.raises(ValidationError):
        TemplateParameterSpec(
            name="missing_def",
            label="Missing Default",
            param_type=ParameterType.STRING,
            required=False,
        )

    # Enum without choices
    with pytest.raises(ValidationError):
        TemplateParameterSpec(
            name="mode",
            label="Mode",
            param_type=ParameterType.ENUM,
            required=True,
        )

    # Default out of bounds
    with pytest.raises(ValidationError):
        TemplateParameterSpec(
            name="ratio",
            label="Ratio",
            param_type=ParameterType.FLOAT,
            default=50.0,
            min_value=0.0,
            max_value=10.0,
        )


def test_parameter_validation_and_versioning() -> None:
    manager = TemplateManager()
    t_v1 = DeclarativeManifestTemplate(_make_manifest(version="1.0.0"))
    t_v2 = DeclarativeManifestTemplate(_make_manifest(version="1.2.0"))
    manager.register(t_v1)
    manager.register(t_v2)

    assert manager.list_versions("physics/wave_demo") == ["1.2.0", "1.0.0"]
    assert manager.get_manifest("physics/wave_demo").version == "1.2.0"
    assert manager.get_manifest("physics/wave_demo", version="1.0.0").version == "1.0.0"
    assert len(manager.list_templates(all_versions=False)) == 1
    assert len(manager.list_templates(all_versions=True)) == 2

    # Duplicate registration -> 409
    with pytest.raises(KnowverseError) as dup_exc:
        manager.register(t_v1)
    assert dup_exc.value.code == "TEMPLATE_ALREADY_REGISTERED"

    # Valid configure applies defaults
    ok = manager.configure_template("physics/wave_demo", {"cycles": 5})
    assert ok.validated_parameters["frequency_hz"] == 2.0
    assert ok.validated_parameters["cycles"] == 5
    assert ok.validated_parameters["line_color"] == "#33AAFF"

    # Reject unknown param, missing required, bool-for-int, out-of-range, NaN, bad enum, bad hex
    for bad_params in (
        {"cycles": 5, "unknown_key": 1},
        {},
        {"cycles": True},
        {"cycles": 5, "frequency_hz": 99.0},
        {"cycles": 5, "frequency_hz": float("nan")},
        {"cycles": 5, "wave_mode": "square"},
        {"cycles": 5, "line_color": "blue"},
    ):
        with pytest.raises(KnowverseError) as exc_info:
            manager.configure_template("physics/wave_demo", bad_params)
        assert exc_info.value.code == "INVALID_TEMPLATE_PARAMETERS"
        assert exc_info.value.status_code == 400


def test_discovery_supports_manifest_only_and_rejects_unsafe_entrypoint(tmp_path: Path) -> None:
    safe_dir = tmp_path / "physics" / "simple_manifest"
    safe_dir.mkdir(parents=True)
    manifest = _make_manifest(template_id="physics/simple_manifest", version="0.1.0")
    (safe_dir / "manifest.json").write_text(manifest.model_dump_json(indent=2), encoding="utf-8")

    manager = TemplateManager()
    assert manager.discover_from_directory(tmp_path) == 1
    result = manager.configure_template("physics/simple_manifest", {"cycles": 3})
    assert result.scene_config["mode"] == "declarative_manifest_only"

    # Unsafe entrypoint outside 'templates.' must be rejected
    bad_dir = tmp_path / "unsafe"
    bad_dir.mkdir()
    bad_manifest = _make_manifest(
        template_id="physics/unsafe_demo",
        entrypoint="os:system",
    )
    (bad_dir / "manifest.json").write_text(json.dumps(bad_manifest.model_dump(mode="json")), encoding="utf-8")

    bad_manager = TemplateManager()
    with pytest.raises(KnowverseError) as exc_info:
        bad_manager.discover_from_directory(bad_dir)
    assert exc_info.value.code == "UNSAFE_TEMPLATE_ENTRYPOINT"


def test_missing_template_and_version_errors() -> None:
    manager = TemplateManager()
    with pytest.raises(KnowverseError) as exc_missing:
        manager.get_manifest("astronomy/does_not_exist")
    assert exc_missing.value.code == "TEMPLATE_NOT_FOUND"
    assert exc_missing.value.status_code == 404

    manager.register(DeclarativeManifestTemplate(_make_manifest(version="1.0.0")))
    with pytest.raises(KnowverseError) as exc_ver:
        manager.get_manifest("physics/wave_demo", version="9.9.9")
    assert exc_ver.value.code == "TEMPLATE_VERSION_NOT_FOUND"
    assert exc_ver.value.status_code == 404
