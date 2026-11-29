import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

CACHE_PATH = Path(os.getenv("CACHE_PATH", Path.home() / ".stock_visualizer_cache.db"))
CACHE_TTL_HOURS = float(os.getenv("CACHE_TTL_HOURS", "12"))


def get_api_key() -> str:
    """Read the key when it's needed, so the app can start and show a friendly message if it's missing."""
    key = os.getenv("ALPHA_VANTAGE_API_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "Missing ALPHA_VANTAGE_API_KEY. Get a free key at alphavantage.co and put it in a .env file."
        )
    return key
