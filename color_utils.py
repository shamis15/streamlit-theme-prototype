"""Small color helpers: hex parsing, luminance, contrast and brand-red comparison."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

_HEX_RE = re.compile(r"^#(?:[0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})$")
_MAX_RGB_DISTANCE = math.sqrt(3 * 255**2)

STREAMLIT_RED = "#ff4b4b"


def normalize_hex(value: object) -> str | None:
    """Return ``value`` as lowercase ``#rrggbb`` or ``None`` if it is not a hex color."""
    if not isinstance(value, str):
        return None
    candidate = value.strip().lower()
    if not _HEX_RE.match(candidate):
        return None
    digits = candidate[1:]
    if len(digits) == 3:
        digits = "".join(char * 2 for char in digits)
    return f"#{digits[:6]}"


def to_rgb(color: str) -> tuple[int, int, int]:
    return (int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16))


def from_rgb(rgb: tuple[float, float, float]) -> str:
    red, green, blue = (max(0, min(255, round(channel))) for channel in rgb)
    return f"#{red:02x}{green:02x}{blue:02x}"


def mix(first: str, second: str, weight: float) -> str:
    """Blend ``first`` toward ``second``; ``weight`` is the share of ``second``."""
    a, b = to_rgb(first), to_rgb(second)
    return from_rgb(tuple(x + (y - x) * weight for x, y in zip(a, b, strict=True)))  # type: ignore[arg-type]


def relative_luminance(color: str) -> float:
    def linearize(channel: int) -> float:
        value = channel / 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = (linearize(channel) for channel in to_rgb(color))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast_ratio(first: str, second: str) -> float:
    lighter, darker = sorted(
        (relative_luminance(first), relative_luminance(second)), reverse=True
    )
    return (lighter + 0.05) / (darker + 0.05)


def readable_text_color(background: str) -> str:
    """Pick black or white text, whichever contrasts more with ``background``."""
    if contrast_ratio(background, "#000000") >= contrast_ratio(background, "#ffffff"):
        return "#000000"
    return "#ffffff"


@dataclass(frozen=True)
class ColorComparison:
    """How a color differs from a reference color."""

    channel_diff: tuple[int, int, int]
    luminance_diff: float
    distance_percent: float

    @property
    def is_identical(self) -> bool:
        return self.channel_diff == (0, 0, 0)

    @property
    def channel_label(self) -> str:
        red, green, blue = self.channel_diff
        return f"ΔR {red:+d} · ΔG {green:+d} · ΔB {blue:+d}"

    @property
    def luminance_label(self) -> str:
        return f"ΔL {self.luminance_diff * 100:+.1f} pts"


def compare_colors(color: str, reference: str = STREAMLIT_RED) -> ColorComparison:
    """Compare ``color`` to ``reference`` by RGB channels, luminance and distance."""
    rgb, ref_rgb = to_rgb(color), to_rgb(reference)
    channel_diff = (
        rgb[0] - ref_rgb[0],
        rgb[1] - ref_rgb[1],
        rgb[2] - ref_rgb[2],
    )
    distance = math.sqrt(sum(delta**2 for delta in channel_diff))
    return ColorComparison(
        channel_diff=channel_diff,
        luminance_diff=relative_luminance(color) - relative_luminance(reference),
        distance_percent=distance / _MAX_RGB_DISTANCE * 100,
    )


def tinted_surface(background: str, color: str, weight: float = 0.16) -> str:
    """Return the soft surface a named color forms over ``background`` (e.g. an alert)."""
    return mix(background, color, weight)


def readable_text_on_tint(
    color: str, background: str, *, dark: bool, target: float = 4.5
) -> str:
    """Shift ``color`` toward black (light themes) or white (dark themes) until it is
    readable on its own soft surface over ``background``."""
    surface = tinted_surface(background, color)
    toward = "#ffffff" if dark else "#000000"
    for step in range(21):
        candidate = mix(color, toward, step * 0.05)
        if contrast_ratio(candidate, surface) >= target:
            return candidate
    return toward
