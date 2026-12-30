"""Unit and API tests for Phase 7 FFmpeg Cinematic Video Composition Engine."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app.core.exceptions import KnowverseError
from engines.video_composition import (
    AudioRole,
    AudioTrackSpec,
    CompositionSpec,
    ExportPresetName,
    FFmpegAdapter,
    FFmpegAvailability,
    TransitionKind,
    VideoClipSpec,
    VideoCompositionService,
    build_audio_filtergraph,
    build_video_filtergraph,
    compute_expected_duration_seconds,
    get_export_preset,
)


def _sample_spec(*, preset: ExportPresetName = ExportPresetName.VERTICAL_PREVIEW) -> CompositionSpec:
    return CompositionSpec(
        composition_id="bh-explainer-01",
        title="Black Hole Explainer",
        clips=[
            VideoClipSpec(
                clip_id="clip-intro",
                source_path="renders/scene1.mp4",
                order=0,
                duration_seconds=8.0,
                transition_out=TransitionKind.CROSS_DISSOLVE,
                transition_duration_seconds=1.0,
            ),
            VideoClipSpec(
                clip_id="clip-disk",
                source_path="renders/scene2.mp4",
                order=1,
                duration_seconds=10.0,
                transition_out=TransitionKind.FADE_BLACK,
                transition_duration_seconds=0.5,
            ),
            VideoClipSpec(
                clip_id="clip-outro",
                source_path="renders/scene3.mp4",
                order=2,
                duration_seconds=6.0,
            ),
        ],
        audio_tracks=[
            AudioTrackSpec(
                track_id="vo-main",
                role=AudioRole.NARRATION,
                source_path="assets/narration.wav",
                start_seconds=0.5,
                volume=1.0,
            ),
            AudioTrackSpec(
                track_id="bgm-space",
                role=AudioRole.MUSIC,
                source_path="assets/drone.wav",
                volume=0.25,
                fade_in_seconds=1.0,
                fade_out_seconds=1.5,
            ),
        ],
        export=get_export_preset(preset),
    )


def test_export_presets_vertical_and_horizontal() -> None:
    v_prev = get_export_preset(ExportPresetName.VERTICAL_PREVIEW)
    v_std = get_export_preset(ExportPresetName.VERTICAL_STANDARD)
    h_prev = get_export_preset(ExportPresetName.HORIZONTAL_PREVIEW)
    h_std = get_export_preset(ExportPresetName.HORIZONTAL_STANDARD)

    assert v_prev.aspect_ratio_label == "9:16"
    assert (v_std.width, v_std.height) == (1080, 1920)
    assert h_prev.aspect_ratio_label == "16:9"
    assert (h_std.width, h_std.height) == (1920, 1080)


def test_timeline_duration_and_filtergraph_generation() -> None:
    spec = _sample_spec()
    # 8 + 10 - 1.0 + 6 - 0.5 = 22.5s
    assert compute_expected_duration_seconds(spec) == 22.5

    v_filters, v_out = build_video_filtergraph(spec)
    assert len(v_filters) == 5
    assert "xfade=transition=fade:duration=1.000:offset=7.000" in v_filters[3]
    assert "xfade=transition=fadeblack:duration=0.500:offset=16.500" in v_filters[4]
    assert v_out == "[vx2]"

    a_filters, a_out = build_audio_filtergraph(spec)
    assert len(a_filters) == 3
    assert "adelay=500|500" in a_filters[0]
    assert "afade=t=in" in a_filters[1]
    assert "amix=inputs=2" in a_filters[2]
    assert a_out == "[aout]"


def test_composition_validation_rejects_bad_clips_and_transitions() -> None:
    with pytest.raises(ValidationError):
        VideoClipSpec(
            clip_id="bad-cut",
            source_path="a.mp4",
            order=0,
            duration_seconds=5.0,
            transition_out=TransitionKind.CUT,
            transition_duration_seconds=0.5,
        )

    with pytest.raises(ValidationError):
        CompositionSpec(
            composition_id="bad-overlap",
            title="Overlap",
            clips=[
                VideoClipSpec(
                    clip_id="c1",
                    source_path="a.mp4",
                    order=0,
                    duration_seconds=5.0,
                    transition_out=TransitionKind.CROSS_DISSOLVE,
                    transition_duration_seconds=3.0,
                ),
                VideoClipSpec(
                    clip_id="c2",
                    source_path="b.mp4",
                    order=1,
                    duration_seconds=2.5,
                ),
            ],
        )


def test_ffmpeg_adapter_unavailable_and_mocked_compose(tmp_path: Path) -> None:
    """Tests FFmpeg CLI contract with mocked subprocess (NOT a real MP4 render)."""
    adapter = FFmpegAdapter()
    spec = _sample_spec()
    out_mp4 = tmp_path / "out.mp4"
    report = tmp_path / "report.json"

    with patch("engines.video_composition.ffmpeg_adapter._resolve_tool", return_value=None):
        avail = adapter.detect()
        assert avail.ffmpeg_available is False
        assert avail.ffprobe_available is False
        with pytest.raises(KnowverseError) as exc_info:
            adapter.compose(spec, output_path=out_mp4, report_path=report)
        assert exc_info.value.code == "FFMPEG_NOT_AVAILABLE"
        assert exc_info.value.status_code == status.HTTP_503_SERVICE_UNAVAILABLE

    fake_avail = FFmpegAvailability(
        ffmpeg_available=True,
        ffmpeg_executable="C:/mock/ffmpeg.exe",
        ffmpeg_version="ffmpeg mock",
        ffprobe_available=True,
        ffprobe_executable="C:/mock/ffprobe.exe",
        ffprobe_version="ffprobe mock",
        message="mocked",
    )

    def fake_run(cmd, **_kwargs):
        if "ffmpeg.exe" in cmd[0]:
            Path(cmd[-1]).write_bytes(b"ftypmp42-mock")
            return MagicMock(returncode=0, stdout="", stderr="")
        probe_payload = {
            "format": {"format_name": "mov,mp4", "duration": "22.5", "size": "13"},
            "streams": [
                {"codec_type": "video", "codec_name": "h264", "width": 540, "height": 960},
                {"codec_type": "audio", "codec_name": "aac"},
            ],
        }
        return MagicMock(returncode=0, stdout=json.dumps(probe_payload), stderr="")

    with patch.object(adapter, "detect", return_value=fake_avail), patch(
        "engines.video_composition.ffmpeg_adapter.subprocess.run", side_effect=fake_run
    ):
        result = adapter.compose(spec, output_path=out_mp4, report_path=report)
        assert result.expected_duration_seconds == 22.5
        assert result.probe is not None
        assert result.probe.has_audio is True
        assert result.probe.video_codec == "h264"
        assert report.is_file()


def test_composition_api_status_presets_plan_and_export(client: TestClient) -> None:
    st = client.get("/api/v1/engines/composition/status")
    assert st.status_code == status.HTTP_200_OK
    assert isinstance(st.json()["ffmpeg_available"], bool)

    presets = client.get("/api/v1/engines/composition/presets")
    assert presets.status_code == status.HTTP_200_OK
    assert len(presets.json()) == 4

    spec_json = _sample_spec(preset=ExportPresetName.HORIZONTAL_STANDARD).model_dump(mode="json")
    plan = client.post("/api/v1/engines/composition/plan", json=spec_json)
    assert plan.status_code == status.HTTP_200_OK
    assert plan.json()["aspect_ratio_label"] == "16:9"
    assert plan.json()["expected_duration_seconds"] == 22.5
    assert "-movflags" in plan.json()["command_preview"]

    if not st.json()["ffmpeg_available"]:
        exp = client.post("/api/v1/engines/composition/export", json=spec_json)
        assert exp.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
        assert exp.json()["code"] == "FFMPEG_NOT_AVAILABLE"
