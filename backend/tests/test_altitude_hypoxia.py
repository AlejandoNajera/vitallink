from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
import pytest

from app.services.altitude_algorithm import estimate_altitude_m
from app.services.notifier import MockTwilioWhatsAppNotifier

# Perfiles sintéticos oficiales de .agents/workflows/test-altitud.md
ALTITUDE_PROFILES = [
    pytest.param(
        {
            "name": "150m_lima",
            "expected_alt_m": 150.0,
            "pressure_hpa": 995.0,
            "band": "low",
            "normal_spo2_series": [98.0, 97.5, 97.0, 96.5, 97.2],
            "noise_spike_spo2": 91.0,
            "hypoxia_spo2_series": [92.5, 91.8, 91.2],
            "recovery_spo2": 96.5,
        },
        id="150m",
    ),
    pytest.param(
        {
            "name": "2500m_arequipa",
            "expected_alt_m": 2500.0,
            "pressure_hpa": 747.0,
            "band": "moderate",
            "normal_spo2_series": [94.0, 93.2, 92.8, 93.5, 93.0],
            "noise_spike_spo2": 87.0,
            "hypoxia_spo2_series": [88.5, 87.9, 87.5],
            "recovery_spo2": 92.5,
        },
        id="2500m",
    ),
    pytest.param(
        {
            "name": "3400m_cusco",
            "expected_alt_m": 3400.0,
            "pressure_hpa": 666.0,
            "band": "high",
            "normal_spo2_series": [91.0, 90.5, 89.2, 90.0, 89.8],
            "noise_spike_spo2": 83.0,
            "hypoxia_spo2_series": [84.5, 84.0, 83.5],
            "recovery_spo2": 88.5,
        },
        id="3400m",
    ),
    pytest.param(
        {
            "name": "4300m_cerro_de_pasco",
            "expected_alt_m": 4300.0,
            "pressure_hpa": 593.0,
            "band": "very_high",
            "normal_spo2_series": [86.0, 85.5, 84.2, 85.0, 84.8],
            "noise_spike_spo2": 78.0,
            "hypoxia_spo2_series": [79.5, 79.0, 78.2],
            "recovery_spo2": 83.5,
        },
        id="4300m",
    ),
]


def _make_payload(
    device_id: str,
    spo2: float,
    pressure_hpa: float,
    ts: datetime,
    heart_rate: int = 82,
) -> dict:
    return {
        "device_id": device_id,
        "spo2": spo2,
        "heart_rate": heart_rate,
        "pressure_hpa": pressure_hpa,
        "temperature_c": 12.5,
        "humidity_pct": 52.0,
        "battery_pct": 85.0,
        "timestamp": ts.isoformat(),
        "firmware_version": "0.1.0",
    }


@pytest.mark.parametrize("profile", ALTITUDE_PROFILES)
def test_barometric_altitude_estimation_bmp280(profile: dict) -> None:
    estimated = estimate_altitude_m(profile["pressure_hpa"])
    assert abs(estimated - profile["expected_alt_m"]) <= 35.0


@pytest.mark.parametrize("profile", ALTITUDE_PROFILES)
def test_normal_acclimatized_baseline_zero_false_positives(
    client: TestClient,
    mock_notifier: MockTwilioWhatsAppNotifier,
    profile: dict,
) -> None:
    device_id = f"esp32-normal-{profile['name']}"
    start = datetime(2026, 12, 2, 12, 0, 0, tzinfo=timezone.utc)

    for idx, spo2 in enumerate(profile["normal_spo2_series"]):
        res = client.post(
            "/api/v1/telemetry",
            json=_make_payload(
                device_id=device_id,
                spo2=spo2,
                pressure_hpa=profile["pressure_hpa"],
                ts=start + timedelta(seconds=idx * 15),
            ),
        )
        assert res.status_code == 201
        data = res.json()
        assert data["evaluation"]["altitude_band"] == profile["band"]
        assert data["evaluation"]["alert_triggered"] is False
        assert data["alert"] is None

    assert len(mock_notifier.sent_messages) == 0


@pytest.mark.parametrize("profile", ALTITUDE_PROFILES)
def test_single_max30102_noise_spike_filtered(
    client: TestClient,
    mock_notifier: MockTwilioWhatsAppNotifier,
    profile: dict,
) -> None:
    device_id = f"esp32-noise-{profile['name']}"
    start = datetime(2026, 12, 2, 13, 0, 0, tzinfo=timezone.utc)
    normal = profile["normal_spo2_series"][0]

    sequence = [normal, profile["noise_spike_spo2"], normal, normal]
    for idx, spo2 in enumerate(sequence):
        res = client.post(
            "/api/v1/telemetry",
            json=_make_payload(
                device_id=device_id,
                spo2=spo2,
                pressure_hpa=profile["pressure_hpa"],
                ts=start + timedelta(seconds=idx * 15),
            ),
        )
        assert res.status_code == 201
        assert res.json()["evaluation"]["alert_triggered"] is False

    assert len(mock_notifier.sent_messages) == 0


@pytest.mark.parametrize("profile", ALTITUDE_PROFILES)
def test_silent_hypoxia_triggers_mocked_whatsapp_under_60s(
    client: TestClient,
    mock_notifier: MockTwilioWhatsAppNotifier,
    profile: dict,
) -> None:
    device_id = f"esp32-hypoxia-{profile['name']}"
    start = datetime(2026, 12, 2, 14, 0, 0, tzinfo=timezone.utc)

    # Lectura basal normal previa
    res_base = client.post(
        "/api/v1/telemetry",
        json=_make_payload(
            device_id=device_id,
            spo2=profile["normal_spo2_series"][0],
            pressure_hpa=profile["pressure_hpa"],
            ts=start,
            heart_rate=78,
        ),
    )
    assert res_base.status_code == 201
    assert res_base.json()["alert"] is None

    # 3 lecturas consecutivas de hipoxia silenciosa cada 15 s (latencia total = 30 s < 60 s)
    last_response = None
    for idx, spo2 in enumerate(profile["hypoxia_spo2_series"]):
        ts = start + timedelta(seconds=15 + idx * 15)
        res = client.post(
            "/api/v1/telemetry",
            json=_make_payload(
                device_id=device_id,
                spo2=spo2,
                pressure_hpa=profile["pressure_hpa"],
                ts=ts,
                heart_rate=84,  # FC sin taquicardia severa: hipoxia silenciosa
            ),
        )
        assert res.status_code == 201
        last_response = res.json()
        if idx < 2:
            assert last_response["evaluation"]["alert_triggered"] is False

    assert last_response is not None
    assert last_response["evaluation"]["alert_triggered"] is True
    alert = last_response["alert"]
    assert alert is not None
    assert alert["alert_type"] == "SILENT_HYPOXIA"
    assert alert["detection_latency_s"] < 60.0
    assert alert["notification_channel"] == "twilio_whatsapp_mock"
    assert alert["notification_status"] == "MOCKED"
    assert alert["notification_sid"].startswith("MOCK_SM_")

    assert len(mock_notifier.sent_messages) == 1
    assert device_id in mock_notifier.sent_messages[0].body


@pytest.mark.parametrize("profile", ALTITUDE_PROFILES)
def test_hysteresis_and_cooldown_prevent_duplicate_alerts(
    client: TestClient,
    mock_notifier: MockTwilioWhatsAppNotifier,
    profile: dict,
) -> None:
    device_id = f"esp32-hyst-{profile['name']}"
    start = datetime(2026, 12, 2, 15, 0, 0, tzinfo=timezone.utc)

    # Dispara alerta WARNING con 3 lecturas sostenidas
    for idx, spo2 in enumerate(profile["hypoxia_spo2_series"]):
        res = client.post(
            "/api/v1/telemetry",
            json=_make_payload(
                device_id=device_id,
                spo2=spo2,
                pressure_hpa=profile["pressure_hpa"],
                ts=start + timedelta(seconds=idx * 15),
            ),
        )
        assert res.status_code == 201

    assert len(mock_notifier.sent_messages) == 1

    # Otra lectura hipóxica dentro del cooldown no debe duplicar alerta WhatsApp
    dup_res = client.post(
        "/api/v1/telemetry",
        json=_make_payload(
            device_id=device_id,
            spo2=profile["hypoxia_spo2_series"][-1],
            pressure_hpa=profile["pressure_hpa"],
            ts=start + timedelta(seconds=45),
        ),
    )
    assert dup_res.status_code == 201
    assert dup_res.json()["evaluation"]["alert_triggered"] is False
    assert len(mock_notifier.sent_messages) == 1

    # Recuperación por encima de umbral + histéresis (+2.0%) cierra la alerta
    rec_res = client.post(
        "/api/v1/telemetry",
        json=_make_payload(
            device_id=device_id,
            spo2=profile["recovery_spo2"],
            pressure_hpa=profile["pressure_hpa"],
            ts=start + timedelta(seconds=75),
        ),
    )
    assert rec_res.status_code == 201

    latest = client.get(f"/api/v1/devices/{device_id}/latest").json()
    assert latest["open_alerts_count"] == 0

    resolved_alerts = client.get(
        "/api/v1/alerts", params={"device_id": device_id, "status": "RESOLVED"}
    ).json()
    assert len(resolved_alerts) == 1
