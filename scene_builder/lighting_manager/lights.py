"""Declarative lighting, material, and world environment specs."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from scene_builder.scene_spec import ColorRGB, Vector3


class LightKind(StrEnum):
    """Supported Blender light types."""

    SUN = "SUN"
    POINT = "POINT"
    AREA = "AREA"
    SPOT = "SPOT"


class MaterialKind(StrEnum):
    """Supported procedural material shaders."""

    PRINCIPLED = "principled"
    EMISSION = "emission"
    WIREFRAME = "wireframe"


class LightSpec(BaseModel):
    """Declarative light source definition."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(..., min_length=1, max_length=100)
    kind: LightKind = Field(default=LightKind.POINT)
    location: Vector3 = Field(default_factory=Vector3)
    rotation_degrees: Vector3 = Field(default_factory=Vector3)
    color: ColorRGB = Field(default_factory=ColorRGB)
    energy: float = Field(default=100.0, ge=0.0)
    size: float = Field(default=1.0, gt=0.0)


class MaterialSpec(BaseModel):
    """Declarative procedural material definition."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(..., min_length=1, max_length=100)
    kind: MaterialKind = Field(default=MaterialKind.PRINCIPLED)
    base_color: ColorRGB = Field(default_factory=ColorRGB)
    emission_color: ColorRGB = Field(default_factory=lambda: ColorRGB(r=0.0, g=0.0, b=0.0))
    emission_strength: float = Field(default=0.0, ge=0.0)
    roughness: float = Field(default=0.5, ge=0.0, le=1.0)
    metallic: float = Field(default=0.0, ge=0.0, le=1.0)
    alpha: float = Field(default=1.0, ge=0.0, le=1.0)


class WorldSpec(BaseModel):
    """Background world shading settings."""

    model_config = ConfigDict(extra="forbid")

    background_color: ColorRGB = Field(default_factory=lambda: ColorRGB(r=0.01, g=0.012, b=0.02))
    strength: float = Field(default=1.0, ge=0.0, le=10.0)
