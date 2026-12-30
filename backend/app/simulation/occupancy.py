from dataclasses import dataclass
from datetime import datetime
import math
import numpy as np


@dataclass
class ScheduleContext:
    start_hour: int
    end_hour: int
    expected_occupancy_ratio: float
    hvac_enabled: bool
    lighting_enabled: bool
    target_temp_c: float
    day_of_week: str = "weekday"


class OccupancySimulator:
    """Simulates realistic, schedule-driven room occupancy bounded by capacity."""

    def compute_occupancy(
        self,
        room_type: str,
        capacity: int,
        sim_time: datetime,
        schedule: ScheduleContext | None,
        occupancy_factor: float,
        rng: np.random.Generator,
        previous_occupancy: int = 0,
    ) -> int:
        hour = sim_time.hour + sim_time.minute / 60.0
        is_weekend = sim_time.weekday() >= 5

        if room_type == "utility":
            # Maintenance visit occasionally during business hours, never exceeding capacity
            if 9 <= hour <= 17 and rng.random() < 0.08:
                return min(capacity, 1)
            return 0

        if is_weekend and schedule and schedule.day_of_week == "weekday":
            # Minimal weekend skeleton crew
            if 10 <= hour <= 15 and room_type == "office" and rng.random() < 0.12:
                return min(capacity, max(1, int(round(capacity * 0.15 * occupancy_factor))))
            return 0

        start_h = schedule.start_hour if schedule else 8
        end_h = schedule.end_hour if schedule else 18
        base_ratio = schedule.expected_occupancy_ratio if schedule else 0.7

        if hour < start_h - 0.5 or hour >= end_h + 0.5:
            return 0

        # Smooth diurnal curve inside active window
        if hour < start_h:
            ramp = 0.25
        elif hour >= end_h:
            ramp = 0.2
        elif 12.25 <= hour <= 13.5:
            # Lunch dip
            ramp = 0.45 if room_type == "office" else 0.3
        else:
            progress = (hour - start_h) / max(1.0, (end_h - start_h))
            ramp = 0.65 + 0.35 * math.sin(progress * math.pi)

        if room_type == "meeting":
            # Meetings occur in blocks (some hours busy, some vacant)
            block_active = math.sin(hour * 1.4 + 0.5) > -0.15
            if not block_active:
                return 0
            target_ratio = base_ratio * ramp * occupancy_factor
        elif room_type == "training":
            # Training sessions mostly 09:30-12:00 and 14:00-16:30
            in_session = (9.5 <= hour <= 12.25) or (13.75 <= hour <= 16.75)
            if not in_session:
                return 0
            target_ratio = base_ratio * occupancy_factor
        else:
            target_ratio = base_ratio * ramp * occupancy_factor

        noise = float(rng.normal(0.0, 0.08))
        raw_target = capacity * max(0.0, min(1.0, target_ratio + noise))
        # Smooth transition from previous tick so counts don't jump wildly every tick
        smoothed = 0.55 * previous_occupancy + 0.45 * raw_target
        occ = int(round(smoothed))
        return max(0, min(capacity, occ))
