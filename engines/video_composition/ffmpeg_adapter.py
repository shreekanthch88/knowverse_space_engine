"""Headless FFmpeg and FFprobe CLI adapter with honest availability detection."""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path

from fastapi import status
from pydantic import BaseModel, ConfigDict

from backend.app.core.exceptions import KnowverseError
from backend.app.core.logging import get_logger
from engines.video_composition.filtergraph import (
    build_audio_filtergraph,
    build_video_filtergraph,
    compute_expected_duration_seconds,
)
from engines.video_composition.schemas import (
    CompositionResult,
    CompositionSpec,
    MediaProbeResult,
)

logger = get_logger("engines.video_composition")


class FFmpegAvailability(BaseModel):
    """Availability report for FFmpeg and FFprobe executables."""

    model_config = ConfigDict(extra="forbid")

    ffmpeg_available: bool
    ffmpeg_executable: str | None = None
    ffmpeg_version: str | None = None
    ffprobe_available: bool
    ffprobe_executable: str | None = None
    ffprobe_version: str | None = None
    message: str


def _resolve_tool(configured: str | None, tool_name: str) -> str | None:
    candidates: list[str] = []
    if configured and configured.strip():
        candidates.append(configured.strip())
    found = shutil.which(tool_name)
    if found:
        candidates.append(found)
    for root in (Path("C:/ffmpeg/bin"), Path("D:/ffmpeg/bin"), Path("D:/Tools/ffmpeg/bin")):
        exe = root / f"{tool_name}.exe"
        if exe.is_file():
            candidates.append(str(exe))
    for candidate in candidates:
        if Path(candidate).is_file():
            return str(Path(candidate))
    return None


def _probe_version(executable: str) -> str | None:
    try:
        proc = subprocess.run(
            [executable, "-version"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    text = (proc.stdout or proc.stderr).strip()
    return text.splitlines()[0] if text else "unknown"


class FFmpegAdapter:
    """Executes deterministic FFmpeg MP4 composition and FFprobe validation."""

    def __init__(
        self,
        *,
        ffmpeg_executable: str | None = None,
        ffprobe_executable: str | None = None,
        timeout_seconds: int = 300,
    ) -> None:
        self.configured_ffmpeg = ffmpeg_executable
        self.configured_ffprobe = ffprobe_executable
        self.timeout_seconds = timeout_seconds

    def detect(self) -> FFmpegAvailability:
        ffmpeg_path = _resolve_tool(self.configured_ffmpeg, "ffmpeg")
        ffprobe_path = _resolve_tool(self.configured_ffprobe, "ffprobe")
        ffmpeg_ver = _probe_version(ffmpeg_path) if ffmpeg_path else None
        ffprobe_ver = _probe_version(ffprobe_path) if ffprobe_path else None
        ffmpeg_ok = bool(ffmpeg_path and ffmpeg_ver)
        ffprobe_ok = bool(ffprobe_path and ffprobe_ver)

        if ffmpeg_ok and ffprobe_ok:
            message = "FFmpeg and FFprobe detected and verified."
        elif ffmpeg_ok:
            message = "FFmpeg detected; FFprobe not found (media validation unavailable)."
        else:
            message = (
                "FFmpeg is not installed or not found on PATH / configured path. "
                "Set KNOWVERSE_FFMPEG_EXECUTABLE or install FFmpeg to enable MP4 export."
            )

        return FFmpegAvailability(
            ffmpeg_available=ffmpeg_ok,
            ffmpeg_executable=ffmpeg_path if ffmpeg_ok else None,
            ffmpeg_version=ffmpeg_ver,
            ffprobe_available=ffprobe_ok,
            ffprobe_executable=ffprobe_path if ffprobe_ok else None,
            ffprobe_version=ffprobe_ver,
            message=message,
        )

    def build_command(
        self,
        spec: CompositionSpec,
        *,
        output_path: Path,
        ffmpeg_executable: str = "ffmpeg",
    ) -> tuple[list[str], str]:
        """Construct the full FFmpeg command line and `filter_complex` expression."""
        ordered = sorted(spec.clips, key=lambda c: c.order)
        v_filters, v_out = build_video_filtergraph(spec)
        a_filters, a_out = build_audio_filtergraph(spec)
        filter_complex = ";".join([*v_filters, *a_filters])

        cmd = [ffmpeg_executable, "-y"]
        for clip in ordered:
            cmd.extend(["-i", clip.source_path])
        for track in spec.audio_tracks:
            cmd.extend(["-i", track.source_path])

        exp = spec.export
        cmd.extend(["-filter_complex", filter_complex, "-map", v_out])
        if a_out is not None:
            cmd.extend(
                [
                    "-map",
                    a_out,
                    "-c:a",
                    exp.audio_codec,
                    "-b:a",
                    exp.audio_bitrate,
                    "-ar",
                    str(exp.audio_sample_rate),
                ]
            )
        else:
            cmd.append("-an")

        cmd.extend(
            [
                "-c:v",
                exp.video_codec,
                "-preset",
                exp.x264_preset,
                "-crf",
                str(exp.crf),
                "-pix_fmt",
                exp.pixel_format,
                "-r",
                str(exp.fps),
            ]
        )
        if exp.faststart:
            cmd.extend(["-movflags", "+faststart"])
        cmd.append(str(output_path))
        return cmd, filter_complex

    def probe_media(self, media_path: Path) -> MediaProbeResult:
        """Inspect a media file using FFprobe JSON output."""
        availability = self.detect()
        if not availability.ffprobe_available or not availability.ffprobe_executable:
            raise KnowverseError(
                "FFprobe is not available on this host.",
                code="FFPROBE_NOT_AVAILABLE",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        proc = subprocess.run(
            [
                availability.ffprobe_executable,
                "-v",
                "error",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                str(media_path),
            ],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if proc.returncode != 0:
            raise KnowverseError(
                f"FFprobe failed for '{media_path.name}'.",
                code="FFPROBE_FAILED",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        data = json.loads(proc.stdout)
        fmt = data.get("format", {})
        streams = data.get("streams", [])
        v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
        a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

        return MediaProbeResult(
            file_path=str(media_path),
            format_name=fmt.get("format_name"),
            duration_seconds=float(fmt["duration"]) if fmt.get("duration") else None,
            size_bytes=int(fmt["size"]) if fmt.get("size") else None,
            width=int(v_stream["width"]) if v_stream and v_stream.get("width") else None,
            height=int(v_stream["height"]) if v_stream and v_stream.get("height") else None,
            video_codec=v_stream.get("codec_name") if v_stream else None,
            audio_codec=a_stream.get("codec_name") if a_stream else None,
            has_audio=a_stream is not None,
        )

    def compose(
        self,
        spec: CompositionSpec,
        *,
        output_path: Path,
        report_path: Path,
    ) -> CompositionResult:
        """Run a real FFmpeg MP4 export and inspect the output file."""
        availability = self.detect()
        if not availability.ffmpeg_available or not availability.ffmpeg_executable:
            raise KnowverseError(
                availability.message,
                code="FFMPEG_NOT_AVAILABLE",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        cmd, _ = self.build_command(
            spec,
            output_path=output_path,
            ffmpeg_executable=availability.ffmpeg_executable,
        )
        started = time.perf_counter()
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise KnowverseError(
                f"FFmpeg composition '{spec.composition_id}' timed out after {self.timeout_seconds}s.",
                code="FFMPEG_TIMEOUT",
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            ) from exc
        elapsed = round(time.perf_counter() - started, 3)

        if proc.returncode != 0:
            raise KnowverseError(
                f"FFmpeg composition '{spec.composition_id}' failed with exit code {proc.returncode}.",
                code="FFMPEG_EXPORT_FAILED",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        if not output_path.is_file() or output_path.stat().st_size == 0:
            raise KnowverseError(
                "FFmpeg exited cleanly but produced no non-empty MP4 output file.",
                code="FFMPEG_EMPTY_OUTPUT",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        probe_result = self.probe_media(output_path) if availability.ffprobe_available else None
        result = CompositionResult(
            composition_id=spec.composition_id,
            output_path=str(output_path),
            report_path=str(report_path),
            ffmpeg_executable=availability.ffmpeg_executable,
            expected_duration_seconds=compute_expected_duration_seconds(spec),
            elapsed_seconds=elapsed,
            command=cmd,
            probe=probe_result,
        )
        report_path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
        logger.info("Exported MP4 composition=%s elapsed=%.3fs", spec.composition_id, elapsed)
        return result
