"""Pydantic schemas for the Scientific Template Framework (Phase 3)."""

from __future__ import annotations

import math
import re
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.app.schemas.common import (
    RenderProfile,
    ScientificDisclosure,
    SubjectFamily,
)
from backend.app.schemas.project import OutputMode

_HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
_PARAM_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_TEMPLATE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*/[a-z0-9][a-z0-9._-]*$")
_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


class ParameterType(StrEnum):
    """Supported template input parameter data types."""

    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    STRING = "string"
    ENUM = "enum"
    COLOR_HEX = "color_hex"


def validate_parameter_value(spec: TemplateParameterSpec, value: Any) -> Any:
    """Validate and normalize a single parameter value against its spec."""
    p_type = spec.param_type

    if p_type == ParameterType.BOOLEAN:
        if not isinstance(value, bool):
            raise ValueError(f"parameter '{spec.name}' must be a boolean")
        return value

    if p_type == ParameterType.INTEGER:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"parameter '{spec.name}' must be an integer")
        if spec.min_value is not None and value < spec.min_value:
            raise ValueError(
                f"parameter '{spec.name}' must be >= {spec.min_value} (got {value})"
            )
        if spec.max_value is not None and value > spec.max_value:
            raise ValueError(
                f"parameter '{spec.name}' must be <= {spec.max_value} (got {value})"
            )
        return value

    if p_type == ParameterType.FLOAT:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"parameter '{spec.name}' must be a finite number")
        num = float(value)
        if not math.isfinite(num):
            raise ValueError(f"parameter '{spec.name}' must be finite (not NaN or Inf)")
        if spec.min_value is not None and num < spec.min_value:
            raise ValueError(
                f"parameter '{spec.name}' must be >= {spec.min_value} (got {num})"
            )
        if spec.max_value is not None and num > spec.max_value:
            raise ValueError(
                f"parameter '{spec.name}' must be <= {spec.max_value} (got {num})"
            )
        return num

    if p_type == ParameterType.STRING:
        if not isinstance(value, str):
            raise ValueError(f"parameter '{spec.name}' must be a string")
        cleaned = value.strip()
        if spec.min_length is not None and len(cleaned) < spec.min_length:
            raise ValueError(
                f"parameter '{spec.name}' length must be >= {spec.min_length}"
            )
        if spec.max_length is not None and len(cleaned) > spec.max_length:
            raise ValueError(
                f"parameter '{spec.name}' length must be <= {spec.max_length}"
            )
        return cleaned

    if p_type == ParameterType.ENUM:
        if not isinstance(value, str) or value not in spec.choices:
            raise ValueError(
                f"parameter '{spec.name}' must be one of {spec.choices} (got {value!r})"
            )
        return value

    if p_type == ParameterType.COLOR_HEX:
        if not isinstance(value, str) or not _HEX_COLOR_RE.match(value):
            raise ValueError(
                f"parameter '{spec.name}' must be a 6-digit hex color like '#FF9A3C'"
            )
        return value.upper()

    raise ValueError(f"unsupported parameter type: {p_type}")


class TemplateParameterSpec(BaseModel):
    """Declarative schema describing a single configurable template parameter."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(..., min_length=1, max_length=64)
    label: str = Field(..., min_length=1, max_length=120)
    description: str = Field(default="", max_length=500)
    param_type: ParameterType
    unit: str | None = Field(default=None, max_length=64)
    required: bool = Field(default=False)
    default: Any = None
    min_value: float | None = None
    max_value: float | None = None
    min_length: int | None = Field(default=None, ge=0)
    max_length: int | None = Field(default=None, ge=1)
    choices: list[str] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if not _PARAM_NAME_RE.match(value):
            raise ValueError(
                "parameter name must be snake_case starting with a lowercase letter"
            )
        return value

    @model_validator(mode="after")
    def validate_spec_consistency(self) -> TemplateParameterSpec:
        if self.min_value is not None and self.max_value is not None:
            if self.min_value > self.max_value:
                raise ValueError(
                    f"parameter '{self.name}' min_value cannot exceed max_value"
                )
        if self.min_length is not None and self.max_length is not None:
            if self.min_length > self.max_length:
                raise ValueError(
                    f"parameter '{self.name}' min_length cannot exceed max_length"
                )
        if self.param_type == ParameterType.ENUM and not self.choices:
            raise ValueError(f"enum parameter '{self.name}' must define non-empty choices")
        if self.default is not None:
            self.default = validate_parameter_value(self, self.default)
        elif not self.required:
            raise ValueError(
                f"optional parameter '{self.name}' must provide a non-null default"
            )
        return self


class TemplateLicenseInfo(BaseModel):
    """Attribution and licensing metadata for a scientific template."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    author: str = Field(..., min_length=1, max_length=200)
    source: str = Field(..., min_length=1, max_length=500)
    license_name: str = Field(..., min_length=1, max_length=120)
    attribution: str = Field(default="", max_length=500)
    commercial_use_allowed: bool = Field(default=False)
    modification_allowed: bool = Field(default=False)
    notes: str = Field(default="", max_length=1000)


class TemplateManifest(BaseModel):
    """Versioned manifest describing a reusable scientific template."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    template_id: str = Field(..., min_length=3, max_length=150)
    version: str = Field(..., min_length=5, max_length=32)
    name: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1, max_length=2000)
    subject_family: SubjectFamily
    supported_output_modes: list[OutputMode] = Field(
        default_factory=lambda: [
            OutputMode.SCIENTIFIC_ANIMATION,
            OutputMode.CINEMATIC_EDUCATIONAL_VIDEO,
        ],
        min_length=1,
    )
    supported_render_profiles: list[RenderProfile] = Field(
        default_factory=lambda: [
            RenderProfile.PREVIEW,
            RenderProfile.STANDARD,
            RenderProfile.HIGH_QUALITY,
        ],
        min_length=1,
    )
    parameters: list[TemplateParameterSpec] = Field(default_factory=list)
    scientific_disclosure: ScientificDisclosure
    license_info: TemplateLicenseInfo
    recommended_duration_seconds: float = Field(default=15.0, gt=0.0, le=3600.0)
    recommended_fps: int = Field(default=30, ge=1, le=120)
    labels: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    entrypoint: str | None = Field(default=None, max_length=300)

    @field_validator("template_id")
    @classmethod
    def validate_template_id(cls, value: str) -> str:
        if not _TEMPLATE_ID_RE.match(value):
            raise ValueError(
                "template_id must follow '<family>/<slug>' lowercase format"
            )
        return value

    @field_validator("version")
    @classmethod
    def validate_version(cls, value: str) -> str:
        if not _SEMVER_RE.match(value):
            raise ValueError("version must follow semantic version format X.Y.Z")
        return value

    @model_validator(mode="after")
    def validate_manifest_consistency(self) -> TemplateManifest:
        param_names = [param.name for param in self.parameters]
        if len(param_names) != len(set(param_names)):
            raise ValueError("template parameter names must be unique")
        family_prefix = self.template_id.split("/", 1)[0]
        if family_prefix != self.subject_family.value:
            raise ValueError(
                f"template_id prefix '{family_prefix}' must match subject_family '{self.subject_family.value}'"
            )
        return self


class TemplateSummary(BaseModel):
    """Lightweight discovery entry for listing available templates."""

    model_config = ConfigDict(extra="forbid")

    template_id: str
    version: str
    name: str
    description: str
    subject_family: SubjectFamily
    representation_level: str
    parameter_count: int = Field(..., ge=0)
    recommended_duration_seconds: float
    tags: list[str] = Field(default_factory=list)


class TemplateConfigureRequest(BaseModel):
    """API request payload to validate and configure a template instance."""

    model_config = ConfigDict(extra="forbid")

    version: str | None = Field(default=None, pattern=r"^\d+\.\d+\.\d+$")
    render_profile: RenderProfile = Field(default=RenderProfile.PREVIEW)
    parameters: dict[str, Any] = Field(default_factory=dict)


class TemplateConfigurationResult(BaseModel):
    """Validated, reproducible output of configuring a scientific template."""

    model_config = ConfigDict(extra="forbid")

    template_id: str
    version: str
    subject_family: SubjectFamily
    render_profile: RenderProfile
    validated_parameters: dict[str, Any]
    scientific_disclosure: ScientificDisclosure
    scene_config: dict[str, Any]
