"""Camera path controller: orbit, dolly/zoom, pan/rotation, and look-at tracking."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from scene_builder.animation_manager.controller import (
    AnimationController,
    ScenePlaybackTiming,
)
from scene_builder.animation_manager.easing import EasingType
from scene_builder.animation_manager.keyframes import (
    AnimationProperty,
    AnimationTrack,
    Keyframe,
    ObjectAnimationSpec,
)
from scene_builder.animation_manager.trajectories import (
    CircularOrbitTrajectory,
    LinearTrajectory,
    TrajectorySpec,
)
from scene_builder.scene_spec import Vector3


class CameraAnimationSpec(BaseModel):
    """Animated camera specification with optional look-at target tracking and lens zoom."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    camera_name: str = Field(default="MainCamera", min_length=1, max_length=100)
    location_track: AnimationTrack
    target_track: AnimationTrack | None = None
    lens_track: AnimationTrack | None = None
    tracking_object_name: str | None = Field(
        default=None,
        description="Optional object name to track continuously during playback.",
    )

    def to_object_animation(self) -> ObjectAnimationSpec:
        tracks = [self.location_track]
        if self.target_track is not None:
            tracks.append(self.target_track)
        if self.lens_track is not None:
            tracks.append(self.lens_track)
        return ObjectAnimationSpec(object_name=self.camera_name, tracks=tracks)


class CameraController:
    """High-level builders for common cinematic scientific camera movements."""

    def __init__(self, timing: ScenePlaybackTiming) -> None:
        self.timing = timing
        self.anim = AnimationController(timing)

    def orbit_reveal(
        self,
        *,
        camera_name: str = "MainCamera",
        target: Vector3 = Vector3(),
        radius: float = 14.5,
        height_offset: float = 5.2,
        start_angle_degrees: float = -90.0,
        end_angle_degrees: float = -20.0,
        lens_start_mm: float = 34.0,
        lens_end_mm: float = 42.0,
        easing: EasingType = EasingType.EASE_IN_OUT_SINE,
        sample_step: int = 2,
    ) -> CameraAnimationSpec:
        trajectory = CircularOrbitTrajectory(
            center=target,
            radius=radius,
            height_offset=height_offset,
            start_angle_degrees=start_angle_degrees,
            end_angle_degrees=end_angle_degrees,
            easing=easing,
        )
        return self.from_trajectory(
            trajectory,
            camera_name=camera_name,
            target=target,
            lens_start_mm=lens_start_mm,
            lens_end_mm=lens_end_mm,
            easing=easing,
            sample_step=sample_step,
        )

    def dolly_zoom(
        self,
        *,
        camera_name: str = "MainCamera",
        start_location: Vector3,
        end_location: Vector3,
        target: Vector3 = Vector3(),
        lens_start_mm: float = 32.0,
        lens_end_mm: float = 50.0,
        easing: EasingType = EasingType.EASE_IN_OUT_CUBIC,
    ) -> CameraAnimationSpec:
        trajectory = LinearTrajectory(
            start=start_location,
            end=end_location,
            easing=easing,
        )
        return self.from_trajectory(
            trajectory,
            camera_name=camera_name,
            target=target,
            lens_start_mm=lens_start_mm,
            lens_end_mm=lens_end_mm,
            easing=easing,
            sample_step=max(1, self.timing.frame_count // 12),
        )

    def from_trajectory(
        self,
        trajectory: TrajectorySpec,
        *,
        camera_name: str = "MainCamera",
        target: Vector3 = Vector3(),
        tracking_object_name: str | None = None,
        lens_start_mm: float = 35.0,
        lens_end_mm: float | None = None,
        easing: EasingType = EasingType.EASE_IN_OUT_SINE,
        sample_step: int = 2,
    ) -> CameraAnimationSpec:
        loc_track = self.anim.track_from_trajectory(trajectory, sample_step=sample_step)
        target_track = AnimationTrack(
            property=AnimationProperty.TARGET,
            keyframes=[
                Keyframe(frame=self.timing.frame_start, value=target.as_tuple(), easing=EasingType.LINEAR),
                Keyframe(frame=self.timing.frame_end, value=target.as_tuple(), easing=EasingType.LINEAR),
            ],
        )
        final_lens = lens_start_mm if lens_end_mm is None else lens_end_mm
        lens_track = AnimationTrack(
            property=AnimationProperty.LENS_MM,
            keyframes=[
                Keyframe(frame=self.timing.frame_start, value=lens_start_mm, easing=easing),
                Keyframe(frame=self.timing.frame_end, value=final_lens, easing=easing),
            ],
        )
        return CameraAnimationSpec(
            camera_name=camera_name,
            location_track=loc_track,
            target_track=target_track,
            lens_track=lens_track,
            tracking_object_name=tracking_object_name,
        )
