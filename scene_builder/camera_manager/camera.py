"""Declarative camera specification with look-at targeting."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from scene_builder.scene_spec import Vector3


class CameraSpec(BaseModel):
    """Camera position, look-at target, focal length, and clip distances."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(default="MainCamera", min_length=1, max_length=100)
    location: Vector3 = Field(default_factory=lambda: Vector3(x=0.0, y=-14.0, z=5.5))
    target: Vector3 = Field(default_factory=Vector3)
    lens_mm: float = Field(default=35.0, ge=8.0, le=300.0)
    clip_start: float = Field(default=0.1, gt=0.0)
    clip_end: float = Field(default=500.0, gt=1.0)
