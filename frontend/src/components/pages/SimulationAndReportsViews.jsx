import React, { useState } from 'react';
import {
  Download,
  FastForward,
  FileBarChart,
  Pause,
  Play,
  RotateCcw,
  Settings as SettingsIcon,
  Sliders,
  StepForward,
} from 'lucide-react';

export function SimulationControlsView({
  simStatus,
  scenarios,
  onStart,
  onPause,
  onResume,
  onReset,
  onStep,
  onChangeSpeed,
  onToggleMode,
  canOperate,
}) {
  const [selectedScenario, setSelectedScenario] = useState(scenarios[0]?.id || '');
  const [seedInput, setSeedInput] = useState(simStatus?.seed || 42);
  const currentSpeed = simStatus?.speed_multiplier || 60;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-bold text-slate-900">Python Simulation Engine Controls</h2>
        <p className="text-xs text-slate-500">
          Control real-time simulated IoT generation, playback speed (up to 600× to simulate a 24h day in ~2.4 min), and reproducible seeds.
        </p>
      </div>

      {!canOperate && (
        <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-800 font-medium">
          Sign in as an Administrator or Operator (top-right button) to start, pause, or adjust simulation parameters.
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Playback & Status */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">Execution State</h3>
            <span
              className={`px-2.5 py-0.5 rounded-full text-xs font-bold uppercase ${
                simStatus?.status === 'running'
                  ? 'bg-emerald-100 text-emerald-700'
                  : simStatus?.status === 'paused'
                  ? 'bg-amber-100 text-amber-700'
                  : 'bg-slate-100 text-slate-700'
              }`}
            >
              {simStatus?.status || 'idle'}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-3 text-xs bg-slate-50 p-3 rounded-lg border border-slate-200">
            <div>
              <span className="text-slate-400 block">Simulated Clock</span>
              <span className="font-bold text-slate-800">
                {simStatus?.simulated_time ? new Date(simStatus.simulated_time).toLocaleString() : '--'}
              </span>
            </div>
            <div>
              <span className="text-slate-400 block">Outdoor Temp</span>
              <span className="font-bold text-orange-600">{simStatus?.outdoor_temp_c ?? 22}°C</span>
            </div>
            <div>
              <span className="text-slate-400 block">Total Ticks</span>
              <span className="font-bold text-slate-800">{simStatus?.total_ticks ?? 0}</span>
            </div>
            <div>
              <span className="text-slate-400 block">Speed</span>
              <span className="font-bold text-blue-600">{currentSpeed}×</span>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            {simStatus?.status === 'idle' && (
              <button
                disabled={!canOperate}
                onClick={() =>
                  onStart({
                    seed: Number(seedInput),
                    scenario_id: selectedScenario ? Number(selectedScenario) : null,
                    speed_multiplier: currentSpeed,
                  })
                }
                className="flex-1 py-2 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center justify-center gap-1.5 disabled:opacity-50"
              >
                <Play className="w-4 h-4" /> Start
              </button>
            )}
            {simStatus?.status === 'running' && (
              <button
                disabled={!canOperate}
                onClick={onPause}
                className="flex-1 py-2 px-3 rounded-lg bg-amber-500 hover:bg-amber-600 text-white text-xs font-semibold flex items-center justify-center gap-1.5 disabled:opacity-50"
              >
                <Pause className="w-4 h-4" /> Pause
              </button>
            )}
            {simStatus?.status === 'paused' && (
              <button
                disabled={!canOperate}
                onClick={onResume}
                className="flex-1 py-2 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center justify-center gap-1.5 disabled:opacity-50"
              >
                <Play className="w-4 h-4" /> Resume
              </button>
            )}
            <button
              disabled={!canOperate}
              onClick={onStep}
              className="py-2 px-3 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold flex items-center gap-1 disabled:opacity-50"
              title="Advance one tick"
            >
              <StepForward className="w-4 h-4" /> Step
            </button>
            <button
              disabled={!canOperate}
              onClick={() => onReset({ seed: Number(seedInput) })}
              className="py-2 px-3 rounded-lg bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold flex items-center gap-1 disabled:opacity-50"
            >
              <RotateCcw className="w-4 h-4" /> Reset
            </button>
          </div>
        </div>

        {/* Speed & Strategy Control */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
          <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
            <FastForward className="w-4 h-4 text-blue-600" /> Speed &amp; Control Strategy
          </h3>
          <div>
            <div className="flex justify-between text-xs mb-1">
              <span className="text-slate-600">Simulation Speed Multiplier</span>
              <span className="font-bold text-blue-600">{currentSpeed}×</span>
            </div>
            <input
              type="range"
              min="1"
              max="600"
              step="10"
              disabled={!canOperate}
              value={currentSpeed}
              onChange={(e) => onChangeSpeed(Number(e.target.value))}
              className="w-full accent-blue-600"
            />
            <div className="flex justify-between gap-1 mt-2">
              {[1, 60, 120, 300, 600].map((spd) => (
                <button
                  key={spd}
                  disabled={!canOperate}
                  onClick={() => onChangeSpeed(spd)}
                  className={`flex-1 py-1 rounded text-[11px] font-semibold border ${
                    currentSpeed === spd
                      ? 'bg-blue-600 text-white border-blue-600'
                      : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                  } disabled:opacity-50`}
                >
                  {spd}×
                </button>
              ))}
            </div>
          </div>

          <div className="pt-3 border-t border-slate-100 flex items-center justify-between">
            <div>
              <div className="text-xs font-bold text-slate-800">Occupancy-Aware Optimization</div>
              <div className="text-[11px] text-slate-500">Auto-shutoff vacant HVAC &amp; lighting during live run</div>
            </div>
            <button
              disabled={!canOperate}
              onClick={() => onToggleMode(!simStatus?.occupancy_aware_mode)}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-colors disabled:opacity-50 ${
                simStatus?.occupancy_aware_mode
                  ? 'bg-emerald-600 text-white'
                  : 'bg-slate-200 text-slate-700'
              }`}
            >
              {simStatus?.occupancy_aware_mode ? 'ENABLED' : 'STANDARD'}
            </button>
          </div>
        </div>

        {/* Reproducible Scenarios */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
          <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
            <Sliders className="w-4 h-4 text-teal-600" /> Reproducible Scenarios &amp; Seed
          </h3>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Scenario Preset</label>
            <select
              value={selectedScenario}
              onChange={(e) => setSelectedScenario(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-xs bg-white"
            >
              {scenarios.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} (Seed {s.seed} · {s.speed_multiplier}×)
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Deterministic Random Seed</label>
            <input
              type="number"
              min="1"
              value={seedInput}
              onChange={(e) => setSeedInput(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-xs"
            />
          </div>
          <p className="text-[11px] text-slate-500">
            Using the same scenario and random seed reproduces identical simulated IoT sensor trajectories.
          </p>
        </div>
      </div>
    </div>
  );
}

export function AnalyticsReportsView({ energyReport, occupancyReport, onRefreshReports }) {
  const downloadJson = (data, filename) => {
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-slate-900">Analytics &amp; Automated Reports</h2>
          <p className="text-xs text-slate-500">Pandas-aggregated building energy and space utilization reports (Simulated Data).</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={onRefreshReports}
            className="px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-xs font-semibold hover:bg-slate-50"
          >
            Refresh Reports
          </button>
          {energyReport && (
            <button
              onClick={() => downloadJson(energyReport, 'smart_building_energy_report.json')}
              className="px-3 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-semibold flex items-center gap-1"
            >
              <Download className="w-3.5 h-3.5" /> Export Energy JSON
            </button>
          )}
          {occupancyReport && (
            <button
              onClick={() => downloadJson(occupancyReport, 'smart_building_occupancy_report.json')}
              className="px-3 py-1.5 rounded-lg bg-teal-600 text-white text-xs font-semibold flex items-center gap-1"
            >
              <Download className="w-3.5 h-3.5" /> Export Occupancy JSON
            </button>
          )}
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm overflow-x-auto">
        <h3 className="text-sm font-bold text-slate-900 mb-3 flex items-center gap-2">
          <FileBarChart className="w-4 h-4 text-blue-600" /> Occupancy Utilization Report
          {occupancyReport && (
            <span className="ml-auto text-xs font-semibold text-teal-700 bg-teal-50 px-2.5 py-0.5 rounded-full">
              Building Utilization: {occupancyReport.building_utilization_percent}% ({occupancyReport.current_occupancy}/
              {occupancyReport.total_capacity})
            </span>
          )}
        </h3>
        <table className="w-full text-xs text-left">
          <thead className="text-slate-500 border-b border-slate-200">
            <tr>
              <th className="py-2">Code</th>
              <th className="py-2">Room Name</th>
              <th className="py-2">Type</th>
              <th className="py-2">Capacity</th>
              <th className="py-2">Current</th>
              <th className="py-2">Avg</th>
              <th className="py-2">Peak</th>
              <th className="py-2">Utilization</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {(occupancyReport?.rooms || []).map((r) => (
              <tr key={r.room_id}>
                <td className="py-2 font-mono font-semibold">{r.room_code}</td>
                <td className="py-2 font-medium text-slate-900">{r.room_name}</td>
                <td className="py-2 capitalize text-slate-500">{r.room_type}</td>
                <td className="py-2">{r.capacity}</td>
                <td className="py-2 font-semibold">{r.current_occupancy}</td>
                <td className="py-2">{r.average_occupancy}</td>
                <td className="py-2">{r.peak_occupancy}</td>
                <td className="py-2 font-semibold text-blue-600">{r.utilization_percent}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function SettingsView({ building, onUpdateBuilding, canAdmin, user, onActionError }) {
  const [tariff, setTariff] = useState(building?.electricity_tariff ?? 0.18);
  const [minTemp, setMinTemp] = useState(building?.comfort_temp_min ?? 20.0);
  const [maxTemp, setMaxTemp] = useState(building?.comfort_temp_max ?? 25.5);
  const [savedMsg, setSavedMsg] = useState('');

  const handleSave = async (e) => {
    e.preventDefault();
    setSavedMsg('');
    try {
      await onUpdateBuilding(building.id, {
        electricity_tariff: Number(tariff),
        comfort_temp_min: Number(minTemp),
        comfort_temp_max: Number(maxTemp),
      });
      setSavedMsg('Settings saved to database.');
    } catch (err) {
      onActionError(err.message);
    }
  };

  return (
    <div className="space-y-5 max-w-2xl">
      <div>
        <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
          <SettingsIcon className="w-5 h-5 text-slate-700" /> System Settings
        </h2>
        <p className="text-xs text-slate-500">Configure electricity tariff, thermal comfort thresholds, and view authenticated profile.</p>
      </div>

      <form onSubmit={handleSave} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
        <h3 className="text-sm font-bold text-slate-900">Tariff &amp; Thermal Comfort Configuration</h3>
        {savedMsg && (
          <div className="p-2.5 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-emerald-700 font-semibold">
            {savedMsg}
          </div>
        )}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Electricity Tariff ($/kWh)</label>
            <input
              type="number"
              step="0.01"
              min="0.01"
              disabled={!canAdmin}
              value={tariff}
              onChange={(e) => setTariff(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Min Comfort Temp (°C)</label>
            <input
              type="number"
              step="0.5"
              disabled={!canAdmin}
              value={minTemp}
              onChange={(e) => setMinTemp(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Max Comfort Temp (°C)</label>
            <input
              type="number"
              step="0.5"
              disabled={!canAdmin}
              value={maxTemp}
              onChange={(e) => setMaxTemp(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
        </div>
        {canAdmin ? (
          <button type="submit" className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold">
            Save Building Settings
          </button>
        ) : (
          <p className="text-xs text-amber-700">Sign in as Administrator to modify building settings.</p>
        )}
      </form>

      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm text-xs space-y-1.5">
        <h3 className="text-sm font-bold text-slate-900 mb-2">Session Profile</h3>
        {user ? (
          <>
            <div>Name: <strong>{user.full_name}</strong></div>
            <div>Email: <strong>{user.email}</strong></div>
            <div>Role: <strong className="uppercase text-teal-600">{user.role}</strong></div>
          </>
        ) : (
          <div className="text-slate-500">Browsing in public read-only monitoring mode.</div>
        )}
      </div>
    </div>
  );
}
