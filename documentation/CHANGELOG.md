# Changelog

All notable changes to KNOWVERSE SCIENCE ENGINE are recorded here.

## [0.1.0] — Phase 1: Repository Foundation (2026-12-30)

### Added
- Local Git repository (`main`) and Python 3.12 virtual environment setup instructions.
- `pyproject.toml` specifying Python `>=3.12`, minimal FastAPI/Pydantic/Uvicorn runtime deps, and Pytest/HTTPX dev deps.
- `.gitignore` and `.env.example` with safe defaults and no secrets or absolute paths.
- FastAPI application factory (`backend/app/main.py`) with lifespan logging, CORS middleware, and `X-Request-ID` tracing.
- Health endpoints (`GET /health`, `GET /api/v1/health`) and root metadata endpoint (`GET /`).
- Environment-based Pydantic Settings (`backend/app/core/config.py`) with prefix and relative path validation.
- Text and JSON logging formatter (`backend/app/core/logging.py`).
- Structured exception class and consistent JSON error handlers (`backend/app/core/exceptions.py`).
- Strict Pydantic v2 schemas (`backend/app/schemas/`): `ProjectSchema`, `SceneSchema`, `SceneTiming`, `SceneTransition`, `ProjectResolution`, `AssetReference`, `ScientificDisclosure`, and shared enums.
- Pytest suite (`backend/tests/`) covering health/root endpoints, request IDs, error envelopes, config validation, JSON logging, and valid/invalid project and scene schemas.
- Project documentation (`README.md`, `ARCHITECTURE.md`, `BLUEPRINT_COMPARISON.md`, `DECISIONS.md`, `DEPENDENCIES.md`, `KNOWN_ISSUES.md`, `PHASE_1_REPORT.md`).
