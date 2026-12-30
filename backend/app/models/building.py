from typing import List, Optional
from sqlalchemy import Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base, TimestampMixin


class Building(Base, TimestampMixin):
    __tablename__ = "buildings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    address: Mapped[str] = mapped_column(String(300), default="Tech Park Campus, Block A", nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    total_floors: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    electricity_tariff: Mapped[float] = mapped_column(Float, default=0.18, nullable=False)
    comfort_temp_min: Mapped[float] = mapped_column(Float, default=20.0, nullable=False)
    comfort_temp_max: Mapped[float] = mapped_column(Float, default=25.5, nullable=False)

    floors: Mapped[List["Floor"]] = relationship(
        "Floor", back_populates="building", cascade="all, delete-orphan", order_by="Floor.floor_number"
    )
    energy_readings: Mapped[List["EnergyReading"]] = relationship(
        "EnergyReading", back_populates="building", cascade="all, delete-orphan"
    )


class Floor(Base, TimestampMixin):
    __tablename__ = "floors"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False, index=True)
    floor_number: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    area_sqm: Mapped[float] = mapped_column(Float, default=420.0, nullable=False)
    elevation_m: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    building: Mapped["Building"] = relationship("Building", back_populates="floors")
    rooms: Mapped[List["Room"]] = relationship(
        "Room", back_populates="floor", cascade="all, delete-orphan", order_by="Room.id"
    )

    __table_args__ = (Index("ix_floors_building_number", "building_id", "floor_number", unique=True),)


class Room(Base, TimestampMixin):
    __tablename__ = "rooms"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    floor_id: Mapped[int] = mapped_column(ForeignKey("floors.id", ondelete="CASCADE"), nullable=False, index=True)
    room_code: Mapped[str] = mapped_column(String(40), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    room_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)  # office, meeting, training, utility
    capacity: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    area_sqm: Mapped[float] = mapped_column(Float, default=80.0, nullable=False)

    # 3D architectural layout coordinates (meters relative to floor center)
    pos_x: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    pos_z: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    width: Mapped[float] = mapped_column(Float, default=8.0, nullable=False)
    depth: Mapped[float] = mapped_column(Float, default=6.0, nullable=False)

    # Latest snapshot fields synchronized with simulation
    current_occupancy: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    current_temperature: Mapped[float] = mapped_column(Float, default=22.5, nullable=False)
    light_status: Mapped[str] = mapped_column(String(20), default="OFF", nullable=False)
    ac_status: Mapped[str] = mapped_column(String(20), default="OFF", nullable=False)
    current_power_kw: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="available", nullable=False, index=True)

    floor: Mapped["Floor"] = relationship("Floor", back_populates="rooms")
    equipment: Mapped[List["Equipment"]] = relationship(
        "Equipment", back_populates="room", cascade="all, delete-orphan"
    )
    schedules: Mapped[List["Schedule"]] = relationship(
        "Schedule", back_populates="room", cascade="all, delete-orphan"
    )
    readings: Mapped[List["RoomReading"]] = relationship(
        "RoomReading", back_populates="room", cascade="all, delete-orphan"
    )
    alerts: Mapped[List["Alert"]] = relationship(
        "Alert", back_populates="room", cascade="all, delete-orphan"
    )
