from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.telemetry import Alert
from app.schemas.telemetry import AlertOut

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get(
    "",
    response_model=list[AlertOut],
    summary="Lista alertas de hipoxia silenciosa con filtros opcionales",
)
def list_alerts(
    device_id: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    severity: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[AlertOut]:
    stmt = select(Alert)
    if device_id:
        stmt = stmt.where(Alert.device_id == device_id)
    if status_filter:
        stmt = stmt.where(Alert.status == status_filter)
    if severity:
        stmt = stmt.where(Alert.severity == severity)

    stmt = stmt.order_by(desc(Alert.triggered_at), desc(Alert.id)).offset(offset).limit(limit)
    alerts = list(db.scalars(stmt))
    return [AlertOut.model_validate(alert) for alert in alerts]
