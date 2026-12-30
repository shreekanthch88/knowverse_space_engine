"""Headless Blender CLI adapter with honest availability detection."""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

from fastapi import status
from pydantic import BaseModel, ConfigDict, Field

from backend.app.core.exceptions import KnowverseError
from backend.app.core.logging import get_logger
from engines.blender.output_manager import RenderOutputManager
from scene_builder.scene_spec import SceneSpec

logger = get_logger("engines.blender")

_RESULT_MARKER = "KNOWVERSE_RENDER_RESULT:"
_WORKER_SCRIPT = Path(__file__).resolve().parent / "scripts" / "render_scene.py"


class BlenderAvailability(BaseModel):
    """Status report describing whether Blender CLI is usable on this host."""

    model_config = ConfigDict(extra="forbid")

    available: bool
    executable: str | None = None
    version: str | None = None
    worker_script_exists: bool
    message: str


class BlenderRenderResult(BaseModel):
    """Structured outcome of a real headless Blender render execution."""

    model_config = ConfigDict(extra="forbid")

    job_id: str
    scene_id: str
    blender_executable: str
    blender_version: str | None = None
    engine_used: str
    job_dir: str
    spec_path: str
    report_path: str
    frame_paths: list[str] = Field(default_factory=list)
    frame_count: int = Field(..., ge=0)
    elapsed_seconds: float = Field(..., ge=0.0)
    command: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


def _candidate_blender_paths(configured_executable: str | None) -> list[str]:
    candidates: list[str] = []
    if configured_executable and configured_executable.strip():
        candidates.append(configured_executable.strip())
    found_on_path = shutil.which("blender")
    if found_on_path:
        candidates.append(found_on_path)

    for root in (
        Path("C:/Program Files/Blender Foundation"),
        Path("D:/Blender Foundation"),
        Path("D:/Tools/Blender"),
    ):
        if root.is_dir():
            for exe in sorted(root.glob("*/blender.exe"), reverse=True):
                candidates.append(str(exe))
            direct = root / "blender.exe"
            if direct.is_file():
                candidates.append(str(direct))
    return candidates


class BlenderAdapter:
    """Builds and runs headless Blender commands for validated SceneSpec blueprints."""

    def __init__(
        self,
        *,
        executable: str | None = None,
        output_dir: Path = Path("renders"),
        timeout_seconds: int = 300,
    ) -> None:
        self.configured_executable = executable
        self.output_manager = RenderOutputManager(base_dir=output_dir)
        self.timeout_seconds = timeout_seconds
        self.worker_script = _WORKER_SCRIPT

    def detect(self) -> BlenderAvailability:
        """Probe whether a runnable Blender executable is available without installing anything."""
        script_ok = self.worker_script.is_file()
        for candidate in _candidate_blender_paths(self.configured_executable):
            path_obj = Path(candidate)
            if not path_obj.is_file():
                continue
            try:
                proc = subprocess.run(
                    [str(path_obj), "--version"],
                    capture_output=True,
                    text=True,
                    timeout=15,
                    check=False,
                )
            except (OSError, subprocess.SubprocessError) as exc:
                logger.warning("Blender probe failed for %s: %s", candidate, exc)
                continue

            if proc.returncode == 0:
                first_line = (proc.stdout or proc.stderr).strip().splitlines()[0] if (proc.stdout or proc.stderr).strip() else "unknown"
                return BlenderAvailability(
                    available=True,
                    executable=str(path_obj),
                    version=first_line,
                    worker_script_exists=script_ok,
                    message="Blender executable detected and verified.",
                )

        return BlenderAvailability(
            available=False,
            executable=None,
            version=None,
            worker_script_exists=script_ok,
            message=(
                "Blender is not installed or not found on PATH / configured path. "
                "Set KNOWVERSE_BLENDER_EXECUTABLE or install Blender to enable 3D rendering."
            ),
        )

    def build_command(
        self,
        *,
        blender_executable: str,
        spec_path: Path,
        output_dir: Path,
        save_blend_path: Path | None = None,
    ) -> list[str]:
        """Build deterministic headless CLI invocation for Blender."""
        cmd = [
            blender_executable,
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(self.worker_script),
            "--",
            "--spec",
            str(spec_path),
            "--output-dir",
            str(output_dir),
        ]
        if save_blend_path is not None:
            cmd.extend(["--save-blend", str(save_blend_path)])
        return cmd

    def render(
        self,
        spec: SceneSpec,
        *,
        job_id: str,
        save_blend: bool = False,
    ) -> BlenderRenderResult:
        """Execute a real headless Blender render and verify output image files exist."""
        availability = self.detect()
        if not availability.available or not availability.executable:
            raise KnowverseError(
                availability.message,
                code="BLENDER_NOT_AVAILABLE",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        if not self.worker_script.is_file():
            raise KnowverseError(
                "Blender worker script is missing.",
                code="BLENDER_WORKER_MISSING",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        job_dir = self.output_manager.prepare_job_dir(job_id)
        spec_path = self.output_manager.write_scene_spec(job_dir, spec)
        frames_dir = job_dir / "frames"
        blend_path = (job_dir / f"{spec.scene_id}.blend") if save_blend else None

        command = self.build_command(
            blender_executable=availability.executable,
            spec_path=spec_path,
            output_dir=frames_dir,
            save_blend_path=blend_path,
        )

        logger.info("Starting Blender render job=%s scene=%s", job_id, spec.scene_id)
        started = time.perf_counter()
        try:
            proc = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise KnowverseError(
                f"Blender render job '{job_id}' timed out after {self.timeout_seconds}s.",
                code="BLENDER_RENDER_TIMEOUT",
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            ) from exc
        except OSError as exc:
            raise KnowverseError(
                f"Failed to launch Blender executable: {exc}",
                code="BLENDER_LAUNCH_FAILED",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            ) from exc

        elapsed = round(time.perf_counter() - started, 3)

        if proc.returncode != 0:
            raise KnowverseError(
                f"Blender render job '{job_id}' failed with exit code {proc.returncode}.",
                code="BLENDER_RENDER_FAILED",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        worker_meta = self._parse_worker_result(proc.stdout)
        frame_paths = self.output_manager.collect_rendered_frames(job_dir)
        if not frame_paths:
            raise KnowverseError(
                f"Blender exited cleanly for job '{job_id}' but produced no non-empty frame files.",
                code="BLENDER_NO_OUTPUT_FRAMES",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        result = BlenderRenderResult(
            job_id=job_id,
            scene_id=spec.scene_id,
            blender_executable=availability.executable,
            blender_version=availability.version,
            engine_used=str(worker_meta.get("engine_used", spec.render.engine.value)),
            job_dir=str(job_dir),
            spec_path=str(spec_path),
            report_path=str(job_dir / "render_report.json"),
            frame_paths=[str(p) for p in frame_paths],
            frame_count=len(frame_paths),
            elapsed_seconds=elapsed,
            command=command,
            metadata=worker_meta,
        )
        self.output_manager.write_render_report(job_dir, result.model_dump(mode="json"))
        logger.info(
            "Completed Blender render job=%s frames=%d elapsed=%.3fs",
            job_id,
            result.frame_count,
            elapsed,
        )
        return result

    @staticmethod
    def _parse_worker_result(stdout: str) -> dict[str, Any]:
        for line in reversed(stdout.splitlines()):
            if line.startswith(_RESULT_MARKER):
                raw = line[len(_RESULT_MARKER):].strip()
                try:
                    parsed = json.loads(raw)
                    if isinstance(parsed, dict):
                        return parsed
                except json.JSONDecodeError:
                    return {}
        return {}
