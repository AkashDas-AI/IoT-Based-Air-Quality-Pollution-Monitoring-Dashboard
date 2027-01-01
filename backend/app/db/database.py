"""SQLite connection manager using Python standard-library ``sqlite3``.

Thread/concurrency strategy:
    - Each operation opens a short-lived, context-managed connection via
      ``connect()`` or ``transaction()`` so unrelated threads never share a
      single mutable ``sqlite3.Connection`` object.
    - File-backed databases enable WAL mode, ``synchronous=NORMAL``,
      ``busy_timeout``, and ``foreign_keys=ON`` on every connection.
    - ``:memory:`` databases keep a single internal anchor connection only
      during the manager's lifetime so repeated calls share the schema safely
      within tests; ``close()`` releases it cleanly.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import sqlite3
import threading

from ..core.config import resolve_database_path


@dataclass(frozen=True)
class DatabaseConfig:
    """Validated configuration for ``DatabaseManager``."""

    database_path: str | Path = "data/runtime/air_quality.db"
    busy_timeout_ms: int = 5000
    wal_enabled: bool = True
    foreign_keys: bool = True

    def __post_init__(self) -> None:
        if not str(self.database_path).strip():
            raise ValueError("database_path must not be empty.")
        if (
            isinstance(self.busy_timeout_ms, bool)
            or not isinstance(self.busy_timeout_ms, int)
            or self.busy_timeout_ms <= 0
        ):
            raise ValueError("busy_timeout_ms must be a positive integer.")
        if not isinstance(self.wal_enabled, bool):
            raise ValueError("wal_enabled must be a boolean.")
        if not isinstance(self.foreign_keys, bool):
            raise ValueError("foreign_keys must be a boolean.")

    @property
    def is_memory(self) -> bool:
        return str(self.database_path).strip() == ":memory:"

    @property
    def resolved_path(self) -> str | Path:
        return resolve_database_path(self.database_path)


class DatabaseManager:
    """Manages SQLite connections, PRAGMAs, and transactions cleanly."""

    def __init__(self, config: DatabaseConfig | None = None) -> None:
        self.config = config if config is not None else DatabaseConfig()
        self._lock = threading.RLock()
        self._memory_conn: sqlite3.Connection | None = None
        self._closed = False

    def _apply_pragmas(self, conn: sqlite3.Connection) -> None:
        if self.config.foreign_keys:
            conn.execute("PRAGMA foreign_keys = ON;")
        else:
            conn.execute("PRAGMA foreign_keys = OFF;")
        conn.execute(f"PRAGMA busy_timeout = {self.config.busy_timeout_ms};")
        if self.config.wal_enabled and not self.config.is_memory:
            conn.execute("PRAGMA journal_mode = WAL;")
            conn.execute("PRAGMA synchronous = NORMAL;")

    def _open_raw_connection(self) -> sqlite3.Connection:
        timeout_sec = max(1.0, self.config.busy_timeout_ms / 1000.0)
        if self.config.is_memory:
            conn = sqlite3.connect(":memory:", timeout=timeout_sec, check_same_thread=False)
        else:
            target = Path(self.config.resolved_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(str(target), timeout=timeout_sec)
        conn.row_factory = sqlite3.Row
        self._apply_pragmas(conn)
        return conn

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Yield an initialized SQLite connection and close it on exit."""
        if self._closed:
            raise RuntimeError("DatabaseManager is closed.")
        if self.config.is_memory:
            with self._lock:
                if self._memory_conn is None:
                    self._memory_conn = self._open_raw_connection()
                yield self._memory_conn
            return

        conn = self._open_raw_connection()
        try:
            yield conn
        finally:
            conn.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Yield a connection inside an explicit atomic write transaction."""
        with self._lock, self.connect() as conn:
            try:
                conn.execute("BEGIN;")
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise

    def close(self) -> None:
        """Close any managed anchor connection and mark the manager closed."""
        with self._lock:
            self._closed = True
            if self._memory_conn is not None:
                self._memory_conn.close()
                self._memory_conn = None
