# KNOWVERSE SCIENCE ENGINE

**Brand:** KNOWVERSE  
**Tagline:** *EXPLORE BEYOND THE KNOWN.*

Independent scientific animation and cinematic educational video production platform.

> **Project Boundary:** This repository is completely independent. It does **not** modify, copy, import, or depend on the Cinematic Skills repository (`https://github.com/Moh4696/cinematic-skill`).

---

## Current Status

**Phase 2 — Project and Scene Manager** (implemented and verified; pending owner review and approval before Phase 3).

Implemented so far:
- **Phase 1 — Foundation:** Python 3.12+ isolated environment, FastAPI skeleton, Pydantic Settings (`.env.example`), text/JSON logging, consistent JSON error handling with `X-Request-ID`, strict Pydantic v2 project/scene schemas, and health endpoints.
- **Phase 2 — Project & Scene Manager:** Versioned JSON file persistence with atomic writes and immutable revision snapshots (`history/v0001.json`, ...), project CRUD, scene insertion/update/deletion/reordering with automatic contiguous timeline reflow, asset licensing reference CRUD, project validation diagnostics, and REST APIs under `/api/v1/projects`.

**Not yet implemented (planned for later phases):** scientific template framework/registry (Phase 3), Blender 3D rendering (Phase 4), animation/camera controller (Phase 5), 2D motion graphics (Phase 6), FFmpeg composition (Phase 7), rendering infrastructure (Phase 8), media QC (Phase 9), React dashboard (Phase 10), template library (Phase 11), and final release packaging (Phase 12).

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

## Repository Structure (Through Phase 2)

Folders are created progressively as each phase requires them — no empty placeholder trees.

```text
knowverse_science_engine/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI factory & entry point
│   │   ├── api/                 # API routers, dependencies, health & project routes
│   │   ├── core/                # Config, logging, exceptions & error handlers
│   │   ├── repositories/        # Atomic, versioned JSON project repository
│   │   ├── schemas/             # Pydantic project, scene & API request/response schemas
│   │   └── services/            # Project & scene manager service layer
│   └── tests/                   # Pytest fixtures, API, repository & schema tests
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
| 1 | Repository Foundation | Approved (`phase-1-foundation`) |
| 2 | Project and Scene Manager | In review (awaiting owner approval) |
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
