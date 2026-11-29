import math

import pytest

from app.analysis import compute_stats, filter_range, moving_average, percent_from_start
from app.services.stock_service import parse_series
from tests.fakes import make_raw


def test_moving_average():
    assert moving_average([1, 2, 3, 4, 5], 3) == [None, None, 2.0, 3.0, 4.0]
    assert moving_average([5], 1) == [5.0]
    with pytest.raises(ValueError):
        moving_average([1], 0)


def test_filter_range_relative_to_latest_point():
    points = parse_series(make_raw(n=100))
    recent = filter_range(points, 7)
    assert len(recent) == 8  # today plus the 7 days before
    assert recent[-1] == points[-1]
    assert filter_range([], 7) == []


def test_percent_from_start():
    assert percent_from_start([50, 75, 25]) == [0.0, 50.0, -50.0]
    assert percent_from_start([]) == []


def test_compute_stats():
    points = parse_series(make_raw(start_price=100, n=10, drift=1))
    s = compute_stats(points)
    assert s.last_close == points[-1].close
    assert s.change == pytest.approx(points[-1].close - points[0].close)
    assert s.high == max(p.high for p in points)
    assert s.low == min(p.low for p in points)
    assert s.volatility_pct is not None and s.volatility_pct > 0 and math.isfinite(s.volatility_pct)


def test_compute_stats_edge_cases():
    one = parse_series(make_raw(n=1))
    assert compute_stats(one).volatility_pct is None
    with pytest.raises(ValueError):
        compute_stats([])
