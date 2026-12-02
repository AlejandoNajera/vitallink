from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class AltitudeThresholds:
    altitude_band: str
    spo2_warning_threshold: float
    spo2_critical_threshold: float


def ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def estimate_altitude_m(pressure_hpa: float, sea_level_hpa: float = 1013.25) -> float:
    """Estima altitud barométrica (m s. n. m.) desde presión BMP280 (fórmula ISA)."""
    ratio = max(pressure_hpa, 1.0) / sea_level_hpa
    altitude = 44330.0 * (1.0 - (ratio ** 0.190295))
    return round(altitude, 1)


def get_dynamic_thresholds(altitude_m: float) -> AltitudeThresholds:
    """Umbrales dinámicos de SpO2 ajustados por banda altitudinal."""
    if altitude_m < 1500.0:
        return AltitudeThresholds(
            altitude_band="low",
            spo2_warning_threshold=94.0,
            spo2_critical_threshold=90.0,
        )
    if altitude_m < 3000.0:
        return AltitudeThresholds(
            altitude_band="moderate",
            spo2_warning_threshold=90.0,
            spo2_critical_threshold=86.0,
        )
    if altitude_m < 3900.0:
        return AltitudeThresholds(
            altitude_band="high",
            spo2_warning_threshold=86.0,
            spo2_critical_threshold=82.0,
        )
    return AltitudeThresholds(
        altitude_band="very_high",
        spo2_warning_threshold=81.0,
        spo2_critical_threshold=77.0,
    )


def evaluate_hypoxia_severity(spo2: float, thresholds: AltitudeThresholds) -> str | None:
    if spo2 < thresholds.spo2_critical_threshold:
        return "CRITICAL"
    if spo2 < thresholds.spo2_warning_threshold:
        return "WARNING"
    return None


def is_recovered_with_hysteresis(
    spo2: float,
    thresholds: AltitudeThresholds,
    hysteresis_pct: float = 2.0,
) -> bool:
    """Requiere superar umbral + histéresis para cerrar episodio y evitar oscilaciones."""
    return spo2 >= (thresholds.spo2_warning_threshold + hysteresis_pct)
