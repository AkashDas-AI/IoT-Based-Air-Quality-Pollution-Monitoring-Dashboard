"""Deterministic UTF-8 CSV telemetry export service (Phase 9 - Task 2).

Reads persisted telemetry strictly from SQLite via ``TelemetryRepository``.
Does not implement TXT summaries, HTTP routes, PDF exports, or dashboard UI.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
import csv
from datetime import datetime, timedelta, timezone
import io
import re
from typing import Any

from ..core.config import Settings
from ..db.telemetry_repository import TelemetryRepository
from .pollution_classifier import classify_pollution

CSV_COLUMNS: tuple[str, ...] = (
    "reading_id",
    "device_id",
    "source_type",
    "sensor_timestamp",
    "received_at",
    "pm1_0_ug_m3",
    "pm2_5_ug_m3",
    "pm10_ug_m3",
    "mq135_raw_signal",
    "mq2_raw_signal",
    "temperature_c",
    "humidity_rh",
    "classification_status",
    "classification_category",
    "classification_severity_rank",
    "official_aqi_available",
    "official_aqi_status",
)

_FORMULA_PREFIXES: tuple[str, ...] = ("=", "+", "-", "@", "\t", "\r")
_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9_-]+")


class ReportValidationError(ValueError):
    """Raised when report filter parameters fail validation."""


class ReportSizeLimitExceededError(Exception):
    """Raised when filtered export rows exceed the configured ``MAX_REPORT_ROWS`` limit."""

    def __init__(self, row_count: int, max_rows: int) -> None:
        self.row_count = row_count
        self.max_rows = max_rows
        super().__init__(
            f"Export row count ({row_count}) exceeds maximum allowed limit ({max_rows}). "
            "Narrow the date range or specify a device filter."
        )


def parse_utc_report_timestamp(name: str, raw: str) -> str:
    """Validate and normalize a UTC ISO 8601 timestamp to ``YYYY-MM-DDTHH:MM:SSZ``."""
    text = raw.strip()
    if not text:
        raise ReportValidationError(f"{name} must not be empty.")
    norm = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        parsed = datetime.fromisoformat(norm)
    except ValueError as exc:
        raise ReportValidationError(f"{name} is not a valid ISO 8601 timestamp.") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        raise ReportValidationError(
            f"{name} must be a timezone-aware UTC timestamp ('Z' or '+00:00')."
        )
    return parsed.astimezone(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def validate_export_filters(
    *,
    device_id: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    max_rows: int | None = None,
) -> tuple[str | None, str | None, str | None, int]:
    """Validate and normalize optional CSV export filters."""
    norm_device: str | None = None
    if device_id is not None:
        if not isinstance(device_id, str) or not device_id.strip():
            raise ReportValidationError("device_id must be a non-empty string when provided.")
        norm_device = device_id.strip()

    norm_start = parse_utc_report_timestamp("start_time", start_time) if start_time is not None else None
    norm_end = parse_utc_report_timestamp("end_time", end_time) if end_time is not None else None
    if norm_start is not None and norm_end is not None and norm_start > norm_end:
        raise ReportValidationError("start_time must not be later than end_time.")

    limit = Settings.from_env().max_report_rows if max_rows is None else max_rows
    if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
        raise ReportValidationError("max_rows must be a positive integer.")

    return norm_device, norm_start, norm_end, limit


def sanitize_csv_text(value: Any) -> str:
    """Protect text fields against spreadsheet formula injection without altering numbers.

    Values starting with ``=``, ``+``, ``-``, ``@``, tab, or CR are prefixed with ``'``.
    ``None`` is returned as an empty string.
    """
    if value is None:
        return ""
    text = str(value)
    if text and text.startswith(_FORMULA_PREFIXES):
        return f"'{text}"
    return text


def _compact_utc(ts_iso: str) -> str:
    return ts_iso.replace("-", "").replace(":", "")


def sanitize_filename_token(raw: str) -> str:
    """Reduce arbitrary device identifiers to Windows-safe ``[A-Za-z0-9_-]`` tokens."""
    stripped = raw.replace("..", "").replace("/", "").replace("\\", "")
    cleaned = _SAFE_FILENAME_RE.sub("_", stripped).strip("_")
    return cleaned[:64] if cleaned else "device"


def build_report_filename(
    *,
    device_id: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    generated_at: str | None = None,
    extension: str = "csv",
) -> str:
    """Build a safe, deterministic attachment filename with no local path components."""
    ext = _SAFE_FILENAME_RE.sub("", extension.lower().lstrip(".")) or "csv"
    scope = sanitize_filename_token(device_id) if device_id is not None else "all"
    gen_ts = (
        parse_utc_report_timestamp("generated_at", generated_at)
        if generated_at is not None
        else datetime.now(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")
    )

    if start_time is not None or end_time is not None:
        s_tok = _compact_utc(parse_utc_report_timestamp("start_time", start_time)) if start_time else "start"
        e_tok = _compact_utc(parse_utc_report_timestamp("end_time", end_time)) if end_time else "end"
        return f"air_quality_telemetry_{scope}_{s_tok}_to_{e_tok}.{ext}"
    return f"air_quality_telemetry_{scope}_{_compact_utc(gen_ts)}.{ext}"


def _format_nullable_number(value: Any) -> str | int | float:
    """Preserve stored numeric values without arbitrary rounding; map ``None`` to ``""``."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return ""
    if isinstance(value, (int, float)):
        return value
    return str(value)


def _format_lowercase_bool(value: Any) -> str:
    return "true" if bool(value) else "false"


def format_csv_row(row: Mapping[str, Any]) -> list[str | int | float]:
    """Serialize one SQLite telemetry row dictionary to the approved 17-column CSV order.

    If ``classification_status`` is absent/blank, derives it via the existing Phase 5
    ``classify_pollution()`` function without duplicating thresholds.
    """
    cls_status = row.get("classification_status")
    cls_category = row.get("classification_category")
    cls_rank = row.get("classification_severity_rank")

    if not cls_status:
        derived = classify_pollution(pm2_5=row.get("pm2_5"), pm10=row.get("pm10"))
        cls_status = derived.status
        cls_category = derived.category
        cls_rank = derived.severity_rank

    return [
        int(row["id"]) if row.get("id") is not None else "",
        sanitize_csv_text(row.get("device_id")),
        sanitize_csv_text(row.get("source_type")),
        sanitize_csv_text(row.get("sensor_timestamp")),
        sanitize_csv_text(row.get("received_at")),
        _format_nullable_number(row.get("pm1_0")),
        _format_nullable_number(row.get("pm2_5")),
        _format_nullable_number(row.get("pm10")),
        _format_nullable_number(row.get("mq135_signal")),
        _format_nullable_number(row.get("mq2_signal")),
        _format_nullable_number(row.get("temperature")),
        _format_nullable_number(row.get("humidity")),
        sanitize_csv_text(cls_status),
        sanitize_csv_text(cls_category) if cls_category is not None else "",
        _format_nullable_number(cls_rank),
        _format_lowercase_bool(row.get("official_aqi_available")),
        sanitize_csv_text(row.get("official_aqi_status")),
    ]


def iter_telemetry_csv_chunks(
    repo: TelemetryRepository,
    *,
    device_id: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    max_rows: int | None = None,
    batch_size: int = 500,
) -> Iterator[bytes]:
    """Yield UTF-8 CSV bytes (header first, then rows) for matching persisted telemetry.

    Checks ``count_for_export()`` upfront and raises ``ReportSizeLimitExceededError``
    without materializing rows if the filtered dataset exceeds ``max_rows``.
    """
    norm_device, norm_start, norm_end, limit = validate_export_filters(
        device_id=device_id,
        start_time=start_time,
        end_time=end_time,
        max_rows=max_rows,
    )

    row_count = repo.count_for_export(
        device_id=norm_device,
        start_time=norm_start,
        end_time=norm_end,
    )
    if row_count > limit:
        raise ReportSizeLimitExceededError(row_count=row_count, max_rows=limit)

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(CSV_COLUMNS)
    yield buf.getvalue().encode("utf-8")

    emitted = 0
    for row in repo.iter_for_export(
        device_id=norm_device,
        start_time=norm_start,
        end_time=norm_end,
        batch_size=batch_size,
    ):
        emitted += 1
        if emitted > limit:
            raise ReportSizeLimitExceededError(row_count=emitted, max_rows=limit)
        buf.seek(0)
        buf.truncate(0)
        writer.writerow(format_csv_row(row))
        yield buf.getvalue().encode("utf-8")


def generate_telemetry_csv_bytes(
    repo: TelemetryRepository,
    *,
    device_id: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    max_rows: int | None = None,
    generated_at: str | None = None,
) -> tuple[bytes, int, str]:
    """Generate complete UTF-8 CSV bytes, exact row count, and safe filename."""
    norm_device, norm_start, norm_end, limit = validate_export_filters(
        device_id=device_id,
        start_time=start_time,
        end_time=end_time,
        max_rows=max_rows,
    )
    filename = build_report_filename(
        device_id=norm_device,
        start_time=norm_start,
        end_time=norm_end,
        generated_at=generated_at,
        extension="csv",
    )
    row_count = repo.count_for_export(
        device_id=norm_device,
        start_time=norm_start,
        end_time=norm_end,
    )
    if row_count > limit:
        raise ReportSizeLimitExceededError(row_count=row_count, max_rows=limit)

    chunks = list(
        iter_telemetry_csv_chunks(
            repo,
            device_id=norm_device,
            start_time=norm_start,
            end_time=norm_end,
            max_rows=limit,
        )
    )
    return b"".join(chunks), row_count, filename
