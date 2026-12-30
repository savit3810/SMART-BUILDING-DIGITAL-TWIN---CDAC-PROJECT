class EnergyCalculator:
    """Computes instantaneous power (kW), interval energy (kWh), and cost."""

    @staticmethod
    def calculate_room_power_kw(equipment_powers: dict[int, float]) -> float:
        """Power Consumption = Sum of the power consumption of active/standby equipment."""
        return round(sum(equipment_powers.values()), 3)

    @staticmethod
    def calculate_energy_kwh(power_kw: float, duration_hours: float) -> float:
        """Energy (kWh) = Power (kW) * Time (hours)."""
        return round(max(0.0, power_kw) * max(0.0, duration_hours), 5)

    @staticmethod
    def calculate_cost(energy_kwh: float, tariff_per_kwh: float) -> float:
        return round(energy_kwh * tariff_per_kwh, 5)
