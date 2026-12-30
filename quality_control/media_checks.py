"""MP4 integrity, WAV audio validation, resolution/duration, and A/V sync checks."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

from quality_control.schemas import QCCheckResult, QCSeverity


def check_mp4_integrity(video_path: Path) -> QCCheckResult:
    """Perform pure-stdlib ISO BMFF / MP4 container integrity verification."""
    if not video_path.is_file():
        return QCCheckResult(
            check_id="video.file_exists",
            category="video",
            severity=QCSeverity.FAIL,
            message=f"Video file does not exist: {video_path}",
            target=str(video_path),
        )
    size = video_path.stat().st_size
    if size < 24:
        return QCCheckResult(
            check_id="video.mp4_integrity",
            category="video",
            severity=QCSeverity.FAIL,
            message=f"MP4 file is empty or truncated ({size} bytes).",
            target=str(video_path),
            details={"size_bytes": size},
        )

    data = video_path.read_bytes()
    if data[4:8] != b"ftyp":
        return QCCheckResult(
            check_id="video.mp4_signature",
            category="video",
            severity=QCSeverity.FAIL,
            message="Missing ISO BMFF 'ftyp' header box; file is not a valid MP4 container.",
            target=str(video_path),
        )

    offset = 0
    boxes: list[str] = []
    truncated = False
    while offset + 8 <= len(data):
        box_size = struct.unpack(">I", data[offset : offset + 4])[0]
        box_type = data[offset + 4 : offset + 8].decode("ascii", errors="replace")
        if box_size == 0:
            boxes.append(box_type)
            break
        if box_size == 1:
            if offset + 16 > len(data):
                truncated = True
                break
            box_size = struct.unpack(">Q", data[offset + 8 : offset + 16])[0]
        if box_size < 8 or offset + box_size > len(data):
            truncated = True
            break
        boxes.append(box_type)
        offset += box_size

    if truncated or "moov" not in boxes:
        return QCCheckResult(
            check_id="video.mp4_structure",
            category="video",
            severity=QCSeverity.FAIL,
            message="MP4 container appears truncated or missing required 'moov' atom.",
            target=str(video_path),
            details={"boxes_found": boxes, "truncated": truncated},
        )

    return QCCheckResult(
        check_id="video.mp4_structure",
        category="video",
        severity=QCSeverity.PASS,
        message="MP4 container boxes ('ftyp' and 'moov') parsed cleanly.",
        target=str(video_path),
        details={"size_bytes": size, "boxes_found": boxes},
    )


def check_wav_audio(audio_path: Path, *, silence_rms_threshold: float = 10.0) -> tuple[QCCheckResult, float | None]:
    """Validate PCM WAV readability, sample rate, duration, and detect pure silence."""
    if not audio_path.is_file():
        return (
            QCCheckResult(
                check_id="audio.file_exists",
                category="audio",
                severity=QCSeverity.FAIL,
                message=f"Audio file does not exist: {audio_path}",
                target=str(audio_path),
            ),
            None,
        )

    try:
        with wave.open(str(audio_path), "rb") as wav:
            channels = wav.getnchannels()
            sample_width = wav.getsampwidth()
            sample_rate = wav.getframerate()
            frame_count = wav.getnframes()
            raw = wav.readframes(frame_count)
    except (OSError, wave.Error, EOFError) as exc:
        return (
            QCCheckResult(
                check_id="audio.wav_integrity",
                category="audio",
                severity=QCSeverity.FAIL,
                message=f"Audio file is unreadable or corrupt: {exc}",
                target=str(audio_path),
            ),
            None,
        )

    if sample_rate <= 0 or frame_count == 0:
        return (
            QCCheckResult(
                check_id="audio.empty",
                category="audio",
                severity=QCSeverity.FAIL,
                message="Audio track contains zero frames.",
                target=str(audio_path),
            ),
            0.0,
        )

    duration = round(frame_count / float(sample_rate), 4)
    rms: float | None = None
    if sample_width == 2 and raw:
        sample_count = len(raw) // 2
        if sample_count > 0:
            step = max(1, sample_count // 10000)
            sq_sum = 0.0
            counted = 0
            for idx in range(0, sample_count, step):
                sample = struct.unpack_from("<h", raw, idx * 2)[0]
                sq_sum += sample * sample
                counted += 1
            rms = round(math.sqrt(sq_sum / max(1, counted)), 2)

    if rms is not None and rms <= silence_rms_threshold:
        return (
            QCCheckResult(
                check_id="audio.silent",
                category="audio",
                severity=QCSeverity.WARNING,
                message=f"Audio track appears nearly silent (RMS={rms}).",
                target=str(audio_path),
                details={"duration_seconds": duration, "sample_rate": sample_rate, "channels": channels, "rms": rms},
            ),
            duration,
        )

    return (
        QCCheckResult(
            check_id="audio.valid",
            category="audio",
            severity=QCSeverity.PASS,
            message=f"Audio track valid ({duration}s, {sample_rate} Hz, {channels} ch).",
            target=str(audio_path),
            details={"duration_seconds": duration, "sample_rate": sample_rate, "channels": channels, "rms": rms},
        ),
        duration,
    )


def check_av_sync(
    *,
    video_duration_seconds: float,
    audio_duration_seconds: float,
    max_drift_seconds: float = 0.25,
) -> QCCheckResult:
    """Verify audio and video durations stay within allowed synchronization drift."""
    drift = round(abs(video_duration_seconds - audio_duration_seconds), 4)
    if drift > max_drift_seconds:
        return QCCheckResult(
            check_id="sync.av_drift",
            category="sync",
            severity=QCSeverity.FAIL,
            message=(
                f"Audio/video duration mismatch of {drift}s exceeds tolerance ({max_drift_seconds}s)."
            ),
            details={
                "video_duration_seconds": video_duration_seconds,
                "audio_duration_seconds": audio_duration_seconds,
                "drift_seconds": drift,
                "max_drift_seconds": max_drift_seconds,
            },
        )
    return QCCheckResult(
        check_id="sync.av_drift",
        category="sync",
        severity=QCSeverity.PASS,
        message=f"Audio/video durations synchronized (drift={drift}s <= {max_drift_seconds}s).",
        details={"drift_seconds": drift, "max_drift_seconds": max_drift_seconds},
    )


def check_resolution_and_duration(
    *,
    actual_width: int | None,
    actual_height: int | None,
    expected_width: int,
    expected_height: int,
    actual_duration_seconds: float | None,
    expected_duration_seconds: float,
    duration_tolerance_seconds: float = 0.5,
) -> list[QCCheckResult]:
    """Validate actual output resolution and duration against target specs."""
    results: list[QCCheckResult] = []
    if actual_width != expected_width or actual_height != expected_height:
        results.append(
            QCCheckResult(
                check_id="video.resolution",
                category="video",
                severity=QCSeverity.FAIL,
                message=(
                    f"Resolution mismatch: expected {expected_width}x{expected_height}, "
                    f"got {actual_width}x{actual_height}."
                ),
            )
        )
    else:
        results.append(
            QCCheckResult(
                check_id="video.resolution",
                category="video",
                severity=QCSeverity.PASS,
                message=f"Resolution matches target ({actual_width}x{actual_height}).",
            )
        )

    if actual_duration_seconds is None:
        results.append(
            QCCheckResult(
                check_id="video.duration",
                category="video",
                severity=QCSeverity.FAIL,
                message="Actual video duration is unavailable.",
            )
        )
    else:
        diff = round(abs(actual_duration_seconds - expected_duration_seconds), 4)
        if diff > duration_tolerance_seconds:
            results.append(
                QCCheckResult(
                    check_id="video.duration",
                    category="video",
                    severity=QCSeverity.FAIL,
                    message=(
                        f"Duration mismatch: expected {expected_duration_seconds}s, "
                        f"got {actual_duration_seconds}s (diff={diff}s)."
                    ),
                )
            )
        else:
            results.append(
                QCCheckResult(
                    check_id="video.duration",
                    category="video",
                    severity=QCSeverity.PASS,
                    message=f"Duration within tolerance ({actual_duration_seconds}s vs {expected_duration_seconds}s).",
                )
            )
    return results
