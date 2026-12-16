"""Categorical chart palettes for Cherry and Crimson, plus accessibility metrics.

Each palette keeps Streamlit's current color sequence (blue pair, red pair, teal and
green, orange pair, purple, gray). Colors are generated in OKLCH so every slot is as
saturated as sRGB allows at a chosen contrast ratio against the background, and the
red slots follow the theme's own red.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass
from typing import Final, Literal

import numpy as np
from color_utils import contrast_ratio

Mode = Literal["light", "dark"]

# Streamlit's current categorical sequence (frontend/lib/src/theme/getColors.ts).
STOCK_LIGHT: Final = (
    "#0068c9",  # blue80
    "#83c9ff",  # blue40
    "#ff2b2b",  # red80
    "#ffabab",  # red40
    "#29b09d",  # blueGreen80
    "#7defa1",  # green40
    "#ff8700",  # orange80
    "#ffd16a",  # orange50
    "#6d3fc0",  # purple80
    "#d5dae5",  # gray40
)
STOCK_DARK: Final = (
    "#83c9ff",  # blue40
    "#0068c9",  # blue80
    "#ffabab",  # red40
    "#ff2b2b",  # red80
    "#7defa1",  # green40
    "#29b09d",  # blueGreen80
    "#ffd16a",  # orange50
    "#ff8700",  # orange80
    "#6d3fc0",  # purple80
    "#d5dae5",  # gray40
)
STOCK: Final = {"light": STOCK_LIGHT, "dark": STOCK_DARK}
BACKGROUND: Final = {"light": "#ffffff", "dark": "#171614"}
SLOT_NAMES: Final = ("Blue", "Light blue", "Red", "Light red", "Teal") + (
    "Light green",
    "Orange",
    "Amber",
    "Purple",
    "Gray",
)
SLOT_NAMES_DARK: Final = ("Light blue", "Blue", "Light red", "Red", "Light green") + (
    "Teal",
    "Amber",
    "Orange",
    "Purple",
    "Gray",
)
GRAPHICS_MIN_CONTRAST: Final = 3.0


# --- OKLCH helpers ---------------------------------------------------------


def _to_linear(value: float) -> float:
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def _from_linear(value: float) -> float:
    return 12.92 * value if value <= 0.0031308 else 1.055 * value ** (1 / 2.4) - 0.055


def hex_to_oklch(color: str) -> tuple[float, float, float]:
    r, g, b = (_to_linear(int(color[i : i + 2], 16) / 255) for i in (1, 3, 5))
    l_ = np.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m_ = np.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s_ = np.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    lightness = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    b2 = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    return (
        float(lightness),
        float(math.hypot(a, b2)),
        math.degrees(math.atan2(b2, a)) % 360,
    )


def _oklch_to_rgb(lightness: float, chroma: float, hue: float) -> tuple[float, ...]:
    a = chroma * math.cos(math.radians(hue))
    b = chroma * math.sin(math.radians(hue))
    l_ = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (lightness - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (
        4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
        -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
        -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_,
    )


def _in_gamut(rgb: tuple[float, ...]) -> bool:
    return all(-1e-4 <= c <= 1 + 1e-4 for c in rgb)


def oklch_to_hex(lightness: float, chroma: float, hue: float) -> str:
    rgb = _oklch_to_rgb(lightness, chroma, hue)
    channels = (round(255 * _from_linear(min(1.0, max(0.0, c)))) for c in rgb)
    return "#{:02x}{:02x}{:02x}".format(*channels)


def max_chroma_hex(lightness: float, hue: float, cap: float) -> str:
    """Return the most saturated color (up to ``cap``) at this lightness and hue."""
    chroma = cap
    while chroma > 0 and not _in_gamut(_oklch_to_rgb(lightness, chroma, hue)):
        chroma -= 0.002
    return oklch_to_hex(lightness, max(chroma, 0), hue)


def color_at_contrast(
    hue: float, target: float, background: str, *, cap: float = 0.2
) -> str:
    """Return the most saturated color of ``hue`` whose contrast is just ``target``."""
    light_bg = contrast_ratio("#ffffff", background) < contrast_ratio(
        "#000000", background
    )
    low, high = (0.2, 0.98)
    for _ in range(30):
        mid = (low + high) / 2
        ratio = contrast_ratio(max_chroma_hex(mid, hue, cap), background)
        # On a light background, darker means more contrast; on a dark one, lighter.
        too_much = ratio > target
        if light_bg:
            low, high = (mid, high) if too_much else (low, mid)
        else:
            low, high = (low, mid) if too_much else (mid, high)
    return max_chroma_hex((low + high) / 2, hue, cap)


# --- Palette design --------------------------------------------------------


@dataclass(frozen=True)
class Slot:
    """One palette slot: its hue offset from the theme red, target contrast, chroma cap."""

    hue: float
    contrast: float
    cap: float = 0.2


# Hue is absolute OKLCH degrees for non-red slots; ``None`` marks a red slot.
# Cooler hues sit a touch toward violet and warm hues a touch toward red so the
# whole set shares the red's lightness and saturation.
LIGHT_SLOTS: Final = (
    Slot(256, 4.6),  # blue
    Slot(248, 2.55, 0.14),  # light blue
    Slot(-1, 4.5),  # red (the theme red)
    Slot(-2, 2.75),  # light red
    Slot(192, 3.4),  # teal
    Slot(152, 2.7, 0.15),  # light green
    Slot(45, 3.0),  # orange
    Slot(86, 2.25),  # amber
    Slot(295, 5.5),  # purple
    Slot(15, 3.8, 0.025),  # gray
)
DARK_SLOTS: Final = (
    Slot(248, 9.0, 0.14),  # light blue
    Slot(256, 4.8),  # blue
    Slot(-2, 8.0),  # light red
    Slot(-1, 5.0),  # red (the theme red)
    Slot(152, 12.5, 0.17),  # light green
    Slot(200, 5.2),  # teal
    Slot(84, 11.0),  # amber
    Slot(48, 5.8),  # orange
    Slot(295, 4.4),  # purple
    Slot(15, 6.0, 0.025),  # gray
)
# The light red is a lighter, slightly warmer version of the theme red.
LIGHT_RED_HUE_SHIFT: Final = 2.0


def build_palette(mode: Mode, red: str) -> tuple[str, ...]:
    """Generate the ten categorical colors for ``mode`` around the theme's ``red``."""
    background = BACKGROUND[mode]
    red_hue = hex_to_oklch(red)[2]
    # Other hues shift a few degrees with the red so a warmer or cooler red carries through.
    shift = (red_hue - 21.0) * 0.4
    slots = LIGHT_SLOTS if mode == "light" else DARK_SLOTS
    colors: list[str] = []
    for slot in slots:
        if slot.hue == -1:
            colors.append(red)
        elif slot.hue == -2:
            colors.append(
                color_at_contrast(
                    red_hue + LIGHT_RED_HUE_SHIFT, slot.contrast, background
                )
            )
        else:
            colors.append(
                color_at_contrast(
                    slot.hue + shift, slot.contrast, background, cap=slot.cap
                )
            )
    return tuple(colors)


# --- Sequential and diverging ramps ---------------------------------------

STOCK_SEQUENTIAL: Final = {
    "light": (
        "#e4f5ff",
        "#c7ebff",
        "#a6dcff",
        "#83c9ff",
        "#60b4ff",
        "#3d9df3",
        "#1c83e1",
        "#0068c9",
        "#0054a3",
        "#004280",
    ),  # fmt: skip
    "dark": (
        "#004280",
        "#0054a3",
        "#0068c9",
        "#1c83e1",
        "#3d9df3",
        "#60b4ff",
        "#83c9ff",
        "#a6dcff",
        "#c7ebff",
        "#e4f5ff",
    ),  # fmt: skip
}
STOCK_DIVERGING: Final = (
    "#7d353b", "#bd4043", "#ff4b4b", "#ff8c8c", "#ffc7c7",
    "#a6dcff", "#60b4ff", "#1c83e1", "#0054a3", "#004280",
)  # fmt: skip
STOCK_DIVERGING_BY_MODE: Final = {"light": STOCK_DIVERGING, "dark": STOCK_DIVERGING}

RAMP_STEPS: Final = 10


@dataclass(frozen=True)
class SequentialShape:
    """Blue ramp parameters: lightness at the low-value end, lightness at the
    high-value end, hue at the pale end, hue at the deep end, chroma cap, and
    the lightness depth over which chroma fades toward white.
    """

    start: float
    end: float
    pale_hue: float
    deep_hue: float
    cap: float
    tint_at: float


# Tuned so every step is at least as separable as Streamlit's default ramp for
# normal vision and for protan/deutan/tritan simulation, with more steps
# reaching 3:1 on the page background.
SEQUENTIAL_SHAPES: Final = {
    "light": SequentialShape(0.965, 0.247, 254.58, 257.437, 0.231, 0.293),
    "dark": SequentialShape(0.449, 0.988, 261.641, 256.112, 0.199, 0.401),
}


def _ramp_color(
    lightness: float, hue: float, cap: float, *, tint_at: float = 0.3
) -> str:
    """Saturated color at ``lightness``; chroma fades toward white like a tint."""
    chroma = cap * min(1.0, (1.0 - lightness) / tint_at)
    return max_chroma_hex(lightness, hue, chroma)


def _equalised(curve: list[str], count: int) -> tuple[str, ...]:
    """Pick ``count`` colors along ``curve`` so the weakest vision type steps evenly.

    The distance between neighbors is the smallest of the normal-vision and
    color-blind-simulated color differences, so no single step collapses for
    one kind of color vision.
    """
    simulated = [
        [simulate_cvd(c, kind) if kind else c for c in curve]
        for kind in (None, *CVD_KINDS)
    ]
    steps = [
        min(delta_e(sim[i], sim[i + 1]) for sim in simulated)
        for i in range(len(curve) - 1)
    ]
    cumulative = np.concatenate([[0.0], np.cumsum(steps)])
    indices = [
        int(np.argmin(np.abs(cumulative - cumulative[-1] * j / (count - 1))))
        for j in range(count)
    ]
    return tuple(curve[i] for i in indices)


def build_sequential(mode: Mode) -> tuple[str, ...]:
    """Blue ramp, low value to high value, with color-vision-aware even steps."""
    shape = SEQUENTIAL_SHAPES[mode]
    samples = 120
    curve = []
    for i in range(samples):
        t = i / (samples - 1)
        lightness = shape.start + (shape.end - shape.start) * t
        # The deep end of the ramp is the dark end in light mode and the pale end in dark mode.
        depth = t if mode == "light" else 1 - t
        hue = shape.pale_hue + (shape.deep_hue - shape.pale_hue) * depth
        curve.append(_ramp_color(lightness, hue, shape.cap, tint_at=shape.tint_at))
    return _equalised(curve, RAMP_STEPS)


@dataclass(frozen=True)
class DivergingShape:
    """Lightness of the unpinned steps on each side (outer end first), plus hue
    offsets and chroma of the red and blue sides.
    """

    red: tuple[float, float, float, float]  # steps 0, 1, 3, 4
    blue: tuple[float, float, float, float]  # steps 5, 6, 8, 9
    blue_hue: float
    red_hue_outer: float
    red_hue_inner: float
    red_chroma: float
    blue_chroma: float


# Tuned so the ramp matches or beats Streamlit's default diverging ramp on the
# number of steps reaching 3:1, the weakest contrast, and the smallest color
# difference between neighbors under normal and color-blind vision.
_DIVERGING_LIGHT: Final = DivergingShape(
    (0.341, 0.475, 0.695, 0.827),
    (0.854, 0.727, 0.451, 0.324),
    245.891,
    -3.521,
    -0.174,
    1.129,
    0.174,
)
_DIVERGING_DARK: Final = {
    "#dd5665": DivergingShape(
        (0.415, 0.527, 0.757, 0.969),
        (0.843, 0.712, 0.516, 0.401),
        245.848,
        3.446,
        0.463,
        0.952,
        0.175,
    ),
    "#e13557": DivergingShape(
        (0.402, 0.527, 0.744, 0.832),
        (0.887, 0.766, 0.535, 0.432),
        249.378,
        3.715,
        5.592,
        1.069,
        0.209,
    ),
}


def build_diverging(mode: Mode, red: str) -> tuple[str, ...]:
    """Red to blue: the theme red on one side and the palette blue on the other."""
    _, red_c, red_h = hex_to_oklch(red)
    blue = build_palette(mode, red)[0 if mode == "light" else 1]
    if mode == "light":
        shape = _DIVERGING_LIGHT
    else:
        shape = _DIVERGING_DARK.get(red, _DIVERGING_DARK["#dd5665"])

    def red_step(lightness: float, hue_offset: float) -> str:
        return _ramp_color(lightness, red_h + hue_offset, red_c * shape.red_chroma)

    def blue_step(lightness: float) -> str:
        return _ramp_color(lightness, shape.blue_hue, shape.blue_chroma)

    r0, r1, r3, r4 = shape.red
    b0, b1, b3, b4 = shape.blue
    return (
        red_step(r0, shape.red_hue_outer),
        red_step(r1, shape.red_hue_outer),
        red,
        red_step(r3, shape.red_hue_inner),
        red_step(r4, shape.red_hue_inner),
        blue_step(b0),
        blue_step(b1),
        blue,
        blue_step(b3),
        blue_step(b4),
    )


def lightness_steps(colors: tuple[str, ...]) -> list[float]:
    """CIE L* of each color, used to check that a ramp changes steadily."""
    return [float(_lab(color)[0]) for color in colors]


# --- Accessibility metrics -------------------------------------------------

_CVD: Final = {
    "protanopia": (
        (0.152286, 1.052583, -0.204868),
        (0.114503, 0.786281, 0.099216),
        (-0.003882, -0.048116, 1.051998),
    ),
    "deuteranopia": (
        (0.367322, 0.860646, -0.227968),
        (0.280085, 0.672501, 0.047413),
        (-0.011820, 0.042940, 0.968881),
    ),
    "tritanopia": (
        (1.255528, -0.076749, -0.178779),
        (-0.078411, 0.930809, 0.147602),
        (0.004733, 0.691367, 0.303900),
    ),
}
CVD_KINDS: Final = tuple(_CVD)


def _lab(color: str) -> np.ndarray:
    rgb = np.array([_to_linear(int(color[i : i + 2], 16) / 255) for i in (1, 3, 5)])
    xyz = (
        np.array(
            [
                [0.4124, 0.3576, 0.1805],
                [0.2126, 0.7152, 0.0722],
                [0.0193, 0.1192, 0.9505],
            ]
        )
        @ rgb
        / np.array([0.95047, 1.0, 1.08883])
    )
    f = np.where(xyz > 216 / 24389, np.cbrt(xyz), (24389 / 27 * xyz + 16) / 116)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def simulate_cvd(color: str, kind: str) -> str:
    rgb = np.array([_to_linear(int(color[i : i + 2], 16) / 255) for i in (1, 3, 5)])
    out = np.clip(np.array(_CVD[kind]) @ rgb, 0, 1)
    return "#{:02x}{:02x}{:02x}".format(*(round(255 * _from_linear(c)) for c in out))


def delta_e(first: str, second: str) -> float:
    return float(np.linalg.norm(_lab(first) - _lab(second)))


def min_pair_delta_e(colors: tuple[str, ...], kind: str | None = None) -> float:
    shown = [simulate_cvd(c, kind) if kind else c for c in colors]
    return min(itertools.starmap(delta_e, itertools.combinations(shown, 2)))


@dataclass(frozen=True)
class PaletteReport:
    contrasts: tuple[float, ...]
    passing: int
    lowest: float
    average: float
    distinct: dict[str, float]


def report(colors: tuple[str, ...], background: str) -> PaletteReport:
    contrasts = tuple(contrast_ratio(c, background) for c in colors)
    return PaletteReport(
        contrasts=contrasts,
        passing=sum(c >= GRAPHICS_MIN_CONTRAST for c in contrasts),
        lowest=min(contrasts),
        average=sum(contrasts) / len(contrasts),
        distinct={
            "Normal vision": min_pair_delta_e(colors),
            **{kind.capitalize(): min_pair_delta_e(colors, kind) for kind in CVD_KINDS},
        },
    )


if __name__ == "__main__":
    for name, red_light, red_dark in (
        ("cherry", "#d83a4c", "#dd5665"),
        ("crimson", "#dc143c", "#e13557"),
    ):
        for mode, red in (("light", red_light), ("dark", red_dark)):
            palette = build_palette(mode, red)  # type: ignore[arg-type]
            rep = report(palette, BACKGROUND[mode])
            print(name, mode, palette)
            print(
                "  contrast", [round(c, 1) for c in rep.contrasts], "pass", rep.passing
            )
            print("  distinct", {k: round(v, 1) for k, v in rep.distinct.items()})
        stock = report(STOCK["light"], "#ffffff")
    for mode in ("light", "dark"):
        rep = report(STOCK[mode], BACKGROUND[mode])  # type: ignore[index]
        print("stock", mode, [round(c, 1) for c in rep.contrasts], "pass", rep.passing)
        print("  distinct", {k: round(v, 1) for k, v in rep.distinct.items()})
