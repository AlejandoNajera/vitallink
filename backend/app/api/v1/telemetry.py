from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.schemas.telemetry import TelemetryIn, TelemetryIngestResponse
from app.services.notifier import AlertNotifier, get_notifier
from app.services.telemetry_service import ingest_telemetry

router = APIRouter(prefix="/telemetry", tags=["telemetry"])


@router.post(
    "",
    response_model=TelemetryIngestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingesta de telemetría JSON desde ESP32-WROOM",
)
def post_telemetry(
    payload: TelemetryIn,
    db: Session = Depends(get_db),
    notifier: AlertNotifier = Depends(get_notifier),
    settings: Settings = Depends(get_settings),
) -> TelemetryIngestResponse:
    return ingest_telemetry(db=db, payload=payload, notifier=notifier, settings=settings)
