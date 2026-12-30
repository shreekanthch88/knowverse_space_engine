# Dependency Record

Pinned versions verified in the Phase 1 `.venv` (Python 3.12.10, Windows).

## Direct Runtime Dependencies (`pyproject.toml`)

| Package | Constraint | Installed Version | Purpose |
|---|---|---|---|
| `fastapi` | `>=0.115.0,<1.0.0` | `0.170.4` | REST API framework, dependency injection, OpenAPI documentation. |
| `uvicorn` | `>=0.32.0,<1.0.0` | `0.58.0` | Lightweight ASGI server for running FastAPI locally (no `[standard]` extras). |
| `pydantic` | `>=2.9.0,<3.0.0` | `2.14.4` | Strict data validation and JSON schema generation for projects/scenes. |
| `pydantic-settings` | `>=2.6.0,<3.0.0` | `2.16.4` | Environment-variable and `.env`-based configuration management. |

## Direct Development Dependencies (`pyproject.toml` `[project.optional-dependencies].dev`)

| Package | Constraint | Installed Version | Purpose |
|---|---|---|---|
| `pytest` | `>=8.3.0,<9.0.0` | `8.4.2` | Automated unit and API test execution. |
| `httpx` | `>=0.27.0,<1.0.0` | `0.29.0` | Used by Starlette/FastAPI `TestClient` for in-process HTTP testing (see note in `KNOWN_ISSUES.md` regarding `httpx2` deprecation warning). |

## Verified Transitive Dependencies (`pip freeze`)
- `annotated-doc==0.0.7`
- `annotated-types==0.9.0`
- `anyio==4.17.0`
- `certifi==2026.11.20`
- `click==8.5.1`
- `colorama==0.4.6`
- `h11==0.16.0`
- `httpcore==1.0.9`
- `idna==3.22`
- `iniconfig==2.3.1`
- `opentelemetry-api==1.46.2`
- `packaging==26.4`
- `pluggy==1.7.0`
- `pydantic_core==2.50.5`
- `Pygments==2.21.1`
- `python-dotenv==1.2.5`
- `starlette==1.11.2`
- `typing-inspection==0.4.5`
- `typing_extensions==4.16.0`

## Deferred External Tools (Not Installed in Phase 1)
- **Blender** — Phase 4+
- **FFmpeg** — Phase 7+
- **Node.js / React / Vite / TypeScript** — Phase 10
- **Remotion** — Optional evaluation after first working pipeline
- **NumPy / SciPy** — Only when justified by scientific simulation modules
