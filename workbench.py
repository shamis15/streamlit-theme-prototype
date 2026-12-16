"""Shared workbench page: one theme in full, plus a what-if brand color swap."""

from __future__ import annotations

from itertools import starmap
from typing import Final

import pandas as pd
from chart_styles import chart_controls, render_chart_gallery
from color_utils import STREAMLIT_RED, compare_colors, contrast_ratio, normalize_hex
from native_widgets import render_widget_gallery
from preview_card import card_html, container_css, container_key
from recolor import GRAY_CHOICES, KEEP, NAMED_CHOICES, recolor_theme
from theme_charts import CHART_ROWS
from theme_loader import MODES, Mode, Theme, Variant, load_theme, themes_dir
from theme_runtime import apply_theme_options, theme_options
from tile_dashboard import render_tile_dashboard
from widget_showcase import widget_showcase_html

import streamlit as st

ORIGINAL: Final = "Original"
CUSTOM: Final = "Custom"
PRESETS: Final = {
    "Cherry": "#e3454f",
    "Crimson": "#dc143c",
    "Coral": "#ff6b5e",
    "Vermilion": "#ff4f2b",
    "Rose": "#f0496f",
    "Raspberry": "#d6336c",
    "Magenta": "#e5258f",
    "Tangerine": "#ff7a1a",
    "Violet": "#7c4dff",
}
MODE_CHOICES: Final = {"Light": ("light",), "Dark": ("dark",), "Both": MODES}


def _contrast_row(label: str, variant: Variant) -> dict[str, str]:
    primary = variant.colors["primaryColor"]
    comparison = compare_colors(primary)
    return {
        "Version": label,
        "Mode": variant.mode,
        "Brand color": primary,
        f"vs {STREAMLIT_RED}": f"{comparison.luminance_label} · {comparison.distance_percent:.1f}% apart",
        "Contrast on background": f"{contrast_ratio(primary, variant.background):.2f}:1",
        "White text on brand": f"{contrast_ratio(primary, '#ffffff'):.2f}:1",
    }


def whatif_key(slug: str) -> str:
    """Session-state key under which a workbench saves its what-if brand color."""
    return f"whatif_{slug}"


def _render_controls(
    original: Theme,
) -> tuple[str | None, str, str, str, tuple[Mode, ...]]:
    """Render the controls, restoring the choices saved from an earlier visit."""
    slug = original.slug
    saved = st.session_state.get(whatif_key(slug), {})
    options = (
        [ORIGINAL] + [name for name in PRESETS if name != original.name] + [CUSTOM]
    )
    st.session_state.setdefault(f"{slug}_preset", saved.get("preset", ORIGINAL))
    st.session_state.setdefault(f"{slug}_mode", saved.get("mode", "Both"))
    st.session_state.setdefault(f"{slug}_grays", saved.get("grays", KEEP))
    st.session_state.setdefault(f"{slug}_named", saved.get("named", KEEP))

    left, middle, right = st.columns([3, 1.4, 1.6], vertical_alignment="bottom")
    preset = (
        left.pills(
            "What if the brand color were...",
            options=options,
            selection_mode="single",
            key=f"{slug}_preset",
        )
        or ORIGINAL
    )
    picker_key = f"{slug}_picker_{preset}"
    seed = (
        PRESETS.get(preset)
        or saved.get("color")
        or original.light.colors["primaryColor"]
    )
    restored = saved.get("color") if saved.get("preset") == preset else None
    st.session_state.setdefault(picker_key, restored or seed)
    picked = middle.color_picker(
        "Fine-tune", key=picker_key, disabled=preset == ORIGINAL
    )
    mode_label = right.segmented_control(
        "Mode",
        options=list(MODE_CHOICES),
        selection_mode="single",
        key=f"{slug}_mode",
    )
    gray_col, named_col = st.columns(2)
    grays = (
        gray_col.pills(
            "Grays (background, secondary, sidebar, text, borders)",
            options=list(GRAY_CHOICES),
            selection_mode="single",
            key=f"{slug}_grays",
        )
        or KEEP
    )
    named = (
        named_col.pills(
            "Named colors (orange, yellow, green, blue, violet, link)",
            options=list(NAMED_CHOICES),
            selection_mode="single",
            key=f"{slug}_named",
        )
        or KEEP
    )
    color = None if preset == ORIGINAL else normalize_hex(picked)
    st.session_state[whatif_key(slug)] = {
        "preset": preset,
        "color": color,
        "mode": mode_label or "Both",
        "grays": grays,
        "named": named,
    }
    return color, grays, named, preset, MODE_CHOICES[mode_label or "Both"]


def _what_if_label(color: str | None, preset: str, grays: str, named: str) -> str:
    parts = [f"{preset} {color}"] if color else []
    parts += [name for name in (grays, named) if name != KEEP]
    return " + ".join(parts)


def _heading_html(text: str, variant: Variant) -> str:
    style = (
        f"color:{variant.text};font-family:{variant.font_family};font-size:11px;"
        "letter-spacing:.08em;text-transform:uppercase;opacity:.7;margin:14px 0 6px"
    )
    return f'<div style="{style}">{text}</div>'


def _render_cell(theme: Theme, variant: Variant) -> None:
    with st.container(key=container_key(theme, variant)):
        st.html(card_html(theme, variant))
        for row in CHART_ROWS:
            for target, build in zip(st.columns(2), row, strict=True):
                with target:
                    st.altair_chart(build(variant), theme=None, width="stretch")
        st.html(
            _heading_html("Widgets & elements", variant) + widget_showcase_html(variant)
        )


def render_workbench(theme_file: str, title: str) -> None:
    st.title(title)
    st.caption(
        "The working theme in full: palette, mock app, charts and widgets. Pick another brand "
        "color, gray family or set of named colors to compare it against the original."
    )

    path = themes_dir() / theme_file
    if not path.exists():
        st.error(f"`{path}` not found.")
        return
    original = load_theme(path)

    color, grays, named, preset, modes = _render_controls(original)
    if apply_theme_options(
        theme_options(path, brand_color=color, grays=grays, named=named)
    ):
        st.rerun()

    comparison_tab, widgets_tab, charts_tab, dashboard_tab = st.tabs(
        ["Theme comparison", "Widgets", "Charts", "Dashboard"]
    )
    with widgets_tab:
        render_widget_gallery()
    with charts_tab:
        chart_style = chart_controls()
        render_chart_gallery(chart_style)
    with dashboard_tab:
        render_tile_dashboard(chart_style)
    with comparison_tab:
        _render_comparison(original, color, grays, named, preset, modes)


def _render_comparison(
    original: Theme,
    color: str | None,
    grays: str,
    named: str,
    preset: str,
    modes: tuple[Mode, ...],
) -> None:
    versions = [(original, f"{original.name} (original)")]
    if color or grays != KEEP or named != KEEP:
        label = _what_if_label(color, preset, grays, named)
        candidate = recolor_theme(
            original, color, label=label, grays=grays, named=named
        )
        versions.append((candidate, f"{original.name} · {label}"))

    cells = [(theme, theme.variant(mode)) for mode in modes for theme, _ in versions]
    st.html(f"<style>{''.join(starmap(container_css, cells))}</style>")

    st.dataframe(
        pd.DataFrame(
            [
                _contrast_row(label, theme.variant(mode))
                for mode in modes
                for theme, label in versions
            ]
        ),
        hide_index=True,
        width="stretch",
    )

    for mode in modes:
        st.subheader(f"{mode.capitalize()} mode")
        for column, (theme, label) in zip(
            st.columns(len(versions)), versions, strict=True
        ):
            with column:
                st.markdown(f"**{label}**")
                _render_cell(theme, theme.variant(mode))
