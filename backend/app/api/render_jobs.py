"""REST API routes for Phase 8 Rendering Infrastructure (profiles, resources, adapters, job queue)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from backend.app.api.deps import get_render_job_queue
from backend.app.core.config import Settings, get_settings
from rendering.adapters.base import AdapterStatus
from rendering.profiles import RenderProfileConfig, list_render_profiles
from rendering.queue import JobCreateRequest, JobStatus, RenderJob, RenderJobQueue
from rendering.resources import HostResourceSnapshot, inspect_host_resources

router = APIRouter(prefix="/rendering", tags=["rendering"])


@router.get(
    "/profiles",
    response_model=list[RenderProfileConfig],
    summary="List preview, standard, and high-quality render profiles",
)
async def get_profiles() -> list[RenderProfileConfig]:
    return list_render_profiles()


@router.get(
    "/resources",
    response_model=HostResourceSnapshot,
    summary="Inspect live host CPU, RAM, and disk space with render-profile advisories",
)
async def get_resources(
    settings: Settings = Depends(get_settings),
) -> HostResourceSnapshot:
    return inspect_host_resources(settings.renders_dir)


@router.get(
    "/adapters",
    response_model=list[AdapterStatus],
    summary="List available local and optional cloud rendering adapters",
)
async def list_adapters(
    queue: RenderJobQueue = Depends(get_render_job_queue),
) -> list[AdapterStatus]:
    return [adapter.status() for adapter in queue.adapters.values()]


@router.post(
    "/jobs",
    response_model=RenderJob,
    status_code=status.HTTP_201_CREATED,
    summary="Enqueue a persistent render job",
)
async def enqueue_job(
    payload: JobCreateRequest,
    queue: RenderJobQueue = Depends(get_render_job_queue),
) -> RenderJob:
    return queue.enqueue(payload)


@router.get(
    "/jobs",
    response_model=list[RenderJob],
    summary="List persistent render jobs",
)
async def list_jobs(
    status_filter: JobStatus | None = Query(default=None, alias="status"),
    queue: RenderJobQueue = Depends(get_render_job_queue),
) -> list[RenderJob]:
    return queue.list_jobs(status_filter=status_filter)


@router.get(
    "/jobs/{job_id}",
    response_model=RenderJob,
    summary="Get render job status, progress, and diagnostics",
)
async def get_job(
    job_id: str,
    queue: RenderJobQueue = Depends(get_render_job_queue),
) -> RenderJob:
    return queue.get(job_id)


@router.post(
    "/jobs/{job_id}/dispatch",
    response_model=RenderJob,
    summary="Dispatch a queued job to its configured adapter",
)
async def dispatch_job(
    job_id: str,
    queue: RenderJobQueue = Depends(get_render_job_queue),
) -> RenderJob:
    return queue.dispatch(job_id)


@router.post(
    "/jobs/{job_id}/cancel",
    response_model=RenderJob,
    summary="Cancel a queued, running, or failed render job",
)
async def cancel_job(
    job_id: str,
    queue: RenderJobQueue = Depends(get_render_job_queue),
) -> RenderJob:
    return queue.cancel(job_id)


@router.post(
    "/jobs/{job_id}/retry",
    response_model=RenderJob,
    summary="Re-queue a failed render job within max_retries",
)
async def retry_job(
    job_id: str,
    queue: RenderJobQueue = Depends(get_render_job_queue),
) -> RenderJob:
    return queue.retry(job_id)
