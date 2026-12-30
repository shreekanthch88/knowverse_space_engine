"""Declarative 3D primitive geometry definitions."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from scene_builder.scene_spec import Transform3D


class ObjectKind(StrEnum):
    """Supported procedural primitive types for Phase 4."""

    UV_SPHERE = "uv_sphere"
    TORUS = "torus"
    ANNULUS_DISK = "annulus_disk"
    PLANE = "plane"
    GRAVITY_GRID = "gravity_grid"
    ORBIT_RING = "orbit_ring"


class SceneObjectSpec(BaseModel):
    """Declarative geometry node referencing a named material."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(..., min_length=1, max_length=100)
    kind: ObjectKind
    transform: Transform3D = Field(default_factory=Transform3D)
    material_name: str | None = Field(default=None, min_length=1, max_length=100)
    geometry_params: dict[str, Any] = Field(default_factory=dict)
    shade_smooth: bool = Field(default=True)
    visible: bool = Field(default=True)
