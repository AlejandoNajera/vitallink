from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import random
import sys
import time
from typing import Any

import httpx


@dataclass(frozen=True)
class PhaseConfig:
    code: str
    label: str
    duration_s: int
    pressure_hpa: float
    temperature_c: float
    humidity_pct: float
    spo2_start: float
    spo2_end: float
    hr_min: int
    hr_max: int
    noise_std: float


PHASES: dict[str, PhaseConfig] = {
    "A": PhaseConfig(
        code="A",
        label="Costa (150 m s. n. m. — normal)",
        duration_s=20,
        pressure_hpa=995.0,
        temperature_c=23.5,
        humidity_pct=68.0,
        spo2_start=98.2,
        spo2_end=97.6,
        hr_min=70,
        hr_max=78,
        noise_std=0.4,
    ),
    "B": PhaseConfig(
        code="B",
        label="Altura andina (3,400 m s. n. m. — normal aclimatado)",
        duration_s=25,
        pressure_hpa=670.0,
        temperature_c=12.0,
        humidity_pct=49.0,
        spo2_start=92.5,
        spo2_end=91.4,
        hr_min=80,
        hr_max=88,
        noise_std=0.4,
    ),
    "C": PhaseConfig(
        code="C",
        label="Alta montaña (4,300 m s. n. m. — hipoxia silenciosa sostenida)",
        duration_s=30,
        pressure_hpa=595.0,
        temperature_c=5.5,
        humidity_pct=44.0,
        spo2_start=88.0,
        spo2_end=75.5,
        hr_min=82,
        hr_max=88,
        noise_std=0.35,
    ),
}


def generate_phase_payloads(
    phase_code: str,
    device_id: str = "VL-DEMO-01",
    interval_s: float = 2.0,
    start_time: datetime | None = None,
    battery_start: float = 95.0,
    seed: int = 42,
) -> list[dict[str, Any]]:
    """Genera payloads sintéticos conformes al esquema TelemetryIn del backend."""
    code = phase_code.upper()
    if code not in PHASES:
        raise ValueError(f"Fase inválida: {phase_code}. Usa A, B o C.")

    cfg = PHASES[code]
    rng = random.Random(seed + ord(code))
    steps = max(1, int(round(cfg.duration_s / interval_s)))
    base_ts = start_time or datetime.now(timezone.utc)
    payloads: list[dict[str, Any]] = []

    for idx in range(steps):
        progress = idx / max(1, steps - 1)
        linear_spo2 = cfg.spo2_start + (cfg.spo2_end - cfg.spo2_start) * progress
        noisy_spo2 = linear_spo2 + rng.uniform(-cfg.noise_std, cfg.noise_std)

        if code == "A":
            spo2 = max(97.0, min(99.0, noisy_spo2))
        elif code == "B":
            spo2 = max(91.0, min(93.0, noisy_spo2))
        else:
            spo2 = max(75.0, min(88.5, noisy_spo2))

        pressure = round(cfg.pressure_hpa + rng.uniform(-0.6, 0.6), 1)
        heart_rate = rng.randint(cfg.hr_min, cfg.hr_max)
        battery = max(10.0, round(battery_start - idx * 0.15, 1))
        ts = base_ts + timedelta(seconds=idx * interval_s)

        payloads.append(
            {
                "device_id": device_id,
                "spo2": round(spo2, 1),
                "heart_rate": heart_rate,
                "pressure_hpa": pressure,
                "temperature_c": round(cfg.temperature_c + rng.uniform(-0.3, 0.3), 1),
                "humidity_pct": round(cfg.humidity_pct + rng.uniform(-1.0, 1.0), 1),
                "battery_pct": battery,
                "timestamp": ts.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
                "firmware_version": "0.1.0-sim",
            }
        )

    return payloads


def generate_demo_sequence(
    phase: str = "all",
    device_id: str = "VL-DEMO-01",
    interval_s: float = 2.0,
    start_time: datetime | None = None,
    seed: int = 42,
) -> list[tuple[str, dict[str, Any]]]:
    selected = ["A", "B", "C"] if phase.lower() == "all" else [phase.upper()]
    cursor_ts = start_time or datetime.now(timezone.utc)
    battery = 95.0
    sequence: list[tuple[str, dict[str, Any]]] = []

    for code in selected:
        batch = generate_phase_payloads(
            phase_code=code,
            device_id=device_id,
            interval_s=interval_s,
            start_time=cursor_ts,
            battery_start=battery,
            seed=seed,
        )
        for item in batch:
            sequence.append((code, item))
        cursor_ts += timedelta(seconds=len(batch) * interval_s)
        battery = max(10.0, battery - len(batch) * 0.15)

    return sequence


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="live_simulator",
        description="Simulador interactivo de telemetría ESP32-WROOM para VitalLink.",
    )
    parser.add_argument(
        "--phase",
        choices=["all", "A", "B", "C", "a", "b", "c"],
        default="all",
        help="Fase a ejecutar: all (A->B->C), A (150m), B (3400m) o C (4300m hipoxia).",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=2.0,
        help="Intervalo en segundos entre envíos HTTP POST (por defecto: 2.0 s).",
    )
    parser.add_argument(
        "--url",
        default="http://127.0.0.1:8000/api/v1/telemetry",
        help="URL del endpoint POST /api/v1/telemetry.",
    )
    parser.add_argument(
        "--device-id",
        default="VL-DEMO-01",
        help="Identificador del dispositivo de prueba (por defecto: VL-DEMO-01).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Semilla aleatoria para reproducibilidad.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    sequence = generate_demo_sequence(
        phase=args.phase,
        device_id=args.device_id,
        interval_s=args.interval,
        start_time=datetime.now(timezone.utc),
        seed=args.seed,
    )

    print(
        f"[VitalLink Simulator] Dispositivo={args.device_id} | Destino={args.url} | "
        f"Fase={args.phase.upper()} | Intervalo={args.interval}s ({len(sequence)} paquetes)"
    )

    current_phase: str | None = None
    with httpx.Client(timeout=5.0) as client:
        for idx, (phase_code, payload) in enumerate(sequence, start=1):
            if phase_code != current_phase:
                current_phase = phase_code
                print(f"\n=== FASE {phase_code}: {PHASES[phase_code].label} ===")

            # Actualiza timestamp al instante real de envío para la demo en vivo
            payload["timestamp"] = (
                datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            )

            try:
                res = client.post(args.url, json=payload)
                res.raise_for_status()
                body = res.json()
                reading = body["reading"]
                evaluation = body["evaluation"]
                alert = body.get("alert")

                alert_info = "Sin alerta"
                if alert:
                    alert_info = (
                        f"ALERTA {alert['severity']} ({alert['alert_type']}) | "
                        f"latencia={alert['detection_latency_s']}s | "
                        f"Twilio={alert['notification_status']} ({alert['notification_sid']})"
                    )

                print(
                    f"[{idx:02d}/{len(sequence)}] SpO2={reading['spo2']:4.1f}% | "
                    f"FC={reading['heart_rate']:3d} bpm | "
                    f"P={reading['pressure_hpa']:5.1f} hPa (~{reading['estimated_altitude_m']:4.0f} m) | "
                    f"Umbral<{evaluation['spo2_warning_threshold']:.0f}% | {alert_info}"
                )
            except httpx.HTTPError as exc:
                print(f"[{idx:02d}/{len(sequence)}] ERROR HTTP: {exc}", file=sys.stderr)

            if idx < len(sequence):
                time.sleep(args.interval)

    print("\n[VitalLink Simulator] Simulación finalizada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
