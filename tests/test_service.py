import pytest

from app.services.cache import ResponseCache
from app.services.stock_service import StockAPIError, StockService, parse_series, validate_symbol
from tests.fakes import FakeSession, make_raw


def test_parse_series_sorted_and_typed():
    points = parse_series(dict(reversed(make_raw(n=5).items())))
    assert [p.day for p in points] == sorted(p.day for p in points)
    assert isinstance(points[0].close, float) and isinstance(points[0].volume, int)


@pytest.mark.parametrize("raw,expected", [(" aapl ", "AAPL"), ("brk.b", "BRK.B")])
def test_validate_symbol_ok(raw, expected):
    assert validate_symbol(raw) == expected


@pytest.mark.parametrize("bad", ["", "DROP TABLE", "AAPL&x=1", "TOOLONGSYMBOL"])
def test_validate_symbol_rejects(bad):
    with pytest.raises(StockAPIError):
        validate_symbol(bad)


def test_fetch_daily_uses_right_function():
    session = FakeSession({"Time Series (Daily)": make_raw(n=3)})
    points = StockService("key", session=session).fetch("ibm")
    assert len(points) == 3
    assert session.calls[0] == {"function": "TIME_SERIES_DAILY", "symbol": "IBM", "apikey": "key"}


def test_fetch_weekly():
    session = FakeSession({"Weekly Time Series": make_raw(n=3, step_days=7)})
    StockService("key", session=session).fetch("IBM", "weekly")
    assert session.calls[0]["function"] == "TIME_SERIES_WEEKLY"


@pytest.mark.parametrize(
    "payload,match",
    [
        ({"Error Message": "Invalid API call"}, "Unknown symbol"),
        ({"Note": "Thank you for using Alpha Vantage! rate limit"}, "rate limit"),
        ({"Information": "premium endpoint"}, "premium"),
        ({"something": "else"}, "Unexpected"),
    ],
)
def test_api_errors(payload, match):
    with pytest.raises(StockAPIError, match=match):
        StockService("key", session=FakeSession(payload)).fetch("IBM")


def test_cache_avoids_second_request(tmp_path):
    session = FakeSession({"Time Series (Daily)": make_raw(n=3)})
    service = StockService("key", cache=ResponseCache(tmp_path / "c.db"), session=session)
    first = service.fetch("IBM")
    second = service.fetch("IBM")
    assert first == second
    assert len(session.calls) == 1


def test_cache_expires(tmp_path):
    cache = ResponseCache(tmp_path / "c.db", ttl_hours=0)
    cache.set("k", {"a": 1})
    assert cache.get("k") is None
    assert ResponseCache(tmp_path / "d.db").get("missing") is None
