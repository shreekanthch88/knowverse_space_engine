"""AnimationController coordinating scene timing, trajectories, and deterministic playback."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

from scene_builder.animation_manager.easing import EasingType
from scene_builder.animation_manager.keyframes import (
    AnimationProperty,
    AnimationTrack,
    Keyframe,
    ObjectAnimationSpec,
)
from scene_builder.animation_manager.trajectories import TrajectorySpec


class ScenePlaybackTiming(BaseModel):
    """Frame-accurate scene timing configuration."""

    model_config = ConfigDict(extra="forbid")

    fps: int = Field(default=24, ge=1, le=120)
    duration_seconds: float = Field(..., gt=0.0, le=3600.0)
    frame_start: int = Field(default=1, ge=1)

    @property
    def frame_count(self) -> int:
        return max(1, round(self.duration_seconds * self.fps))

    @property
    def frame_end(self) -> int:
        return self.frame_start + self.frame_count - 1

    def frame_to_seconds(self, frame: int) -> float:
        return round((frame - self.frame_start) / self.fps, 6)

    @model_validator(mode="after")
    def validate_timing(self) -> ScenePlaybackTiming:
        if self.frame_count < 1:
            raise ValueError("scene must contain at least 1 frame")
        return self


class AnimationController:
    """Builds and deterministically samples keyframe tracks and trajectories."""

    def __init__(self, timing: ScenePlaybackTiming) -> None:
        self.timing = timing

    def track_from_trajectory(
        self,
        trajectory: TrajectorySpec,
        *,
        frame_start: int | None = None,
        frame_end: int | None = None,
        sample_step: int = 1,
    ) -> AnimationTrack:
        """Convert a parametric 3D trajectory into deterministic location keyframes."""
        start = self.timing.frame_start if frame_start is None else frame_start
        end = self.timing.frame_end if frame_end is None else frame_end
        if start < self.timing.frame_start or end > self.timing.frame_end or end < start:
            raise ValueError(
                f"trajectory frame range [{start}, {end}] outside scene range "
                f"[{self.timing.frame_start}, {self.timing.frame_end}]"
            )
        if sample_step < 1:
            raise ValueError("sample_step must be >= 1")

        frames = list(range(start, end, sample_step))
        if not frames or frames[-1] != end:
            frames.append(end)

        span = max(1, end - start)
        keyframes = [
            Keyframe(
                frame=frame,
                value=trajectory.sample(0.0 if end == start else (frame - start) / span),
                easing=EasingType.LINEAR,
            )
            for frame in frames
        ]
        return AnimationTrack(property=AnimationProperty.LOCATION, keyframes=keyframes)

    def spin_track(
        self,
        *,
        axis: str = "z",
        start_degrees: float = 0.0,
        end_degrees: float = 360.0,
        easing: EasingType = EasingType.LINEAR,
    ) -> AnimationTrack:
        """Create a deterministic single-axis Euler rotation track."""
        idx_map = {"x": 0, "y": 1, "z": 2}
        if axis not in idx_map:
            raise ValueError(f"axis must be one of ('x', 'y', 'z'), got {axis!r}")
        start_vec = [0.0, 0.0, 0.0]
        end_vec = [0.0, 0.0, 0.0]
        start_vec[idx_map[axis]] = start_degrees
        end_vec[idx_map[axis]] = end_degrees
        return AnimationTrack(
            property=AnimationProperty.ROTATION_DEGREES,
            keyframes=[
                Keyframe(frame=self.timing.frame_start, value=tuple(start_vec), easing=easing),  # type: ignore[arg-type]
                Keyframe(frame=self.timing.frame_end, value=tuple(end_vec), easing=easing),  # type: ignore[arg-type]
            ],
        )

    def validate_bounds(self, animations: list[ObjectAnimationSpec]) -> None:
        """Ensure every keyframe lies within the controller's scene frame range."""
        for obj_anim in animations:
            for track in obj_anim.tracks:
                for kf in track.keyframes:
                    if kf.frame < self.timing.frame_start or kf.frame > self.timing.frame_end:
                        raise ValueError(
                            f"keyframe frame {kf.frame} on '{obj_anim.object_name}.{track.property.value}' "
                            f"is outside scene range [{self.timing.frame_start}, {self.timing.frame_end}]"
                        )

    def sample_playback(
        self,
        animations: list[ObjectAnimationSpec],
    ) -> list[dict[str, object]]:
        """Produce deterministic frame-by-frame playback table for verification/preview."""
        self.validate_bounds(animations)
        timeline: list[dict[str, object]] = []
        for frame in range(self.timing.frame_start, self.timing.frame_end + 1):
            objects_state: dict[str, dict[str, object]] = {}
            for obj_anim in animations:
                props: dict[str, object] = {}
                for track in obj_anim.tracks:
                    props[track.property.value] = track.evaluate(frame)
                objects_state[obj_anim.object_name] = props
            timeline.append(
                {
                    "frame": frame,
                    "time_seconds": self.timing.frame_to_seconds(frame),
                    "objects": objects_state,
                }
            )
        return timeline
