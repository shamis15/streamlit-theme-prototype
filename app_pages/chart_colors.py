"""Current Streamlit chart colors next to the new Cherry / Crimson palettes."""

from __future__ import annotations

import dataclasses

import altair as alt
import chart_palettes as cp
from color_utils import contrast_ratio, mix
from theme_charts import (
    _bottom_legend,
    _style,
    diverging_heatmap,
    scatter_chart,
    sequential_heatmap,
    stacked_bar_chart,
)
from theme_loader import Mode, Theme, Variant, discover_themes

import streamlit as st

MODE_CHOICES: dict[str, Mode] = {"Light": "light", "Dark": "dark"}
PASS_BADGE = "#1f9d55"
WARN_BADGE = "#d9822b"
FAIL_BADGE = "#d64545"
NEAR_PASS = 2.5
CHART_HEIGHT = 220


def _badge(ratio: float) -> tuple[str, str]:
    if ratio >= cp.GRAPHICS_MIN_CONTRAST:
        return PASS_BADGE, "Pass"
    if ratio >= NEAR_PASS:
        return WARN_BADGE, "Near"
    return FAIL_BADGE, "Fail"


def _chip(ratio: float) -> str:
    color, label = _badge(ratio)
    return (
        f'<span style="font-variant-numeric:tabular-nums;white-space:nowrap">'
        f'{ratio:.1f}:1 <span style="background:{color};color:#fff;border-radius:999px;'
        f'padding:1px 8px;font-size:0.72rem;margin-left:4px">{label}</span></span>'
    )


def _swatch(color: str, background: str, size: int = 28) -> str:
    border = mix(background, "#808080", 0.35)
    return (
        f'<span style="display:inline-block;width:{size}px;height:{size}px;'
        f"border-radius:7px;background:{color};border:1px solid {border};"
        f'vertical-align:middle"></span>'
    )


def _panel(variant: Variant, inner: str) -> str:
    return (
        f'<div style="background:{variant.background};color:{variant.text};'
        f"border:1px solid {variant.border};border-radius:12px;padding:12px 16px;"
        f'font-family:{variant.font_family}">{inner}</div>'
    )


def _slot_table(
    variant: Variant, current: tuple[str, ...], new: tuple[str, ...]
) -> str:
    names = cp.SLOT_NAMES if variant.mode == "light" else cp.SLOT_NAMES_DARK
    bg = variant.background
    muted = mix(bg, variant.text, 0.6)
    head = "".join(
        f'<th style="text-align:left;padding:6px 10px;color:{muted};font-weight:600;'
        f'font-size:0.8rem">{label}</th>'
        for label in ("#", "Slot", "Current", "Contrast", "New", "Contrast", "Change")
    )
    rows = []
    for index, (old_color, new_color) in enumerate(zip(current, new, strict=True)):
        old_ratio = contrast_ratio(old_color, bg)
        new_ratio = contrast_ratio(new_color, bg)
        delta = new_ratio - old_ratio
        delta_color = (
            PASS_BADGE if delta > 0.05 else FAIL_BADGE if delta < -0.05 else muted
        )
        cells = (
            f'<td style="padding:6px 10px;color:{muted}">{index + 1}</td>'
            f'<td style="padding:6px 10px">{names[index]}</td>'
            f'<td style="padding:6px 10px">{_swatch(old_color, bg)} '
            f'<code style="font-size:0.78rem">{old_color}</code></td>'
            f'<td style="padding:6px 10px">{_chip(old_ratio)}</td>'
            f'<td style="padding:6px 10px">{_swatch(new_color, bg)} '
            f'<code style="font-size:0.78rem">{new_color}</code></td>'
            f'<td style="padding:6px 10px">{_chip(new_ratio)}</td>'
            f'<td style="padding:6px 10px;color:{delta_color};font-variant-numeric:tabular-nums">'
            f"{delta:+.1f}</td>"
        )
        rows.append(f'<tr style="border-top:1px solid {variant.border}">{cells}</tr>')
    table = (
        f'<table style="width:100%;border-collapse:collapse"><thead><tr>{head}</tr></thead>'
        f"<tbody>{''.join(rows)}</tbody></table>"
    )
    return _panel(variant, table)


def _strip(colors: tuple[str, ...], background: str, kind: str | None) -> str:
    shown = tuple(cp.simulate_cvd(c, kind) if kind else c for c in colors)
    swatches = "".join(_swatch(c, background, 20) + " " for c in shown)
    return f'<span style="white-space:nowrap">{swatches}</span>'


def _vision_table(
    variant: Variant, current: tuple[str, ...], new: tuple[str, ...]
) -> str:
    bg = variant.background
    muted = mix(bg, variant.text, 0.6)
    labels = {None: "Normal vision", **{k: k.capitalize() for k in cp.CVD_KINDS}}
    head = "".join(
        f'<th style="text-align:left;padding:6px 10px;color:{muted};font-weight:600;'
        f'font-size:0.8rem">{label}</th>'
        for label in ("Vision", "Current", "Closest pair", "New", "Closest pair")
    )
    rows = []
    for kind, label in labels.items():
        old_gap = cp.min_pair_delta_e(current, kind)
        new_gap = cp.min_pair_delta_e(new, kind)
        gap_color = PASS_BADGE if new_gap >= old_gap else WARN_BADGE
        rows.append(
            f'<tr style="border-top:1px solid {variant.border}">'
            f'<td style="padding:6px 10px">{label}</td>'
            f'<td style="padding:6px 10px">{_strip(current, bg, kind)}</td>'
            f'<td style="padding:6px 10px;font-variant-numeric:tabular-nums">{old_gap:.1f}</td>'
            f'<td style="padding:6px 10px">{_strip(new, bg, kind)}</td>'
            f'<td style="padding:6px 10px;color:{gap_color};font-variant-numeric:tabular-nums">'
            f"{new_gap:.1f}</td></tr>"
        )
    table = (
        f'<table style="width:100%;border-collapse:collapse"><thead><tr>{head}</tr></thead>'
        f"<tbody>{''.join(rows)}</tbody></table>"
    )
    return _panel(variant, table)


def _all_colors_chart(
    variant: Variant, colors: tuple[str, ...], title: str
) -> alt.Chart:
    labels = [str(i + 1) for i in range(len(colors))]
    values = [9, 8, 9, 7, 8, 6, 7, 5, 6, 4]
    frame = alt.Data(
        values=[
            {"slot": label, "value": value}
            for label, value in zip(labels, values, strict=True)
        ]
    )
    chart = (
        alt.Chart(frame)
        .mark_bar(cornerRadiusEnd=4)
        .encode(
            x=alt.X("slot:N", title=None, sort=labels, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("value:Q", title=None),
            color=alt.Color(
                "slot:N",
                scale=alt.Scale(domain=labels, range=list(colors)),
                legend=None,
            ),
        )
    )
    return _style(chart, variant, title)


def _line_ten(variant: Variant, colors: tuple[str, ...], title: str) -> alt.Chart:
    rng = range(12)
    rows = [
        {"x": x, "series": str(s + 1), "y": s * 2.2 + 4 + ((x * (s + 3)) % 5) * 0.5}
        for s in range(len(colors))
        for x in rng
    ]
    labels = [str(i + 1) for i in range(len(colors))]
    chart = (
        alt.Chart(alt.Data(values=rows))
        .mark_line(strokeWidth=2.2)
        .encode(
            x=alt.X("x:Q", title=None),
            y=alt.Y("y:Q", title=None),
            color=alt.Color(
                "series:N",
                scale=alt.Scale(domain=labels, range=list(colors)),
                legend=_bottom_legend(),
            ),
        )
    )
    return _style(chart, variant, title).properties(height=CHART_HEIGHT + 60)


def _compare_charts(
    variant: Variant, current: tuple[str, ...], new: tuple[str, ...]
) -> None:
    builders = (
        ("All ten colors", None),
        ("Ten lines", None),
        ("Stacked columns", stacked_bar_chart),
        ("Scatter", scatter_chart),
    )
    for label, builder in builders:
        st.markdown(f"**{label}**")
        left, right = st.columns(2)
        for column, colors, name in ((left, current, "Current"), (right, new, "New")):
            with column:
                if label == "All ten colors":
                    chart = _all_colors_chart(variant, colors, name)
                elif label == "Ten lines":
                    chart = _line_ten(variant, colors, name)
                else:
                    assert builder is not None
                    themed = dataclasses.replace(variant, categorical=colors)
                    title = alt.TitleParams(
                        name, color=variant.text, fontSize=13, anchor="start"
                    )
                    chart = builder(themed).properties(title=title, height=CHART_HEIGHT)
                st.altair_chart(chart, theme=None, width="stretch")


def _ramp_stats(colors: tuple[str, ...], background: str) -> dict[str, float]:
    lightness = cp.lightness_steps(colors)
    steps = [abs(b - a) for a, b in zip(lightness, lightness[1:], strict=False)]
    seen = [
        min(
            cp.delta_e(cp.simulate_cvd(a, kind), cp.simulate_cvd(b, kind))
            for kind in cp.CVD_KINDS
        )
        for a, b in zip(colors, colors[1:], strict=False)
    ]
    return {
        "low": min(lightness),
        "high": max(lightness),
        "step_min": min(steps),
        "step_max": max(steps),
        "end_a": contrast_ratio(colors[0], background),
        "end_b": contrast_ratio(colors[-1], background),
        "seen": min(seen),
    }


def _ramp_table(
    variant: Variant,
    rows: tuple[tuple[str, tuple[str, ...]], ...],
) -> str:
    bg = variant.background
    muted = mix(bg, variant.text, 0.6)
    heads = (
        "Ramp",
        "Colors",
        "Lightness L*",
        "Step size (L*)",
        "Ends vs background",
        "Smallest step, color blind",
    )
    head = "".join(
        f'<th style="text-align:left;padding:6px 10px;color:{muted};font-weight:600;'
        f'font-size:0.8rem">{label}</th>'
        for label in heads
    )
    body = []
    for label, colors in rows:
        stats = _ramp_stats(colors, bg)
        strip = "".join(
            f'<span style="display:inline-block;width:22px;height:28px;background:{c}"></span>'
            for c in colors
        )
        strip = (
            f'<span style="display:inline-flex;border-radius:7px;overflow:hidden;'
            f'border:1px solid {mix(bg, "#808080", 0.35)}">{strip}</span>'
        )
        cells = (
            f'<td style="padding:6px 10px">{label}</td>'
            f'<td style="padding:6px 10px">{strip}</td>'
            f'<td style="padding:6px 10px;font-variant-numeric:tabular-nums">{stats["low"]:.0f} to {stats["high"]:.0f}</td>'
            f'<td style="padding:6px 10px;font-variant-numeric:tabular-nums">{stats["step_min"]:.0f} to {stats["step_max"]:.0f}</td>'
            f'<td style="padding:6px 10px;font-variant-numeric:tabular-nums">{stats["end_a"]:.1f} / {stats["end_b"]:.1f}:1</td>'
            f'<td style="padding:6px 10px;font-variant-numeric:tabular-nums">\u0394E {stats["seen"]:.1f}</td>'
        )
        body.append(f'<tr style="border-top:1px solid {variant.border}">{cells}</tr>')
    table = (
        f'<table style="width:100%;border-collapse:collapse"><thead><tr>{head}</tr></thead>'
        f"<tbody>{''.join(body)}</tbody></table>"
    )
    return _panel(variant, table)


def _ramps(variant: Variant) -> None:
    mode = variant.mode
    stock_seq, stock_div = cp.STOCK_SEQUENTIAL[mode], cp.STOCK_DIVERGING_BY_MODE[mode]
    new_seq, new_div = variant.sequential, variant.diverging
    st.html(
        _ramp_table(
            variant,
            (
                ("Sequential, current", stock_seq),
                ("Sequential, new", new_seq),
                ("Diverging, current", stock_div),
                ("Diverging, new", new_div),
            ),
        )
    )
    st.caption(
        "Lightness L* runs from 0 (black) to 100 (white); an even step size means the "
        "ramp changes steadily. Ends vs background is the contrast of the first and "
        "last color. Smallest step is the closest pair of neighbors under any "
        "color-blind simulation; the lower it is, the more two steps blur together."
    )
    for label, builder, field, stock, new in (
        ("Sequential heatmap", sequential_heatmap, "sequential", stock_seq, new_seq),
        ("Diverging heatmap", diverging_heatmap, "diverging", stock_div, new_div),
    ):
        st.markdown(f"**{label}**")
        left, right = st.columns(2)
        for column, colors, name in ((left, stock, "Current"), (right, new, "New")):
            with column:
                themed = dataclasses.replace(variant, **{field: colors})
                title = alt.TitleParams(
                    name, color=variant.text, fontSize=13, anchor="start"
                )
                chart = builder(themed).properties(title=title, height=CHART_HEIGHT)
                st.altair_chart(chart, theme=None, width="stretch")


def _summary(variant: Variant, current: tuple[str, ...], new: tuple[str, ...]) -> None:
    old = cp.report(current, variant.background)
    now = cp.report(new, variant.background)
    metrics = (
        (
            "At 3:1 or better",
            f"{now.passing} / 10",
            now.passing - old.passing,
            f"{old.passing} / 10",
        ),
        (
            "Lowest contrast",
            f"{now.lowest:.1f}:1",
            round(now.lowest - old.lowest, 1),
            f"{old.lowest:.1f}:1",
        ),
        (
            "Average contrast",
            f"{now.average:.1f}:1",
            round(now.average - old.average, 1),
            f"{old.average:.1f}:1",
        ),
    )
    columns = st.columns(len(metrics) + 1)
    for column, (label, value, delta, was) in zip(columns, metrics, strict=False):
        # Average contrast can fall when saturated colors replace pale tints, so its
        # change is shown without a good/bad color.
        column.metric(
            label,
            value,
            f"{delta:+g} (was {was})",
            delta_color="off" if label == "Average contrast" else "normal",
            border=True,
        )
    columns[-1].metric(
        "Closest pair (red-green)",
        f"{now.distinct['Deuteranopia']:.1f}",
        f"{now.distinct['Deuteranopia'] - old.distinct['Deuteranopia']:+.1f} "
        f"(was {old.distinct['Deuteranopia']:.1f})",
        border=True,
        help="Smallest color difference (ΔE) between any two palette colors as seen with "
        "deuteranopia. Below about 10 is hard to tell apart.",
    )


def _pick_theme(themes: list[Theme]) -> tuple[Theme | None, Mode]:
    by_slug = {theme.slug: theme for theme in themes}
    left, right = st.columns([1, 1], vertical_alignment="bottom")
    slug = left.segmented_control(
        "Theme",
        options=list(by_slug),
        default=next(iter(by_slug), None),
        format_func=lambda s: by_slug[s].name,
        selection_mode="single",
        key="chart_colors_theme",
    )
    mode_label = right.segmented_control(
        "Mode",
        options=list(MODE_CHOICES),
        default="Light",
        selection_mode="single",
        key="chart_colors_mode",
    )
    return by_slug.get(slug or ""), MODE_CHOICES[mode_label or "Light"]


def main() -> None:
    st.title("Chart colors: current vs new")
    st.caption(
        "Same ten-color sequence as Streamlit today (blue pair, red pair, teal, light "
        "green, orange pair, purple, gray). The new colors follow each theme's red, "
        "stay saturated, and raise contrast against the page background. Contrast is "
        "the WCAG ratio; chart marks should reach 3:1 (WCAG 1.4.11)."
    )
    discovery = discover_themes()
    themes = [t for t in discovery.themes if t.slug in {"cherry", "crimson"}]
    for error in discovery.errors:
        st.error(f"Could not load {error}")
    theme, mode = _pick_theme(themes)
    if theme is None:
        st.info("Pick a theme.")
        return
    variant = theme.variant(mode)
    current = cp.STOCK[mode]
    new = variant.categorical

    _summary(variant, current, new)
    st.subheader("Color by color")
    st.html(_slot_table(variant, current, new))
    st.caption(
        "Pass = 3:1 or better against the page background, Near = 2.5 to 3, Fail = "
        "below 2.5. Colors left under 3:1 are kept bright on purpose."
    )

    st.subheader("Color-blind simulation")
    st.html(_vision_table(variant, current, new))
    st.caption(
        "Closest pair is the smallest color difference (CIE ΔE) between any two of the "
        "ten colors under that vision type. Below about 10 is hard to tell apart."
    )

    st.subheader("In charts")
    _compare_charts(variant, current, new)

    st.subheader("Sequential and diverging")
    _ramps(variant)


main()
