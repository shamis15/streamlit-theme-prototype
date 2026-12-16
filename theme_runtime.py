"""Applies a candidate theme as Streamlit's real theme for the running server.

Streamlit sends the ``theme.*`` config options to the browser at the start of
every script run, and the browser re-applies them whenever they change. Setting
those options in-process and rerunning therefore switches the real theme.
The options are process-wide, so every session picks the change up on its next run.
"""

from __future__ import annotations

import tomllib
from typing import TYPE_CHECKING, Any, Final

from recolor import KEEP, recolor_variant, restyle_variant
from theme_loader import load_theme

from streamlit import config

if TYPE_CHECKING:
    from pathlib import Path

THEME_PREFIX: Final = "theme."

def _flatten(prefix: str, table: dict[str, Any]) -> dict[str, Any]:
    flat: dict[str, Any] = {}
    for key, value in table.items():
        path = f"{prefix}.{key}"
        if isinstance(value, dict):
            flat.update(_flatten(path, value))
        else:
            flat[path] = value
    return flat


def _what_if_tables(
    path: Path, color: str | None, grays: str, named: str
) -> dict[str, dict[str, Any]]:
    """Return, per mode, the theme options that the what-if changes override."""
    theme = load_theme(path)
    tables: dict[str, dict[str, Any]] = {}
    for mode in ("light", "dark"):
        base = theme.variant(mode)
        variant = restyle_variant(
            recolor_variant(base, color) if color else base, grays=grays, named=named
        )
        table: dict[str, Any] = {
            key: value
            for key, value in variant.colors.items()
            if value != base.colors[key]
        }
        if color:
            table.update(
                chartCategoricalColors=list(variant.categorical),
                chartSequentialColors=list(variant.sequential),
                chartDivergingColors=list(variant.diverging),
            )
        sidebar = {
            key: value
            for key, value in variant.sidebar.items()
            if value != base.sidebar[key]
        }
        if sidebar:
            table["sidebar"] = sidebar
        tables[mode] = table
    return tables


def theme_options(
    path: Path,
    *,
    brand_color: str | None = None,
    grays: str = KEEP,
    named: str = KEEP,
) -> dict[str, Any]:
    """Return the flat ``theme.*`` options for a theme file with optional what-if changes."""
    theme = tomllib.loads(path.read_text(encoding="utf-8")).get("theme", {})
    if brand_color or grays != KEEP or named != KEEP:
        for mode, overrides in _what_if_tables(
            path, brand_color, grays, named
        ).items():
            sidebar = overrides.pop("sidebar", {})
            theme[mode] = {**theme.get(mode, {}), **overrides}
            if sidebar:
                theme[mode]["sidebar"] = {**theme[mode].get("sidebar", {}), **sidebar}
    return _flatten("theme", theme)


def _theme_keys() -> list[str]:
    options = config.get_config_options()
    return [key for key in options if key.startswith(THEME_PREFIX)]


def apply_theme_options(options: dict[str, Any]) -> bool:
    """Make ``options`` the only active theme options; return whether anything changed."""
    changed = False
    for key in _theme_keys():
        wanted = options.get(key)
        if config.get_option(key) != wanted:
            config.set_option(key, wanted)
            changed = True
    return changed
