"""Tests for health, root metadata, configuration, logging, and error handling."""

from __future__ import annotations

import json
import logging

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app.core.config import Settings
from backend.app.core.exceptions import KnowverseError
from backend.app.core.logging import JsonLogFormatter
from backend.app.main import create_app
from backend.app.schemas.common import ErrorDetail


def test_health_endpoint_root(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "ok"
    assert data["app_name"] == "KNOWVERSE SCIENCE ENGINE"
    assert data["brand"] == "KNOWVERSE"
    assert data["version"] == "0.1.0"
    assert data["environment"] == "testing"
    assert data["phase"] == "phase_1_foundation"
    assert "timestamp" in data
    assert "X-Request-ID" in response.headers


def test_health_endpoint_versioned(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["status"] == "ok"


def test_root_metadata_endpoint(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["brand"] == "KNOWVERSE"
    assert data["tagline"] == "EXPLORE BEYOND THE KNOWN."
    assert data["api_prefix"] == "/api/v1"
    assert data["health_endpoint"] == "/health"


def test_request_id_echoed_from_header(client: TestClient) -> None:
    response = client.get("/health", headers={"X-Request-ID": "trace-abc-123"})
    assert response.status_code == status.HTTP_200_OK
    assert response.headers["X-Request-ID"] == "trace-abc-123"


def test_not_found_returns_consistent_error_envelope(client: TestClient) -> None:
    response = client.get("/does-not-exist", headers={"X-Request-ID": "err-404"})
    assert response.status_code == status.HTTP_404_NOT_FOUND
    data = response.json()
    assert data["error"] is True
    assert data["code"] == "HTTP_404"
    assert data["request_id"] == "err-404"
    assert isinstance(data["details"], list)


def test_custom_knowverse_error_handler() -> None:
    app = create_app(settings=Settings(environment="testing"))

    @app.get("/test-domain-error")
    async def trigger_domain_error() -> None:
        raise KnowverseError(
            "Invalid project configuration.",
            code="PROJECT_INVALID",
            status_code=status.HTTP_400_BAD_REQUEST,
            details=[ErrorDetail(field="project_id", issue="contains unsupported characters")],
        )

    with TestClient(app) as client:
        response = client.get("/test-domain-error", headers={"X-Request-ID": "err-domain"})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        data = response.json()
        assert data["error"] is True
        assert data["code"] == "PROJECT_INVALID"
        assert data["message"] == "Invalid project configuration."
        assert data["request_id"] == "err-domain"
        assert data["details"] == [
            {"field": "project_id", "issue": "contains unsupported characters"}
        ]


def test_settings_env_override_and_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("KNOWVERSE_PORT", "9090")
    monkeypatch.setenv("KNOWVERSE_LOG_FORMAT", "json")
    monkeypatch.setenv("KNOWVERSE_API_PREFIX", "/api/v2/")
    cfg = Settings(_env_file=None)
    assert cfg.port == 9090
    assert cfg.log_format == "json"
    assert cfg.api_prefix == "/api/v2"

    with pytest.raises(ValidationError):
        Settings(_env_file=None, api_prefix="api/v1")

    with pytest.raises(ValidationError):
        Settings(_env_file=None, projects_dir="../escape")


def test_json_log_formatter_produces_valid_json() -> None:
    formatter = JsonLogFormatter()
    record = logging.LogRecord(
        name="knowverse.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="hello %s",
        args=("world",),
        exc_info=None,
    )
    record.request_id = "req-001"
    parsed = json.loads(formatter.format(record))
    assert parsed["level"] == "INFO"
    assert parsed["logger"] == "knowverse.test"
    assert parsed["message"] == "hello world"
    assert parsed["request_id"] == "req-001"
    assert "timestamp" in parsed
