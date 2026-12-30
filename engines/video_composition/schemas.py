"""Pydantic schemas for video clips, audio tracks, transitions, and export profiles."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TransitionKind(StrEnum):
    """Supported FFmpeg composition transitions between clips."""

    CUT = "cut"
    CROSS_DISSOLVE = "cross_dissolve"
    FADE_BLACK = "fade_black"


class AudioRole(StrEnum):
    """Semantic audio track roles for mixing and validation."""

    NARRATION = "narration"
    MUSIC = "music"
    SFX = "sfx"


class ExportPresetName(StrEnum):
    """Standard vertical (9:16) and horizontal (16:9) export profiles."""

    VERTICAL_PREVIEW = "vertical_9x16_preview"
    VERTICAL_STANDARD = "vertical_9x16_standard"
    HORIZONTAL_PREVIEW = "horizontal_16x9_preview"
    HORIZONTAL_STANDARD = "horizontal_16x9_standard"


class ExportSettings(BaseModel):
    """Concrete MP4 encoding settings."""

    model_config = ConfigDict(extra="forbid")

    preset_name: ExportPresetName = ExportPresetName.VERTICAL_PREVIEW
    width: int = Field(default=540, ge=160, le=3840)
    height: int = Field(default=960, ge=160, le=3840)
    fps: int = Field(default=24, ge=1, le=60)
    video_codec: str = Field(default="libx264")
    audio_codec: str = Field(default="aac")
    pixel_format: str = Field(default="yuv420p")
    crf: int = Field(default=26, ge=14, le=40)
    x264_preset: Literal["ultrafast", "veryfast", "fast", "medium", "slow"] = "veryfast"
    audio_bitrate: str = Field(default="128k", pattern=r"^\d+k$")
    audio_sample_rate: int = Field(default=48000, ge=16000, le=96000)
    faststart: bool = Field(default=True)

    @property
    def aspect_ratio_label(self) -> str:
        from math import gcd

        divisor = gcd(self.width, self.height)
        return f"{self.width // divisor}:{self.height // divisor}"


_EXPORT_PRESETS: dict[ExportPresetName, ExportSettings] = {
    ExportPresetName.VERTICAL_PREVIEW: ExportSettings(
        preset_name=ExportPresetName.VERTICAL_PREVIEW,
        width=540,
        height=960,
        fps=24,
        crf=28,
        x264_preset="ultrafast",
        audio_bitrate="96k",
    ),
    ExportPresetName.VERTICAL_STANDARD: ExportSettings(
        preset_name=ExportPresetName.VERTICAL_STANDARD,
        width=1080,
        height=1920,
        fps=30,
        crf=21,
        x264_preset="veryfast",
        audio_bitrate="192k",
    ),
    ExportPresetName.HORIZONTAL_PREVIEW: ExportSettings(
        preset_name=ExportPresetName.HORIZONTAL_PREVIEW,
        width=960,
        height=540,
        fps=24,
        crf=28,
        x264_preset="ultrafast",
        audio_bitrate="96k",
    ),
    ExportPresetName.HORIZONTAL_STANDARD: ExportSettings(
        preset_name=ExportPresetName.HORIZONTAL_STANDARD,
        width=1920,
        height=1080,
        fps=30,
        crf=21,
        x264_preset="veryfast",
        audio_bitrate="192k",
    ),
}


def get_export_preset(preset: ExportPresetName) -> ExportSettings:
    """Return a copy of the requested hardware-aware export profile."""
    return _EXPORT_PRESETS[preset].model_copy()


class VideoClipSpec(BaseModel):
    """Single video/image sequence clip participating in a composition timeline."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    clip_id: str = Field(..., min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$")
    source_path: str = Field(..., min_length=1, max_length=500)
    order: int = Field(..., ge=0)
    duration_seconds: float = Field(..., gt=0.0, le=3600.0)
    transition_out: TransitionKind = Field(default=TransitionKind.CUT)
    transition_duration_seconds: float = Field(default=0.0, ge=0.0, le=10.0)
    overlay_svg_path: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_transition(self) -> VideoClipSpec:
        if self.transition_out == TransitionKind.CUT and self.transition_duration_seconds != 0.0:
            raise ValueError("a 'cut' transition must have transition_duration_seconds == 0.0")
        if self.transition_out != TransitionKind.CUT and self.transition_duration_seconds == 0.0:
            raise ValueError(
                f"transition '{self.transition_out.value}' requires transition_duration_seconds > 0.0"
            )
        if self.transition_duration_seconds >= self.duration_seconds:
            raise ValueError("transition_duration_seconds must be strictly less than duration_seconds")
        return self


class AudioTrackSpec(BaseModel):
    """Optional narration, background music, or SFX track with sync offset."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    track_id: str = Field(..., min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$")
    role: AudioRole
    source_path: str = Field(..., min_length=1, max_length=500)
    start_seconds: float = Field(default=0.0, ge=0.0, le=86400.0)
    volume: float = Field(default=1.0, ge=0.0, le=4.0)
    fade_in_seconds: float = Field(default=0.0, ge=0.0, le=30.0)
    fade_out_seconds: float = Field(default=0.0, ge=0.0, le=30.0)
    duration_seconds: float | None = Field(default=None, gt=0.0, le=86400.0)


class CompositionSpec(BaseModel):
    """Complete engine-agnostic video composition timeline and export spec."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    composition_id: str = Field(
        ..., min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$"
    )
    title: str = Field(..., min_length=1, max_length=200)
    clips: list[VideoClipSpec] = Field(..., min_length=1)
    audio_tracks: list[AudioTrackSpec] = Field(default_factory=list)
    export: ExportSettings = Field(default_factory=lambda: get_export_preset(ExportPresetName.VERTICAL_PREVIEW))

    @model_validator(mode="after")
    def validate_timeline(self) -> CompositionSpec:
        clip_ids = [c.clip_id for c in self.clips]
        if len(clip_ids) != len(set(clip_ids)):
            raise ValueError("clip_id values must be unique within a composition")

        orders = sorted(c.order for c in self.clips)
        if orders != list(range(len(self.clips))):
            raise ValueError(
                f"clip order values must be unique and contiguous from 0 to {len(self.clips) - 1}"
            )

        track_ids = [t.track_id for t in self.audio_tracks]
        if len(track_ids) != len(set(track_ids)):
            raise ValueError("track_id values must be unique within audio_tracks")

        # Validate transition overlap against the next clip's duration
        ordered = sorted(self.clips, key=lambda c: c.order)
        for prev_clip, next_clip in zip(ordered, ordered[1:]):
            if prev_clip.transition_duration_seconds >= next_clip.duration_seconds:
                raise ValueError(
                    f"transition from '{prev_clip.clip_id}' ({prev_clip.transition_duration_seconds}s) "
                    f"must be shorter than next clip '{next_clip.clip_id}' ({next_clip.duration_seconds}s)"
                )
        return self


class CompositionPlan(BaseModel):
    """Dry-run composition blueprint showing filtergraph and exact FFmpeg CLI."""

    model_config = ConfigDict(extra="forbid")

    composition_id: str
    ffmpeg_available: bool
    ffprobe_available: bool
    expected_duration_seconds: float
    aspect_ratio_label: str
    output_path: str
    filter_complex: str
    command_preview: list[str]
    spec: CompositionSpec


class MediaProbeResult(BaseModel):
    """Structured technical metadata parsed from FFprobe."""

    model_config = ConfigDict(extra="forbid")

    file_path: str
    format_name: str | None = None
    duration_seconds: float | None = None
    size_bytes: int | None = None
    width: int | None = None
    height: int | None = None
    video_codec: str | None = None
    audio_codec: str | None = None
    has_audio: bool = False


class CompositionResult(BaseModel):
    """Outcome of a real FFmpeg composition export."""

    model_config = ConfigDict(extra="forbid")

    composition_id: str
    output_path: str
    report_path: str
    ffmpeg_executable: str
    expected_duration_seconds: float
    elapsed_seconds: float
    command: list[str]
    probe: MediaProbeResult | None = None
