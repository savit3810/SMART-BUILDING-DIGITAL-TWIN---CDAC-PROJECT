from typing import Any
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.middleware.auth import require_operator_or_admin
from app.models import User
from app.schemas.telemetry import (
    OptimizationRunRequest,
    SimulationModeRequest,
    SimulationResetRequest,
    SimulationSpeedRequest,
    SimulationStartRequest,
)
from app.services.analytics_service import AnalyticsService
from app.simulation.controller import simulation_controller
from app.simulation.optimization import EnergyOptimizer
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/api", tags=["Simulation, Optimization & Reports"])

_last_optimization_result: dict[str, Any] | None = None
_optimizer = EnergyOptimizer()


@router.post("/simulation/start")
async def start_simulation(
    payload: SimulationStartRequest | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_operator_or_admin),
):
    req = payload or SimulationStartRequest()
    status_data = await simulation_controller.start(
        db=db,
        speed_multiplier=req.speed_multiplier,
        seed=req.seed,
        scenario_id=req.scenario_id,
        occupancy_aware=req.occupancy_aware,
    )
    await ws_manager.broadcast({"type": "simulation_status", "simulation": status_data})
    return status_data


@router.post("/simulation/pause")
async def pause_simulation(
    db: Session = Depends(get_db),
    _: User = Depends(require_operator_or_admin),
):
    status_data = await simulation_controller.pause(db)
    await ws_manager.broadcast({"type": "simulation_status", "simulation": status_data})
    return status_data


@router.post("/simulation/resume")
async def resume_simulation(
    db: Session = Depends(get_db),
    _: User = Depends(require_operator_or_admin),
):
    status_data = await simulation_controller.resume(db)
    await ws_manager.broadcast({"type": "simulation_status", "simulation": status_data})
    return status_data


@router.post("/simulation/reset")
async def reset_simulation(
    payload: SimulationResetRequest | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_operator_or_admin),
):
    seed = payload.seed if payload else None
    status_data = await simulation_controller.reset(db, seed=seed)
    await ws_manager.broadcast({"type": "simulation_status", "simulation": status_data})
    return status_data


@router.post("/simulation/speed")
async def change_simulation_speed(
    payload: SimulationSpeedRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_operator_or_admin),
):
    status_data = simulation_controller.set_speed(db, payload.speed_multiplier)
    await ws_manager.broadcast({"type": "simulation_status", "simulation": status_data})
    return status_data


@router.post("/simulation/mode")
async def toggle_occupancy_aware_mode(
    payload: SimulationModeRequest,
    _: User = Depends(require_operator_or_admin),
):
    status_data = simulation_controller.set_occupancy_aware(payload.occupancy_aware)
    await ws_manager.broadcast({"type": "simulation_status", "simulation": status_data})
    return status_data


@router.post("/simulation/step")
async def step_simulation_once(
    db: Session = Depends(get_db),
    _: User = Depends(require_operator_or_admin),
):
    """Advance simulation by one deterministic tick (useful for step-by-step demos and tests)."""
    payload = simulation_controller.step_once(db)
    await ws_manager.broadcast(payload)
    return payload


@router.get("/simulation/status")
def get_simulation_status():
    return simulation_controller.get_status()


@router.post("/optimization/run")
def run_optimization(
    payload: OptimizationRunRequest | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_operator_or_admin),
):
    global _last_optimization_result
    req = payload or OptimizationRunRequest()
    _last_optimization_result = _optimizer.run_comparison(
        db=db,
        seed=req.seed,
        base_outdoor_temp=req.base_outdoor_temp,
        peak_outdoor_temp=req.peak_outdoor_temp,
        occupancy_factor=req.occupancy_factor,
    )
    return _last_optimization_result


@router.get("/optimization/results")
def get_optimization_results(
    seed: int = Query(default=42, ge=1),
    db: Session = Depends(get_db),
):
    global _last_optimization_result
    if _last_optimization_result is None:
        _last_optimization_result = _optimizer.run_comparison(db=db, seed=seed)
    return _last_optimization_result


@router.get("/reports/energy")
def get_energy_report(db: Session = Depends(get_db)):
    return AnalyticsService.get_energy_report(db)


@router.get("/reports/occupancy")
def get_occupancy_report(db: Session = Depends(get_db)):
    return AnalyticsService.get_occupancy_report(db)
