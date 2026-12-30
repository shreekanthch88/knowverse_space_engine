"""Deterministic FFmpeg filter_complex builder for video transitions and audio sync."""

from __future__ import annotations

from engines.video_composition.schemas import (
    CompositionSpec,
    TransitionKind,
)


def compute_expected_duration_seconds(spec: CompositionSpec) -> float:
    """Compute final composed duration accounting for overlapping transitions."""
    ordered = sorted(spec.clips, key=lambda c: c.order)
    total = ordered[0].duration_seconds
    for prev_clip, next_clip in zip(ordered, ordered[1:]):
        overlap = prev_clip.transition_duration_seconds if prev_clip.transition_out != TransitionKind.CUT else 0.0
        total += next_clip.duration_seconds - overlap
    return round(total, 6)


def _xfade_name(kind: TransitionKind) -> str:
    if kind == TransitionKind.CROSS_DISSOLVE:
        return "fade"
    if kind == TransitionKind.FADE_BLACK:
        return "fadeblack"
    return "fade"


def build_video_filtergraph(spec: CompositionSpec) -> tuple[list[str], str]:
    """Build normalized scaling/padding and sequential xfade video filter chains.

    Returns:
        `(filter_expressions, output_label)`
    """
    ordered = sorted(spec.clips, key=lambda c: c.order)
    w, h, fps = spec.export.width, spec.export.height, spec.export.fps
    filters: list[str] = []

    for idx, clip in enumerate(ordered):
        filters.append(
            f"[{idx}:v]trim=duration={clip.duration_seconds:.3f},setpts=PTS-STARTPTS,"
            f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,format={spec.export.pixel_format}[v{idx}]"
        )

    if len(ordered) == 1:
        return filters, "[v0]"

    current_label = "[v0]"
    running_duration = ordered[0].duration_seconds
    for idx in range(1, len(ordered)):
        prev_clip = ordered[idx - 1]
        curr_clip = ordered[idx]
        next_label = f"[vx{idx}]"
        if prev_clip.transition_out == TransitionKind.CUT:
            filters.append(f"{current_label}[v{idx}]concat=n=2:v=1:a=0{next_label}")
            running_duration += curr_clip.duration_seconds
        else:
            dur = prev_clip.transition_duration_seconds
            offset = max(0.0, round(running_duration - dur, 3))
            trans_name = _xfade_name(prev_clip.transition_out)
            filters.append(
                f"{current_label}[v{idx}]xfade=transition={trans_name}:"
                f"duration={dur:.3f}:offset={offset:.3f}{next_label}"
            )
            running_duration += curr_clip.duration_seconds - dur
        current_label = next_label

    return filters, current_label


def build_audio_filtergraph(spec: CompositionSpec) -> tuple[list[str], str | None]:
    """Build audio track delay, volume, fade, and mix filter chains."""
    if not spec.audio_tracks:
        return [], None

    clip_count = len(spec.clips)
    filters: list[str] = []
    labels: list[str] = []
    total_dur = compute_expected_duration_seconds(spec)

    for idx, track in enumerate(spec.audio_tracks):
        input_idx = clip_count + idx
        chain: list[str] = [
            f"aresample={spec.export.audio_sample_rate}",
            f"volume={track.volume:.3f}",
        ]
        if track.fade_in_seconds > 0.0:
            chain.append(f"afade=t=in:st=0:d={track.fade_in_seconds:.3f}")
        if track.fade_out_seconds > 0.0:
            track_dur = track.duration_seconds or max(0.1, total_dur - track.start_seconds)
            fade_start = max(0.0, track_dur - track.fade_out_seconds)
            chain.append(f"afade=t=out:st={fade_start:.3f}:d={track.fade_out_seconds:.3f}")
        if track.start_seconds > 0.0:
            delay_ms = int(round(track.start_seconds * 1000.0))
            chain.append(f"adelay={delay_ms}|{delay_ms}")

        label = f"[a{idx}]"
        filters.append(f"[{input_idx}:a]{','.join(chain)}{label}")
        labels.append(label)

    if len(labels) == 1:
        return filters, labels[0]

    mixed_label = "[aout]"
    filters.append(
        f"{''.join(labels)}amix=inputs={len(labels)}:duration=longest:dropout_transition=2{mixed_label}"
    )
    return filters, mixed_label
