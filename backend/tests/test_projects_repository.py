"""Unit tests for versioned JSON ProjectRepository."""

from __future__ import annotations

from pathlib import Path

import pytest

from backend.app.core.exceptions import KnowverseError
from backend.app.repositories.project_repository import ProjectRepository
from backend.app.schemas import ProjectSchema, SubjectFamily


def _make_project(project_id: str = "bh-demo", name: str = "Black Hole Demo") -> ProjectSchema:
    return ProjectSchema(
        project_id=project_id,
        name=name,
        subject_family=SubjectFamily.ASTRONOMY,
        topic="Black Holes",
    )


def test_create_load_save_revisions_and_delete(tmp_path: Path) -> None:
    repo = ProjectRepository(base_dir=tmp_path / "projects")
    project = _make_project()

    stored_v1 = repo.create(project, reason="Initial creation")
    assert stored_v1.revision == 1
    assert len(stored_v1.revisions) == 1
    assert (tmp_path / "projects" / "bh-demo" / "project.json").is_file()
    assert (tmp_path / "projects" / "bh-demo" / "history" / "v0001.json").is_file()

    updated = stored_v1.project.model_copy(update={"name": "Black Hole Demo v2"})
    stored_v2 = repo.save(updated, reason="Renamed project")
    assert stored_v2.revision == 2
    assert len(stored_v2.revisions) == 2

    # Revision 1 snapshot remains immutable
    snap_v1 = repo.load_revision("bh-demo", 1)
    assert snap_v1.name == "Black Hole Demo"
    snap_v2 = repo.load_revision("bh-demo", 2)
    assert snap_v2.name == "Black Hole Demo v2"

    loaded = repo.load("bh-demo")
    assert loaded.revision == 2
    assert loaded.project.name == "Black Hole Demo v2"

    listing = repo.list_all()
    assert [item.project.project_id for item in listing] == ["bh-demo"]

    repo.delete("bh-demo")
    assert not repo.exists("bh-demo")


def test_duplicate_create_and_missing_load_errors(tmp_path: Path) -> None:
    repo = ProjectRepository(base_dir=tmp_path / "projects")
    project = _make_project("dup-proj")
    repo.create(project)

    with pytest.raises(KnowverseError) as dup_exc:
        repo.create(project)
    assert dup_exc.value.code == "PROJECT_ALREADY_EXISTS"
    assert dup_exc.value.status_code == 409

    with pytest.raises(KnowverseError) as missing_exc:
        repo.load("does-not-exist")
    assert missing_exc.value.code == "PROJECT_NOT_FOUND"
    assert missing_exc.value.status_code == 404

    with pytest.raises(KnowverseError) as rev_exc:
        repo.load_revision("dup-proj", 99)
    assert rev_exc.value.code == "REVISION_NOT_FOUND"
    assert rev_exc.value.status_code == 404


@pytest.mark.parametrize("bad_id", ["../escape", "a/b", "CON", "bad id", ""])
def test_invalid_project_ids_blocked(tmp_path: Path, bad_id: str) -> None:
    repo = ProjectRepository(base_dir=tmp_path / "projects")
    with pytest.raises(KnowverseError) as exc_info:
        repo.exists(bad_id)
    assert exc_info.value.code == "INVALID_PROJECT_ID"
    assert exc_info.value.status_code == 400


def test_corrupt_json_surfaces_controlled_error(tmp_path: Path) -> None:
    repo = ProjectRepository(base_dir=tmp_path / "projects")
    project_dir = tmp_path / "projects" / "broken"
    project_dir.mkdir(parents=True)
    (project_dir / "project.json").write_text("{not-valid-json", encoding="utf-8")

    with pytest.raises(KnowverseError) as exc_info:
        repo.load("broken")
    assert exc_info.value.code == "PROJECT_STORAGE_CORRUPT"
    assert exc_info.value.status_code == 500
