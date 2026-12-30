# KNOWVERSE SCIENCE ENGINE

**Brand:** KNOWVERSE  
**Tagline:** *EXPLORE BEYOND THE KNOWN.*

Independent scientific animation and cinematic educational video production platform.

> **Project Boundary:** This repository is completely independent. It does **not** modify, copy, import, or depend on the Cinematic Skills repository (`https://github.com/Moh4696/cinematic-skill`).

---

## Current Status

**Phase 1 — Repository Foundation** (implemented; pending owner review and approval before Phase 2).

Phase 1 provides only the tested foundation:
- Python 3.12+ isolated environment & `pyproject.toml`
- FastAPI application skeleton with root metadata and `/health` endpoints
- Environment-based configuration (`.env.example`, Pydantic Settings)
- Structured logging and consistent JSON error handling with `X-Request-ID`
- Strict Pydantic v2 schemas for projects, scenes, timing, transitions, asset licensing references, and scientific disclosure metadata
- Pytest test suite verifying API endpoints, configuration, logging, error handling, and schema validation
- Baseline architecture, blueprint comparison, dependency, decision, changelog, and known-issues documentation

**Not yet implemented (planned for later phases):** Blender 3D rendering, scientific simulation engines, 2D motion graphics, FFmpeg composition, Remotion evaluation, cloud rendering, React dashboard, or production template library.

---

## Prerequisites

- Python **3.12+** (verified with Python 3.12.10 on Windows)
- Git

---

## Quick Setup (Windows PowerShell)

```powershell
# 1. Create and activate an isolated Python 3.12 virtual environment
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install the project and development dependencies
python -m pip install -e ".[dev]"

# 3. Copy the environment configuration example (optional; safe defaults apply)
Copy-Item .env.example .env
```

On macOS/Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
cp .env.example .env
```

---

## Running the Backend Locally

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Verify the endpoints:
- Service metadata: `http://127.0.0.1:8000/`
- Health check: `http://127.0.0.1:8000/health`
- Versioned health check: `http://127.0.0.1:8000/api/v1/health`
- Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

---

## Running Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Repository Structure (Phase 1)

Folders are created progressively as each phase requires them — no empty placeholder trees.

```text
knowverse_science_engine/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI factory & entry point
│   │   ├── api/                 # API routers and health endpoint
│   │   ├── core/                # Config, logging, exceptions & error handlers
│   │   └── schemas/             # Pydantic project, scene & shared schemas
│   └── tests/                   # Pytest fixtures, API tests & schema tests
├── documentation/               # Architecture, roadmap, ADRs, reports & logs
├── .env.example                 # Safe sample environment variables
├── .gitignore
├── pyproject.toml               # Python metadata, deps & pytest config
└── README.md
```

---

## 12-Phase Roadmap

| Phase | Name | Status |
|---|---|---|
| 1 | Repository Foundation | In review (awaiting owner approval) |
| 2 | Project and Scene Manager | Pending |
| 3 | Scientific Template Framework | Pending |
| 4 | Blender 3D Engine | Pending |
| 5 | Animation and Camera Controller | Pending |
| 6 | 2D Motion Graphics Engine | Pending |
| 7 | Cinematic Video Composition | Pending |
| 8 | Rendering Infrastructure | Pending |
| 9 | Quality Control | Pending |
| 10 | React Production Dashboard | Pending |
| 11 | Scientific Template Library | Pending |
| 12 | Final Integration and Release | Pending |

See [documentation/ARCHITECTURE.md](documentation/ARCHITECTURE.md) for the full modular destination architecture and governance rules.

---

## License

TBD — to be selected by the project owner (recorded in [documentation/DECISIONS.md](documentation/DECISIONS.md)).
