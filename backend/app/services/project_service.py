"""Project and Scene Manager service layer."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import status
from pydantic import ValidationError

from backend.app.core.exceptions import KnowverseError
from backend.app.repositories.project_repository import ProjectRepository, StoredProject
from backend.app.schemas.common import AssetReference, ErrorDetail, utc_now
from backend.app.schemas.project import ProjectSchema
from backend.app.schemas.project_api import (
    ProjectCreateRequest,
    ProjectResponse,
    ProjectRevisionInfo,
    ProjectSummary,
    ProjectUpdateRequest,
    ProjectValidationReport,
    SceneCreateRequest,
    SceneReorderRequest,
    SceneUpdateRequest,
    ValidationIssue,
)
from backend.app.schemas.scene import SceneSchema, SceneTiming


def _to_response(stored: StoredProject) -> ProjectResponse:
    return ProjectResponse(
        revision=stored.revision,
        total_duration_seconds=stored.project.total_duration_seconds,
        aspect_ratio_label=stored.project.resolution.aspect_ratio_label,
        project=stored.project,
    )


def _to_summary(stored: StoredProject) -> ProjectSummary:
    project = stored.project
    return ProjectSummary(
        project_id=project.project_id,
        name=project.name,
        output_mode=project.output_mode,
        subject_family=project.subject_family,
        topic=project.topic,
        status=project.status,
        render_profile=project.render_profile,
        schema_version=project.schema_version,
        revision=stored.revision,
        scene_count=len(project.scenes),
        asset_count=len(project.assets),
        total_duration_seconds=project.total_duration_seconds,
        updated_at=project.updated_at,
    )


def _next_timestamp(project: ProjectSchema) -> datetime:
    now = utc_now()
    return max(now, project.created_at, project.updated_at)


def _validation_error(message: str, exc: ValidationError) -> KnowverseError:
    details = [
        ErrorDetail(
            field=".".join(str(part) for part in err.get("loc", ())),
            issue=str(err.get("msg", "Invalid value")),
        )
        for err in exc.errors()
    ]
    return KnowverseError(
        message,
        code="PROJECT_VALIDATION_FAILED",
        status_code=status.HTTP_400_BAD_REQUEST,
        details=details,
    )


def _reflow_scenes(ordered_scenes: list[SceneSchema], *, start_at: float = 0.0) -> list[SceneSchema]:
    """Assign contiguous order indices (0..n-1) and contiguous start timestamps."""
    cursor = round(start_at, 6)
    rebuilt: list[SceneSchema] = []
    for index, scene in enumerate(ordered_scenes):
        timing = scene.timing.model_copy(update={"start_seconds": cursor})
        rebuilt.append(scene.model_copy(update={"order": index, "timing": timing}))
        cursor = timing.end_seconds
    return rebuilt


class ProjectService:
    """Coordinates project lifecycle, scene sequencing, asset refs, and validation."""

    def __init__(self, repository: ProjectRepository) -> None:
        self.repository = repository

    # ------------------------------------------------------------------
    # Project CRUD & versioning
    # ------------------------------------------------------------------

    def create_project(self, payload: ProjectCreateRequest) -> ProjectResponse:
        now = utc_now()
        try:
            project = ProjectSchema(
                project_id=payload.project_id,
                name=payload.name,
                description=payload.description,
                output_mode=payload.output_mode,
                subject_family=payload.subject_family,
                topic=payload.topic,
                render_profile=payload.render_profile,
                resolution=payload.resolution,
                scenes=payload.scenes,
                assets=payload.assets,
                scientific_disclosure=payload.scientific_disclosure,
                tags=payload.tags,
                created_at=now,
                updated_at=now,
            )
        except ValidationError as exc:
            raise _validation_error("Project creation payload is invalid.", exc) from exc

        stored = self.repository.create(project, reason="Initial project creation")
        return _to_response(stored)

    def list_projects(self) -> list[ProjectSummary]:
        return [_to_summary(item) for item in self.repository.list_all()]

    def get_project(self, project_id: str) -> ProjectResponse:
        return _to_response(self.repository.load(project_id))

    def update_project(self, project_id: str, payload: ProjectUpdateRequest) -> ProjectResponse:
        stored = self.repository.load(project_id)
        updates = payload.model_dump(exclude_unset=True, exclude={"change_note"})
        if not updates:
            raise KnowverseError(
                "No project fields provided to update.",
                code="EMPTY_UPDATE",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        updates["updated_at"] = _next_timestamp(stored.project)
        updated_project = self._validate_project_update(stored.project, updates)
        saved = self.repository.save(updated_project, reason=payload.change_note)
        return _to_response(saved)

    def delete_project(self, project_id: str) -> None:
        self.repository.delete(project_id)

    def list_revisions(self, project_id: str) -> list[ProjectRevisionInfo]:
        return self.repository.load(project_id).revisions

    def get_revision(self, project_id: str, revision: int) -> ProjectSchema:
        return self.repository.load_revision(project_id, revision)

    # ------------------------------------------------------------------
    # Scene management, ordering & durations
    # ------------------------------------------------------------------

    def list_scenes(self, project_id: str) -> list[SceneSchema]:
        stored = self.repository.load(project_id)
        return sorted(stored.project.scenes, key=lambda scene: scene.order)

    def add_scene(self, project_id: str, payload: SceneCreateRequest) -> ProjectResponse:
        stored = self.repository.load(project_id)
        existing_scenes = sorted(stored.project.scenes, key=lambda s: s.order)

        if any(scene.scene_id == payload.scene_id for scene in existing_scenes):
            raise KnowverseError(
                f"Scene '{payload.scene_id}' already exists in project '{project_id}'.",
                code="SCENE_ALREADY_EXISTS",
                status_code=status.HTTP_409_CONFLICT,
            )

        insert_index = len(existing_scenes) if payload.order is None else payload.order
        if insert_index > len(existing_scenes):
            raise KnowverseError(
                f"Scene order {insert_index} is out of range (valid: 0 to {len(existing_scenes)}).",
                code="INVALID_SCENE_ORDER",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        default_start = (
            existing_scenes[insert_index - 1].timing.end_seconds if insert_index > 0 else 0.0
        )
        fps = payload.fps if payload.fps is not None else stored.project.resolution.fps

        try:
            new_scene = SceneSchema(
                scene_id=payload.scene_id,
                order=insert_index,
                title=payload.title,
                description=payload.description,
                template_id=payload.template_id,
                template_parameters=payload.template_parameters,
                timing=SceneTiming(
                    start_seconds=(
                        payload.start_seconds
                        if payload.start_seconds is not None
                        else default_start
                    ),
                    duration_seconds=payload.duration_seconds,
                    fps=fps,
                ),
                transition_in=payload.transition_in,
                transition_out=payload.transition_out,
                narration_text=payload.narration_text,
                labels=payload.labels,
                asset_refs=payload.asset_refs,
                scientific_disclosure=payload.scientific_disclosure,
            )
        except ValidationError as exc:
            raise _validation_error("Scene configuration is invalid.", exc) from exc

        updated_list = [*existing_scenes[:insert_index], new_scene, *existing_scenes[insert_index:]]
        if payload.recompute_timeline:
            updated_list = _reflow_scenes(updated_list)
        else:
            updated_list = [
                scene.model_copy(update={"order": idx})
                for idx, scene in enumerate(updated_list)
            ]

        updated_project = self._validate_project_update(
            stored.project,
            {"scenes": updated_list, "updated_at": _next_timestamp(stored.project)},
        )
        saved = self.repository.save(updated_project, reason=f"Added scene '{payload.scene_id}'")
        return _to_response(saved)

    def update_scene(
        self,
        project_id: str,
        scene_id: str,
        payload: SceneUpdateRequest,
    ) -> ProjectResponse:
        stored = self.repository.load(project_id)
        scenes = sorted(stored.project.scenes, key=lambda s: s.order)
        target_index = next(
            (idx for idx, scene in enumerate(scenes) if scene.scene_id == scene_id),
            None,
        )
        if target_index is None:
            raise KnowverseError(
                f"Scene '{scene_id}' was not found in project '{project_id}'.",
                code="SCENE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        raw_updates = payload.model_dump(exclude_unset=True, exclude={"recompute_timeline"})
        if not raw_updates:
            raise KnowverseError(
                "No scene fields provided to update.",
                code="EMPTY_UPDATE",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        current = scenes[target_index]
        timing_updates: dict[str, Any] = {}
        for field_name in ("start_seconds", "duration_seconds", "fps"):
            if field_name in raw_updates:
                timing_updates[field_name] = raw_updates.pop(field_name)

        try:
            merged_data = current.model_dump()
            merged_data.update(raw_updates)
            if timing_updates:
                merged_timing = current.timing.model_dump()
                merged_timing.update(timing_updates)
                merged_data["timing"] = SceneTiming.model_validate(merged_timing)
            updated_scene = SceneSchema.model_validate(merged_data)
        except ValidationError as exc:
            raise _validation_error(f"Updated scene '{scene_id}' is invalid.", exc) from exc

        scenes[target_index] = updated_scene
        if payload.recompute_timeline and ("duration_seconds" in timing_updates or "start_seconds" in timing_updates):
            start_anchor = scenes[0].timing.start_seconds
            scenes = _reflow_scenes(scenes, start_at=start_anchor)

        updated_project = self._validate_project_update(
            stored.project,
            {"scenes": scenes, "updated_at": _next_timestamp(stored.project)},
        )
        saved = self.repository.save(updated_project, reason=f"Updated scene '{scene_id}'")
        return _to_response(saved)

    def delete_scene(
        self,
        project_id: str,
        scene_id: str,
        *,
        recompute_timeline: bool = True,
    ) -> ProjectResponse:
        stored = self.repository.load(project_id)
        scenes = sorted(stored.project.scenes, key=lambda s: s.order)
        remaining = [scene for scene in scenes if scene.scene_id != scene_id]
        if len(remaining) == len(scenes):
            raise KnowverseError(
                f"Scene '{scene_id}' was not found in project '{project_id}'.",
                code="SCENE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        if remaining:
            if recompute_timeline:
                remaining = _reflow_scenes(remaining)
            else:
                remaining = [
                    scene.model_copy(update={"order": idx})
                    for idx, scene in enumerate(remaining)
                ]

        updated_project = self._validate_project_update(
            stored.project,
            {"scenes": remaining, "updated_at": _next_timestamp(stored.project)},
        )
        saved = self.repository.save(updated_project, reason=f"Deleted scene '{scene_id}'")
        return _to_response(saved)

    def reorder_scenes(
        self,
        project_id: str,
        payload: SceneReorderRequest,
    ) -> ProjectResponse:
        stored = self.repository.load(project_id)
        scene_map = {scene.scene_id: scene for scene in stored.project.scenes}

        if len(payload.scene_ids) != len(set(payload.scene_ids)):
            raise KnowverseError(
                "scene_ids must not contain duplicates.",
                code="INVALID_SCENE_ORDER",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if set(payload.scene_ids) != set(scene_map.keys()):
            raise KnowverseError(
                "scene_ids must match the exact set of scenes in the project.",
                code="INVALID_SCENE_ORDER",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        ordered = [scene_map[scene_id] for scene_id in payload.scene_ids]
        if payload.recompute_timeline:
            ordered = _reflow_scenes(ordered)
        else:
            ordered = [
                scene.model_copy(update={"order": idx})
                for idx, scene in enumerate(ordered)
            ]

        updated_project = self._validate_project_update(
            stored.project,
            {"scenes": ordered, "updated_at": _next_timestamp(stored.project)},
        )
        saved = self.repository.save(updated_project, reason="Reordered scenes")
        return _to_response(saved)

    # ------------------------------------------------------------------
    # Asset references
    # ------------------------------------------------------------------

    def add_asset(self, project_id: str, asset: AssetReference) -> ProjectResponse:
        stored = self.repository.load(project_id)
        if any(existing.asset_id == asset.asset_id for existing in stored.project.assets):
            raise KnowverseError(
                f"Asset '{asset.asset_id}' already exists in project '{project_id}'.",
                code="ASSET_ALREADY_EXISTS",
                status_code=status.HTTP_409_CONFLICT,
            )
        updated_project = self._validate_project_update(
            stored.project,
            {
                "assets": [*stored.project.assets, asset],
                "updated_at": _next_timestamp(stored.project),
            },
        )
        saved = self.repository.save(updated_project, reason=f"Added asset '{asset.asset_id}'")
        return _to_response(saved)

    def remove_asset(self, project_id: str, asset_id: str) -> ProjectResponse:
        stored = self.repository.load(project_id)
        remaining = [asset for asset in stored.project.assets if asset.asset_id != asset_id]
        if len(remaining) == len(stored.project.assets):
            raise KnowverseError(
                f"Asset '{asset_id}' was not found in project '{project_id}'.",
                code="ASSET_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        updated_project = self._validate_project_update(
            stored.project,
            {"assets": remaining, "updated_at": _next_timestamp(stored.project)},
        )
        saved = self.repository.save(updated_project, reason=f"Removed asset '{asset_id}'")
        return _to_response(saved)

    # ------------------------------------------------------------------
    # Validation & readiness checks
    # ------------------------------------------------------------------

    def validate_project(self, project_id: str) -> ProjectValidationReport:
        stored = self.repository.load(project_id)
        project = stored.project
        issues: list[ValidationIssue] = []

        if not project.scenes:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    code="NO_SCENES",
                    message="Project has no scenes yet.",
                )
            )
        else:
            ordered = sorted(project.scenes, key=lambda s: s.order)
            if ordered[0].timing.start_seconds > 0.0:
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        code="LEADING_GAP",
                        message=f"First scene starts at {ordered[0].timing.start_seconds}s instead of 0.0s.",
                        target=ordered[0].scene_id,
                    )
                )
            for prev_scene, curr_scene in zip(ordered, ordered[1:]):
                gap = round(curr_scene.timing.start_seconds - prev_scene.timing.end_seconds, 6)
                if gap > 0.0:
                    issues.append(
                        ValidationIssue(
                            severity="warning",
                            code="TIMELINE_GAP",
                            message=(
                                f"Gap of {gap}s between '{prev_scene.scene_id}' and '{curr_scene.scene_id}'."
                            ),
                            target=curr_scene.scene_id,
                        )
                    )
            for scene in ordered:
                if scene.timing.fps != project.resolution.fps:
                    issues.append(
                        ValidationIssue(
                            severity="info",
                            code="FPS_MISMATCH",
                            message=(
                                f"Scene fps ({scene.timing.fps}) differs from project fps ({project.resolution.fps})."
                            ),
                            target=scene.scene_id,
                        )
                    )
                if scene.scientific_disclosure and not scene.scientific_disclosure.reviewed:
                    issues.append(
                        ValidationIssue(
                            severity="warning",
                            code="SCENE_DISCLOSURE_UNREVIEWED",
                            message="Scene scientific disclosure has not been marked reviewed.",
                            target=scene.scene_id,
                        )
                    )

        if not project.scientific_disclosure.reviewed:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    code="PROJECT_DISCLOSURE_UNREVIEWED",
                    message="Project scientific disclosure has not been marked reviewed.",
                )
            )

        all_assets = [*project.assets]
        for scene in project.scenes:
            all_assets.extend(scene.asset_refs)
        for asset in all_assets:
            if not asset.commercial_use_allowed:
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        code="ASSET_COMMERCIAL_USE_UNVERIFIED",
                        message=(
                            f"Asset '{asset.asset_id}' ({asset.license_name}) is not cleared for commercial use."
                        ),
                        target=asset.asset_id,
                    )
                )

        is_valid = all(issue.severity != "error" for issue in issues)
        return ProjectValidationReport(
            project_id=project.project_id,
            revision=stored.revision,
            schema_version=project.schema_version,
            is_valid=is_valid,
            scene_count=len(project.scenes),
            total_duration_seconds=project.total_duration_seconds,
            issues=issues,
        )

    def _validate_project_update(
        self,
        project: ProjectSchema,
        updates: dict[str, Any],
    ) -> ProjectSchema:
        merged = project.model_dump()
        merged.update(updates)
        try:
            return ProjectSchema.model_validate(merged)
        except ValidationError as exc:
            raise _validation_error("Project update violates schema rules.", exc) from exc
