import React from 'react';
import {
  AirVent,
  Building,
  Cpu,
  Lightbulb,
  Thermometer,
  Users,
  X,
  Zap,
} from 'lucide-react';
import { STATUS_COLORS, STATUS_LABELS } from './RoomMesh';

export default function RoomInspectorPanel({ room, onClose, onToggleDevice, canControl }) {
  if (!room) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm h-full flex flex-col items-center justify-center text-center text-slate-500">
        <Building className="w-10 h-10 text-slate-300 mb-3" />
        <h3 className="text-sm font-bold text-slate-700">No Room Selected</h3>
        <p className="text-xs mt-1 max-w-xs">
          Click any room in the 3D building model to inspect real-time occupancy, temperature, HVAC, lighting, and power consumption.
        </p>
      </div>
    );
  }

  const statusColor = STATUS_COLORS[room.status] || STATUS_COLORS.available;
  const statusLabel = STATUS_LABELS[room.status] || room.status;

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm flex flex-col h-full overflow-hidden">
      <div className="px-5 py-4 bg-navy-900 text-white flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2">
            <span className="px-2 py-0.5 rounded bg-slate-800 text-teal-300 text-xs font-mono font-bold">
              {room.room_code} (ID #{room.id})
            </span>
            <span
              className="px-2 py-0.5 rounded-full text-[11px] font-bold text-white"
              style={{ backgroundColor: statusColor }}
            >
              {statusLabel}
            </span>
          </div>
          <h3 className="text-base font-bold mt-1.5">{room.name}</h3>
          <p className="text-xs text-slate-400 capitalize">
            Floor {room.floor_number} · {room.room_type} Zone · Simulated Telemetry
          </p>
        </div>
        <button onClick={onClose} className="text-slate-400 hover:text-white p-1">
          <X className="w-4 h-4" />
        </button>
      </div>

      <div className="p-5 space-y-4 overflow-y-auto flex-1">
        <div className="grid grid-cols-2 gap-3">
          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
            <div className="flex items-center gap-1.5 text-xs text-slate-500">
              <Users className="w-3.5 h-3.5 text-blue-600" /> Occupancy
            </div>
            <div className="mt-1 text-lg font-bold text-slate-900">
              {room.occupancy} <span className="text-xs font-normal text-slate-500">/ {room.capacity}</span>
            </div>
          </div>

          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
            <div className="flex items-center gap-1.5 text-xs text-slate-500">
              <Thermometer className="w-3.5 h-3.5 text-orange-500" /> Temperature
            </div>
            <div className="mt-1 text-lg font-bold text-slate-900">
              {Number(room.temperature).toFixed(1)} °C
            </div>
          </div>

          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
            <div className="flex items-center gap-1.5 text-xs text-slate-500">
              <Lightbulb className="w-3.5 h-3.5 text-amber-500" /> Lights Status
            </div>
            <div className="mt-1 flex items-center justify-between">
              <span
                className={`text-sm font-bold ${
                  room.light_status === 'ON' ? 'text-amber-600' : 'text-slate-600'
                }`}
              >
                {room.light_status}
              </span>
              {canControl && (
                <button
                  onClick={() =>
                    onToggleDevice(room.id, {
                      light_status: room.light_status === 'ON' ? 'OFF' : 'ON',
                    })
                  }
                  className="px-2 py-0.5 text-[11px] font-semibold rounded bg-slate-200 hover:bg-slate-300 text-slate-800"
                >
                  Toggle
                </button>
              )}
            </div>
          </div>

          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
            <div className="flex items-center gap-1.5 text-xs text-slate-500">
              <AirVent className="w-3.5 h-3.5 text-cyan-600" /> AC Status
            </div>
            <div className="mt-1 flex items-center justify-between">
              <span
                className={`text-sm font-bold ${
                  room.ac_status === 'ON'
                    ? 'text-cyan-700'
                    : room.ac_status === 'FAULT'
                    ? 'text-rose-600'
                    : 'text-slate-600'
                }`}
              >
                {room.ac_status}
              </span>
              {canControl && (
                <button
                  onClick={() =>
                    onToggleDevice(room.id, {
                      ac_status: room.ac_status === 'ON' ? 'OFF' : 'ON',
                    })
                  }
                  className="px-2 py-0.5 text-[11px] font-semibold rounded bg-slate-200 hover:bg-slate-300 text-slate-800"
                >
                  Toggle
                </button>
              )}
            </div>
          </div>
        </div>

        <div className="p-3.5 rounded-xl bg-gradient-to-r from-blue-50 to-teal-50 border border-blue-200 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Zap className="w-5 h-5 text-blue-600" />
            <div>
              <div className="text-xs text-slate-600 font-medium">Real-Time Power Draw</div>
              <div className="text-lg font-bold text-slate-900">{Number(room.power_kw).toFixed(3)} kW</div>
            </div>
          </div>
          <span className="text-[10px] font-semibold px-2 py-1 rounded bg-white text-teal-700 border border-teal-200">
            Live Telemetry
          </span>
        </div>

        <div>
          <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider mb-2 flex items-center gap-1.5">
            <Cpu className="w-3.5 h-3.5 text-slate-500" /> Room Equipment
          </h4>
          <div className="space-y-2">
            {(room.equipment || []).map((eq) => (
              <div
                key={eq.id}
                className="flex items-center justify-between p-2.5 rounded-lg border border-slate-200 bg-slate-50/70 text-xs"
              >
                <div>
                  <div className="font-semibold text-slate-800">{eq.name}</div>
                  <div className="text-[11px] text-slate-500 capitalize">
                    {eq.equipment_type.replace('_', ' ')} · Rated {eq.rated_power_kw} kW
                  </div>
                </div>
                <span
                  className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                    eq.status === 'ON'
                      ? 'bg-emerald-100 text-emerald-700'
                      : eq.status === 'FAULT'
                      ? 'bg-rose-100 text-rose-700'
                      : eq.status === 'STANDBY'
                      ? 'bg-amber-100 text-amber-700'
                      : 'bg-slate-200 text-slate-600'
                  }`}
                >
                  {eq.status}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
