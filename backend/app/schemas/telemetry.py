from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TelemetryIn(BaseModel):
    """Contrato JSON de ingesta desde ESP32-WROOM (MAX30102 + AHT20+BMP280 + TP4056)."""

    device_id: str = Field(
        ...,
        min_length=3,
        max_length=64,
        pattern=r"^[a-zA-Z0-9_-]+$",
        examples=["esp32-vl-001"],
    )
    spo2: float = Field(..., ge=50.0, le=100.0, description="Saturación de oxígeno (%) del MAX30102")
    heart_rate: int = Field(..., ge=25, le=240, description="Frecuencia cardíaca (bpm) del MAX30102")
    pressure_hpa: float = Field(
        ..., ge=300.0, le=1100.0, description="Presión barométrica (hPa) del BMP280"
    )
    temperature_c: float = Field(
        ..., ge=-40.0, le=85.0, description="Temperatura ambiente (°C) del AHT20"
    )
    humidity_pct: float = Field(
        ..., ge=0.0, le=100.0, description="Humedad relativa (%) del AHT20"
    )
    battery_pct: float = Field(
        ..., ge=0.0, le=100.0, description="Nivel de batería LiPo 2000mAh (%)"
    )
    timestamp: datetime | None = Field(
        default=None, description="Marca temporal ISO-8601 UTC; si se omite se usa UTC del servidor"
    )
    firmware_version: str | None = Field(default=None, max_length=32)

    @field_validator("timestamp")
    @classmethod
    def normalize_timestamp(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class TelemetryReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: str
    spo2: float
    heart_rate: int
    pressure_hpa: float
    temperature_c: float
    humidity_pct: float
    estimated_altitude_m: float
    battery_pct: float
    timestamp: datetime


class EvaluationOut(BaseModel):
    altitude_band: str
    spo2_warning_threshold: float
    spo2_critical_threshold: float
    is_hypoxic_reading: bool
    alert_triggered: bool


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: str
    reading_id: int
    alert_type: str
    severity: str
    status: str
    spo2_observed: float
    spo2_threshold: float
    estimated_altitude_m: float
    detection_latency_s: float
    message: str
    notification_channel: str
    notification_status: str
    notification_sid: str | None
    triggered_at: datetime


class TelemetryIngestResponse(BaseModel):
    reading: TelemetryReadingOut
    evaluation: EvaluationOut
    alert: AlertOut | None = None


class DeviceLatestOut(BaseModel):
    device_id: str
    name: str | None
    firmware_version: str | None
    is_active: bool
    last_seen_at: datetime | None
    latest_reading: TelemetryReadingOut | None
    open_alerts_count: int
