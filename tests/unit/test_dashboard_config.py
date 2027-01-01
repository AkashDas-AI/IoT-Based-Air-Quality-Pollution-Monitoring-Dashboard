"""Unit tests for dashboard configuration validation (Phase 7 - Task 3).

Project Author: Akash Das
"""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from dashboard.config import DashboardConfig


def test_default_and_env_config_loading() -> None:
    cfg = DashboardConfig()
    assert cfg.api_base_url == "http://127.0.0.1:8000"
    assert cfg.request_timeout_seconds == 5.0
    assert cfg.refresh_interval_seconds == 5
    assert cfg.stale_after_seconds == 30

    env_cfg = DashboardConfig.from_env(
        {
            "DASHBOARD_API_BASE_URL": " https://api.example.local:8443/ ",
            "DASHBOARD_REQUEST_TIMEOUT_SECONDS": "10.5",
            "DASHBOARD_REFRESH_INTERVAL_SECONDS": "15",
            "DASHBOARD_STALE_AFTER_SECONDS": "60",
        }
    )
    assert env_cfg.api_base_url == "https://api.example.local:8443"
    assert env_cfg.request_timeout_seconds == 10.5
    assert env_cfg.refresh_interval_seconds == 15
    assert env_cfg.stale_after_seconds == 60

    with pytest.raises(FrozenInstanceError):
        env_cfg.refresh_interval_seconds = 99  # type: ignore[misc]


@pytest.mark.parametrize(
    "bad_url",
    ["", "   ", "ftp://example.com", "http://", "localhost:8000", "not-a-url"],
)
def test_invalid_urls_rejected(bad_url: str) -> None:
    with pytest.raises(ValueError):
        DashboardConfig(api_base_url=bad_url)


def test_invalid_numeric_and_boolean_values_rejected() -> None:
    for bad_timeout in (0, -1, float("nan"), float("inf"), True, False, "5"):
        with pytest.raises(ValueError):
            DashboardConfig(request_timeout_seconds=bad_timeout)  # type: ignore[arg-type]

    for bad_int in (0, -5, True, False, 2.5, "5"):
        with pytest.raises(ValueError):
            DashboardConfig(refresh_interval_seconds=bad_int)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            DashboardConfig(stale_after_seconds=bad_int)  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        DashboardConfig.from_env({"DASHBOARD_REFRESH_INTERVAL_SECONDS": "true"})
    with pytest.raises(ValueError):
        DashboardConfig.from_env({"DASHBOARD_STALE_AFTER_SECONDS": "false"})
    with pytest.raises(ValueError):
        DashboardConfig.from_env({"DASHBOARD_REQUEST_TIMEOUT_SECONDS": "abc"})
