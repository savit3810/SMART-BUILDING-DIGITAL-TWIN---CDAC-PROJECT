import React, { useState } from 'react';
import { AlertTriangle, Check, Cpu, Play, ShieldAlert, TrendingDown, Zap } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

export function EnergyManagementView({
  energySummary,
  floorEnergy,
  roomEnergy,
  equipmentEnergy,
  optimization,
  onRunOptimization,
  canOperate,
  onUpdateTariff,
  building,
}) {
  const [tariffInput, setTariffInput] = useState(building?.electricity_tariff ?? 0.18);
  const [runningOpt, setRunningOpt] = useState(false);

  const handleRunOpt = async () => {
    setRunningOpt(true);
    try {
      await onRunOptimization();
    } finally {
      setRunningOpt(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-slate-900">Energy Management &amp; Occupancy-Aware Optimization</h2>
          <p className="text-xs text-slate-500">
            Power = Sum(Active Equipment) · Energy (kWh) = Power (kW) × Time (h) · Simulated Telemetry
          </p>
        </div>
        <div className="flex items-center gap-2">
          {building && canOperate && (
            <div className="flex items-center gap-1.5 bg-white border border-slate-200 rounded-lg px-3 py-1.5 text-xs">
              <span className="text-slate-500">Tariff ($/kWh):</span>
              <input
                type="number"
                step="0.01"
                min="0.01"
                value={tariffInput}
                onChange={(e) => setTariffInput(e.target.value)}
                className="w-16 px-1.5 py-0.5 border border-slate-300 rounded text-xs font-semibold"
              />
              <button
                onClick={() => onUpdateTariff(building.id, Number(tariffInput))}
                className="px-2 py-0.5 rounded bg-slate-800 text-white font-semibold"
              >
                Save
              </button>
            </div>
          )}
          <button
            onClick={handleRunOpt}
            disabled={runningOpt}
            className="px-4 py-2 rounded-lg bg-gradient-to-r from-blue-600 to-teal-600 text-white text-xs font-semibold flex items-center gap-1.5 shadow-sm hover:opacity-95 disabled:opacity-60"
          >
            <Play className="w-3.5 h-3.5" />
            {runningOpt ? 'Running Simulation...' : 'Run Strategy A vs B Comparison'}
          </button>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
          <div className="text-xs text-slate-500">Current Power Demand</div>
          <div className="text-2xl font-bold text-slate-900 mt-1">
            {(energySummary?.current_power_kw ?? 0).toFixed(2)} kW
          </div>
          <div className="text-[11px] text-teal-600 mt-1">Real-time simulated aggregate</div>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
          <div className="text-xs text-slate-500">Accumulated Daily Energy</div>
          <div className="text-2xl font-bold text-slate-900 mt-1">
            {(energySummary?.daily_energy_kwh ?? 0).toFixed(2)} kWh
          </div>
          <div className="text-[11px] text-slate-500 mt-1">
            Est. Cost: ${(energySummary?.estimated_cost_usd ?? 0).toFixed(2)}
          </div>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
          <div className="text-xs text-slate-500">Strategy B Savings (24h Sim)</div>
          <div className="text-2xl font-bold text-emerald-600 mt-1">
            {optimization ? `${optimization.energy_savings_percent}%` : '--'}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">
            {optimization ? `${optimization.energy_saved_kwh} kWh saved vs Strategy A` : 'Run optimization'}
          </div>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
          <div className="text-xs text-slate-500">Estimated Cost Reduction</div>
          <div className="text-2xl font-bold text-blue-600 mt-1">
            {optimization ? `$${optimization.estimated_cost_savings_usd}` : '--'}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">
            Comfort Violations: {optimization?.optimized_comfort_violations ?? 0} (Opt) vs{' '}
            {optimization?.baseline_comfort_violations ?? 0} (Base)
          </div>
        </div>
      </div>

      {/* Strategy Comparison Detail */}
      {optimization && (
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                <TrendingDown className="w-4 h-4 text-emerald-600" />
                Occupancy-Aware Optimization Results (24-Hour Simulated Benchmark)
              </h3>
              <p className="text-xs text-slate-500">
                Baseline: {optimization.baseline_energy_kwh} kWh (${optimization.baseline_cost_usd}) vs Optimized:{' '}
                {optimization.optimized_energy_kwh} kWh (${optimization.optimized_cost_usd})
              </p>
            </div>
            <span className="px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 text-xs font-bold">
              {optimization.energy_savings_percent}% Calculated Savings
            </span>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={optimization.room_comparison}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="room_name" tick={{ fontSize: 10 }} interval={0} angle={-15} textAnchor="end" height={55} />
                <YAxis tick={{ fontSize: 11 }} unit=" kWh" />
                <Tooltip />
                <Legend />
                <Bar dataKey="baseline_kwh" name="Strategy A: Fixed Schedule" fill="#f87171" radius={[3, 3, 0, 0]} />
                <Bar dataKey="optimized_kwh" name="Strategy B: Occupancy-Aware" fill="#10b981" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Room-wise and Equipment-wise tables */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm overflow-x-auto">
          <h3 className="text-sm font-bold text-slate-900 mb-3 flex items-center gap-2">
            <Zap className="w-4 h-4 text-amber-500" /> Room-Wise Energy Breakdown
          </h3>
          <table className="w-full text-xs text-left">
            <thead className="text-slate-500 border-b border-slate-200">
              <tr>
                <th className="py-2">Room</th>
                <th className="py-2">Floor</th>
                <th className="py-2">Power</th>
                <th className="py-2">Energy</th>
                <th className="py-2">Est. Cost</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {roomEnergy.map((r) => (
                <tr key={r.room_id}>
                  <td className="py-2 font-semibold text-slate-800">{r.room_name}</td>
                  <td className="py-2 text-slate-500">F{r.floor_number}</td>
                  <td className="py-2 font-medium text-blue-600">{r.current_power_kw.toFixed(2)} kW</td>
                  <td className="py-2">{r.energy_kwh.toFixed(3)} kWh</td>
                  <td className="py-2">${r.estimated_cost_usd.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm overflow-x-auto">
          <h3 className="text-sm font-bold text-slate-900 mb-3 flex items-center gap-2">
            <Cpu className="w-4 h-4 text-blue-600" /> Equipment Category Energy &amp; Floor Totals
          </h3>
          <table className="w-full text-xs text-left mb-5">
            <thead className="text-slate-500 border-b border-slate-200">
              <tr>
                <th className="py-2">Category</th>
                <th className="py-2">Units</th>
                <th className="py-2">Active</th>
                <th className="py-2">Live Power</th>
                <th className="py-2">Rated Max</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {equipmentEnergy.map((eq) => (
                <tr key={eq.equipment_type}>
                  <td className="py-2 font-semibold capitalize">{eq.equipment_type.replace('_', ' ')}</td>
                  <td className="py-2">{eq.unit_count}</td>
                  <td className="py-2 text-emerald-600 font-semibold">{eq.active_units}</td>
                  <td className="py-2 text-blue-600 font-semibold">{eq.current_power_kw.toFixed(2)} kW</td>
                  <td className="py-2 text-slate-500">{eq.total_rated_kw.toFixed(2)} kW</td>
                </tr>
              ))}
            </tbody>
          </table>

          <h4 className="text-xs font-bold text-slate-700 uppercase mb-2">Floor-Wise Summary</h4>
          <div className="space-y-2">
            {floorEnergy.map((fl) => (
              <div key={fl.floor_id} className="flex items-center justify-between p-2.5 rounded-lg bg-slate-50 text-xs">
                <span className="font-semibold text-slate-800">{fl.floor_name}</span>
                <span className="text-slate-600">
                  {fl.current_power_kw.toFixed(2)} kW · {fl.energy_kwh.toFixed(2)} kWh (${fl.estimated_cost_usd.toFixed(2)})
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export function EquipmentMonitoringView({ equipment, rooms, onUpdateEquipment, canOperate, onActionError }) {
  const [typeFilter, setTypeFilter] = useState('all');
  const roomMap = Object.fromEntries(rooms.map((r) => [r.id, r]));

  const filtered = equipment.filter((eq) => typeFilter === 'all' || eq.equipment_type === typeFilter);

  const toggleStatus = async (eq) => {
    try {
      const next = eq.status === 'ON' ? 'OFF' : 'ON';
      await onUpdateEquipment(eq.id, { status: next });
    } catch (err) {
      onActionError(err.message);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-slate-900">Equipment Monitoring</h2>
          <p className="text-xs text-slate-500">Live status of HVAC units, lighting arrays, workstations, AV systems, and server racks.</p>
        </div>
        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="px-3 py-1.5 rounded-lg border border-slate-300 text-xs bg-white"
        >
          <option value="all">All Equipment Types</option>
          <option value="hvac">HVAC</option>
          <option value="lighting">Lighting</option>
          <option value="plug_load">Workstations / Plug Load</option>
          <option value="av_system">AV &amp; Training Terminals</option>
          <option value="server_rack">Server / Utility Plant</option>
        </select>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-x-auto">
        <table className="w-full text-xs text-left">
          <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
            <tr>
              <th className="px-4 py-3">Device Name</th>
              <th className="px-4 py-3">Room</th>
              <th className="px-4 py-3">Type</th>
              <th className="px-4 py-3">Rated Power</th>
              <th className="px-4 py-3">Status</th>
              {canOperate && <th className="px-4 py-3 text-right">Control</th>}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {filtered.map((eq) => {
              const r = roomMap[eq.room_id];
              return (
                <tr key={eq.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-semibold text-slate-900">{eq.name}</td>
                  <td className="px-4 py-3 text-slate-600">{r ? `${r.room_code} · ${r.name}` : `Room #${eq.room_id}`}</td>
                  <td className="px-4 py-3 capitalize text-slate-600">{eq.equipment_type.replace('_', ' ')}</td>
                  <td className="px-4 py-3 font-medium">{eq.rated_power_kw} kW</td>
                  <td className="px-4 py-3">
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
                  </td>
                  {canOperate && (
                    <td className="px-4 py-3 text-right">
                      {eq.is_controllable ? (
                        <button
                          onClick={() => toggleStatus(eq)}
                          className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-white text-[11px] font-semibold"
                        >
                          Turn {eq.status === 'ON' ? 'OFF' : 'ON'}
                        </button>
                      ) : (
                        <span className="text-[11px] text-slate-400">Critical 24/7</span>
                      )}
                    </td>
                  )}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function AlertsView({ alerts, onUpdateAlert, canOperate, onActionError }) {
  const [statusFilter, setStatusFilter] = useState('all');
  const [severityFilter, setSeverityFilter] = useState('all');
  const [sortBy, setSortBy] = useState('newest');

  const filtered = alerts
    .filter((a) => (statusFilter === 'all' ? true : a.status === statusFilter))
    .filter((a) => (severityFilter === 'all' ? true : a.severity === severityFilter))
    .sort((a, b) => {
      if (sortBy === 'oldest') return a.id - b.id;
      if (sortBy === 'severity') return a.severity.localeCompare(b.severity);
      return b.id - a.id;
    });

  const handleStatus = async (id, nextStatus) => {
    try {
      await onUpdateAlert(id, nextStatus);
    } catch (err) {
      onActionError(err.message);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-slate-900">Intelligent Alerts &amp; Notifications</h2>
          <p className="text-xs text-slate-500">Automated anomaly detection for vacant HVAC/lighting waste, comfort deviations, over-capacity, and faults.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="px-2.5 py-1.5 rounded-lg border border-slate-300 text-xs bg-white">
            <option value="all">All Statuses</option>
            <option value="active">Active</option>
            <option value="acknowledged">Acknowledged</option>
            <option value="resolved">Resolved</option>
          </select>
          <select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)} className="px-2.5 py-1.5 rounded-lg border border-slate-300 text-xs bg-white">
            <option value="all">All Severities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
          <select value={sortBy} onChange={(e) => setSortBy(e.target.value)} className="px-2.5 py-1.5 rounded-lg border border-slate-300 text-xs bg-white">
            <option value="newest">Newest First</option>
            <option value="oldest">Oldest First</option>
            <option value="severity">By Severity</option>
          </select>
        </div>
      </div>

      <div className="space-y-3">
        {filtered.length === 0 && (
          <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-sm text-slate-500">
            No alerts match the selected filters. Start the simulation to monitor real-time anomaly detection.
          </div>
        )}
        {filtered.map((a) => (
          <div key={a.id} className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-start gap-3">
              <div
                className={`p-2 rounded-lg ${
                  a.severity === 'critical' || a.severity === 'high'
                    ? 'bg-rose-50 text-rose-600'
                    : a.severity === 'medium'
                    ? 'bg-orange-50 text-orange-600'
                    : 'bg-amber-50 text-amber-600'
                }`}
              >
                {a.severity === 'critical' ? <ShieldAlert className="w-5 h-5" /> : <AlertTriangle className="w-5 h-5" />}
              </div>
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-sm font-bold text-slate-900">{a.title}</span>
                  <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded bg-slate-100 text-slate-700">
                    {a.severity}
                  </span>
                  <span
                    className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded ${
                      a.status === 'active'
                        ? 'bg-rose-100 text-rose-700'
                        : a.status === 'acknowledged'
                        ? 'bg-amber-100 text-amber-700'
                        : 'bg-emerald-100 text-emerald-700'
                    }`}
                  >
                    {a.status}
                  </span>
                </div>
                <p className="text-xs text-slate-600 mt-1">{a.description}</p>
                <p className="text-[11px] text-slate-400 mt-1">
                  Room: {a.room_name} · Floor {a.floor_number} · Sim Time: {new Date(a.simulated_time).toLocaleString()}
                </p>
              </div>
            </div>

            {canOperate && a.status !== 'resolved' && (
              <div className="flex items-center gap-2">
                {a.status === 'active' && (
                  <button
                    onClick={() => handleStatus(a.id, 'acknowledged')}
                    className="px-3 py-1.5 rounded-lg border border-slate-300 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    Acknowledge
                  </button>
                )}
                <button
                  onClick={() => handleStatus(a.id, 'resolved')}
                  className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center gap-1"
                >
                  <Check className="w-3.5 h-3.5" /> Resolve
                </button>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
