"""Shared pytest fixtures for backend tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    """Isolated settings instance using a temporary projects directory."""
    return Settings(
        environment="testing",
        debug=False,
        log_level="DEBUG",
        log_format="text",
        api_prefix="/api/v1",
        projects_dir=tmp_path / "projects",
        assets_dir=tmp_path / "assets",
        renders_dir=tmp_path / "renders",
        exports_dir=tmp_path / "exports",
    )


@pytest.fixture()
def client(test_settings: Settings) -> TestClient:
    """FastAPI TestClient configured with isolated test settings."""
    app = create_app(settings=test_settings)
    with TestClient(app) as test_client:
        yield test_client
