"""Phase 12 end-to-end workflow integration test across all modules."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from fastapi import status
from fastapi.testclient import TestClient

from engines.blender.scene_translator import (
    attach_black_hole_animation,
    build_black_hole_scene_spec,
)
from scene_builder.animation_manager import AnimationController, ScenePlaybackTiming


def test_full_project_template_scene_overlay_plan_job_qc_workflow(client: TestClient) -> None:
    # 1. Health & toolchain probes
    health = client.get("/health")
    assert health.status_code == status.HTTP_200_OK
    assert health.json()["status"] == "ok"

    blender_status = client.get("/api/v1/engines/blender/status").json()
    ffmpeg_status = client.get("/api/v1/engines/composition/status").json()

    # 2. Discover & configure templates
    templates = client.get("/api/v1/templates").json()
    assert len(templates) == 8

    bh_cfg = client.post(
        "/api/v1/templates/astronomy/black_hole_basic/configure",
        json={"render_profile": "preview", "parameters": {"mass_solar": 10.0}},
    )
    assert bh_cfg.status_code == status.HTTP_200_OK
    ss_cfg = client.post(
        "/api/v1/templates/astronomy/solar_system/configure",
        json={"render_profile": "preview", "parameters": {"planet_count": 4}},
    )
    assert ss_cfg.status_code == status.HTTP_200_OK

    # 3. Create project & add configured scenes
    proj = client.post(
        "/api/v1/projects",
        json={
            "project_id": "e2e-science-demo",
            "name": "E2E Science Video Demo",
            "output_mode": "cinematic_educational_video",
            "subject_family": "astronomy",
            "topic": "Black Holes & Orbits",
            "render_profile": "preview",
            "resolution": {"width": 1080, "height": 1920, "fps": 30},
            "scientific_disclosure": bh_cfg.json()["scientific_disclosure"],
        },
    )
    assert proj.status_code == status.HTTP_201_CREATED

    s1 = client.post(
        "/api/v1/projects/e2e-science-demo/scenes",
        json={
            "scene_id": "bh-scene",
            "title": "Black Hole Overview",
            "duration_seconds": 10.0,
            "template_id": "astronomy/black_hole_basic",
            "template_parameters": bh_cfg.json()["validated_parameters"],
            "narration_text": "An illustrative model of a non-rotating black hole.",
        },
    )
    assert s1.status_code == status.HTTP_201_CREATED

    s2 = client.post(
        "/api/v1/projects/e2e-science-demo/scenes",
        json={
            "scene_id": "ss-scene",
            "title": "Inner Solar System",
            "duration_seconds": 8.0,
            "template_id": "astronomy/solar_system",
            "template_parameters": ss_cfg.json()["validated_parameters"],
            "transition_in": {"transition_type": "cross_dissolve", "duration_seconds": 1.0},
        },
    )
    assert s2.status_code == status.HTTP_201_CREATED
    assert s2.json()["total_duration_seconds"] == 18.0

    # 4. Build Blender SceneSpec plan & verify deterministic animation attachment
    bh_plan = client.post(
        "/api/v1/engines/blender/black-hole/plan",
        json={"job_id": "e2e-bh-plan", "render_profile": "preview", "frame_end": 1},
    )
    assert bh_plan.status_code == status.HTTP_200_OK
    base_spec = build_black_hole_scene_spec(bh_cfg.json()["scene_config"], scene_id="e2e-bh-anim")
    anim_spec = attach_black_hole_animation(base_spec, duration_seconds=2.0, fps=24)
    assert anim_spec.render.frame_end == 48
    assert anim_spec.camera_animation is not None

    timing = ScenePlaybackTiming(fps=24, duration_seconds=2.0)
    ctrl = AnimationController(timing)
    assert ctrl.sample_playback([])[0]["frame"] == 1

    # 5. Generate & validate 2D SVG overlay
    svg_res = client.get(
        "/api/v1/engines/motion-graphics/black-hole/overlay",
        params={"width": 540, "height": 960},
    )
    assert svg_res.status_code == status.HTTP_200_OK
    root = ET.fromstring(svg_res.text)
    assert root.attrib["viewBox"] == "0 0 540 960"

    # 6. Build FFmpeg dry-run composition plan (9:16 preview)
    comp_plan = client.post(
        "/api/v1/engines/composition/plan",
        json={
            "composition_id": "e2e-comp",
            "title": "E2E Video",
            "clips": [
                {
                    "clip_id": "c1",
                    "source_path": "renders/bh.mp4",
                    "order": 0,
                    "duration_seconds": 10.0,
                    "transition_out": "cross_dissolve",
                    "transition_duration_seconds": 1.0,
                },
                {
                    "clip_id": "c2",
                    "source_path": "renders/ss.mp4",
                    "order": 1,
                    "duration_seconds": 8.0,
                },
            ],
        },
    )
    assert comp_plan.status_code == status.HTTP_200_OK
    assert comp_plan.json()["expected_duration_seconds"] == 17.0
    assert comp_plan.json()["aspect_ratio_label"] == "9:16"
    assert comp_plan.json()["ffmpeg_available"] == ffmpeg_status["ffmpeg_available"]

    # 7. Render job queue lifecycle (cloud blocked; local reflects honest host status)
    cloud_block = client.post(
        "/api/v1/rendering/jobs",
        json={"job_id": "e2e-cloud-denied", "adapter_id": "cloud_optional"},
    )
    assert cloud_block.status_code == status.HTTP_403_FORBIDDEN

    local_job = client.post(
        "/api/v1/rendering/jobs",
        json={
            "job_id": "e2e-local-01",
            "project_id": "e2e-science-demo",
            "adapter_id": "local_blender",
            "render_profile": "preview",
        },
    )
    assert local_job.status_code == status.HTTP_201_CREATED
    dispatched = client.post("/api/v1/rendering/jobs/e2e-local-01/dispatch")
    assert dispatched.status_code == status.HTTP_200_OK
    if not blender_status["available"]:
        assert dispatched.json()["status"] == "failed"
        assert dispatched.json()["last_error_code"] in {"BLENDER_NOT_AVAILABLE", "MISSING_SCENE_SPEC"}

    # 8. Quality Control report keeps scientific review separate
    qc = client.post("/api/v1/qc/projects/e2e-science-demo/review", json={})
    assert qc.status_code == status.HTTP_200_OK
    qc_data = qc.json()
    assert qc_data["scientific_review_status"] == "human_review_required"
    assert qc_data["overall_release_ready"] is False
    assert "do NOT certify scientific accuracy" in qc_data["scientific_accuracy_note"]

    # 9. Revision history & validation
    revs = client.get("/api/v1/projects/e2e-science-demo/revisions")
    assert revs.status_code == status.HTTP_200_OK
    assert len(revs.json()) == 3
    val = client.get("/api/v1/projects/e2e-science-demo/validate")
    assert val.status_code == status.HTTP_200_OK
    assert val.json()["is_valid"] is True

    # 10. Clean deletion
    assert client.delete("/api/v1/projects/e2e-science-demo").status_code == status.HTTP_204_NO_CONTENT
