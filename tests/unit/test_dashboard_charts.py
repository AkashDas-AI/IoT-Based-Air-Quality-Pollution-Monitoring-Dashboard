"""Unit tests for historical Plotly chart builders (Phase 7 - Task 5).

Project Author: Akash Das
"""

from __future__ import annotations

from dashboard.components.charts import (
    build_classification_figure,
    build_metric_figure,
    extract_chart_series,
)


def _rec(ts: str, pm2_5=None, pm10=None, pm1_0=None, temp=None, hum=None, cat=None, rank=None) -> dict:
    return {
        "received_at": ts,
        "data": {
            "device_id": "sim-1",
            "source_type": "simulated",
            "timestamp": ts,
            "pm1_0": pm1_0,
            "pm2_5": pm2_5,
            "pm10": pm10,
            "temperature": temp,
            "humidity": hum,
        },
        "pollution_classification": {
            "status": "classified" if cat else "insufficient_data",
            "category": cat,
            "severity_rank": rank,
        },
    }


def test_extract_sorts_chronologically_and_handles_invalid_timestamps() -> None:
    payload = {
        "items": [
            _rec("2027-01-01T08:02:00Z", pm2_5=40.0, cat="Moderate", rank=2),
            _rec("not-a-timestamp", pm2_5=99.0),
            _rec("2027-01-01T08:00:00Z", pm2_5=15.0, cat="Good", rank=1),
            _rec("2027-01-01T08:01:00Z", pm2_5=None),
        ]
    }
    series = extract_chart_series(payload)
    assert len(series) == 3
    assert [p["timestamp_iso"] for p in series] == [
        "2027-01-01 08:00:00 UTC",
        "2027-01-01 08:01:00 UTC",
        "2027-01-01 08:02:00 UTC",
    ]
    # Nullable value stays None, NEVER zero
    assert series[1]["pm2_5"] is None


def test_build_metric_and_classification_figures() -> None:
    assert extract_chart_series({"items": []}) == []
    assert build_metric_figure([], "pm2_5", "PM2.5 Concentration", "µg/m³") is None

    # Single valid point uses markers mode
    single = extract_chart_series({"items": [_rec("2027-01-01T08:00:00Z", pm2_5=25.0, cat="Good", rank=1)]})
    fig_single = build_metric_figure(single, "pm2_5", "PM2.5 Concentration", "µg/m³")
    assert fig_single is not None
    assert fig_single.data[0].mode == "markers"
    assert "µg/m³" in fig_single.layout.yaxis.title.text
    assert "Persisted Telemetry History" in fig_single.layout.title.text
    assert "Measurement Timestamp (UTC)" in fig_single.layout.xaxis.title.text

    # Multiple points with None keep connectgaps=False
    multi = extract_chart_series(
        {
            "items": [
                _rec("2027-01-01T08:00:00Z", pm2_5=12.0, cat="Good", rank=1),
                _rec("2027-01-01T08:01:00Z", pm2_5=None),
                _rec("2027-01-01T08:02:00Z", pm2_5=55.0, cat="Moderate", rank=2),
            ]
        }
    )
    fig_multi = build_metric_figure(multi, "pm2_5", "PM2.5 Concentration", "µg/m³")
    assert fig_multi is not None
    assert list(fig_multi.data[0].y) == [12.0, None, 55.0]
    assert fig_multi.data[0].connectgaps is False

    # Missing metric returns None
    assert build_metric_figure(multi, "temperature", "Temperature", "°C") is None

    cls_fig = build_classification_figure(multi)
    assert cls_fig is not None
    assert list(cls_fig.data[0].text) == ["Good", "Moderate"]
