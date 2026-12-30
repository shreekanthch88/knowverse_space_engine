"""Local rendering adapter delegating to BlenderAdapter."""

from __future__ import annotations

from typing import Any

from fastapi import status

from backend.app.core.exceptions import KnowverseError
from engines.blender.adapter import BlenderAdapter
from rendering.adapters.base import AdapterStatus, RenderBackendAdapter
from scene_builder.scene_spec import SceneSpec


class LocalBlenderRenderAdapter(RenderBackendAdapter):
    """Executes local headless Blender jobs; never fabricates render output."""

    adapter_id = "local_blender"
    is_cloud = False

    def __init__(self, blender_adapter: BlenderAdapter) -> None:
        self.blender_adapter = blender_adapter

    def status(self) -> AdapterStatus:
        avail = self.blender_adapter.detect()
        return AdapterStatus(
            adapter_id=self.adapter_id,
            is_cloud=False,
            enabled=True,
            available=avail.available,
            requires_approval=False,
            message=avail.message,
            details={
                "executable": avail.executable,
                "version": avail.version,
                "worker_script_exists": avail.worker_script_exists,
            },
        )

    def execute_job(self, job: dict[str, Any]) -> dict[str, Any]:
        spec_payload = job.get("scene_spec")
        if not spec_payload:
            raise KnowverseError(
                f"Job '{job.get('job_id')}' does not contain a validated scene_spec payload.",
                code="MISSING_SCENE_SPEC",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        spec = SceneSpec.model_validate(spec_payload)
        result = self.blender_adapter.render(spec, job_id=str(job["job_id"]))
        return result.model_dump(mode="json")
