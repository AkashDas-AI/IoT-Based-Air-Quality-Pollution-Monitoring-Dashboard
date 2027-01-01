"""Unit tests for measurement cards and pollution classification panel (Phase 7 - Task 4).

Project Author: Akash Das
"""

from __future__ import annotations

from dashboard.components.metric_cards import build_metric_cards
from dashboard.components.pollution_panel import build_pollution_summary


def _snapshot(
    *,
    pm1_0: float | None = 12.0,
    pm2_5: float | None = 45.0,
    pm10: float | None = 80.0,
    temp: float | None = 25.0,
    hum: float | None = 60.0,
    cls_status: str = "classified",
    category: str | None = "Moderate",
    severity_rank: int | None = 2,
) -> dict:
    return {
        "data": {
            "pm1_0": pm1_0,
            "pm2_5": pm2_5,
            "pm10": pm10,
            "temperature": temp,
            "humidity": hum,
            "mq135_signal": 250.0,
            "mq2_signal": 180.0,
        },
        "pollution_classification": {
            "status": cls_status,
            "classification_type": "project_defined_educational",
            "category": category,
            "severity_rank": severity_rank,
            "pm2_5": pm2_5,
            "pm10": pm10,
            "message": "Educational classification message.",
            "evaluated_at": "2027-01-01T08:00:00Z",
        },
    }


def test_valid_and_missing_measurement_cards() -> None:
    cards = {c.label: c.value for c in build_metric_cards(_snapshot())}
    assert cards["PM2.5"] == "45.0 µg/m³"
    assert cards["PM10"] == "80.0 µg/m³"
    assert cards["PM1.0"] == "12.0 µg/m³"
    assert cards["Temperature"] == "25.0 °C"
    assert cards["Relative Humidity"] == "60.0 %"
    assert cards["Pollution Classification"] == "Moderate"
    assert cards["Alert Status"] == "Review (Moderate)"
    assert all("ppm" not in v.lower() for v in cards.values())

    # Missing & non-finite never become zero
    missing = {
        c.label: c.value
        for c in build_metric_cards(
            _snapshot(
                pm1_0=None,
                pm2_5=None,
                pm10=float("nan"),
                temp=None,
                hum=None,
                cls_status="insufficient_data",
                category=None,
                severity_rank=None,
            )
        )
    }
    assert missing["PM2.5"] == "N/A"
    assert missing["PM10"] == "Invalid"
    assert missing["PM1.0"] == "N/A"
    assert missing["Temperature"] == "N/A"
    assert missing["Relative Humidity"] == "N/A"
    assert missing["Pollution Classification"] == "Insufficient Data"
    assert missing["Alert Status"] == "N/A"

    # Empty snapshot returns N/A for all 7 cards
    empty = build_metric_cards(None)
    assert len(empty) == 7
    assert all(c.value == "N/A" for c in empty)


def test_pollution_summary_states_and_official_aqi_label() -> None:
    good = build_pollution_summary(_snapshot(pm2_5=10.0, pm10=20.0, category="Good", severity_rank=1))
    assert good.category == "Good"
    assert good.severity_rank == "1"
    assert good.classification_type == "Project-Defined Educational Classification"
    assert good.official_aqi_label == "Official CPCB AQI: Unavailable"

    haz = build_pollution_summary(_snapshot(pm2_5=300.0, pm10=350.0, category="Hazardous", severity_rank=5))
    assert haz.category == "Hazardous"

    insuff = build_pollution_summary(_snapshot(cls_status="insufficient_data", category=None, severity_rank=None))
    assert insuff.category == "Insufficient Data"
    assert insuff.severity_rank == "N/A"

    invalid = build_pollution_summary(_snapshot(cls_status="invalid_input", category=None, severity_rank=None))
    assert invalid.category == "Invalid Data"

    empty = build_pollution_summary(None)
    assert empty.category == "N/A"
    assert empty.official_aqi_label == "Official CPCB AQI: Unavailable"
