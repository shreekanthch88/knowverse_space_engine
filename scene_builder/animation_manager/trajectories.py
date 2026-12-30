"""Parametric 3D trajectory generators for objects and cameras."""

from __future__ import annotations

import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from scene_builder.animation_manager.easing import EasingType, apply_easing
from scene_builder.scene_spec import Vector3


class LinearTrajectory(BaseModel):
    """Straight-line path between two 3D points."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["linear"] = "linear"
    start: Vector3
    end: Vector3
    easing: EasingType = Field(default=EasingType.EASE_IN_OUT_SINE)

    def sample(self, t: float) -> tuple[float, float, float]:
        u = apply_easing(t, self.easing)
        return (
            round(self.start.x + (self.end.x - self.start.x) * u, 6),
            round(self.start.y + (self.end.y - self.start.y) * u, 6),
            round(self.start.z + (self.end.z - self.start.z) * u, 6),
        )


class CircularOrbitTrajectory(BaseModel):
    """Deterministic circular orbit path in a tilted XY plane around a center point."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["circular_orbit"] = "circular_orbit"
    center: Vector3 = Field(default_factory=Vector3)
    radius: float = Field(..., gt=0.0)
    start_angle_degrees: float = Field(default=0.0)
    end_angle_degrees: float = Field(default=360.0)
    height_offset: float = Field(default=0.0)
    inclination_degrees: float = Field(default=0.0, ge=-90.0, le=90.0)
    easing: EasingType = Field(default=EasingType.LINEAR)

    def sample(self, t: float) -> tuple[float, float, float]:
        u = apply_easing(t, self.easing)
        angle = math.radians(
            self.start_angle_degrees + (self.end_angle_degrees - self.start_angle_degrees) * u
        )
        inc = math.radians(self.inclination_degrees)
        x = self.center.x + self.radius * math.cos(angle)
        y_flat = self.radius * math.sin(angle)
        y = self.center.y + y_flat * math.cos(inc)
        z = self.center.z + self.height_offset + y_flat * math.sin(inc)
        return (round(x, 6), round(y, 6), round(z, 6))


class EllipticalOrbitTrajectory(BaseModel):
    """Deterministic elliptical orbit path around a center point."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["elliptical_orbit"] = "elliptical_orbit"
    center: Vector3 = Field(default_factory=Vector3)
    semi_major: float = Field(..., gt=0.0)
    semi_minor: float = Field(..., gt=0.0)
    start_angle_degrees: float = Field(default=0.0)
    end_angle_degrees: float = Field(default=360.0)
    easing: EasingType = Field(default=EasingType.LINEAR)

    def sample(self, t: float) -> tuple[float, float, float]:
        u = apply_easing(t, self.easing)
        angle = math.radians(
            self.start_angle_degrees + (self.end_angle_degrees - self.start_angle_degrees) * u
        )
        x = self.center.x + self.semi_major * math.cos(angle)
        y = self.center.y + self.semi_minor * math.sin(angle)
        z = self.center.z
        return (round(x, 6), round(y, 6), round(z, 6))


class CubicBezierTrajectory(BaseModel):
    """Smooth cubic Bezier curve defined by 4 control points."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["cubic_bezier"] = "cubic_bezier"
    p0: Vector3
    p1: Vector3
    p2: Vector3
    p3: Vector3
    easing: EasingType = Field(default=EasingType.EASE_IN_OUT_CUBIC)

    def sample(self, t: float) -> tuple[float, float, float]:
        u = apply_easing(t, self.easing)
        inv = 1.0 - u
        b0 = inv ** 3
        b1 = 3.0 * (inv ** 2) * u
        b2 = 3.0 * inv * (u ** 2)
        b3 = u ** 3
        x = b0 * self.p0.x + b1 * self.p1.x + b2 * self.p2.x + b3 * self.p3.x
        y = b0 * self.p0.y + b1 * self.p1.y + b2 * self.p2.y + b3 * self.p3.y
        z = b0 * self.p0.z + b1 * self.p1.z + b2 * self.p2.z + b3 * self.p3.z
        return (round(x, 6), round(y, 6), round(z, 6))


TrajectorySpec = (
    LinearTrajectory
    | CircularOrbitTrajectory
    | EllipticalOrbitTrajectory
    | CubicBezierTrajectory
)
