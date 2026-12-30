# Known Issues & Open Items

## Open Decisions Requiring Project Owner Input
1. **Software license (`LICENSE`):** Not yet specified in Blueprint or Master Instruction (e.g., MIT, Apache-2.0, proprietary).
2. **GitHub remote:** Local Git repository initialized at `D:\knowverse_science_engine`; no GitHub remote created or pushed yet.
3. **Reference video for black-hole PoC:** Mentioned in Master Instruction, not yet provided in this workspace. Needed before Phase 4/6/11 visual design.

## Technical Limitations (Expected / Pending at Phase 5)
- **Phases 4 & 5 live-render blocker:** Blender is **not installed** on this host (`available: false`). Neither the Phase 4 low-res static render nor the Phase 5 short animated render has been executed or inspected. Note disk space before installing: `C:` has `5.93 GB` free, `D:` has `55.72 GB` free, and RAM is ~4 GB (prefer portable Blender on `D:\` if installing locally).
- `engines/blender/scripts/render_scene.py` (including Phase 5 keyframe/tracking hooks) has been syntax-checked via `ast.parse` only; runtime execution inside Blender (`bpy`) remains unverified until Blender is installed.
- File-based JSON storage has no multi-process file locking yet (single-writer local workflow; acceptable for current phase).
- `GET /health` still reports `"phase": "phase_1_foundation"` to avoid churning the Phase 1 health test until a dedicated status/version bump strategy is approved.
- `get_template_manager` currently re-scans `templates/` on each request (fast for a small template library; caching can be added if the library grows significantly in Phase 11).
- All **8 scientific templates** are implemented and unit-tested, and are intentionally marked `reviewed: false` pending human scientific review. `earth_science` and `technology` template families remain open for future expansion.
- **Phase 7 live-export blocker:** `ffmpeg` and `ffprobe` are **not installed** on this host (`ffmpeg_available: false`, `ffprobe_available: false`). Live MP4 export and FFprobe inspection remain unverified until FFmpeg is installed.
- Note: `overlay_svg_path` on `VideoClipSpec` is stored as metadata for future SVG rasterization + overlay compositing once FFmpeg + a rasterizer (or Blender) are installed.
- **Optional cloud rendering:** Disabled by default; no live cloud provider SDK/connector is implemented yet (`CLOUD_PROVIDER_NOT_CONNECTED` even if approved).
- **Live RAM observation:** Measured `3.8 GB` total / `0.31 GB` available (`91%` used) during Phase 8 check; only `preview` profile is recommended locally.
- **Dashboard note:** Live browser E2E smoke test passed across Dashboard, Templates, Motion Graphics, Projects, and Quality Control; minor layout/state defects caught and fixed in Phase 12 (`v0.1.0-alpha.1`). Remaining narrow-viewport polish on the 7-column Projects table scrolls horizontally cleanly via `.table-wrap`.
- Local development host has ~4 GB RAM; default `python` on PATH is 3.10.8, so commands must use `.venv` / `py -3.12`.
- Pytest reports one third-party deprecation warning: `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.` Tests pass cleanly (`16 passed`); migrating the dev dependency to `httpx2` can be evaluated in Phase 2 after verifying compatibility.
