"""Read the colors of the theme that is applied to the running app."""

from __future__ import annotations

from theme_loader import DEFAULT_COLORS

import streamlit as st
from streamlit import config


def mode() -> str:
    """The current light or dark mode of the running app."""
    return "dark" if st.context.theme.type == "dark" else "light"


def theme_color(key: str) -> str:
    """The applied theme's color for ``key`` (for example ``"greenColor"``) in this mode."""
    current = mode()
    return (
        config.get_option(f"theme.{current}.{key}")
        or config.get_option(f"theme.{key}")
        or DEFAULT_COLORS[current][key]
    )
