"""Deterministic keyframe, easing, and trajectory animation controller."""

from scene_builder.animation_manager.controller import (
    AnimationController,
    ScenePlaybackTiming,
)
from scene_builder.animation_manager.easing import EasingType, apply_easing
from scene_builder.animation_manager.keyframes import (
    AnimationProperty,
    AnimationTrack,
    Keyframe,
    ObjectAnimationSpec,
)
from scene_builder.animation_manager.trajectories import (
    CircularOrbitTrajectory,
    CubicBezierTrajectory,
    EllipticalOrbitTrajectory,
    LinearTrajectory,
    TrajectorySpec,
)

__all__ = [
    "AnimationController",
    "AnimationProperty",
    "AnimationTrack",
    "CircularOrbitTrajectory",
    "CubicBezierTrajectory",
    "EasingType",
    "EllipticalOrbitTrajectory",
    "Keyframe",
    "LinearTrajectory",
    "ObjectAnimationSpec",
    "ScenePlaybackTiming",
    "TrajectorySpec",
    "apply_easing",
]
