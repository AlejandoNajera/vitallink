import json
from pathlib import Path

from ops_agents.log_analyzer import analyze_log_file, generate_synthetic_log


def test_generate_and_analyze_synthetic_log(tmp_path: Path) -> None:
    log_path = generate_synthetic_log(tmp_path / "synthetic.jsonl")
    assert log_path.exists()

    report = analyze_log_file(log_path)
    assert report.total_events == 17
    assert len(report.devices) == 4
    assert report.total_false_positives == 0
    assert report.latencies_over_60s == 0
    assert report.avg_alert_latency_s == 30.0
    assert report.total_max30102_spikes == 1
    assert report.security_findings == []

    by_id = {d.device_id: d for d in report.devices}
    assert by_id["esp32-vl-150m"].max30102_spikes == 1
    assert by_id["esp32-vl-3400m"].lost_packets == 2
    assert by_id["esp32-vl-3400m"].packet_loss_pct > 0.0
    assert by_id["esp32-vl-4300m"].alerts_triggered == 1
    assert by_id["esp32-vl-4300m"].avg_alert_latency_s == 30.0


def test_detects_false_positive_and_secret_leak_in_json_array(tmp_path: Path) -> None:
    log_path = tmp_path / "bad_log.json"
    fake_events = [
        {
            "event_type": "telemetry",
            "device_id": "esp32-vl-test",
            "spo2": 97.0,
            "estimated_altitude_m": 150.0,
            "timestamp": "2026-12-02T12:00:00Z",
            "alert_triggered": True,
            "detection_latency_s": 65.0,
            "patient_full_name": "synthetic_violation",
        }
    ]
    log_path.write_text(json.dumps(fake_events), encoding="utf-8")

    report = analyze_log_file(log_path)
    assert report.total_false_positives == 1
    assert report.latencies_over_60s == 1
    assert len(report.security_findings) == 1
