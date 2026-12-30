"""Pydantic schemas for Quality Control results, scientific checklists, and license audits."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.common import RepresentationLevel, utc_now


class QCSeverity(StrEnum):
    """Severity of a quality-control finding."""

    PASS = "pass"
    INFO = "info"
    WARNING = "warning"
    FAIL = "fail"


class QCCheckResult(BaseModel):
    """Individual QC check outcome with diagnostic details."""

    model_config = ConfigDict(extra="forbid")

    check_id: str
    category: Literal["frames", "video", "audio", "sync", "logs", "scientific", "licensing"]
    severity: QCSeverity
    message: str
    target: str | None = None
    details: dict[str, object] = Field(default_factory=dict)


class ScientificReviewChecklist(BaseModel):
    """Structured scientific review status; never certified solely by technical checks."""

    model_config = ConfigDict(extra="forbid")

    representation_level: RepresentationLevel
    epistemic_category: Literal[
        "verified_scientific_fact",
        "mathematical_model_with_assumptions",
        "approximate_or_stylized_simulation",
        "artistic_representation",
        "hypothetical_concept",
    ]
    human_review_completed: bool
    has_assumptions: bool
    has_units: bool
    has_sources: bool
    has_limitations: bool
    status: Literal["human_review_required", "reviewed_with_disclosures", "incomplete_disclosure"]
    items: list[dict[str, object]] = Field(default_factory=list)


class AssetLicenseAuditItem(BaseModel):
    """Per-asset licensing audit entry."""

    model_config = ConfigDict(extra="forbid")

    asset_id: str
    name: str
    license_name: str
    commercial_use_allowed: bool
    modification_allowed: bool
    attribution_present: bool
    synthetic_or_ai_generated: bool
    approved_for_commercial_release: bool
    notes: list[str] = Field(default_factory=list)


class QualityReport(BaseModel):
    """Consolidated technical, scientific-review, and asset-licensing QC report."""

    model_config = ConfigDict(extra="forbid")

    report_id: str
    project_id: str | None = None
    generated_at: datetime = Field(default_factory=utc_now)
    technical_passed: bool
    asset_licensing_passed: bool
    scientific_review_status: Literal[
        "human_review_required", "reviewed_with_disclosures", "incomplete_disclosure"
    ]
    overall_release_ready: bool
    scientific_accuracy_note: str = (
        "Automated technical QC checks do NOT certify scientific accuracy. "
        "Human scientific review and disclosure verification are mandatory."
    )
    checks: list[QCCheckResult] = Field(default_factory=list)
    scientific_checklist: ScientificReviewChecklist | None = None
    license_audit: list[AssetLicenseAuditItem] = Field(default_factory=list)
    render_log_summary: dict[str, object] = Field(default_factory=dict)
