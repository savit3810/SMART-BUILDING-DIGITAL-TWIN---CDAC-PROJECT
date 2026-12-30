from typing import List, Optional
from sqlalchemy import Boolean, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base, TimestampMixin


class Equipment(Base, TimestampMixin):
    __tablename__ = "equipment"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    equipment_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)  # hvac, lighting, plug_load, server_rack, av_system
    rated_power_kw: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    standby_power_kw: Mapped[float] = mapped_column(Float, default=0.05, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="OFF", nullable=False)  # ON, OFF, STANDBY, FAULT
    is_controllable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    room: Mapped["Room"] = relationship("Room", back_populates="equipment")
    readings: Mapped[List["EquipmentReading"]] = relationship(
        "EquipmentReading", back_populates="equipment", cascade="all, delete-orphan"
    )

    __table_args__ = (Index("ix_equipment_room_type", "room_id", "equipment_type"),)


class Schedule(Base, TimestampMixin):
    __tablename__ = "schedules"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    day_of_week: Mapped[str] = mapped_column(String(20), default="weekday", nullable=False)  # weekday, weekend, all
    start_hour: Mapped[int] = mapped_column(Integer, default=8, nullable=False)
    end_hour: Mapped[int] = mapped_column(Integer, default=18, nullable=False)
    expected_occupancy_ratio: Mapped[float] = mapped_column(Float, default=0.75, nullable=False)
    hvac_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    lighting_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    target_temp_c: Mapped[float] = mapped_column(Float, default=22.5, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    room: Mapped["Room"] = relationship("Room", back_populates="schedules")
