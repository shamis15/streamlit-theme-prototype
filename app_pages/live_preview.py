"""Part B: a realistic data app built from native Streamlit elements."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import altair as alt
import sample_data
from theme_loader import Theme, discover_themes
from theme_runtime import apply_theme_options, theme_options
from recolor import KEEP
from workbench import whatif_key

import streamlit as st

if TYPE_CHECKING:
    import pandas as pd

ACTIVE_THEME_ENV = "THEME_SLUG"
DEFAULT_CHOICE = "Streamlit default"
CHOICE_KEY = "live_preview_theme"
WORKBENCH_KEY = "live_preview_use_workbench"
SAVED_KEY = "live_preview_saved"


def weekday_axis() -> alt.Y:
    return alt.Y("weekday:O", sort=list(sample_data.WEEKDAYS))


def _workbench_changes(theme: Theme) -> dict[str, str | None]:
    """Return the what-if changes saved by the theme's workbench (empty if none)."""
    saved = st.session_state.get(whatif_key(theme.slug)) or {}
    changes = {
        "brand_color": saved.get("color"),
        "grays": saved.get("grays", KEEP),
        "named": saved.get("named", KEEP),
    }
    return changes if any(v not in (None, KEEP) for v in changes.values()) else {}


def render_theme_picker() -> None:
    """Let the user pick a theme, apply it as the real theme, and rerun if it changed."""
    themes = {theme.slug: theme for theme in discover_themes().themes}
    options = [DEFAULT_CHOICE, *themes]
    launcher_slug = os.environ.get(ACTIVE_THEME_ENV)
    saved = st.session_state.get(SAVED_KEY, {})
    fallback = launcher_slug if launcher_slug in themes else DEFAULT_CHOICE
    saved_choice = saved.get("choice")
    st.session_state.setdefault(
        CHOICE_KEY, saved_choice if saved_choice in options else fallback
    )
    st.session_state.setdefault(WORKBENCH_KEY, saved.get("use_workbench", True))

    left, right = st.columns([2, 3], vertical_alignment="bottom")
    choice = left.selectbox(
        "Theme",
        options=options,
        format_func=lambda slug: themes[slug].name if slug in themes else slug,
        key=CHOICE_KEY,
    )
    theme = themes.get(choice)
    changes = _workbench_changes(theme) if theme else {}
    summary = ", ".join(str(v) for v in changes.values() if v not in (None, KEEP))
    use_workbench = right.toggle(
        f"Include my {theme.name} workbench changes ({summary})"
        if changes and theme
        else "Include my workbench changes",
        key=WORKBENCH_KEY,
        disabled=not changes,
    )

    st.session_state[SAVED_KEY] = {"choice": choice, "use_workbench": use_workbench}

    if theme is None or theme.path is None:
        options_to_apply: dict[str, object] = {}
    else:
        options_to_apply = theme_options(
            theme.path, **(changes if use_workbench else {})
        )
    if apply_theme_options(options_to_apply):
        st.rerun()

    if theme is None:
        st.caption("Showing Streamlit's built-in theme.")
    elif changes and use_workbench:
        st.caption(
            f"Showing **{theme.name}** with these workbench changes: **{summary}**."
        )
    else:
        st.caption(f"Showing **{theme.name}** as defined in `{theme.path.name}`.")


def render_sidebar() -> tuple[list[str], int]:
    with st.sidebar:
        st.header("Filters")
        regions = st.multiselect(
            "Regions",
            options=list(sample_data.REGIONS),
            default=list(sample_data.REGIONS[:3]),
        )
        st.selectbox("Plan", ["All plans", "Starter", "Growth", "Enterprise"])
        months = st.slider("Months", min_value=6, max_value=24, value=18)
        st.toggle("Include forecasts", value=True)
        st.radio("Currency", ["USD", "EUR", "GBP"], horizontal=True)
        st.button("Apply filters", type="primary", width="stretch")
        st.button("Reset", width="stretch")
    return regions or list(sample_data.REGIONS[:1]), months


def render_metrics(revenue_wide: pd.DataFrame) -> None:
    latest, previous = revenue_wide.iloc[-1], revenue_wide.iloc[-2]
    columns = st.columns(4)
    for column, region in zip(columns, revenue_wide.columns, strict=False):
        column.metric(
            f"{region} revenue",
            f"${latest[region]:.1f}k",
            f"{latest[region] - previous[region]:+.1f}k",
            border=True,
        )


def render_overview(regions: list[str], months: int) -> None:
    wide = sample_data.revenue_wide(months)[regions]
    render_metrics(wide)
    left, right = st.columns(2)
    with left:
        st.subheader("Line chart")
        st.line_chart(wide)
    with right:
        st.subheader("Area chart")
        st.area_chart(wide)
    st.subheader("Bar chart (stacked)")
    recent = wide.tail(8)
    st.bar_chart(recent.set_axis(recent.index.strftime("%b %Y")), sort=False)


def render_distribution() -> None:
    scatter = sample_data.scatter_groups()
    left, right = st.columns(2)
    with left:
        st.subheader("Scatter chart")
        st.scatter_chart(scatter, x="spend", y="usage", color="plan", size="size")
    with right:
        st.subheader("Altair chart (default encodings)")
        st.altair_chart(
            alt.Chart(scatter).mark_circle().encode(x="spend", y="usage", color="plan")
        )
    left, right = st.columns(2)
    with left:
        st.subheader("Sequential heatmap")
        st.altair_chart(
            alt.Chart(sample_data.heatmap_sequential())
            .mark_rect()
            .encode(x="hour:O", y=weekday_axis(), color="traffic:Q")
        )
    with right:
        st.subheader("Diverging heatmap")
        st.altair_chart(
            alt.Chart(sample_data.heatmap_diverging())
            .mark_rect()
            .encode(
                x="hour:O",
                y=weekday_axis(),
                color=alt.Color("delta:Q", scale=alt.Scale(domainMid=0)),
            )
        )
    st.subheader("Dataframe")
    st.dataframe(
        sample_data.customers_table(),
        hide_index=True,
        width="stretch",
        column_config={
            "mrr": st.column_config.NumberColumn("MRR", format="$%d"),
            "health": st.column_config.ProgressColumn(
                "Health", min_value=0, max_value=1
            ),
        },
    )


def render_widgets() -> None:
    st.subheader("Buttons and feedback")
    left, middle, right = st.columns(3)
    left.button("Primary action", type="primary")
    middle.button("Secondary action")
    if right.button("Show toast", icon=":material/notifications:"):
        st.toast("Report exported successfully", icon=":material/check_circle:")
    st.error("Error: the nightly sync failed.")
    st.warning("Warning: usage is above 80% of quota.")
    st.success("Success: 128 records imported.")
    st.info("Info: a new report template is available.")
    st.subheader("Colored text")
    st.markdown(
        ":red[red] · :orange[orange] · :yellow[yellow] · :green[green] · "
        ":blue[blue] · :violet[violet] · :gray[gray] · :primary[primary] · "
        "[a regular link](https://streamlit.io)"
    )
    st.markdown(
        ":red-badge[Failed] :orange-badge[Pending] :green-badge[Healthy] "
        ":blue-badge[Info] :violet-badge[Beta] :gray-badge[Archived]"
    )
    with st.expander("Expander with form controls"):
        st.text_input("Search customers", placeholder="Type a name")
        st.checkbox("Only active customers", value=True)
        st.date_input("Since", value=None)
        st.progress(0.6, text="Importing")


def main() -> None:
    st.title("Sales dashboard")
    render_theme_picker()
    regions, months = render_sidebar()
    overview, distribution, widgets = st.tabs(
        ["Overview", "Distribution", "Widgets & status"]
    )
    with overview:
        render_overview(regions, months)
    with distribution:
        render_distribution()
    with widgets:
        render_widgets()


main()
