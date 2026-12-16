"""Swaps a theme's brand color and rebuilds the palette slots that derive from it."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Final

from color_utils import mix
from theme_loader import DEFAULT_COLORS, MODES, NAMED_TEXT_KEYS

if TYPE_CHECKING:
    from theme_loader import Mode, Theme, Variant

WHITE: Final = "#ffffff"
BLACK: Final = "#000000"
DIVERGING_ACCENT_SLOTS: Final = 5
SEQUENTIAL_STEPS: Final = 10


def _ramp(start: str, middle: str, end: str, middle_index: int) -> tuple[str, ...]:
    last = SEQUENTIAL_STEPS - 1
    return tuple(
        mix(start, middle, i / middle_index)
        if i <= middle_index
        else mix(middle, end, (i - middle_index) / (last - middle_index))
        for i in range(SEQUENTIAL_STEPS)
    )


def _accent_for_mode(color: str, variant: Variant) -> str:
    """Lift the color slightly on dark backgrounds so it keeps its contrast."""
    return mix(color, WHITE, 0.14) if variant.mode == "dark" else color


def _sequential(accent: str, variant: Variant) -> tuple[str, ...]:
    if variant.mode == "dark":
        return _ramp(
            mix(accent, variant.background, 0.86), accent, mix(accent, WHITE, 0.6), 6
        )
    return _ramp(mix(accent, WHITE, 0.92), accent, mix(accent, BLACK, 0.55), 5)


def _diverging(accent: str, variant: Variant) -> tuple[str, ...]:
    if variant.mode == "dark":
        warm = (
            accent,
            mix(accent, WHITE, 0.2),
            mix(accent, variant.background, 0.2),
            mix(accent, variant.background, 0.5),
            mix(accent, variant.background, 0.78),
        )
    else:
        warm = (
            mix(accent, BLACK, 0.25),
            mix(accent, BLACK, 0.1),
            accent,
            mix(accent, WHITE, 0.4),
            mix(accent, WHITE, 0.72),
        )
    return warm + variant.diverging[DIVERGING_ACCENT_SLOTS:]


def recolor_variant(variant: Variant, color: str) -> Variant:
    """Return ``variant`` with ``color`` as its brand color and first chart color."""
    accent = _accent_for_mode(color, variant)
    return replace(
        variant,
        colors={**variant.colors, "primaryColor": accent, "redColor": accent},
        sidebar={**variant.sidebar, "primaryColor": accent},
        categorical=(accent, *variant.categorical[1:]),
        sequential=_sequential(accent, variant),
        diverging=_diverging(accent, variant),
    )


KEEP: Final = "Keep theme's"
STREAMLIT_GRAYS: Final = "Streamlit grays"
OUTLINED_GRAYS: Final = "Streamlit grays + outlines"
BALANCED_GRAYS: Final = "Balanced grays"
CLEAN_GRAYS: Final = "Clean grays"
STONE_GRAYS: Final = "Stone grays"
STREAMLIT_NAMED: Final = "Streamlit default"

GRAY_KEYS: Final = (
    "backgroundColor",
    "secondaryBackgroundColor",
    "textColor",
    "borderColor",
    "grayColor",
)
NAMED_COLOR_KEYS: Final = (
    "linkColor",
    "orangeColor",
    "yellowColor",
    "greenColor",
    "blueColor",
    "violetColor",
)

GRAY_SETS: Final[dict[str, dict[Mode, dict[str, str]]]] = {
    STREAMLIT_GRAYS: {
        mode: {key: DEFAULT_COLORS[mode][key] for key in GRAY_KEYS} for mode in MODES
    },
    OUTLINED_GRAYS: {
        "light": {
            **{key: DEFAULT_COLORS["light"][key] for key in GRAY_KEYS},
            "borderColor": "#c9c7c3",
        },
        "dark": {
            **{key: DEFAULT_COLORS["dark"][key] for key in GRAY_KEYS},
            "borderColor": "#57544e",
        },
    },
    BALANCED_GRAYS: {
        "light": {
            "backgroundColor": "#ffffff",
            "secondaryBackgroundColor": "#f4f3f1",
            "textColor": "#31302e",
            "borderColor": "#d3d0cb",
            "grayColor": "#858380",
        },
        "dark": {
            "backgroundColor": "#131312",
            "secondaryBackgroundColor": "#252422",
            "textColor": "#f7f6f4",
            "borderColor": "#4a4743",
            "grayColor": "#a5a39f",
        },
    },
    CLEAN_GRAYS: {
        "light": {
            "backgroundColor": "#ffffff",
            "secondaryBackgroundColor": "#f2f3f3",
            "textColor": "#2f3133",
            "borderColor": "#e0e2e3",
            "grayColor": "#84878a",
        },
        "dark": {
            "backgroundColor": "#121314",
            "secondaryBackgroundColor": "#232526",
            "textColor": "#f6f7f7",
            "borderColor": "#3c3f41",
            "grayColor": "#a3a7aa",
        },
    },
    STONE_GRAYS: {
        "light": {
            "backgroundColor": "#ffffff",
            "secondaryBackgroundColor": "#f4f2ee",
            "textColor": "#35322e",
            "borderColor": "#e3dfd8",
            "grayColor": "#87837b",
        },
        "dark": {
            "backgroundColor": "#141310",
            "secondaryBackgroundColor": "#242220",
            "textColor": "#f8f6f2",
            "borderColor": "#3e3b36",
            "grayColor": "#a6a29a",
        },
    },
}
NAMED_SETS: Final[dict[str, dict[Mode, dict[str, str]]]] = {
    STREAMLIT_NAMED: {
        mode: {key: DEFAULT_COLORS[mode][key] for key in NAMED_COLOR_KEYS}
        for mode in MODES
    },
}
# Sidebar surfaces where widgets are filled with a color that differs from the sidebar.
FILLED_SIDEBAR: Final[dict[Mode, dict[str, str]]] = {
    "light": {"backgroundColor": "#f8f8f7", "secondaryBackgroundColor": "#f1f0ee"},
    "dark": {"backgroundColor": "#21201d", "secondaryBackgroundColor": "#2d2b27"},
}
FILLED_SIDEBAR_GRAY_SETS: Final = (STREAMLIT_GRAYS, OUTLINED_GRAYS)
GRAY_CHOICES: Final = (KEEP, *GRAY_SETS)
NAMED_CHOICES: Final = (KEEP, *NAMED_SETS)


def restyle_variant(
    variant: Variant, *, grays: str = KEEP, named: str = KEEP
) -> Variant:
    """Return ``variant`` with a different gray family and/or named-color set."""
    updates: dict[str, str] = {}
    if grays in GRAY_SETS:
        updates.update(GRAY_SETS[grays][variant.mode])
    if named in NAMED_SETS:
        updates.update(NAMED_SETS[named][variant.mode])
    if not updates:
        return variant
    colors = {**variant.colors, **updates}
    if named in NAMED_SETS:
        for key in NAMED_TEXT_KEYS:
            colors.pop(key, None)
    sidebar = {
        **variant.sidebar,
        **{k: v for k, v in updates.items() if k in variant.sidebar},
    }
    if grays in FILLED_SIDEBAR_GRAY_SETS:
        sidebar.update(FILLED_SIDEBAR[variant.mode])
    elif grays in GRAY_SETS:
        sidebar.update(
            backgroundColor=colors["secondaryBackgroundColor"],
            secondaryBackgroundColor=colors["backgroundColor"],
        )
    return replace(variant, colors=colors, sidebar=sidebar)


def recolor_theme(
    theme: Theme,
    color: str | None,
    *,
    label: str,
    grays: str = KEEP,
    named: str = KEEP,
) -> Theme:
    """Return a copy of ``theme`` with a new brand color, gray family and/or named colors."""

    def build(variant: Variant) -> Variant:
        recolored = recolor_variant(variant, color) if color else variant
        return restyle_variant(recolored, grays=grays, named=named)

    return replace(
        theme,
        slug=f"{theme.slug}-what-if",
        name=f"{theme.name} · {label}",
        description=f"{theme.name} with your what-if changes.",
        path=None,
        light=build(theme.light),
        dark=build(theme.dark),
    )
