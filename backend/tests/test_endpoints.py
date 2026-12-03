from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.services.notifier import MockTwilioWhatsAppNotifier


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_cors_allows_vite_local_origin(client: TestClient) -> None:
    response = client.options(
        "/api/v1/alerts",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_post_telemetry_and_get_device_latest(
    client: TestClient,
    mock_notifier: MockTwilioWhatsAppNotifier,
) -> None:
    payload = {
        "device_id": "esp32-vl-001",
        "spo2": 91.5,
        "heart_rate": 84,
        "pressure_hpa": 666.0,
        "temperature_c": 14.2,
        "humidity_pct": 58.0,
        "battery_pct": 87.5,
        "timestamp": "2026-12-02T16:30:00Z",
        "firmware_version": "0.1.0",
    }
    post_res = client.post("/api/v1/telemetry", json=payload)
    assert post_res.status_code == 201
    body = post_res.json()

    assert body["reading"]["device_id"] == "esp32-vl-001"
    assert 3380.0 <= body["reading"]["estimated_altitude_m"] <= 3425.0
    assert body["evaluation"]["altitude_band"] == "high"
    assert body["evaluation"]["spo2_warning_threshold"] == 86.0
    assert body["evaluation"]["spo2_critical_threshold"] == 82.0
    assert body["evaluation"]["is_hypoxic_reading"] is False
    assert body["evaluation"]["alert_triggered"] is False
    assert body["alert"] is None
    assert len(mock_notifier.sent_messages) == 0

    latest_res = client.get("/api/v1/devices/esp32-vl-001/latest")
    assert latest_res.status_code == 200
    latest = latest_res.json()
    assert latest["device_id"] == "esp32-vl-001"
    assert latest["firmware_version"] == "0.1.0"
    assert latest["open_alerts_count"] == 0
    assert latest["latest_reading"]["id"] == body["reading"]["id"]


def test_get_device_latest_not_found(client: TestClient) -> None:
    response = client.get("/api/v1/devices/unknown-node/latest")
    assert response.status_code == 404


def test_post_telemetry_validation_errors(client: TestClient) -> None:
    invalid_payload = {
        "device_id": "esp32-vl-bad",
        "spo2": 105.0,
        "heart_rate": 10,
        "pressure_hpa": 100.0,
        "temperature_c": 20.0,
        "humidity_pct": 50.0,
        "battery_pct": 90.0,
    }
    response = client.post("/api/v1/telemetry", json=invalid_payload)
    assert response.status_code == 422


def test_get_alerts_filters(
    client: TestClient,
    mock_notifier: MockTwilioWhatsAppNotifier,
) -> None:
    start = datetime(2026, 12, 2, 17, 0, 0, tzinfo=timezone.utc)
    for idx in range(3):
        res = client.post(
            "/api/v1/telemetry",
            json={
                "device_id": "esp32-vl-alert-01",
                "spo2": 88.0,
                "heart_rate": 86,
                "pressure_hpa": 995.0,
                "temperature_c": 22.0,
                "humidity_pct": 60.0,
                "battery_pct": 80.0,
                "timestamp": (start + timedelta(seconds=idx * 15)).isoformat(),
            },
        )
        assert res.status_code == 201

    assert len(mock_notifier.sent_messages) == 1

    alerts_res = client.get("/api/v1/alerts", params={"device_id": "esp32-vl-alert-01"})
    assert alerts_res.status_code == 200
    alerts = alerts_res.json()
    assert len(alerts) == 1
    assert alerts[0]["severity"] == "CRITICAL"
    assert alerts[0]["status"] == "OPEN"
    assert alerts[0]["notification_status"] == "MOCKED"

    empty_res = client.get("/api/v1/alerts", params={"severity": "WARNING"})
    assert empty_res.status_code == 200
    assert empty_res.json() == []
