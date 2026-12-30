from datetime import datetime
from typing import Optional
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base, TimestampMixin, utc_now


class SimulationRun(Base, TimestampMixin):
    __tablename__ = "simulation_runs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    scenario_id: Mapped[Optional[int]] = mapped_column(ForeignKey("scenarios.id", ondelete="SET NULL"), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(30), default="idle", nullable=False, index=True)  # idle, running, paused, completed
    speed_multiplier: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    seed: Mapped[int] = mapped_column(Integer, default=42, nullable=False)
    simulated_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    total_ticks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)

    scenario: Mapped[Optional["Scenario"]] = relationship("Scenario", back_populates="simulation_runs")


class RoomReading(Base):
    __tablename__ = "room_readings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    simulation_run_id: Mapped[Optional[int]] = mapped_column(ForeignKey("simulation_runs.id", ondelete="CASCADE"), nullable=True, index=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    simulated_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    occupancy: Mapped[int] = mapped_column(Integer, nullable=False)
    temperature: Mapped[float] = mapped_column(Float, nullable=False)
    light_status: Mapped[str] = mapped_column(String(20), nullable=False)
    ac_status: Mapped[str] = mapped_column(String(20), nullable=False)
    power_kw: Mapped[float] = mapped_column(Float, nullable=False)
    room_status: Mapped[str] = mapped_column(String(30), nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    room: Mapped["Room"] = relationship("Room", back_populates="readings")

    __table_args__ = (Index("ix_room_readings_room_sim_time", "room_id", "simulated_time"),)


class EquipmentReading(Base):
    __tablename__ = "equipment_readings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    simulation_run_id: Mapped[Optional[int]] = mapped_column(ForeignKey("simulation_runs.id", ondelete="CASCADE"), nullable=True, index=True)
    equipment_id: Mapped[int] = mapped_column(ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    simulated_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    power_kw: Mapped[float] = mapped_column(Float, nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    equipment: Mapped["Equipment"] = relationship("Equipment", back_populates="readings")


class EnergyReading(Base):
    __tablename__ = "energy_readings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    simulation_run_id: Mapped[Optional[int]] = mapped_column(ForeignKey("simulation_runs.id", ondelete="CASCADE"), nullable=True, index=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False, index=True)
    floor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("floors.id", ondelete="CASCADE"), nullable=True, index=True)
    room_id: Mapped[Optional[int]] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"), nullable=True, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    simulated_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    power_kw: Mapped[float] = mapped_column(Float, nullable=False)
    energy_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    cost_usd: Mapped[float] = mapped_column(Float, nullable=False)
    strategy: Mapped[str] = mapped_column(String(40), default="simulated_live", nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    building: Mapped["Building"] = relationship("Building", back_populates="energy_readings")
