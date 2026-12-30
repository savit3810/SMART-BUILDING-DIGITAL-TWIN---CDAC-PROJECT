import React, { useState } from 'react';
import {
  Activity,
  BarChart3,
  Bell,
  Box,
  Building2,
  ChevronLeft,
  ChevronRight,
  Cpu,
  DoorOpen,
  Layers,
  LayoutDashboard,
  PlayCircle,
  Settings,
  Zap,
} from 'lucide-react';

export const NAV_ITEMS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'twin3d', label: '3D Digital Twin', icon: Box },
  { id: 'buildings', label: 'Building Management', icon: Building2 },
  { id: 'floors', label: 'Floor Management', icon: Layers },
  { id: 'rooms', label: 'Room Monitoring', icon: DoorOpen },
  { id: 'energy', label: 'Energy Management', icon: Zap },
  { id: 'equipment', label: 'Equipment Monitoring', icon: Cpu },
  { id: 'alerts', label: 'Alerts and Notifications', icon: Bell },
  { id: 'analytics', label: 'Analytics and Reports', icon: BarChart3 },
  { id: 'simulation', label: 'Simulation Controls', icon: PlayCircle },
  { id: 'settings', label: 'Settings', icon: Settings },
];

export default function Sidebar({ activeTab, onSelectTab, activeAlertsCount = 0, simStatus = 'idle' }) {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <aside
      className={`${
        collapsed ? 'w-16' : 'w-60'
      } shrink-0 bg-navy-900 text-slate-200 flex flex-col border-r border-slate-800 select-none transition-all duration-200`}
    >
      <div className="px-3.5 py-4 border-b border-slate-800 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="h-9 w-9 shrink-0 rounded-xl bg-gradient-to-br from-blue-500 to-teal-400 flex items-center justify-center shadow-lg shadow-blue-500/20">
            <Activity className="w-5 h-5 text-white" />
          </div>
          {!collapsed && (
            <div className="truncate">
              <div className="text-sm font-bold tracking-tight text-white">SmartTwin OS</div>
              <div className="text-[11px] text-teal-400 font-medium">Digital Twin</div>
            </div>
          )}
        </div>
        <button
          onClick={() => setCollapsed((c) => !c)}
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          className="p-1 rounded-md text-slate-400 hover:text-white hover:bg-slate-800 shrink-0"
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-2.5 py-3 space-y-1">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onSelectTab(item.id)}
              title={collapsed ? item.label : undefined}
              className={`w-full flex items-center ${
                collapsed ? 'justify-center px-2' : 'justify-between px-3'
              } py-2.5 rounded-lg text-sm font-medium transition-all ${
                isActive
                  ? 'bg-gradient-to-r from-blue-600 to-teal-600 text-white shadow-md shadow-blue-900/40'
                  : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
              }`}
            >
              <span className="flex items-center gap-3 truncate">
                <Icon className={`w-4 h-4 shrink-0 ${isActive ? 'text-white' : 'text-slate-400'}`} />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </span>
              {!collapsed && item.id === 'alerts' && activeAlertsCount > 0 && (
                <span className="ml-2 px-1.5 py-0.5 text-[11px] font-semibold rounded-full bg-amber-500 text-slate-950">
                  {activeAlertsCount}
                </span>
              )}
              {!collapsed && item.id === 'simulation' && simStatus === 'running' && (
                <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
              )}
            </button>
          );
        })}
      </nav>

      {!collapsed && (
        <div className="p-3 border-t border-slate-800 text-xs text-slate-400">
          <div className="rounded-lg bg-slate-800/70 p-2.5 border border-slate-700/60">
            <div className="flex items-center justify-between mb-1">
              <span className="font-semibold text-slate-200">Telemetry</span>
              <span className="px-1.5 py-0.5 rounded bg-teal-500/20 text-teal-300 text-[10px] font-semibold">
                SIMULATED
              </span>
            </div>
            <p className="text-[11px] leading-relaxed text-slate-400">
              Python physics &amp; occupancy IoT simulator active.
            </p>
          </div>
        </div>
      )}
    </aside>
  );
}
