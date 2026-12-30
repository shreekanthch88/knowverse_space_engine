"""Persistent rendering job queue with strict lifecycle, retries, and cloud approval checks."""

from __future__ import annotations

import os
import re
import tempfile
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any

from fastapi import status
from pydantic import BaseModel, ConfigDict, Field

from backend.app.core.exceptions import KnowverseError
from backend.app.schemas.common import RenderProfile, utc_now
from rendering.adapters.base import RenderBackendAdapter
from rendering.adapters.cloud_adapter import OptionalCloudRenderAdapter

_SAFE_ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$")


class JobStatus(StrEnum):
    """Supported render job lifecycle states."""

    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


_ALLOWED_TRANSITIONS: dict[JobStatus, set[JobStatus]] = {
    JobStatus.QUEUED: {JobStatus.RUNNING, JobStatus.CANCELLED},
    JobStatus.RUNNING: {JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED},
    JobStatus.FAILED: {JobStatus.QUEUED, JobStatus.CANCELLED},
    JobStatus.COMPLETED: set(),
    JobStatus.CANCELLED: set(),
}


class CloudApprovalSpec(BaseModel):
    """Explicit owner sign-off required before any paid cloud render job."""

    model_config = ConfigDict(extra="forbid")

    cost_approved: bool = False
    data_upload_approved: bool = False
    approved_max_cost_usd: float | None = Field(default=None, ge=0.0)
    approved_by: str | None = Field(default=None, max_length=120)
    note: str = Field(default="", max_length=500)


class JobCreateRequest(BaseModel):
    """Payload to enqueue a new rendering job."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    job_id: str = Field(..., min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$")
    project_id: str | None = Field(default=None, max_length=100)
    scene_id: str | None = Field(default=None, max_length=100)
    adapter_id: str = Field(default="local_blender", min_length=1, max_length=64)
    render_profile: RenderProfile = Field(default=RenderProfile.PREVIEW)
    max_retries: int = Field(default=2, ge=0, le=10)
    scene_spec: dict[str, Any] | None = None
    cloud_approval: CloudApprovalSpec | None = None


class RenderJob(BaseModel):
    """Persisted render job record including progress, retry count, and diagnostics."""

    model_config = ConfigDict(extra="forbid")

    job_id: str
    project_id: str | None = None
    scene_id: str | None = None
    adapter_id: str
    render_profile: RenderProfile
    status: JobStatus = JobStatus.QUEUED
    progress_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    attempt: int = Field(default=0, ge=0)
    max_retries: int = Field(default=2, ge=0, le=10)
    scene_spec: dict[str, Any] | None = None
    cloud_approval: CloudApprovalSpec | None = None
    result: dict[str, Any] | None = None
    last_error_code: str | None = None
    last_error_message: str | None = None
    diagnostics: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)
    started_at: datetime | None = None
    finished_at: datetime | None = None
    updated_at: datetime = Field(default_factory=utc_now)


def _atomic_write(target: Path, content: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


class RenderJobQueue:
    """File-backed atomic JSON job queue managing lifecycle, retries, and dispatch."""

    def __init__(self, jobs_dir: Path, adapters: dict[str, RenderBackendAdapter]) -> None:
        self.jobs_dir = Path(jobs_dir).resolve()
        self.adapters = adapters

    def _job_file(self, job_id: str) -> Path:
        if not _SAFE_ID_RE.match(job_id) or ".." in job_id:
            raise KnowverseError(
                f"Invalid job_id '{job_id}'.",
                code="INVALID_JOB_ID",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        target = (self.jobs_dir / f"{job_id}.json").resolve()
        if not target.is_relative_to(self.jobs_dir):
            raise KnowverseError(
                "Invalid job storage path.",
                code="INVALID_JOB_ID",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return target

    def _save(self, job: RenderJob) -> RenderJob:
        _atomic_write(self._job_file(job.job_id), job.model_dump_json(indent=2))
        return job

    def _transition(self, job: RenderJob, target: JobStatus) -> None:
        if target not in _ALLOWED_TRANSITIONS[job.status]:
            raise KnowverseError(
                f"Cannot transition job '{job.job_id}' from '{job.status.value}' to '{target.value}'.",
                code="INVALID_JOB_TRANSITION",
                status_code=status.HTTP_409_CONFLICT,
            )

    def enqueue(self, payload: JobCreateRequest) -> RenderJob:
        adapter = self.adapters.get(payload.adapter_id)
        if adapter is None:
            raise KnowverseError(
                f"Unknown rendering adapter '{payload.adapter_id}'.",
                code="UNKNOWN_RENDER_ADAPTER",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        # Never silently enqueue a paid cloud job without explicit approval
        if isinstance(adapter, OptionalCloudRenderAdapter):
            adapter.check_approval(
                payload.cloud_approval.model_dump() if payload.cloud_approval else None
            )

        job_file = self._job_file(payload.job_id)
        if job_file.exists():
            raise KnowverseError(
                f"Render job '{payload.job_id}' already exists.",
                code="JOB_ALREADY_EXISTS",
                status_code=status.HTTP_409_CONFLICT,
            )

        now = utc_now()
        job = RenderJob(
            job_id=payload.job_id,
            project_id=payload.project_id,
            scene_id=payload.scene_id,
            adapter_id=payload.adapter_id,
            render_profile=payload.render_profile,
            max_retries=payload.max_retries,
            scene_spec=payload.scene_spec,
            cloud_approval=payload.cloud_approval,
            diagnostics=[f"Enqueued with adapter='{payload.adapter_id}', profile='{payload.render_profile.value}'."],
            created_at=now,
            updated_at=now,
        )
        return self._save(job)

    def get(self, job_id: str) -> RenderJob:
        job_file = self._job_file(job_id)
        if not job_file.is_file():
            raise KnowverseError(
                f"Render job '{job_id}' was not found.",
                code="JOB_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return RenderJob.model_validate_json(job_file.read_text(encoding="utf-8"))

    def list_jobs(self, *, status_filter: JobStatus | None = None) -> list[RenderJob]:
        if not self.jobs_dir.is_dir():
            return []
        jobs: list[RenderJob] = []
        for path in sorted(self.jobs_dir.glob("*.json")):
            job = RenderJob.model_validate_json(path.read_text(encoding="utf-8"))
            if status_filter is not None and job.status != status_filter:
                continue
            jobs.append(job)
        jobs.sort(key=lambda j: j.updated_at, reverse=True)
        return jobs

    def cancel(self, job_id: str) -> RenderJob:
        job = self.get(job_id)
        self._transition(job, JobStatus.CANCELLED)
        now = max(utc_now(), job.updated_at)
        updated = job.model_copy(
            update={
                "status": JobStatus.CANCELLED,
                "finished_at": now,
                "updated_at": now,
                "diagnostics": [*job.diagnostics, "Job cancelled by user."],
            }
        )
        return self._save(updated)

    def retry(self, job_id: str) -> RenderJob:
        job = self.get(job_id)
        self._transition(job, JobStatus.QUEUED)
        if job.attempt > job.max_retries:
            raise KnowverseError(
                f"Job '{job_id}' exceeded max_retries ({job.max_retries}).",
                code="JOB_RETRY_LIMIT_EXCEEDED",
                status_code=status.HTTP_409_CONFLICT,
            )
        now = max(utc_now(), job.updated_at)
        updated = job.model_copy(
            update={
                "status": JobStatus.QUEUED,
                "progress_percent": 0.0,
                "finished_at": None,
                "updated_at": now,
                "diagnostics": [*job.diagnostics, f"Queued for retry (previous attempts={job.attempt})."],
            }
        )
        return self._save(updated)

    def dispatch(self, job_id: str) -> RenderJob:
        """Transition a queued job to running and invoke its configured adapter."""
        job = self.get(job_id)
        self._transition(job, JobStatus.RUNNING)
        adapter = self.adapters[job.adapter_id]

        start_time = max(utc_now(), job.updated_at)
        running = self._save(
            job.model_copy(
                update={
                    "status": JobStatus.RUNNING,
                    "attempt": job.attempt + 1,
                    "progress_percent": 10.0,
                    "started_at": start_time,
                    "updated_at": start_time,
                    "diagnostics": [*job.diagnostics, f"Attempt {job.attempt + 1} started on '{adapter.adapter_id}'."],
                }
            )
        )

        try:
            result = adapter.execute_job(running.model_dump(mode="json"))
        except KnowverseError as exc:
            end_time = max(utc_now(), running.updated_at)
            return self._save(
                running.model_copy(
                    update={
                        "status": JobStatus.FAILED,
                        "progress_percent": 0.0,
                        "last_error_code": exc.code,
                        "last_error_message": exc.message,
                        "finished_at": end_time,
                        "updated_at": end_time,
                        "diagnostics": [*running.diagnostics, f"Failed ({exc.code}): {exc.message}"],
                    }
                )
            )
        except Exception as exc:
            end_time = max(utc_now(), running.updated_at)
            return self._save(
                running.model_copy(
                    update={
                        "status": JobStatus.FAILED,
                        "progress_percent": 0.0,
                        "last_error_code": "UNEXPECTED_ADAPTER_ERROR",
                        "last_error_message": str(exc),
                        "finished_at": end_time,
                        "updated_at": end_time,
                        "diagnostics": [*running.diagnostics, f"Unexpected failure: {exc}"],
                    }
                )
            )

        end_time = max(utc_now(), running.updated_at)
        return self._save(
            running.model_copy(
                update={
                    "status": JobStatus.COMPLETED,
                    "progress_percent": 100.0,
                    "result": result,
                    "last_error_code": None,
                    "last_error_message": None,
                    "finished_at": end_time,
                    "updated_at": end_time,
                    "diagnostics": [*running.diagnostics, "Job completed successfully."],
                }
            )
        )
