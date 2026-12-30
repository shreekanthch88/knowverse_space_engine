"""Scientific accuracy review checklist and asset licensing audit."""

from __future__ import annotations

from backend.app.schemas.common import (
    AssetReference,
    RepresentationLevel,
    ScientificDisclosure,
)
from quality_control.schemas import (
    AssetLicenseAuditItem,
    QCCheckResult,
    QCSeverity,
    ScientificReviewChecklist,
)

_EPISTEMIC_MAP = {
    RepresentationLevel.SCIENTIFIC_FACT: "verified_scientific_fact",
    RepresentationLevel.MATHEMATICAL_MODEL: "mathematical_model_with_assumptions",
    RepresentationLevel.APPROXIMATE_SIMULATION: "approximate_or_stylized_simulation",
    RepresentationLevel.ARTISTIC_REPRESENTATION: "artistic_representation",
    RepresentationLevel.HYPOTHETICAL_CONCEPT: "hypothetical_concept",
}


def build_scientific_review_checklist(
    disclosure: ScientificDisclosure,
) -> tuple[ScientificReviewChecklist, QCCheckResult]:
    """Generate a scientific review checklist without ever certifying accuracy automatically."""
    has_assumptions = bool(disclosure.assumptions)
    has_units = bool(disclosure.units)
    has_sources = bool(disclosure.sources)
    has_limitations = bool(disclosure.limitations)

    items = [
        {"item": "Epistemic level declared", "passed": True, "value": disclosure.representation_level.value},
        {"item": "Assumptions documented", "passed": has_assumptions},
        {"item": "Units documented", "passed": has_units},
        {"item": "Scientific sources cited", "passed": has_sources},
        {"item": "Limitations documented", "passed": has_limitations},
        {"item": "Human scientific review completed", "passed": disclosure.reviewed},
    ]

    if not (has_assumptions and has_sources and has_limitations):
        status = "incomplete_disclosure"
        severity = QCSeverity.WARNING
        msg = "Scientific disclosure is incomplete (assumptions, sources, and limitations are required)."
    elif not disclosure.reviewed:
        status = "human_review_required"
        severity = QCSeverity.WARNING
        msg = (
            f"Disclosure present ({disclosure.representation_level.value}), "
            "but human scientific review has not been completed."
        )
    else:
        status = "reviewed_with_disclosures"
        severity = QCSeverity.PASS
        msg = (
            f"Human scientific review recorded for '{disclosure.representation_level.value}' "
            "with documented assumptions, sources, and limitations."
        )

    checklist = ScientificReviewChecklist(
        representation_level=disclosure.representation_level,
        epistemic_category=_EPISTEMIC_MAP[disclosure.representation_level],  # type: ignore[arg-type]
        human_review_completed=disclosure.reviewed,
        has_assumptions=has_assumptions,
        has_units=has_units,
        has_sources=has_sources,
        has_limitations=has_limitations,
        status=status,  # type: ignore[arg-type]
        items=items,
    )
    check = QCCheckResult(
        check_id="scientific.review_checklist",
        category="scientific",
        severity=severity,
        message=msg,
        details={"representation_level": disclosure.representation_level.value, "status": status},
    )
    return checklist, check


def audit_asset_licensing(
    assets: list[AssetReference],
    *,
    require_commercial_clearance: bool = True,
) -> tuple[list[AssetLicenseAuditItem], list[QCCheckResult], bool]:
    """Audit asset licensing, attribution, and modification permissions."""
    audit_items: list[AssetLicenseAuditItem] = []
    checks: list[QCCheckResult] = []
    all_passed = True

    if not assets:
        checks.append(
            QCCheckResult(
                check_id="licensing.no_external_assets",
                category="licensing",
                severity=QCSeverity.INFO,
                message="No external assets attached to audit.",
            )
        )
        return audit_items, checks, True

    for asset in assets:
        notes: list[str] = []
        attr_ok = bool(asset.attribution.strip())
        if require_commercial_clearance and not asset.commercial_use_allowed:
            notes.append("Commercial use is NOT cleared.")
            all_passed = False
        if not attr_ok and "cc-by" in asset.license_name.lower():
            notes.append("CC-BY license typically requires attribution text.")
            all_passed = False
        if asset.synthetic_or_ai_generated:
            notes.append("Label internally as synthetic/AI-generated media.")

        approved = asset.commercial_use_allowed and (
            attr_ok or "cc-by" not in asset.license_name.lower()
        )
        audit_items.append(
            AssetLicenseAuditItem(
                asset_id=asset.asset_id,
                name=asset.name,
                license_name=asset.license_name,
                commercial_use_allowed=asset.commercial_use_allowed,
                modification_allowed=asset.modification_allowed,
                attribution_present=attr_ok,
                synthetic_or_ai_generated=asset.synthetic_or_ai_generated,
                approved_for_commercial_release=approved,
                notes=notes,
            )
        )
        checks.append(
            QCCheckResult(
                check_id=f"licensing.asset.{asset.asset_id}",
                category="licensing",
                severity=QCSeverity.PASS if approved else QCSeverity.FAIL,
                message=(
                    f"Asset '{asset.asset_id}' ({asset.license_name}) cleared."
                    if approved
                    else f"Asset '{asset.asset_id}' ({asset.license_name}) failed licensing check: {'; '.join(notes)}"
                ),
                target=asset.asset_id,
            )
        )

    return audit_items, checks, all_passed
