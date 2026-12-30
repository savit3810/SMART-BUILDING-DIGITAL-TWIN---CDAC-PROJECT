import React from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

const PIE_COLORS = ['#0ea5e9', '#14b8a6', '#f59e0b', '#6366f1', '#ef4444'];

function ChartCard({ title, subtitle, compact = false, children }) {
  return (
    <div className={`bg-white rounded-xl border border-slate-200 ${compact ? 'p-3.5' : 'p-5'} shadow-sm flex flex-col`}>
      <div className="flex items-center justify-between mb-3">
        <div>
          <h3 className={`${compact ? 'text-xs' : 'text-sm'} font-bold text-slate-900`}>{title}</h3>
          {subtitle && <p className="text-[11px] text-slate-500">{subtitle}</p>}
        </div>
        <span className="text-[10px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded bg-slate-100 text-slate-600">
          Simulated
        </span>
      </div>
      <div className={`${compact ? 'h-48' : 'h-64'} w-full`}>{children}</div>
    </div>
  );
}

export default function ChartsPanel({
  powerSeries = [],
  hourlyEnergy = [],
  floorEnergy = [],
  rooms = [],
  equipmentEnergy = [],
  optimization = null,
  singleColumn = false,
}) {
  const occupancyData = rooms.map((r) => ({
    name: r.room_code,
    occupancy: r.occupancy,
    capacity: r.capacity,
    temp: r.temperature,
  }));

  const hvacData = equipmentEnergy.length
    ? equipmentEnergy.map((eq) => ({
        name: eq.equipment_type.replace('_', ' ').toUpperCase(),
        power_kw: eq.current_power_kw,
        active: eq.active_units,
      }))
    : [{ name: 'NO DATA', power_kw: 0, active: 0 }];

  const dailyUsageData = hourlyEnergy.length
    ? hourlyEnergy.map((h, idx) => ({
        hour: h.hour,
        energy_kwh: h.energy_kwh,
        cumulative_kwh: Number(
          hourlyEnergy
            .slice(0, idx + 1)
            .reduce((acc, item) => acc + item.energy_kwh, 0)
            .toFixed(2)
        ),
      }))
    : [{ hour: '08:00', energy_kwh: 0, cumulative_kwh: 0 }];

  const savingsComparison = optimization?.hourly_comparison || [];

  return (
    <div className={`grid grid-cols-1 ${singleColumn ? 'gap-3.5' : 'lg:grid-cols-2 gap-5'}`}>
      {/* 1. Real-time power consumption */}
      <ChartCard
        compact={singleColumn}
        title="Real-Time Power Consumption"
        subtitle="Live building electrical load (kW)"
      >
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={powerSeries.length ? powerSeries : [{ time: '--', power_kw: 0, occupancy: 0 }]}>
            <defs>
              <linearGradient id="powerGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#2563eb" stopOpacity={0.35} />
                <stop offset="95%" stopColor="#2563eb" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="time" tick={{ fontSize: 11 }} />
            <YAxis tick={{ fontSize: 11 }} unit=" kW" />
            <Tooltip />
            <Area
              type="monotone"
              dataKey="power_kw"
              name="Power (kW)"
              stroke="#2563eb"
              strokeWidth={2}
              fill="url(#powerGrad)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </ChartCard>

      {/* 2. Hourly energy consumption */}
      <ChartCard
        compact={singleColumn}
        title="Hourly Energy Consumption"
        subtitle="Aggregated simulated energy per hour (kWh)"
      >
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={hourlyEnergy.length ? hourlyEnergy : [{ hour: '08:00', energy_kwh: 0 }]}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="hour" tick={{ fontSize: 11 }} />
            <YAxis tick={{ fontSize: 11 }} unit=" kWh" />
            <Tooltip />
            <Bar dataKey="energy_kwh" name="Energy (kWh)" fill="#0d9488" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>

      {/* 3. Daily energy usage */}
      <ChartCard
        compact={singleColumn}
        title="Daily Energy Usage"
        subtitle="Cumulative daily energy curve (kWh)"
      >
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={dailyUsageData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="hour" tick={{ fontSize: 11 }} />
            <YAxis tick={{ fontSize: 11 }} unit=" kWh" />
            <Tooltip />
            <Legend />
            <Bar dataKey="energy_kwh" name="Interval kWh" fill="#93c5fd" radius={[3, 3, 0, 0]} />
            <Line
              type="monotone"
              dataKey="cumulative_kwh"
              name="Cumulative kWh"
              stroke="#1d4ed8"
              strokeWidth={2}
              dot={false}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </ChartCard>

      {/* 4. Room occupancy distribution */}
      <ChartCard
        compact={singleColumn}
        title="Room Occupancy Distribution"
        subtitle="Current occupancy vs capacity across all 12 rooms"
      >
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={occupancyData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="name" tick={{ fontSize: 10 }} />
            <YAxis tick={{ fontSize: 11 }} />
            <Tooltip />
            <Legend />
            <Bar dataKey="occupancy" name="Occupied" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
            <Bar dataKey="capacity" name="Capacity" fill="#cbd5e1" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>

      {/* 5. Floor-wise energy usage */}
      <ChartCard
        compact={singleColumn}
        title="Floor-Wise Energy Usage"
        subtitle="Current power (kW) & accumulated energy (kWh) per floor"
      >
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={floorEnergy}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="floor_name" tick={{ fontSize: 10 }} />
            <YAxis tick={{ fontSize: 11 }} />
            <Tooltip />
            <Legend />
            <Bar dataKey="current_power_kw" name="Current kW" fill="#3b82f6" radius={[4, 4, 0, 0]} />
            <Bar dataKey="energy_kwh" name="Energy kWh" fill="#14b8a6" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>

      {/* 6. Temperature monitoring */}
      <ChartCard
        compact={singleColumn}
        title="Temperature Monitoring"
        subtitle="Live room thermal profile (°C)"
      >
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={occupancyData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="name" tick={{ fontSize: 10 }} />
            <YAxis domain={[16, 32]} tick={{ fontSize: 11 }} unit="°C" />
            <Tooltip />
            <Line
              type="monotone"
              dataKey="temp"
              name="Temperature (°C)"
              stroke="#f97316"
              strokeWidth={2.5}
              dot={{ r: 4 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </ChartCard>

      {/* 7. HVAC & Equipment Usage */}
      <ChartCard
        compact={singleColumn}
        title="HVAC & Equipment Usage"
        subtitle="Current electrical load breakdown by equipment category"
      >
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={hvacData}
              dataKey="power_kw"
              nameKey="name"
              cx="50%"
              cy="50%"
              innerRadius={52}
              outerRadius={88}
              paddingAngle={3}
              label={({ name, value }) => `${name}: ${value} kW`}
            >
              {hvacData.map((entry, idx) => (
                <Cell key={entry.name} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
              ))}
            </Pie>
            <Tooltip />
          </PieChart>
        </ResponsiveContainer>
      </ChartCard>

      {/* 8. Energy savings comparison */}
      <ChartCard
        compact={singleColumn}
        title="Energy Savings Comparison (Strategy A vs B)"
        subtitle="Traditional fixed schedule vs occupancy-aware optimization"
      >
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={savingsComparison.length ? savingsComparison : [{ hour: '08:00', baseline_kwh: 0, optimized_kwh: 0 }]}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="hour" tick={{ fontSize: 10 }} />
            <YAxis tick={{ fontSize: 11 }} unit=" kWh" />
            <Tooltip />
            <Legend />
            <Area
              type="monotone"
              dataKey="baseline_kwh"
              name="Strategy A (Fixed)"
              stroke="#ef4444"
              fill="#fecaca"
              fillOpacity={0.45}
            />
            <Area
              type="monotone"
              dataKey="optimized_kwh"
              name="Strategy B (Occupancy-Aware)"
              stroke="#10b981"
              fill="#a7f3d0"
              fillOpacity={0.55}
            />
          </AreaChart>
        </ResponsiveContainer>
      </ChartCard>
    </div>
  );
}
