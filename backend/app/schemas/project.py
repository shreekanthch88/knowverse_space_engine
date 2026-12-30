"""Pydantic schemas for top-level KNOWVERSE SCIENCE ENGINE projects."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.app.schemas.common import (
    AssetReference,
    RenderProfile,
    ScientificDisclosure,
    SubjectFamily,
    utc_now,
)
from backend.app.schemas.scene import SceneSchema


class OutputMode(StrEnum):
    """Primary product output modes (blueprint Section 2)."""

    SCIENTIFIC_ANIMATION = "scientific_animation"
    CINEMATIC_EDUCATIONAL_VIDEO = "cinematic_educational_video"


class ProjectStatus(StrEnum):
    """Lifecycle status for a project definition."""

    DRAFT = "draft"
    READY = "ready"
    RENDERING = "rendering"
    COMPLETED = "completed"
    FAILED = "failed"
    ARCHIVED = "archived"


class ProjectResolution(BaseModel):
    """Output frame dimensions and frame rate."""

    model_config = ConfigDict(extra="forbid")

    width: int = Field(default=1080, ge=160, le=7680)
    height: int = Field(default=1920, ge=160, le=7680)
    fps: int = Field(default=30, ge=1, le=120)

    @property
    def aspect_ratio_label(self) -> str:
        """Return simplified integer ratio label (e.g. '9:16' or '16:9')."""
        from math import gcd

        divisor = gcd(self.width, self.height)
        return f"{self.width // divisor}:{self.height // divisor}"


class ProjectSchema(BaseModel):
    """Versioned JSON schema representing a scientific animation or video project."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_version: str = Field(
        default="1.0.0",
        pattern=r"^\d+\.\d+\.\d+$",
        description="Semantic version of the project configuration schema.",
    )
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
    status: ProjectStatus = Field(default=ProjectStatus.DRAFT)
    render_profile: RenderProfile = Field(default=RenderProfile.PREVIEW)
    resolution: ProjectResolution = Field(default_factory=ProjectResolution)
    scenes: list[SceneSchema] = Field(default_factory=list)
    assets: list[AssetReference] = Field(default_factory=list)
    scientific_disclosure: ScientificDisclosure = Field(default_factory=ScientificDisclosure)
    tags: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    @field_validator("tags")
    @classmethod
    def reject_blank_tags(cls, values: list[str]) -> list[str]:
        cleaned = [item.strip() for item in values]
        if any(not item for item in cleaned):
            raise ValueError("tags must not be empty or whitespace-only")
        return cleaned

    @model_validator(mode="after")
    def validate_project_consistency(self) -> ProjectSchema:
        if self.updated_at < self.created_at:
            raise ValueError("updated_at must not be earlier than created_at")

        # Validate unique scene IDs
        scene_ids = [scene.scene_id for scene in self.scenes]
        if len(scene_ids) != len(set(scene_ids)):
            raise ValueError("scene_id values must be unique within a project")

        # Validate unique contiguous scene order indices (0..n-1)
        if self.scenes:
            orders = sorted(scene.order for scene in self.scenes)
            expected_orders = list(range(len(self.scenes)))
            if orders != expected_orders:
                raise ValueError(
                    f"scene order values must be unique and contiguous from 0 to {len(self.scenes) - 1}"
                )

            # Ensure scene timings do not overlap when sorted by order
            ordered_scenes = sorted(self.scenes, key=lambda s: s.order)
            for prev_scene, curr_scene in zip(ordered_scenes, ordered_scenes[1:]):
                if curr_scene.timing.start_seconds < prev_scene.timing.end_seconds:
                    raise ValueError(
                        f"scene '{curr_scene.scene_id}' starts at {curr_scene.timing.start_seconds}s "
                        f"before scene '{prev_scene.scene_id}' ends at {prev_scene.timing.end_seconds}s"
                    )

        # Validate unique asset IDs at project level
        asset_ids = [asset.asset_id for asset in self.assets]
        if len(asset_ids) != len(set(asset_ids)):
            raise ValueError("asset_id values must be unique within project assets")

        return self

    @property
    def total_duration_seconds(self) -> float:
        """Total project duration derived from the latest scene end timestamp."""
        if not self.scenes:
            return 0.0
        return max(scene.timing.end_seconds for scene in self.scenes)
