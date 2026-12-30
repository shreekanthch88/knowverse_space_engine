"""REST API routes for Project and Scene management (Phase 2)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status

from backend.app.api.deps import get_project_service
from backend.app.schemas.common import AssetReference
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
)
from backend.app.schemas.scene import SceneSchema
from backend.app.services.project_service import ProjectService

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project",
)
async def create_project(
    payload: ProjectCreateRequest,
    service: ProjectService = Depends(get_project_service),
) -> ProjectResponse:
    return service.create_project(payload)


@router.get(
    "",
    response_model=list[ProjectSummary],
    summary="List all projects",
)
async def list_projects(
    service: ProjectService = Depends(get_project_service),
) -> list[ProjectSummary]:
    return service.list_projects()


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Load a project by ID",
)
async def get_project(
    project_id: str,
    service: ProjectService = Depends(get_project_service),
) -> ProjectResponse:
    return service.get_project(project_id)


@router.patch(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Update project settings",
)
async def update_project(
    project_id: str,
    payload: ProjectUpdateRequest,
    service: ProjectService = Depends(get_project_service),
) -> ProjectResponse:
    return service.update_project(project_id, payload)


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a project",
)
async def delete_project(
    project_id: str,
    service: ProjectService = Depends(get_project_service),
) -> Response:
    service.delete_project(project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{project_id}/revisions",
    response_model=list[ProjectRevisionInfo],
    summary="List saved revisions for a project",
)
async def list_project_revisions(
    project_id: str,
    service: ProjectService = Depends(get_project_service),
) -> list[ProjectRevisionInfo]:
    return service.list_revisions(project_id)


@router.get(
    "/{project_id}/revisions/{revision}",
    response_model=ProjectSchema,
    summary="Load a specific project revision snapshot",
)
async def get_project_revision(
    project_id: str,
    revision: int,
    service: ProjectService = Depends(get_project_service),
) -> ProjectSchema:
    return service.get_revision(project_id, revision)


@router.get(
    "/{project_id}/validate",
    response_model=ProjectValidationReport,
    summary="Validate project consistency, timing, licensing, and scientific review status",
)
async def validate_project(
    project_id: str,
    service: ProjectService = Depends(get_project_service),
) -> ProjectValidationReport:
    return service.validate_project(project_id)


@router.get(
    "/{project_id}/scenes",
    response_model=list[SceneSchema],
    summary="List ordered scenes for a project",
)
async def list_scenes(
    project_id: str,
    service: ProjectService = Depends(get_project_service),
) -> list[SceneSchema]:
    return service.list_scenes(project_id)


@router.post(
    "/{project_id}/scenes",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a scene to a project",
)
async def add_scene(
    project_id: str,
    payload: SceneCreateRequest,
    service: ProjectService = Depends(get_project_service),
) -> ProjectResponse:
    return service.add_scene(project_id, payload)


@router.put(
    "/{project_id}/scenes/order",
    response_model=ProjectResponse,
    summary="Reorder all scenes in a project",
)
async def reorder_scenes(
    project_id: str,
    payload: SceneReorderRequest,
    service: ProjectService = Depends(get_project_service),
) -> ProjectResponse:
    return service.reorder_scenes(project_id, payload)


@router.patch(
    "/{project_id}/scenes/{scene_id}",
    response_model=ProjectResponse,
    summary="Update a scene configuration or timing",
)
async def update_scene(
    project_id: str,
    scene_id: str,
    payload: SceneUpdateRequest,
    service: ProjectService = Depends(get_project_service),
) -> ProjectResponse:
    return service.update_scene(project_id, scene_id, payload)


@router.delete(
    "/{project_id}/scenes/{scene_id}",
    response_model=ProjectResponse,
    summary="Remove a scene from a project",
)
async def delete_scene(
    project_id: str,
    scene_id: str,
    recompute_timeline: bool = Query(default=True),
    service: ProjectService = Depends(get_project_service),
) -> ProjectResponse:
    return service.delete_scene(
        project_id,
        scene_id,
        recompute_timeline=recompute_timeline,
    )


@router.post(
    "/{project_id}/assets",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Attach an asset reference with licensing metadata to a project",
)
async def add_asset(
    project_id: str,
    asset: AssetReference,
    service: ProjectService = Depends(get_project_service),
) -> ProjectResponse:
    return service.add_asset(project_id, asset)


@router.delete(
    "/{project_id}/assets/{asset_id}",
    response_model=ProjectResponse,
    summary="Remove an asset reference from a project",
)
async def remove_asset(
    project_id: str,
    asset_id: str,
    service: ProjectService = Depends(get_project_service),
) -> ProjectResponse:
    return service.remove_asset(project_id, asset_id)
