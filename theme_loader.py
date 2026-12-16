"""Discovers candidate theme TOML files and resolves them into render-ready variants."""

from __future__ import annotations

import os
import re
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, Literal

from color_utils import normalize_hex

Mode = Literal["light", "dark"]
MODES: Final[tuple[Mode, ...]] = ("light", "dark")

THEMES_DIR_ENV: Final = "THEMES_DIR"
DEFAULT_SLUG: Final = "streamlit-default"

CORE_KEYS: Final = (
    "primaryColor",
    "backgroundColor",
    "secondaryBackgroundColor",
    "textColor",
    "linkColor",
    "borderColor",
)
NAMED_KEYS: Final = (
    "redColor",
    "orangeColor",
    "yellowColor",
    "greenColor",
    "blueColor",
    "violetColor",
    "grayColor",
)
COLOR_KEYS: Final = CORE_KEYS + NAMED_KEYS
NAMED_TEXT_KEYS: Final = tuple(key.replace("Color", "TextColor") for key in NAMED_KEYS)
PALETTE_KEYS: Final = (
    "chartCategoricalColors",
    "chartSequentialColors",
    "chartDivergingColors",
)

DEFAULT_CATEGORICAL: Final = (
    "#0068c9",
    "#83c9ff",
    "#ff2b2b",
    "#ffabab",
    "#29b09d",
    "#7defa1",
    "#ff8700",
    "#ffd16a",
    "#6d3fc0",
    "#d5dae5",
)
DEFAULT_SEQUENTIAL: Final = (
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
)
DEFAULT_DIVERGING: Final = (
    "#7d353b",
    "#bd4043",
    "#ff4b4b",
    "#ff8c8c",
    "#ffc7c7",
    "#a6dcff",
    "#60b4ff",
    "#1c83e1",
    "#0054a3",
    "#004280",
)

DEFAULT_COLORS: Final[Mapping[Mode, Mapping[str, str]]] = {
    "light": {
        "primaryColor": "#c53948",
        "backgroundColor": "#ffffff",
        "secondaryBackgroundColor": "#f8f8f7",
        "textColor": "#2f2d2b",
        "linkColor": "#0068c9",
        "borderColor": "#d5d5d5",
        "redColor": "#ff4b4b",
        "orangeColor": "#ffa421",
        "yellowColor": "#faca2b",
        "greenColor": "#21c354",
        "blueColor": "#1c83e1",
        "violetColor": "#803df5",
        "grayColor": "#85827d",
    },
    "dark": {
        "primaryColor": "#cf4250",
        "backgroundColor": "#171614",
        "secondaryBackgroundColor": "#2d2b27",
        "textColor": "#edebe8",
        "linkColor": "#83c9ff",
        "borderColor": "#42413e",
        "redColor": "#ff6c6c",
        "orangeColor": "#ffbd45",
        "yellowColor": "#ffe312",
        "greenColor": "#3dd56d",
        "blueColor": "#3d9df3",
        "violetColor": "#9a5dff",
        "grayColor": "#a8a49d",
    },
}

# Streamlit uses this sidebar surface pair when the main surfaces are its built-in pair.
STOCK_SIDEBAR_SURFACES: Final[Mapping[Mode, tuple[str, str]]] = {
    "light": ("#f8f8f7", "#f1f0ee"),
    "dark": ("#21201d", "#2d2b27"),
}

_RADIUS_KEYWORDS: Final = {
    "none": "0px",
    "small": "4px",
    "medium": "8px",
    "large": "12px",
    "full": "999px",
}
_FONT_KEYWORDS: Final = {
    "sans-serif": '"Source Sans", "Source Sans Pro", system-ui, sans-serif',
    "sans serif": '"Source Sans", "Source Sans Pro", system-ui, sans-serif',
    "serif": '"Source Serif", Georgia, "Times New Roman", serif',
    "monospace": '"Source Code Pro", ui-monospace, Menlo, monospace',
}
_SAFE_FONT_RE = re.compile(r"[^\w\s,\-]")
_FONT_URL_RE = re.compile(r"^.*?:(https://fonts\.googleapis\.com/[^\s'\"]+)$")
_SLUG_RE = re.compile(r"[^a-z0-9_-]+")


@dataclass(frozen=True)
class Variant:
    """Fully resolved appearance of one theme in one color mode."""

    mode: Mode
    colors: Mapping[str, str]
    sidebar: Mapping[str, str]
    categorical: tuple[str, ...]
    sequential: tuple[str, ...]
    diverging: tuple[str, ...]
    radius: str
    button_radius: str
    font_family: str
    heading_font_family: str
    font_imports: tuple[str, ...]

    @property
    def background(self) -> str:
        return self.colors["backgroundColor"]

    @property
    def text(self) -> str:
        return self.colors["textColor"]

    @property
    def border(self) -> str:
        return self.colors["borderColor"]


@dataclass(frozen=True)
class Theme:
    """A discovered theme with both of its resolved variants."""

    slug: str
    name: str
    description: str
    path: Path | None
    light: Variant
    dark: Variant

    def variant(self, mode: Mode) -> Variant:
        return self.light if mode == "light" else self.dark


@dataclass(frozen=True)
class DiscoveryResult:
    themes: tuple[Theme, ...]
    errors: tuple[str, ...]
    directory: Path


def themes_dir() -> Path:
    override = os.environ.get(THEMES_DIR_ENV)
    return Path(override).expanduser().resolve() if override else Path(__file__).parent


def css_slug(slug: str) -> str:
    """Return ``slug`` reduced to characters that are safe in CSS class names."""
    return _SLUG_RE.sub("-", slug.lower()).strip("-") or "theme"


def _table(data: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    value = data.get(key)
    return value if isinstance(value, Mapping) else {}


def _valid_colors(values: object) -> tuple[str, ...]:
    if not isinstance(values, Sequence) or isinstance(values, str):
        return ()
    colors = tuple(normalize_hex(value) for value in values)
    return () if None in colors else colors  # type: ignore[return-value]


def _resolve_radius(raw: object, default: str = _RADIUS_KEYWORDS["medium"]) -> str:
    if isinstance(raw, bool):
        return default
    if isinstance(raw, int | float):
        return f"{raw}px"
    if isinstance(raw, str):
        value = raw.strip().lower()
        if value in _RADIUS_KEYWORDS:
            return _RADIUS_KEYWORDS[value]
        if re.fullmatch(r"\d+(\.\d+)?(px|rem|em)", value):
            return value
    return default


def _resolve_font(raw: object, fallback: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        return fallback
    name = raw.strip()
    if name.lower() in _FONT_KEYWORDS:
        return _FONT_KEYWORDS[name.lower()]
    safe = _SAFE_FONT_RE.sub("", name.split(":", maxsplit=1)[0]).strip()
    if not safe:
        return fallback
    return f'"{safe}", {_FONT_KEYWORDS["sans-serif"]}'


def _font_imports(*raw_fonts: object) -> tuple[str, ...]:
    urls = []
    for raw in raw_fonts:
        match = _FONT_URL_RE.match(raw.strip()) if isinstance(raw, str) else None
        if match and match.group(1) not in urls:
            urls.append(match.group(1))
    return tuple(urls)


def _resolve_variant(theme: Mapping[str, Any], mode: Mode) -> Variant:
    shared = {key: value for key, value in theme.items() if not isinstance(value, dict)}
    mode_table = _table(theme, mode)
    merged = {**shared, **{k: v for k, v in mode_table.items() if k != "sidebar"}}

    colors = {
        key: normalize_hex(merged.get(key)) or DEFAULT_COLORS[mode][key]
        for key in COLOR_KEYS
    }
    for key in NAMED_TEXT_KEYS:
        explicit = normalize_hex(merged.get(key))
        if explicit:
            colors[key] = explicit
    palettes = {
        "chartCategoricalColors": _valid_colors(merged.get("chartCategoricalColors"))
        or DEFAULT_CATEGORICAL,
        "chartSequentialColors": _valid_colors(merged.get("chartSequentialColors"))
        or DEFAULT_SEQUENTIAL,
        "chartDivergingColors": _valid_colors(merged.get("chartDivergingColors"))
        or DEFAULT_DIVERGING,
    }

    sidebar_raw = {
        **_table(theme, "sidebar"),
        **_table(mode_table, "sidebar"),
    }
    stock_main = (
        colors["backgroundColor"] == DEFAULT_COLORS[mode]["backgroundColor"]
        and colors["secondaryBackgroundColor"]
        == DEFAULT_COLORS[mode]["secondaryBackgroundColor"]
    )
    sidebar_pair = STOCK_SIDEBAR_SURFACES[mode] if stock_main else None
    sidebar_defaults = {
        **colors,
        "backgroundColor": sidebar_pair[0] if sidebar_pair else colors["secondaryBackgroundColor"],
        "secondaryBackgroundColor": sidebar_pair[1] if sidebar_pair else colors["backgroundColor"],
    }
    sidebar = {
        key: normalize_hex(sidebar_raw.get(key)) or sidebar_defaults[key]
        for key in CORE_KEYS
    }

    font = _resolve_font(merged.get("font"), _FONT_KEYWORDS["sans-serif"])
    radius = _resolve_radius(merged.get("baseRadius"))
    return Variant(
        mode=mode,
        colors=colors,
        sidebar=sidebar,
        categorical=palettes["chartCategoricalColors"],
        sequential=palettes["chartSequentialColors"],
        diverging=palettes["chartDivergingColors"],
        radius=radius,
        button_radius=_resolve_radius(merged.get("buttonRadius"), default=radius),
        font_family=font,
        heading_font_family=_resolve_font(merged.get("headingFont"), font),
        font_imports=_font_imports(merged.get("font"), merged.get("headingFont")),
    )


def _read_header(path: Path) -> tuple[str | None, str | None]:
    name = description = None
    for line in path.read_text(encoding="utf-8").splitlines()[:6]:
        if not line.startswith("#"):
            continue
        key, _, value = line.lstrip("# ").partition(":")
        if key.strip().lower() == "name" and name is None:
            name = value.strip()
        elif key.strip().lower() == "description" and description is None:
            description = value.strip()
    return name, description


def load_theme(path: Path) -> Theme:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    theme = _table(data, "theme")
    name, description = _read_header(path)
    return Theme(
        slug=path.stem,
        name=name or path.stem.replace("-", " ").replace("_", " ").title(),
        description=description or "",
        path=path,
        light=_resolve_variant(theme, "light"),
        dark=_resolve_variant(theme, "dark"),
    )


def default_theme() -> Theme:
    """Reference entry built entirely from today's Streamlit defaults."""
    return Theme(
        slug=DEFAULT_SLUG,
        name="Current Streamlit default",
        description="Reference built from today's built-in Streamlit light and dark themes.",
        path=None,
        light=_resolve_variant({}, "light"),
        dark=_resolve_variant({}, "dark"),
    )


def discover_themes(directory: Path | None = None) -> DiscoveryResult:
    """Load every top-level ``*.toml`` in ``directory`` (default: the themes dir)."""
    directory = directory or themes_dir()
    themes: list[Theme] = []
    errors: list[str] = []
    for path in sorted(directory.glob("*.toml")):
        try:
            themes.append(load_theme(path))
        except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
            errors.append(f"{path.name}: {exc}")
    return DiscoveryResult(tuple(themes), tuple(errors), directory)
