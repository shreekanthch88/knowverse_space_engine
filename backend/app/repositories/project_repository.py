"""Versioned JSON repository for KNOWVERSE projects."""

from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

from fastapi import status
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from backend.app.core.exceptions import KnowverseError
from backend.app.core.logging import get_logger
from backend.app.schemas.common import ErrorDetail, utc_now
from backend.app.schemas.project import ProjectSchema
from backend.app.schemas.project_api import ProjectRevisionInfo

logger = get_logger("repositories.project")

_SAFE_ID_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$")
_WINDOWS_RESERVED = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


class _ProjectMetadata(BaseModel):
    """Internal revision index persisted beside each project.json file."""

    model_config = ConfigDict(extra="forbid")

    project_id: str
    revision: int = Field(..., ge=1)
    revisions: list[ProjectRevisionInfo] = Field(default_factory=list)


@dataclass(frozen=True)
class StoredProject:
    """Loaded project schema paired with its persisted revision metadata."""

    project: ProjectSchema
    revision: int
    revisions: list[ProjectRevisionInfo]


def _atomic_write_text(target: Path, content: str) -> None:
    """Write UTF-8 text atomically using a temporary file in the same directory."""
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=target.parent,
        prefix=f".{target.name}.",
        suffix=".tmp",
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


class ProjectRepository:
    """Stores projects as versioned JSON files with immutable revision snapshots.

    Layout per project:
        <base_dir>/<project_id>/project.json
        <base_dir>/<project_id>/metadata.json
        <base_dir>/<project_id>/history/v0001.json
    """

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = Path(base_dir).resolve()

    def _validate_project_id(self, project_id: str) -> str:
        if (
            not _SAFE_ID_PATTERN.match(project_id)
            or ".." in project_id
            or project_id.upper() in _WINDOWS_RESERVED
        ):
            raise KnowverseError(
                f"Invalid project_id '{project_id}'.",
                code="INVALID_PROJECT_ID",
                status_code=status.HTTP_400_BAD_REQUEST,
                details=[
                    ErrorDetail(
                        field="project_id",
                        issue="must match ^[a-zA-Z0-9][a-zA-Z0-9._-]*$ and not be reserved",
                    )
                ],
            )
        return project_id

    def _project_dir(self, project_id: str) -> Path:
        safe_id = self._validate_project_id(project_id)
        candidate = (self.base_dir / safe_id).resolve()
        if not candidate.is_relative_to(self.base_dir) or candidate == self.base_dir:
            raise KnowverseError(
                "Invalid project storage path.",
                code="INVALID_PROJECT_ID",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return candidate

    def _project_file(self, project_dir: Path) -> Path:
        return project_dir / "project.json"

    def _metadata_file(self, project_dir: Path) -> Path:
        return project_dir / "metadata.json"

    def _revision_file(self, project_dir: Path, revision: int) -> Path:
        return project_dir / "history" / f"v{revision:04d}.json"

    def exists(self, project_id: str) -> bool:
        return self._project_file(self._project_dir(project_id)).is_file()

    def create(self, project: ProjectSchema, *, reason: str = "Initial project creation") -> StoredProject:
        project_dir = self._project_dir(project.project_id)
        if self._project_file(project_dir).exists():
            raise KnowverseError(
                f"Project '{project.project_id}' already exists.",
                code="PROJECT_ALREADY_EXISTS",
                status_code=status.HTTP_409_CONFLICT,
            )
        return self._persist_revision(
            project_dir=project_dir,
            project=project,
            next_revision=1,
            previous_revisions=[],
            reason=reason,
        )

    def save(self, project: ProjectSchema, *, reason: str = "Updated project") -> StoredProject:
        existing = self.load(project.project_id)
        project_dir = self._project_dir(project.project_id)
        return self._persist_revision(
            project_dir=project_dir,
            project=project,
            next_revision=existing.revision + 1,
            previous_revisions=existing.revisions,
            reason=reason,
        )

    def _persist_revision(
        self,
        *,
        project_dir: Path,
        project: ProjectSchema,
        next_revision: int,
        previous_revisions: list[ProjectRevisionInfo],
        reason: str,
    ) -> StoredProject:
        project_json = project.model_dump_json(indent=2)
        rev_entry = ProjectRevisionInfo(
            revision=next_revision,
            schema_version=project.schema_version,
            saved_at=utc_now(),
            reason=reason,
        )
        revisions = [*previous_revisions, rev_entry]
        metadata = _ProjectMetadata(
            project_id=project.project_id,
            revision=next_revision,
            revisions=revisions,
        )

        # Write immutable history snapshot first, then active project.json, then metadata.json
        _atomic_write_text(self._revision_file(project_dir, next_revision), project_json)
        _atomic_write_text(self._project_file(project_dir), project_json)
        _atomic_write_text(
            self._metadata_file(project_dir),
            metadata.model_dump_json(indent=2),
        )
        logger.info(
            "Saved project=%s revision=%d reason=%s",
            project.project_id,
            next_revision,
            reason,
        )
        return StoredProject(project=project, revision=next_revision, revisions=revisions)

    def load(self, project_id: str) -> StoredProject:
        project_dir = self._project_dir(project_id)
        project_file = self._project_file(project_dir)
        if not project_file.is_file():
            raise KnowverseError(
                f"Project '{project_id}' was not found.",
                code="PROJECT_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        project = self._read_project_json(project_file, project_id)
        metadata = self._read_metadata(project_dir, project)
        return StoredProject(
            project=project,
            revision=metadata.revision,
            revisions=metadata.revisions,
        )

    def load_revision(self, project_id: str, revision: int) -> ProjectSchema:
        if revision < 1:
            raise KnowverseError(
                "Revision number must be >= 1.",
                code="INVALID_REVISION",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        project_dir = self._project_dir(project_id)
        if not self._project_file(project_dir).is_file():
            raise KnowverseError(
                f"Project '{project_id}' was not found.",
                code="PROJECT_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        rev_file = self._revision_file(project_dir, revision)
        if not rev_file.is_file():
            raise KnowverseError(
                f"Revision {revision} for project '{project_id}' was not found.",
                code="REVISION_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return self._read_project_json(rev_file, project_id)

    def list_all(self) -> list[StoredProject]:
        if not self.base_dir.is_dir():
            return []
        items: list[StoredProject] = []
        for entry in sorted(self.base_dir.iterdir()):
            if not entry.is_dir():
                continue
            project_file = self._project_file(entry)
            if not project_file.is_file():
                continue
            project = self._read_project_json(project_file, entry.name)
            metadata = self._read_metadata(entry, project)
            items.append(
                StoredProject(
                    project=project,
                    revision=metadata.revision,
                    revisions=metadata.revisions,
                )
            )
        items.sort(key=lambda item: item.project.updated_at, reverse=True)
        return items

    def delete(self, project_id: str) -> None:
        project_dir = self._project_dir(project_id)
        if not self._project_file(project_dir).is_file():
            raise KnowverseError(
                f"Project '{project_id}' was not found.",
                code="PROJECT_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        shutil.rmtree(project_dir)
        logger.info("Deleted project=%s", project_id)

    def _read_project_json(self, path: Path, project_id: str) -> ProjectSchema:
        try:
            raw = path.read_text(encoding="utf-8")
            return ProjectSchema.model_validate_json(raw)
        except (OSError, json.JSONDecodeError, ValidationError) as exc:
            raise KnowverseError(
                f"Stored data for project '{project_id}' is invalid or unreadable.",
                code="PROJECT_STORAGE_CORRUPT",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                details=[ErrorDetail(field=path.name, issue=str(exc))],
            ) from exc

    def _read_metadata(self, project_dir: Path, project: ProjectSchema) -> _ProjectMetadata:
        meta_file = self._metadata_file(project_dir)
        if not meta_file.is_file():
            return _ProjectMetadata(
                project_id=project.project_id,
                revision=1,
                revisions=[
                    ProjectRevisionInfo(
                        revision=1,
                        schema_version=project.schema_version,
                        saved_at=project.updated_at,
                        reason="Recovered metadata",
                    )
                ],
            )
        try:
            return _ProjectMetadata.model_validate_json(meta_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, ValidationError) as exc:
            raise KnowverseError(
                f"Revision metadata for project '{project.project_id}' is invalid.",
                code="PROJECT_METADATA_CORRUPT",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                details=[ErrorDetail(field="metadata.json", issue=str(exc))],
            ) from exc
