import React, { useState } from 'react';
import { Building2, DoorOpen, Layers, Plus, Search, Thermometer, Users, Zap } from 'lucide-react';
import { STATUS_COLORS, STATUS_LABELS } from '../three/RoomMesh';

export function BuildingManagementView({ buildings, onUpdateBuilding, onCreateBuilding, canAdmin, onActionError }) {
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ name: '', code: '', address: '', total_floors: 3, electricity_tariff: 0.18 });

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await onCreateBuilding(form);
      setShowCreate(false);
      setForm({ name: '', code: '', address: '', total_floors: 3, electricity_tariff: 0.18 });
    } catch (err) {
      onActionError(err.message);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900">Building Management</h2>
          <p className="text-xs text-slate-500">Manage registered smart buildings, tariffs, and thermal comfort bounds.</p>
        </div>
        {canAdmin && (
          <button
            onClick={() => setShowCreate((v) => !v)}
            className="px-3.5 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold flex items-center gap-1.5"
          >
            <Plus className="w-4 h-4" /> Add Building
          </button>
        )}
      </div>

      {showCreate && (
        <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm grid grid-cols-1 md:grid-cols-3 gap-4">
          <input
            required
            placeholder="Building Name"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            className="px-3 py-2 rounded-lg border border-slate-300 text-sm"
          />
          <input
            required
            placeholder="Code (e.g. AET-02)"
            value={form.code}
            onChange={(e) => setForm({ ...form, code: e.target.value })}
            className="px-3 py-2 rounded-lg border border-slate-300 text-sm"
          />
          <input
            placeholder="Address"
            value={form.address}
            onChange={(e) => setForm({ ...form, address: e.target.value })}
            className="px-3 py-2 rounded-lg border border-slate-300 text-sm"
          />
          <div className="md:col-span-3 flex justify-end gap-2">
            <button type="button" onClick={() => setShowCreate(false)} className="px-3 py-1.5 text-xs rounded-lg border border-slate-300">
              Cancel
            </button>
            <button type="submit" className="px-4 py-1.5 text-xs font-semibold rounded-lg bg-teal-600 text-white">
              Save Building
            </button>
          </div>
        </form>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {buildings.map((b) => (
          <div key={b.id} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-3">
                <div className="p-2.5 rounded-xl bg-blue-50 text-blue-600">
                  <Building2 className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-slate-900">{b.name}</h3>
                  <p className="text-xs text-slate-500">Code: {b.code} · {b.address}</p>
                </div>
              </div>
              <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 text-xs font-semibold">
                Active Twin
              </span>
            </div>
            <p className="mt-3 text-xs text-slate-600">{b.description}</p>
            <div className="mt-4 grid grid-cols-3 gap-3 pt-3 border-t border-slate-100 text-xs">
              <div>
                <span className="text-slate-400 block">Floors</span>
                <span className="font-bold text-slate-800">{b.total_floors}</span>
              </div>
              <div>
                <span className="text-slate-400 block">Tariff</span>
                <span className="font-bold text-slate-800">${b.electricity_tariff}/kWh</span>
              </div>
              <div>
                <span className="text-slate-400 block">Comfort Band</span>
                <span className="font-bold text-slate-800">
                  {b.comfort_temp_min}–{b.comfort_temp_max}°C
                </span>
              </div>
            </div>
            {canAdmin && (
              <div className="mt-4 flex justify-end">
                <button
                  onClick={async () => {
                    try {
                      const nextTariff = Number((b.electricity_tariff + 0.02).toFixed(2));
                      await onUpdateBuilding(b.id, { electricity_tariff: nextTariff });
                    } catch (err) {
                      onActionError(err.message);
                    }
                  }}
                  className="text-xs font-semibold text-blue-600 hover:underline"
                >
                  Quick Bump Tariff (+$0.02)
                </button>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export function FloorManagementView({ floors, floorEnergy, rooms }) {
  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-lg font-bold text-slate-900">Floor Management</h2>
        <p className="text-xs text-slate-500">Floor-by-floor structural layout, occupancy, and real-time electrical demand.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {floors.map((fl) => {
          const flRooms = rooms.filter((r) => r.floor_number === fl.floor_number);
          const metrics = floorEnergy.find((fe) => fe.floor_number === fl.floor_number);
          return (
            <div key={fl.id} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm flex flex-col">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2.5">
                  <div className="p-2 rounded-lg bg-teal-50 text-teal-600">
                    <Layers className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-slate-900">{fl.name}</h3>
                    <p className="text-xs text-slate-500">
                      Level {fl.floor_number} · {fl.area_sqm} m² · Elevation {fl.elevation_m}m
                    </p>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-2 my-3 p-3 rounded-lg bg-slate-50 border border-slate-200 text-center">
                <div>
                  <div className="text-[11px] text-slate-500">Occupancy</div>
                  <div className="text-sm font-bold text-slate-900">{metrics?.total_occupancy ?? 0}</div>
                </div>
                <div>
                  <div className="text-[11px] text-slate-500">Power</div>
                  <div className="text-sm font-bold text-blue-600">{(metrics?.current_power_kw ?? 0).toFixed(2)} kW</div>
                </div>
                <div>
                  <div className="text-[11px] text-slate-500">Energy</div>
                  <div className="text-sm font-bold text-teal-600">{(metrics?.energy_kwh ?? 0).toFixed(2)} kWh</div>
                </div>
              </div>

              <div className="space-y-2 mt-1">
                {flRooms.map((r) => (
                  <div key={r.id} className="flex items-center justify-between text-xs p-2 rounded-md border border-slate-100">
                    <div className="flex items-center gap-2">
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{ backgroundColor: STATUS_COLORS[r.status] || '#10b981' }}
                      />
                      <span className="font-semibold text-slate-800">{r.name}</span>
                    </div>
                    <span className="text-slate-500">
                      {r.occupancy}/{r.capacity} · {r.temperature?.toFixed(1)}°C
                    </span>
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function RoomMonitoringView({ rooms, onInspectRoom }) {
  const [search, setSearch] = useState('');
  const [floorFilter, setFloorFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');

  const filtered = rooms.filter((r) => {
    const matchSearch =
      r.name.toLowerCase().includes(search.toLowerCase()) ||
      r.room_code.toLowerCase().includes(search.toLowerCase());
    const matchFloor = floorFilter === 'all' || r.floor_number === Number(floorFilter);
    const matchStatus = statusFilter === 'all' || r.status === statusFilter;
    return matchSearch && matchFloor && matchStatus;
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-slate-900">Room Monitoring (12 Smart Zones)</h2>
          <p className="text-xs text-slate-500">Live simulated room conditions synchronized with the 3D Digital Twin.</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search room..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="pl-8 pr-3 py-1.5 rounded-lg border border-slate-300 text-xs bg-white"
            />
          </div>
          <select
            value={floorFilter}
            onChange={(e) => setFloorFilter(e.target.value)}
            className="px-2.5 py-1.5 rounded-lg border border-slate-300 text-xs bg-white"
          >
            <option value="all">All Floors</option>
            <option value="1">Floor 1</option>
            <option value="2">Floor 2</option>
            <option value="3">Floor 3</option>
          </select>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-2.5 py-1.5 rounded-lg border border-slate-300 text-xs bg-white"
          >
            <option value="all">All Statuses</option>
            <option value="available">Available</option>
            <option value="occupied">Occupied</option>
            <option value="attention">Attention Required</option>
            <option value="utility">Utility</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
        {filtered.map((room) => {
          const color = STATUS_COLORS[room.status] || '#10b981';
          return (
            <div
              key={room.id}
              onClick={() => onInspectRoom(room.id)}
              className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm hover:shadow-md hover:border-blue-300 cursor-pointer transition-all"
            >
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-mono font-bold text-slate-600 bg-slate-100 px-2 py-0.5 rounded">
                  {room.room_code}
                </span>
                <span
                  className="px-2 py-0.5 rounded-full text-[10px] font-bold text-white"
                  style={{ backgroundColor: color }}
                >
                  {STATUS_LABELS[room.status] || room.status}
                </span>
              </div>
              <h3 className="text-sm font-bold text-slate-900 truncate">{room.name}</h3>
              <p className="text-[11px] text-slate-500 capitalize mb-3">
                Floor {room.floor_number} · {room.room_type}
              </p>
              <div className="grid grid-cols-3 gap-2 text-xs pt-2 border-t border-slate-100">
                <div className="flex items-center gap-1 text-slate-700">
                  <Users className="w-3.5 h-3.5 text-blue-500" />
                  <span>
                    {room.occupancy}/{room.capacity}
                  </span>
                </div>
                <div className="flex items-center gap-1 text-slate-700">
                  <Thermometer className="w-3.5 h-3.5 text-orange-500" />
                  <span>{room.temperature?.toFixed(1)}°C</span>
                </div>
                <div className="flex items-center gap-1 text-slate-700">
                  <Zap className="w-3.5 h-3.5 text-amber-500" />
                  <span>{room.power_kw?.toFixed(2)}kW</span>
                </div>
              </div>
              <div className="mt-2.5 flex items-center justify-between text-[11px] text-slate-500">
                <span>Lights: <strong>{room.light_status}</strong></span>
                <span>AC: <strong>{room.ac_status}</strong></span>
                <span className="text-blue-600 font-semibold flex items-center gap-0.5">
                  <DoorOpen className="w-3 h-3" /> 3D
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
