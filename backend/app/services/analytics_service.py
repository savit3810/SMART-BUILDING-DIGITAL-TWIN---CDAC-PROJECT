from typing import Any
import pandas as pd
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Alert,
    Building,
    EnergyReading,
    Equipment,
    Floor,
    Room,
    RoomReading,
)


class AnalyticsService:
    """Computes energy, occupancy, and report summaries using Pandas."""

    @staticmethod
    def get_energy_summary(db: Session) -> dict[str, Any]:
        building = db.query(Building).first()
        tariff = building.electricity_tariff if building else 0.18

        rooms = db.query(Room).options(joinedload(Room.equipment), joinedload(Room.floor)).all()
        current_power_kw = round(sum(float(r.current_power_kw) for r in rooms), 3)

        readings = db.query(EnergyReading).all()
        if readings:
            df = pd.DataFrame(
                [
                    {
                        "simulated_time": r.simulated_time,
                        "power_kw": r.power_kw,
                        "energy_kwh": r.energy_kwh,
                        "cost_usd": r.cost_usd,
                    }
                    for r in readings
                ]
            )
            total_energy_kwh = round(float(df["energy_kwh"].sum()), 3)
            total_cost_usd = round(total_energy_kwh * tariff, 2)
            df["hour_label"] = pd.to_datetime(df["simulated_time"]).dt.strftime("%H:00")
            hourly_df = (
                df.groupby("hour_label", as_index=False)
                .agg(energy_kwh=("energy_kwh", "sum"), avg_power_kw=("power_kw", "mean"))
                .sort_values("hour_label")
            )
            hourly_series = [
                {
                    "hour": str(row["hour_label"]),
                    "energy_kwh": round(float(row["energy_kwh"]), 3),
                    "power_kw": round(float(row["avg_power_kw"]), 2),
                }
                for _, row in hourly_df.iterrows()
            ]
        else:
            total_energy_kwh = 0.0
            total_cost_usd = 0.0
            hourly_series = []

        return {
            "is_simulated": True,
            "data_source": "simulated",
            "building_name": building.name if building else "Apex Engineering Tower",
            "electricity_tariff": tariff,
            "current_power_kw": current_power_kw,
            "daily_energy_kwh": total_energy_kwh,
            "estimated_cost_usd": total_cost_usd,
            "hourly_energy": hourly_series,
        }

    @staticmethod
    def get_floor_wise_energy(db: Session) -> list[dict[str, Any]]:
        building = db.query(Building).first()
        tariff = building.electricity_tariff if building else 0.18
        floors = db.query(Floor).options(joinedload(Floor.rooms)).order_by(Floor.floor_number).all()
        readings = db.query(EnergyReading).all()

        energy_by_floor: dict[int, float] = {}
        if readings:
            df = pd.DataFrame([{"floor_id": r.floor_id, "energy_kwh": r.energy_kwh} for r in readings if r.floor_id])
            if not df.empty:
                grouped = df.groupby("floor_id")["energy_kwh"].sum()
                energy_by_floor = {int(k): float(v) for k, v in grouped.items()}

        result = []
        for fl in floors:
            cur_pw = round(sum(float(r.current_power_kw) for r in fl.rooms), 3)
            e_kwh = round(energy_by_floor.get(fl.id, 0.0), 3)
            occ = sum(int(r.current_occupancy) for r in fl.rooms)
            result.append(
                {
                    "floor_id": fl.id,
                    "floor_number": fl.floor_number,
                    "floor_name": fl.name,
                    "current_power_kw": cur_pw,
                    "energy_kwh": e_kwh,
                    "estimated_cost_usd": round(e_kwh * tariff, 2),
                    "total_occupancy": occ,
                    "room_count": len(fl.rooms),
                    "is_simulated": True,
                }
            )
        return result

    @staticmethod
    def get_room_wise_energy(db: Session) -> list[dict[str, Any]]:
        building = db.query(Building).first()
        tariff = building.electricity_tariff if building else 0.18
        rooms = db.query(Room).options(joinedload(Room.floor)).order_by(Room.id).all()
        readings = db.query(EnergyReading).all()

        energy_by_room: dict[int, float] = {}
        if readings:
            df = pd.DataFrame([{"room_id": r.room_id, "energy_kwh": r.energy_kwh} for r in readings if r.room_id])
            if not df.empty:
                grouped = df.groupby("room_id")["energy_kwh"].sum()
                energy_by_room = {int(k): float(v) for k, v in grouped.items()}

        result = []
        for r in rooms:
            e_kwh = round(energy_by_room.get(r.id, 0.0), 3)
            result.append(
                {
                    "room_id": r.id,
                    "room_code": r.room_code,
                    "room_name": r.name,
                    "floor_number": r.floor.floor_number,
                    "room_type": r.room_type,
                    "current_power_kw": round(float(r.current_power_kw), 3),
                    "energy_kwh": e_kwh,
                    "estimated_cost_usd": round(e_kwh * tariff, 2),
                    "occupancy": r.current_occupancy,
                    "status": r.status,
                    "is_simulated": True,
                }
            )
        return result

    @staticmethod
    def get_equipment_wise_energy(db: Session) -> list[dict[str, Any]]:
        equipment_list = db.query(Equipment).all()
        if not equipment_list:
            return []
        rows = []
        for eq in equipment_list:
            active_pw = (
                eq.rated_power_kw
                if eq.status == "ON"
                else (eq.standby_power_kw if eq.status == "STANDBY" else 0.0)
            )
            rows.append(
                {
                    "equipment_type": eq.equipment_type,
                    "status": eq.status,
                    "power_kw": float(active_pw),
                    "rated_power_kw": float(eq.rated_power_kw),
                }
            )
        df = pd.DataFrame(rows)
        grouped = df.groupby("equipment_type", as_index=False).agg(
            unit_count=("equipment_type", "count"),
            active_units=("status", lambda s: int((s == "ON").sum())),
            fault_units=("status", lambda s: int((s == "FAULT").sum())),
            current_power_kw=("power_kw", "sum"),
            total_rated_kw=("rated_power_kw", "sum"),
        )
        return [
            {
                "equipment_type": str(row["equipment_type"]),
                "unit_count": int(row["unit_count"]),
                "active_units": int(row["active_units"]),
                "fault_units": int(row["fault_units"]),
                "current_power_kw": round(float(row["current_power_kw"]), 3),
                "total_rated_kw": round(float(row["total_rated_kw"]), 3),
                "is_simulated": True,
            }
            for _, row in grouped.iterrows()
        ]

    @staticmethod
    def get_energy_report(db: Session) -> dict[str, Any]:
        summary = AnalyticsService.get_energy_summary(db)
        floor_wise = AnalyticsService.get_floor_wise_energy(db)
        room_wise = AnalyticsService.get_room_wise_energy(db)
        equipment_wise = AnalyticsService.get_equipment_wise_energy(db)
        active_alerts = db.query(Alert).filter(Alert.status == "active").count()

        return {
            "report_type": "energy_report",
            "is_simulated": True,
            "data_source": "simulated",
            "summary": summary,
            "floor_wise": floor_wise,
            "room_wise": room_wise,
            "equipment_wise": equipment_wise,
            "active_alerts": active_alerts,
        }

    @staticmethod
    def get_occupancy_report(db: Session) -> dict[str, Any]:
        rooms = (
            db.query(Room)
            .join(Floor)
            .options(joinedload(Room.floor))
            .order_by(Floor.floor_number, Room.id)
            .all()
        )
        readings = db.query(RoomReading).order_by(RoomReading.id.desc()).limit(600).all()

        total_capacity = sum(r.capacity for r in rooms)
        current_occupancy = sum(r.current_occupancy for r in rooms)
        utilization_pct = round((current_occupancy / total_capacity) * 100.0, 2) if total_capacity > 0 else 0.0

        room_stats = []
        avg_occ_by_room: dict[int, float] = {}
        peak_occ_by_room: dict[int, int] = {}

        if readings:
            df = pd.DataFrame(
                [
                    {
                        "room_id": r.room_id,
                        "occupancy": r.occupancy,
                        "temperature": r.temperature,
                        "simulated_time": r.simulated_time,
                    }
                    for r in readings
                ]
            )
            grouped = df.groupby("room_id").agg(avg_occ=("occupancy", "mean"), peak_occ=("occupancy", "max"))
            avg_occ_by_room = {int(idx): round(float(row["avg_occ"]), 2) for idx, row in grouped.iterrows()}
            peak_occ_by_room = {int(idx): int(row["peak_occ"]) for idx, row in grouped.iterrows()}

        for r in rooms:
            room_stats.append(
                {
                    "room_id": r.id,
                    "room_code": r.room_code,
                    "room_name": r.name,
                    "floor_number": r.floor.floor_number,
                    "room_type": r.room_type,
                    "capacity": r.capacity,
                    "current_occupancy": r.current_occupancy,
                    "average_occupancy": avg_occ_by_room.get(r.id, float(r.current_occupancy)),
                    "peak_occupancy": peak_occ_by_room.get(r.id, r.current_occupancy),
                    "utilization_percent": round((r.current_occupancy / r.capacity) * 100.0, 1) if r.capacity > 0 else 0.0,
                }
            )

        return {
            "report_type": "occupancy_report",
            "is_simulated": True,
            "data_source": "simulated",
            "total_capacity": total_capacity,
            "current_occupancy": current_occupancy,
            "building_utilization_percent": utilization_pct,
            "rooms": room_stats,
        }
