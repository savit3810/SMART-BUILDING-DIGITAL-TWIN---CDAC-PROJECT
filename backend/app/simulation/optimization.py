from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session, joinedload

from app.models import Building, Floor, Room
from app.simulation.energy import EnergyCalculator
from app.simulation.equipment import EquipmentSimulator
from app.simulation.occupancy import OccupancySimulator, ScheduleContext
from app.simulation.temperature import TemperatureSimulator


@dataclass
class OptimizationStrategySummary:
    strategy_name: str
    total_energy_kwh: float
    total_cost_usd: float
    avg_power_kw: float
    peak_power_kw: float
    comfort_violations: int


class EnergyOptimizer:
    """Compares Strategy A (Traditional Fixed-Schedule) vs Strategy B (Occupancy-Aware) using Python simulation."""

    def __init__(self) -> None:
        self.occ_sim = OccupancySimulator()
        self.temp_sim = TemperatureSimulator()
        self.eq_sim = EquipmentSimulator()
        self.energy_calc = EnergyCalculator()

    def run_comparison(
        self,
        db: Session,
        seed: int = 42,
        base_outdoor_temp: float = 20.0,
        peak_outdoor_temp: float = 33.0,
        occupancy_factor: float = 1.0,
    ) -> dict[str, Any]:
        building = db.query(Building).first()
        if not building:
            raise ValueError("No building configured in database")

        rooms = (
            db.query(Room)
            .join(Floor)
            .options(joinedload(Room.equipment), joinedload(Room.schedules), joinedload(Room.floor))
            .filter(Floor.building_id == building.id)
            .all()
        )
        tariff = float(building.electricity_tariff)
        comfort_min = float(building.comfort_temp_min)
        comfort_max = float(building.comfort_temp_max)

        # Simulate 24 hours at 15-minute resolution (96 steps) for fast, exact comparison
        steps = 96
        dt_hours = 0.25
        start_time = datetime(2026, 5, 14, 0, 0, 0, tzinfo=timezone.utc)  # Weekday

        # Pre-generate deterministic occupancy trajectories per room so both strategies serve identical occupant demand
        occ_rng = np.random.default_rng(seed)
        occupancy_matrix: dict[int, list[int]] = {}
        schedule_map: dict[int, ScheduleContext | None] = {}

        for room in rooms:
            sched = room.schedules[0] if room.schedules else None
            ctx = (
                ScheduleContext(
                    start_hour=sched.start_hour,
                    end_hour=sched.end_hour,
                    expected_occupancy_ratio=sched.expected_occupancy_ratio,
                    hvac_enabled=sched.hvac_enabled,
                    lighting_enabled=sched.lighting_enabled,
                    target_temp_c=sched.target_temp_c,
                    day_of_week=sched.day_of_week,
                )
                if sched
                else None
            )
            schedule_map[room.id] = ctx
            prev_occ = 0
            traj: list[int] = []
            for step in range(steps):
                sim_t = start_time + timedelta(hours=step * dt_hours)
                occ = self.occ_sim.compute_occupancy(
                    room_type=room.room_type,
                    capacity=room.capacity,
                    sim_time=sim_t,
                    schedule=ctx,
                    occupancy_factor=occupancy_factor,
                    rng=occ_rng,
                    previous_occupancy=prev_occ,
                )
                traj.append(occ)
                prev_occ = occ
            occupancy_matrix[room.id] = traj

        baseline_records = self._simulate_strategy(
            rooms=rooms,
            occupancy_matrix=occupancy_matrix,
            schedule_map=schedule_map,
            start_time=start_time,
            steps=steps,
            dt_hours=dt_hours,
            base_outdoor_temp=base_outdoor_temp,
            peak_outdoor_temp=peak_outdoor_temp,
            comfort_min=comfort_min,
            comfort_max=comfort_max,
            tariff=tariff,
            occupancy_aware=False,
            seed=seed + 100,
        )

        optimized_records = self._simulate_strategy(
            rooms=rooms,
            occupancy_matrix=occupancy_matrix,
            schedule_map=schedule_map,
            start_time=start_time,
            steps=steps,
            dt_hours=dt_hours,
            base_outdoor_temp=base_outdoor_temp,
            peak_outdoor_temp=peak_outdoor_temp,
            comfort_min=comfort_min,
            comfort_max=comfort_max,
            tariff=tariff,
            occupancy_aware=True,
            seed=seed + 100,
        )

        df_base = pd.DataFrame(baseline_records)
        df_opt = pd.DataFrame(optimized_records)

        base_energy = float(df_base["energy_kwh"].sum())
        opt_energy = float(df_opt["energy_kwh"].sum())
        energy_saved = round(base_energy - opt_energy, 3)
        savings_pct = round(((base_energy - opt_energy) / base_energy) * 100.0, 2) if base_energy > 0 else 0.0

        base_cost = round(float(df_base["cost_usd"].sum()), 2)
        opt_cost = round(float(df_opt["cost_usd"].sum()), 2)
        cost_diff = round(base_cost - opt_cost, 2)

        # Hourly comparison using Pandas groupby
        base_hourly = df_base.groupby("hour")[["energy_kwh", "power_kw"]].agg({"energy_kwh": "sum", "power_kw": "sum"}).reset_index()
        # Because df has 4 quarters per hour across 12 rooms, divide summed power_kw by 4 for hourly mean building kW
        base_hourly["power_kw"] = base_hourly["power_kw"] / 4.0

        opt_hourly = df_opt.groupby("hour")[["energy_kwh", "power_kw"]].agg({"energy_kwh": "sum", "power_kw": "sum"}).reset_index()
        opt_hourly["power_kw"] = opt_hourly["power_kw"] / 4.0

        hourly_comparison = []
        for hr in range(24):
            b_row = base_hourly[base_hourly["hour"] == hr]
            o_row = opt_hourly[opt_hourly["hour"] == hr]
            b_e = round(float(b_row["energy_kwh"].iloc[0]), 2) if not b_row.empty else 0.0
            o_e = round(float(o_row["energy_kwh"].iloc[0]), 2) if not o_row.empty else 0.0
            hourly_comparison.append(
                {
                    "hour": f"{hr:02d}:00",
                    "baseline_kwh": b_e,
                    "optimized_kwh": o_e,
                    "saved_kwh": round(b_e - o_e, 2),
                }
            )

        # Room-wise comparison using Pandas
        base_room = df_base.groupby(["room_id", "room_name", "room_type"])["energy_kwh"].sum().reset_index()
        opt_room = df_opt.groupby(["room_id", "room_name", "room_type"])["energy_kwh"].sum().reset_index()
        merged_rooms = base_room.merge(opt_room, on=["room_id", "room_name", "room_type"], suffixes=("_base", "_opt"))
        room_comparison = []
        for _, r in merged_rooms.iterrows():
            b_val = round(float(r["energy_kwh_base"]), 2)
            o_val = round(float(r["energy_kwh_opt"]), 2)
            pct = round(((b_val - o_val) / b_val) * 100.0, 2) if b_val > 0 else 0.0
            room_comparison.append(
                {
                    "room_id": int(r["room_id"]),
                    "room_name": str(r["room_name"]),
                    "room_type": str(r["room_type"]),
                    "baseline_kwh": b_val,
                    "optimized_kwh": o_val,
                    "saved_kwh": round(b_val - o_val, 2),
                    "savings_percent": pct,
                }
            )

        base_violations = int(df_base["comfort_violation"].sum())
        opt_violations = int(df_opt["comfort_violation"].sum())

        return {
            "is_simulated": True,
            "data_source": "simulated",
            "seed": seed,
            "tariff_per_kwh": tariff,
            "baseline_strategy": "Strategy A: Traditional Fixed-Schedule Operation",
            "optimized_strategy": "Strategy B: Occupancy-Aware Operation",
            "baseline_energy_kwh": round(base_energy, 2),
            "optimized_energy_kwh": round(opt_energy, 2),
            "energy_saved_kwh": round(energy_saved, 2),
            "energy_savings_percent": savings_pct,
            "baseline_cost_usd": base_cost,
            "optimized_cost_usd": opt_cost,
            "estimated_cost_savings_usd": cost_diff,
            "baseline_comfort_violations": base_violations,
            "optimized_comfort_violations": opt_violations,
            "hourly_comparison": hourly_comparison,
            "room_comparison": room_comparison,
        }

    def _simulate_strategy(
        self,
        rooms: list[Room],
        occupancy_matrix: dict[int, list[int]],
        schedule_map: dict[int, ScheduleContext | None],
        start_time: datetime,
        steps: int,
        dt_hours: float,
        base_outdoor_temp: float,
        peak_outdoor_temp: float,
        comfort_min: float,
        comfort_max: float,
        tariff: float,
        occupancy_aware: bool,
        seed: int,
    ) -> list[dict[str, Any]]:
        rng = np.random.default_rng(seed)
        records: list[dict[str, Any]] = []

        room_temps: dict[int, float] = {r.id: 22.5 if r.room_type != "utility" else 20.5 for r in rooms}
        room_lights: dict[int, str] = {r.id: "OFF" for r in rooms}
        room_acs: dict[int, str] = {r.id: "ON" if r.room_type == "utility" else "OFF" for r in rooms}

        for step in range(steps):
            sim_t = start_time + timedelta(hours=step * dt_hours)
            outdoor = self.temp_sim.outdoor_temperature(sim_t, base_outdoor_temp, peak_outdoor_temp)

            for room in rooms:
                occ = occupancy_matrix[room.id][step]
                sched = schedule_map[room.id]
                target_t = sched.target_temp_c if sched else 22.5
                hour = sim_t.hour + sim_t.minute / 60.0

                if occupancy_aware:
                    hvac_sched = occ > 0
                    lights_sched = occ > 0
                    waste_prob = 0.0
                else:
                    # Fixed schedule runs 07:00-20:00 regardless of vacancy
                    in_fixed = 7.0 <= hour < 20.0
                    hvac_sched = in_fixed
                    lights_sched = in_fixed
                    waste_prob = 0.55

                if not occupancy_aware and room.room_type != "utility" and 7.0 <= hour < 20.0:
                    # Traditional fixed schedule leaves HVAC and lighting active throughout workday
                    eq_res = self._fixed_schedule_equipment(
                        room=room,
                        occupancy=occ,
                        temperature=room_temps[room.id],
                        target_temp=target_t,
                    )
                else:
                    eq_res = self.eq_sim.step_equipment(
                        room_type=room.room_type,
                        occupancy=occ,
                        temperature=room_temps[room.id],
                        sim_time=sim_t,
                        equipment_list=room.equipment,
                        hvac_scheduled=hvac_sched,
                        lights_scheduled=lights_sched,
                        target_temp=target_t,
                        waste_probability=waste_prob,
                        fault_probability=0.0,
                        rng=rng,
                        occupancy_aware=occupancy_aware,
                        prev_light_status=room_lights[room.id],
                        prev_ac_status=room_acs[room.id],
                    )

                room_lights[room.id] = eq_res.light_status
                room_acs[room.id] = eq_res.ac_status

                next_temp = self.temp_sim.step_temperature(
                    current_temp=room_temps[room.id],
                    outdoor_temp=outdoor,
                    occupancy=occ,
                    area_sqm=room.area_sqm,
                    ac_status=eq_res.ac_status,
                    room_type=room.room_type,
                    dt_hours=dt_hours,
                    rng=rng,
                    target_temp=target_t,
                )
                room_temps[room.id] = next_temp

                power_kw = self.energy_calc.calculate_room_power_kw(eq_res.equipment_powers_kw)
                energy_kwh = self.energy_calc.calculate_energy_kwh(power_kw, dt_hours)
                cost_usd = self.energy_calc.calculate_cost(energy_kwh, tariff)

                # Comfort violation counts only when room is occupied outside comfort bounds
                eff_min = 17.0 if room.room_type == "utility" else comfort_min
                eff_max = 24.5 if room.room_type == "utility" else comfort_max
                violation = 1 if (occ > 0 and (next_temp < eff_min or next_temp > eff_max)) else 0

                records.append(
                    {
                        "hour": sim_t.hour,
                        "room_id": room.id,
                        "room_name": room.name,
                        "room_type": room.room_type,
                        "power_kw": power_kw,
                        "energy_kwh": energy_kwh,
                        "cost_usd": cost_usd,
                        "comfort_violation": violation,
                    }
                )

        return records

    @staticmethod
    def _fixed_schedule_equipment(room: Room, occupancy: int, temperature: float, target_temp: float):
        from app.simulation.equipment import EquipmentStepResult

        eq_statuses: dict[int, str] = {}
        eq_powers: dict[int, float] = {}
        for eq in room.equipment:
            rated = float(eq.rated_power_kw)
            if eq.equipment_type == "hvac":
                status = "ON"
                load = min(1.0, 0.65 + max(0.0, temperature - target_temp) * 0.1)
                power = round(rated * load, 3)
            elif eq.equipment_type == "lighting":
                status = "ON"
                power = round(rated * 0.95, 3)
            elif eq.equipment_type == "server_rack":
                status = "ON"
                power = round(rated * 0.78, 3)
            else:
                status = "ON" if occupancy > 0 else "STANDBY"
                power = round(rated * 0.7 if occupancy > 0 else eq.standby_power_kw, 3)
            eq_statuses[eq.id] = status
            eq_powers[eq.id] = power

        return EquipmentStepResult(
            light_status="ON",
            ac_status="ON",
            equipment_statuses=eq_statuses,
            equipment_powers_kw=eq_powers,
        )
