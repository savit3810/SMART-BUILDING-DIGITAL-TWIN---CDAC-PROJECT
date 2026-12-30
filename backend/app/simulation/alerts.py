from dataclasses import dataclass
from datetime import datetime


@dataclass
class AlertCandidate:
    room_id: int
    floor_id: int
    equipment_id: int | None
    alert_type: str
    severity: str
    title: str
    description: str
    simulated_time: datetime


class AlertGenerator:
    """Evaluates room telemetry and equipment state to detect operational & energy anomalies."""

    def evaluate_room(
        self,
        room_id: int,
        room_name: str,
        room_type: str,
        floor_id: int,
        floor_number: int,
        capacity: int,
        occupancy: int,
        temperature: float,
        light_status: str,
        ac_status: str,
        power_kw: float,
        equipment_list: list,
        equipment_statuses: dict[int, str],
        comfort_min: float,
        comfort_max: float,
        sim_time: datetime,
    ) -> list[AlertCandidate]:
        alerts: list[AlertCandidate] = []

        # 1. AC running in vacant non-utility room
        if room_type != "utility" and occupancy == 0 and ac_status == "ON":
            alerts.append(
                AlertCandidate(
                    room_id=room_id,
                    floor_id=floor_id,
                    equipment_id=None,
                    alert_type="ac_running_vacant",
                    severity="medium",
                    title=f"AC Running in Vacant Room ({room_name})",
                    description=f"[Simulated] HVAC is ON while {room_name} (Floor {floor_number}) has 0 occupants.",
                    simulated_time=sim_time,
                )
            )

        # 2. Lights ON in vacant room
        if occupancy == 0 and light_status == "ON":
            alerts.append(
                AlertCandidate(
                    room_id=room_id,
                    floor_id=floor_id,
                    equipment_id=None,
                    alert_type="lights_on_vacant",
                    severity="low",
                    title=f"Lights Left ON in Vacant Room ({room_name})",
                    description=f"[Simulated] Lighting remains ON in empty room {room_name} (Floor {floor_number}).",
                    simulated_time=sim_time,
                )
            )

        # 3. Room occupancy exceeding capacity
        if occupancy > capacity:
            alerts.append(
                AlertCandidate(
                    room_id=room_id,
                    floor_id=floor_id,
                    equipment_id=None,
                    alert_type="occupancy_exceeded",
                    severity="high",
                    title=f"Over-Capacity Alert ({room_name})",
                    description=f"[Simulated] Occupancy ({occupancy}) exceeds room capacity ({capacity}) in {room_name}.",
                    simulated_time=sim_time,
                )
            )

        # 4. Temperature outside configured comfort range
        eff_min = 17.0 if room_type == "utility" else comfort_min
        eff_max = 24.5 if room_type == "utility" else comfort_max
        if temperature < eff_min or temperature > eff_max:
            sev = "high" if abs(temperature - eff_max) > 2.5 or abs(temperature - eff_min) > 2.5 else "medium"
            alerts.append(
                AlertCandidate(
                    room_id=room_id,
                    floor_id=floor_id,
                    equipment_id=None,
                    alert_type="temperature_out_of_range",
                    severity=sev,
                    title=f"Temperature Out of Range ({room_name})",
                    description=(
                        f"[Simulated] Temperature {temperature:.1f}°C is outside configured range "
                        f"({eff_min:.1f}–{eff_max:.1f}°C) in {room_name}."
                    ),
                    simulated_time=sim_time,
                )
            )

        # 5. Unusually high energy consumption (above 90% of sum of rated equipment power)
        total_rated = sum(float(eq.rated_power_kw) for eq in equipment_list) or 1.0
        if power_kw > total_rated * 0.92 and room_type != "utility":
            alerts.append(
                AlertCandidate(
                    room_id=room_id,
                    floor_id=floor_id,
                    equipment_id=None,
                    alert_type="high_energy_consumption",
                    severity="medium",
                    title=f"High Power Draw ({room_name})",
                    description=(
                        f"[Simulated] Power demand {power_kw:.2f} kW is near peak rated load "
                        f"({total_rated:.2f} kW) in {room_name}."
                    ),
                    simulated_time=sim_time,
                )
            )

        # 6. Simulated equipment malfunction
        for eq in equipment_list:
            if equipment_statuses.get(eq.id) == "FAULT":
                alerts.append(
                    AlertCandidate(
                        room_id=room_id,
                        floor_id=floor_id,
                        equipment_id=eq.id,
                        alert_type="equipment_malfunction",
                        severity="critical",
                        title=f"Equipment Fault: {eq.name}",
                        description=f"[Simulated] {eq.name} in {room_name} reported a FAULT state.",
                        simulated_time=sim_time,
                    )
                )

        return alerts
