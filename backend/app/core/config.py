"""Runtime configuration for the FastAPI backend.

Project Author: Akash Das
"""

from __future__ import annotations

from dataclasses import dataclass
import os

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    """Backend application settings loaded from environment variables."""

    app_name: str = "IoT Air Quality & Pollution Monitoring API"
    app_version: str = "0.1.0"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    telemetry_max_records: int = 1000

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

        return cls(
            app_name=os.getenv("APP_NAME", cls.app_name),
            app_version=os.getenv("APP_VERSION", cls.app_version),
            api_host=os.getenv("API_HOST", cls.api_host),
            api_port=port,
            telemetry_max_records=max_records,
        )
