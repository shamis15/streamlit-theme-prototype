"""Deterministic fake data shared by the comparison and live-preview pages."""

from __future__ import annotations

import numpy as np
import pandas as pd

SEED = 42
REGIONS = ("North", "South", "East", "West", "Online")
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
HOURS = tuple(f"{hour:02d}h" for hour in range(8, 20, 2))


def _rng() -> np.random.Generator:
    return np.random.default_rng(SEED)


def revenue_wide(months: int = 24) -> pd.DataFrame:
    """Monthly revenue per region as a wide frame (one column per region)."""
    rng = _rng()
    steps = rng.normal(loc=1.0, scale=4.0, size=(months, len(REGIONS)))
    base = np.linspace(40, 70, len(REGIONS))
    values = base + np.cumsum(steps, axis=0)
    index = pd.date_range("2024-01-01", periods=months, freq="MS")
    return pd.DataFrame(values.round(1), index=index, columns=list(REGIONS))


def revenue_long(months: int = 24) -> pd.DataFrame:
    wide = revenue_wide(months)
    wide.index.name = "month"
    return wide.reset_index().melt("month", var_name="region", value_name="revenue")


def quarterly_long() -> pd.DataFrame:
    rng = _rng()
    quarters = [f"Q{q} {year}" for year in (2024, 2025) for q in range(1, 5)]
    values = rng.integers(20, 90, size=(len(quarters), len(REGIONS)))
    frame = pd.DataFrame(values, index=quarters, columns=list(REGIONS))
    frame.index.name = "quarter"
    return frame.reset_index().melt("quarter", var_name="region", value_name="orders")


def scatter_groups(per_group: int = 40) -> pd.DataFrame:
    rng = _rng()
    centers = {"Starter": (2, 3), "Growth": (5, 6), "Enterprise": (8, 4)}
    frames = []
    for name, (cx, cy) in centers.items():
        points = rng.normal(loc=(cx, cy), scale=1.0, size=(per_group, 2))
        frames.append(
            pd.DataFrame(
                {
                    "spend": points[:, 0],
                    "usage": points[:, 1],
                    "size": rng.integers(20, 200, size=per_group),
                    "plan": name,
                }
            )
        )
    return pd.concat(frames, ignore_index=True)


def heatmap_sequential() -> pd.DataFrame:
    """Traffic intensity (0-100) per weekday and hour."""
    rng = _rng()
    days, hours = np.meshgrid(np.arange(len(WEEKDAYS)), np.arange(len(HOURS)))
    surface = 50 + 35 * np.sin(days / 2.0) * np.cos(hours / 1.5)
    values = np.clip(surface + rng.normal(0, 6, surface.shape), 0, 100)
    return _grid_frame(values.T, "traffic")


def heatmap_diverging() -> pd.DataFrame:
    """Change versus target (-1 to 1) per weekday and hour."""
    rng = _rng()
    days, hours = np.meshgrid(np.arange(len(WEEKDAYS)), np.arange(len(HOURS)))
    surface = np.sin((days - 3) / 1.6) * np.cos((hours - 2.5) / 1.4)
    values = np.clip(surface + rng.normal(0, 0.12, surface.shape), -1, 1)
    return _grid_frame(values.T, "delta")


def _grid_frame(values: np.ndarray, name: str) -> pd.DataFrame:
    rows = [
        {"weekday": day, "hour": hour, name: round(float(values[i, j]), 3)}
        for i, day in enumerate(WEEKDAYS)
        for j, hour in enumerate(HOURS)
    ]
    return pd.DataFrame(rows)


def channel_share() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "channel": ["Search", "Social", "Email", "Direct", "Referral"],
            "share": [34, 22, 18, 15, 11],
        }
    )


def customers_table(rows: int = 25) -> pd.DataFrame:
    rng = _rng()
    return pd.DataFrame(
        {
            "customer": [f"Customer {i:03d}" for i in range(1, rows + 1)],
            "region": rng.choice(REGIONS, size=rows),
            "plan": rng.choice(["Starter", "Growth", "Enterprise"], size=rows),
            "mrr": rng.integers(50, 5000, size=rows),
            "health": rng.uniform(0.2, 1.0, size=rows).round(2),
            "active": rng.choice([True, False], size=rows, p=[0.8, 0.2]),
        }
    )
