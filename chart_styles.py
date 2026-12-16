"""Chart builders with adjustable details (bar radius, grid, line width, legend, ...).

The charts are Altair charts rendered with ``st.altair_chart``, so they pick up the applied
theme's palettes. ``ChartStyle`` holds the details that are tuned from the Charts tab and
reused by the dashboard.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Final

import altair as alt
import sample_data
from live_theme import theme_color

import streamlit as st

CURVES: Final = ("linear", "monotone", "step", "cardinal")
LEGENDS: Final = ("top", "bottom", "right", "none")
STATE_PREFIX: Final = "chart_style_"
SAVED_KEY: Final = "chart_style_saved"
DEFAULT_HEIGHT: Final = 260


@dataclass(frozen=True)
class ChartStyle:
    """Details shared by every chart."""

    bar_radius: int = 4
    bar_size: int = 22
    grid: bool = True
    line_width: float = 2.0
    curve: str = "monotone"
    points: bool = False
    area_opacity: float = 0.35
    legend: str = "top"
    labels: bool = True


def chart_controls() -> ChartStyle:
    """Render the chart detail controls and return the chosen style.

    Choices are saved in plain session-state keys so they survive leaving the page.
    """
    saved = st.session_state.get(SAVED_KEY, {})
    for name, default in asdict(ChartStyle()).items():
        st.session_state.setdefault(f"{STATE_PREFIX}{name}", saved.get(name, default))

    def reset() -> None:
        for name, default in asdict(ChartStyle()).items():
            st.session_state[f"{STATE_PREFIX}{name}"] = default

    bars, lines, shared, legend = st.columns(4)
    with bars:
        st.slider(
            "Bar corner radius", 0, 12, key=f"{STATE_PREFIX}bar_radius", format="%d px"
        )
        st.slider("Bar thickness", 8, 40, key=f"{STATE_PREFIX}bar_size", format="%d px")
    with lines:
        st.slider(
            "Line width",
            0.5,
            5.0,
            step=0.5,
            key=f"{STATE_PREFIX}line_width",
            format="%.1f px",
        )
        st.slider(
            "Area opacity", 0.0, 1.0, step=0.05, key=f"{STATE_PREFIX}area_opacity"
        )
    with shared:
        st.toggle("Gridlines", key=f"{STATE_PREFIX}grid")
        st.toggle("Points on lines", key=f"{STATE_PREFIX}points")
        st.toggle("Value labels", key=f"{STATE_PREFIX}labels")
    with legend:
        st.selectbox("Line curve", CURVES, key=f"{STATE_PREFIX}curve")
        st.selectbox("Legend", LEGENDS, key=f"{STATE_PREFIX}legend")
        st.button("Reset details", on_click=reset, width="stretch")

    style = ChartStyle(
        **{
            name: st.session_state[f"{STATE_PREFIX}{name}"]
            for name in asdict(ChartStyle())
        }
    )
    st.session_state[SAVED_KEY] = asdict(style)
    return style


def _legend(style: ChartStyle) -> alt.Legend | None:
    return (
        None if style.legend == "none" else alt.Legend(orient=style.legend, title=None)
    )


def _value_axis(style: ChartStyle) -> alt.Axis:
    return alt.Axis(grid=style.grid, title=None)


def bar_chart(style: ChartStyle, height: int = DEFAULT_HEIGHT) -> alt.Chart:
    """Horizontal bars with rounded ends and an optional value label after each bar."""
    base = alt.Chart(sample_data.channel_share()).encode(
        y=alt.Y("channel:N", sort="-x", title=None),
        x=alt.X("share:Q", axis=_value_axis(style)),
    )
    bars = base.mark_bar(cornerRadiusEnd=style.bar_radius, size=style.bar_size)
    if not style.labels:
        return bars.properties(height=height)
    labels = base.mark_text(align="left", dx=6, color=theme_color("textColor")).encode(
        text="share:Q"
    )
    return (bars + labels).properties(height=height)


def column_chart(style: ChartStyle, height: int = DEFAULT_HEIGHT) -> alt.Chart:
    """Stacked columns; each segment's end is rounded."""
    return (
        alt.Chart(sample_data.quarterly_long())
        .mark_bar(cornerRadiusEnd=max(style.bar_radius - 1, 0))
        .encode(
            x=alt.X("quarter:N", sort=None, title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("orders:Q", axis=_value_axis(style)),
            color=alt.Color("region:N", legend=_legend(style)),
        )
        .properties(height=height)
    )


def grouped_column_chart(style: ChartStyle, height: int = DEFAULT_HEIGHT) -> alt.Chart:
    """Side-by-side columns for the last four quarters."""
    data = sample_data.quarterly_long()
    data = data[data["quarter"].isin(sorted(data["quarter"].unique())[-4:])]
    return (
        alt.Chart(data)
        .mark_bar(cornerRadiusEnd=style.bar_radius)
        .encode(
            x=alt.X("quarter:N", sort=None, title=None, axis=alt.Axis(labelAngle=0)),
            xOffset="region:N",
            y=alt.Y("orders:Q", axis=_value_axis(style)),
            color=alt.Color("region:N", legend=_legend(style)),
        )
        .properties(height=height)
    )


def line_chart(style: ChartStyle, height: int = DEFAULT_HEIGHT) -> alt.Chart:
    """One line per region, with optional points."""
    point = (
        alt.OverlayMarkDef(filled=True, size=style.line_width * 25)
        if style.points
        else False
    )
    return (
        alt.Chart(sample_data.revenue_long(12))
        .mark_line(strokeWidth=style.line_width, interpolate=style.curve, point=point)
        .encode(
            x=alt.X("month:T", title=None, axis=alt.Axis(format="%b", grid=False)),
            y=alt.Y("revenue:Q", axis=_value_axis(style), scale=alt.Scale(zero=False)),
            color=alt.Color("region:N", legend=_legend(style)),
        )
        .properties(height=height)
    )


def area_chart(style: ChartStyle, height: int = DEFAULT_HEIGHT) -> alt.Chart:
    """Stacked areas with a line along each top edge."""
    return (
        alt.Chart(sample_data.revenue_long(12))
        .mark_area(
            opacity=style.area_opacity,
            interpolate=style.curve,
            line={"strokeWidth": style.line_width},
        )
        .encode(
            x=alt.X("month:T", title=None, axis=alt.Axis(format="%b", grid=False)),
            y=alt.Y("revenue:Q", axis=_value_axis(style)),
            color=alt.Color("region:N", legend=_legend(style)),
        )
        .properties(height=height)
    )


def scatter_chart(style: ChartStyle, height: int = DEFAULT_HEIGHT) -> alt.Chart:
    """Bubbles sized by usage, one color per plan."""
    return (
        alt.Chart(sample_data.scatter_groups())
        .mark_circle(opacity=0.75)
        .encode(
            x=alt.X("spend:Q", axis=_value_axis(style)),
            y=alt.Y("usage:Q", axis=_value_axis(style)),
            size=alt.Size("size:Q", legend=None, scale=alt.Scale(range=[40, 360])),
            color=alt.Color("plan:N", legend=_legend(style)),
        )
        .properties(height=height)
    )


def donut_chart(style: ChartStyle, height: int = DEFAULT_HEIGHT) -> alt.Chart:
    """Donut with rounded, slightly separated slices."""
    return (
        alt.Chart(sample_data.channel_share())
        .mark_arc(innerRadius=height / 4, cornerRadius=style.bar_radius, padAngle=0.03)
        .encode(
            theta=alt.Theta("share:Q"),
            color=alt.Color("channel:N", legend=_legend(style)),
        )
        .properties(height=height)
    )


def heatmap_chart(style: ChartStyle, height: int = DEFAULT_HEIGHT) -> alt.Chart:
    """Sequential heatmap with rounded cells separated by the page background."""
    return (
        alt.Chart(sample_data.heatmap_sequential())
        .mark_rect(
            cornerRadius=style.bar_radius,
            stroke=theme_color("backgroundColor"),
            strokeWidth=2,
        )
        .encode(
            x=alt.X(
                "weekday:N",
                sort=list(sample_data.WEEKDAYS),
                title=None,
                axis=alt.Axis(labelAngle=0),
            ),
            y=alt.Y("hour:N", title=None),
            color=alt.Color("traffic:Q", legend=_legend(style), title=None),
        )
        .properties(height=height)
    )


def histogram_chart(style: ChartStyle, height: int = DEFAULT_HEIGHT) -> alt.Chart:
    """Histogram with rounded tops."""
    return (
        alt.Chart(sample_data.scatter_groups(120))
        .mark_bar(
            cornerRadiusTopLeft=style.bar_radius,
            cornerRadiusTopRight=style.bar_radius,
        )
        .encode(
            x=alt.X("spend:Q", bin=alt.Bin(maxbins=18), title=None),
            y=alt.Y("count():Q", axis=_value_axis(style)),
        )
        .properties(height=height)
    )


def diverging_chart(style: ChartStyle, height: int = DEFAULT_HEIGHT) -> alt.Chart:
    """Change versus target per weekday, green above zero and red below."""
    data = (
        sample_data.heatmap_diverging()
        .groupby("weekday", as_index=False)["delta"]
        .mean()
    )
    positive = alt.datum.delta > 0
    return (
        alt.Chart(data)
        .mark_bar(cornerRadius=style.bar_radius, size=style.bar_size)
        .encode(
            x=alt.X(
                "weekday:N",
                sort=list(sample_data.WEEKDAYS),
                title=None,
                axis=alt.Axis(labelAngle=0),
            ),
            y=alt.Y("delta:Q", axis=_value_axis(style)),
            color=alt.condition(
                positive,
                alt.value(theme_color("greenColor")),
                alt.value(theme_color("redColor")),
            ),
        )
        .properties(height=height)
    )


GALLERY: Final = (
    ("Bar", "Horizontal bars with value labels", bar_chart),
    ("Stacked columns", "Quarterly orders by region", column_chart),
    ("Grouped columns", "Last four quarters, side by side", grouped_column_chart),
    ("Line", "Monthly revenue by region", line_chart),
    ("Area", "Stacked monthly revenue", area_chart),
    ("Scatter", "Spend versus usage, sized by seats", scatter_chart),
    ("Donut", "Share of sessions by channel", donut_chart),
    ("Heatmap", "Traffic by weekday and hour", heatmap_chart),
    ("Histogram", "Distribution of spend", histogram_chart),
    ("Diverging bars", "Change versus target", diverging_chart),
)


def render_chart_gallery(style: ChartStyle) -> None:
    """Render every chart type in a two-column grid."""
    for index in range(0, len(GALLERY), 2):
        for column, (title, caption, builder) in zip(
            st.columns(2), GALLERY[index : index + 2], strict=False
        ):
            with column, st.container(border=True):
                st.markdown(f"**{title}**")
                st.caption(caption)
                st.altair_chart(builder(style), width="stretch")

    with st.expander("Native `st.*` charts (no detail controls)"):
        wide = sample_data.revenue_wide(12)
        first, second = st.columns(2)
        with first:
            st.caption("st.line_chart")
            st.line_chart(wide, height=DEFAULT_HEIGHT)
            st.caption("st.bar_chart")
            st.bar_chart(
                sample_data.channel_share(),
                x="channel",
                y="share",
                height=DEFAULT_HEIGHT,
            )
        with second:
            st.caption("st.area_chart")
            st.area_chart(wide, height=DEFAULT_HEIGHT)
            st.caption("st.scatter_chart")
            st.scatter_chart(
                sample_data.scatter_groups(),
                x="spend",
                y="usage",
                color="plan",
                height=DEFAULT_HEIGHT,
            )
