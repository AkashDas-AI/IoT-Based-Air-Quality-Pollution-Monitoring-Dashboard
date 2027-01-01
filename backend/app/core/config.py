"""Runtime configuration for the FastAPI backend.

Project Author: Akash Das
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

REPO_ROOT = Path(__file__).resolve().parents[3]


def _parse_bool_env(name: str, raw: str) -> bool:
    text = raw.strip().lower()
    if text in {"true", "1", "yes"}:
        return True
    if text in {"false", "0", "no"}:
        return False
    raise ValueError(f"Invalid boolean for {name}: {raw!r}")


def resolve_database_path(db_path: str | Path) -> str | Path:
    """Resolve relative SQLite paths consistently from the repository root."""
    if str(db_path).strip() == ":memory:":
        return ":memory:"
    path = Path(db_path)
    if path.is_absolute():
        return path
    return (REPO_ROOT / path).resolve()


@dataclass(frozen=True)
class Settings:
    """Backend application settings loaded from environment variables."""

    app_name: str = "IoT Air Quality & Pollution Monitoring API"
    app_version: str = "0.1.0"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    telemetry_max_records: int = 1000
    database_path: str = "data/runtime/air_quality.db"
    database_busy_timeout_ms: int = 5000
    database_wal_enabled: bool = True
    database_foreign_keys: bool = True
    max_report_rows: int = 50_000

    @classmethod
    def from_env(cls) -> "Settings":
        port_raw = os.getenv("API_PORT", "8000")
        try:
            port = int(port_raw)
        except ValueError as exc:
            raise ValueError(f"Invalid API_PORT value: {port_raw!r}") from exc

        max_rec_raw = os.getenv("TELEMETRY_MAX_RECORDS", "1000")
        try:
            max_records = int(max_rec_raw)
        except ValueError as exc:
            raise ValueError(f"Invalid TELEMETRY_MAX_RECORDS value: {max_rec_raw!r}") from exc
        if max_records <= 0:
            raise ValueError("TELEMETRY_MAX_RECORDS must be a positive integer.")

        busy_raw = os.getenv("DATABASE_BUSY_TIMEOUT_MS", "5000")
        try:
            busy_timeout_ms = int(busy_raw)
        except ValueError as exc:
            raise ValueError(f"Invalid DATABASE_BUSY_TIMEOUT_MS value: {busy_raw!r}") from exc
        if busy_timeout_ms <= 0:
            raise ValueError("DATABASE_BUSY_TIMEOUT_MS must be a positive integer.")

        db_path = os.getenv("DATABASE_PATH", cls.database_path).strip()
        if not db_path:
            raise ValueError("DATABASE_PATH must not be empty.")

        max_report_raw = os.getenv("MAX_REPORT_ROWS", str(cls.max_report_rows))
        try:
            max_report_rows = int(max_report_raw)
        except ValueError as exc:
            raise ValueError(f"Invalid MAX_REPORT_ROWS value: {max_report_raw!r}") from exc
        if max_report_rows <= 0:
            raise ValueError("MAX_REPORT_ROWS must be a positive integer.")

        return cls(
            app_name=os.getenv("APP_NAME", cls.app_name),
            app_version=os.getenv("APP_VERSION", cls.app_version),
            api_host=os.getenv("API_HOST", cls.api_host),
            api_port=port,
            telemetry_max_records=max_records,
            database_path=db_path,
            database_busy_timeout_ms=busy_timeout_ms,
            database_wal_enabled=_parse_bool_env(
                "DATABASE_WAL_ENABLED", os.getenv("DATABASE_WAL_ENABLED", "true")
            ),
            database_foreign_keys=_parse_bool_env(
                "DATABASE_FOREIGN_KEYS", os.getenv("DATABASE_FOREIGN_KEYS", "true")
            ),
            max_report_rows=max_report_rows,
        )
