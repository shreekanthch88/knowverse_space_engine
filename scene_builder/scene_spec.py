"""Core declarative 3D SceneSpec, transforms, and render output configuration."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.schemas.common import RenderProfile


class RenderEngineName(StrEnum):
    """Supported Blender render engines."""

    EEVEE = "eevee"
    CYCLES = "cycles"
    WORKBENCH = "workbench"


class Vector3(BaseModel):
    """Three-component floating-point coordinate or dimension vector."""

    model_config = ConfigDict(extra="forbid")

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    def as_tuple(self) -> tuple[float, float, float]:
        return (self.x, self.y, self.z)


class ColorRGB(BaseModel):
    """Linear RGB color with each channel constrained to [0.0, 1.0]."""

    model_config = ConfigDict(extra="forbid")

    r: float = Field(default=1.0, ge=0.0, le=1.0)
    g: float = Field(default=1.0, ge=0.0, le=1.0)
    b: float = Field(default=1.0, ge=0.0, le=1.0)

    def as_tuple(self) -> tuple[float, float, float]:
        return (self.r, self.g, self.b)

    @classmethod
    def from_hex(cls, hex_color: str) -> ColorRGB:
        """Convert '#RRGGBB' hex notation into normalized RGB channels."""
        cleaned = hex_color.strip().lstrip("#")
        if len(cleaned) != 6:
            raise ValueError(f"Expected 6-digit hex color, got '{hex_color}'")
        return cls(
            r=round(int(cleaned[0:2], 16) / 255.0, 4),
            g=round(int(cleaned[2:4], 16) / 255.0, 4),
            b=round(int(cleaned[4:6], 16) / 255.0, 4),
        )


class Transform3D(BaseModel):
    """Position, Euler rotation (degrees), and non-zero scale for a 3D node."""

    model_config = ConfigDict(extra="forbid")

    location: Vector3 = Field(default_factory=Vector3)
    rotation_degrees: Vector3 = Field(default_factory=Vector3)
    scale: Vector3 = Field(default_factory=lambda: Vector3(x=1.0, y=1.0, z=1.0))

    @model_validator(mode="after")
    def validate_scale(self) -> Transform3D:
        if self.scale.x <= 0.0 or self.scale.y <= 0.0 or self.scale.z <= 0.0:
            raise ValueError("scale components must be strictly positive")
        return self


class RenderOutputConfig(BaseModel):
    """Hardware-aware render output settings passed to the Blender engine."""

    model_config = ConfigDict(extra="forbid")

    width: int = Field(default=540, ge=64, le=7680)
    height: int = Field(default=960, ge=64, le=7680)
    fps: int = Field(default=24, ge=1, le=120)
    frame_start: int = Field(default=1, ge=1)
    frame_end: int = Field(default=1, ge=1)
    samples: int = Field(default=16, ge=1, le=4096)
    engine: RenderEngineName = Field(default=RenderEngineName.EEVEE)
    output_format: str = Field(default="PNG", pattern=r"^(PNG|JPEG)$")
    transparent_background: bool = Field(default=False)
    render_profile: RenderProfile = Field(default=RenderProfile.PREVIEW)
    device: str = Field(default="CPU", pattern=r"^(CPU|GPU)$")

    @model_validator(mode="after")
    def validate_frames(self) -> RenderOutputConfig:
        if self.frame_end < self.frame_start:
            raise ValueError("frame_end must be >= frame_start")
        return self


class SceneSpec(BaseModel):
    """Complete, validated, engine-agnostic 3D scene blueprint for rendering."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    spec_version: str = Field(default="1.0.0", pattern=r"^\d+\.\d+\.\d+$")
    scene_id: str = Field(..., min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$")
    title: str = Field(..., min_length=1, max_length=200)
    world: dict[str, Any]
    materials: list[dict[str, Any]] = Field(default_factory=list)
    objects: list[dict[str, Any]] = Field(default_factory=list)
    lights: list[dict[str, Any]] = Field(default_factory=list)
    camera: dict[str, Any]
    animations: list[dict[str, Any]] = Field(default_factory=list)
    camera_animation: dict[str, Any] | None = Field(default=None)
    render: RenderOutputConfig = Field(default_factory=RenderOutputConfig)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_references(self) -> SceneSpec:
        mat_names = [m.get("name") for m in self.materials]
        if len(mat_names) != len(set(mat_names)):
            raise ValueError("material names must be unique")

        obj_names = [o.get("name") for o in self.objects]
        if len(obj_names) != len(set(obj_names)):
            raise ValueError("object names must be unique")

        light_names = [l.get("name") for l in self.lights]
        if len(light_names) != len(set(light_names)):
            raise ValueError("light names must be unique")

        valid_materials = set(mat_names)
        valid_objects = set(obj_names)
        for obj in self.objects:
            mat_ref = obj.get("material_name")
            if mat_ref is not None and mat_ref not in valid_materials:
                raise ValueError(
                    f"object '{obj.get('name')}' references unknown material '{mat_ref}'"
                )
        for anim in self.animations:
            target_obj = anim.get("object_name")
            if target_obj is not None and target_obj not in valid_objects:
                raise ValueError(
                    f"animation references unknown object '{target_obj}'"
                )
        if self.camera_animation is not None:
            tracked = self.camera_animation.get("tracking_object_name")
            if tracked is not None and tracked not in valid_objects:
                raise ValueError(
                    f"camera_animation references unknown tracking object '{tracked}'"
                )
        return self
