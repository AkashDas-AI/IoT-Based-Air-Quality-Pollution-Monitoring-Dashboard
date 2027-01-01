"""HTTPX REST client for the FastAPI air-quality monitoring backend.

Depends strictly on HTTP JSON contracts — never imports backend Python modules.
Never silently turns failed requests into empty lists or fabricated data.
Non-idempotent acknowledgement calls are NOT automatically retried.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import httpx

from ..config import DashboardConfig


class DashboardApiError(Exception):
    """Base exception for dashboard backend API failures."""


class ApiConnectionError(DashboardApiError):
    """Raised when the FastAPI backend cannot be reached."""


class ApiTimeoutError(DashboardApiError):
    """Raised when a backend HTTP request exceeds the configured timeout."""


class ApiHttpError(DashboardApiError):
    """Raised for unexpected HTTP 4xx/5xx responses."""

    def __init__(
        self,
        status_code: int,
        message: str,
        payload: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload


class ApiInvalidJsonError(DashboardApiError):
    """Raised when the backend returns invalid or non-object JSON."""


class ApiSchemaError(DashboardApiError):
    """Raised when a backend response is missing required contract keys."""


def _require_keys(data: Mapping[str, Any], keys: tuple[str, ...], endpoint: str) -> None:
    missing = [k for k in keys if k not in data]
    if missing:
        raise ApiSchemaError(
            f"Unexpected response schema from {endpoint}: missing {', '.join(missing)}."
        )


def _extract_error_message(response: httpx.Response) -> tuple[str, dict[str, Any] | None]:
    try:
        body = response.json()
    except ValueError:
        return f"HTTP {response.status_code} from backend API.", None
    if isinstance(body, dict):
        msg = body.get("message") or body.get("detail") or f"HTTP {response.status_code} error."
        return str(msg), body
    return f"HTTP {response.status_code} from backend API.", None


class DashboardApiClient:
    """Reusable synchronous HTTPX client for the FastAPI ``v1`` REST endpoints."""

    def __init__(
        self,
        config: DashboardConfig | None = None,
        client: httpx.Client | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._config = config if config is not None else DashboardConfig()
        self._owns_client = client is None
        if client is not None:
            self._client = client
        else:
            self._client = httpx.Client(
                base_url=self._config.api_base_url,
                timeout=self._config.request_timeout_seconds,
                transport=transport,
            )

    @property
    def config(self) -> DashboardConfig:
        return self._config

    def close(self) -> None:
        """Close the owned HTTPX client (no-op for caller-injected clients)."""
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "DashboardApiClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _request_json(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        allowed_error_statuses: frozenset[int] = frozenset(),
    ) -> tuple[int, dict[str, Any]]:
        try:
            response = self._client.request(method, path, params=params)
        except httpx.TimeoutException as exc:
            raise ApiTimeoutError(
                f"Request to {path} timed out after {self._config.request_timeout_seconds}s."
            ) from exc
        except httpx.RequestError as exc:
            raise ApiConnectionError(
                f"Unable to reach backend API at {self._config.api_base_url}: {exc}"
            ) from exc

        if response.status_code >= 400 and response.status_code not in allowed_error_statuses:
            msg, err_payload = _extract_error_message(response)
            raise ApiHttpError(response.status_code, msg, payload=err_payload)

        try:
            data = response.json()
        except ValueError as exc:
            raise ApiInvalidJsonError(
                f"Backend returned invalid JSON for {method} {path}."
            ) from exc

        if not isinstance(data, dict):
            raise ApiInvalidJsonError(
                f"Backend returned non-object JSON for {method} {path}."
            )
        return response.status_code, data

    def get_health(self) -> dict[str, Any]:
        """Call ``GET /api/v1/health``."""
        _, data = self._request_json("GET", "/api/v1/health")
        _require_keys(data, ("status", "service", "version", "persistence_implemented", "database_status", "timestamp"), "/api/v1/health")
        return data

    def get_latest_reading(self, device_id: str | None = None) -> dict[str, Any]:
        """Call ``GET /api/v1/readings/latest``."""
        params = {"device_id": device_id} if device_id else None
        _, data = self._request_json("GET", "/api/v1/readings/latest", params=params)
        _require_keys(data, ("found", "storage_mode", "data"), "/api/v1/readings/latest")
        return data

    def get_recent_readings(
        self,
        limit: int = 50,
        device_id: str | None = None,
    ) -> dict[str, Any]:
        """Call ``GET /api/v1/readings/recent``."""
        params: dict[str, Any] = {"limit": limit}
        if device_id:
            params["device_id"] = device_id
        _, data = self._request_json("GET", "/api/v1/readings/recent", params=params)
        _require_keys(
            data,
            ("items", "count", "limit", "storage_mode", "ordering"),
            "/api/v1/readings/recent",
        )
        return data

    def get_active_alerts(self, device_id: str | None = None) -> dict[str, Any]:
        """Call ``GET /api/v1/alerts``."""
        params = {"device_id": device_id} if device_id else None
        _, data = self._request_json("GET", "/api/v1/alerts", params=params)
        _require_keys(data, ("alerts", "count", "storage_mode"), "/api/v1/alerts")
        return data

    def get_alert_history(self, device_id: str | None = None) -> dict[str, Any]:
        """Call ``GET /api/v1/alerts/history``."""
        params = {"device_id": device_id} if device_id else None
        _, data = self._request_json("GET", "/api/v1/alerts/history", params=params)
        _require_keys(
            data,
            ("alerts", "count", "ordering", "max_history_entries", "storage_mode"),
            "/api/v1/alerts/history",
        )
        return data

    def acknowledge_alert(self, alert_id: str) -> dict[str, Any]:
        """Call ``POST /api/v1/alerts/{alert_id}/acknowledge`` exactly once (no retries)."""
        if not isinstance(alert_id, str) or not alert_id.strip():
            raise ValueError("alert_id must be a non-empty string.")
        status_code, data = self._request_json(
            "POST",
            f"/api/v1/alerts/{alert_id}/acknowledge",
            allowed_error_statuses=frozenset({400, 404, 409}),
        )
        _require_keys(
            data,
            ("status", "alert", "message", "processed_at"),
            f"/api/v1/alerts/{alert_id}/acknowledge",
        )
        return {"http_status": status_code, **data}
