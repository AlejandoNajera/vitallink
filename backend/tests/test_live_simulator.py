from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.schemas.telemetry import TelemetryIn
from app.services.notifier import MockTwilioWhatsAppNotifier
from scripts.live_simulator import generate_demo_sequence, generate_phase_payloads


def test_simulator_payloads_match_pydantic_schema() -> None:
    start = datetime(2026, 12, 2, 20, 0, 0, tzinfo=timezone.utc)
    sequence = generate_demo_sequence(
        phase="all",
        device_id="VL-DEMO-01",
        interval_s=2.0,
        start_time=start,
        seed=42,
    )

    assert len(sequence) == 10 + 12 + 15
    for _phase, raw_payload in sequence:
        validated = TelemetryIn.model_validate(raw_payload)
        assert validated.device_id == "VL-DEMO-01"
        assert 50.0 <= validated.spo2 <= 100.0
        assert 300.0 <= validated.pressure_hpa <= 1100.0


def test_simulator_three_phases_end_to_end_against_api(
    client: TestClient,
    mock_notifier: MockTwilioWhatsAppNotifier,
) -> None:
    start = datetime(2026, 12, 2, 20, 0, 0, tzinfo=timezone.utc)
    sequence = generate_demo_sequence(
        phase="all",
        device_id="VL-DEMO-01",
        interval_s=2.0,
        start_time=start,
        seed=42,
    )

    alerts_by_phase: dict[str, list[dict]] = {"A": [], "B": [], "C": []}
    for phase_code, payload in sequence:
        res = client.post("/api/v1/telemetry", json=payload)
        assert res.status_code == 201
        body = res.json()
        if body["alert"] is not None:
            alerts_by_phase[phase_code].append(body["alert"])

    # Fase A (150m) y Fase B (3400m) no deben generar falsas alarmas
    assert alerts_by_phase["A"] == []
    assert alerts_by_phase["B"] == []

    # Fase C (4300m hipoxia silenciosa) debe escalar hasta CRITICAL con Twilio mockeado
    severities_c = [a["severity"] for a in alerts_by_phase["C"]]
    assert "CRITICAL" in severities_c
    assert all(a["detection_latency_s"] < 60.0 for a in alerts_by_phase["C"])
    assert all(a["notification_status"] == "MOCKED" for a in alerts_by_phase["C"])
    assert len(mock_notifier.sent_messages) >= 1


def test_single_phase_generation_ranges() -> None:
    phase_a = generate_phase_payloads("A", interval_s=2.0, seed=7)
    phase_b = generate_phase_payloads("B", interval_s=2.0, seed=7)
    phase_c = generate_phase_payloads("C", interval_s=2.0, seed=7)

    assert all(97.0 <= p["spo2"] <= 99.0 for p in phase_a)
    assert all(91.0 <= p["spo2"] <= 93.0 for p in phase_b)
    assert phase_c[0]["spo2"] > phase_c[-1]["spo2"]
    assert phase_c[-1]["spo2"] < 77.0
