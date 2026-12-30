from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.models import Floor, Room, RoomReading
from app.services.analytics_service import AnalyticsService
from app.simulation.controller import simulation_controller

router = APIRouter(prefix="/api", tags=["Telemetry & Energy"])


@router.get("/telemetry/latest")
def get_latest_telemetry(db: Session = Depends(get_db)):
    return simulation_controller.build_telemetry_payload(db, new_alerts=[])


@router.get("/telemetry/history")
def get_telemetry_history(
    room_id: int | None = Query(default=None),
    limit: int = Query(default=120, ge=1, le=2000),
    db: Session = Depends(get_db),
):
    query = db.query(RoomReading).options(joinedload(RoomReading.room).joinedload(Room.floor))
    if room_id is not None:
        query = query.filter(RoomReading.room_id == room_id)
    rows = query.order_by(RoomReading.id.desc()).limit(limit).all()
    rows.reverse()

    return {
        "is_simulated": True,
        "data_source": "simulated",
        "count": len(rows),
        "readings": [
            {
                "id": r.id,
                "room_id": r.room_id,
                "room_code": r.room.room_code if r.room else None,
                "room_name": r.room.name if r.room else None,
                "floor_number": r.room.floor.floor_number if r.room and r.room.floor else None,
                "timestamp": r.timestamp.isoformat(),
                "simulated_time": r.simulated_time.isoformat(),
                "occupancy": r.occupancy,
                "temperature": r.temperature,
                "light_status": r.light_status,
                "ac_status": r.ac_status,
                "power_kw": r.power_kw,
                "room_status": r.room_status,
                "is_simulated": r.is_simulated,
            }
            for r in rows
        ],
    }


@router.get("/energy/summary")
def get_energy_summary(db: Session = Depends(get_db)):
    return AnalyticsService.get_energy_summary(db)


@router.get("/energy/floor-wise")
def get_floor_wise_energy(db: Session = Depends(get_db)):
    return AnalyticsService.get_floor_wise_energy(db)


@router.get("/energy/room-wise")
def get_room_wise_energy(db: Session = Depends(get_db)):
    return AnalyticsService.get_room_wise_energy(db)


@router.get("/energy/equipment-wise")
def get_equipment_wise_energy(db: Session = Depends(get_db)):
    return AnalyticsService.get_equipment_wise_energy(db)
