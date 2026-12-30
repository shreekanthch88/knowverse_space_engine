"""Pydantic schemas for scenes, timing, transitions, and scientific overlays."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.app.schemas.common import AssetReference, ScientificDisclosure


class TransitionType(StrEnum):
    """Supported scene transition types."""

    CUT = "cut"
    FADE_IN = "fade_in"
    FADE_OUT = "fade_out"
    CROSS_DISSOLVE = "cross_dissolve"
    DIP_TO_BLACK = "dip_to_black"


class SceneTransition(BaseModel):
    """Transition specification entering or leaving a scene."""

    model_config = ConfigDict(extra="forbid")

    transition_type: TransitionType = Field(default=TransitionType.CUT)
    duration_seconds: float = Field(default=0.0, ge=0.0, le=10.0)

    @model_validator(mode="after")
    def validate_transition_duration(self) -> SceneTransition:
        if self.transition_type == TransitionType.CUT and self.duration_seconds != 0.0:
            raise ValueError("a 'cut' transition must have duration_seconds equal to 0.0")
        if self.transition_type != TransitionType.CUT and self.duration_seconds == 0.0:
            raise ValueError(
                f"transition '{self.transition_type.value}' requires duration_seconds > 0.0"
            )
        return self


class SceneTiming(BaseModel):
    """Timing definition for a scene in seconds and frames."""

    model_config = ConfigDict(extra="forbid")

    start_seconds: float = Field(default=0.0, ge=0.0, le=86400.0)
    duration_seconds: float = Field(..., gt=0.0, le=3600.0)
    fps: int = Field(default=30, ge=1, le=120)

    @property
    def end_seconds(self) -> float:
        """Computed exclusive end timestamp of the scene."""
        return round(self.start_seconds + self.duration_seconds, 6)

    @property
    def duration_frames(self) -> int:
        """Rounded frame count for the scene at its configured frame rate."""
        return max(1, round(self.duration_seconds * self.fps))


class SceneSchema(BaseModel):
    """Declarative configuration for a single animation or video scene."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    scene_id: str = Field(
        ...,
        min_length=1,
        max_length=100,
        pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$",
        description="Unique identifier for the scene within its project.",
    )
    order: int = Field(..., ge=0, description="Zero-based playback order index.")
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    template_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
        pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._/-]*$",
    )
    template_parameters: dict[str, Any] = Field(default_factory=dict)
    timing: SceneTiming
    transition_in: SceneTransition = Field(default_factory=SceneTransition)
    transition_out: SceneTransition = Field(default_factory=SceneTransition)
    narration_text: str | None = Field(default=None, max_length=10000)
    labels: list[str] = Field(default_factory=list)
    asset_refs: list[AssetReference] = Field(default_factory=list)
    scientific_disclosure: ScientificDisclosure | None = Field(default=None)

    @field_validator("labels")
    @classmethod
    def reject_blank_labels(cls, values: list[str]) -> list[str]:
        cleaned = [item.strip() for item in values]
        if any(not item for item in cleaned):
            raise ValueError("scene labels must not be empty or whitespace-only")
        return cleaned

    @model_validator(mode="after")
    def validate_transitions_fit_scene(self) -> SceneSchema:
        total_transition = (
            self.transition_in.duration_seconds + self.transition_out.duration_seconds
        )
        if total_transition > self.timing.duration_seconds:
            raise ValueError(
                "combined transition_in and transition_out durations cannot exceed scene duration_seconds"
            )
        return self
