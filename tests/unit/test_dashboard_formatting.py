"""Unit tests for presentation-only dashboard formatting utilities (Phase 7 - Task 3).

Project Author: Akash Das
"""

from __future__ import annotations

from dashboard.utils.formatting import (
    format_acknowledgement_status,
    format_alert_severity,
    format_alert_status,
    format_classification,
    format_humidity,
    format_mq_signal,
    format_pm10,
    format_pm1_0,
    format_pm2_5,
    format_temperature,
    format_triggering_pm,
    format_utc_timestamp,
)


def test_measurement_formatting_and_missing_invalid_values() -> None:
    assert format_pm1_0(12.34) == "12.3 µg/m³"
    assert format_pm2_5(45.0) == "45.0 µg/m³"
    assert format_pm10(110.5) == "110.5 µg/m³"
    assert format_temperature(24.2) == "24.2 °C"
    assert format_humidity(58.0) == "58.0 %"

    # Missing values never turn into zero
    assert format_pm2_5(None) == "N/A"
    assert format_temperature(None) == "N/A"
    assert format_humidity(None) == "N/A"

    # Non-finite and booleans rejected safely
    assert format_pm2_5(float("nan")) == "Invalid"
    assert format_pm10(float("inf")) == "Invalid"
    assert format_temperature(True) == "Invalid"

    # MQ signal never labeled ppm or AQI
    mq_txt = format_mq_signal(150.2)
    assert "ppm" not in mq_txt.lower()
    assert "aqi" not in mq_txt.lower()
    assert mq_txt == "150.2 (raw-equiv. signal)"
    assert format_mq_signal(None) == "N/A"


def test_utc_timestamp_formatting() -> None:
    assert format_utc_timestamp("2027-01-01T08:30:00Z") == "2027-01-01 08:30:00 UTC"
    assert format_utc_timestamp("2027-01-01T08:30:00+00:00") == "2027-01-01 08:30:00 UTC"
    assert format_utc_timestamp(None) == "N/A"
    assert format_utc_timestamp("") == "N/A"
    assert format_utc_timestamp("2027-01-01T08:30:00") == "Invalid"
    assert format_utc_timestamp("2027-01-01T14:00:00+05:30") == "Invalid"


def test_classification_and_alert_formatting() -> None:
    cls_ok = {
        "status": "classified",
        "classification_type": "project_defined_educational",
        "category": "Moderate",
    }
    txt = format_classification(cls_ok)
    assert txt == "Moderate (Project-Defined Educational)"
    assert "CPCB" not in txt

    assert format_classification({"status": "insufficient_data"}) == "Insufficient Data (no valid PM reading)"
    assert format_classification({"status": "invalid_input"}) == "Invalid Data (classification unavailable)"
    assert format_classification(None) == "N/A"

    assert format_alert_severity("critical") == "Critical"
    assert format_alert_severity(None) == "N/A"
    assert format_alert_status("already_resolved") == "Already resolved"
    assert format_alert_status(None) == "N/A"

    assert format_acknowledgement_status(None) == "Unacknowledged"
    assert format_acknowledgement_status("2027-01-01T08:30:00Z") == "Acknowledged (2027-01-01 08:30:00 UTC)"
    assert format_triggering_pm({"pm2_5": 120.0, "pm10": None}) == "PM2.5: 120.0 µg/m³ | PM10: N/A"
    assert format_triggering_pm(None) == "N/A"
