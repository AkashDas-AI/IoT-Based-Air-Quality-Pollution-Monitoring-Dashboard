"""HTTPX telemetry transport for sending validated records to FastAPI.

Independent of sensor generation and scheduling. Uses a bounded retry policy
only for transient network errors, timeouts, and HTTP 5xx responses (never
retries HTTP 4xx validation errors).

Duplicate-delivery note:
    If a server accepts a request but the response times out or drops, a
    bounded retry may deliver the same record more than once. Deduplication
    strategy belongs to Phase 8 (SQLite schema design).

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
import math
import time
from typing import Any
from urllib.parse import urlparse, urlunparse

import httpx

DEFAULT_API_BASE_URL = "http://127.0.0.1:8000"
DEFAULT_INGEST_PATH = "/api/v1/readings"
DEFAULT_HTTP_TIMEOUT_SECONDS = 5.0
DEFAULT_MAX_RETRIES = 2
MAX_ALLOWED_RETRIES = 5


def normalize_ingestion_url(url: str) -> str:
    """Normalize a base URL or full ingestion endpoint URL to ``.../api/v1/readings``.

    - ``http://127.0.0.1:8000`` -> ``http://127.0.0.1:8000/api/v1/readings``
    - ``http://127.0.0.1:8000/`` -> ``http://127.0.0.1:8000/api/v1/readings``
    - ``http://127.0.0.1:8000/api/v1/readings`` -> unchanged (never duplicated)
    - ``http://127.0.0.1:8000/api/v1/readings/`` -> trailing slash stripped
    """
    if not isinstance(url, str) or not url.strip():
        raise ValueError("endpoint_url must be a non-empty string.")
    cleaned = url.strip()
    if not cleaned.startswith(("http://", "https://")):
        raise ValueError("endpoint_url must start with http:// or https://.")
    parsed = urlparse(cleaned)
    if not parsed.hostname:
        raise ValueError(f"endpoint_url must include a valid hostname (got {cleaned!r}).")

    path = parsed.path.rstrip("/")
    if not path:
        normalized_path = DEFAULT_INGEST_PATH
    elif path.endswith(DEFAULT_INGEST_PATH):
        normalized_path = path
    else:
        normalized_path = path

    return urlunparse(parsed._replace(path=normalized_path, params="", query="", fragment=""))


@dataclass(frozen=True)
class TransportConfig:
    """Configuration for HTTPX telemetry delivery."""

    endpoint_url: str = f"{DEFAULT_API_BASE_URL}{DEFAULT_INGEST_PATH}"
    timeout_seconds: float = DEFAULT_HTTP_TIMEOUT_SECONDS
    max_retries: int = DEFAULT_MAX_RETRIES
    retry_backoff_seconds: float = 0.25

    def __post_init__(self) -> None:
        normalized_url = normalize_ingestion_url(self.endpoint_url)
        object.__setattr__(self, "endpoint_url", normalized_url)
        if (
            isinstance(self.timeout_seconds, bool)
            or not isinstance(self.timeout_seconds, (int, float))
            or not math.isfinite(self.timeout_seconds)
            or self.timeout_seconds <= 0.0
        ):
            raise ValueError("timeout_seconds must be a finite number greater than 0.")
        if (
            isinstance(self.max_retries, bool)
            or not isinstance(self.max_retries, int)
            or not (0 <= self.max_retries <= MAX_ALLOWED_RETRIES)
        ):
            raise ValueError(f"max_retries must be an integer between 0 and {MAX_ALLOWED_RETRIES}.")
        if (
            isinstance(self.retry_backoff_seconds, bool)
            or not isinstance(self.retry_backoff_seconds, (int, float))
            or not math.isfinite(self.retry_backoff_seconds)
            or self.retry_backoff_seconds < 0.0
        ):
            raise ValueError("retry_backoff_seconds must be a finite number >= 0.")


@dataclass(frozen=True)
class DeliveryResult:
    """Structured outcome of attempting to POST one telemetry record."""

    ok: bool
    status_code: int | None
    attempts: int
    error_type: str | None = None  # None | "http_4xx" | "http_5xx" | "timeout" | "connection_error" | "invalid_response"
    error_message: str | None = None
    response_data: dict[str, Any] | None = None


class HttpTelemetryTransport:
    """Synchronous HTTPX client delivering JSON telemetry records with bounded retries."""

    def __init__(
        self,
        config: TransportConfig | None = None,
        client: httpx.Client | None = None,
        transport: httpx.BaseTransport | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.config = config or TransportConfig()
        self._sleep = sleep_fn
        self._owns_client = client is None
        self._client = client or httpx.Client(
            timeout=self.config.timeout_seconds,
            transport=transport,
        )

    def send(self, record: Mapping[str, Any]) -> DeliveryResult:
        """POST a single telemetry record dictionary with bounded retries."""
        max_attempts = 1 + self.config.max_retries
        last_error: DeliveryResult | None = None

        for attempt in range(1, max_attempts + 1):
            try:
                response = self._client.post(
                    self.config.endpoint_url,
                    json=dict(record),
                    timeout=self.config.timeout_seconds,
                )
            except httpx.TimeoutException as exc:
                last_error = DeliveryResult(
                    ok=False,
                    status_code=None,
                    attempts=attempt,
                    error_type="timeout",
                    error_message=str(exc),
                )
                if attempt < max_attempts and self.config.retry_backoff_seconds > 0:
                    self._sleep(self.config.retry_backoff_seconds * attempt)
                continue
            except httpx.HTTPError as exc:
                last_error = DeliveryResult(
                    ok=False,
                    status_code=None,
                    attempts=attempt,
                    error_type="connection_error",
                    error_message=str(exc),
                )
                if attempt < max_attempts and self.config.retry_backoff_seconds > 0:
                    self._sleep(self.config.retry_backoff_seconds * attempt)
                continue

            if 200 <= response.status_code < 300:
                try:
                    body = response.json()
                except ValueError as exc:
                    return DeliveryResult(
                        ok=False,
                        status_code=response.status_code,
                        attempts=attempt,
                        error_type="invalid_response",
                        error_message=f"Server returned non-JSON body: {exc}",
                    )
                if not isinstance(body, dict):
                    return DeliveryResult(
                        ok=False,
                        status_code=response.status_code,
                        attempts=attempt,
                        error_type="invalid_response",
                        error_message="Expected JSON object response from ingestion endpoint.",
                    )
                return DeliveryResult(
                    ok=True,
                    status_code=response.status_code,
                    attempts=attempt,
                    response_data=body,
                )

            if 400 <= response.status_code < 500:
                # Client/validation errors are not retried.
                try:
                    body = response.json()
                    parsed_body = body if isinstance(body, dict) else None
                except ValueError:
                    parsed_body = None
                return DeliveryResult(
                    ok=False,
                    status_code=response.status_code,
                    attempts=attempt,
                    error_type="http_4xx",
                    error_message=f"Client error HTTP {response.status_code}",
                    response_data=parsed_body,
                )

            # Transient 5xx response: retry up to max_attempts.
            last_error = DeliveryResult(
                ok=False,
                status_code=response.status_code,
                attempts=attempt,
                error_type="http_5xx",
                error_message=f"Server error HTTP {response.status_code}",
            )
            if attempt < max_attempts and self.config.retry_backoff_seconds > 0:
                self._sleep(self.config.retry_backoff_seconds * attempt)

        assert last_error is not None
        return last_error

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "HttpTelemetryTransport":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
