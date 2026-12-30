import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any, Awaitable, Callable
import numpy as np
from sqlalchemy.orm import Session, joinedload

from app.database.connection import SessionLocal
from app.models import (
    Alert,
    Building,
    EnergyReading,
    EquipmentReading,
    Floor,
    Room,
    RoomReading,
    Scenario,
    SimulationRun,
)
from app.simulation.alerts import AlertGenerator
from app.simulation.energy import EnergyCalculator
from app.simulation.equipment import EquipmentSimulator
from app.simulation.occupancy import OccupancySimulator, ScheduleContext
from app.simulation.temperature import TemperatureSimulator


class SimulationController:
    """Singleton simulation orchestrator ensuring one shared loop across all connected dashboard clients."""

    def __init__(self) -> None:
        self.occ_sim = OccupancySimulator()
        self.temp_sim = TemperatureSimulator()
        self.eq_sim = EquipmentSimulator()
        self.energy_calc = EnergyCalculator()
        self.alert_gen = AlertGenerator()

        self.status: str = "idle"  # idle, running, paused
        self.speed_multiplier: float = 60.0  # 60x = 1 sim minute per real second
        self.seed: int = 42
        self.scenario_id: int | None = None
        self.run_id: int | None = None
        self.occupancy_aware_mode: bool = False
        self.simulated_time: datetime = datetime(2026, 5, 14, 7, 30, 0, tzinfo=timezone.utc)
        self.outdoor_temp: float = 22.0
        self.total_ticks: int = 0
        self.daily_energy_kwh: float = 0.0
        self.last_broadcast_payload: dict[str, Any] | None = None

        self._rng = np.random.default_rng(self.seed)
        self._task: asyncio.Task | None = None
        self._lock = asyncio.Lock()
        self._broadcaster: Callable[[dict[str, Any]], Awaitable[None]] | None = None

    def set_broadcaster(self, callback: Callable[[dict[str, Any]], Awaitable[None]]) -> None:
        self._broadcaster = callback

    async def start(
        self,
        db: Session,
        speed_multiplier: float | None = None,
        seed: int | None = None,
        scenario_id: int | None = None,
        occupancy_aware: bool | None = None,
    ) -> dict[str, Any]:
        async with self._lock:
            if scenario_id is not None:
                scenario = db.query(Scenario).filter(Scenario.id == scenario_id).first()
                if scenario:
                    self.scenario_id = scenario.id
                    self.seed = seed if seed is not None else scenario.seed
                    self.speed_multiplier = speed_multiplier if speed_multiplier is not None else scenario.speed_multiplier
            else:
                if seed is not None:
                    self.seed = seed
                if speed_multiplier is not None:
                    self.speed_multiplier = speed_multiplier

            if occupancy_aware is not None:
                self.occupancy_aware_mode = occupancy_aware

            if self.status == "idle" or self.run_id is None:
                self._rng = np.random.default_rng(self.seed)
                run = SimulationRun(
                    scenario_id=self.scenario_id,
                    status="running",
                    speed_multiplier=self.speed_multiplier,
                    seed=self.seed,
                    simulated_time=self.simulated_time,
                    started_at=datetime.now(timezone.utc),
                    total_ticks=0,
                    notes="Simulated IoT telemetry run",
                )
                db.add(run)
                db.commit()
                db.refresh(run)
                self.run_id = run.id
            else:
                run = db.query(SimulationRun).filter(SimulationRun.id == self.run_id).first()
                if run:
                    run.status = "running"
                    run.speed_multiplier = self.speed_multiplier
                    db.commit()

            self.status = "running"
            self._ensure_loop_running()
            return self.get_status()

    async def pause(self, db: Session) -> dict[str, Any]:
        async with self._lock:
            self.status = "paused"
            if self.run_id:
                run = db.query(SimulationRun).filter(SimulationRun.id == self.run_id).first()
                if run:
                    run.status = "paused"
                    db.commit()
            return self.get_status()

    async def resume(self, db: Session) -> dict[str, Any]:
        async with self._lock:
            if self.run_id is None:
                return await self.start(db)
            self.status = "running"
            run = db.query(SimulationRun).filter(SimulationRun.id == self.run_id).first()
            if run:
                run.status = "running"
                db.commit()
            self._ensure_loop_running()
            return self.get_status()

    async def reset(self, db: Session, seed: int | None = None) -> dict[str, Any]:
        async with self._lock:
            if self._task and not self._task.done():
                self._task.cancel()
                try:
                    await self._task
                except asyncio.CancelledError:
                    pass
                self._task = None

            if self.run_id:
                run = db.query(SimulationRun).filter(SimulationRun.id == self.run_id).first()
                if run:
                    run.status = "completed"
                    run.ended_at = datetime.now(timezone.utc)
                    db.commit()

            self.status = "idle"
            if seed is not None:
                self.seed = seed
            self._rng = np.random.default_rng(self.seed)
            self.simulated_time = datetime(2026, 5, 14, 7, 30, 0, tzinfo=timezone.utc)
            self.total_ticks = 0
            self.daily_energy_kwh = 0.0
            self.run_id = None

            # Reset room snapshot values and resolve active simulated alerts
            rooms = db.query(Room).options(joinedload(Room.equipment)).all()
            for room in rooms:
                room.current_occupancy = 0
                room.current_temperature = 20.5 if room.room_type == "utility" else 22.5
                room.light_status = "OFF"
                room.ac_status = "ON" if room.room_type == "utility" else "OFF"
                room.status = "utility" if room.room_type == "utility" else "available"
                eq_powers = {}
                for eq in room.equipment:
                    if room.room_type == "utility" and eq.equipment_type in ("hvac", "server_rack"):
                        eq.status = "ON"
                        eq_powers[eq.id] = eq.rated_power_kw
                    elif eq.equipment_type in ("plug_load", "av_system"):
                        eq.status = "STANDBY"
                        eq_powers[eq.id] = eq.standby_power_kw
                    else:
                        eq.status = "OFF"
                        eq_powers[eq.id] = 0.0
                room.current_power_kw = self.energy_calc.calculate_room_power_kw(eq_powers)

            db.query(Alert).filter(Alert.status == "active").update(
                {"status": "resolved", "resolved_at": datetime.now(timezone.utc)}
            )
            db.commit()

        await self._broadcast_snapshot()
        return self.get_status()

    def set_speed(self, db: Session, speed_multiplier: float) -> dict[str, Any]:
        clamped = max(1.0, min(600.0, float(speed_multiplier)))
        self.speed_multiplier = clamped
        if self.run_id:
            run = db.query(SimulationRun).filter(SimulationRun.id == self.run_id).first()
            if run:
                run.speed_multiplier = clamped
                db.commit()
        return self.get_status()

    def set_occupancy_aware(self, enabled: bool) -> dict[str, Any]:
        self.occupancy_aware_mode = bool(enabled)
        return self.get_status()

    def get_status(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "run_id": self.run_id,
            "scenario_id": self.scenario_id,
            "speed_multiplier": self.speed_multiplier,
            "seed": self.seed,
            "occupancy_aware_mode": self.occupancy_aware_mode,
            "simulated_time": self.simulated_time.isoformat(),
            "outdoor_temp_c": self.outdoor_temp,
            "total_ticks": self.total_ticks,
            "daily_energy_kwh": round(self.daily_energy_kwh, 3),
            "is_simulated": True,
            "data_source": "simulated",
        }

    def _ensure_loop_running(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._run_loop())

    async def _run_loop(self) -> None:
        try:
            while self.status == "running":
                await asyncio.sleep(1.0)
                if self.status != "running":
                    break
                db = SessionLocal()
                try:
                    payload = self.step_once(db)
                finally:
                    db.close()

                if self._broadcaster and payload:
                    await self._broadcaster(payload)
        except asyncio.CancelledError:
            return

    async def _broadcast_snapshot(self) -> None:
        if not self._broadcaster:
            return
        db = SessionLocal()
        try:
            payload = self.build_telemetry_payload(db, new_alerts=[])
        finally:
            db.close()
        await self._broadcaster(payload)

    def step_once(self, db: Session, tick_real_seconds: float = 1.0) -> dict[str, Any]:
        """Advance the digital twin simulation by one tick and persist telemetry to DB."""
        building = db.query(Building).first()
        if not building:
            return {}

        sim_seconds = tick_real_seconds * self.speed_multiplier
        dt_hours = sim_seconds / 3600.0
        prev_day = self.simulated_time.date()
        self.simulated_time = self.simulated_time + timedelta(seconds=sim_seconds)
        if self.simulated_time.date() != prev_day:
            self.daily_energy_kwh = 0.0

        scenario = db.query(Scenario).filter(Scenario.id == self.scenario_id).first() if self.scenario_id else None
        base_out = scenario.base_outdoor_temp if scenario else 20.0
        peak_out = scenario.peak_outdoor_temp if scenario else 32.0
        occ_factor = scenario.occupancy_factor if scenario else 1.0
        fault_prob = scenario.fault_probability if scenario else 0.012
        waste_prob = float((scenario.config_json or {}).get("waste_probability", 0.12)) if scenario else 0.12

        self.outdoor_temp = self.temp_sim.outdoor_temperature(self.simulated_time, base_out, peak_out)

        rooms = (
            db.query(Room)
            .join(Floor)
            .options(joinedload(Room.equipment), joinedload(Room.schedules), joinedload(Room.floor))
            .filter(Floor.building_id == building.id)
            .order_by(Floor.floor_number, Room.id)
            .all()
        )

        now_utc = datetime.now(timezone.utc)
        new_alerts_dicts: list[dict[str, Any]] = []
        floor_power_acc: dict[int, float] = {}
        building_power_kw = 0.0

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

            occupancy = self.occ_sim.compute_occupancy(
                room_type=room.room_type,
                capacity=room.capacity,
                sim_time=self.simulated_time,
                schedule=ctx,
                occupancy_factor=occ_factor,
                rng=self._rng,
                previous_occupancy=room.current_occupancy,
            )

            eq_res = self.eq_sim.step_equipment(
                room_type=room.room_type,
                occupancy=occupancy,
                temperature=room.current_temperature,
                sim_time=self.simulated_time,
                equipment_list=room.equipment,
                hvac_scheduled=ctx.hvac_enabled if ctx else True,
                lights_scheduled=ctx.lighting_enabled if ctx else True,
                target_temp=ctx.target_temp_c if ctx else 22.5,
                waste_probability=waste_prob,
                fault_probability=fault_prob,
                rng=self._rng,
                occupancy_aware=self.occupancy_aware_mode,
                prev_light_status=room.light_status,
                prev_ac_status=room.ac_status,
            )

            next_temp = self.temp_sim.step_temperature(
                current_temp=room.current_temperature,
                outdoor_temp=self.outdoor_temp,
                occupancy=occupancy,
                area_sqm=room.area_sqm,
                ac_status=eq_res.ac_status,
                room_type=room.room_type,
                dt_hours=dt_hours,
                rng=self._rng,
                target_temp=ctx.target_temp_c if ctx else 22.5,
            )

            power_kw = self.energy_calc.calculate_room_power_kw(eq_res.equipment_powers_kw)
            energy_kwh = self.energy_calc.calculate_energy_kwh(power_kw, dt_hours)
            cost_usd = self.energy_calc.calculate_cost(energy_kwh, building.electricity_tariff)

            building_power_kw += power_kw
            floor_power_acc[room.floor_id] = floor_power_acc.get(room.floor_id, 0.0) + power_kw

            # Evaluate intelligent alerts
            candidates = self.alert_gen.evaluate_room(
                room_id=room.id,
                room_name=room.name,
                room_type=room.room_type,
                floor_id=room.floor_id,
                floor_number=room.floor.floor_number,
                capacity=room.capacity,
                occupancy=occupancy,
                temperature=next_temp,
                light_status=eq_res.light_status,
                ac_status=eq_res.ac_status,
                power_kw=power_kw,
                equipment_list=room.equipment,
                equipment_statuses=eq_res.equipment_statuses,
                comfort_min=building.comfort_temp_min,
                comfort_max=building.comfort_temp_max,
                sim_time=self.simulated_time,
            )

            # Avoid spamming duplicate active alerts of same type for same room
            existing_active = (
                db.query(Alert)
                .filter(Alert.room_id == room.id, Alert.status == "active")
                .all()
            )
            existing_types = {a.alert_type: a for a in existing_active}
            candidate_types = {c.alert_type for c in candidates}

            # Auto-resolve alerts that cleared naturally
            for a_type, active_alert in existing_types.items():
                if a_type not in candidate_types:
                    active_alert.status = "resolved"
                    active_alert.resolved_at = now_utc

            for cand in candidates:
                if cand.alert_type not in existing_types:
                    alert = Alert(
                        simulation_run_id=self.run_id,
                        room_id=cand.room_id,
                        floor_id=cand.floor_id,
                        equipment_id=cand.equipment_id,
                        alert_type=cand.alert_type,
                        severity=cand.severity,
                        title=cand.title,
                        description=cand.description,
                        status="active",
                        simulated_time=cand.simulated_time,
                        is_simulated=True,
                    )
                    db.add(alert)
                    db.flush()
                    new_alerts_dicts.append(
                        {
                            "id": alert.id,
                            "room_id": alert.room_id,
                            "room_name": room.name,
                            "floor_number": room.floor.floor_number,
                            "alert_type": alert.alert_type,
                            "severity": alert.severity,
                            "title": alert.title,
                            "description": alert.description,
                            "status": alert.status,
                            "simulated_time": alert.simulated_time.isoformat(),
                        }
                    )

            # Determine 3D room status color state:
            # Green=available, Red=occupied, Orange=attention, Blue=utility
            if candidates:
                room_status = "attention"
            elif room.room_type == "utility":
                room_status = "utility"
            elif occupancy > 0:
                room_status = "occupied"
            else:
                room_status = "available"

            room.current_occupancy = occupancy
            room.current_temperature = next_temp
            room.light_status = eq_res.light_status
            room.ac_status = eq_res.ac_status
            room.current_power_kw = power_kw
            room.status = room_status

            for eq in room.equipment:
                eq_status = eq_res.equipment_statuses.get(eq.id, eq.status)
                eq_power = eq_res.equipment_powers_kw.get(eq.id, 0.0)
                eq.status = eq_status
                db.add(
                    EquipmentReading(
                        simulation_run_id=self.run_id,
                        equipment_id=eq.id,
                        room_id=room.id,
                        timestamp=now_utc,
                        simulated_time=self.simulated_time,
                        status=eq_status,
                        power_kw=eq_power,
                        is_simulated=True,
                    )
                )

            db.add(
                RoomReading(
                    simulation_run_id=self.run_id,
                    room_id=room.id,
                    timestamp=now_utc,
                    simulated_time=self.simulated_time,
                    occupancy=occupancy,
                    temperature=next_temp,
                    light_status=eq_res.light_status,
                    ac_status=eq_res.ac_status,
                    power_kw=power_kw,
                    room_status=room_status,
                    is_simulated=True,
                )
            )

            db.add(
                EnergyReading(
                    simulation_run_id=self.run_id,
                    building_id=building.id,
                    floor_id=room.floor_id,
                    room_id=room.id,
                    timestamp=now_utc,
                    simulated_time=self.simulated_time,
                    power_kw=power_kw,
                    energy_kwh=energy_kwh,
                    cost_usd=cost_usd,
                    strategy="occupancy_aware" if self.occupancy_aware_mode else "standard_simulated",
                    is_simulated=True,
                )
            )

        tick_energy = self.energy_calc.calculate_energy_kwh(building_power_kw, dt_hours)
        self.daily_energy_kwh += tick_energy
        self.total_ticks += 1

        if self.run_id:
            run = db.query(SimulationRun).filter(SimulationRun.id == self.run_id).first()
            if run:
                run.simulated_time = self.simulated_time
                run.total_ticks = self.total_ticks

        db.commit()
        payload = self.build_telemetry_payload(db, new_alerts=new_alerts_dicts)
        self.last_broadcast_payload = payload
        return payload

    def build_telemetry_payload(self, db: Session, new_alerts: list[dict[str, Any]]) -> dict[str, Any]:
        building = db.query(Building).first()
        rooms = (
            db.query(Room)
            .join(Floor)
            .options(joinedload(Room.floor), joinedload(Room.equipment))
            .order_by(Floor.floor_number, Room.id)
            .all()
        )
        active_alerts = db.query(Alert).filter(Alert.status == "active").count()

        room_items = []
        total_power = 0.0
        total_occupancy = 0
        occupied_rooms = 0
        available_rooms = 0
        attention_rooms = 0
        utility_rooms = 0

        for r in rooms:
            total_power += float(r.current_power_kw)
            total_occupancy += int(r.current_occupancy)
            if r.status == "occupied":
                occupied_rooms += 1
            elif r.status == "available":
                available_rooms += 1
            elif r.status == "attention":
                attention_rooms += 1
            elif r.status == "utility":
                utility_rooms += 1

            room_items.append(
                {
                    "id": r.id,
                    "room_code": r.room_code,
                    "name": r.name,
                    "floor_id": r.floor_id,
                    "floor_number": r.floor.floor_number,
                    "room_type": r.room_type,
                    "capacity": r.capacity,
                    "occupancy": r.current_occupancy,
                    "temperature": round(r.current_temperature, 2),
                    "light_status": r.light_status,
                    "ac_status": r.ac_status,
                    "power_kw": round(r.current_power_kw, 3),
                    "status": r.status,
                    "is_simulated": True,
                    "equipment": [
                        {
                            "id": eq.id,
                            "name": eq.name,
                            "equipment_type": eq.equipment_type,
                            "status": eq.status,
                            "rated_power_kw": eq.rated_power_kw,
                        }
                        for eq in r.equipment
                    ],
                }
            )

        tariff = building.electricity_tariff if building else 0.18
        return {
            "type": "telemetry_update",
            "is_simulated": True,
            "data_source": "simulated",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "simulation": self.get_status(),
            "summary": {
                "building_id": building.id if building else 1,
                "building_name": building.name if building else "Apex Engineering Tower",
                "total_floors": building.total_floors if building else 3,
                "total_rooms": len(rooms),
                "occupied_rooms": occupied_rooms,
                "available_rooms": available_rooms,
                "attention_rooms": attention_rooms,
                "utility_rooms": utility_rooms,
                "total_occupancy": total_occupancy,
                "current_power_kw": round(total_power, 3),
                "daily_energy_kwh": round(self.daily_energy_kwh, 3),
                "estimated_daily_cost_usd": round(self.daily_energy_kwh * tariff, 2),
                "electricity_tariff": tariff,
                "active_alerts": active_alerts,
            },
            "rooms": room_items,
            "new_alerts": new_alerts,
        }


simulation_controller = SimulationController()
