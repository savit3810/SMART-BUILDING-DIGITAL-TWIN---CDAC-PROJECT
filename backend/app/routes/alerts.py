from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.middleware.auth import require_operator_or_admin
from app.models import Alert, Floor, Room, User
from app.schemas.telemetry import AlertUpdate

router = APIRouter(prefix="/api/alerts", tags=["Alerts & Notifications"])


@router.get("")
def list_alerts(
    status_filter: str | None = Query(default=None, alias="status"),
    severity: str | None = Query(default=None),
    floor_number: int | None = Query(default=None),
    alert_type: str | None = Query(default=None),
    sort_by: str = Query(default="newest"),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(Alert).options(joinedload(Alert.room).joinedload(Room.floor))
    if status_filter:
        query = query.filter(Alert.status == status_filter)
    if severity:
        query = query.filter(Alert.severity == severity)
    if alert_type:
        query = query.filter(Alert.alert_type == alert_type)
    if floor_number is not None:
        query = query.join(Floor, Alert.floor_id == Floor.id).filter(Floor.floor_number == floor_number)

    if sort_by == "oldest":
        query = query.order_by(Alert.id.asc())
    elif sort_by == "severity":
        query = query.order_by(Alert.severity.asc(), Alert.id.desc())
    else:
        query = query.order_by(Alert.id.desc())

    alerts = query.limit(limit).all()
    return {
        "is_simulated": True,
        "count": len(alerts),
        "alerts": [
            {
                "id": a.id,
                "room_id": a.room_id,
                "room_name": a.room.name if a.room else "Unknown",
                "room_code": a.room.room_code if a.room else None,
                "floor_id": a.floor_id,
                "floor_number": a.room.floor.floor_number if a.room and a.room.floor else None,
                "equipment_id": a.equipment_id,
                "alert_type": a.alert_type,
                "severity": a.severity,
                "title": a.title,
                "description": a.description,
                "status": a.status,
                "simulated_time": a.simulated_time.isoformat(),
                "created_at": a.created_at.isoformat(),
                "resolved_at": a.resolved_at.isoformat() if a.resolved_at else None,
                "is_simulated": a.is_simulated,
            }
            for a in alerts
        ],
    }


@router.put("/{alert_id}")
def update_alert_status(
    alert_id: int,
    payload: AlertUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_operator_or_admin),
):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")
    alert.status = payload.status
    if payload.status == "resolved":
        alert.resolved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(alert)
    return {
        "id": alert.id,
        "status": alert.status,
        "resolved_at": alert.resolved_at.isoformat() if alert.resolved_at else None,
    }
