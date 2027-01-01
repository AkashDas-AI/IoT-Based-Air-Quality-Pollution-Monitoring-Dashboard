"""Immutable configuration for the Streamlit dashboard HTTP client.

Independent of backend application modules.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import math
import os
from urllib.parse import urlparse


def _validate_base_url(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("DASHBOARD_API_BASE_URL must be a string.")
    cleaned = value.strip().rstrip("/")
    if not cleaned:
        raise ValueError("DASHBOARD_API_BASE_URL must not be empty.")
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError(
            f"DASHBOARD_API_BASE_URL must use http:// or https:// (got {cleaned!r})."
        )
    if not parsed.hostname:
        raise ValueError(
            f"DASHBOARD_API_BASE_URL must include a hostname (got {cleaned!r})."
        )
    return cleaned


def _validate_positive_float(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a positive finite number.")
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be a positive finite number (got {value!r}).")
    return float(value)


def _validate_positive_int(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer (got {value!r}).")
    return value


def _parse_float_env(name: str, raw: str) -> float:
    try:
        return float(raw.strip())
    except ValueError as exc:
        raise ValueError(f"Invalid float for {name}: {raw!r}") from exc


def _parse_int_env(name: str, raw: str) -> int:
    text = raw.strip()
    if text.lower() in {"true", "false"}:
        raise ValueError(f"{name} must be an integer, not a boolean ({raw!r}).")
    try:
        return int(text)
    except ValueError as exc:
        raise ValueError(f"Invalid integer for {name}: {raw!r}") from exc


@dataclass(frozen=True)
class DashboardConfig:
    """Validated, immutable runtime configuration for the dashboard."""

    api_base_url: str = "http://127.0.0.1:8000"
    request_timeout_seconds: float = 5.0
    refresh_interval_seconds: int = 5
    stale_after_seconds: int = 30

    def __post_init__(self) -> None:
        url = _validate_base_url(self.api_base_url)
        timeout = _validate_positive_float(
            "DASHBOARD_REQUEST_TIMEOUT_SECONDS", self.request_timeout_seconds
        )
        refresh = _validate_positive_int(
            "DASHBOARD_REFRESH_INTERVAL_SECONDS", self.refresh_interval_seconds
        )
        stale = _validate_positive_int(
            "DASHBOARD_STALE_AFTER_SECONDS", self.stale_after_seconds
        )
        object.__setattr__(self, "api_base_url", url)
        object.__setattr__(self, "request_timeout_seconds", timeout)
        object.__setattr__(self, "refresh_interval_seconds", refresh)
        object.__setattr__(self, "stale_after_seconds", stale)

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "DashboardConfig":
        """Build configuration from an environment mapping (defaults to ``os.environ``)."""
        source = os.environ if env is None else env
        return cls(
            api_base_url=source.get("DASHBOARD_API_BASE_URL", cls.api_base_url),
            request_timeout_seconds=_parse_float_env(
                "DASHBOARD_REQUEST_TIMEOUT_SECONDS",
                str(source.get("DASHBOARD_REQUEST_TIMEOUT_SECONDS", cls.request_timeout_seconds)),
            ),
            refresh_interval_seconds=_parse_int_env(
                "DASHBOARD_REFRESH_INTERVAL_SECONDS",
                str(source.get("DASHBOARD_REFRESH_INTERVAL_SECONDS", cls.refresh_interval_seconds)),
            ),
            stale_after_seconds=_parse_int_env(
                "DASHBOARD_STALE_AFTER_SECONDS",
                str(source.get("DASHBOARD_STALE_AFTER_SECONDS", cls.stale_after_seconds)),
            ),
        )
