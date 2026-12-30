"""Tests for Pydantic project, scene, timing, and disclosure schemas."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from backend.app.schemas import (
    AssetReference,
    OutputMode,
    ProjectResolution,
    ProjectSchema,
    RenderProfile,
    RepresentationLevel,
    SceneSchema,
    SceneTiming,
    SceneTransition,
    ScientificDisclosure,
    SubjectFamily,
    TransitionType,
)


def _sample_scene(
    *,
    scene_id: str = "scene-01",
    order: int = 0,
    start_seconds: float = 0.0,
    duration_seconds: float = 10.0,
) -> SceneSchema:
    return SceneSchema(
        scene_id=scene_id,
        order=order,
        title="Accretion Disk Overview",
        description="Illustrative view of plasma orbiting the central shadow.",
        template_id="astronomy/black_hole",
        template_parameters={"mass_solar": 10.0},
        timing=SceneTiming(
            start_seconds=start_seconds,
            duration_seconds=duration_seconds,
            fps=30,
        ),
        transition_in=SceneTransition(
            transition_type=TransitionType.FADE_IN,
            duration_seconds=1.0,
        ),
        transition_out=SceneTransition(
            transition_type=TransitionType.FADE_OUT,
            duration_seconds=1.0,
        ),
        labels=["Event Horizon (Illustrative)", "Accretion Disk"],
    )


def test_valid_project_and_scene_round_trip() -> None:
    scene_1 = _sample_scene(scene_id="scene-01", order=0, start_seconds=0.0, duration_seconds=10.0)
    scene_2 = _sample_scene(scene_id="scene-02", order=1, start_seconds=10.0, duration_seconds=15.0)

    project = ProjectSchema(
        project_id="black-hole-poc",
        name="Black Hole Proof of Concept",
        description="Initial scientific visualisation prototype.",
        output_mode=OutputMode.CINEMATIC_EDUCATIONAL_VIDEO,
        subject_family=SubjectFamily.ASTRONOMY,
        topic="Black Holes",
        render_profile=RenderProfile.PREVIEW,
        resolution=ProjectResolution(width=1080, height=1920, fps=30),
        scenes=[scene_1, scene_2],
        assets=[
            AssetReference(
                asset_id="font-inter",
                name="Inter Regular",
                asset_type="font",
                source="https://rsms.me/inter/",
                creator="Rasmus Andersson",
                license_name="SIL OFL 1.1",
                commercial_use_allowed=True,
                modification_allowed=True,
            )
        ],
        scientific_disclosure=ScientificDisclosure(
            representation_level=RepresentationLevel.APPROXIMATE_SIMULATION,
            assumptions=["Schwarzschild-inspired non-rotating illustrative model"],
            units=["solar masses", "seconds"],
            sources=["General relativity introductory literature"],
            limitations=["Not a full GRMHD simulation"],
        ),
        tags=["poc", "black-hole"],
    )

    assert project.resolution.aspect_ratio_label == "9:16"
    assert project.total_duration_seconds == 25.0
    assert scene_1.timing.end_seconds == 10.0
    assert scene_1.timing.duration_frames == 300

    payload = project.model_dump_json()
    reloaded = ProjectSchema.model_validate_json(payload)
    assert reloaded.project_id == "black-hole-poc"
    assert len(reloaded.scenes) == 2


def test_invalid_scene_timing_rejected() -> None:
    with pytest.raises(ValidationError):
        SceneTiming(start_seconds=-1.0, duration_seconds=5.0, fps=30)

    with pytest.raises(ValidationError):
        SceneTiming(start_seconds=0.0, duration_seconds=0.0, fps=30)

    with pytest.raises(ValidationError):
        SceneTiming(start_seconds=0.0, duration_seconds=5.0, fps=0)

    with pytest.raises(ValidationError):
        SceneTiming(start_seconds=0.0, duration_seconds=5.0, fps=240)


def test_invalid_scene_transitions_rejected() -> None:
    with pytest.raises(ValidationError):
        SceneTransition(transition_type=TransitionType.CUT, duration_seconds=0.5)

    with pytest.raises(ValidationError):
        SceneTransition(transition_type=TransitionType.FADE_IN, duration_seconds=0.0)

    with pytest.raises(ValidationError):
        SceneSchema(
            scene_id="too-short",
            order=0,
            title="Too Short",
            timing=SceneTiming(duration_seconds=1.5, fps=30),
            transition_in=SceneTransition(
                transition_type=TransitionType.FADE_IN,
                duration_seconds=1.0,
            ),
            transition_out=SceneTransition(
                transition_type=TransitionType.FADE_OUT,
                duration_seconds=1.0,
            ),
        )


def test_invalid_scene_fields_and_extra_keys_rejected() -> None:
    with pytest.raises(ValidationError):
        SceneSchema(
            scene_id="bad id with spaces",
            order=0,
            title="Invalid ID",
            timing=SceneTiming(duration_seconds=5.0),
        )

    with pytest.raises(ValidationError):
        SceneSchema(
            scene_id="blank-label",
            order=0,
            title="Blank Label",
            timing=SceneTiming(duration_seconds=5.0),
            labels=["Valid", "   "],
        )

    with pytest.raises(ValidationError):
        SceneSchema(
            scene_id="extra-field",
            order=0,
            title="Extra Field",
            timing=SceneTiming(duration_seconds=5.0),
            unexpected_key="not allowed",  # type: ignore[call-arg]
        )


def test_project_rejects_duplicate_and_non_contiguous_scenes() -> None:
    with pytest.raises(ValidationError):
        ProjectSchema(
            project_id="dup-scenes",
            name="Duplicate Scene IDs",
            subject_family=SubjectFamily.PHYSICS,
            topic="Gravity",
            scenes=[
                _sample_scene(scene_id="same-id", order=0, start_seconds=0.0),
                _sample_scene(scene_id="same-id", order=1, start_seconds=10.0),
            ],
        )

    with pytest.raises(ValidationError):
        ProjectSchema(
            project_id="gap-order",
            name="Non-contiguous Orders",
            subject_family=SubjectFamily.PHYSICS,
            topic="Gravity",
            scenes=[
                _sample_scene(scene_id="s1", order=0, start_seconds=0.0),
                _sample_scene(scene_id="s2", order=2, start_seconds=10.0),
            ],
        )


def test_project_rejects_overlapping_scenes() -> None:
    with pytest.raises(ValidationError):
        ProjectSchema(
            project_id="overlap",
            name="Overlapping Scenes",
            subject_family=SubjectFamily.ASTRONOMY,
            topic="Orbital Mechanics",
            scenes=[
                _sample_scene(scene_id="s1", order=0, start_seconds=0.0, duration_seconds=12.0),
                _sample_scene(scene_id="s2", order=1, start_seconds=10.0, duration_seconds=5.0),
            ],
        )


def test_project_rejects_bad_timestamps_schema_version_and_duplicate_assets() -> None:
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationError):
        ProjectSchema(
            project_id="bad-time",
            name="Bad Timestamps",
            subject_family=SubjectFamily.BIOLOGY,
            topic="DNA",
            created_at=now,
            updated_at=now - timedelta(seconds=5),
        )

    with pytest.raises(ValidationError):
        ProjectSchema(
            project_id="bad-semver",
            name="Bad Version",
            schema_version="v1",
            subject_family=SubjectFamily.CHEMISTRY,
            topic="Molecules",
        )

    dup_asset = AssetReference(
        asset_id="asset-1",
        name="Asset One",
        source="internal://generated",
        license_name="Project Internal",
    )
    with pytest.raises(ValidationError):
        ProjectSchema(
            project_id="dup-assets",
            name="Duplicate Assets",
            subject_family=SubjectFamily.TECHNOLOGY,
            topic="Semiconductors",
            assets=[dup_asset, dup_asset],
        )


def test_scientific_disclosure_rejects_blank_entries() -> None:
    with pytest.raises(ValidationError):
        ScientificDisclosure(assumptions=["Valid assumption", ""])
