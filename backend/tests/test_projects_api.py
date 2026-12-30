"""Integration tests for Phase 2 Project & Scene Manager REST APIs."""

from __future__ import annotations

from fastapi import status
from fastapi.testclient import TestClient


def _create_sample_project(client: TestClient, project_id: str = "bh-poc") -> dict:
    payload = {
        "project_id": project_id,
        "name": "Black Hole Visualisation PoC",
        "description": "Illustrative Schwarzschild-inspired scene sequence.",
        "output_mode": "cinematic_educational_video",
        "subject_family": "astronomy",
        "topic": "Black Holes",
        "render_profile": "preview",
        "resolution": {"width": 1080, "height": 1920, "fps": 30},
        "tags": ["poc", "black-hole"],
    }
    response = client.post("/api/v1/projects", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    return response.json()


def test_project_crud_and_revision_history(client: TestClient) -> None:
    created = _create_sample_project(client)
    assert created["revision"] == 1
    assert created["aspect_ratio_label"] == "9:16"
    assert created["total_duration_seconds"] == 0.0

    # Duplicate create -> 409
    dup = client.post(
        "/api/v1/projects",
        json={
            "project_id": "bh-poc",
            "name": "Duplicate",
            "subject_family": "astronomy",
            "topic": "Black Holes",
        },
    )
    assert dup.status_code == status.HTTP_409_CONFLICT
    assert dup.json()["code"] == "PROJECT_ALREADY_EXISTS"

    # List projects
    listing = client.get("/api/v1/projects")
    assert listing.status_code == status.HTTP_200_OK
    assert len(listing.json()) == 1
    assert listing.json()[0]["project_id"] == "bh-poc"

    # Update project settings -> revision 2
    patched = client.patch(
        "/api/v1/projects/bh-poc",
        json={
            "name": "Black Hole PoC (Updated)",
            "status": "ready",
            "change_note": "Marked ready for Phase 3",
        },
    )
    assert patched.status_code == status.HTTP_200_OK
    assert patched.json()["revision"] == 2
    assert patched.json()["project"]["name"] == "Black Hole PoC (Updated)"
    assert patched.json()["project"]["status"] == "ready"

    # Revisions endpoint
    revs = client.get("/api/v1/projects/bh-poc/revisions")
    assert revs.status_code == status.HTTP_200_OK
    assert len(revs.json()) == 2
    assert revs.json()[1]["reason"] == "Marked ready for Phase 3"

    rev_1 = client.get("/api/v1/projects/bh-poc/revisions/1")
    assert rev_1.status_code == status.HTTP_200_OK
    assert rev_1.json()["name"] == "Black Hole Visualisation PoC"

    # Empty patch -> 400
    empty_patch = client.patch("/api/v1/projects/bh-poc", json={})
    assert empty_patch.status_code == status.HTTP_400_BAD_REQUEST
    assert empty_patch.json()["code"] == "EMPTY_UPDATE"

    # Delete project -> 204
    deleted = client.delete("/api/v1/projects/bh-poc")
    assert deleted.status_code == status.HTTP_204_NO_CONTENT
    assert client.get("/api/v1/projects/bh-poc").status_code == status.HTTP_404_NOT_FOUND


def test_scene_lifecycle_ordering_durations_and_reflow(client: TestClient) -> None:
    _create_sample_project(client, "bh-scenes")

    # Add 3 scenes sequentially; start_seconds computed contiguously
    r1 = client.post(
        "/api/v1/projects/bh-scenes/scenes",
        json={
            "scene_id": "intro",
            "title": "Space-Time Grid Intro",
            "duration_seconds": 8.0,
            "labels": ["Curved Space-Time (Illustrative)"],
        },
    )
    assert r1.status_code == status.HTTP_201_CREATED

    r2 = client.post(
        "/api/v1/projects/bh-scenes/scenes",
        json={
            "scene_id": "disk",
            "title": "Accretion Disk",
            "duration_seconds": 12.0,
            "template_id": "astronomy/black_hole",
            "transition_in": {"transition_type": "cross_dissolve", "duration_seconds": 1.0},
        },
    )
    assert r2.status_code == status.HTTP_201_CREATED

    r3 = client.post(
        "/api/v1/projects/bh-scenes/scenes",
        json={
            "scene_id": "orbit",
            "title": "Orbiting Trajectory",
            "duration_seconds": 10.0,
        },
    )
    assert r3.status_code == status.HTTP_201_CREATED
    assert r3.json()["total_duration_seconds"] == 30.0

    # Insert scene at order=1; subsequent scenes shift and reflow
    inserted = client.post(
        "/api/v1/projects/bh-scenes/scenes",
        json={
            "scene_id": "hook",
            "title": "Opening Hook",
            "order": 1,
            "duration_seconds": 5.0,
        },
    )
    assert inserted.status_code == status.HTTP_201_CREATED
    scenes = inserted.json()["project"]["scenes"]
    assert [s["scene_id"] for s in scenes] == ["intro", "hook", "disk", "orbit"]
    assert [s["timing"]["start_seconds"] for s in scenes] == [0.0, 8.0, 13.0, 25.0]
    assert inserted.json()["total_duration_seconds"] == 35.0

    # Update duration of 'hook' from 5s -> 7s; timeline reflows automatically
    updated = client.patch(
        "/api/v1/projects/bh-scenes/scenes/hook",
        json={"duration_seconds": 7.0},
    )
    assert updated.status_code == status.HTTP_200_OK
    scenes = updated.json()["project"]["scenes"]
    assert [s["timing"]["start_seconds"] for s in scenes] == [0.0, 8.0, 15.0, 27.0]
    assert updated.json()["total_duration_seconds"] == 37.0

    # Reject invalid reorder (missing/duplicate scene IDs)
    bad_order = client.put(
        "/api/v1/projects/bh-scenes/scenes/order",
        json={"scene_ids": ["intro", "intro", "disk", "orbit"]},
    )
    assert bad_order.status_code == status.HTTP_400_BAD_REQUEST
    assert bad_order.json()["code"] == "INVALID_SCENE_ORDER"

    # Valid reorder
    reordered = client.put(
        "/api/v1/projects/bh-scenes/scenes/order",
        json={"scene_ids": ["hook", "intro", "orbit", "disk"]},
    )
    assert reordered.status_code == status.HTTP_200_OK
    scenes = reordered.json()["project"]["scenes"]
    assert [s["scene_id"] for s in scenes] == ["hook", "intro", "orbit", "disk"]
    assert [s["order"] for s in scenes] == [0, 1, 2, 3]
    assert [s["timing"]["start_seconds"] for s in scenes] == [0.0, 7.0, 15.0, 25.0]

    # Delete a scene with timeline reflow
    removed = client.delete("/api/v1/projects/bh-scenes/scenes/intro")
    assert removed.status_code == status.HTTP_200_OK
    scenes = removed.json()["project"]["scenes"]
    assert [s["scene_id"] for s in scenes] == ["hook", "orbit", "disk"]
    assert [s["timing"]["start_seconds"] for s in scenes] == [0.0, 7.0, 17.0]
    assert removed.json()["total_duration_seconds"] == 29.0

    # List scenes endpoint
    listed = client.get("/api/v1/projects/bh-scenes/scenes")
    assert listed.status_code == status.HTTP_200_OK
    assert [s["scene_id"] for s in listed.json()] == ["hook", "orbit", "disk"]


def test_assets_and_validation_report(client: TestClient) -> None:
    _create_sample_project(client, "bh-validate")

    # Initial empty project validation report flags no scenes + unreviewed disclosure
    report = client.get("/api/v1/projects/bh-validate/validate")
    assert report.status_code == status.HTTP_200_OK
    codes = {issue["code"] for issue in report.json()["issues"]}
    assert report.json()["is_valid"] is True
    assert "NO_SCENES" in codes
    assert "PROJECT_DISCLOSURE_UNREVIEWED" in codes

    # Attach an asset without commercial clearance
    asset_payload = {
        "asset_id": "ambient-track-01",
        "name": "Deep Space Drone",
        "asset_type": "music",
        "source": "https://example.org/drone",
        "creator": "Demo Artist",
        "license_name": "CC-BY-NC 4.0",
        "commercial_use_allowed": False,
        "modification_allowed": True,
    }
    added = client.post("/api/v1/projects/bh-validate/assets", json=asset_payload)
    assert added.status_code == status.HTTP_201_CREATED
    assert len(added.json()["project"]["assets"]) == 1

    # Duplicate asset -> 409
    dup = client.post("/api/v1/projects/bh-validate/assets", json=asset_payload)
    assert dup.status_code == status.HTTP_409_CONFLICT
    assert dup.json()["code"] == "ASSET_ALREADY_EXISTS"

    # Add a scene with leading gap and different fps to verify diagnostics
    scene_res = client.post(
        "/api/v1/projects/bh-validate/scenes",
        json={
            "scene_id": "scene-gap",
            "title": "Delayed Scene",
            "start_seconds": 2.0,
            "duration_seconds": 5.0,
            "fps": 24,
            "recompute_timeline": False,
        },
    )
    assert scene_res.status_code == status.HTTP_201_CREATED

    report2 = client.get("/api/v1/projects/bh-validate/validate")
    assert report2.status_code == status.HTTP_200_OK
    codes2 = {issue["code"] for issue in report2.json()["issues"]}
    assert "LEADING_GAP" in codes2
    assert "FPS_MISMATCH" in codes2
    assert "ASSET_COMMERCIAL_USE_UNVERIFIED" in codes2

    # Remove asset
    removed = client.delete("/api/v1/projects/bh-validate/assets/ambient-track-01")
    assert removed.status_code == status.HTTP_200_OK
    assert removed.json()["project"]["assets"] == []
