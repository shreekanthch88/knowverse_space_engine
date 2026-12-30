"""Request and response schemas for Phase 2 Project & Scene Manager APIs."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.app.schemas.common import (
    AssetReference,
    RenderProfile,
    ScientificDisclosure,
    SubjectFamily,
)
from backend.app.schemas.project import (
    OutputMode,
    ProjectResolution,
    ProjectSchema,
    ProjectStatus,
)
from backend.app.schemas.scene import (
    SceneSchema,
    SceneTransition,
)


class ProjectCreateRequest(BaseModel):
    """Payload to create a new KNOWVERSE project."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    project_id: str = Field(
        ...,
        min_length=1,
        max_length=100,
        pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$",
    )
    name: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=4000)
    output_mode: OutputMode = Field(default=OutputMode.SCIENTIFIC_ANIMATION)
    subject_family: SubjectFamily
    topic: str = Field(..., min_length=1, max_length=200)
    render_profile: RenderProfile = Field(default=RenderProfile.PREVIEW)
    resolution: ProjectResolution = Field(default_factory=ProjectResolution)
    scenes: list[SceneSchema] = Field(default_factory=list)
    assets: list[AssetReference] = Field(default_factory=list)
    scientific_disclosure: ScientificDisclosure = Field(default_factory=ScientificDisclosure)
    tags: list[str] = Field(default_factory=list)


class ProjectUpdateRequest(BaseModel):
    """Partial update payload for project-level settings and metadata."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    output_mode: OutputMode | None = None
    subject_family: SubjectFamily | None = None
    topic: str | None = Field(default=None, min_length=1, max_length=200)
    status: ProjectStatus | None = None
    render_profile: RenderProfile | None = None
    resolution: ProjectResolution | None = None
    scientific_disclosure: ScientificDisclosure | None = None
    tags: list[str] | None = None
    change_note: str = Field(default="Updated project settings", min_length=1, max_length=300)


class SceneCreateRequest(BaseModel):
    """Payload to add a scene to an existing project."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    scene_id: str = Field(
        ...,
        min_length=1,
        max_length=100,
        pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$",
    )
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    order: int | None = Field(
        default=None,
        ge=0,
        description="Optional insertion index; defaults to appending at the end.",
    )
    template_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
        pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._/-]*$",
    )
    template_parameters: dict[str, Any] = Field(default_factory=dict)
    start_seconds: float | None = Field(default=None, ge=0.0, le=86400.0)
    duration_seconds: float = Field(..., gt=0.0, le=3600.0)
    fps: int | None = Field(default=None, ge=1, le=120)
    transition_in: SceneTransition = Field(default_factory=SceneTransition)
    transition_out: SceneTransition = Field(default_factory=SceneTransition)
    narration_text: str | None = Field(default=None, max_length=10000)
    labels: list[str] = Field(default_factory=list)
    asset_refs: list[AssetReference] = Field(default_factory=list)
    scientific_disclosure: ScientificDisclosure | None = None
    recompute_timeline: bool = Field(
        default=True,
        description="Automatically shift scene start times contiguously when inserting.",
    )


class SceneUpdateRequest(BaseModel):
    """Partial update payload for an existing scene's settings or timing."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    template_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
        pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._/-]*$",
    )
    template_parameters: dict[str, Any] | None = None
    start_seconds: float | None = Field(default=None, ge=0.0, le=86400.0)
    duration_seconds: float | None = Field(default=None, gt=0.0, le=3600.0)
    fps: int | None = Field(default=None, ge=1, le=120)
    transition_in: SceneTransition | None = None
    transition_out: SceneTransition | None = None
    narration_text: str | None = Field(default=None, max_length=10000)
    labels: list[str] | None = None
    asset_refs: list[AssetReference] | None = None
    scientific_disclosure: ScientificDisclosure | None = None
    recompute_timeline: bool = Field(
        default=True,
        description="Automatically reflow subsequent scene start times after duration edits.",
    )


class SceneReorderRequest(BaseModel):
    """Payload specifying the complete desired order of scene IDs."""

    model_config = ConfigDict(extra="forbid")

    scene_ids: list[str] = Field(..., min_length=1)
    recompute_timeline: bool = Field(default=True)

    @field_validator("scene_ids")
    @classmethod
    def reject_blank_ids(cls, values: list[str]) -> list[str]:
        cleaned = [item.strip() for item in values]
        if any(not item for item in cleaned):
            raise ValueError("scene_ids must not contain empty values")
        return cleaned


class ProjectRevisionInfo(BaseModel):
    """Metadata describing a saved project revision snapshot."""

    model_config = ConfigDict(extra="forbid")

    revision: int = Field(..., ge=1)
    schema_version: str
    saved_at: datetime
    reason: str


class ProjectSummary(BaseModel):
    """Lightweight project listing item."""

    model_config = ConfigDict(extra="forbid")

    project_id: str
    name: str
    output_mode: OutputMode
    subject_family: SubjectFamily
    topic: str
    status: ProjectStatus
    render_profile: RenderProfile
    schema_version: str
    revision: int = Field(..., ge=1)
    scene_count: int = Field(..., ge=0)
    asset_count: int = Field(..., ge=0)
    total_duration_seconds: float = Field(..., ge=0.0)
    updated_at: datetime


class ProjectResponse(BaseModel):
    """Full project payload paired with its current revision number."""

    model_config = ConfigDict(extra="forbid")

    revision: int = Field(..., ge=1)
    total_duration_seconds: float = Field(..., ge=0.0)
    aspect_ratio_label: str
    project: ProjectSchema


class ValidationIssue(BaseModel):
    """Diagnostic item emitted by project validation."""

    model_config = ConfigDict(extra="forbid")

    severity: Literal["error", "warning", "info"]
    code: str
    message: str
    target: str | None = None


class ProjectValidationReport(BaseModel):
    """Structured validation and readiness report for a project."""

    model_config = ConfigDict(extra="forbid")

    project_id: str
    revision: int = Field(..., ge=1)
    schema_version: str
    is_valid: bool
    scene_count: int = Field(..., ge=0)
    total_duration_seconds: float = Field(..., ge=0.0)
    issues: list[ValidationIssue] = Field(default_factory=list)
