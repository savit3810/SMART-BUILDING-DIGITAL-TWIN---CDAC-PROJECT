from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.database.base import Base
from app.database.connection import SessionLocal, engine
from app.database.seed import seed_database
from app.routes import alerts, auth, buildings, simulation, telemetry
from app.simulation.controller import simulation_controller
from app.utils.exceptions import register_exception_handlers
from app.websocket.manager import ws_manager

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    simulation_controller.set_broadcaster(ws_manager.broadcast)
    yield
    if simulation_controller._task and not simulation_controller._task.done():
        simulation_controller.status = "paused"
        simulation_controller._task.cancel()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Simulation-Based Smart Building Digital Twin API for Real-Time Monitoring & Energy Optimization",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(auth.router)
app.include_router(buildings.router)
app.include_router(telemetry.router)
app.include_router(alerts.router)
app.include_router(simulation.router)


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "simulation_status": simulation_controller.status,
    }


@app.websocket("/ws/telemetry")
async def websocket_telemetry(websocket: WebSocket):
    await ws_manager.connect(websocket)
    db = SessionLocal()
    try:
        initial_payload = simulation_controller.build_telemetry_payload(db, new_alerts=[])
        await websocket.send_json(initial_payload)
    finally:
        db.close()

    try:
        while True:
            msg = await websocket.receive_text()
            if msg.strip().lower() == "ping":
                await websocket.send_json({"type": "pong", "simulation": simulation_controller.get_status()})
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception:
        ws_manager.disconnect(websocket)
