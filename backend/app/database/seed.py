from sqlalchemy.orm import Session
from app.core.security import hash_password
from app.models import (
    Building,
    Equipment,
    Floor,
    Room,
    Scenario,
    Schedule,
    User,
)


def seed_database(db: Session) -> Building:
    """Idempotently seed users, building, 3 floors, 12 rooms, equipment, schedules, and scenarios."""
    if not db.query(User).filter(User.email == "admin@smarttwin.edu").first():
        db.add(
            User(
                email="admin@smarttwin.edu",
                username="admin",
                full_name="Building Administrator",
                hashed_password=hash_password("Admin@123"),
                role="admin",
                is_active=True,
            )
        )
    if not db.query(User).filter(User.email == "operator@smarttwin.edu").first():
        db.add(
            User(
                email="operator@smarttwin.edu",
                username="operator",
                full_name="Facility Operator",
                hashed_password=hash_password("Operator@123"),
                role="operator",
                is_active=True,
            )
        )

    existing_building = db.query(Building).filter(Building.code == "AET-01").first()
    if existing_building:
        db.commit()
        return existing_building

    building = Building(
        name="Apex Engineering Tower",
        code="AET-01",
        address="CDAC Smart Campus, Sector 5",
        description="3-floor, 12-room smart office & academic engineering building digital twin.",
        total_floors=3,
        electricity_tariff=0.18,
        comfort_temp_min=20.0,
        comfort_temp_max=25.5,
    )
    db.add(building)
    db.flush()

    floor_specs = [
        (1, "Floor 1 — Innovation & Operations", 440.0, 0.0),
        (2, "Floor 2 — Engineering & Collaboration", 440.0, 4.0),
        (3, "Floor 3 — Analytics & Training", 440.0, 8.0),
    ]
    floors: dict[int, Floor] = {}
    for num, name, area, elev in floor_specs:
        fl = Floor(
            building_id=building.id,
            floor_number=num,
            name=name,
            area_sqm=area,
            elevation_m=elev,
        )
        db.add(fl)
        db.flush()
        floors[num] = fl

    # Exactly 12 rooms: 4 per floor (6 office, 2 meeting, 2 training, 2 utility)
    # Quadrants on each floor: (-5.5, -4.0), (5.5, -4.0), (-5.5, 4.0), (5.5, 4.0)
    room_specs = [
        # Floor 1
        (1, "F1-O1", "Operations Office 101", "office", 12, 95.0, -5.5, -4.0, 9.5, 7.0, 22.4, "available"),
        (1, "F1-O2", "Design Studio 102", "office", 10, 90.0, 5.5, -4.0, 9.5, 7.0, 22.6, "available"),
        (1, "F1-M1", "Board Meeting Room 103", "meeting", 14, 85.0, -5.5, 4.0, 9.5, 7.0, 22.2, "available"),
        (1, "F1-U1", "Main Server & Utility 104", "utility", 2, 65.0, 5.5, 4.0, 9.5, 7.0, 20.5, "utility"),
        # Floor 2
        (2, "F2-O1", "Software Lab 201", "office", 16, 110.0, -5.5, -4.0, 9.5, 7.0, 22.8, "available"),
        (2, "F2-O2", "IoT Research Office 202", "office", 12, 95.0, 5.5, -4.0, 9.5, 7.0, 22.5, "available"),
        (2, "F2-M1", "Collaboration Hub 203", "meeting", 10, 80.0, -5.5, 4.0, 9.5, 7.0, 22.3, "available"),
        (2, "F2-T1", "Simulation Training 204", "training", 24, 120.0, 5.5, 4.0, 9.5, 7.0, 22.7, "available"),
        # Floor 3
        (3, "F3-O1", "Analytics Office 301", "office", 12, 95.0, -5.5, -4.0, 9.5, 7.0, 22.4, "available"),
        (3, "F3-O2", "Project Office 302", "office", 10, 90.0, 5.5, -4.0, 9.5, 7.0, 22.5, "available"),
        (3, "F3-T1", "Auditorium Training 303", "training", 30, 140.0, -5.5, 4.0, 9.5, 7.0, 22.6, "available"),
        (3, "F3-U1", "HVAC & Electrical Plant 304", "utility", 2, 65.0, 5.5, 4.0, 9.5, 7.0, 21.0, "utility"),
    ]

    for fl_num, code, name, rtype, cap, area, px, pz, w, d, temp, status in room_specs:
        room = Room(
            floor_id=floors[fl_num].id,
            room_code=code,
            name=name,
            room_type=rtype,
            capacity=cap,
            area_sqm=area,
            pos_x=px,
            pos_z=pz,
            width=w,
            depth=d,
            current_occupancy=0,
            current_temperature=temp,
            light_status="OFF",
            ac_status="ON" if rtype == "utility" else "OFF",
            current_power_kw=3.2 if rtype == "utility" else 0.15,
            status=status,
        )
        db.add(room)
        db.flush()

        # Equipment per room type
        if rtype == "utility":
            eq_list = [
                Equipment(room_id=room.id, name=f"{code} Precision Chiller AC", equipment_type="hvac", rated_power_kw=3.4, standby_power_kw=0.2, status="ON", is_controllable=True),
                Equipment(room_id=room.id, name=f"{code} Utility LED Strip", equipment_type="lighting", rated_power_kw=0.25, standby_power_kw=0.01, status="OFF", is_controllable=True),
                Equipment(room_id=room.id, name=f"{code} Core Rack / Plant", equipment_type="server_rack", rated_power_kw=4.2, standby_power_kw=2.5, status="ON", is_controllable=False),
            ]
            sched = Schedule(
                room_id=room.id,
                name="24/7 Critical Infrastructure",
                day_of_week="all",
                start_hour=0,
                end_hour=24,
                expected_occupancy_ratio=0.35,
                hvac_enabled=True,
                lighting_enabled=False,
                target_temp_c=20.0,
                notes="Continuous cooling required for utility equipment.",
            )
        elif rtype == "training":
            eq_list = [
                Equipment(room_id=room.id, name=f"{code} Dual-Zone HVAC", equipment_type="hvac", rated_power_kw=4.5, standby_power_kw=0.15, status="OFF", is_controllable=True),
                Equipment(room_id=room.id, name=f"{code} Hall Lighting Grid", equipment_type="lighting", rated_power_kw=0.9, standby_power_kw=0.02, status="OFF", is_controllable=True),
                Equipment(room_id=room.id, name=f"{code} Lab Terminals & AV", equipment_type="av_system", rated_power_kw=2.6, standby_power_kw=0.18, status="STANDBY", is_controllable=True),
            ]
            sched = Schedule(
                room_id=room.id,
                name="Training Sessions (9 AM - 5 PM)",
                day_of_week="weekday",
                start_hour=9,
                end_hour=17,
                expected_occupancy_ratio=0.72,
                hvac_enabled=True,
                lighting_enabled=True,
                target_temp_c=22.5,
                notes="Scheduled workshops and lab sessions.",
            )
        elif rtype == "meeting":
            eq_list = [
                Equipment(room_id=room.id, name=f"{code} Split Inverter AC", equipment_type="hvac", rated_power_kw=2.6, standby_power_kw=0.1, status="OFF", is_controllable=True),
                Equipment(room_id=room.id, name=f"{code} Dimmable Ceiling LEDs", equipment_type="lighting", rated_power_kw=0.45, standby_power_kw=0.01, status="OFF", is_controllable=True),
                Equipment(room_id=room.id, name=f"{code} Smart Conferencing Rig", equipment_type="av_system", rated_power_kw=0.85, standby_power_kw=0.08, status="STANDBY", is_controllable=True),
            ]
            sched = Schedule(
                room_id=room.id,
                name="Intermittent Meetings (9 AM - 6 PM)",
                day_of_week="weekday",
                start_hour=9,
                end_hour=18,
                expected_occupancy_ratio=0.5,
                hvac_enabled=True,
                lighting_enabled=True,
                target_temp_c=22.5,
                notes="Meetings with occasional unoccupied gaps.",
            )
        else:  # office
            eq_list = [
                Equipment(room_id=room.id, name=f"{code} VRF HVAC Zone", equipment_type="hvac", rated_power_kw=2.8, standby_power_kw=0.12, status="OFF", is_controllable=True),
                Equipment(room_id=room.id, name=f"{code} Smart LED Panels", equipment_type="lighting", rated_power_kw=0.55, standby_power_kw=0.01, status="OFF", is_controllable=True),
                Equipment(room_id=room.id, name=f"{code} Workstation Plugs", equipment_type="plug_load", rated_power_kw=1.8, standby_power_kw=0.14, status="STANDBY", is_controllable=True),
            ]
            sched = Schedule(
                room_id=room.id,
                name="Standard Office Hours (8 AM - 6 PM)",
                day_of_week="weekday",
                start_hour=8,
                end_hour=18,
                expected_occupancy_ratio=0.78,
                hvac_enabled=True,
                lighting_enabled=True,
                target_temp_c=22.5,
                notes="Core weekday engineering schedule.",
            )

        db.add_all(eq_list)
        db.add(sched)

    scenarios = [
        Scenario(
            name="Standard Office Weekday",
            description="Typical weekday occupancy profile with morning ramp-up, lunch dip, and evening wind-down.",
            seed=42,
            speed_multiplier=60.0,
            duration_hours=24.0,
            base_outdoor_temp=20.0,
            peak_outdoor_temp=31.0,
            occupancy_factor=1.0,
            fault_probability=0.012,
            config_json={"waste_probability": 0.12, "overcrowd_probability": 0.03},
            is_default=True,
        ),
        Scenario(
            name="Peak Summer Heatwave",
            description="High ambient temperature (up to 39 C) stressing HVAC cooling capacity and energy draw.",
            seed=108,
            speed_multiplier=120.0,
            duration_hours=24.0,
            base_outdoor_temp=25.0,
            peak_outdoor_temp=39.0,
            occupancy_factor=1.1,
            fault_probability=0.02,
            config_json={"waste_probability": 0.16, "overcrowd_probability": 0.05},
            is_default=False,
        ),
        Scenario(
            name="Eco Smart-Campus Day",
            description="Lower waste probability with high-speed 24-hour demonstration.",
            seed=7,
            speed_multiplier=180.0,
            duration_hours=24.0,
            base_outdoor_temp=19.0,
            peak_outdoor_temp=27.5,
            occupancy_factor=0.85,
            fault_probability=0.005,
            config_json={"waste_probability": 0.05, "overcrowd_probability": 0.01},
            is_default=False,
        ),
    ]
    db.add_all(scenarios)
    db.commit()
    db.refresh(building)
    return building
