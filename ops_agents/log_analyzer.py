from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
from statistics import mean
from typing import Any

# Patrones que nunca deben aparecer en logs sintéticos ni reportes
SECRET_PATTERNS = (
    re.compile(r"AC[0-9a-fA-F]{32}"),
    re.compile(r"TWILIO_AUTH_TOKEN\s*[:=]\s*[^\s\"']{8,}", re.IGNORECASE),
    re.compile(r"-----BEGIN (RSA |EC )?PRIVATE KEY-----"),
)
FORBIDDEN_PII_KEYS = {"patient_full_name", "dni", "ssn", "curp", "national_id"}


@dataclass
class DeviceLogMetrics:
    device_id: str
    total_samples: int = 0
    expected_samples: int = 0
    lost_packets: int = 0
    packet_loss_pct: float = 0.0
    disconnection_events: int = 0
    max30102_spikes: int = 0
    false_positives: int = 0
    alerts_triggered: int = 0
    alert_latencies_s: list[float] = field(default_factory=list)

    @property
    def avg_alert_latency_s(self) -> float | None:
        if not self.alert_latencies_s:
            return None
        return round(mean(self.alert_latencies_s), 2)


@dataclass
class LogAnalysisReport:
    source_path: str
    total_events: int
    devices: list[DeviceLogMetrics]
    avg_alert_latency_s: float | None
    max_alert_latency_s: float | None
    latencies_over_60s: int
    total_false_positives: int
    total_max30102_spikes: int
    security_findings: list[str]


def _parse_timestamp(value: str) -> datetime:
    normalized = value.replace("Z", "+00:00")
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _altitude_warning_threshold(altitude_m: float) -> float:
    if altitude_m < 1500.0:
        return 94.0
    if altitude_m < 3000.0:
        return 90.0
    if altitude_m < 3900.0:
        return 86.0
    return 81.0


def load_log_events(log_path: Path) -> list[dict[str, Any]]:
    raw = log_path.read_text(encoding="utf-8").strip()
    if not raw:
        return []

    if raw.startswith("["):
        parsed = json.loads(raw)
        if not isinstance(parsed, list):
            raise ValueError("El archivo JSON debe contener una lista de eventos.")
        return [item for item in parsed if isinstance(item, dict)]

    events: list[dict[str, Any]] = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        parsed_line = json.loads(line)
        if isinstance(parsed_line, dict):
            events.append(parsed_line)
    return events


def analyze_log_file(
    log_path: Path,
    expected_interval_s: float = 15.0,
) -> LogAnalysisReport:
    events = load_log_events(log_path)
    security_findings: list[str] = []

    raw_text = log_path.read_text(encoding="utf-8")
    for pattern in SECRET_PATTERNS:
        if pattern.search(raw_text):
            security_findings.append(
                "Posible secreto/credencial detectada en archivo de logs (valor redactado)."
            )
            break

    by_device: dict[str, list[dict[str, Any]]] = {}
    for event in events:
        if FORBIDDEN_PII_KEYS.intersection(event.keys()):
            security_findings.append(
                "Campo prohibido de datos reales de paciente detectado en el log."
            )
        device_id = str(event.get("device_id", "unknown-device"))
        by_device.setdefault(device_id, []).append(event)

    device_metrics: list[DeviceLogMetrics] = []
    all_latencies: list[float] = []

    for device_id in sorted(by_device.keys()):
        dev_events = sorted(
            by_device[device_id],
            key=lambda e: _parse_timestamp(e["timestamp"])
            if "timestamp" in e
            else datetime.min.replace(tzinfo=timezone.utc),
        )
        metrics = DeviceLogMetrics(device_id=device_id)
        telemetry_timestamps: list[datetime] = []
        spo2_sequence: list[tuple[float, float]] = []

        for event in dev_events:
            event_type = event.get("event_type", "telemetry")

            if event_type in {"disconnect", "ingest_error", "timeout"}:
                metrics.disconnection_events += 1
                continue

            if event_type == "telemetry":
                metrics.total_samples += 1
                if "timestamp" in event:
                    telemetry_timestamps.append(_parse_timestamp(event["timestamp"]))

                spo2 = float(event.get("spo2", 0.0))
                altitude_m = float(event.get("estimated_altitude_m", 150.0))
                spo2_sequence.append((spo2, altitude_m))

                if spo2 < 50.0 or spo2 > 100.0:
                    metrics.max30102_spikes += 1

                if event.get("alert_triggered"):
                    metrics.alerts_triggered += 1
                    latency = event.get("detection_latency_s")
                    if latency is not None:
                        latency_f = float(latency)
                        metrics.alert_latencies_s.append(latency_f)
                        all_latencies.append(latency_f)

                    is_fp = bool(event.get("false_positive", False)) or (
                        spo2 >= _altitude_warning_threshold(altitude_m)
                    )
                    if is_fp:
                        metrics.false_positives += 1

        # Detectar picos aislados de ruido del MAX30102 (1 caída rodeada de lecturas normales)
        for idx in range(1, len(spo2_sequence) - 1):
            prev_spo2, prev_alt = spo2_sequence[idx - 1]
            curr_spo2, curr_alt = spo2_sequence[idx]
            next_spo2, next_alt = spo2_sequence[idx + 1]
            if (
                prev_spo2 >= _altitude_warning_threshold(prev_alt)
                and curr_spo2 < _altitude_warning_threshold(curr_alt)
                and next_spo2 >= _altitude_warning_threshold(next_alt)
            ):
                metrics.max30102_spikes += 1

        # Calcular pérdida de paquetes estimada por huecos > 2x intervalo nominal
        lost_from_gaps = 0
        for idx in range(1, len(telemetry_timestamps)):
            gap_s = (telemetry_timestamps[idx] - telemetry_timestamps[idx - 1]).total_seconds()
            if gap_s > expected_interval_s * 2.0:
                missed = max(1, int(round(gap_s / expected_interval_s)) - 1)
                lost_from_gaps += missed
                metrics.disconnection_events += 1

        metrics.lost_packets = lost_from_gaps
        metrics.expected_samples = metrics.total_samples + lost_from_gaps
        if metrics.expected_samples > 0:
            metrics.packet_loss_pct = round(
                (metrics.lost_packets / metrics.expected_samples) * 100.0, 2
            )

        device_metrics.append(metrics)

    avg_latency = round(mean(all_latencies), 2) if all_latencies else None
    max_latency = round(max(all_latencies), 2) if all_latencies else None
    over_60 = sum(1 for val in all_latencies if val >= 60.0)

    return LogAnalysisReport(
        source_path=str(log_path),
        total_events=len(events),
        devices=device_metrics,
        avg_alert_latency_s=avg_latency,
        max_alert_latency_s=max_latency,
        latencies_over_60s=over_60,
        total_false_positives=sum(d.false_positives for d in device_metrics),
        total_max30102_spikes=sum(d.max30102_spikes for d in device_metrics),
        security_findings=security_findings,
    )


def generate_synthetic_log(output_path: Path) -> Path:
    """Genera un archivo JSONL sintético cubriendo los 4 pisos altitudinales."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    base = datetime(2026, 12, 2, 12, 0, 0, tzinfo=timezone.utc)
    records: list[dict[str, Any]] = []

    # 1. 150m normal con 1 pico aislado de ruido MAX30102 (sin alerta)
    for idx, spo2 in enumerate([98.0, 97.6, 91.5, 97.8, 98.1]):
        records.append(
            {
                "event_type": "telemetry",
                "device_id": "esp32-vl-150m",
                "spo2": spo2,
                "heart_rate": 74,
                "pressure_hpa": 995.0,
                "estimated_altitude_m": 152.0,
                "battery_pct": 92.0,
                "timestamp": (base + timedelta(seconds=idx * 15)).isoformat(),
                "alert_triggered": False,
            }
        )

    # 2. 2500m normal aclimatado
    for idx, spo2 in enumerate([93.8, 93.5, 94.0, 93.6]):
        records.append(
            {
                "event_type": "telemetry",
                "device_id": "esp32-vl-2500m",
                "spo2": spo2,
                "heart_rate": 80,
                "pressure_hpa": 747.0,
                "estimated_altitude_m": 2501.0,
                "battery_pct": 89.0,
                "timestamp": (base + timedelta(seconds=idx * 15)).isoformat(),
                "alert_triggered": False,
            }
        )

    # 3. 3400m normal aclimatado con 1 hueco simulado de 45s (2 paquetes perdidos)
    offsets_3400 = [0, 15, 60, 75]
    for offset, spo2 in zip(offsets_3400, [90.6, 90.2, 90.5, 90.8]):
        records.append(
            {
                "event_type": "telemetry",
                "device_id": "esp32-vl-3400m",
                "spo2": spo2,
                "heart_rate": 82,
                "pressure_hpa": 666.0,
                "estimated_altitude_m": 3402.0,
                "battery_pct": 86.0,
                "timestamp": (base + timedelta(seconds=offset)).isoformat(),
                "alert_triggered": False,
            }
        )

    # 4. 4300m episodio de hipoxia silenciosa con alerta Twilio mock en 30.0s (< 60s)
    series_4300 = [
        (0, 85.0, False, None),
        (15, 79.5, False, None),
        (30, 78.2, False, None),
        (45, 76.0, True, 30.0),
    ]
    for offset, spo2, triggered, latency in series_4300:
        entry: dict[str, Any] = {
            "event_type": "telemetry",
            "device_id": "esp32-vl-4300m",
            "spo2": spo2,
            "heart_rate": 85,
            "pressure_hpa": 593.0,
            "estimated_altitude_m": 4302.0,
            "battery_pct": 79.0,
            "timestamp": (base + timedelta(seconds=offset)).isoformat(),
            "alert_triggered": triggered,
            "notification_channel": "twilio_whatsapp_mock" if triggered else None,
            "notification_status": "MOCKED" if triggered else None,
        }
        if latency is not None:
            entry["detection_latency_s"] = latency
        records.append(entry)

    with output_path.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec) + "\n")

    return output_path
