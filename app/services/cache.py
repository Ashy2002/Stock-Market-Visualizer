"""A tiny SQLite cache for API responses.

Alpha Vantage's free plan allows only a few requests per day, so we save each
response with a timestamp and reuse it until it's older than the TTL.
"""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Any


class ResponseCache:
    def __init__(self, path: str | Path, ttl_hours: float = 12):
        self.path = str(path)
        self.ttl_seconds = ttl_hours * 3600
        with self._connect() as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS responses (
                       key TEXT PRIMARY KEY,
                       fetched_at REAL NOT NULL,
                       payload TEXT NOT NULL
                   )"""
            )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def get(self, key: str) -> Any | None:
        with self._connect() as db:
            row = db.execute("SELECT fetched_at, payload FROM responses WHERE key = ?", (key,)).fetchone()
        if row is None or time.time() - row[0] > self.ttl_seconds:
            return None
        return json.loads(row[1])

    def set(self, key: str, value: Any) -> None:
        with self._connect() as db:
            # "upsert": insert, or replace the old row if this key already exists
            db.execute(
                "INSERT OR REPLACE INTO responses (key, fetched_at, payload) VALUES (?, ?, ?)",
                (key, time.time(), json.dumps(value)),
            )
