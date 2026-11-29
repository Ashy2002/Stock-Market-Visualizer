# Stock Market Visualizer

![CI](https://github.com/Ashy2002/Stock-Market-Visualizer/actions/workflows/ci.yml/badge.svg)

A cross-platform desktop app built with **Python** and **Flet** that charts historical stock prices from the **Alpha Vantage** REST API. It shows moving averages and key statistics, and can compare two stocks side by side.

## Features
- **Price chart** for 1W / 1M / 3M / 1Y / 5Y ranges. Short ranges use daily data and long ranges use weekly data, so every range works on the free API tier.
- **Moving averages**: toggle SMA 20 and SMA 50 overlays.
- **Stats panel**: last close, change ($ and %), high, low, average volume and annualized volatility.
- **Compare two stocks**: both are rebased to % change so they share one axis.
- **SQLite response cache** (12h by default) to stay within the free plan's daily request limit.
- Input validation and clear messages for unknown symbols, rate limits, network errors and a missing API key.
- **pytest** suite with a faked API (no key or network needed), **Ruff**, and **GitHub Actions** CI.

## Tech stack
Python 3.13 · Flet 1.x + flet-charts · Alpha Vantage REST API · requests · SQLite · pytest · Ruff · GitHub Actions

## Setup

```bash
git clone https://github.com/Ashy2002/Stock-Market-Visualizer.git
cd Stock-Market-Visualizer
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env               # add your free key from alphavantage.co
python -m app.main
```

To run it in the browser instead: `flet run --web app/main.py`.

## Tests
```bash
pytest -q
ruff check . && ruff format --check .
```

## Architecture
```
app/
  main.py                  # Flet UI: inputs, stat cards, chart building
  analysis.py              # pure functions: range filter, SMA, % rebasing, stats
  config.py                # .env settings (API key read lazily)
  services/
    stock_service.py       # Alpha Vantage client, parsing into PricePoint objects, error handling
    cache.py               # SQLite cache with time-to-live
tests/                     # fakes for the HTTP layer + unit tests
```
The UI, data access and analysis live in separate layers. Because the analysis is pure functions and the HTTP session is injected, the whole thing can be tested without a network connection.
