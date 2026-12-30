from dataclasses import dataclass
from datetime import datetime
import numpy as np


@dataclass
class EquipmentStepResult:
    light_status: str
    ac_status: str
    equipment_statuses: dict[int, str]
    equipment_powers_kw: dict[int, float]


class EquipmentSimulator:
    """Simulates lighting, HVAC, and plug/server load operation based on occupancy, temp, and schedules."""

    def step_equipment(
        self,
        room_type: str,
        occupancy: int,
        temperature: float,
        sim_time: datetime,
        equipment_list: list,
        hvac_scheduled: bool,
        lights_scheduled: bool,
        target_temp: float,
        waste_probability: float,
        fault_probability: float,
        rng: np.random.Generator,
        occupancy_aware: bool = False,
        prev_light_status: str = "OFF",
        prev_ac_status: str = "OFF",
    ) -> EquipmentStepResult:
        hour = sim_time.hour + sim_time.minute / 60.0
        in_work_hours = 7.5 <= hour <= 19.0

        # Determine lighting status
        if room_type == "utility":
            light_status = "ON" if occupancy > 0 else "OFF"
        elif occupancy > 0:
            light_status = "ON"
        else:
            if occupancy_aware:
                light_status = "OFF"
            else:
                # Traditional operation may accidentally leave lights ON during work hours
                if prev_light_status == "ON" and in_work_hours and rng.random() < (1.0 - 0.15):
                    light_status = "ON"
                elif lights_scheduled and in_work_hours and rng.random() < waste_probability * 0.25:
                    light_status = "ON"
                else:
                    light_status = "OFF"

        # Determine AC status
        if room_type == "utility":
            # Critical cooling runs continuously if temperature >= 19.5
            ac_status = "ON" if temperature >= 19.5 else "STANDBY"
        elif occupancy > 0:
            if temperature >= (target_temp - 0.3) or hvac_scheduled:
                ac_status = "ON"
            else:
                ac_status = "STANDBY"
        else:
            if occupancy_aware:
                # Occupancy-aware setback: shut off unless extreme temperature drift (> 28.5 C)
                ac_status = "ON" if temperature > 28.5 else "OFF"
            else:
                if prev_ac_status == "ON" and in_work_hours and rng.random() < 0.82:
                    ac_status = "ON"
                elif hvac_scheduled and in_work_hours and temperature > 23.0 and rng.random() < waste_probability * 0.35:
                    ac_status = "ON"
                else:
                    ac_status = "OFF"

        eq_statuses: dict[int, str] = {}
        eq_powers: dict[int, float] = {}

        for eq in equipment_list:
            eq_type = eq.equipment_type
            rated = float(eq.rated_power_kw)
            standby = float(eq.standby_power_kw)

            # Check for rare simulated equipment malfunction or recovery
            if eq.status == "FAULT":
                # Auto-recover after some probability so simulation keeps moving cleanly
                if rng.random() < 0.08:
                    status = "ON" if occupancy > 0 else "OFF"
                else:
                    status = "FAULT"
            elif eq.is_controllable and rng.random() < fault_probability * 0.08:
                status = "FAULT"
            elif eq_type == "hvac":
                status = ac_status
            elif eq_type == "lighting":
                status = light_status
            elif eq_type == "server_rack":
                status = "ON"
            else:
                # plug_load / av_system
                if occupancy > 0:
                    status = "ON"
                elif occupancy_aware:
                    status = "OFF" if not in_work_hours else "STANDBY"
                else:
                    status = "STANDBY"

            if status == "ON":
                # Load modulation based on occupancy or thermal delta
                if eq_type == "hvac":
                    load_factor = min(1.0, 0.55 + max(0.0, temperature - target_temp) * 0.12)
                elif eq_type in ("plug_load", "av_system"):
                    load_factor = 0.45 + 0.55 * min(1.0, max(0.15, occupancy / 10.0))
                elif eq_type == "server_rack":
                    load_factor = 0.72 + float(rng.uniform(-0.05, 0.08))
                else:
                    load_factor = 0.95
                power_kw = round(max(standby, rated * load_factor), 3)
            elif status == "STANDBY":
                power_kw = round(standby, 3)
            elif status == "FAULT":
                # Faulted equipment may draw erratic high or zero power
                power_kw = round(rated * 1.15 if eq_type == "hvac" else 0.0, 3)
                if eq_type == "hvac":
                    ac_status = "FAULT"
            else:
                power_kw = 0.0

            eq_statuses[eq.id] = status
            eq_powers[eq.id] = power_kw

        return EquipmentStepResult(
            light_status=light_status,
            ac_status=ac_status,
            equipment_statuses=eq_statuses,
            equipment_powers_kw=eq_powers,
        )
