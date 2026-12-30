import React from 'react';
import {
  AlertTriangle,
  BatteryCharging,
  Building,
  CheckCircle2,
  DoorClosed,
  DoorOpen,
  Users,
  Zap,
} from 'lucide-react';

export default function KpiCards({ summary, compact = false }) {
  const cards = [
    {
      label: 'Total Floors',
      value: summary?.total_floors ?? 3,
      sub: '3D Structural Levels',
      icon: Building,
      accent: 'text-blue-600 bg-blue-50',
    },
    {
      label: 'Total Rooms',
      value: summary?.total_rooms ?? 12,
      sub: '6 Office · 2 Meet · 2 Train · 2 Util',
      icon: DoorOpen,
      accent: 'text-indigo-600 bg-indigo-50',
    },
    {
      label: 'Occupied Rooms',
      value: summary?.occupied_rooms ?? 0,
      sub: 'Active Zones',
      icon: DoorClosed,
      accent: 'text-rose-600 bg-rose-50',
    },
    {
      label: 'Available Rooms',
      value: summary?.available_rooms ?? 0,
      sub: 'Ready for Use',
      icon: CheckCircle2,
      accent: 'text-emerald-600 bg-emerald-50',
    },
    {
      label: 'Total Occupancy',
      value: summary?.total_occupancy ?? 0,
      sub: 'Simulated Occupants',
      icon: Users,
      accent: 'text-teal-600 bg-teal-50',
    },
    {
      label: 'Current Power',
      value: `${(summary?.current_power_kw ?? 0).toFixed(2)} kW`,
      sub: 'Instantaneous Load',
      icon: Zap,
      accent: 'text-amber-600 bg-amber-50',
    },
    {
      label: 'Daily Energy',
      value: `${(summary?.daily_energy_kwh ?? 0).toFixed(2)} kWh`,
      sub: `Est. $${(summary?.estimated_daily_cost_usd ?? 0).toFixed(2)}`,
      icon: BatteryCharging,
      accent: 'text-cyan-600 bg-cyan-50',
    },
    {
      label: 'Active Alerts',
      value: summary?.active_alerts ?? 0,
      sub: `${summary?.attention_rooms ?? 0} rooms need attention`,
      icon: AlertTriangle,
      accent: (summary?.active_alerts ?? 0) > 0 ? 'text-orange-600 bg-orange-50' : 'text-slate-600 bg-slate-100',
    },
  ];

  return (
    <div
      className={`grid gap-3 ${
        compact ? 'grid-cols-2' : 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-4'
      }`}
    >
      {cards.map((card) => {
        const Icon = card.icon;
        return (
          <div
            key={card.label}
            className={`bg-white rounded-xl border border-slate-200 ${
              compact ? 'p-3' : 'p-4'
            } shadow-sm hover:shadow-md transition-shadow`}
          >
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <p className="text-[11px] font-medium text-slate-500 truncate">{card.label}</p>
                <p
                  className={`mt-0.5 font-bold text-slate-900 tracking-tight ${
                    compact ? 'text-lg' : 'text-2xl'
                  }`}
                >
                  {card.value}
                </p>
              </div>
              <div className={`${compact ? 'p-1.5' : 'p-2.5'} rounded-lg shrink-0 ${card.accent}`}>
                <Icon className={compact ? 'w-4 h-4' : 'w-5 h-5'} />
              </div>
            </div>
            <div className="mt-1.5 flex items-center justify-between text-[10px] text-slate-500 gap-1">
              <span className="truncate">{card.sub}</span>
              <span className="text-[9px] font-medium text-teal-600 bg-teal-50 px-1.5 py-0.5 rounded shrink-0">
                Sim
              </span>
            </div>
          </div>
        );
      })}
    </div>
  );
}
