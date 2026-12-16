"""Altair charts styled explicitly from a resolved theme variant."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

import altair as alt
import numpy as np
import sample_data
from color_utils import mix
from theme_loader import Variant

if TYPE_CHECKING:
    import pandas as pd

CHART_HEIGHT = 200


def _style(chart: alt.Chart, variant: Variant, title: str) -> alt.Chart:
    text, grid = variant.text, mix(variant.background, variant.text, 0.15)
    return (
        chart.properties(
            title=alt.TitleParams(title, color=text, fontSize=13, anchor="start"),
            height=CHART_HEIGHT,
            background=variant.background,
        )
        .configure(font=variant.font_family)
        .configure_view(stroke=None)
        .configure_axis(
            labelColor=text,
            titleColor=text,
            domainColor=variant.border,
            tickColor=variant.border,
            gridColor=grid,
        )
        .configure_legend(labelColor=text, titleColor=text)
    )


def _categorical_scale(variant: Variant, domain: list[str]) -> alt.Scale:
    return alt.Scale(domain=domain, range=list(variant.categorical[: len(domain)]))


def _bottom_legend() -> alt.Legend:
    return alt.Legend(orient="bottom", columns=3, title=None)


def _ramp_scale(colors: tuple[str, ...], low: float, high: float) -> alt.Scale:
    domain = np.linspace(low, high, len(colors)).round(4).tolist()
    return alt.Scale(domain=domain, range=list(colors))


def line_chart(variant: Variant) -> alt.Chart:
    chart = (
        alt.Chart(sample_data.revenue_long())
        .mark_line(strokeWidth=2)
        .encode(
            x=alt.X("month:T", title=None),
            y=alt.Y("revenue:Q", title="Revenue"),
            color=alt.Color(
                "region:N",
                scale=_categorical_scale(variant, list(sample_data.REGIONS)),
                legend=_bottom_legend(),
            ),
        )
    )
    return _style(chart, variant, "Revenue by region (categorical)")


def stacked_bar_chart(variant: Variant) -> alt.Chart:
    chart = (
        alt.Chart(sample_data.quarterly_long())
        .mark_bar()
        .encode(
            x=alt.X("quarter:N", title=None, axis=alt.Axis(labelAngle=-45)),
            y=alt.Y("orders:Q", title="Orders"),
            color=alt.Color(
                "region:N",
                scale=_categorical_scale(variant, list(sample_data.REGIONS)),
                legend=_bottom_legend(),
            ),
        )
    )
    return _style(chart, variant, "Orders per quarter (stacked)")


def scatter_chart(variant: Variant) -> alt.Chart:
    plans = ["Starter", "Growth", "Enterprise"]
    chart = (
        alt.Chart(sample_data.scatter_groups())
        .mark_circle(opacity=0.8)
        .encode(
            x=alt.X("spend:Q", title="Spend"),
            y=alt.Y("usage:Q", title="Usage"),
            size=alt.Size("size:Q", legend=None, scale=alt.Scale(range=[20, 160])),
            color=alt.Color(
                "plan:N",
                scale=_categorical_scale(variant, plans),
                legend=_bottom_legend(),
            ),
        )
    )
    return _style(chart, variant, "Spend vs usage (scatter)")


def _heatmap(
    variant: Variant,
    data_frame: pd.DataFrame,
    value: str,
    scale: alt.Scale,
    title: str,
) -> alt.Chart:
    chart = (
        alt.Chart(data_frame)
        .mark_rect(stroke=variant.background, strokeWidth=1.5)
        .encode(
            x=alt.X("hour:O", title=None, sort=list(sample_data.HOURS)),
            y=alt.Y("weekday:O", title=None, sort=list(sample_data.WEEKDAYS)),
            color=alt.Color(
                f"{value}:Q",
                scale=scale,
                legend=alt.Legend(orient="right", gradientLength=120, title=None),
            ),
        )
    )
    return _style(chart, variant, title)


def sequential_heatmap(variant: Variant) -> alt.Chart:
    return _heatmap(
        variant,
        sample_data.heatmap_sequential(),
        "traffic",
        _ramp_scale(variant.sequential, 0, 100),
        "Traffic intensity (sequential)",
    )


def diverging_heatmap(variant: Variant) -> alt.Chart:
    return _heatmap(
        variant,
        sample_data.heatmap_diverging(),
        "delta",
        _ramp_scale(variant.diverging, -1, 1),
        "Change vs target (diverging)",
    )


def donut_chart(variant: Variant) -> alt.Chart:
    data = sample_data.channel_share()
    chart = (
        alt.Chart(data)
        .mark_arc(innerRadius=45, stroke=variant.background, strokeWidth=2)
        .encode(
            theta=alt.Theta("share:Q", stack=True),
            color=alt.Color(
                "channel:N",
                scale=_categorical_scale(variant, data["channel"].tolist()),
                title=None,
                legend=alt.Legend(orient="right"),
            ),
        )
    )
    return _style(chart, variant, "Traffic by channel (donut)")


ChartBuilder = Callable[[Variant], alt.Chart]

CHART_ROWS: tuple[tuple[ChartBuilder, ChartBuilder], ...] = (
    (line_chart, stacked_bar_chart),
    (scatter_chart, donut_chart),
    (sequential_heatmap, diverging_heatmap),
)
