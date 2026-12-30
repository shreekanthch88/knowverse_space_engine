"""Unit and API tests for Phase 8 Rendering Infrastructure."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from backend.app.core.exceptions import KnowverseError
from backend.app.schemas.common import RenderProfile
from rendering import (
    AdapterStatus,
    CloudApprovalSpec,
    JobCreateRequest,
    JobStatus,
    OptionalCloudRenderAdapter,
    RenderBackendAdapter,
    RenderJobQueue,
    inspect_host_resources,
    list_render_profiles,
)


class _FakeAdapter(RenderBackendAdapter):
    adapter_id = "fake_local"
    is_cloud = False

    def __init__(self, should_fail: bool = False) -> None:
        self.should_fail = should_fail

    def status(self) -> AdapterStatus:
        return AdapterStatus(
            adapter_id=self.adapter_id,
            is_cloud=False,
            enabled=True,
            available=True,
            message="fake",
        )

    def execute_job(self, job: dict[str, Any]) -> dict[str, Any]:
        if self.should_fail:
            raise KnowverseError("Simulated failure", code="SIM_FAIL", status_code=500)
        return {"frame_count": 1, "mocked": True}


def test_profiles_and_host_resource_monitor() -> None:
    profiles = list_render_profiles()
    assert [p.profile for p in profiles] == [
        RenderProfile.PREVIEW,
        RenderProfile.STANDARD,
        RenderProfile.HIGH_QUALITY,
    ]
    assert profiles[2].cloud_recommended is True

    snap = inspect_host_resources(Path("."))
    assert snap.cpu_logical_cores >= 1
    assert snap.disk_total_gb > 0
    assert snap.disk_free_gb >= 0
    assert "preview" in snap.profile_suitability
    assert "high_quality" in snap.profile_suitability


def test_cloud_adapter_enforces_explicit_cost_and_data_approval() -> None:
    cloud = OptionalCloudRenderAdapter(
        enabled=True,
        provider_name="demo-cloud",
        estimated_cost_per_job_usd=2.50,
    )
    assert cloud.status().requires_approval is True
    assert cloud.status().available is False

    # Missing approval
    with pytest.raises(KnowverseError) as exc1:
        cloud.check_approval(None)
    assert exc1.value.code == "CLOUD_APPROVAL_REQUIRED"
    assert exc1.value.status_code == status.HTTP_403_FORBIDDEN

    # Cost approved, data upload missing
    with pytest.raises(KnowverseError) as exc2:
        cloud.check_approval({"cost_approved": True, "data_upload_approved": False, "approved_max_cost_usd": 5.0})
    assert exc2.value.code == "CLOUD_APPROVAL_REQUIRED"

    # Insufficient budget
    with pytest.raises(KnowverseError) as exc3:
        cloud.check_approval({"cost_approved": True, "data_upload_approved": True, "approved_max_cost_usd": 1.0})
    assert exc3.value.code == "CLOUD_BUDGET_INSUFFICIENT"

    # Fully approved -> honest provider-not-connected error
    with pytest.raises(KnowverseError) as exc4:
        cloud.execute_job(
            {
                "cloud_approval": {
                    "cost_approved": True,
                    "data_upload_approved": True,
                    "approved_max_cost_usd": 5.0,
                }
            }
        )
    assert exc4.value.code == "CLOUD_PROVIDER_NOT_CONNECTED"


def test_persistent_job_queue_lifecycle_retries_and_cancel(tmp_path: Path) -> None:
    fake = _FakeAdapter(should_fail=True)
    queue = RenderJobQueue(jobs_dir=tmp_path / "jobs", adapters={"fake_local": fake})

    job = queue.enqueue(
        JobCreateRequest(job_id="job-retry-01", adapter_id="fake_local", max_retries=1)
    )
    assert job.status == JobStatus.QUEUED

    # Attempt 1 fails -> diagnostics & error code persisted
    failed = queue.dispatch("job-retry-01")
    assert failed.status == JobStatus.FAILED
    assert failed.attempt == 1
    assert failed.last_error_code == "SIM_FAIL"

    # Retry succeeds on attempt 2
    requeued = queue.retry("job-retry-01")
    assert requeued.status == JobStatus.QUEUED
    fake.should_fail = False
    completed = queue.dispatch("job-retry-01")
    assert completed.status == JobStatus.COMPLETED
    assert completed.progress_percent == 100.0
    assert completed.attempt == 2

    # Completed job cannot be cancelled or retried
    with pytest.raises(KnowverseError) as exc:
        queue.cancel("job-retry-01")
    assert exc.value.code == "INVALID_JOB_TRANSITION"

    # Queue cancellation flow
    j2 = queue.enqueue(JobCreateRequest(job_id="job-cancel-01", adapter_id="fake_local"))
    assert j2.status == JobStatus.QUEUED
    cancelled = queue.cancel("job-cancel-01")
    assert cancelled.status == JobStatus.CANCELLED


def test_rendering_infrastructure_api(client: TestClient) -> None:
    assert client.get("/api/v1/rendering/profiles").status_code == status.HTTP_200_OK
    res_snap = client.get("/api/v1/rendering/resources")
    assert res_snap.status_code == status.HTTP_200_OK
    assert res_snap.json()["cpu_logical_cores"] >= 1

    adapters = client.get("/api/v1/rendering/adapters")
    assert adapters.status_code == status.HTTP_200_OK
    adapter_map = {a["adapter_id"]: a for a in adapters.json()}
    assert adapter_map["cloud_optional"]["enabled"] is False
    assert adapter_map["cloud_optional"]["requires_approval"] is True

    # Cloud enqueue without approval -> 403
    blocked = client.post(
        "/api/v1/rendering/jobs",
        json={"job_id": "cloud-blocked", "adapter_id": "cloud_optional"},
    )
    assert blocked.status_code == status.HTTP_403_FORBIDDEN
    assert blocked.json()["code"] == "CLOUD_APPROVAL_REQUIRED"

    # Local enqueue -> dispatch fails honestly with BLENDER_NOT_AVAILABLE when Blender absent
    created = client.post(
        "/api/v1/rendering/jobs",
        json={"job_id": "local-job-01", "adapter_id": "local_blender", "render_profile": "preview"},
    )
    assert created.status_code == status.HTTP_201_CREATED
    assert created.json()["status"] == "queued"

    dispatched = client.post("/api/v1/rendering/jobs/local-job-01/dispatch")
    assert dispatched.status_code == status.HTTP_200_OK
    assert dispatched.json()["status"] == "failed"
    assert dispatched.json()["last_error_code"] in {"BLENDER_NOT_AVAILABLE", "MISSING_SCENE_SPEC"}
