from datetime import datetime, timezone
from app.database import connection as db_conn
from app.models import Equipment, Room
from app.simulation.alerts import AlertGenerator
from app.simulation.energy import EnergyCalculator


def test_authentication_flow_and_protection(client):
    # Register new user
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "student@smarttwin.edu",
            "username": "student1",
            "full_name": "Project Student",
            "password": "Password@123",
            "role": "viewer",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    assert reg.json()["user"]["username"] == "student1"

    # /me with token
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "student@smarttwin.edu"

    # Invalid login
    bad = client.post(
        "/api/auth/login",
        json={"username_or_email": "admin@smarttwin.edu", "password": "wrong"},
    )
    assert bad.status_code == 401

    # Unauthenticated protected route rejected
    unauth = client.post("/api/simulation/start", json={})
    assert unauth.status_code == 401

    # Viewer cannot mutate admin routes
    forbidden = client.post(
        "/api/buildings",
        json={"name": "Blocked Building", "code": "BLK-1"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert forbidden.status_code == 403


def test_seeded_building_floors_and_12_rooms(client, admin_headers):
    b_res = client.get("/api/buildings")
    assert b_res.status_code == 200
    buildings = b_res.json()
    assert len(buildings) == 1
    assert buildings[0]["total_floors"] == 3

    f_res = client.get("/api/floors")
    assert f_res.status_code == 200
    assert len(f_res.json()) == 3

    r_res = client.get("/api/rooms")
    assert r_res.status_code == 200
    rooms = r_res.json()
    assert len(rooms) == 12

    type_counts = {}
    for room in rooms:
        type_counts[room["room_type"]] = type_counts.get(room["room_type"], 0) + 1
    assert type_counts == {"office": 6, "meeting": 2, "training": 2, "utility": 2}

    # Test Room CRUD (Create -> Update -> Delete)
    floor_id = f_res.json()[0]["id"]
    create_res = client.post(
        "/api/rooms",
        json={
            "floor_id": floor_id,
            "room_code": "F1-TEST",
            "name": "Test Sensor Lab",
            "room_type": "office",
            "capacity": 8,
            "area_sqm": 50.0,
        },
        headers=admin_headers,
    )
    assert create_res.status_code == 201
    new_room_id = create_res.json()["id"]

    upd_res = client.put(
        f"/api/rooms/{new_room_id}",
        json={"name": "Updated Sensor Lab", "current_occupancy": 4},
        headers=admin_headers,
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["status"] == "occupied"

    del_res = client.delete(f"/api/rooms/{new_room_id}", headers=admin_headers)
    assert del_res.status_code == 200


def test_simulation_controls_and_telemetry_bounds(client, operator_headers):
    start = client.post(
        "/api/simulation/start",
        json={"speed_multiplier": 120.0, "seed": 42},
        headers=operator_headers,
    )
    assert start.status_code == 200
    assert start.json()["status"] == "running"
    assert start.json()["speed_multiplier"] == 120.0

    # Step simulation deterministically several ticks
    for _ in range(5):
        step = client.post("/api/simulation/step", headers=operator_headers)
        assert step.status_code == 200
        payload = step.json()
        assert payload["is_simulated"] is True
        assert payload["data_source"] == "simulated"
        for room in payload["rooms"]:
            assert 0 <= room["occupancy"] <= room["capacity"]
            assert room["power_kw"] >= 0.0

    pause = client.post("/api/simulation/pause", headers=operator_headers)
    assert pause.status_code == 200
    assert pause.json()["status"] == "paused"

    resume = client.post("/api/simulation/resume", headers=operator_headers)
    assert resume.status_code == 200
    assert resume.json()["status"] == "running"

    reset = client.post("/api/simulation/reset", json={"seed": 42}, headers=operator_headers)
    assert reset.status_code == 200
    assert reset.json()["status"] == "idle"
    assert reset.json()["total_ticks"] == 0


def test_energy_calculations_and_optimization(client, operator_headers):
    # Direct formula validation
    assert EnergyCalculator.calculate_room_power_kw({1: 2.5, 2: 0.5, 3: 1.25}) == 4.25
    assert EnergyCalculator.calculate_energy_kwh(4.0, 2.5) == 10.0

    # Step simulation to generate energy records
    client.post("/api/simulation/step", headers=operator_headers)
    summary = client.get("/api/energy/summary")
    assert summary.status_code == 200
    assert summary.json()["is_simulated"] is True
    assert summary.json()["current_power_kw"] > 0

    floor_wise = client.get("/api/energy/floor-wise")
    assert floor_wise.status_code == 200
    assert len(floor_wise.json()) == 3

    room_wise = client.get("/api/energy/room-wise")
    assert room_wise.status_code == 200
    assert len(room_wise.json()) == 12

    # Run Strategy A vs Strategy B Optimization
    opt = client.post("/api/optimization/run", json={"seed": 42}, headers=operator_headers)
    assert opt.status_code == 200
    data = opt.json()
    assert data["is_simulated"] is True
    assert data["baseline_energy_kwh"] > data["optimized_energy_kwh"]
    expected_pct = round(
        ((data["baseline_energy_kwh"] - data["optimized_energy_kwh"]) / data["baseline_energy_kwh"]) * 100.0,
        2,
    )
    assert abs(data["energy_savings_percent"] - expected_pct) <= 0.05
    assert len(data["hourly_comparison"]) == 24
    assert len(data["room_comparison"]) == 12


def test_alert_generation_and_lifecycle(client, operator_headers):
    # Unit test AlertGenerator for vacant AC, vacant lights, over-capacity, comfort temp, fault
    gen = AlertGenerator()
    db = db_conn.SessionLocal()
    try:
        room = db.query(Room).filter(Room.room_type == "office").first()
        eqs = db.query(Equipment).filter(Equipment.room_id == room.id).all()
        eq_statuses = {eq.id: ("FAULT" if eq.equipment_type == "hvac" else "ON") for eq in eqs}
        alerts = gen.evaluate_room(
            room_id=room.id,
            room_name=room.name,
            room_type=room.room_type,
            floor_id=room.floor_id,
            floor_number=1,
            capacity=room.capacity,
            occupancy=0,
            temperature=29.0,
            light_status="ON",
            ac_status="ON",
            power_kw=5.0,
            equipment_list=eqs,
            equipment_statuses=eq_statuses,
            comfort_min=20.0,
            comfort_max=25.5,
            sim_time=datetime.now(timezone.utc),
        )
        alert_types = {a.alert_type for a in alerts}
        assert "ac_running_vacant" in alert_types
        assert "lights_on_vacant" in alert_types
        assert "temperature_out_of_range" in alert_types
        assert "equipment_malfunction" in alert_types
    finally:
        db.close()

    # Trigger an alert through room manual update (turn AC ON in empty office) and verify alerts endpoint
    rooms = client.get("/api/rooms").json()
    office = next(r for r in rooms if r["room_type"] == "office")
    client.put(
        f"/api/rooms/{office['id']}",
        json={"ac_status": "ON", "light_status": "ON", "current_occupancy": 0},
        headers=operator_headers,
    )
    # Run simulation step to persist alert evaluation or verify status became attention
    updated = client.get(f"/api/rooms/{office['id']}").json()
    assert updated["status"] == "attention"

    # Also run steps so DB alerts are generated and can be updated
    for _ in range(15):
        client.post("/api/simulation/step", headers=operator_headers)

    alerts_res = client.get("/api/alerts")
    assert alerts_res.status_code == 200
    assert alerts_res.json()["is_simulated"] is True
    if alerts_res.json()["alerts"]:
        aid = alerts_res.json()["alerts"][0]["id"]
        ack = client.put(f"/api/alerts/{aid}", json={"status": "acknowledged"}, headers=operator_headers)
        assert ack.status_code == 200
        assert ack.json()["status"] == "acknowledged"


def test_websocket_telemetry_and_reports(client, operator_headers):
    with client.websocket_connect("/ws/telemetry") as ws:
        initial = ws.receive_json()
        assert initial["type"] == "telemetry_update"
        assert initial["is_simulated"] is True
        assert len(initial["rooms"]) == 12

        ws.send_text("ping")
        pong = ws.receive_json()
        assert pong["type"] == "pong"

    client.post("/api/simulation/step", headers=operator_headers)
    e_rep = client.get("/api/reports/energy")
    assert e_rep.status_code == 200
    assert e_rep.json()["report_type"] == "energy_report"

    o_rep = client.get("/api/reports/occupancy")
    assert o_rep.status_code == 200
    assert o_rep.json()["report_type"] == "occupancy_report"
    assert len(o_rep.json()["rooms"]) == 12
