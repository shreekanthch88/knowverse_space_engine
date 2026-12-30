"""Unit and API tests for BlenderAdapter, RenderOutputManager, and worker script syntax."""

from __future__ import annotations

import ast
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from backend.app.core.exceptions import KnowverseError
from engines.blender.adapter import BlenderAdapter, BlenderAvailability
from engines.blender.output_manager import RenderOutputManager
from engines.blender.scene_translator import build_black_hole_scene_spec
from backend.app.services.template_service import TemplateManager


def _sample_spec():
    manager = TemplateManager()
    manager.discover_from_directory(Path("templates"))
    cfg = manager.configure_template("astronomy/black_hole_basic", {})
    return build_black_hole_scene_spec(cfg.scene_config, scene_id="bh-unit")


def test_worker_script_parses_cleanly() -> None:
    worker = Path("engines/blender/scripts/render_scene.py")
    assert worker.is_file()
    source = worker.read_text(encoding="utf-8")
    ast.parse(source, filename=str(worker))


def test_output_manager_guards_and_frame_collection(tmp_path: Path) -> None:
    mgr = RenderOutputManager(base_dir=tmp_path / "renders")
    with pytest.raises(KnowverseError) as bad:
        mgr.prepare_job_dir("../escape")
    assert bad.value.code == "INVALID_RENDER_ID"

    job_dir = mgr.prepare_job_dir("job-001")
    spec = _sample_spec()
    spec_path = mgr.write_scene_spec(job_dir, spec)
    assert spec_path.is_file()

    # Empty and non-empty files; only non-empty image files collected
    (job_dir / "frames" / "frame_0001.png").write_bytes(b"\x89PNG\r\n\x1a\nfake")
    (job_dir / "frames" / "frame_0002.png").write_bytes(b"")
    collected = mgr.collect_rendered_frames(job_dir)
    assert [p.name for p in collected] == ["frame_0001.png"]


def test_blender_adapter_handles_unavailable_honestly(tmp_path: Path) -> None:
    adapter = BlenderAdapter(executable=str(tmp_path / "nonexistent_blender.exe"), output_dir=tmp_path / "renders")
    with patch("engines.blender.adapter._candidate_blender_paths", return_value=[]):
        avail = adapter.detect()
        assert avail.available is False
        assert avail.worker_script_exists is True

        with pytest.raises(KnowverseError) as exc_info:
            adapter.render(_sample_spec(), job_id="job-missing")
        assert exc_info.value.code == "BLENDER_NOT_AVAILABLE"
        assert exc_info.value.status_code == status.HTTP_503_SERVICE_UNAVAILABLE


def test_blender_adapter_mocked_render_contract_and_errors(tmp_path: Path) -> None:
    """Tests adapter CLI execution contract with mocked subprocess (NOT a real Blender render)."""
    adapter = BlenderAdapter(output_dir=tmp_path / "renders", timeout_seconds=30)
    fake_avail = BlenderAvailability(
        available=True,
        executable="C:/mock/blender.exe",
        version="Blender 4.2.0 (mock)",
        worker_script_exists=True,
        message="mocked",
    )

    def fake_run(cmd, **_kwargs):
        out_idx = cmd.index("--output-dir") + 1
        out_dir = Path(cmd[out_idx])
        (out_dir / "frame_0001.png").write_bytes(b"\x89PNG-mock-bytes")
        res = MagicMock()
        res.returncode = 0
        res.stdout = 'KNOWVERSE_RENDER_RESULT:{"engine_used":"BLENDER_EEVEE_NEXT","frame_start":1,"frame_end":1}\n'
        res.stderr = ""
        return res

    with patch.object(adapter, "detect", return_value=fake_avail), patch(
        "engines.blender.adapter.subprocess.run", side_effect=fake_run
    ):
        result = adapter.render(_sample_spec(), job_id="job-mocked", save_blend=True)
        assert result.frame_count == 1
        assert result.engine_used == "BLENDER_EEVEE_NEXT"
        assert "--save-blend" in result.command
        assert Path(result.report_path).is_file()

    # Non-zero exit code -> BLENDER_RENDER_FAILED
    fail_proc = MagicMock(returncode=1, stdout="", stderr="boom")
    with patch.object(adapter, "detect", return_value=fake_avail), patch(
        "engines.blender.adapter.subprocess.run", return_value=fail_proc
    ):
        with pytest.raises(KnowverseError) as fail_exc:
            adapter.render(_sample_spec(), job_id="job-fail")
        assert fail_exc.value.code == "BLENDER_RENDER_FAILED"

    # Timeout -> BLENDER_RENDER_TIMEOUT
    with patch.object(adapter, "detect", return_value=fake_avail), patch(
        "engines.blender.adapter.subprocess.run",
        side_effect=subprocess.TimeoutExpired(cmd="blender", timeout=30),
    ):
        with pytest.raises(KnowverseError) as timeout_exc:
            adapter.render(_sample_spec(), job_id="job-timeout")
        assert timeout_exc.value.code == "BLENDER_RENDER_TIMEOUT"
        assert timeout_exc.value.status_code == status.HTTP_504_GATEWAY_TIMEOUT


def test_blender_api_status_and_plan_endpoints(client: TestClient) -> None:
    status_res = client.get("/api/v1/engines/blender/status")
    assert status_res.status_code == status.HTTP_200_OK
    status_data = status_res.json()
    assert isinstance(status_data["available"], bool)
    assert status_data["worker_script_exists"] is True

    plan_res = client.post(
        "/api/v1/engines/blender/black-hole/plan",
        json={"job_id": "plan-01", "render_profile": "preview", "frame_end": 1},
    )
    assert plan_res.status_code == status.HTTP_200_OK
    plan_data = plan_res.json()
    assert plan_data["scene_spec"]["scene_id"] == "plan-01"
    assert "--background" in plan_data["command_preview"]

    if not status_data["available"]:
        render_res = client.post(
            "/api/v1/engines/blender/black-hole/render",
            json={"job_id": "no-blender-01"},
        )
        assert render_res.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
        assert render_res.json()["code"] == "BLENDER_NOT_AVAILABLE"
