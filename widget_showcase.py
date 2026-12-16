"""HTML mock-ups of Streamlit widgets and elements drawn in a theme variant's colors."""

from __future__ import annotations

from html import escape
from typing import TYPE_CHECKING

from color_utils import (
    mix,
    readable_text_color,
    readable_text_on_tint,
    tinted_surface,
)

if TYPE_CHECKING:
    from collections.abc import Iterable

    from theme_loader import Variant

TAB_LABELS = ("Overview", "Details", "Settings")
RADIO_OPTIONS = ("Daily", "Weekly", "Monthly")
TAGS = ("North", "East")
TABLE_ROWS = (
    ("Alpha", "$12.4k", "+4.2%"),
    ("Beta", "$9.8k", "-1.3%"),
    ("Gamma", "$7.1k", "+0.8%"),
)


def _style(**rules: str) -> str:
    return ";".join(f"{key.replace('_', '-')}:{value}" for key, value in rules.items())


def _label(text: str) -> str:
    return (
        f'<div style="font-size:12px;opacity:.8;margin-bottom:4px">{escape(text)}</div>'
    )


def _field(variant: Variant, content: str, *, width: str = "100%") -> str:
    box = _style(
        width=width,
        box_sizing="border-box",
        background=variant.colors["secondaryBackgroundColor"],
        border=f"1px solid {variant.border}",
        border_radius=variant.radius,
        padding="7px 10px",
        font_size="13px",
    )
    return f'<div style="{box}">{content}</div>'


def _section(title: str, body: str, variant: Variant) -> str:
    box = _style(
        border=f"1px solid {variant.border}",
        border_radius=variant.radius,
        padding="12px 14px",
        margin_bottom="10px",
    )
    head = _style(
        font_size="11px",
        letter_spacing="0.08em",
        text_transform="uppercase",
        opacity="0.65",
        margin_bottom="8px",
    )
    return f'<div style="{box}"><div style="{head}">{escape(title)}</div>{body}</div>'


def _row(items: Iterable[str], *, gap: str = "8px", wrap: bool = True) -> str:
    style = _style(
        display="flex",
        flex_wrap="wrap" if wrap else "nowrap",
        gap=gap,
        align_items="center",
    )
    return f'<div style="{style}">{"".join(items)}</div>'


def _button(label: str, kind: str, variant: Variant) -> str:
    colors = variant.colors
    primary = colors["primaryColor"]
    if kind == "primary":
        look = {
            "background": primary,
            "color": readable_text_color(primary),
            "border": f"1px solid {primary}",
        }
    elif kind == "secondary":
        look = {
            "background": variant.background,
            "color": variant.text,
            "border": f"1px solid {variant.border}",
        }
    else:
        look = {
            "background": "transparent",
            "color": primary,
            "border": "1px solid transparent",
        }
    style = _style(
        **look,
        display="inline-block",
        border_radius=variant.button_radius,
        padding="6px 16px",
        font_size="13px",
        font_weight="500",
    )
    return f'<span style="{style}">{escape(label)}</span>'


def _buttons(variant: Variant) -> str:
    return _row(
        [
            _button("Primary", "primary", variant),
            _button("Secondary", "secondary", variant),
            _button("Tertiary", "tertiary", variant),
        ]
    )


def _text_inputs(variant: Variant) -> str:
    focus = _style(
        box_shadow=f"0 0 0 2px {variant.colors['primaryColor']}",
        border_color=variant.colors["primaryColor"],
    )
    focused = _field(variant, "Focused input").replace('style="', f'style="{focus};', 1)
    return (
        _label("Text input")
        + _field(variant, '<span style="opacity:.55">Type something…</span>')
        + '<div style="height:8px"></div>'
        + _label("Focused")
        + focused
        + '<div style="height:8px"></div>'
        + _label("Selectbox")
        + _field(
            variant,
            '<div style="display:flex;justify-content:space-between"><span>Growth plan</span><span style="opacity:.6">▾</span></div>',
        )
    )


def _tag(label: str, variant: Variant) -> str:
    primary = variant.colors["primaryColor"]
    style = _style(
        background=primary,
        color=readable_text_color(primary),
        border_radius=variant.radius,
        padding="2px 8px",
        font_size="12px",
    )
    return f'<span style="{style}">{escape(label)} ✕</span>'


def _multiselect(variant: Variant) -> str:
    return _label("Multiselect") + _field(
        variant, _row([_tag(tag, variant) for tag in TAGS], gap="6px")
    )


def _slider(variant: Variant) -> str:
    primary = variant.colors["primaryColor"]
    track = _style(
        position="relative",
        height="4px",
        background=variant.border,
        border_radius="2px",
        margin="14px 6px",
    )
    fill = _style(
        position="absolute",
        left="0",
        width="62%",
        height="4px",
        background=primary,
        border_radius="2px",
    )
    thumb = _style(
        position="absolute",
        left="62%",
        top="-6px",
        width="16px",
        height="16px",
        margin_left="-8px",
        background=primary,
        border_radius="50%",
    )
    return (
        _label("Slider")
        + f'<div style="{track}"><div style="{fill}"></div><div style="{thumb}"></div></div>'
        + '<div style="font-size:11px;opacity:.7;display:flex;justify-content:space-between"><span>0</span><span style="color:'
        + primary
        + '">62</span><span>100</span></div>'
    )


def _check(checked: bool, variant: Variant, *, round_box: bool = False) -> str:
    primary = variant.colors["primaryColor"]
    box = _style(
        display="inline-block",
        width="16px",
        height="16px",
        box_sizing="border-box",
        border=f"2px solid {primary if checked else variant.border}",
        background=primary if checked and not round_box else "transparent",
        border_radius="50%" if round_box else "4px",
        vertical_align="middle",
        margin_right="8px",
        position="relative",
    )
    inner = (
        f'<span style="{_style(position="absolute", inset="2px", background=primary, border_radius="50%")}"></span>'
        if checked and round_box
        else ""
    )
    return f'<span style="{box}">{inner}</span>'


def _checks_and_radio(variant: Variant) -> str:
    checks = "".join(
        f'<div style="margin:4px 0">{_check(checked, variant)}{label}</div>'
        for label, checked in (("Enable alerts", True), ("Weekly digest", False))
    )
    radios = "".join(
        f'<div style="margin:4px 0">{_check(index == 1, variant, round_box=True)}{label}</div>'
        for index, label in enumerate(RADIO_OPTIONS)
    )
    return _row(
        [
            f'<div style="flex:1 1 130px">{_label("Checkbox")}{checks}</div>',
            f'<div style="flex:1 1 130px">{_label("Radio")}{radios}</div>',
        ],
        wrap=True,
    )


def _toggle(on: bool, label: str, variant: Variant) -> str:
    primary = variant.colors["primaryColor"]
    track = _style(
        display="inline-block",
        position="relative",
        width="34px",
        height="18px",
        background=primary if on else variant.border,
        border_radius="999px",
        vertical_align="middle",
        margin_right="8px",
    )
    thumb = _style(
        position="absolute",
        top="2px",
        left="18px" if on else "2px",
        width="14px",
        height="14px",
        background="#ffffff",
        border_radius="50%",
    )
    return f'<div style="margin:4px 0"><span style="{track}"><span style="{thumb}"></span></span>{escape(label)}</div>'


def _tabs(variant: Variant) -> str:
    primary = variant.colors["primaryColor"]
    bar = _style(
        display="flex", gap="18px", border_bottom=f"1px solid {variant.border}"
    )
    tabs = "".join(
        f'<div style="{_style(padding="6px 2px", font_size="13px", color=primary if index == 0 else variant.text, border_bottom=f"2px solid {primary}" if index == 0 else "2px solid transparent", margin_bottom="-1px", opacity="1" if index == 0 else ".7")}">{label}</div>'
        for index, label in enumerate(TAB_LABELS)
    )
    return f'<div style="{bar}">{tabs}</div>'


def _progress(variant: Variant) -> str:
    primary = variant.colors["primaryColor"]
    track = _style(
        height="8px",
        background=variant.border,
        border_radius="999px",
        overflow="hidden",
    )
    return (
        _label("Progress")
        + f'<div style="{track}"><div style="{_style(width="68%", height="8px", background=primary)}"></div></div>'
    )


def _metric(label: str, value: str, delta: str, color: str, variant: Variant) -> str:
    box = _style(
        flex="1 1 120px",
        background=variant.colors["secondaryBackgroundColor"],
        border=f"1px solid {variant.border}",
        border_radius=variant.radius,
        padding="8px 12px",
    )
    return (
        f'<div style="{box}"><div style="font-size:11px;opacity:.75">{label}</div>'
        f'<div style="font-size:22px;font-weight:600">{value}</div>'
        f'<div style="font-size:11px;color:{color}">{delta}</div></div>'
    )


def _metrics(variant: Variant) -> str:
    colors = variant.colors
    return _row(
        [
            _metric("Revenue", "$48.2k", "▲ 4.2%", colors["greenColor"], variant),
            _metric("Churn", "2.1%", "▼ 0.4%", colors["redColor"], variant),
            _metric("Users", "12,840", "▲ 1.1%", colors["greenColor"], variant),
        ]
    )


def _alerts(variant: Variant) -> str:
    def alert(label: str, key: str) -> str:
        color = variant.colors[key]
        text_key = key.replace("Color", "TextColor")
        text_color = variant.colors.get(text_key) or readable_text_on_tint(
            color, variant.background, dark=variant.mode == "dark"
        )
        style = _style(
            background=tinted_surface(variant.background, color),
            color=text_color,
            border_radius=variant.radius,
            padding="8px 12px",
            font_size="13px",
            margin_bottom="6px",
        )
        return f'<div style="{style}">{label}</div>'

    return "".join(
        (
            alert("Heads up: this is an informational message.", "blueColor"),
            alert("Success: your changes have been saved.", "greenColor"),
            alert("Warning: this action cannot be undone.", "orangeColor"),
            alert("Error: something went wrong while loading data.", "redColor"),
        )
    )


def _colored_text(variant: Variant) -> str:
    colors = variant.colors
    spans = " · ".join(
        f'<span style="color:{colors[key]};font-weight:600">{name}</span>'
        for name, key in (
            ("red", "redColor"),
            ("orange", "orangeColor"),
            ("yellow", "yellowColor"),
            ("green", "greenColor"),
            ("blue", "blueColor"),
            ("violet", "violetColor"),
            ("gray", "grayColor"),
        )
    )
    link = (
        f'<a style="color:{colors["linkColor"]};text-decoration:underline">A link</a>'
    )
    badges = "".join(
        f'<span style="{_style(background=mix(variant.background, colors[key], 0.18), color=colors[key], border_radius="999px", padding="1px 10px", font_size="12px", margin_right="6px")}">{name}</span>'
        for name, key in (
            ("badge", "primaryColor"),
            ("green", "greenColor"),
            ("blue", "blueColor"),
        )
    )
    return f'<div style="font-size:13px;margin-bottom:6px">{spans}</div><div style="font-size:13px">{link} · {badges}</div>'


def _dataframe(variant: Variant) -> str:
    header = variant.colors["secondaryBackgroundColor"]
    cell = _style(
        padding="6px 10px",
        border_bottom=f"1px solid {variant.border}",
        font_size="12px",
        text_align="left",
    )
    head = "".join(
        f'<th style="{cell};background:{header};opacity:.85">{name}</th>'
        for name in ("Product", "Revenue", "Change")
    )
    rows = "".join(
        "<tr>"
        + "".join(
            f'<td style="{cell};color:{variant.colors["greenColor"] if value.startswith("+") else variant.colors["redColor"] if value.startswith("-") else variant.text}">{value}</td>'
            for value in row
        )
        + "</tr>"
        for row in TABLE_ROWS
    )
    frame = _style(
        border=f"1px solid {variant.border}",
        border_radius=variant.radius,
        overflow="hidden",
    )
    return f'<div style="{frame}"><table style="width:100%;border-collapse:collapse"><tr>{head}</tr>{rows}</table></div>'


def widget_showcase_html(variant: Variant) -> str:
    """Return a themed gallery of common Streamlit widgets and elements."""
    root = _style(color=variant.text, font_family=variant.font_family, font_size="13px")
    left = (
        _section("Buttons", _buttons(variant), variant)
        + _section(
            "Inputs",
            _text_inputs(variant)
            + '<div style="height:8px"></div>'
            + _multiselect(variant),
            variant,
        )
        + _section(
            "Slider & progress",
            _slider(variant) + '<div style="height:10px"></div>' + _progress(variant),
            variant,
        )
    )
    right = (
        _section("Checkbox & radio", _checks_and_radio(variant), variant)
        + _section(
            "Toggles",
            _toggle(True, "Dark mode", variant)
            + _toggle(False, "Notifications", variant),
            variant,
        )
        + _section(
            "Tabs",
            _tabs(variant)
            + '<div style="padding-top:10px;opacity:.8">Tab content goes here.</div>',
            variant,
        )
        + _section("Text, links & badges", _colored_text(variant), variant)
    )
    columns = _row(
        [
            f'<div style="flex:1 1 260px;min-width:0">{left}</div>',
            f'<div style="flex:1 1 260px;min-width:0">{right}</div>',
        ],
        gap="14px",
    ).replace("align-items:center", "align-items:flex-start")
    return (
        f'<div style="{root}">{columns}'
        + _section("Metrics", _metrics(variant), variant)
        + _section("Alerts", _alerts(variant), variant)
        + _section("Dataframe", _dataframe(variant), variant)
        + "</div>"
    )
