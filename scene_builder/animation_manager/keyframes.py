"""Keyframe models, animation tracks, and deterministic interpolation."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator

from scene_builder.animation_manager.easing import EasingType, apply_easing


class AnimationProperty(StrEnum):
    """Animatable transform or optical properties."""

    LOCATION = "location"
    ROTATION_DEGREES = "rotation_degrees"
    SCALE = "scale"
    LENS_MM = "lens_mm"
    TARGET = "target"


class Keyframe(BaseModel):
    """A timed keyframe storing a scalar (float) or 3D vector value."""

    model_config = ConfigDict(extra="forbid")

    frame: int = Field(..., ge=1)
    value: tuple[float, float, float] | float
    easing: EasingType = Field(default=EasingType.EASE_IN_OUT_SINE)


class AnimationTrack(BaseModel):
    """Ordered sequence of keyframes for a single target property."""

    model_config = ConfigDict(extra="forbid")

    property: AnimationProperty
    keyframes: list[Keyframe] = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_keyframes(self) -> AnimationTrack:
        frames = [kf.frame for kf in self.keyframes]
        if len(frames) != len(set(frames)):
            raise ValueError(f"duplicate keyframe frame indices in track '{self.property.value}'")
        if frames != sorted(frames):
            raise ValueError(f"keyframes in track '{self.property.value}' must be sorted ascending by frame")

        expect_scalar = self.property == AnimationProperty.LENS_MM
        for kf in self.keyframes:
            is_scalar = isinstance(kf.value, (int, float)) and not isinstance(kf.value, bool)
            if expect_scalar and not is_scalar:
                raise ValueError(f"property '{self.property.value}' requires scalar float keyframe values")
            if not expect_scalar and (is_scalar or len(kf.value) != 3):
                raise ValueError(f"property '{self.property.value}' requires 3-tuple vector keyframe values")
        return self

    def evaluate(self, frame: float) -> tuple[float, float, float] | float:
        """Deterministically evaluate the track at any frame index."""
        kfs = self.keyframes
        if frame <= kfs[0].frame:
            return kfs[0].value
        if frame >= kfs[-1].frame:
            return kfs[-1].value

        for prev_kf, next_kf in zip(kfs, kfs[1:]):
            if prev_kf.frame <= frame <= next_kf.frame:
                span = next_kf.frame - prev_kf.frame
                raw_t = 0.0 if span == 0 else (frame - prev_kf.frame) / span
                eased_t = apply_easing(raw_t, prev_kf.easing)

                if isinstance(prev_kf.value, tuple) and isinstance(next_kf.value, tuple):
                    return tuple(
                        round(p + (n - p) * eased_t, 6)
                        for p, n in zip(prev_kf.value, next_kf.value)
                    )  # type: ignore[return-value]
                p_val = float(prev_kf.value)
                n_val = float(next_kf.value)
                return round(p_val + (n_val - p_val) * eased_t, 6)

        return kfs[-1].value


class ObjectAnimationSpec(BaseModel):
    """Collection of animation tracks bound to a named 3D object."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    object_name: str = Field(..., min_length=1, max_length=100)
    tracks: list[AnimationTrack] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_unique_properties(self) -> ObjectAnimationSpec:
        props = [track.property for track in self.tracks]
        if len(props) != len(set(props)):
            raise ValueError(f"duplicate animation tracks for object '{self.object_name}'")
        return self
