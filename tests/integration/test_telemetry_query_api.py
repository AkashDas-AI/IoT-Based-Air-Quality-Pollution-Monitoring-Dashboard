"""Integration tests for GET /api/v1/readings/latest & /recent (Phase 7 - Task 2).

Project Author: Akash Das
"""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

from backend.app.main import create_app
from simulator import SimulatorConfig, TelemetryAssembler, list_scenarios


def _payload(
    *,
    device_id: str = "dev-alpha",
    source_type: str = "simulated",
    timestamp: str = "2027-01-01T08:00:00Z",
    pm1_0: float | None = 10.0,
    pm2_5: float | None = 20.0,
    pm10: float | None = 30.0,
    mq135_signal: float | None = 100.0,
    mq2_signal: float | None = 80.0,
    temperature: float | None = 24.5,
    humidity: float | None = 55.0,
) -> dict[str, Any]:
    return {
        "device_id": device_id,
        "source_type": source_type,
        "timestamp": timestamp,
        "pm1_0": pm1_0,
        "pm2_5": pm2_5,
        "pm10": pm10,
        "mq135_signal": mq135_signal,
        "mq2_signal": mq2_signal,
        "temperature": temperature,
        "humidity": humidity,
    }


def test_empty_store_latest_and_recent_return_200() -> None:
    with TestClient(create_app(database_path=":memory:")) as client:
        lat = client.get("/api/v1/readings/latest")
        assert lat.status_code == 200
        assert lat.json() == {
            "found": False,
            "storage_mode": "sqlite",
            "data": None,
        }

        rec = client.get("/api/v1/readings/recent")
        assert rec.status_code == 200
        assert rec.json() == {
            "items": [],
            "count": 0,
            "limit": 50,
            "storage_mode": "sqlite",
            "ordering": "oldest_to_newest",
        }


def test_ingestion_stores_accepted_records_and_rejects_invalid() -> None:
    with TestClient(create_app(database_path=":memory:")) as client:
        # Invalid telemetry and malformed JSON must NOT enter storage
        assert client.post("/api/v1/readings", json=_payload(pm2_5=-5.0)).status_code == 422
        assert client.post("/api/v1/readings", content=b"{bad-json").status_code == 400
        assert client.get("/api/v1/readings/latest").json()["found"] is False

        # Valid ingestion returns 202, persisted: false, and stores matching snapshot
        r = client.post("/api/v1/readings", json=_payload(device_id="sim-1", pm2_5=45.0, pm10=60.0))
        assert r.status_code == 202
        body = r.json()
        assert body["persisted"] is True
        assert body["alert_evaluation"]["action"] == "created"

        lat = client.get("/api/v1/readings/latest").json()
        assert lat["found"] is True
        assert lat["storage_mode"] == "sqlite"
        assert lat["data"]["data"] == body["data"]
        assert lat["data"]["received_at"] == body["received_at"]
        assert lat["data"]["pollution_classification"] == body["pollution_classification"]
        assert lat["data"]["official_aqi_readiness"] == body["official_aqi_readiness"]


def test_device_filtering_nullable_values_and_alert_recovery() -> None:
    with TestClient(create_app(database_path=":memory:")) as client:
        # Create active alert on dev-1
        client.post("/api/v1/readings", json=_payload(device_id="dev-1", pm2_5=150.0, pm10=180.0))
        # Valid reading on dev-2
        client.post("/api/v1/readings", json=_payload(device_id="dev-2", pm2_5=12.0, pm10=20.0))
        # Nullable PM on dev-1 (stored as null; must NOT resolve active alert)
        r_null = client.post(
            "/api/v1/readings",
            json=_payload(device_id="dev-1", pm1_0=None, pm2_5=None, pm10=None),
        )
        assert r_null.status_code == 202
        assert r_null.json()["alert_evaluation"]["action"] == "skipped_insufficient_data"

        lat_1 = client.get("/api/v1/readings/latest", params={"device_id": "dev-1"}).json()
        assert lat_1["found"] is True
        assert lat_1["data"]["data"]["pm2_5"] is None
        assert lat_1["data"]["data"]["pm10"] is None
        assert client.get("/api/v1/alerts", params={"device_id": "dev-1"}).json()["count"] == 1

        lat_missing = client.get("/api/v1/readings/latest", params={"device_id": "unknown"}).json()
        assert lat_missing == {"found": False, "storage_mode": "sqlite", "data": None}

        # Good recovery still resolves alert
        client.post("/api/v1/readings", json=_payload(device_id="dev-1", pm1_0=5.0, pm2_5=10.0, pm10=15.0))
        assert client.get("/api/v1/alerts", params={"device_id": "dev-1"}).json()["count"] == 0


def test_recent_limit_validation_ordering_and_newest_window() -> None:
    with TestClient(create_app(telemetry_max_records=100, database_path=":memory:")) as client:
        for i in range(6):
            client.post(
                "/api/v1/readings",
                json=_payload(
                    device_id="dev-seq",
                    pm1_0=float(i),
                    pm2_5=float(i + 1),
                    pm10=float(i + 2),
                ),
            )

        # Invalid limits rejected with 422
        assert client.get("/api/v1/readings/recent", params={"limit": 0}).status_code == 422
        assert client.get("/api/v1/readings/recent", params={"limit": 101}).status_code == 422
        assert client.get("/api/v1/readings/recent", params={"limit": -1}).status_code == 422

        # Newest 3 returned oldest-to-newest
        rec = client.get("/api/v1/readings/recent", params={"limit": 3}).json()
        assert rec["count"] == 3
        assert rec["limit"] == 3
        assert rec["ordering"] == "oldest_to_newest"
        assert [item["data"]["pm2_5"] for item in rec["items"]] == [4.0, 5.0, 6.0]


def test_separate_apps_isolate_telemetry_and_alerts_and_all_scenarios_work() -> None:
    app_a = create_app(telemetry_max_records=20, database_path=":memory:")
    app_b = create_app(telemetry_max_records=20, database_path=":memory:")
    with TestClient(app_a) as client_a, TestClient(app_b) as client_b:
        assert app_a.state.telemetry_repository is not app_b.state.telemetry_repository
        assert app_a.state.alert_engine is not app_b.state.alert_engine

        for scenario in list_scenarios():
            record = TelemetryAssembler(SimulatorConfig(scenario=scenario, seed=42)).next_record().to_dict()
            assert client_a.post("/api/v1/readings", json=record).status_code == 202

        assert client_a.get("/api/v1/readings/recent").json()["count"] == 5
        assert client_b.get("/api/v1/readings/recent").json()["count"] == 0

        health = client_a.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json()["persistence_implemented"] is True
