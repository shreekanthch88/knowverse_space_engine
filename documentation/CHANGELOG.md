# Changelog

All notable changes to KNOWVERSE SCIENCE ENGINE are recorded here.

## [0.1.0-alpha.1] — Phase 12: Final Integration and Release (2026-12-30)

### Added
- Full end-to-end backend workflow integration test (`backend/tests/test_end_to_end_integration.py`).
- Live browser E2E smoke test across Dashboard, Templates, Motion Graphics, Projects, and Quality Control.
- Release checklist (`documentation/RELEASE_CHECKLIST.md`) and final Phase 12 report (`documentation/PHASE_12_RELEASE_REPORT.md`).

### Fixed (Caught by Live Browser E2E Test)
- Cleared sidebar `Active Project` immediately when deleting the currently selected project (`frontend/src/App.tsx`, `DashboardViews.tsx`).
- Adjusted black-hole SVG legend position, label pill height, and subtext contrast to prevent overlap (`engines/motion_graphics/svg_builder.py`).
- Added `min-width: 0` on `.card` and `min-height: 36px` on `<input type="color">` for cleaner narrow-viewport layout (`frontend/src/styles.css`).

### Audits
- `pytest`: **76 passed, 1 warning**. `pip check`: no broken requirements. `npm audit --omit=dev`: **0 vulnerabilities**. Security/Cinematic Skills isolation scan: clean.

## [0.1.0] — Phase 11: Scientific Template Library (2026-12-30)

### Added
- 7 new reusable scientific templates (each with `manifest.json`, `template.py`, `README.md`, scientific disclosure `reviewed: false`, and license record), implemented and verified one by one alongside existing `astronomy/black_hole_basic`:
  - `astronomy/solar_system` v1.0.0
  - `astronomy/planetary_motion` v1.0.0
  - `biology/dna_helix` v1.0.0
  - `biology/cell_structure` v1.0.0
  - `physics/atomic_structure` v1.0.0
  - `physics/gravity_relativity` v1.0.0
  - `chemistry/molecular_reactions` v1.0.0
- Independent tests for every template (`backend/tests/test_template_library.py`) and updated `backend/tests/test_templates_api.py` (now asserting `biology` returns its 2 templates and `earth_science` returns `[]`).
- Phase 11 completion report (`documentation/PHASE_11_REPORT.md`).

### Notes
- No new dependencies added. All 8 templates remain `reviewed: false` pending human scientific review.

## [0.1.0] — Phase 10: React Production Dashboard (2026-12-30)

### Added
- Lightweight React 19 + Vite 6 + TypeScript 5 dashboard (`frontend/`): only 69 npm packages installed (`react`, `react-dom`, `vite`, `@vitejs/plugin-react`, `typescript`, `@types/react`, `@types/react-dom`), zero UI-framework bloat.
- Typed FastAPI client (`frontend/src/api/client.ts`) and Vite proxy for `/api` & `/health`.
- Dark-studio responsive CSS design system (`frontend/src/styles.css`).
- 10 live API-wired modules across `DashboardViews.tsx`, `ProductionViews.tsx`, and `App.tsx`: Dashboard, Projects (create/duplicate/status/delete), Script & Scenes (add/reorder/delete/reflow), Scientific Templates (discover/configure), Scene Config (Blender plan preview), Motion Graphics (live SVG preview), Rendering (profiles/adapters/queue/dispatch/retry/cancel), Quality Control (separate technical/licensing/scientific verdicts), Export Centre (9:16 & 16:9 dry-run plans), and History & Diagnostics.
- Updated `.gitignore` to exclude `frontend/node_modules/`, `frontend/dist/`, `frontend/.vite/`, and `exports/`.
- Phase 10 completion report (`documentation/PHASE_10_REPORT.md`).

## [0.1.0] — Phase 9: Quality Control (2026-12-30)

### Added
- `quality_control/` package (`schemas.py`, `frame_checks.py`, `media_checks.py`, `review_checks.py`, `engine.py`): missing-frame sequence detection, zero-byte/corrupt PNG detection, pure-stdlib 8-bit PNG luminance black-frame detection, ISO BMFF/MP4 box integrity (`ftyp`/`moov`), PCM WAV integrity/duration/silence detection, A/V sync drift checks, resolution/duration checks, render log error scanning, epistemic scientific review checklist, and asset licensing audit.
- REST endpoint `POST /api/v1/qc/projects/{project_id}/review` (`backend/app/api/quality_control.py`).
- Updated `pyproject.toml` package discovery to include `quality_control*`.
- Automated tests using intentionally corrupted/defective media (`backend/tests/test_quality_control.py`) and `documentation/PHASE_9_REPORT.md`.

### Notes
- No new Python dependencies were added. Automated QC explicitly never certifies scientific accuracy on its own.

## [0.1.0] — Phase 8: Rendering Infrastructure (2026-12-30)

### Added
- Hardware-aware render profiles (`rendering/profiles/profiles.py`): `preview`, `standard`, `high_quality`.
- Pure-stdlib host CPU/RAM/disk resource monitor (`rendering/resources.py`) with suitability advisories (measured host: 4 logical cores, `3.8 GB` RAM, `55.72 GB` free on `D:\`).
- Pluggable rendering adapters (`rendering/adapters/`): `RenderBackendAdapter` ABC, `LocalBlenderRenderAdapter`, and disabled-by-default `OptionalCloudRenderAdapter` enforcing explicit cost, data-upload, and budget approval (`403 CLOUD_APPROVAL_REQUIRED` / `CLOUD_BUDGET_INSUFFICIENT`).
- Persistent atomic JSON job queue (`rendering/queue/job_queue.py`) with strict lifecycle transitions (`queued`, `running`, `completed`, `failed`, `cancelled`), failure diagnostics, and retry limits.
- REST endpoints (`backend/app/api/render_jobs.py`) under `/api/v1/rendering/{profiles,resources,adapters,jobs...}`.
- Config settings for optional cloud rendering (`KNOWVERSE_CLOUD_RENDERING_ENABLED=false`), tests (`backend/tests/test_rendering_infrastructure.py`), and `documentation/PHASE_8_REPORT.md`.

### Notes
- No new Python dependencies were added. Live Blender/FFmpeg execution remains pending tool installation.

## [0.1.0] — Phase 7: Cinematic Video Composition (Partial — Live Export Pending FFmpeg) (2026-12-30)

### Added
- Modular FFmpeg composition engine (`engines/video_composition/{schemas,filtergraph,ffmpeg_adapter,service}.py`): clip sequencing, `xfade`/`concat` transitions, audio delay/volume/fade/mix sync, vertical `9:16` & horizontal `16:9` low-resource preview and standard export presets, FFprobe media inspection, and honest `503 FFMPEG_NOT_AVAILABLE`.
- Config settings (`KNOWVERSE_EXPORTS_DIR`, `KNOWVERSE_FFMPEG_EXECUTABLE`, `KNOWVERSE_FFPROBE_EXECUTABLE`, `KNOWVERSE_FFMPEG_TIMEOUT_SECONDS`) and REST endpoints `/api/v1/engines/composition/{status,presets,plan,export}`.
- Unit and mocked-subprocess contract tests (`backend/tests/test_video_composition.py`) and Phase 7 report (`documentation/PHASE_7_REPORT.md`).

### Notes
- No new Python dependencies were added. Live MP4 export remains pending FFmpeg/FFprobe installation.

## [0.1.0] — Phase 6: 2D Motion Graphics Engine (2026-12-30)

### Added
- Programmatic SVG motion graphics engine (`engines/motion_graphics/{schemas,svg_builder,exporter}.py`): typography, title cards, scientific labels, callout arrows, legends, 2D line graphs, node-edge diagrams, animated SMIL elements (`fade_in`, `slide_up`, `draw_in`), transition graphics (`fade_black`, `wipe_horizontal`, `iris_open`), and XML/XSS escaping.
- Resolution-aligned black-hole overlay builder (`build_black_hole_overlay_spec`) supporting `1080×1920` and `540×960` preview scaling.
- Safe disk exporter with path-traversal guards.
- REST endpoints (`backend/app/api/motion_graphics.py`): `POST /api/v1/engines/motion-graphics/render-svg` and `GET /api/v1/engines/motion-graphics/black-hole/overlay`.
- Unit and API tests (`backend/tests/test_motion_graphics.py`) and Phase 6 report (`documentation/PHASE_6_REPORT.md`).

### Notes
- No new Python dependencies were added. Visual alignment check over a real rendered Blender frame remains pending Blender installation (Phases 4 & 5).

## [0.1.0] — Phase 5: Animation and Camera Controller (Partial — Rendered Verification Pending) (2026-12-30)

### Added
- `scene_builder/animation_manager/`: deterministic easing curves (`easing.py`), keyframe & track validation/evaluation (`keyframes.py`), parametric 3D trajectories (`trajectories.py`), and `AnimationController` with frame-accurate `ScenePlaybackTiming` (`controller.py`).
- `scene_builder/camera_manager/paths.py`: `CameraAnimationSpec` and `CameraController` (`orbit_reveal`, `dolly_zoom`, trajectory tracking & lens zoom).
- Extended `SceneSpec` (`scene_builder/scene_spec.py`) with validated optional `animations` and `camera_animation` fields.
- Added `attach_black_hole_animation` helper (`engines/blender/scene_translator.py`) and keyframe/constraint application in `engines/blender/scripts/render_scene.py` (syntax-checked only).
- Deterministic unit tests (`backend/tests/test_animation_controller.py`) and Phase 5 report (`documentation/PHASE_5_REPORT.md`).

### Notes
- No new Python dependencies were added.
- Rendered animation verification remains open alongside Phase 4 (Blender not installed).

## [0.1.0] — Phase 4: Blender 3D Engine (Partial — Code Complete, Live Render Pending) (2026-12-30)

### Added
- Engine-agnostic `scene_builder/` package (`scene_spec.py`, `object_manager/primitives.py`, `camera_manager/camera.py`, `lighting_manager/lights.py`).
- Headless Blender adapter (`engines/blender/adapter.py`), output manager (`engines/blender/output_manager.py`), black-hole scene translator (`engines/blender/scene_translator.py`), and standalone `bpy` worker script (`engines/blender/scripts/render_scene.py`).
- Blender config settings (`KNOWVERSE_RENDERS_DIR`, `KNOWVERSE_BLENDER_EXECUTABLE`, `KNOWVERSE_BLENDER_TIMEOUT_SECONDS`) and REST endpoints `/api/v1/engines/blender/{status,black-hole/plan,black-hole/render}`.
- Unit and mocked-subprocess contract tests (`backend/tests/test_scene_builder.py`, `backend/tests/test_blender_adapter.py`).
- Updated `pyproject.toml` package discovery to include `scene_builder*` and `engines*`.
- Phase 4 report (`documentation/PHASE_4_REPORT.md`) documenting missing local Blender installation and host disk/RAM constraints.

### Notes
- No new Python dependencies were added.
- Live headless Blender rendering is **NOT yet verified** (Blender is not installed on this machine).

## [0.1.0] — Phase 3: Scientific Template Framework (2026-12-30)

### Added
- Template framework schemas (`backend/app/schemas/template.py`): `TemplateManifest`, `TemplateParameterSpec`, `ParameterType`, `TemplateLicenseInfo`, `TemplateSummary`, `TemplateConfigureRequest`, `TemplateConfigurationResult`, and strict value validation (rejects bool-for-int, NaN/Inf, out-of-range, invalid hex colors, invalid enums).
- Common template interface (`templates/base.py`): `ScientificTemplate` ABC and `DeclarativeManifestTemplate` fallback wrapper.
- Versioned `TemplateManager` service (`backend/app/services/template_service.py`) supporting registration, recursive `manifest.json` discovery, restricted `templates.` entrypoint loading, semantic version selection, filtering, and parameter configuration.
- REST endpoints under `/api/v1/templates` (`backend/app/api/templates.py`).
- Starter illustrative template `astronomy/black_hole_basic` v1.0.0 (`templates/astronomy/black_hole_basic/{manifest.json,template.py,README.md}`) computing textbook Schwarzschild reference radii and emitting engine-agnostic declarative scene configs (no Blender rendering).
- Added `KNOWVERSE_TEMPLATES_DIR` setting (`backend/app/core/config.py`, `.env.example`) and updated `pyproject.toml` package discovery to include `templates*`.
- Unit and API tests (`backend/tests/test_templates.py`, `backend/tests/test_templates_api.py`).
- Phase 3 completion report (`documentation/PHASE_3_REPORT.md`).

### Notes
- No new runtime or dev dependencies were added in Phase 3.

## [0.1.0] — Phase 2: Project and Scene Manager (2026-12-30)

### Added
- Versioned JSON persistence repository (`backend/app/repositories/project_repository.py`) with atomic file writes, path-traversal and Windows reserved-name guards, corrupt-JSON error handling, and immutable revision snapshots (`history/v0001.json`, ...).
- Project and Scene Manager service (`backend/app/services/project_service.py`) handling project CRUD, revision history, scene insertion/update/deletion/reordering with contiguous timeline reflow, asset licensing references, and validation diagnostics.
- Phase 2 API request/response schemas (`backend/app/schemas/project_api.py`).
- Dependency providers (`backend/app/api/deps.py`) and REST endpoints under `/api/v1/projects` (`backend/app/api/projects.py`).
- Repository unit tests (`backend/tests/test_projects_repository.py`) and API integration tests (`backend/tests/test_projects_api.py`).
- Phase 2 completion report (`documentation/PHASE_2_REPORT.md`).

### Notes
- No new runtime or dev dependencies were added in Phase 2.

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
