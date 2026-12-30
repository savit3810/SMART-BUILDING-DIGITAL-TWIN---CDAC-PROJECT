import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from app.database import connection as db_conn
from app.database.base import Base
from app.database.seed import seed_database
from app.main import app
from app.simulation.controller import simulation_controller


@pytest.fixture(scope="function")
def test_db_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    # Patch connection module & controller SessionLocal for isolated tests
    orig_engine = db_conn.engine
    orig_session_local = db_conn.SessionLocal
    db_conn.engine = engine
    db_conn.SessionLocal = TestingSessionLocal

    import app.main as main_mod
    import app.simulation.controller as ctrl_mod

    main_mod.engine = engine
    main_mod.SessionLocal = TestingSessionLocal
    ctrl_mod.SessionLocal = TestingSessionLocal

    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    def override_get_db():
        db_sess = TestingSessionLocal()
        try:
            yield db_sess
        finally:
            db_sess.close()

    app.dependency_overrides[db_conn.get_db] = override_get_db

    # Reset simulation controller state before each test
    simulation_controller.status = "idle"
    simulation_controller.run_id = None
    simulation_controller.total_ticks = 0
    simulation_controller.daily_energy_kwh = 0.0
    simulation_controller.occupancy_aware_mode = False

    yield engine

    app.dependency_overrides.clear()
    db_conn.engine = orig_engine
    db_conn.SessionLocal = orig_session_local
    main_mod.engine = orig_engine
    main_mod.SessionLocal = orig_session_local
    ctrl_mod.SessionLocal = orig_session_local
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(test_db_engine):
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="function")
def admin_headers(client):
    res = client.post(
        "/api/auth/login",
        json={"username_or_email": "admin@smarttwin.edu", "password": "Admin@123"},
    )
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="function")
def operator_headers(client):
    res = client.post(
        "/api/auth/login",
        json={"username_or_email": "operator@smarttwin.edu", "password": "Operator@123"},
    )
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
