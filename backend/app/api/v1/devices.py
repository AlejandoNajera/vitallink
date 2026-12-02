from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.telemetry import Alert, Device, TelemetryReading
from app.schemas.telemetry import DeviceLatestOut, TelemetryReadingOut

router = APIRouter(prefix="/devices", tags=["devices"])


@router.get(
    "/{device_id}/latest",
    response_model=DeviceLatestOut,
    summary="Obtiene el estado y la última lectura de un dispositivo ESP32-WROOM",
)
def get_device_latest(device_id: str, db: Session = Depends(get_db)) -> DeviceLatestOut:
    device = db.get(Device, device_id)
    if device is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device '{device_id}' not found",
        )

    latest_reading = db.scalar(
        select(TelemetryReading)
        .where(TelemetryReading.device_id == device_id)
        .order_by(desc(TelemetryReading.timestamp), desc(TelemetryReading.id))
        .limit(1)
    )

    open_alerts_count = (
        db.scalar(
            select(func.count())
            .select_from(Alert)
            .where(Alert.device_id == device_id, Alert.status == "OPEN")
        )
        or 0
    )

    return DeviceLatestOut(
        device_id=device.id,
        name=device.name,
        firmware_version=device.firmware_version,
        is_active=device.is_active,
        last_seen_at=device.last_seen_at,
        latest_reading=(
            TelemetryReadingOut.model_validate(latest_reading) if latest_reading else None
        ),
        open_alerts_count=open_alerts_count,
    )
