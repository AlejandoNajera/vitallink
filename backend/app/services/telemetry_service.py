from datetime import datetime, timezone

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.telemetry import Alert, Device, TelemetryReading
from app.schemas.telemetry import (
    AlertOut,
    EvaluationOut,
    TelemetryIn,
    TelemetryIngestResponse,
    TelemetryReadingOut,
)
from app.services.altitude_algorithm import (
    ensure_utc,
    estimate_altitude_m,
    evaluate_hypoxia_severity,
    get_dynamic_thresholds,
    is_recovered_with_hysteresis,
)
from app.services.notifier import AlertNotifier

SEVERITY_RANK = {"WARNING": 1, "CRITICAL": 2}


def ingest_telemetry(
    db: Session,
    payload: TelemetryIn,
    notifier: AlertNotifier,
    settings: Settings,
) -> TelemetryIngestResponse:
    reading_ts = (
        ensure_utc(payload.timestamp)
        if payload.timestamp is not None
        else datetime.now(timezone.utc)
    )

    device = db.get(Device, payload.device_id)
    if device is None:
        device = Device(
            id=payload.device_id,
            name=f"VitalLink {payload.device_id}",
            firmware_version=payload.firmware_version,
            is_active=True,
            last_seen_at=reading_ts,
        )
        db.add(device)
    else:
        device.last_seen_at = reading_ts
        if payload.firmware_version:
            device.firmware_version = payload.firmware_version

    altitude_m = estimate_altitude_m(
        pressure_hpa=payload.pressure_hpa,
        sea_level_hpa=settings.barometric_sea_level_hpa,
    )
    thresholds = get_dynamic_thresholds(altitude_m)

    reading = TelemetryReading(
        device_id=payload.device_id,
        spo2=payload.spo2,
        heart_rate=payload.heart_rate,
        pressure_hpa=payload.pressure_hpa,
        temperature_c=payload.temperature_c,
        humidity_pct=payload.humidity_pct,
        estimated_altitude_m=altitude_m,
        battery_pct=payload.battery_pct,
        timestamp=reading_ts,
    )
    db.add(reading)
    db.flush()

    severity = evaluate_hypoxia_severity(payload.spo2, thresholds)
    is_hypoxic = severity is not None
    triggered_alert: Alert | None = None

    open_alerts = list(
        db.scalars(
            select(Alert)
            .where(Alert.device_id == payload.device_id, Alert.status == "OPEN")
            .order_by(desc(Alert.triggered_at))
        )
    )

    if not is_hypoxic:
        if open_alerts and is_recovered_with_hysteresis(
            payload.spo2, thresholds, settings.hypoxia_hysteresis_pct
        ):
            for open_alert in open_alerts:
                open_alert.status = "RESOLVED"
    else:
        recent_readings = list(
            db.scalars(
                select(TelemetryReading)
                .where(TelemetryReading.device_id == payload.device_id)
                .order_by(desc(TelemetryReading.timestamp), desc(TelemetryReading.id))
                .limit(settings.hypoxia_min_consecutive_readings + 5)
            )
        )

        consecutive_hypoxic: list[TelemetryReading] = []
        for item in recent_readings:
            item_thresholds = get_dynamic_thresholds(item.estimated_altitude_m)
            if evaluate_hypoxia_severity(item.spo2, item_thresholds) is None:
                break
            delta_s = (reading_ts - ensure_utc(item.timestamp)).total_seconds()
            if delta_s < 0 or delta_s > settings.hypoxia_persistence_window_seconds:
                break
            consecutive_hypoxic.append(item)

        if len(consecutive_hypoxic) >= settings.hypoxia_min_consecutive_readings:
            first_hypoxic_ts = ensure_utc(consecutive_hypoxic[-1].timestamp)
            detection_latency_s = round((reading_ts - first_hypoxic_ts).total_seconds(), 2)

            should_notify = True
            if open_alerts:
                latest_open = open_alerts[0]
                elapsed_since_alert = (
                    reading_ts - ensure_utc(latest_open.triggered_at)
                ).total_seconds()
                is_escalation = SEVERITY_RANK[severity] > SEVERITY_RANK.get(
                    latest_open.severity, 0
                )
                if elapsed_since_alert < settings.alert_cooldown_seconds and not is_escalation:
                    should_notify = False

            if should_notify and detection_latency_s < 60.0:
                applied_threshold = (
                    thresholds.spo2_critical_threshold
                    if severity == "CRITICAL"
                    else thresholds.spo2_warning_threshold
                )
                alert_message = (
                    f"[VitalLink {severity}] Posible hipoxia silenciosa en {payload.device_id}: "
                    f"SpO2={payload.spo2:.1f}% (< {applied_threshold:.1f}%), "
                    f"FC={payload.heart_rate} bpm, altitud={altitude_m:.0f} m "
                    f"(BMP280={payload.pressure_hpa:.1f} hPa), latencia={detection_latency_s:.1f}s."
                )
                notif = notifier.send_whatsapp_alert(body=alert_message)

                triggered_alert = Alert(
                    device_id=payload.device_id,
                    reading_id=reading.id,
                    alert_type="SILENT_HYPOXIA",
                    severity=severity,
                    status="OPEN",
                    spo2_observed=payload.spo2,
                    spo2_threshold=applied_threshold,
                    estimated_altitude_m=altitude_m,
                    detection_latency_s=detection_latency_s,
                    message=alert_message,
                    notification_channel=notif.channel,
                    notification_status=notif.status,
                    notification_sid=notif.sid,
                    triggered_at=reading_ts,
                )
                db.add(triggered_alert)
                db.flush()

    db.commit()
    db.refresh(reading)
    if triggered_alert is not None:
        db.refresh(triggered_alert)

    return TelemetryIngestResponse(
        reading=TelemetryReadingOut.model_validate(reading),
        evaluation=EvaluationOut(
            altitude_band=thresholds.altitude_band,
            spo2_warning_threshold=thresholds.spo2_warning_threshold,
            spo2_critical_threshold=thresholds.spo2_critical_threshold,
            is_hypoxic_reading=is_hypoxic,
            alert_triggered=triggered_alert is not None,
        ),
        alert=AlertOut.model_validate(triggered_alert) if triggered_alert else None,
    )
