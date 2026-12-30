"""Optional cloud rendering adapter enforcing explicit cost & data approval."""

from __future__ import annotations

from typing import Any

from fastapi import status

from backend.app.core.exceptions import KnowverseError
from rendering.adapters.base import AdapterStatus, RenderBackendAdapter


class OptionalCloudRenderAdapter(RenderBackendAdapter):
    """Placeholder optional cloud adapter; disabled by default and never runs silently."""

    adapter_id = "cloud_optional"
    is_cloud = True

    def __init__(
        self,
        *,
        enabled: bool = False,
        provider_name: str | None = None,
        estimated_cost_per_job_usd: float = 0.0,
    ) -> None:
        self.enabled = enabled
        self.provider_name = provider_name
        self.estimated_cost_per_job_usd = max(0.0, float(estimated_cost_per_job_usd))

    def status(self) -> AdapterStatus:
        configured = self.enabled and bool(self.provider_name)
        msg = (
            f"Optional cloud provider '{self.provider_name}' configured (explicit cost & data approval required per job)."
            if configured
            else "Optional cloud rendering is disabled by default. Configure a provider and grant explicit cost/data approval before use."
        )
        return AdapterStatus(
            adapter_id=self.adapter_id,
            is_cloud=True,
            enabled=self.enabled,
            available=False,  # No live cloud SDK connected yet
            requires_approval=True,
            message=msg,
            details={
                "provider_name": self.provider_name,
                "estimated_cost_per_job_usd": self.estimated_cost_per_job_usd,
                "live_connector_implemented": False,
            },
        )

    def check_approval(self, approval: dict[str, Any] | None) -> None:
        """Enforce mandatory owner approval before ANY paid cloud-render attempt."""
        if not approval:
            raise KnowverseError(
                "Cloud rendering requires explicit cost and data upload approval.",
                code="CLOUD_APPROVAL_REQUIRED",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        if not approval.get("cost_approved", False):
            raise KnowverseError(
                "Cloud rendering blocked: 'cost_approved' must be explicitly true.",
                code="CLOUD_APPROVAL_REQUIRED",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        if not approval.get("data_upload_approved", False):
            raise KnowverseError(
                "Cloud rendering blocked: 'data_upload_approved' must be explicitly true.",
                code="CLOUD_APPROVAL_REQUIRED",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        max_budget = approval.get("approved_max_cost_usd")
        if max_budget is None or float(max_budget) < self.estimated_cost_per_job_usd:
            raise KnowverseError(
                f"Cloud rendering blocked: approved budget ({max_budget}) is below estimated cost ({self.estimated_cost_per_job_usd:.2f} USD).",
                code="CLOUD_BUDGET_INSUFFICIENT",
                status_code=status.HTTP_403_FORBIDDEN,
            )

    def execute_job(self, job: dict[str, Any]) -> dict[str, Any]:
        # Always enforce explicit approval first, even when provider is disabled
        self.check_approval(job.get("cloud_approval"))
        if not self.enabled or not self.provider_name:
            raise KnowverseError(
                "Cloud rendering adapter is disabled; no provider is configured.",
                code="CLOUD_RENDER_DISABLED",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        raise KnowverseError(
            f"Live connector for cloud provider '{self.provider_name}' is not implemented yet.",
            code="CLOUD_PROVIDER_NOT_CONNECTED",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
