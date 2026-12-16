"""A small ``st.tile`` dashboard with switchable tile styles, rendered with the real theme."""

from __future__ import annotations

from typing import Any, Final

import chart_styles
import sample_data
from chart_styles import ChartStyle
from live_theme import mode, theme_color

import streamlit as st

TILE_STYLES: Final[dict[str, dict[str, Any]]] = {
    "Outlined": {"border": True, "variant": "default"},
    "Filled": {"border": False, "fill": "secondaryBackgroundColor"},
    "Divided": {"border": True, "variant": "divided"},
    "Accent bar": {"border": True, "variant": "accent"},
    "Elevated": {"border": False, "fill": "backgroundColor", "variant": "elevated"},
    "Filled + accent": {
        "border": False,
        "fill": "secondaryBackgroundColor",
        "variant": "accent",
    },
}
DEFAULT_STYLE: Final = "Outlined"
STYLE_KEY: Final = "tile_dashboard_style"
SAVED_KEY: Final = "tile_dashboard_saved"

TILE_RADIUS: Final = "1rem"
HEADER_GAP: Final = "0.5rem"

KPIS: Final = (
    ("Revenue", "$48.2k", "+4.2%", "line"),
    ("Orders", "1,284", "+1.1%", "bar"),
    ("Churn", "2.1%", "-0.4%", "line"),
    ("Active users", "12,840", "+8.3%", "area"),
)


def _elevated_shadow() -> str:
    """A soft, diffuse shadow with a slight downward bias; darker on dark themes."""
    near, far = (0.24, 0.32) if mode() == "dark" else (0.04, 0.06)
    return f"0 1px 3px rgba(0, 0, 0, {near}), 0 4px 16px rgba(0, 0, 0, {far})"


def _dashboard_css(style: dict[str, Any]) -> str:
    """Round every tile to ``TILE_RADIUS``, loosen header spacing and bleed KPI charts.

    KPI sparklines run to the tile's left and right edges, so they cancel the tile's
    inner padding (one border-width smaller when the tile has a border).
    """
    padding = "calc(1rem - 1px)" if style.get("border") else "1rem"
    shadow = (
        f'.stTile[data-testid="stTile"] {{ box-shadow: {_elevated_shadow()}; }}'
        if style.get("variant") == "elevated"
        else ""
    )
    fill = (
        f'.stTile[data-testid="stTile"] {{ background-color: '
        f"{theme_color(style['fill'])}; padding: 1rem; }}"
        if style.get("fill")
        else ""
    )
    return f"""
    .stTile[data-testid="stTile"] {{ border-radius: {TILE_RADIUS}; }}
    {fill}
    {shadow}
    [data-testid="stTileHeader"] {{
        margin-bottom: {HEADER_GAP};
        flex-wrap: nowrap;
    }}
    [data-testid="stTileHeader"] > :first-child {{ min-width: 0; }}
    [data-testid="stTileActions"] {{ flex-shrink: 0; }}
    [data-testid="stTileActions"] [data-testid="stHorizontalBlock"] {{
        flex-wrap: nowrap;
        align-items: center;
        gap: 0.25rem;
    }}
    [class*="st-key-kpi_"] div:has(> [data-testid="stMetricChart"]) {{
        margin-inline: calc(-1 * {padding});
    }}
    """


def _controls() -> dict[str, Any]:
    saved = st.session_state.get(SAVED_KEY, {})
    st.session_state.setdefault(STYLE_KEY, saved.get("style", DEFAULT_STYLE))
    style = (
        st.segmented_control(
            "Tile style",
            options=list(TILE_STYLES),
            selection_mode="single",
            key=STYLE_KEY,
        )
        or DEFAULT_STYLE
    )
    st.session_state[SAVED_KEY] = {"style": style}
    return TILE_STYLES[style]


def _tile(
    label: str,
    style: dict[str, Any],
    *,
    caption: str | None = None,
    key: str | None = None,
) -> Any:
    # Filled styles use CSS for the fill (see ``_dashboard_css``) instead of the
    # tile's ``background``, because a ``background`` re-themes the tile's contents
    # with Streamlit's default palette instead of the active theme's.
    tile_kwargs = {name: value for name, value in style.items() if name != "fill"}
    tile = st.tile(label, caption=caption, key=key, **tile_kwargs)
    tile.header.markdown(":green[:material/verified:]")
    tile.header.menu_button(
        ":material/more_vert:",
        ["Export", "Open report", "Copy link"],
        type="tertiary",
        key=f"tile_menu_{label}",
    )
    return tile


def _kpis(style: dict[str, Any]) -> None:
    wide = sample_data.revenue_wide(12)
    for column, (label, value, delta, chart_type), series in zip(
        st.columns(4), KPIS, wide.columns, strict=False
    ):
        with (
            column,
            _tile(label, style, key=f"kpi_{label}"),
        ):
            st.metric(
                label,
                value,
                delta,
                chart_data=wide[series].tolist(),
                chart_type=chart_type,
                label_visibility="collapsed",
                delta_color="inverse" if label == "Churn" else "normal",
            )


def _charts(style: dict[str, Any], chart_style: ChartStyle) -> None:
    left, right = st.columns([3, 2])
    with (
        left,
        _tile(
            "Revenue by region",
            style,
            caption="Monthly, $k",
        ),
    ):
        st.altair_chart(chart_styles.line_chart(chart_style), width="stretch")
    with (
        right,
        _tile(
            "Traffic by channel",
            style,
            caption="Share of sessions, %",
        ),
    ):
        st.altair_chart(chart_styles.bar_chart(chart_style), width="stretch")


def _tables(style: dict[str, Any], chart_style: ChartStyle) -> None:
    left, right = st.columns([2, 3])
    with (
        left,
        _tile(
            "Orders per quarter",
            style,
            caption="Stacked by region",
        ),
    ):
        st.altair_chart(chart_styles.column_chart(chart_style), width="stretch")
    with (
        right,
        _tile(
            "Top customers",
            style,
            caption="By monthly recurring revenue",
        ),
    ):
        st.dataframe(
            sample_data.customers_table(8).drop(columns=["active"]),
            hide_index=True,
            width="stretch",
            height=260,
            column_config={
                "mrr": st.column_config.NumberColumn("MRR", format="$%d"),
                "health": st.column_config.ProgressColumn(
                    "Health", min_value=0, max_value=1
                ),
            },
        )


def render_tile_dashboard(chart_style: ChartStyle) -> None:
    """Render the style controls and a small dashboard built from ``st.tile``."""
    st.caption(
        "A small dashboard built from real `st.tile` containers and native widgets, "
        "using this theme. Switch the tile style to compare treatments; chart details come from the Charts tab."
    )
    style = _controls()
    st.html(f"<style>{_dashboard_css(style)}</style>")
    _kpis(style)
    _charts(style, chart_style)
    _tables(style, chart_style)
