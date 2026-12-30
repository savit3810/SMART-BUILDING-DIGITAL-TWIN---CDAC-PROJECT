import React, { useEffect, useState } from 'react';
import { Bell, Building2, Clock, LogIn, LogOut, ShieldCheck, Wifi, WifiOff } from 'lucide-react';

export default function TopNav({
  buildings,
  selectedBuildingId,
  onSelectBuilding,
  connectionStatus,
  activeAlertsCount,
  onOpenAlerts,
  simulatedTime,
  user,
  onOpenLogin,
  onLogout,
}) {
  const [clock, setClock] = useState(new Date());

  useEffect(() => {
    const timer = setInterval(() => setClock(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  const simDateLabel = simulatedTime
    ? new Date(simulatedTime).toLocaleString([], {
        month: 'short',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        hour12: false,
      })
    : '--:--';

  const statusBadge = {
    connected: {
      text: 'Backend Live',
      cls: 'bg-emerald-50 text-emerald-700 border-emerald-200',
      Icon: Wifi,
    },
    connecting: {
      text: 'Connecting...',
      cls: 'bg-amber-50 text-amber-700 border-amber-200',
      Icon: Wifi,
    },
    reconnecting: {
      text: 'Reconnecting...',
      cls: 'bg-amber-50 text-amber-700 border-amber-200',
      Icon: Wifi,
    },
    disconnected: {
      text: 'Disconnected',
      cls: 'bg-rose-50 text-rose-700 border-rose-200',
      Icon: WifiOff,
    },
  }[connectionStatus] || {
    text: 'Connecting...',
    cls: 'bg-slate-100 text-slate-600 border-slate-200',
    Icon: Wifi,
  };

  const StatusIcon = statusBadge.Icon;

  return (
    <header className="h-16 bg-white border-b border-slate-200 px-6 flex items-center justify-between gap-4 shrink-0">
      <div className="flex items-center gap-4 min-w-0">
        <div>
          <h1 className="text-base font-bold text-slate-900 truncate">
            Smart Building Digital Twin
          </h1>
          <p className="text-xs text-slate-500 hidden sm:block">
            Real-Time Monitoring &amp; Occupancy-Aware Energy Optimization (Simulated IoT)
          </p>
        </div>

        <div className="hidden md:flex items-center gap-2 bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5">
          <Building2 className="w-4 h-4 text-blue-600" />
          <select
            aria-label="Select Building"
            value={selectedBuildingId || ''}
            onChange={(e) => onSelectBuilding(Number(e.target.value))}
            className="bg-transparent text-xs font-semibold text-slate-700 focus:outline-none"
          >
            {buildings.map((b) => (
              <option key={b.id} value={b.id}>
                {b.name} ({b.code})
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <div className="hidden xl:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-50 border border-slate-200 text-xs">
          <Clock className="w-3.5 h-3.5 text-teal-600" />
          <span className="text-slate-500">Sim:</span>
          <span className="font-semibold text-slate-800">{simDateLabel}</span>
          <span className="text-slate-300">|</span>
          <span className="text-slate-500">{clock.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
        </div>

        <div className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-xs font-medium ${statusBadge.cls}`}>
          <StatusIcon className="w-3.5 h-3.5" />
          <span className="hidden sm:inline">{statusBadge.text}</span>
        </div>

        <button
          onClick={onOpenAlerts}
          className="relative p-2 rounded-lg border border-slate-200 hover:bg-slate-50 text-slate-600 transition-colors"
          title="View Alerts"
        >
          <Bell className="w-4 h-4" />
          {activeAlertsCount > 0 && (
            <span className="absolute -top-1 -right-1 h-4 min-w-[16px] px-1 rounded-full bg-rose-500 text-white text-[10px] font-bold flex items-center justify-center">
              {activeAlertsCount}
            </span>
          )}
        </button>

        {user ? (
          <div className="flex items-center gap-2 pl-2 border-l border-slate-200">
            <div className="h-8 w-8 rounded-full bg-gradient-to-br from-blue-600 to-teal-500 text-white flex items-center justify-center text-xs font-bold">
              {user.full_name?.slice(0, 2).toUpperCase() || 'AD'}
            </div>
            <div className="hidden lg:block text-left">
              <div className="text-xs font-semibold text-slate-800 leading-tight">{user.full_name}</div>
              <div className="text-[10px] text-teal-600 font-semibold uppercase flex items-center gap-1">
                <ShieldCheck className="w-3 h-3" /> {user.role}
              </div>
            </div>
            <button
              onClick={onLogout}
              className="p-1.5 text-slate-400 hover:text-rose-600 rounded-md hover:bg-slate-100"
              title="Sign out"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        ) : (
          <button
            onClick={onOpenLogin}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold transition-colors"
          >
            <LogIn className="w-3.5 h-3.5" />
            <span>Admin Sign In</span>
          </button>
        )}
      </div>
    </header>
  );
}
