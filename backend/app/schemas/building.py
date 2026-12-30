from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class BuildingBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    code: str = Field(..., min_length=2, max_length=50)
    address: str = Field(default="CDAC Smart Campus", max_length=300)
    description: Optional[str] = None
    total_floors: int = Field(default=3, ge=1, le=50)
    electricity_tariff: float = Field(default=0.18, ge=0.01, le=10.0)
    comfort_temp_min: float = Field(default=20.0, ge=10.0, le=30.0)
    comfort_temp_max: float = Field(default=25.5, ge=15.0, le=35.0)


class BuildingCreate(BuildingBase):
    pass


class BuildingUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    address: Optional[str] = Field(default=None, max_length=300)
    description: Optional[str] = None
    electricity_tariff: Optional[float] = Field(default=None, ge=0.01, le=10.0)
    comfort_temp_min: Optional[float] = Field(default=None, ge=10.0, le=30.0)
    comfort_temp_max: Optional[float] = Field(default=None, ge=15.0, le=35.0)


class BuildingResponse(BuildingBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class FloorBase(BaseModel):
    building_id: int
    floor_number: int = Field(..., ge=0, le=100)
    name: str = Field(..., min_length=2, max_length=120)
    area_sqm: float = Field(default=440.0, gt=0)
    elevation_m: float = Field(default=0.0, ge=0)


class FloorCreate(FloorBase):
    pass


class FloorUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    area_sqm: Optional[float] = Field(default=None, gt=0)
    elevation_m: Optional[float] = Field(default=None, ge=0)


class FloorResponse(FloorBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class EquipmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_id: int
    name: str
    equipment_type: str
    rated_power_kw: float
    standby_power_kw: float
    status: str
    is_controllable: bool


class EquipmentUpdate(BaseModel):
    status: Optional[str] = Field(default=None, pattern="^(ON|OFF|STANDBY|FAULT)$")
    rated_power_kw: Optional[float] = Field(default=None, gt=0)


class RoomBase(BaseModel):
    floor_id: int
    room_code: str = Field(..., min_length=2, max_length=40)
    name: str = Field(..., min_length=2, max_length=150)
    room_type: str = Field(..., pattern="^(office|meeting|training|utility)$")
    capacity: int = Field(..., ge=1, le=500)
    area_sqm: float = Field(default=80.0, gt=0)
    pos_x: float = 0.0
    pos_z: float = 0.0
    width: float = Field(default=9.0, gt=1.0)
    depth: float = Field(default=7.0, gt=1.0)


class RoomCreate(RoomBase):
    pass


class RoomUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    room_type: Optional[str] = Field(default=None, pattern="^(office|meeting|training|utility)$")
    capacity: Optional[int] = Field(default=None, ge=1, le=500)
    area_sqm: Optional[float] = Field(default=None, gt=0)
    current_occupancy: Optional[int] = Field(default=None, ge=0)
    current_temperature: Optional[float] = Field(default=None, ge=10.0, le=45.0)
    light_status: Optional[str] = Field(default=None, pattern="^(ON|OFF)$")
    ac_status: Optional[str] = Field(default=None, pattern="^(ON|OFF|STANDBY|FAULT)$")


class RoomResponse(RoomBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    current_occupancy: int
    current_temperature: float
    light_status: str
    ac_status: str
    current_power_kw: float
    status: str
    equipment: list[EquipmentResponse] = []
    created_at: datetime
    updated_at: datetime
