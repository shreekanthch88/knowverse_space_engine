"""Definitions for preview, standard, and high-quality render profiles."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.common import RenderProfile


class RenderProfileConfig(BaseModel):
    """Resource-aware render profile settings and hardware guidance."""

    model_config = ConfigDict(extra="forbid")

    profile: RenderProfile
    label: str
    purpose: str
    default_width: int = Field(..., ge=160, le=7680)
    default_height: int = Field(..., ge=160, le=7680)
    default_fps: int = Field(..., ge=1, le=120)
    default_samples: int = Field(..., ge=1, le=4096)
    recommended_engine: str
    min_ram_gb: float = Field(..., gt=0.0)
    min_disk_free_gb: float = Field(..., gt=0.0)
    cloud_recommended: bool = False
    policy_note: str


_PROFILES: dict[RenderProfile, RenderProfileConfig] = {
    RenderProfile.PREVIEW: RenderProfileConfig(
        profile=RenderProfile.PREVIEW,
        label="Preview (Low Resource)",
        purpose="Fast low-resolution geometry, framing, and timing checks.",
        default_width=540,
        default_height=960,
        default_fps=24,
        default_samples=16,
        recommended_engine="eevee",
        min_ram_gb=2.0,
        min_disk_free_gb=1.0,
        cloud_recommended=False,
        policy_note="Default local development profile for modest hardware (~4 GB RAM).",
    ),
    RenderProfile.STANDARD: RenderProfileConfig(
        profile=RenderProfile.STANDARD,
        label="Standard (Review Quality)",
        purpose="1080x1920 review-quality local renders after host benchmarking.",
        default_width=1080,
        default_height=1920,
        default_fps=30,
        default_samples=32,
        recommended_engine="eevee",
        min_ram_gb=8.0,
        min_disk_free_gb=5.0,
        cloud_recommended=False,
        policy_note="Enable on local hardware only after confirming adequate RAM and benchmark timing.",
    ),
    RenderProfile.HIGH_QUALITY: RenderProfileConfig(
        profile=RenderProfile.HIGH_QUALITY,
        label="High Quality (Final / Cloud)",
        purpose="Demanding final renders with higher sample counts or ray tracing.",
        default_width=1080,
        default_height=1920,
        default_fps=30,
        default_samples=64,
        recommended_engine="cycles",
        min_ram_gb=16.0,
        min_disk_free_gb=15.0,
        cloud_recommended=True,
        policy_note="Cloud execution is optional and requires explicit provider, cost, and data approval.",
    ),
}


def get_render_profile(profile: RenderProfile) -> RenderProfileConfig:
    """Return a copy of the requested render profile configuration."""
    return _PROFILES[profile].model_copy()


def list_render_profiles() -> list[RenderProfileConfig]:
    """Return all configured render profiles in escalating resource order."""
    return [
        _PROFILES[RenderProfile.PREVIEW].model_copy(),
        _PROFILES[RenderProfile.STANDARD].model_copy(),
        _PROFILES[RenderProfile.HIGH_QUALITY].model_copy(),
    ]
