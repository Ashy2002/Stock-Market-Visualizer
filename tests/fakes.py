from datetime import date, timedelta


def make_raw(start_price: float = 100.0, n: int = 120, start=date(2026, 1, 1), step_days: int = 1, drift: float = 0.5):
    """Build a fake Alpha Vantage series dict: {"YYYY-MM-DD": {"1. open": ...}}."""
    raw = {}
    for i in range(n):
        price = start_price + i * drift + (3 if i % 2 else -3)
        raw[(start + timedelta(days=i * step_days)).isoformat()] = {
            "1. open": str(price - 1),
            "2. high": str(price + 2),
            "3. low": str(price - 2),
            "4. close": str(price),
            "5. volume": str(1000 + i),
        }
    return raw


class FakeResponse:
    def __init__(self, payload, status=200):
        self.payload, self.status_code = payload, status

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests

            raise requests.HTTPError(f"HTTP {self.status_code}")

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, payload):
        self.payload, self.calls = payload, []

    def get(self, url, params=None, timeout=None):
        self.calls.append(params)
        return FakeResponse(self.payload)
