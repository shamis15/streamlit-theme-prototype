"""HTML for the themed preview card (swatches, mock app UI, palette strips)."""

from __future__ import annotations

from html import escape
from typing import TYPE_CHECKING

from color_utils import (
    STREAMLIT_RED,
    compare_colors,
    contrast_ratio,
    mix,
    readable_text_color,
)
from theme_loader import CORE_KEYS, NAMED_KEYS, Theme, Variant, css_slug

if TYPE_CHECKING:
    from collections.abc import Iterable

_LABELS = {
    "primaryColor": "primary",
    "backgroundColor": "background",
    "secondaryBackgroundColor": "secondary",
    "textColor": "text",
    "linkColor": "link",
    "borderColor": "border",
}


def container_key(theme: Theme, variant: Variant) -> str:
    return f"preview_{css_slug(theme.slug)}_{variant.mode}"


def container_css(theme: Theme, variant: Variant) -> str:
    """Style for the Streamlit container that wraps a card and its charts."""
    imports = "".join(f'@import url("{url}");' for url in variant.font_imports)
    return (
        f"{imports}.st-key-{container_key(theme, variant)} {{"
        f"background:{variant.background};"
        f"border:1px solid {variant.border};"
        f"border-radius:{variant.radius};"
        "padding:1rem;}"
    )


def _style(**rules: str) -> str:
    return ";".join(f"{key.replace('_', '-')}:{value}" for key, value in rules.items())


def _swatch(label: str, color: str, variant: Variant, *, width: str = "88px") -> str:
    ink = readable_text_color(color)
    box = _style(
        width=width,
        background=color,
        color=ink,
        border=f"1px solid {variant.border}",
        border_radius=variant.radius,
        padding="6px 8px",
        font_size="11px",
        line_height="1.3",
        box_sizing="border-box",
    )
    return f'<div style="{box}"><b>{escape(label)}</b><br>{escape(color)}</div>'


def _swatch_row(items: Iterable[tuple[str, str]], variant: Variant) -> str:
    row = _style(display="flex", flex_wrap="wrap", gap="6px")
    return (
        f'<div style="{row}">'
        + "".join(_swatch(k, v, variant) for k, v in items)
        + "</div>"
    )


def _heading(text: str, variant: Variant) -> str:
    style = _style(
        margin="14px 0 6px",
        font_size="11px",
        letter_spacing="0.08em",
        text_transform="uppercase",
        opacity="0.7",
    )
    return f'<div style="{style}">{escape(text)}</div>'


def _brand_red_tile(label: str, color: str, variant: Variant) -> str:
    comparison = compare_colors(color, STREAMLIT_RED)
    ink = readable_text_color(color)
    verdict = (
        f"identical to {STREAMLIT_RED}"
        if comparison.is_identical
        else f"{comparison.channel_label} · {comparison.luminance_label} · "
        f"{comparison.distance_percent:.1f}% apart"
    )
    contrast = contrast_ratio(color, variant.background)
    tile = _style(
        flex="1 1 220px",
        border=f"1px solid {variant.border}",
        border_radius=variant.radius,
        overflow="hidden",
    )
    main = _style(background=color, color=ink, padding="14px 12px")
    ref = _style(
        display="inline-block",
        width="12px",
        height="12px",
        background=STREAMLIT_RED,
        border=f"1px solid {variant.border}",
        vertical_align="middle",
        margin_right="6px",
    )
    return (
        f'<div style="{tile}">'
        f'<div style="{main}"><div style="font-size:11px;opacity:.85">{escape(label)}</div>'
        f'<div style="font-size:24px;font-weight:700">{escape(color)}</div></div>'
        f'<div style="padding:8px 12px;font-size:11px;line-height:1.5">'
        f'<span style="{ref}"></span>vs {STREAMLIT_RED}: {escape(verdict)}<br>'
        f"contrast on background {contrast:.2f}:1</div></div>"
    )


def _brand_red(variant: Variant) -> str:
    wrap = _style(display="flex", flex_wrap="wrap", gap="8px")
    return (
        f'<div style="{wrap}">'
        + _brand_red_tile(
            "Brand red · primaryColor", variant.colors["primaryColor"], variant
        )
        + _brand_red_tile("redColor", variant.colors["redColor"], variant)
        + "</div>"
    )


def _palette_strip(title: str, colors: tuple[str, ...], variant: Variant) -> str:
    cells = "".join(
        f'<div title="{escape(color)}" style="flex:1;height:26px;background:{color}"></div>'
        for color in colors
    )
    strip = _style(
        display="flex",
        border=f"1px solid {variant.border}",
        border_radius=variant.radius,
        overflow="hidden",
    )
    return (
        f'<div style="font-size:11px;margin:6px 0 3px">{escape(title)} ({len(colors)})</div>'
        f'<div style="{strip}">{cells}</div>'
    )


def _button(
    label: str, *, background: str, color: str, border: str, variant: Variant
) -> str:
    style = _style(
        display="inline-block",
        background=background,
        color=color,
        border=f"1px solid {border}",
        border_radius=variant.button_radius,
        padding="6px 14px",
        font_size="13px",
    )
    return f'<span style="{style}">{escape(label)}</span>'


def _alert(label: str, color: str, variant: Variant) -> str:
    style = _style(
        background=mix(variant.background, color, 0.16),
        color=variant.text,
        border_left=f"4px solid {color}",
        border_radius=variant.radius,
        padding="5px 10px",
        font_size="12px",
    )
    return f'<span style="{style}">{escape(label)}</span>'


def _mock_sidebar(variant: Variant) -> str:
    side = variant.sidebar
    panel = _style(
        width="96px",
        flex="none",
        background=side["backgroundColor"],
        color=side["textColor"],
        border_right=f"1px solid {side['borderColor']}",
        padding="12px 10px",
        font_size="12px",
        line_height="2",
    )
    active = _style(
        background=side["secondaryBackgroundColor"],
        color=side["primaryColor"],
        border_radius=variant.radius,
        padding="0 6px",
        font_weight="600",
    )
    return (
        f'<div style="{panel}"><div style="{active}">Overview</div>'
        '<div style="padding:0 6px">Reports</div><div style="padding:0 6px">Settings</div></div>'
    )


def _mock_main(variant: Variant) -> str:
    colors = variant.colors
    main = _style(flex="1", padding="14px 16px", min_width="0")
    heading = _style(
        font_family=variant.heading_font_family,
        font_size="20px",
        font_weight="700",
        margin="0 0 6px",
    )
    metric = _style(
        display="inline-block",
        background=colors["secondaryBackgroundColor"],
        border=f"1px solid {variant.border}",
        border_radius=variant.radius,
        padding="8px 14px",
        margin_top="10px",
    )
    buttons = _button(
        "Primary",
        background=colors["primaryColor"],
        color=readable_text_color(colors["primaryColor"]),
        border=colors["primaryColor"],
        variant=variant,
    ) + _button(
        "Secondary",
        background=variant.background,
        color=variant.text,
        border=variant.border,
        variant=variant,
    )
    alerts = "".join(
        _alert(label, colors[key], variant)
        for label, key in (
            ("Error", "redColor"),
            ("Warning", "orangeColor"),
            ("Success", "greenColor"),
            ("Info", "blueColor"),
        )
    )
    return (
        f'<div style="{main}"><div style="{heading}">Sales dashboard</div>'
        '<div style="font-size:13px">Revenue is up this quarter. '
        f'<span style="color:{colors["linkColor"]};text-decoration:underline">'
        "Read the full report</span>.</div>"
        f'<div style="{_style(display="flex", gap="8px", margin_top="10px")}">{buttons}</div>'
        f'<div style="{metric}"><div style="font-size:11px;opacity:.75">Revenue</div>'
        '<div style="font-size:22px;font-weight:600">$48.2k</div>'
        f'<div style="font-size:11px;color:{colors["greenColor"]}">▲ 4.2%</div></div>'
        f'<div style="{_style(display="flex", flex_wrap="wrap", gap="6px", margin_top="10px")}">'
        f"{alerts}</div></div>"
    )


def _mock_app(variant: Variant) -> str:
    frame = _style(
        display="flex",
        border=f"1px solid {variant.border}",
        border_radius=variant.radius,
        overflow="hidden",
        background=variant.background,
    )
    return f'<div style="{frame}">{_mock_sidebar(variant)}{_mock_main(variant)}</div>'


def card_html(theme: Theme, variant: Variant) -> str:
    """Return the themed card markup for ``variant`` of ``theme``."""
    root = _style(
        color=variant.text,
        font_family=variant.font_family,
        font_size="13px",
    )
    title = _style(
        font_family=variant.heading_font_family, font_size="18px", font_weight="700"
    )
    badge = _style(
        font_size="11px",
        padding="1px 8px",
        margin_left="8px",
        border=f"1px solid {variant.border}",
        border_radius="999px",
        font_weight="500",
    )
    description = (
        f'<div style="opacity:.75;font-size:12px;margin:2px 0 10px">{escape(theme.description)}</div>'
        if theme.description
        else ""
    )
    named = [(key.removesuffix("Color"), variant.colors[key]) for key in NAMED_KEYS]
    core = [(_LABELS[key], variant.colors[key]) for key in CORE_KEYS]
    return (
        f'<div style="{root}">'
        f'<div style="{title}">{escape(theme.name)}<span style="{badge}">{variant.mode}</span></div>'
        f"{description}{_brand_red(variant)}"
        f"{_heading('Core colors', variant)}{_swatch_row(core, variant)}"
        f"{_heading('Named colors', variant)}{_swatch_row(named, variant)}"
        f"{_heading('Mock app', variant)}{_mock_app(variant)}"
        f"{_heading('Chart palettes', variant)}"
        f"{_palette_strip('Categorical', variant.categorical, variant)}"
        f"{_palette_strip('Sequential', variant.sequential, variant)}"
        f"{_palette_strip('Diverging', variant.diverging, variant)}"
        f"{_heading('Charts', variant)}</div>"
    )
