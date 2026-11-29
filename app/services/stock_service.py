"""Alpha Vantage client.

Free-plan notes:
- TIME_SERIES_DAILY (compact) returns the latest ~100 trading days -> used for ranges up to 3 months.
- TIME_SERIES_WEEKLY returns the full history for free -> used for 1 year and 5 years.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

import requests

from app.services.cache import ResponseCache

BASE_URL = "https://www.alphavantage.co/query"
SERIES = {
    "daily": ("TIME_SERIES_DAILY", "Time Series (Daily)"),
    "weekly": ("TIME_SERIES_WEEKLY", "Weekly Time Series"),
}
SYMBOL_RE = re.compile(r"^[A-Z0-9.\-]{1,10}$")


class StockAPIError(Exception):
    pass


@dataclass(frozen=True)
class PricePoint:
    day: date
    open: float
    high: float
    low: float
    close: float
    volume: int


def validate_symbol(symbol: str) -> str:
    symbol = symbol.strip().upper()
    if not SYMBOL_RE.match(symbol):
        raise StockAPIError(f"'{symbol}' doesn't look like a stock symbol (e.g. AAPL, MSFT, BRK.B).")
    return symbol


def parse_series(raw: dict) -> list[PricePoint]:
    points = [
        PricePoint(
            day=date.fromisoformat(day),
            open=float(v["1. open"]),
            high=float(v["2. high"]),
            low=float(v["3. low"]),
            close=float(v["4. close"]),
            volume=int(float(v["5. volume"])),
        )
        for day, v in raw.items()
    ]
    return sorted(points, key=lambda p: p.day)


class StockService:
    def __init__(self, api_key: str, cache: ResponseCache | None = None, session: requests.Session | None = None):
        self.api_key = api_key
        self.cache = cache
        self.http = session or requests.Session()

    def fetch(self, symbol: str, interval: str = "daily") -> list[PricePoint]:
        symbol = validate_symbol(symbol)
        function, series_key = SERIES[interval]
        cache_key = f"{function}:{symbol}"

        raw = self.cache.get(cache_key) if self.cache else None
        if raw is None:
            raw = self._request(function, symbol, series_key)
            if self.cache:
                self.cache.set(cache_key, raw)
        return parse_series(raw)

    def _request(self, function: str, symbol: str, series_key: str) -> dict:
        try:
            response = self.http.get(
                BASE_URL, params={"function": function, "symbol": symbol, "apikey": self.api_key}, timeout=15
            )
            response.raise_for_status()
            data = response.json()
        except (requests.RequestException, ValueError) as e:
            raise StockAPIError(f"Network error talking to Alpha Vantage: {e}") from e

        if "Error Message" in data:
            raise StockAPIError(f"Unknown symbol '{symbol}'.")
        # Alpha Vantage reports rate limits / premium-only features in "Note" or "Information"
        for key in ("Note", "Information"):
            if key in data:
                raise StockAPIError(f"Alpha Vantage: {data[key]}")
        if series_key not in data:
            raise StockAPIError("Unexpected response from Alpha Vantage.")
        return data[series_key]
