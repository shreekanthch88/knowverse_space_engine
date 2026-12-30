# Technical & Architectural Decisions (ADR Log)

## ADR-001: Independent Repository Boundary
- **Decision:** Keep KNOWVERSE SCIENCE ENGINE completely isolated from Cinematic Skills (`https://github.com/Moh4696/cinematic-skill`).
- **Reason:** Non-negotiable requirement from both the Project Blueprint and Master Instruction.

## ADR-002: Explicit Python 3.12 Virtual Environment
- **Decision:** Use `py -3.12 -m venv .venv` on this host (where default `python` resolves to 3.10.8).
- **Reason:** Blueprint mandates Python 3.12 compatibility.

## ADR-003: Minimal Dependency Footprint for Phase 1
- **Decision:** Install only `fastapi`, `uvicorn` (without `[standard]` extras), `pydantic`, `pydantic-settings`, and dev deps `pytest` and `httpx`.
- **Reason:** Development host has ~4 GB RAM; keep installs lightweight and avoid unapproved dependencies.

## ADR-004: Progressive Folder Creation
- **Decision:** Do not create empty placeholder directories for later phases (e.g., `engines/`, `templates/`, `frontend/`, `services/`, `repositories/`).
- **Reason:** Explicitly mandated by Master Instruction Section 6 and Blueprint Section 4.

## ADR-005: License File Deferred (Open Owner Decision)
- **Decision:** Do not generate a `LICENSE` file yet; document as TBD.
- **Reason:** Neither the Blueprint nor Master Instruction specifies a license type (e.g., MIT, Apache-2.0, proprietary). Choosing a legal license requires explicit owner approval.

## ADR-006: Versioned JSON Project Schemas with `extra="forbid"`
- **Decision:** Enforce strict Pydantic v2 models (`extra="forbid"`, `schema_version` semver, contiguous scene `order`, non-overlapping timing, unique IDs, epistemic `RepresentationLevel`, asset licensing fields).
- **Reason:** Prevent silent typos in project JSON configs and bake scientific transparency + asset licensing into the core data contract from Phase 1.

## ADR-007: Local Git Only (No Remote Push)
- **Decision:** Initialize local Git repository and commit Phase 1 checkpoint locally.
- **Reason:** Master Instruction explicitly forbids pushing to GitHub without owner approval.
