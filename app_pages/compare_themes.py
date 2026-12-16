"""Part A: side-by-side simulation of every discovered theme."""

from __future__ import annotations

from itertools import starmap
from typing import TYPE_CHECKING

import pandas as pd
from color_utils import STREAMLIT_RED, compare_colors
from preview_card import card_html, container_css, container_key
from theme_charts import CHART_ROWS
from theme_loader import MODES, Mode, Theme, Variant, default_theme, discover_themes

import streamlit as st

if TYPE_CHECKING:
    from collections.abc import Sequence

MODE_CHOICES = {"Light": ("light",), "Dark": ("dark",), "Both": MODES}
STACK_CHARTS_FROM_COLUMNS = 3


def _comparison_label(color: str) -> str:
    comparison = compare_colors(color)
    if comparison.is_identical:
        return "identical"
    return (
        f"{comparison.channel_label} · {comparison.luminance_label} · "
        f"{comparison.distance_percent:.1f}%"
    )


def brand_red_table(cells: Sequence[tuple[Theme, Variant]]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Theme": theme.name,
                "Mode": variant.mode,
                "Primary": variant.colors["primaryColor"],
                f"Primary vs {STREAMLIT_RED}": _comparison_label(
                    variant.colors["primaryColor"]
                ),
                "Red": variant.colors["redColor"],
                f"Red vs {STREAMLIT_RED}": _comparison_label(
                    variant.colors["redColor"]
                ),
            }
            for theme, variant in cells
        ]
    )


def render_cell(theme: Theme, variant: Variant, *, stack_charts: bool) -> None:
    with st.container(key=container_key(theme, variant)):
        st.html(card_html(theme, variant))
        for row in CHART_ROWS:
            targets = [st.container()] * 2 if stack_charts else st.columns(2)
            for target, build in zip(targets, row, strict=True):
                with target:
                    st.altair_chart(build(variant), theme=None, width="stretch")


def render_controls(
    themes: Sequence[Theme],
) -> tuple[list[Theme], tuple[Mode, ...], int]:
    by_slug = {theme.slug: theme for theme in themes}
    left, middle, right = st.columns([3, 1.5, 1.5], vertical_alignment="bottom")
    chosen = left.multiselect(
        "Themes",
        options=list(by_slug),
        default=list(by_slug),
        format_func=lambda slug: by_slug[slug].name,
    )
    mode_label = middle.segmented_control(
        "Mode", options=list(MODE_CHOICES), default="Both", selection_mode="single"
    )
    columns = right.slider("Columns", min_value=1, max_value=4, value=2)
    modes = MODE_CHOICES[mode_label or "Both"]
    return [by_slug[slug] for slug in chosen], modes, columns


def main() -> None:
    st.title("Compare all themes")
    st.caption(
        "Each card simulates a theme from its TOML values; charts use the theme's "
        f"chart palettes. Brand red is compared with today's Streamlit red `{STREAMLIT_RED}`."
    )

    discovery = discover_themes()
    themes = [default_theme(), *discovery.themes]
    if not discovery.themes:
        st.warning(
            f"No theme files found: add `<slug>.toml` files to `{discovery.directory}`. "
            "Showing only the current Streamlit default for reference."
        )
    for error in discovery.errors:
        st.error(f"Could not load {error}")

    selected, modes, columns = render_controls(themes)
    if not selected:
        st.info("Select at least one theme to compare.")
        return

    cells = [(theme, theme.variant(mode)) for theme in selected for mode in modes]
    st.html(f"<style>{''.join(starmap(container_css, cells))}</style>")

    with st.expander("Brand red vs current Streamlit red", expanded=True):
        st.dataframe(brand_red_table(cells), hide_index=True, width="stretch")

    stack_charts = columns >= STACK_CHARTS_FROM_COLUMNS
    for start in range(0, len(cells), columns):
        for column, (theme, variant) in zip(
            st.columns(columns), cells[start : start + columns], strict=False
        ):
            with column:
                render_cell(theme, variant, stack_charts=stack_charts)


main()
