"""HTTPX REST client for the FastAPI air-quality monitoring backend.

Depends strictly on HTTP JSON contracts — never imports backend Python modules.
Never silently turns failed requests into empty lists or fabricated data.
Non-idempotent acknowledgement calls are NOT automatically retried.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import re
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


_UNSAFE_FILENAME_CHARS_RE = re.compile(r"[^A-Za-z0-9._-]+")
_CD_FILENAME_RE = re.compile(r'filename="?([^";]+)"?', re.IGNORECASE)


@dataclass(frozen=True)
class ReportDownload:
    """Validated report download payload returned by the backend REST API."""

    content: bytes
    filename: str
    media_type: str
    record_count: int | None
    time_field: str


def extract_safe_filename(content_disposition: str | None, fallback: str) -> str:
    """Extract a safe attachment filename from ``Content-Disposition`` or use ``fallback``."""
    if not content_disposition:
        return fallback
    match = _CD_FILENAME_RE.search(content_disposition)
    if not match:
        return fallback
    candidate = match.group(1).strip()
    if not candidate or "/" in candidate or "\\" in candidate or ".." in candidate or ":" in candidate:
        return fallback
    cleaned = _UNSAFE_FILENAME_CHARS_RE.sub("_", candidate).strip("._")
    return cleaned if cleaned else fallback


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

    def _download_report(
        self,
        path: str,
        *,
        fallback_filename: str,
        default_media_type: str,
        device_id: str | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
    ) -> ReportDownload:
        params: dict[str, str] = {}
        if device_id:
            params["device_id"] = device_id
        if start_time:
            params["start_time"] = start_time
        if end_time:
            params["end_time"] = end_time

        try:
            response = self._client.request("GET", path, params=params or None)
        except httpx.TimeoutException as exc:
            raise ApiTimeoutError(
                f"Report request to {path} timed out after {self._config.request_timeout_seconds}s."
            ) from exc
        except httpx.RequestError as exc:
            raise ApiConnectionError(
                f"Unable to reach backend API at {self._config.api_base_url}: {exc}"
            ) from exc

        if response.status_code >= 400:
            msg, err_payload = _extract_error_message(response)
            raise ApiHttpError(response.status_code, msg, payload=err_payload)

        filename = extract_safe_filename(
            response.headers.get("content-disposition"),
            fallback_filename,
        )
        raw_ct = response.headers.get("content-type") or default_media_type
        media_type = raw_ct.split(";", 1)[0].strip() or default_media_type
        raw_count = response.headers.get("x-report-record-count")
        record_count: int | None = None
        if raw_count is not None:
            try:
                record_count = int(raw_count)
            except ValueError:
                record_count = None
        time_field = response.headers.get("x-report-time-field") or "received_at"

        return ReportDownload(
            content=response.content,
            filename=filename,
            media_type=media_type,
            record_count=record_count,
            time_field=time_field,
        )

    def download_telemetry_csv(
        self,
        *,
        device_id: str | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
    ) -> ReportDownload:
        """Download persisted telemetry CSV from ``GET /api/v1/reports/telemetry.csv``."""
        return self._download_report(
            "/api/v1/reports/telemetry.csv",
            fallback_filename="air_quality_telemetry.csv",
            default_media_type="text/csv",
            device_id=device_id,
            start_time=start_time,
            end_time=end_time,
        )

    def download_summary_txt(
        self,
        *,
        device_id: str | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
    ) -> ReportDownload:
        """Download plain-text summary report from ``GET /api/v1/reports/summary.txt``."""
        return self._download_report(
            "/api/v1/reports/summary.txt",
            fallback_filename="air_quality_summary.txt",
            default_media_type="text/plain",
            device_id=device_id,
            start_time=start_time,
            end_time=end_time,
        )
