# KNOWVERSE SCIENCE ENGINE

**Brand:** KNOWVERSE  
**Tagline:** *EXPLORE BEYOND THE KNOWN.*

Independent scientific animation and cinematic educational video production platform.

> **Project Boundary:** This repository is completely independent. It does **not** modify, copy, import, or depend on the Cinematic Skills repository (`https://github.com/Moh4696/cinematic-skill`).

---

## Current Status

**All 12 phases implemented — Pre-Release Alpha `v0.1.0-alpha.1` (honestly retaining open live Blender, live FFmpeg, human scientific review, and license decisions — see [documentation/RELEASE_CHECKLIST.md](documentation/RELEASE_CHECKLIST.md)).**

Implemented so far:
- **Phase 1 — Foundation:** Python 3.12+ isolated environment, FastAPI skeleton, Pydantic Settings, logging, JSON error handling, Pydantic project/scene schemas, health endpoints.
- **Phase 2 — Project & Scene Manager:** Versioned JSON repository, project CRUD, scene ordering/timeline reflow, asset licensing refs, validation report, `/api/v1/projects`.
- **Phase 3 — Scientific Template Framework:** `TemplateManifest`, `ScientificTemplate` ABC, versioned `TemplateManager`, `/api/v1/templates`.
- **Phase 4 — Blender 3D Engine (Partial — live render pending):** `scene_builder/` primitives, `BlenderAdapter`, `render_scene.py`, `/api/v1/engines/blender/*`. **Blender not installed.**
- **Phase 5 — Animation & Camera Controller (Partial — rendered animation pending):** easing, keyframes, trajectories, `AnimationController`, `CameraController`, `bpy` hooks.
- **Phase 6 — 2D Motion Graphics Engine:** programmatic SVG engine (`engines/motion_graphics/`) and `/api/v1/engines/motion-graphics/*`.
- **Phase 7 — Cinematic Video Composition (Partial — live MP4 export pending):** FFmpeg filtergraph, adapter, `9:16`/`16:9` presets, `/api/v1/engines/composition/*`. **FFmpeg/FFprobe not installed.**
- **Phase 8 — Rendering Infrastructure:** Preview/Standard/High-Quality profiles, local & approval-gated cloud adapters, persistent JSON job queue, CPU/RAM/disk monitor, `/api/v1/rendering/*`.
- **Phase 9 — Quality Control:** Missing-frame & PNG black-frame detection, MP4 box integrity, WAV audio/silence check, A/V sync drift check, render log inspection, scientific review checklist, asset licensing audit, `/api/v1/qc/projects/{project_id}/review`.
- **Phase 10 — React Production Dashboard:** Lightweight React 19 + Vite 6 + TypeScript 5 studio interface (`frontend/`) with 10 live API-wired modules.
- **Phase 11 — Scientific Template Library:** 8 reusable, documented, independently tested templates (`astronomy/black_hole_basic`, `astronomy/solar_system`, `astronomy/planetary_motion`, `biology/dna_helix`, `biology/cell_structure`, `physics/atomic_structure`, `physics/gravity_relativity`, `chemistry/molecular_reactions`). Each separates scientific calculations from visual hints, cites assumptions/units/sources/limitations, and stays `reviewed: false` pending human review.

**Not yet verified (open `v1.0.0` blockers):** real Blender renders (Phases 4–5), visual overlay check on a real 3D frame (Phase 6), live FFmpeg MP4 export (Phase 7), human scientific review of all 8 templates (Phase 11), and repository `LICENSE` selection.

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

## Running the Frontend Dashboard Locally (Phase 10)

```powershell
cd frontend
npm run dev
```

Open `http://127.0.0.1:5173` (Vite proxies `/api` and `/health` to `http://127.0.0.1:8000`).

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

## Repository Structure (Through Phase 4)

Folders are created progressively as each phase requires them — no empty placeholder trees.

```text
knowverse_science_engine/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI factory & entry point
│   │   ├── api/                 # Health, project, template & blender routes
│   │   ├── core/                # Config, logging, exceptions & error handlers
│   │   ├── repositories/        # Atomic, versioned JSON project repository
│   │   ├── schemas/             # Pydantic project, scene, template & API schemas
│   │   └── services/            # ProjectManager & TemplateManager services
│   └── tests/                   # Unit & integration tests (mocked Blender contract)
├── scene_builder/
│   ├── scene_spec.py            # Engine-agnostic SceneSpec, animations & render config
│   ├── object_manager/          # Procedural primitive object specs
│   ├── camera_manager/          # Camera look-at specs, paths & CameraController
│   ├── lighting_manager/        # Lights, materials & world specs
│   └── animation_manager/       # Easing, keyframes, trajectories & AnimationController
├── engines/
│   ├── blender/                 # BlenderAdapter, output manager, translator & bpy worker script
│   ├── motion_graphics/         # Programmatic SVG schemas, XML builder & exporter
│   └── video_composition/       # FFmpeg filtergraph, adapter, export presets & service
├── rendering/
│   ├── profiles/                # Preview, Standard & High Quality render profiles
│   ├── adapters/                # Abstract, LocalBlender & approval-gated OptionalCloud adapters
│   ├── queue/                   # Persistent atomic JSON render job queue & retry manager
│   └── resources.py             # Pure-stdlib CPU/RAM/disk monitor & advisories
├── quality_control/             # Frame, MP4, WAV, sync, log, scientific & licensing QC engine
├── templates/
│   ├── base.py                  # Common ScientificTemplate ABC interface
│   └── astronomy/
│       └── black_hole_basic/    # Starter manifest.json, template.py & README.md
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
| 2 | Project and Scene Manager | Approved (`phase-2-project-scene-manager`) |
| 3 | Scientific Template Framework | Approved (`phase-3-template-framework`) |
| 4 | Blender 3D Engine | Partial — code & tests pass; live render pending (Blender not installed) |
| 5 | Animation and Camera Controller | Partial — deterministic tests pass; rendered animation pending Blender |
| 6 | 2D Motion Graphics Engine | Complete at code/test level (visual 3D overlay check pending Blender) |
| 7 | Cinematic Video Composition | Partial — code & mocked tests pass; live MP4 export pending FFmpeg |
| 8 | Rendering Infrastructure | Complete at code/API level (live render backends pending install) |
| 9 | Quality Control | Complete at code/test level (real Blender/FFmpeg media pending) |
| 10 | React Production Dashboard | Complete (TS typecheck & Vite production build verified) |
| 11 | Scientific Template Library | Complete at code/test level (8 templates; human sci review pending) |
| 12 | Final Integration and Release | Complete (`v0.1.0-alpha.1` pre-release; open blockers documented) |

See [documentation/ARCHITECTURE.md](documentation/ARCHITECTURE.md) for the full modular destination architecture and governance rules.

---

## License

TBD — to be selected by the project owner (recorded in [documentation/DECISIONS.md](documentation/DECISIONS.md)).
