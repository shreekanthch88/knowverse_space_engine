# Architecture & 12-Phase Roadmap

## Purpose

KNOWVERSE SCIENCE ENGINE is an independent, modular platform for producing:
1. **Standalone scientific 2D/3D animations**
2. **Complete cinematic educational videos**

Scientific parameters, models, units, and disclosures are strictly separated from visual styling, camera direction, rendering, and video composition.

---

## Layered Architecture

| Layer | Responsibility | Technology | Phase |
|---|---|---|---|
| Frontend | Production dashboard, script input, scene planner, preview, render status | React + Vite + TypeScript | Phase 10 |
| API & Orchestration | Project lifecycle, validation, job coordination, service boundaries | Python 3.12 + FastAPI + Pydantic v2 | Phase 1–2+ |
| Scientific Model Layer | Parameters, units, equations, assumptions, limitations | Python (NumPy/SciPy only when justified) | Phase 3+ |
| 3D Scene Engine | Geometry, materials, lighting, cameras, animation | Blender Python API (headless) | Phase 4–5 |
| 2D Motion Graphics | Titles, labels, arrows, diagrams, explanatory overlays | SVG/programmatic; optional Remotion evaluated later | Phase 6 |
| Composition & Export | Sequencing, transitions, narration, music, SFX, MP4 encoding | FFmpeg | Phase 7 |
| Quality Control | Missing/black frames, audio sync, resolution/duration, licensing checklist | Pytest + media inspection tools | Phase 9 |

---

## Target Modular Structure (Progressive Creation)

Folders will be introduced only when their phase implements real code:
- `backend/app/services/`, `backend/app/repositories/` (Phase 2)
- `templates/{astronomy,physics,biology,chemistry,earth_science,technology}/` (Phase 3 & 11)
- `engines/blender/`, `scene_builder/` (Phase 4–5)
- `engines/scientific_simulation/` (Phase 3/11 as justified)
- `engines/motion_graphics/` (Phase 6)
- `engines/video_composition/` (Phase 7)
- `rendering/{adapters,queue,profiles}/` (Phase 8)
- `quality_control/` (Phase 9)
- `frontend/` (Phase 10)
- `assets/`, `projects/`, `scripts/` (created when needed with real files)

---

## Hardware-Aware Rendering Strategy

Development host is modest (~4 GB RAM). Therefore:
- Backend, schemas, API, and unit tests require **zero GPU** and minimal memory.
- Render profiles defined in `RenderProfile`:
  - `preview`: Low resolution, simple geometry, low sample count (default).
  - `standard`: Review-quality local renders (enabled only after benchmarking).
  - `high_quality`: Demanding local or optional cloud renders (requires explicit provider/cost/data approval).

---

## Governance & Phase Gates

1. Strictly independent from Cinematic Skills (`https://github.com/Moh4696/cinematic-skill`).
2. One phase at a time; explicit owner approval required before advancing.
3. No feature marked complete without actual command/test evidence.
4. Every scientific template must classify its `RepresentationLevel` (`scientific_fact`, `mathematical_model`, `approximate_simulation`, `artistic_representation`, `hypothetical_concept`).
5. Every external asset must record source, creator, license, attribution, commercial-use permission, modification permission, and synthetic/AI flag.
6. Local Git checkpoints at milestones; no pushes to GitHub without explicit approval.
