from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, ConfigDict, Field


class SimulationStartRequest(BaseModel):
    speed_multiplier: Optional[float] = Field(default=None, ge=1.0, le=600.0)
    seed: Optional[int] = Field(default=None, ge=1)
    scenario_id: Optional[int] = None
    occupancy_aware: Optional[bool] = None


class SimulationSpeedRequest(BaseModel):
    speed_multiplier: float = Field(..., ge=1.0, le=600.0)


class SimulationModeRequest(BaseModel):
    occupancy_aware: bool


class SimulationResetRequest(BaseModel):
    seed: Optional[int] = Field(default=None, ge=1)


class AlertUpdate(BaseModel):
    status: str = Field(..., pattern="^(active|acknowledged|resolved)$")


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_id: int
    floor_id: int
    equipment_id: Optional[int]
    alert_type: str
    severity: str
    title: str
    description: str
    status: str
    simulated_time: datetime
    resolved_at: Optional[datetime]
    is_simulated: bool
    created_at: datetime


class OptimizationRunRequest(BaseModel):
    seed: int = Field(default=42, ge=1)
    base_outdoor_temp: float = Field(default=20.0, ge=5.0, le=35.0)
    peak_outdoor_temp: float = Field(default=33.0, ge=15.0, le=48.0)
    occupancy_factor: float = Field(default=1.0, ge=0.2, le=1.5)


class ScenarioResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    seed: int
    speed_multiplier: float
    duration_hours: float
    base_outdoor_temp: float
    peak_outdoor_temp: float
    occupancy_factor: float
    fault_probability: float
    is_default: bool
    config_json: Optional[dict[str, Any]] = None
