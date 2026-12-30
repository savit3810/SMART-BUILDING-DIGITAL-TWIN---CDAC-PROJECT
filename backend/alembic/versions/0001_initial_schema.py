"""Initial Smart Building Digital Twin schema (12 tables)

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-09 00:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False, unique=True),
        sa.Column("username", sa.String(length=100), nullable=False, unique=True),
        sa.Column("full_name", sa.String(length=200), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=50), nullable=False, server_default="admin"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_id", "users", ["id"])
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_username", "users", ["username"], unique=True)
    op.create_index("ix_users_role_active", "users", ["role", "is_active"])

    op.create_table(
        "buildings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=200), nullable=False, unique=True),
        sa.Column("code", sa.String(length=50), nullable=False, unique=True),
        sa.Column("address", sa.String(length=300), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("total_floors", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("electricity_tariff", sa.Float(), nullable=False, server_default="0.18"),
        sa.Column("comfort_temp_min", sa.Float(), nullable=False, server_default="20.0"),
        sa.Column("comfort_temp_max", sa.Float(), nullable=False, server_default="25.5"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_buildings_id", "buildings", ["id"])
    op.create_index("ix_buildings_code", "buildings", ["code"], unique=True)

    op.create_table(
        "scenarios",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=150), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("seed", sa.Integer(), nullable=False, server_default="42"),
        sa.Column("speed_multiplier", sa.Float(), nullable=False, server_default="60.0"),
        sa.Column("duration_hours", sa.Float(), nullable=False, server_default="24.0"),
        sa.Column("base_outdoor_temp", sa.Float(), nullable=False, server_default="20.0"),
        sa.Column("peak_outdoor_temp", sa.Float(), nullable=False, server_default="33.0"),
        sa.Column("occupancy_factor", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("fault_probability", sa.Float(), nullable=False, server_default="0.01"),
        sa.Column("config_json", sa.JSON(), nullable=True),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_scenarios_id", "scenarios", ["id"])

    op.create_table(
        "floors",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("building_id", sa.Integer(), sa.ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("floor_number", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("area_sqm", sa.Float(), nullable=False, server_default="420.0"),
        sa.Column("elevation_m", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_floors_id", "floors", ["id"])
    op.create_index("ix_floors_building_id", "floors", ["building_id"])
    op.create_index("ix_floors_building_number", "floors", ["building_id", "floor_number"], unique=True)

    op.create_table(
        "rooms",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("floor_id", sa.Integer(), sa.ForeignKey("floors.id", ondelete="CASCADE"), nullable=False),
        sa.Column("room_code", sa.String(length=40), nullable=False, unique=True),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("room_type", sa.String(length=50), nullable=False),
        sa.Column("capacity", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("area_sqm", sa.Float(), nullable=False, server_default="80.0"),
        sa.Column("pos_x", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("pos_z", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("width", sa.Float(), nullable=False, server_default="8.0"),
        sa.Column("depth", sa.Float(), nullable=False, server_default="6.0"),
        sa.Column("current_occupancy", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("current_temperature", sa.Float(), nullable=False, server_default="22.5"),
        sa.Column("light_status", sa.String(length=20), nullable=False, server_default="OFF"),
        sa.Column("ac_status", sa.String(length=20), nullable=False, server_default="OFF"),
        sa.Column("current_power_kw", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="available"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_rooms_id", "rooms", ["id"])
    op.create_index("ix_rooms_floor_id", "rooms", ["floor_id"])
    op.create_index("ix_rooms_room_code", "rooms", ["room_code"], unique=True)
    op.create_index("ix_rooms_room_type", "rooms", ["room_type"])
    op.create_index("ix_rooms_status", "rooms", ["status"])

    op.create_table(
        "equipment",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("room_id", sa.Integer(), sa.ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("equipment_type", sa.String(length=50), nullable=False),
        sa.Column("rated_power_kw", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("standby_power_kw", sa.Float(), nullable=False, server_default="0.05"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="OFF"),
        sa.Column("is_controllable", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_equipment_id", "equipment", ["id"])
    op.create_index("ix_equipment_room_id", "equipment", ["room_id"])
    op.create_index("ix_equipment_equipment_type", "equipment", ["equipment_type"])
    op.create_index("ix_equipment_room_type", "equipment", ["room_id", "equipment_type"])

    op.create_table(
        "schedules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("room_id", sa.Integer(), sa.ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("day_of_week", sa.String(length=20), nullable=False, server_default="weekday"),
        sa.Column("start_hour", sa.Integer(), nullable=False, server_default="8"),
        sa.Column("end_hour", sa.Integer(), nullable=False, server_default="18"),
        sa.Column("expected_occupancy_ratio", sa.Float(), nullable=False, server_default="0.75"),
        sa.Column("hvac_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("lighting_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("target_temp_c", sa.Float(), nullable=False, server_default="22.5"),
        sa.Column("notes", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_schedules_id", "schedules", ["id"])
    op.create_index("ix_schedules_room_id", "schedules", ["room_id"])

    op.create_table(
        "simulation_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("scenario_id", sa.Integer(), sa.ForeignKey("scenarios.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="idle"),
        sa.Column("speed_multiplier", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("seed", sa.Integer(), nullable=False, server_default="42"),
        sa.Column("simulated_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("total_ticks", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("notes", sa.String(length=300), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_simulation_runs_id", "simulation_runs", ["id"])
    op.create_index("ix_simulation_runs_scenario_id", "simulation_runs", ["scenario_id"])
    op.create_index("ix_simulation_runs_status", "simulation_runs", ["status"])

    op.create_table(
        "room_readings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("simulation_run_id", sa.Integer(), sa.ForeignKey("simulation_runs.id", ondelete="CASCADE"), nullable=True),
        sa.Column("room_id", sa.Integer(), sa.ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("simulated_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("occupancy", sa.Integer(), nullable=False),
        sa.Column("temperature", sa.Float(), nullable=False),
        sa.Column("light_status", sa.String(length=20), nullable=False),
        sa.Column("ac_status", sa.String(length=20), nullable=False),
        sa.Column("power_kw", sa.Float(), nullable=False),
        sa.Column("room_status", sa.String(length=30), nullable=False),
        sa.Column("is_simulated", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index("ix_room_readings_id", "room_readings", ["id"])
    op.create_index("ix_room_readings_simulation_run_id", "room_readings", ["simulation_run_id"])
    op.create_index("ix_room_readings_room_id", "room_readings", ["room_id"])
    op.create_index("ix_room_readings_timestamp", "room_readings", ["timestamp"])
    op.create_index("ix_room_readings_simulated_time", "room_readings", ["simulated_time"])
    op.create_index("ix_room_readings_room_sim_time", "room_readings", ["room_id", "simulated_time"])

    op.create_table(
        "equipment_readings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("simulation_run_id", sa.Integer(), sa.ForeignKey("simulation_runs.id", ondelete="CASCADE"), nullable=True),
        sa.Column("equipment_id", sa.Integer(), sa.ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False),
        sa.Column("room_id", sa.Integer(), sa.ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("simulated_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("power_kw", sa.Float(), nullable=False),
        sa.Column("is_simulated", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index("ix_equipment_readings_id", "equipment_readings", ["id"])
    op.create_index("ix_equipment_readings_simulation_run_id", "equipment_readings", ["simulation_run_id"])
    op.create_index("ix_equipment_readings_equipment_id", "equipment_readings", ["equipment_id"])
    op.create_index("ix_equipment_readings_room_id", "equipment_readings", ["room_id"])
    op.create_index("ix_equipment_readings_timestamp", "equipment_readings", ["timestamp"])

    op.create_table(
        "energy_readings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("simulation_run_id", sa.Integer(), sa.ForeignKey("simulation_runs.id", ondelete="CASCADE"), nullable=True),
        sa.Column("building_id", sa.Integer(), sa.ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("floor_id", sa.Integer(), sa.ForeignKey("floors.id", ondelete="CASCADE"), nullable=True),
        sa.Column("room_id", sa.Integer(), sa.ForeignKey("rooms.id", ondelete="CASCADE"), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("simulated_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("power_kw", sa.Float(), nullable=False),
        sa.Column("energy_kwh", sa.Float(), nullable=False),
        sa.Column("cost_usd", sa.Float(), nullable=False),
        sa.Column("strategy", sa.String(length=40), nullable=False, server_default="simulated_live"),
        sa.Column("is_simulated", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index("ix_energy_readings_id", "energy_readings", ["id"])
    op.create_index("ix_energy_readings_simulation_run_id", "energy_readings", ["simulation_run_id"])
    op.create_index("ix_energy_readings_building_id", "energy_readings", ["building_id"])
    op.create_index("ix_energy_readings_floor_id", "energy_readings", ["floor_id"])
    op.create_index("ix_energy_readings_room_id", "energy_readings", ["room_id"])
    op.create_index("ix_energy_readings_timestamp", "energy_readings", ["timestamp"])
    op.create_index("ix_energy_readings_simulated_time", "energy_readings", ["simulated_time"])

    op.create_table(
        "alerts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("simulation_run_id", sa.Integer(), sa.ForeignKey("simulation_runs.id", ondelete="SET NULL"), nullable=True),
        sa.Column("room_id", sa.Integer(), sa.ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False),
        sa.Column("floor_id", sa.Integer(), sa.ForeignKey("floors.id", ondelete="CASCADE"), nullable=False),
        sa.Column("equipment_id", sa.Integer(), sa.ForeignKey("equipment.id", ondelete="SET NULL"), nullable=True),
        sa.Column("alert_type", sa.String(length=80), nullable=False),
        sa.Column("severity", sa.String(length=30), nullable=False, server_default="medium"),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="active"),
        sa.Column("simulated_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_simulated", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_alerts_id", "alerts", ["id"])
    op.create_index("ix_alerts_simulation_run_id", "alerts", ["simulation_run_id"])
    op.create_index("ix_alerts_room_id", "alerts", ["room_id"])
    op.create_index("ix_alerts_floor_id", "alerts", ["floor_id"])
    op.create_index("ix_alerts_alert_type", "alerts", ["alert_type"])
    op.create_index("ix_alerts_severity", "alerts", ["severity"])
    op.create_index("ix_alerts_status", "alerts", ["status"])
    op.create_index("ix_alerts_status_severity", "alerts", ["status", "severity"])


def downgrade() -> None:
    op.drop_table("alerts")
    op.drop_table("energy_readings")
    op.drop_table("equipment_readings")
    op.drop_table("room_readings")
    op.drop_table("simulation_runs")
    op.drop_table("schedules")
    op.drop_table("equipment")
    op.drop_table("rooms")
    op.drop_table("floors")
    op.drop_table("scenarios")
    op.drop_table("buildings")
    op.drop_table("users")
