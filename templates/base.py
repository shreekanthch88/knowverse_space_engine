"""Common interface for all reusable scientific templates."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from fastapi import status

from backend.app.core.exceptions import KnowverseError
from backend.app.schemas.common import ErrorDetail, RenderProfile
from backend.app.schemas.template import (
    TemplateConfigurationResult,
    TemplateManifest,
    validate_parameter_value,
)


class ScientificTemplate(ABC):
    """Abstract contract separating scientific configuration from rendering engines.

    Templates accept validated parameter dictionaries and emit pure declarative
    scene configuration dicts. They must NOT import Blender (`bpy`), FFmpeg, or UI layers.
    """

    def __init__(self, manifest: TemplateManifest) -> None:
        self.manifest = manifest

    @property
    def template_id(self) -> str:
        return self.manifest.template_id

    @property
    def version(self) -> str:
        return self.manifest.version

    def validate_parameters(self, raw_parameters: dict[str, Any]) -> dict[str, Any]:
        """Apply defaults, reject unknown fields, and validate every parameter value."""
        spec_map = {spec.name: spec for spec in self.manifest.parameters}
        errors: list[ErrorDetail] = []

        for key in raw_parameters:
            if key not in spec_map:
                errors.append(
                    ErrorDetail(
                        field=key,
                        issue=f"unknown parameter for template '{self.template_id}'",
                    )
                )

        resolved: dict[str, Any] = {}
        for name, spec in spec_map.items():
            if name in raw_parameters:
                candidate = raw_parameters[name]
                if candidate is None:
                    errors.append(
                        ErrorDetail(field=name, issue="parameter value must not be null")
                    )
                    continue
                try:
                    resolved[name] = validate_parameter_value(spec, candidate)
                except ValueError as exc:
                    errors.append(ErrorDetail(field=name, issue=str(exc)))
            elif spec.required:
                errors.append(
                    ErrorDetail(field=name, issue="required parameter is missing")
                )
            else:
                resolved[name] = spec.default

        if errors:
            raise KnowverseError(
                f"Invalid parameters for template '{self.template_id}' v{self.version}.",
                code="INVALID_TEMPLATE_PARAMETERS",
                status_code=status.HTTP_400_BAD_REQUEST,
                details=errors,
            )

        return resolved

    @abstractmethod
    def build_scene_config(
        self,
        parameters: dict[str, Any],
        *,
        render_profile: RenderProfile = RenderProfile.PREVIEW,
    ) -> dict[str, Any]:
        """Build engine-agnostic declarative scene configuration data."""

    def configure(
        self,
        raw_parameters: dict[str, Any],
        *,
        render_profile: RenderProfile = RenderProfile.PREVIEW,
    ) -> TemplateConfigurationResult:
        """Validate inputs and produce a reproducible configuration payload."""
        if render_profile not in self.manifest.supported_render_profiles:
            raise KnowverseError(
                f"Render profile '{render_profile.value}' is not supported by template '{self.template_id}'.",
                code="UNSUPPORTED_RENDER_PROFILE",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        validated = self.validate_parameters(raw_parameters)
        scene_config = self.build_scene_config(validated, render_profile=render_profile)
        return TemplateConfigurationResult(
            template_id=self.template_id,
            version=self.version,
            subject_family=self.manifest.subject_family,
            render_profile=render_profile,
            validated_parameters=validated,
            scientific_disclosure=self.manifest.scientific_disclosure,
            scene_config=scene_config,
        )


class DeclarativeManifestTemplate(ScientificTemplate):
    """Fallback wrapper for manifest-only templates discovered without Python code."""

    def build_scene_config(
        self,
        parameters: dict[str, Any],
        *,
        render_profile: RenderProfile = RenderProfile.PREVIEW,
    ) -> dict[str, Any]:
        return {
            "mode": "declarative_manifest_only",
            "template_id": self.template_id,
            "version": self.version,
            "render_profile": render_profile.value,
            "parameters": dict(parameters),
            "labels": list(self.manifest.labels),
        }
