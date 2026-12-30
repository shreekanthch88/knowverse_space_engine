"""Deterministic unit tests for Phase 5 Animation and Camera Controller."""

from __future__ import annotations

import ast
import math
from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.app.schemas import RenderProfile
from backend.app.services.template_service import TemplateManager
from engines.blender.scene_translator import (
    attach_black_hole_animation,
    build_black_hole_scene_spec,
)
from scene_builder.animation_manager import (
    AnimationController,
    AnimationProperty,
    AnimationTrack,
    CircularOrbitTrajectory,
    CubicBezierTrajectory,
    EasingType,
    EllipticalOrbitTrajectory,
    Keyframe,
    LinearTrajectory,
    ObjectAnimationSpec,
    ScenePlaybackTiming,
    apply_easing,
)
from scene_builder.camera_manager import CameraController
from scene_builder.scene_spec import SceneSpec, Vector3


def test_easing_boundaries_and_monotonicity() -> None:
    for easing in EasingType:
        assert math.isclose(apply_easing(0.0, easing), 0.0, abs_tol=1e-9)
        assert math.isclose(apply_easing(1.0, easing), 1.0, abs_tol=1e-9)
        # Clamping outside [0, 1]
        assert apply_easing(-0.5, easing) == 0.0
        assert apply_easing(1.5, easing) == 1.0

    # HOLD stays at 0 until t == 1
    assert apply_easing(0.99, EasingType.HOLD) == 0.0
    # Ease-in starts slower than linear; ease-out starts faster
    assert apply_easing(0.25, EasingType.EASE_IN_QUAD) < 0.25
    assert apply_easing(0.25, EasingType.EASE_OUT_QUAD) > 0.25


def test_keyframe_validation_and_evaluation() -> None:
    track = AnimationTrack(
        property=AnimationProperty.LOCATION,
        keyframes=[
            Keyframe(frame=1, value=(0.0, 0.0, 0.0), easing=EasingType.LINEAR),
            Keyframe(frame=11, value=(10.0, 20.0, 30.0), easing=EasingType.LINEAR),
        ],
    )
    assert track.evaluate(0) == (0.0, 0.0, 0.0)
    assert track.evaluate(6) == (5.0, 10.0, 15.0)
    assert track.evaluate(20) == (10.0, 20.0, 30.0)

    # Reject unsorted or duplicate frames, or wrong value arity
    with pytest.raises(ValidationError):
        AnimationTrack(
            property=AnimationProperty.LOCATION,
            keyframes=[
                Keyframe(frame=10, value=(0.0, 0.0, 0.0)),
                Keyframe(frame=5, value=(1.0, 1.0, 1.0)),
            ],
        )
    with pytest.raises(ValidationError):
        AnimationTrack(
            property=AnimationProperty.LENS_MM,
            keyframes=[Keyframe(frame=1, value=(1.0, 2.0, 3.0))],
        )


def test_trajectories_linear_circular_elliptical_bezier() -> None:
    lin = LinearTrajectory(start=Vector3(x=0, y=0, z=0), end=Vector3(x=10, y=0, z=0), easing=EasingType.LINEAR)
    assert lin.sample(0.5) == (5.0, 0.0, 0.0)

    circ = CircularOrbitTrajectory(radius=5.0, start_angle_degrees=0.0, end_angle_degrees=360.0)
    assert circ.sample(0.0) == (5.0, 0.0, 0.0)
    x_q, y_q, z_q = circ.sample(0.25)
    assert math.isclose(x_q, 0.0, abs_tol=1e-5)
    assert math.isclose(y_q, 5.0, abs_tol=1e-5)
    assert math.isclose(z_q, 0.0, abs_tol=1e-5)
    # Full orbit closes back to start
    x_e, y_e, _ = circ.sample(1.0)
    assert math.isclose(x_e, 5.0, abs_tol=1e-5)
    assert math.isclose(y_e, 0.0, abs_tol=1e-5)

    ell = EllipticalOrbitTrajectory(semi_major=6.0, semi_minor=3.0)
    assert ell.sample(0.0) == (6.0, 0.0, 0.0)
    ex, ey, _ = ell.sample(0.25)
    assert math.isclose(ex, 0.0, abs_tol=1e-5)
    assert math.isclose(ey, 3.0, abs_tol=1e-5)

    bez = CubicBezierTrajectory(
        p0=Vector3(x=0, y=0, z=0),
        p1=Vector3(x=0, y=5, z=0),
        p2=Vector3(x=10, y=5, z=0),
        p3=Vector3(x=10, y=0, z=0),
    )
    assert bez.sample(0.0) == (0.0, 0.0, 0.0)
    assert bez.sample(1.0) == (10.0, 0.0, 0.0)
    assert bez.sample(0.5)[1] > 0.0


def test_deterministic_playback_and_bounds_check() -> None:
    timing = ScenePlaybackTiming(fps=24, duration_seconds=2.0, frame_start=1)
    assert timing.frame_count == 48
    assert timing.frame_end == 48
    assert timing.frame_to_seconds(25) == 1.0

    ctrl = AnimationController(timing)
    spin = ObjectAnimationSpec(
        object_name="AccretionDisk",
        tracks=[ctrl.spin_track(axis="z", start_degrees=0.0, end_degrees=180.0)],
    )
    playback_a = ctrl.sample_playback([spin])
    playback_b = ctrl.sample_playback([spin])
    assert playback_a == playback_b
    assert len(playback_a) == 48
    assert playback_a[0]["objects"]["AccretionDisk"]["rotation_degrees"] == (0.0, 0.0, 0.0)
    assert playback_a[-1]["objects"]["AccretionDisk"]["rotation_degrees"] == (0.0, 0.0, 180.0)

    # Out-of-bounds keyframe rejected
    bad_anim = ObjectAnimationSpec(
        object_name="AccretionDisk",
        tracks=[
            AnimationTrack(
                property=AnimationProperty.LOCATION,
                keyframes=[Keyframe(frame=999, value=(0.0, 0.0, 0.0))],
            )
        ],
    )
    with pytest.raises(ValueError):
        ctrl.validate_bounds([bad_anim])


def test_camera_controller_and_black_hole_animation_integration() -> None:
    timing = ScenePlaybackTiming(fps=24, duration_seconds=3.0, frame_start=1)
    cam_ctrl = CameraController(timing)

    dolly = cam_ctrl.dolly_zoom(
        start_location=Vector3(x=0.0, y=-20.0, z=4.0),
        end_location=Vector3(x=0.0, y=-10.0, z=2.0),
        lens_start_mm=30.0,
        lens_end_mm=55.0,
    )
    assert dolly.lens_track is not None
    assert dolly.lens_track.evaluate(1) == 30.0
    assert dolly.lens_track.evaluate(72) == 55.0

    manager = TemplateManager()
    manager.discover_from_directory(Path("templates"))
    cfg = manager.configure_template("astronomy/black_hole_basic", {}, render_profile=RenderProfile.PREVIEW)
    base_spec = build_black_hole_scene_spec(cfg.scene_config, scene_id="bh-anim")
    anim_spec = attach_black_hole_animation(base_spec, duration_seconds=4.0, fps=24)

    assert anim_spec.render.frame_start == 1
    assert anim_spec.render.frame_end == 96
    assert len(anim_spec.animations) == 2
    assert anim_spec.camera_animation is not None

    # Validate unknown tracking object rejected by SceneSpec
    with pytest.raises(ValidationError):
        SceneSpec(
            scene_id="bad-cam-track",
            title="Bad Track",
            world=base_spec.world,
            materials=base_spec.materials,
            objects=base_spec.objects,
            lights=base_spec.lights,
            camera=base_spec.camera,
            camera_animation={"tracking_object_name": "MissingObj"},
        )

    # Confirm Blender worker script still parses cleanly after animation updates
    worker = Path("engines/blender/scripts/render_scene.py")
    ast.parse(worker.read_text(encoding="utf-8"), filename=str(worker))
