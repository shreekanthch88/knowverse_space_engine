# Blueprint vs. Master Instruction Comparison

Comparison conducted prior to Phase 1 implementation between `KNOWVERSE_SCIENCE_ENGINE_Project_Blueprint.pdf` (10 pages) and the Master Project Implementation Instruction.

## Areas of Full Alignment
- Independent new repository (`knowverse-science-engine`); zero dependency on or modification of Cinematic Skills.
- Two output modes: standalone scientific animation + cinematic educational video.
- Six expandable subject families: astronomy, physics, biology, chemistry, earth_science, technology.
- Core stack: Python 3.12 + FastAPI + Pydantic, Blender Python API (Phase 4+), programmatic SVG 2D motion graphics (Phase 6+), optional Remotion evaluation, FFmpeg (Phase 7+), React + Vite (Phase 10), Pytest, versioned JSON configs initially.
- 12-phase roadmap with strict phase gates and modest-hardware awareness (~4 GB RAM).
- Initial PoC: black-hole visualisation (9:16 1080×1920 MP4 + low-res preview, documented assumptions/limitations).
- Progressive folder creation (no empty placeholder trees in Phase 1).
- Phase 1 explicitly excludes Blender, Remotion, scientific simulation, video editing, and React dashboard.

## Differences, Additions & Potential Conflicts

| Item | PDF Blueprint | Master Instruction | Resolution |
|---|---|---|---|
| GitHub repo creation / push | Immediate Action 1 says create GitHub repo `knowverse-science-engine` | Forbids pushing to GitHub without explicit approval | Initialized local Git repo (`main`) only; no remote created or pushed. |
| Brand & tagline | Not specified | `KNOWVERSE` / `EXPLORE BEYOND THE KNOWN.` | Included in config defaults, API root metadata, and README. |
| Frontend TypeScript | Says `React + Vite` | Specifies `React + Vite + TypeScript` | Recorded for Phase 10. |
| Core module list | 11 grouped module responsibilities | 20 granular named modules | No conflict; expanded decomposition adopted in roadmap for later phases. |
| Subject examples | Core examples per family | Adds wormholes (labelled theoretical), human anatomy, evolution, earthquakes, AI, computer architecture, renewable energy, etc. | Compatible with PDF's "expandable" families; implemented via template registry in Phases 3 & 11. |
| `LICENSE` file | Listed in repo tree, license type unspecified | Listed in repo tree, license type unspecified | **Open decision:** do not fabricate a legal license. Left TBD for owner selection. |
| Reference video | Not mentioned | Mentions "user's supplied reference video" | Not attached in current session; needed later before Phase 4/11 PoC visual tuning. |
| `backend/app/services` & `repositories` | Shown in destination tree | Shown in destination tree | Deferred to Phase 2 (no empty folders in Phase 1). |
