# Release Checklist — KNOWVERSE SCIENCE ENGINE (`v0.1.0-alpha.1`)

Honest pre-release validation checklist covering all 12 development phases.

## Completed & Verified (Alpha Milestone)
- [x] **Independent repository boundary:** Zero imports, copies, or dependencies on Cinematic Skills (verified by repo-wide scan).
- [x] **No GitHub push without approval:** All 12 phase checkpoints committed & tagged locally on `main`.
- [x] **Backend API & modular architecture:** FastAPI + Pydantic v2 + Python 3.12.10 cleanly verified (`pip check`: no broken requirements).
- [x] **End-to-end automated integration test:** Full workflow verified in `backend/tests/test_end_to_end_integration.py` (health → template discover/configure → project create → scene add → Blender plan & animation → SVG overlay → FFmpeg dry-run plan → cloud approval gate → QC review → revisions → delete).
- [x] **Frontend production build:** `tsc --noEmit && vite build` passes cleanly (`0` errors, `262.14 kB` JS / `4.46 kB` CSS).
- [x] **Interactive browser E2E smoke test:** Executed against live `uvicorn` (`127.0.0.1:8000`) + Vite (`127.0.0.1:5173`) across Dashboard, Scientific Templates (8 templates), Motion Graphics SVG preview, Projects create/delete, and Quality Control. Defects found during the browser test were fixed (stale sidebar Active Project after delete, SVG legend/label spacing, color-input height, card `min-width`).
- [x] **Security & secret scan:** No hardcoded API keys/tokens, no tracked `.env`/`.pem`/`.key` files, path-traversal guards on repository/exporter/queue/renders.
- [x] **Dependency audit:** `pip check` clean; `npm audit --omit=dev` → **0 vulnerabilities**.
- [x] **Local performance benchmarked:** Measured honestly on 4-core / 3.8 GB RAM host.
- [x] **Scientific template library:** 8 reusable templates across 4 families, each with assumptions, units, sources, limitations, licensing info, and independent tests.

## Open Items Blocking `v1.0.0` (Must Remain Open Until Verified)
- [ ] **Blender 3D engine live verification (Phases 4 & 5):** Blender is not installed on this host. Real static & animated low-res renders must be executed and inspected before claiming 3D rendering is operational.
- [ ] **SVG-over-3D-frame visual inspection (Phase 6):** Requires a real rendered Blender frame.
- [ ] **FFmpeg / FFprobe live MP4 export (Phase 7):** FFmpeg/FFprobe are not installed on this host. Real MP4 generation, playback, A/V sync, and FFprobe validation must be completed before claiming video export is operational.
- [ ] **Human scientific review (Phase 11):** All 8 templates are intentionally `reviewed: false`.
- [ ] **Software license selection (`LICENSE`):** Repository license remains TBD pending project owner decision (e.g., MIT, Apache-2.0, proprietary).
- [ ] **Optional `httpx` → `httpx2` migration:** Resolves third-party `StarletteDeprecationWarning` in `pytest` (no functional failure).
- [ ] **Optional GitHub remote setup & push:** Pending explicit owner approval.
