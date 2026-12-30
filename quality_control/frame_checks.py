"""Frame sequence integrity, missing-frame detection, and pure-Python PNG black-frame detection."""

from __future__ import annotations

import re
import struct
import zlib
from pathlib import Path

from quality_control.schemas import QCCheckResult, QCSeverity

_FRAME_NUM_RE = re.compile(r"(\d+)$")
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def check_frame_sequence(
    frames_dir: Path,
    *,
    expected_start: int = 1,
    expected_end: int | None = None,
) -> list[QCCheckResult]:
    """Detect missing, empty, or unreadable frames in a rendered image sequence."""
    results: list[QCCheckResult] = []
    if not frames_dir.is_dir():
        return [
            QCCheckResult(
                check_id="frames.dir_exists",
                category="frames",
                severity=QCSeverity.FAIL,
                message=f"Frames directory does not exist: {frames_dir}",
                target=str(frames_dir),
            )
        ]

    frame_files = sorted(
        p for p in frames_dir.iterdir() if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg"}
    )
    if not frame_files:
        return [
            QCCheckResult(
                check_id="frames.non_empty",
                category="frames",
                severity=QCSeverity.FAIL,
                message="No rendered frame images found.",
                target=str(frames_dir),
            )
        ]

    found_indices: dict[int, Path] = {}
    empty_frames: list[str] = []
    for path in frame_files:
        if path.stat().st_size == 0:
            empty_frames.append(path.name)
        match = _FRAME_NUM_RE.search(path.stem)
        if match:
            found_indices[int(match.group(1))] = path

    if empty_frames:
        results.append(
            QCCheckResult(
                check_id="frames.zero_byte",
                category="frames",
                severity=QCSeverity.FAIL,
                message=f"Detected {len(empty_frames)} zero-byte frame file(s).",
                details={"empty_frames": empty_frames},
            )
        )

    if found_indices:
        end_idx = expected_end if expected_end is not None else max(found_indices.keys())
        expected_set = set(range(expected_start, end_idx + 1))
        missing = sorted(expected_set - set(found_indices.keys()))
        if missing:
            results.append(
                QCCheckResult(
                    check_id="frames.missing",
                    category="frames",
                    severity=QCSeverity.FAIL,
                    message=f"Missing {len(missing)} frame(s) in sequence [{expected_start}..{end_idx}].",
                    details={"missing_frames": missing},
                )
            )
        else:
            results.append(
                QCCheckResult(
                    check_id="frames.complete",
                    category="frames",
                    severity=QCSeverity.PASS,
                    message=f"All {len(expected_set)} frame(s) present [{expected_start}..{end_idx}].",
                    details={"frame_count": len(expected_set)},
                )
            )
    else:
        results.append(
            QCCheckResult(
                check_id="frames.numbering",
                category="frames",
                severity=QCSeverity.WARNING,
                message="Frame filenames lack numeric suffixes; sequence gap check skipped.",
            )
        )

    return results


def _decode_png_mean_luminance(path: Path) -> float:
    """Decode an 8-bit non-interlaced PNG using stdlib only and return mean luminance [0..255]."""
    data = path.read_bytes()
    if not data.startswith(_PNG_SIGNATURE):
        raise ValueError("invalid PNG signature")

    offset = len(_PNG_SIGNATURE)
    width = height = bit_depth = color_type = interlace = 0
    idat_chunks: list[bytes] = []

    while offset + 8 <= len(data):
        length = struct.unpack(">I", data[offset : offset + 4])[0]
        chunk_type = data[offset + 4 : offset + 8]
        chunk_data = data[offset + 8 : offset + 8 + length]
        offset += 12 + length
        if len(chunk_data) != length:
            raise ValueError("truncated PNG chunk")
        if chunk_type == b"IHDR":
            width, height, bit_depth, color_type, _comp, _filt, interlace = struct.unpack(
                ">IIBBBBB", chunk_data
            )
        elif chunk_type == b"IDAT":
            idat_chunks.append(chunk_data)
        elif chunk_type == b"IEND":
            break

    if width == 0 or height == 0 or not idat_chunks:
        raise ValueError("incomplete PNG metadata or image data")
    if bit_depth != 8 or interlace != 0:
        raise ValueError(f"unsupported PNG format (bit_depth={bit_depth}, interlace={interlace})")

    channels_map = {0: 1, 2: 3, 4: 2, 6: 4}
    bpp = channels_map.get(color_type)
    if bpp is None:
        raise ValueError(f"unsupported PNG color_type={color_type}")

    raw = zlib.decompress(b"".join(idat_chunks))
    stride = width * bpp
    expected_len = height * (1 + stride)
    if len(raw) < expected_len:
        raise ValueError("decompressed PNG buffer shorter than expected")

    prev_row = bytearray(stride)
    lum_sum = 0.0
    pixel_count = 0
    pos = 0

    for _ in range(height):
        filt = raw[pos]
        pos += 1
        row = bytearray(raw[pos : pos + stride])
        pos += stride

        if filt == 1:  # Sub
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif filt == 2:  # Up
            for i in range(stride):
                row[i] = (row[i] + prev_row[i]) & 0xFF
        elif filt == 3:  # Average
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((left + prev_row[i]) >> 1)) & 0xFF
        elif filt == 4:  # Paeth
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                b = prev_row[i]
                c = prev_row[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row[i] = (row[i] + pr) & 0xFF
        elif filt != 0:
            raise ValueError(f"unsupported PNG filter type {filt}")

        if color_type in (0, 4):
            for x in range(0, stride, bpp):
                lum_sum += row[x]
                pixel_count += 1
        else:
            for x in range(0, stride, bpp):
                r, g, b = row[x], row[x + 1], row[x + 2]
                lum_sum += 0.2126 * r + 0.7152 * g + 0.0722 * b
                pixel_count += 1
        prev_row = row

    return round(lum_sum / max(1, pixel_count), 3)


def check_black_frames(
    frames_dir: Path,
    *,
    luminance_threshold: float = 5.0,
) -> list[QCCheckResult]:
    """Scan PNG frames for near-black or corrupt image data."""
    if not frames_dir.is_dir():
        return []

    png_files = sorted(p for p in frames_dir.iterdir() if p.is_file() and p.suffix.lower() == ".png")
    if not png_files:
        return []

    black_frames: list[dict[str, object]] = []
    corrupt_frames: list[dict[str, object]] = []

    for path in png_files:
        if path.stat().st_size == 0:
            corrupt_frames.append({"frame": path.name, "error": "zero-byte file"})
            continue
        try:
            mean_lum = _decode_png_mean_luminance(path)
        except (OSError, ValueError, zlib.error, struct.error) as exc:
            corrupt_frames.append({"frame": path.name, "error": str(exc)})
            continue
        if mean_lum <= luminance_threshold:
            black_frames.append({"frame": path.name, "mean_luminance": mean_lum})

    results: list[QCCheckResult] = []
    if corrupt_frames:
        results.append(
            QCCheckResult(
                check_id="frames.corrupt_png",
                category="frames",
                severity=QCSeverity.FAIL,
                message=f"Detected {len(corrupt_frames)} corrupt or unreadable PNG frame(s).",
                details={"corrupt_frames": corrupt_frames},
            )
        )
    if black_frames:
        results.append(
            QCCheckResult(
                check_id="frames.black_detected",
                category="frames",
                severity=QCSeverity.FAIL,
                message=f"Detected {len(black_frames)} black frame(s) (mean luminance <= {luminance_threshold}).",
                details={"black_frames": black_frames, "threshold": luminance_threshold},
            )
        )
    if not corrupt_frames and not black_frames:
        results.append(
            QCCheckResult(
                check_id="frames.visual_luminance",
                category="frames",
                severity=QCSeverity.PASS,
                message=f"All {len(png_files)} PNG frame(s) decoded cleanly with no black frames detected.",
                details={"checked_frames": len(png_files), "threshold": luminance_threshold},
            )
        )
    return results
