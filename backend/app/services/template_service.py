"""Scientific Template Manager: registration, discovery, versioning, and configuration."""

from __future__ import annotations

import importlib
import inspect
import json
from pathlib import Path
from typing import Any

from fastapi import status
from pydantic import ValidationError

from backend.app.core.exceptions import KnowverseError
from backend.app.core.logging import get_logger
from backend.app.schemas.common import ErrorDetail, RenderProfile, SubjectFamily
from backend.app.schemas.template import (
    TemplateConfigurationResult,
    TemplateManifest,
    TemplateSummary,
)
from templates.base import DeclarativeManifestTemplate, ScientificTemplate

logger = get_logger("services.templates")


def _semver_key(version: str) -> tuple[int, int, int]:
    parts = version.split(".")
    return (int(parts[0]), int(parts[1]), int(parts[2]))


def _to_summary(template: ScientificTemplate) -> TemplateSummary:
    manifest = template.manifest
    return TemplateSummary(
        template_id=manifest.template_id,
        version=manifest.version,
        name=manifest.name,
        description=manifest.description,
        subject_family=manifest.subject_family,
        representation_level=manifest.scientific_disclosure.representation_level.value,
        parameter_count=len(manifest.parameters),
        recommended_duration_seconds=manifest.recommended_duration_seconds,
        tags=list(manifest.tags),
    )


def _load_entrypoint(manifest: TemplateManifest) -> ScientificTemplate:
    entrypoint = manifest.entrypoint
    if not entrypoint:
        return DeclarativeManifestTemplate(manifest)

    if ":" not in entrypoint:
        raise KnowverseError(
            f"Invalid entrypoint '{entrypoint}' in template '{manifest.template_id}'.",
            code="INVALID_TEMPLATE_ENTRYPOINT",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    module_name, class_name = entrypoint.split(":", 1)
    if not module_name.startswith("templates."):
        raise KnowverseError(
            f"Template entrypoint module '{module_name}' must reside under 'templates.'.",
            code="UNSAFE_TEMPLATE_ENTRYPOINT",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    try:
        module = importlib.import_module(module_name)
        cls = getattr(module, class_name)
    except (ImportError, AttributeError) as exc:
        raise KnowverseError(
            f"Failed to load entrypoint '{entrypoint}' for template '{manifest.template_id}'.",
            code="TEMPLATE_LOAD_FAILED",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details=[ErrorDetail(field="entrypoint", issue=str(exc))],
        ) from exc

    if not inspect.isclass(cls) or not issubclass(cls, ScientificTemplate) or cls is ScientificTemplate:
        raise KnowverseError(
            f"Entrypoint '{entrypoint}' must reference a concrete subclass of ScientificTemplate.",
            code="INVALID_TEMPLATE_CLASS",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return cls(manifest)


class TemplateManager:
    """In-memory versioned registry with filesystem discovery for scientific templates."""

    def __init__(self) -> None:
        # Maps template_id -> {version -> ScientificTemplate}
        self._registry: dict[str, dict[str, ScientificTemplate]] = {}

    def register(self, template: ScientificTemplate) -> None:
        """Register a ScientificTemplate instance keyed by (template_id, version)."""
        if not isinstance(template, ScientificTemplate):
            raise TypeError("template must be an instance of ScientificTemplate")
        versions = self._registry.setdefault(template.template_id, {})
        if template.version in versions:
            raise KnowverseError(
                f"Template '{template.template_id}' version '{template.version}' is already registered.",
                code="TEMPLATE_ALREADY_REGISTERED",
                status_code=status.HTTP_409_CONFLICT,
            )
        versions[template.version] = template
        logger.info(
            "Registered template id=%s version=%s",
            template.template_id,
            template.version,
        )

    def discover_from_directory(self, templates_dir: Path) -> int:
        """Scan `templates_dir` recursively for `manifest.json` files and register them."""
        base_dir = Path(templates_dir).resolve()
        if not base_dir.is_dir():
            logger.warning("Templates directory does not exist: %s", base_dir)
            return 0

        loaded_count = 0
        for manifest_path in sorted(base_dir.rglob("manifest.json")):
            try:
                raw_data = json.loads(manifest_path.read_text(encoding="utf-8"))
                manifest = TemplateManifest.model_validate(raw_data)
            except (OSError, json.JSONDecodeError, ValidationError) as exc:
                raise KnowverseError(
                    f"Invalid template manifest at '{manifest_path.name}'.",
                    code="INVALID_TEMPLATE_MANIFEST",
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    details=[ErrorDetail(field=str(manifest_path.parent.name), issue=str(exc))],
                ) from exc

            template = _load_entrypoint(manifest)
            self.register(template)
            loaded_count += 1

        return loaded_count

    def list_templates(
        self,
        *,
        subject_family: SubjectFamily | None = None,
        tag: str | None = None,
        all_versions: bool = False,
    ) -> list[TemplateSummary]:
        """List discovered/registered templates with optional filters."""
        results: list[TemplateSummary] = []
        tag_filter = tag.strip().lower() if tag else None

        for template_id in sorted(self._registry.keys()):
            version_map = self._registry[template_id]
            ordered_versions = sorted(version_map.keys(), key=_semver_key, reverse=True)
            selected_versions = ordered_versions if all_versions else [ordered_versions[0]]

            for version in selected_versions:
                template = version_map[version]
                manifest = template.manifest
                if subject_family is not None and manifest.subject_family != subject_family:
                    continue
                if tag_filter and tag_filter not in {t.lower() for t in manifest.tags}:
                    continue
                results.append(_to_summary(template))

        return results

    def list_versions(self, template_id: str) -> list[str]:
        """Return available semantic versions for a template ID, newest first."""
        version_map = self._registry.get(template_id)
        if not version_map:
            raise KnowverseError(
                f"Template '{template_id}' was not found.",
                code="TEMPLATE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return sorted(version_map.keys(), key=_semver_key, reverse=True)

    def get_template(self, template_id: str, *, version: str | None = None) -> ScientificTemplate:
        """Fetch a registered template by ID and optional semantic version."""
        version_map = self._registry.get(template_id)
        if not version_map:
            raise KnowverseError(
                f"Template '{template_id}' was not found.",
                code="TEMPLATE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        if version is None:
            latest_version = max(version_map.keys(), key=_semver_key)
            return version_map[latest_version]
        template = version_map.get(version)
        if template is None:
            raise KnowverseError(
                f"Version '{version}' for template '{template_id}' was not found.",
                code="TEMPLATE_VERSION_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return template

    def get_manifest(self, template_id: str, *, version: str | None = None) -> TemplateManifest:
        return self.get_template(template_id, version=version).manifest

    def configure_template(
        self,
        template_id: str,
        parameters: dict[str, Any],
        *,
        version: str | None = None,
        render_profile: RenderProfile = RenderProfile.PREVIEW,
    ) -> TemplateConfigurationResult:
        template = self.get_template(template_id, version=version)
        return template.configure(parameters, render_profile=render_profile)
