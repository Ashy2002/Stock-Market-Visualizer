"""Pure functions for analysis: no network or UI, so they're easy to test."""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from datetime import timedelta

from app.services.stock_service import PricePoint

# label -> (calendar days, data interval)
RANGES = {
    "1W": (7, "daily"),
    "1M": (30, "daily"),
    "3M": (91, "daily"),
    "1Y": (365, "weekly"),
    "5Y": (1826, "weekly"),
}


def filter_range(points: list[PricePoint], days: int) -> list[PricePoint]:
    """Keep points within `days` calendar days of the latest point."""
    if not points:
        return []
    cutoff = points[-1].day - timedelta(days=days)
    return [p for p in points if p.day >= cutoff]


def moving_average(values: list[float], window: int) -> list[float | None]:
    """Simple moving average. The first `window - 1` entries are None (not enough data yet)."""
    if window <= 0:
        raise ValueError("window must be positive")
    out: list[float | None] = []
    running = 0.0
    for i, v in enumerate(values):
        running += v
        if i >= window:
            running -= values[i - window]
        out.append(running / window if i >= window - 1 else None)
    return out


def percent_from_start(values: list[float]) -> list[float]:
    """Rebase a series to % change from its first value, so two stocks can share one chart."""
    if not values or values[0] == 0:
        return []
    return [(v / values[0] - 1) * 100 for v in values]


@dataclass(frozen=True)
class Stats:
    last_close: float
    change: float
    change_pct: float
    high: float
    low: float
    avg_volume: int
    volatility_pct: float | None  # annualized standard deviation of returns


def compute_stats(points: list[PricePoint], periods_per_year: int = 252) -> Stats:
    if not points:
        raise ValueError("No data in this range.")
    first, last = points[0].close, points[-1].close
    returns = [b.close / a.close - 1 for a, b in zip(points, points[1:], strict=False) if a.close]
    volatility = statistics.stdev(returns) * math.sqrt(periods_per_year) * 100 if len(returns) >= 2 else None
    return Stats(
        last_close=last,
        change=last - first,
        change_pct=(last / first - 1) * 100 if first else 0.0,
        high=max(p.high for p in points),
        low=min(p.low for p in points),
        avg_volume=round(statistics.fmean(p.volume for p in points)),
        volatility_pct=volatility,
    )
