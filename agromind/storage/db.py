"""Zero-Connectivity SQLite Advisory Log for AgroMind Local AI."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "agromind_history.db"


class OfflineAdvisoryStore:
    """Thread-safe local SQLite store recording farmer diagnoses, recommendations, and search routes."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path or DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS advisories (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        created_at TEXT NOT NULL,
                        endpoint TEXT NOT NULL,
                        summary TEXT NOT NULL,
                        request_json TEXT NOT NULL,
                        response_json TEXT NOT NULL
                    )
                    """
                )

    def record(self, endpoint: str, summary: str, req: dict[str, Any], resp: dict[str, Any]) -> None:
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        with closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    "INSERT INTO advisories (created_at, endpoint, summary, request_json, response_json) VALUES (?, ?, ?, ?, ?)",
                    (ts, endpoint, summary, json.dumps(req, ensure_ascii=False), json.dumps(resp, ensure_ascii=False)),
                )

    def recent(self, limit: int = 15) -> list[dict[str, Any]]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT id, created_at, endpoint, summary FROM advisories ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]
