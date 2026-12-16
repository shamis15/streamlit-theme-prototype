"""Theme comparison app for candidate Streamlit color themes.

Part A - "Compare all themes" (works without relaunching):
    uv run streamlit run work-tmp/themes/sample_app.py --global.developmentMode=false
    Every top-level ``*.toml`` next to this file is discovered and simulated
    side by side (light and dark) from its TOML values. Set ``THEMES_DIR`` to
    discover themes from another directory.

Part B - "Live preview" (real rendering of one theme):
    uv run python work-tmp/themes/run_theme.py <slug> [--port 8611]
    uv run python work-tmp/themes/run_theme.py --list
    uv run python work-tmp/themes/run_theme.py --all
    The launcher starts this app from ``_runs/<slug>/`` with that theme's TOML
    as ``.streamlit/config.toml``, so native widgets and charts use the theme.
"""

from __future__ import annotations

import streamlit as st

PAGES = (
    st.Page(
        "app_pages/compare_themes.py",
        title="Compare all themes",
        icon=":material/palette:",
        default=True,
    ),
    st.Page(
        "app_pages/cherry_workbench.py",
        title="Cherry workbench",
        icon=":material/colorize:",
    ),
    st.Page(
        "app_pages/crimson_workbench.py",
        title="Crimson workbench",
        icon=":material/colorize:",
    ),
    st.Page(
        "app_pages/chart_colors.py",
        title="Chart colors",
        icon=":material/bar_chart:",
    ),
    st.Page(
        "app_pages/live_preview.py", title="Live preview", icon=":material/visibility:"
    ),
)

st.set_page_config(
    page_title="Theme comparison", page_icon=":material/palette:", layout="wide"
)
st.navigation(PAGES).run()
