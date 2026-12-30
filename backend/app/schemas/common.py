"""Shared schema types, enums, health, and error response models."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def utc_now() -> datetime:
    """Return timezone-aware current UTC timestamp."""
    return datetime.now(timezone.utc)


class SubjectFamily(StrEnum):
    """Expandable scientific subject families supported by the platform."""

    ASTRONOMY = "astronomy"
    PHYSICS = "physics"
    BIOLOGY = "biology"
    CHEMISTRY = "chemistry"
    EARTH_SCIENCE = "earth_science"
    TECHNOLOGY = "technology"


class RenderProfile(StrEnum):
    """Hardware-aware rendering profiles (blueprint Section 10)."""

    PREVIEW = "preview"
    STANDARD = "standard"
    HIGH_QUALITY = "high_quality"


class RepresentationLevel(StrEnum):
    """Epistemic classification required for every scientific visualisation."""

    SCIENTIFIC_FACT = "scientific_fact"
    MATHEMATICAL_MODEL = "mathematical_model"
    APPROXIMATE_SIMULATION = "approximate_simulation"
    ARTISTIC_REPRESENTATION = "artistic_representation"
    HYPOTHETICAL_CONCEPT = "hypothetical_concept"


class AssetReference(BaseModel):
    """Reference to an external or internal asset with licensing metadata."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    asset_id: str = Field(..., min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$")
    name: str = Field(..., min_length=1, max_length=200)
    asset_type: Literal["model_3d", "texture", "audio", "narration", "music", "sfx", "font", "diagram", "data", "other"] = "other"
    source: str = Field(..., min_length=1, max_length=500)
    creator: str = Field(default="unknown", min_length=1, max_length=200)
    license_name: str = Field(..., min_length=1, max_length=120)
    attribution: str = Field(default="", max_length=500)
    commercial_use_allowed: bool = Field(default=False)
    modification_allowed: bool = Field(default=False)
    synthetic_or_ai_generated: bool = Field(default=False)


class ScientificDisclosure(BaseModel):
    """Scientific transparency metadata attached to projects and templates."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    representation_level: RepresentationLevel = Field(
        default=RepresentationLevel.ARTISTIC_REPRESENTATION
    )
    assumptions: list[str] = Field(default_factory=list)
    units: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    reviewed: bool = Field(default=False)
    notes: str = Field(default="", max_length=2000)

    @field_validator("assumptions", "units", "sources", "limitations")
    @classmethod
    def reject_blank_entries(cls, values: list[str]) -> list[str]:
        cleaned = [item.strip() for item in values]
        if any(not item for item in cleaned):
            raise ValueError("list entries must not be empty or whitespace-only")
        return cleaned


class HealthResponse(BaseModel):
    """Response payload for the health endpoint."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"] = "ok"
    app_name: str
    brand: str
    version: str
    environment: str
    phase: str = "phase_1_foundation"
    timestamp: datetime = Field(default_factory=utc_now)


class AppInfoResponse(BaseModel):
    """Response payload for the root service metadata endpoint."""

    model_config = ConfigDict(extra="forbid")

    app_name: str
    brand: str
    tagline: str
    version: str
    environment: str
    api_prefix: str
    health_endpoint: str


class ErrorDetail(BaseModel):
    """Individual field-level or structured error detail."""

    model_config = ConfigDict(extra="forbid")

    field: str | None = None
    issue: str


class ErrorResponse(BaseModel):
    """Consistent JSON error envelope returned by all error handlers."""

    model_config = ConfigDict(extra="forbid")

    error: bool = True
    code: str
    message: str
    request_id: str | None = None
    details: list[ErrorDetail] = Field(default_factory=list)
