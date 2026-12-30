from datetime import datetime
import math
import numpy as np


class TemperatureSimulator:
    """First-order thermal dynamics model factoring ambient weather, occupancy, and HVAC."""

    @staticmethod
    def outdoor_temperature(
        sim_time: datetime,
        base_temp: float = 20.0,
        peak_temp: float = 32.0,
    ) -> float:
        hour = sim_time.hour + sim_time.minute / 60.0
        # Peak outdoor heat around 14:30, coolest around 04:30
        phase = ((hour - 4.5) / 24.0) * 2.0 * math.pi
        amplitude = (peak_temp - base_temp) / 2.0
        mean_temp = (peak_temp + base_temp) / 2.0
        return round(mean_temp - amplitude * math.cos(phase), 2)

    def step_temperature(
        self,
        current_temp: float,
        outdoor_temp: float,
        occupancy: int,
        area_sqm: float,
        ac_status: str,
        room_type: str,
        dt_hours: float,
        rng: np.random.Generator,
        target_temp: float = 22.5,
    ) -> float:
        # Clamp dt_hours for numerical stability even at high speed multipliers
        dt = max(1.0 / 3600.0, min(dt_hours, 0.25))

        # Passive thermal drift toward ambient outdoor temperature
        envelope_k = 0.22 if room_type != "utility" else 0.12
        ambient_drift = envelope_k * (outdoor_temp - current_temp)

        # Internal heat gains: people (~110W each) + utility racks
        occupant_gain = (occupancy * 0.14) / max(15.0, area_sqm / 4.0)
        equipment_gain = 1.65 if room_type == "utility" else 0.18

        # HVAC cooling / heating effect
        hvac_effect = 0.0
        if ac_status == "ON":
            diff = current_temp - target_temp
            if diff > 0.1:
                hvac_effect = -min(4.8, 2.2 * diff + 0.8)
            elif diff < -0.5:
                hvac_effect = min(2.5, 1.4 * abs(diff))
        elif ac_status == "FAULT":
            hvac_effect = 0.0

        delta_temp = (ambient_drift + occupant_gain + equipment_gain + hvac_effect) * dt
        sensor_noise = float(rng.normal(0.0, 0.03))
        next_temp = current_temp + delta_temp + sensor_noise
        return round(max(14.0, min(38.0, next_temp)), 2)
