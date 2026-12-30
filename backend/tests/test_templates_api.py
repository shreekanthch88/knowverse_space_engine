"""Integration tests for Phase 3 Scientific Template Framework REST APIs."""

from __future__ import annotations

from fastapi import status
from fastapi.testclient import TestClient


def test_list_and_filter_templates(client: TestClient) -> None:
    res = client.get("/api/v1/templates")
    assert res.status_code == status.HTTP_200_OK
    items = res.json()
    assert len(items) >= 1
    assert any(item["template_id"] == "astronomy/black_hole_basic" for item in items)

    filtered = client.get("/api/v1/templates", params={"subject_family": "astronomy", "tag": "poc"})
    assert filtered.status_code == status.HTTP_200_OK
    assert [i["template_id"] for i in filtered.json()] == ["astronomy/black_hole_basic"]

    biology = client.get("/api/v1/templates", params={"subject_family": "biology"})
    assert biology.status_code == status.HTTP_200_OK
    assert {i["template_id"] for i in biology.json()} == {
        "biology/cell_structure",
        "biology/dna_helix",
    }

    empty = client.get("/api/v1/templates", params={"subject_family": "earth_science"})
    assert empty.status_code == status.HTTP_200_OK
    assert empty.json() == []


def test_get_manifest_and_versions(client: TestClient) -> None:
    versions_res = client.get("/api/v1/templates/astronomy/black_hole_basic/versions")
    assert versions_res.status_code == status.HTTP_200_OK
    assert versions_res.json() == ["1.0.0"]

    manifest_res = client.get("/api/v1/templates/astronomy/black_hole_basic")
    assert manifest_res.status_code == status.HTTP_200_OK
    data = manifest_res.json()
    assert data["template_id"] == "astronomy/black_hole_basic"
    assert data["version"] == "1.0.0"
    assert data["scientific_disclosure"]["representation_level"] == "approximate_simulation"
    assert len(data["parameters"]) == 8

    missing = client.get("/api/v1/templates/astronomy/unknown")
    assert missing.status_code == status.HTTP_404_NOT_FOUND
    assert missing.json()["code"] == "TEMPLATE_NOT_FOUND"


def test_configure_template_valid_and_invalid(client: TestClient) -> None:
    ok = client.post(
        "/api/v1/templates/astronomy/black_hole_basic/configure",
        json={
            "render_profile": "standard",
            "parameters": {
                "mass_solar": 100.0,
                "show_spacetime_grid": False,
                "camera_preset": "equatorial_glide",
            },
        },
    )
    assert ok.status_code == status.HTTP_200_OK
    body = ok.json()
    assert body["render_profile"] == "standard"
    assert body["validated_parameters"]["mass_solar"] == 100.0
    assert body["validated_parameters"]["show_spacetime_grid"] is False
    assert body["scene_config"]["visual_elements"]["spacetime_grid"]["enabled"] is False
    assert body["scene_config"]["camera"]["suggested_resolution"] == {"width": 1080, "height": 1920}

    bad = client.post(
        "/api/v1/templates/astronomy/black_hole_basic/configure",
        json={
            "parameters": {
                "mass_solar": 0.5,
                "unexpected_param": 123,
            }
        },
    )
    assert bad.status_code == status.HTTP_400_BAD_REQUEST
    assert bad.json()["code"] == "INVALID_TEMPLATE_PARAMETERS"
    fields = {item["field"] for item in bad.json()["details"]}
    assert fields == {"mass_solar", "unexpected_param"}
