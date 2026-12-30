from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.middleware.auth import require_admin, require_operator_or_admin
from app.models import Building, Equipment, Floor, Room, Scenario, Schedule, User
from app.schemas.building import (
    BuildingCreate,
    BuildingResponse,
    BuildingUpdate,
    EquipmentResponse,
    EquipmentUpdate,
    FloorCreate,
    FloorResponse,
    FloorUpdate,
    RoomCreate,
    RoomResponse,
    RoomUpdate,
)
from app.schemas.telemetry import ScenarioResponse

router = APIRouter(prefix="/api", tags=["Building & Asset Management"])


# --- Buildings ---
@router.get("/buildings", response_model=list[BuildingResponse])
def list_buildings(db: Session = Depends(get_db)):
    return db.query(Building).order_by(Building.id).all()


@router.post("/buildings", response_model=BuildingResponse, status_code=status.HTTP_201_CREATED)
def create_building(
    payload: BuildingCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    building = Building(**payload.model_dump())
    db.add(building)
    db.commit()
    db.refresh(building)
    return building


@router.put("/buildings/{building_id}", response_model=BuildingResponse)
def update_building(
    building_id: int,
    payload: BuildingUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    building = db.query(Building).filter(Building.id == building_id).first()
    if not building:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Building not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(building, key, value)
    db.commit()
    db.refresh(building)
    return building


# --- Floors ---
@router.get("/floors", response_model=list[FloorResponse])
def list_floors(building_id: int | None = Query(default=None), db: Session = Depends(get_db)):
    query = db.query(Floor)
    if building_id is not None:
        query = query.filter(Floor.building_id == building_id)
    return query.order_by(Floor.floor_number).all()


@router.post("/floors", response_model=FloorResponse, status_code=status.HTTP_201_CREATED)
def create_floor(
    payload: FloorCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    building = db.query(Building).filter(Building.id == payload.building_id).first()
    if not building:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Building not found")
    floor = Floor(**payload.model_dump())
    db.add(floor)
    db.flush()
    building.total_floors = db.query(Floor).filter(Floor.building_id == building.id).count()
    db.commit()
    db.refresh(floor)
    return floor


@router.put("/floors/{floor_id}", response_model=FloorResponse)
def update_floor(
    floor_id: int,
    payload: FloorUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    floor = db.query(Floor).filter(Floor.id == floor_id).first()
    if not floor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Floor not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(floor, key, value)
    db.commit()
    db.refresh(floor)
    return floor


# --- Rooms ---
@router.get("/rooms", response_model=list[RoomResponse])
def list_rooms(
    floor_id: int | None = Query(default=None),
    room_type: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Room).options(joinedload(Room.equipment))
    if floor_id is not None:
        query = query.filter(Room.floor_id == floor_id)
    if room_type is not None:
        query = query.filter(Room.room_type == room_type)
    return query.order_by(Room.id).all()


@router.get("/rooms/{room_id}", response_model=RoomResponse)
def get_room(room_id: int, db: Session = Depends(get_db)):
    room = db.query(Room).options(joinedload(Room.equipment)).filter(Room.id == room_id).first()
    if not room:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Room not found")
    return room


@router.post("/rooms", response_model=RoomResponse, status_code=status.HTTP_201_CREATED)
def create_room(
    payload: RoomCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    floor = db.query(Floor).filter(Floor.id == payload.floor_id).first()
    if not floor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Floor not found")
    room = Room(**payload.model_dump())
    room.status = "utility" if room.room_type == "utility" else "available"
    db.add(room)
    db.commit()
    db.refresh(room)
    return room


@router.put("/rooms/{room_id}", response_model=RoomResponse)
def update_room(
    room_id: int,
    payload: RoomUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_operator_or_admin),
):
    room = db.query(Room).options(joinedload(Room.equipment)).filter(Room.id == room_id).first()
    if not room:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Room not found")

    updates = payload.model_dump(exclude_unset=True)
    for key, value in updates.items():
        setattr(room, key, value)

    # Synchronize equipment if light/ac manually toggled
    if "light_status" in updates:
        for eq in room.equipment:
            if eq.equipment_type == "lighting":
                eq.status = updates["light_status"]
    if "ac_status" in updates:
        for eq in room.equipment:
            if eq.equipment_type == "hvac":
                eq.status = updates["ac_status"]

    # Recompute current power & status
    total_pw = 0.0
    for eq in room.equipment:
        if eq.status == "ON":
            total_pw += float(eq.rated_power_kw)
        elif eq.status == "STANDBY":
            total_pw += float(eq.standby_power_kw)
    if room.equipment:
        room.current_power_kw = round(total_pw, 3)

    if room.current_occupancy > room.capacity or (room.current_occupancy == 0 and room.room_type != "utility" and (room.ac_status == "ON" or room.light_status == "ON")):
        room.status = "attention"
    elif room.room_type == "utility":
        room.status = "utility"
    elif room.current_occupancy > 0:
        room.status = "occupied"
    else:
        room.status = "available"

    db.commit()
    db.refresh(room)
    return room


@router.delete("/rooms/{room_id}", status_code=status.HTTP_200_OK)
def delete_room(
    room_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    room = db.query(Room).filter(Room.id == room_id).first()
    if not room:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Room not found")
    db.delete(room)
    db.commit()
    return {"deleted": True, "room_id": room_id}


# --- Equipment, Schedules & Scenarios ---
@router.get("/equipment", response_model=list[EquipmentResponse])
def list_equipment(room_id: int | None = Query(default=None), db: Session = Depends(get_db)):
    query = db.query(Equipment)
    if room_id is not None:
        query = query.filter(Equipment.room_id == room_id)
    return query.order_by(Equipment.room_id, Equipment.id).all()


@router.put("/equipment/{equipment_id}", response_model=EquipmentResponse)
def update_equipment(
    equipment_id: int,
    payload: EquipmentUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_operator_or_admin),
):
    eq = db.query(Equipment).filter(Equipment.id == equipment_id).first()
    if not eq:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(eq, key, value)
    db.commit()
    db.refresh(eq)
    return eq


@router.get("/schedules")
def list_schedules(db: Session = Depends(get_db)):
    schedules = db.query(Schedule).order_by(Schedule.room_id).all()
    return [
        {
            "id": s.id,
            "room_id": s.room_id,
            "name": s.name,
            "day_of_week": s.day_of_week,
            "start_hour": s.start_hour,
            "end_hour": s.end_hour,
            "expected_occupancy_ratio": s.expected_occupancy_ratio,
            "hvac_enabled": s.hvac_enabled,
            "lighting_enabled": s.lighting_enabled,
            "target_temp_c": s.target_temp_c,
        }
        for s in schedules
    ]


@router.get("/scenarios", response_model=list[ScenarioResponse])
def list_scenarios(db: Session = Depends(get_db)):
    return db.query(Scenario).order_by(Scenario.id).all()
