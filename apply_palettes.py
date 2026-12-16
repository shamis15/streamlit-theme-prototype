"""Write the generated categorical palettes into cherry.toml and crimson.toml.

    uv run python work-tmp/themes/apply_palettes.py
"""

from __future__ import annotations

import re
from pathlib import Path

from chart_palettes import (
    SLOT_NAMES,
    SLOT_NAMES_DARK,
    build_diverging,
    build_palette,
    build_sequential,
)

THEMES = {
    "cherry": {"light": "#d83a4c", "dark": "#dd5665"},
    "crimson": {"light": "#dc143c", "dark": "#e13557"},
}
HERE = Path(__file__).parent
SHARED_BLOCK = re.compile(r"chartCategoricalColors = \[.*?\]\n", re.DOTALL)


def _list_block(key: str, colors: tuple[str, ...]) -> str:
    items = "\n".join(f'    "{color}",' for color in colors)
    return f"{key} = [\n{items}\n]\n"


def _replace_block(text: str, key: str, colors: tuple[str, ...]) -> str:
    pattern = re.compile(rf"{key} = \[.*?\]\n", re.DOTALL)
    return pattern.sub(_list_block(key, colors), text, count=1)


def _block(mode: str, colors: tuple[str, ...]) -> str:
    names = SLOT_NAMES if mode == "light" else SLOT_NAMES_DARK
    lines = (f'    "{color}", # {name.lower()}' for color, name in zip(colors, names))
    return "chartCategoricalColors = [\n" + "\n".join(lines) + "\n]\n"


def apply(slug: str) -> None:
    path = HERE / f"{slug}.toml"
    text = SHARED_BLOCK.sub("", path.read_text())
    for mode, red in THEMES[slug].items():
        header = f"[theme.{mode}]\n"
        colors = build_palette(mode, red)  # type: ignore[arg-type]
        start = text.index(header) + len(header)
        text = text[:start] + _block(mode, colors) + text[start:]
        # Replace only the first ramp after this mode header.
        head, tail = text[:start], text[start:]
        tail = _replace_block(tail, "chartSequentialColors", build_sequential(mode))  # type: ignore[arg-type]
        tail = _replace_block(tail, "chartDivergingColors", build_diverging(mode, red))  # type: ignore[arg-type]
        text = head + tail
    path.write_text(text)


if __name__ == "__main__":
    for slug in THEMES:
        apply(slug)
        print("updated", slug)
