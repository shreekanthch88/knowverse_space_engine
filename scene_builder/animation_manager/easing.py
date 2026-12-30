"""Deterministic easing functions for keyframe and camera interpolation."""

from __future__ import annotations

import math
from enum import StrEnum


class EasingType(StrEnum):
    """Supported interpolation easing curves."""

    LINEAR = "linear"
    HOLD = "hold"
    EASE_IN_QUAD = "ease_in_quad"
    EASE_OUT_QUAD = "ease_out_quad"
    EASE_IN_OUT_QUAD = "ease_in_out_quad"
    EASE_IN_OUT_CUBIC = "ease_in_out_cubic"
    EASE_IN_OUT_SINE = "ease_in_out_sine"


def apply_easing(t: float, easing: EasingType = EasingType.LINEAR) -> float:
    """Evaluate easing curve for normalized progress `t` clamped to [0.0, 1.0]."""
    u = max(0.0, min(1.0, float(t)))

    if easing == EasingType.LINEAR:
        return u
    if easing == EasingType.HOLD:
        return 0.0 if u < 1.0 else 1.0
    if easing == EasingType.EASE_IN_QUAD:
        return u * u
    if easing == EasingType.EASE_OUT_QUAD:
        return 1.0 - (1.0 - u) * (1.0 - u)
    if easing == EasingType.EASE_IN_OUT_QUAD:
        return 2.0 * u * u if u < 0.5 else 1.0 - ((-2.0 * u + 2.0) ** 2) / 2.0
    if easing == EasingType.EASE_IN_OUT_CUBIC:
        return 4.0 * u * u * u if u < 0.5 else 1.0 - ((-2.0 * u + 2.0) ** 3) / 2.0
    if easing == EasingType.EASE_IN_OUT_SINE:
        return -(math.cos(math.pi * u) - 1.0) / 2.0

    raise ValueError(f"Unsupported easing type: {easing}")
