"""Automated tests for Phase 9 Quality Control using real intentionally defective media."""

from __future__ import annotations

import math
import struct
import wave
import zlib
from pathlib import Path

from fastapi import status
from fastapi.testclient import TestClient

from backend.app.schemas import (
    AssetReference,
    ProjectResolution,
    ProjectSchema,
    RepresentationLevel,
    SceneSchema,
    SceneTiming,
    ScientificDisclosure,
    SubjectFamily,
)
from quality_control import (
    QCSeverity,
    QualityControlEngine,
    check_av_sync,
    check_black_frames,
    check_frame_sequence,
    check_mp4_integrity,
    check_wav_audio,
)


def _write_png(path: Path, rgb: tuple[int, int, int], width: int = 8, height: int = 8) -> None:
    """Create a minimal valid 8-bit RGB PNG using Python stdlib only."""
    def _chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + bytes(rgb) * width for _ in range(height))
    idat = zlib.compress(raw)
    png_bytes = b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")
    path.write_bytes(png_bytes)


def _write_mp4_box(box_type: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", 8 + len(payload)) + box_type + payload


def _write_wav(path: Path, *, duration_s: float = 2.0, amplitude: int = 8000, sample_rate: int = 16000) -> None:
    frame_count = int(duration_s * sample_rate)
    samples = [
        int(amplitude * math.sin(2.0 * math.pi * 440.0 * i / sample_rate))
        for i in range(frame_count)
    ]
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(struct.pack(f"<{len(samples)}h", *samples))


def test_frame_checks_detect_missing_zero_byte_corrupt_and_black_frames(tmp_path: Path) -> None:
    frames_dir = tmp_path / "frames"
    frames_dir.mkdir()
    _write_png(frames_dir / "frame_0001.png", (200, 120, 40))   # Bright valid
    _write_png(frames_dir / "frame_0002.png", (0, 0, 0))        # Pure black!
    # frame_0003.png intentionally MISSING!
    (frames_dir / "frame_0004.png").write_bytes(b"")            # Zero-byte!
    (frames_dir / "frame_0005.png").write_bytes(b"not-a-png")   # Corrupt!

    seq_checks = check_frame_sequence(frames_dir, expected_start=1, expected_end=5)
    seq_ids = {c.check_id: c.severity for c in seq_checks}
    assert seq_ids["frames.missing"] == QCSeverity.FAIL
    assert seq_ids["frames.zero_byte"] == QCSeverity.FAIL

    lum_checks = check_black_frames(frames_dir, luminance_threshold=5.0)
    lum_ids = {c.check_id: c.severity for c in lum_checks}
    assert lum_ids["frames.black_detected"] == QCSeverity.FAIL
    assert lum_ids["frames.corrupt_png"] == QCSeverity.FAIL

    # Clean sequence passes
    clean_dir = tmp_path / "clean_frames"
    clean_dir.mkdir()
    _write_png(clean_dir / "frame_0001.png", (180, 100, 50))
    _write_png(clean_dir / "frame_0002.png", (150, 90, 40))
    assert all(c.severity == QCSeverity.PASS for c in check_frame_sequence(clean_dir, expected_end=2))
    assert all(c.severity == QCSeverity.PASS for c in check_black_frames(clean_dir))


def test_mp4_integrity_wav_audio_and_av_sync_checks(tmp_path: Path) -> None:
    # Valid minimal MP4 container (ftyp + moov + mdat)
    good_mp4 = tmp_path / "good.mp4"
    good_mp4.write_bytes(
        _write_mp4_box(b"ftyp", b"isom\x00\x00\x02\x00isom")
        + _write_mp4_box(b"moov", b"\x00" * 16)
        + _write_mp4_box(b"mdat", b"\x00" * 16)
    )
    assert check_mp4_integrity(good_mp4).severity == QCSeverity.PASS

    # Missing moov atom
    bad_mp4 = tmp_path / "truncated.mp4"
    bad_mp4.write_bytes(_write_mp4_box(b"ftyp", b"isom\x00\x00\x02\x00isom") + _write_mp4_box(b"mdat", b"\x00" * 16))
    assert check_mp4_integrity(bad_mp4).severity == QCSeverity.FAIL

    # Corrupt signature
    fake_mp4 = tmp_path / "fake.mp4"
    fake_mp4.write_bytes(b"THIS IS DEFINITELY NOT AN MP4 FILE CONTENT!")
    assert check_mp4_integrity(fake_mp4).severity == QCSeverity.FAIL

    # Valid vs silent vs corrupt WAV
    good_wav = tmp_path / "tone.wav"
    _write_wav(good_wav, duration_s=2.0, amplitude=8000)
    res_good, dur_good = check_wav_audio(good_wav)
    assert res_good.severity == QCSeverity.PASS
    assert dur_good == 2.0

    silent_wav = tmp_path / "silent.wav"
    _write_wav(silent_wav, duration_s=2.0, amplitude=0)
    res_silent, _ = check_wav_audio(silent_wav)
    assert res_silent.severity == QCSeverity.WARNING
    assert res_silent.check_id == "audio.silent"

    bad_wav = tmp_path / "corrupt.wav"
    bad_wav.write_bytes(b"corrupt")
    res_bad, _ = check_wav_audio(bad_wav)
    assert res_bad.severity == QCSeverity.FAIL

    # A/V sync pass vs drift failure
    assert check_av_sync(video_duration_seconds=2.0, audio_duration_seconds=2.1).severity == QCSeverity.PASS
    assert check_av_sync(video_duration_seconds=2.0, audio_duration_seconds=3.5).severity == QCSeverity.FAIL


def test_engine_never_certifies_scientific_accuracy_automatically(tmp_path: Path) -> None:
    frames_dir = tmp_path / "frames"
    frames_dir.mkdir()
    _write_png(frames_dir / "frame_0001.png", (200, 120, 40))

    mp4 = tmp_path / "out.mp4"
    mp4.write_bytes(
        _write_mp4_box(b"ftyp", b"isom\x00\x00\x02\x00isom")
        + _write_mp4_box(b"moov", b"\x00" * 16)
    )
    wav = tmp_path / "vo.wav"
    _write_wav(wav, duration_s=5.0, amplitude=7000)

    log_file = tmp_path / "render.log"
    log_file.write_text("INFO render started\nERROR failed shader compile\n", encoding="utf-8")

    project = ProjectSchema(
        project_id="qc-bh-test",
        name="QC Black Hole Test",
        subject_family=SubjectFamily.ASTRONOMY,
        topic="Black Holes",
        resolution=ProjectResolution(width=540, height=960, fps=24),
        scenes=[
            SceneSchema(
                scene_id="s1",
                order=0,
                title="Disk",
                timing=SceneTiming(start_seconds=0.0, duration_seconds=5.0, fps=24),
            )
        ],
        assets=[
            AssetReference(
                asset_id="cc-no-attr",
                name="Music Track",
                asset_type="music",
                source="https://example.org/music",
                license_name="CC-BY 4.0",
                attribution="",  # Missing required CC-BY attribution!
                commercial_use_allowed=True,
            ),
            AssetReference(
                asset_id="non-commercial",
                name="Texture",
                asset_type="texture",
                source="https://example.org/tex",
                license_name="CC-BY-NC 4.0",
                commercial_use_allowed=False,
            ),
        ],
        scientific_disclosure=ScientificDisclosure(
            representation_level=RepresentationLevel.APPROXIMATE_SIMULATION,
            assumptions=["Non-rotating Schwarzschild reference"],
            units=["km", "solar masses"],
            sources=["Introductory GR textbook"],
            limitations=["Not a full GRMHD simulation"],
            reviewed=False,  # Human review NOT complete
        ),
    )

    report = QualityControlEngine().evaluate_project(
        project,
        frames_dir=frames_dir,
        expected_frames=1,
        video_path=mp4,
        audio_path=wav,
        actual_width=540,
        actual_height=960,
        actual_video_duration=5.0,
        render_log_path=log_file,
    )

    assert report.technical_passed is False  # Caught ERROR line in render log
    assert report.asset_licensing_passed is False
    assert report.scientific_review_status == "human_review_required"
    assert report.overall_release_ready is False
    assert "do NOT certify scientific accuracy" in report.scientific_accuracy_note


def test_qc_api_endpoint_reviews_project(client: TestClient) -> None:
    create_res = client.post(
        "/api/v1/projects",
        json={
            "project_id": "qc-api-proj",
            "name": "QC API Demo",
            "subject_family": "physics",
            "topic": "Gravity",
        },
    )
    assert create_res.status_code == status.HTTP_201_CREATED

    qc_res = client.post("/api/v1/qc/projects/qc-api-proj/review", json={})
    assert qc_res.status_code == status.HTTP_200_OK
    data = qc_res.json()
    assert data["project_id"] == "qc-api-proj"
    assert data["scientific_review_status"] == "incomplete_disclosure"
    assert data["overall_release_ready"] is False
    assert "do NOT certify scientific accuracy" in data["scientific_accuracy_note"]
