import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Pause, Play, RotateCcw, StepForward } from 'lucide-react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { useDigitalTwinSocket } from './hooks/useDigitalTwinSocket';
import { api } from './services/api';
import Sidebar from './components/layout/Sidebar';
import TopNav from './components/layout/TopNav';
import LoginModal from './components/auth/LoginModal';
import KpiCards from './components/dashboard/KpiCards';
import ChartsPanel from './components/dashboard/ChartsPanel';
import BuildingTwin3D from './components/three/BuildingTwin3D';
import RoomInspectorPanel from './components/three/RoomInspectorPanel';
import {
  BuildingManagementView,
  FloorManagementView,
  RoomMonitoringView,
} from './components/pages/ManagementViews';
import {
  AlertsView,
  EnergyManagementView,
  EquipmentMonitoringView,
} from './components/pages/OperationsViews';
import {
  AnalyticsReportsView,
  SettingsView,
  SimulationControlsView,
} from './components/pages/SimulationAndReportsViews';

function DashboardShell() {
  const { user, logout } = useAuth();
  const [activeTab, setActiveTab] = useState('overview');
  const [loginOpen, setLoginOpen] = useState(false);
  const [toastError, setToastError] = useState('');

  const [buildings, setBuildings] = useState([]);
  const [selectedBuildingId, setSelectedBuildingId] = useState(1);
  const [floors, setFloors] = useState([]);
  const [rawRooms, setRawRooms] = useState([]);
  const [equipment, setEquipment] = useState([]);
  const [scenarios, setScenarios] = useState([]);

  const [telemetry, setTelemetry] = useState(null);
  const [powerSeries, setPowerSeries] = useState([]);
  const [energySummary, setEnergySummary] = useState(null);
  const [floorEnergy, setFloorEnergy] = useState([]);
  const [roomEnergy, setRoomEnergy] = useState([]);
  const [equipmentEnergy, setEquipmentEnergy] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [optimization, setOptimization] = useState(null);
  const [energyReport, setEnergyReport] = useState(null);
  const [occupancyReport, setOccupancyReport] = useState(null);

  const [selectedRoomId, setSelectedRoomId] = useState(null);

  const canAdmin = user?.role === 'admin';
  const canOperate = user?.role === 'admin' || user?.role === 'operator';

  const showError = (msg) => {
    setToastError(msg || 'Action failed');
    setTimeout(() => setToastError(''), 4500);
  };

  const refreshAnalytics = useCallback(async () => {
    try {
      const [eSum, fEn, rEn, eqEn, alRes, eqList] = await Promise.all([
        api.getEnergySummary(),
        api.getFloorWiseEnergy(),
        api.getRoomWiseEnergy(),
        api.getEquipmentWiseEnergy(),
        api.getAlerts(),
        api.getEquipment(),
      ]);
      setEnergySummary(eSum);
      setFloorEnergy(fEn);
      setRoomEnergy(rEn);
      setEquipmentEnergy(eqEn);
      setAlerts(alRes.alerts || []);
      setEquipment(eqList || []);
    } catch {
      // Backend might still be booting on initial load
    }
  }, []);

  const refreshReports = useCallback(async () => {
    try {
      const [eRep, oRep] = await Promise.all([api.getEnergyReport(), api.getOccupancyReport()]);
      setEnergyReport(eRep);
      setOccupancyReport(oRep);
    } catch (err) {
      showError(err.message);
    }
  }, []);

  const loadInitial = useCallback(async () => {
    try {
      const [bList, fList, rList, scenList, latestTel, optRes] = await Promise.all([
        api.getBuildings(),
        api.getFloors(),
        api.getRooms(),
        api.getScenarios(),
        api.getLatestTelemetry(),
        api.getOptimizationResults(),
      ]);
      setBuildings(bList);
      if (bList.length) setSelectedBuildingId(bList[0].id);
      setFloors(fList);
      setRawRooms(rList);
      setScenarios(scenList);
      setTelemetry(latestTel);
      setOptimization(optRes);
      if (latestTel?.summary) {
        setPowerSeries([
          {
            time: latestTel.simulation?.simulated_time
              ? new Date(latestTel.simulation.simulated_time).toLocaleTimeString([], {
                  hour: '2-digit',
                  minute: '2-digit',
                  hour12: false,
                })
              : '07:30',
            power_kw: latestTel.summary.current_power_kw,
            occupancy: latestTel.summary.total_occupancy,
          },
        ]);
      }
      await refreshAnalytics();
      await refreshReports();
    } catch {
      // ignore initial boot failure until socket connects
    }
  }, [refreshAnalytics, refreshReports]);

  useEffect(() => {
    loadInitial();
  }, [loadInitial]);

  const handleWsMessage = useCallback(
    (msg) => {
      if (msg.type === 'telemetry_update') {
        setTelemetry(msg);
        if (msg.summary && msg.simulation?.simulated_time) {
          const tLabel = new Date(msg.simulation.simulated_time).toLocaleTimeString([], {
            hour: '2-digit',
            minute: '2-digit',
            hour12: false,
          });
          setPowerSeries((prev) => [
            ...prev.slice(-39),
            {
              time: tLabel,
              power_kw: msg.summary.current_power_kw,
              occupancy: msg.summary.total_occupancy,
            },
          ]);
        }
        refreshAnalytics();
      } else if (msg.type === 'simulation_status' && msg.simulation) {
        setTelemetry((prev) => (prev ? { ...prev, simulation: msg.simulation } : prev));
      }
    },
    [refreshAnalytics]
  );

  const { connectionStatus } = useDigitalTwinSocket(handleWsMessage);

  const roomCoordsMap = useMemo(() => {
    const map = {};
    rawRooms.forEach((r) => {
      map[r.id] = {
        pos_x: r.pos_x,
        pos_z: r.pos_z,
        width: r.width,
        depth: r.depth,
      };
    });
    return map;
  }, [rawRooms]);

  const rooms = telemetry?.rooms || [];
  const summary = telemetry?.summary || {};
  const simStatus = telemetry?.simulation || {};
  const activeBuilding = buildings.find((b) => b.id === selectedBuildingId) || buildings[0];
  const selectedRoom = useMemo(
    () => rooms.find((r) => r.id === selectedRoomId) || null,
    [rooms, selectedRoomId]
  );

  const handleToggleRoomDevice = async (roomId, updates) => {
    try {
      await api.updateRoom(roomId, updates);
      const latest = await api.getLatestTelemetry();
      setTelemetry(latest);
      await refreshAnalytics();
    } catch (err) {
      showError(err.message);
    }
  };

  const handleSimAction = async (fn, ...args) => {
    try {
      await fn(...args);
      const latest = await api.getLatestTelemetry();
      setTelemetry(latest);
      await refreshAnalytics();
    } catch (err) {
      if (err.status === 401 || err.status === 403) {
        setLoginOpen(true);
      }
      showError(err.message);
    }
  };

  return (
    <div className="flex h-screen w-full overflow-hidden bg-slate-50">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        activeAlertsCount={summary.active_alerts || 0}
        simStatus={simStatus.status}
      />

      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <TopNav
          buildings={buildings}
          selectedBuildingId={selectedBuildingId}
          onSelectBuilding={setSelectedBuildingId}
          connectionStatus={connectionStatus}
          activeAlertsCount={summary.active_alerts || 0}
          onOpenAlerts={() => setActiveTab('alerts')}
          simulatedTime={simStatus.simulated_time}
          user={user}
          onOpenLogin={() => setLoginOpen(true)}
          onLogout={logout}
        />

        {toastError && (
          <div className="mx-6 mt-3 px-4 py-2.5 rounded-lg bg-rose-50 border border-rose-200 text-xs font-semibold text-rose-700">
            {toastError}
          </div>
        )}

        <main className={`flex-1 ${activeTab === 'overview' ? 'overflow-y-auto lg:overflow-hidden p-4' : 'overflow-y-auto p-6 space-y-6'}`}>
          {activeTab === 'overview' && (
            <div className="h-full flex flex-col lg:flex-row gap-4">
              {/* LEFT SIDE: All Data Display (Controls, Room Inspector, KPIs, Charts) */}
              <div className="w-full lg:w-[400px] xl:w-[440px] shrink-0 lg:h-full lg:overflow-y-auto pr-1 space-y-4">
                {/* Live Simulation Control Strip */}
                <div className="bg-white rounded-xl border border-slate-200 p-3.5 shadow-sm space-y-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span
                        className={`h-2.5 w-2.5 rounded-full ${
                          simStatus.status === 'running'
                            ? 'bg-emerald-500 animate-pulse'
                            : simStatus.status === 'paused'
                            ? 'bg-amber-500'
                            : 'bg-slate-400'
                        }`}
                      />
                      <span className="text-xs font-bold text-slate-900 uppercase">
                        Sim: {simStatus.status || 'idle'}
                      </span>
                    </div>
                    <span className="text-[11px] text-slate-500">
                      <strong>{simStatus.speed_multiplier || 60}×</strong> ·{' '}
                      <strong>{simStatus.outdoor_temp_c ?? 22}°C</strong> ·{' '}
                      <strong className={simStatus.occupancy_aware_mode ? 'text-emerald-600' : 'text-blue-600'}>
                        {simStatus.occupancy_aware_mode ? 'Eco' : 'Standard'}
                      </strong>
                    </span>
                  </div>

                  <div className="flex flex-wrap items-center gap-1.5">
                    {simStatus.status !== 'running' ? (
                      <button
                        onClick={() =>
                          handleSimAction(
                            simStatus.status === 'paused' ? api.resumeSimulation : api.startSimulation,
                            {}
                          )
                        }
                        className="flex-1 py-1.5 px-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center justify-center gap-1"
                      >
                        <Play className="w-3.5 h-3.5" /> {simStatus.status === 'paused' ? 'Resume' : 'Start'}
                      </button>
                    ) : (
                      <button
                        onClick={() => handleSimAction(api.pauseSimulation)}
                        className="flex-1 py-1.5 px-2.5 rounded-lg bg-amber-500 hover:bg-amber-600 text-white text-xs font-semibold flex items-center justify-center gap-1"
                      >
                        <Pause className="w-3.5 h-3.5" /> Pause
                      </button>
                    )}
                    <button
                      onClick={() => handleSimAction(api.stepSimulation)}
                      className="py-1.5 px-2.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold flex items-center gap-1"
                    >
                      <StepForward className="w-3.5 h-3.5" /> Step
                    </button>
                    <button
                      onClick={() => handleSimAction(api.resetSimulation, {})}
                      className="py-1.5 px-2.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-xs font-semibold flex items-center gap-1"
                    >
                      <RotateCcw className="w-3.5 h-3.5" /> Reset
                    </button>
                  </div>
                </div>

                {/* Selected Room Inspector (appears on left when a room is clicked in 3D) */}
                {selectedRoom && (
                  <div className="max-h-[420px]">
                    <RoomInspectorPanel
                      room={selectedRoom}
                      onClose={() => setSelectedRoomId(null)}
                      onToggleDevice={handleToggleRoomDevice}
                      canControl={canOperate}
                    />
                  </div>
                )}

                {/* All 8 KPI Cards */}
                <KpiCards summary={summary} compact />

                {/* All 8 Interactive Recharts Visualizations */}
                <ChartsPanel
                  powerSeries={powerSeries}
                  hourlyEnergy={energySummary?.hourly_energy || []}
                  floorEnergy={floorEnergy}
                  rooms={rooms}
                  equipmentEnergy={equipmentEnergy}
                  optimization={optimization}
                  singleColumn
                />
              </div>

              {/* RIGHT SIDE: 3D Digital Building Twin capturing major part of screen */}
              <div className="flex-1 min-h-[540px] lg:h-full flex flex-col">
                <BuildingTwin3D
                  rooms={rooms}
                  roomCoordsMap={roomCoordsMap}
                  selectedRoomId={selectedRoomId}
                  onSelectRoom={setSelectedRoomId}
                  onToggleDevice={handleToggleRoomDevice}
                  canControl={canOperate}
                  hideInspector
                />
              </div>
            </div>
          )}

          {activeTab === 'twin3d' && (
            <div className="space-y-4">
              <div>
                <h2 className="text-lg font-bold text-slate-900">3D Digital Twin — {activeBuilding?.name}</h2>
                <p className="text-xs text-slate-500">
                  3 Floors · 12 Rooms (6 Offices, 2 Meeting, 2 Training, 2 Utility) · Live Telemetry Color Mapping
                </p>
              </div>
              <BuildingTwin3D
                rooms={rooms}
                roomCoordsMap={roomCoordsMap}
                selectedRoomId={selectedRoomId}
                onSelectRoom={setSelectedRoomId}
                onToggleDevice={handleToggleRoomDevice}
                canControl={canOperate}
              />
            </div>
          )}

          {activeTab === 'buildings' && (
            <BuildingManagementView
              buildings={buildings}
              canAdmin={canAdmin}
              onActionError={showError}
              onCreateBuilding={async (payload) => {
                await api.createBuilding(payload);
                setBuildings(await api.getBuildings());
              }}
              onUpdateBuilding={async (id, payload) => {
                await api.updateBuilding(id, payload);
                setBuildings(await api.getBuildings());
                await refreshAnalytics();
              }}
            />
          )}

          {activeTab === 'floors' && (
            <FloorManagementView floors={floors} floorEnergy={floorEnergy} rooms={rooms} />
          )}

          {activeTab === 'rooms' && (
            <RoomMonitoringView
              rooms={rooms}
              onInspectRoom={(roomId) => {
                setSelectedRoomId(roomId);
                setActiveTab('twin3d');
              }}
            />
          )}

          {activeTab === 'energy' && (
            <EnergyManagementView
              energySummary={energySummary}
              floorEnergy={floorEnergy}
              roomEnergy={roomEnergy}
              equipmentEnergy={equipmentEnergy}
              optimization={optimization}
              building={activeBuilding}
              canOperate={canOperate}
              onRunOptimization={async () => {
                try {
                  const res = await api.runOptimization({ seed: simStatus.seed || 42 });
                  setOptimization(res);
                } catch (err) {
                  if (err.status === 401 || err.status === 403) setLoginOpen(true);
                  showError(err.message);
                }
              }}
              onUpdateTariff={async (id, tariff) => {
                try {
                  await api.updateBuilding(id, { electricity_tariff: tariff });
                  setBuildings(await api.getBuildings());
                  await refreshAnalytics();
                } catch (err) {
                  showError(err.message);
                }
              }}
            />
          )}

          {activeTab === 'equipment' && (
            <EquipmentMonitoringView
              equipment={equipment}
              rooms={rooms}
              canOperate={canOperate}
              onActionError={showError}
              onUpdateEquipment={async (id, payload) => {
                await api.updateEquipment(id, payload);
                await refreshAnalytics();
                setTelemetry(await api.getLatestTelemetry());
              }}
            />
          )}

          {activeTab === 'alerts' && (
            <AlertsView
              alerts={alerts}
              canOperate={canOperate}
              onActionError={showError}
              onUpdateAlert={async (id, status) => {
                await api.updateAlert(id, status);
                await refreshAnalytics();
                setTelemetry(await api.getLatestTelemetry());
              }}
            />
          )}

          {activeTab === 'analytics' && (
            <div className="space-y-6">
              <AnalyticsReportsView
                energyReport={energyReport}
                occupancyReport={occupancyReport}
                onRefreshReports={refreshReports}
              />
              <ChartsPanel
                powerSeries={powerSeries}
                hourlyEnergy={energySummary?.hourly_energy || []}
                floorEnergy={floorEnergy}
                rooms={rooms}
                equipmentEnergy={equipmentEnergy}
                optimization={optimization}
              />
            </div>
          )}

          {activeTab === 'simulation' && (
            <SimulationControlsView
              simStatus={simStatus}
              scenarios={scenarios}
              canOperate={canOperate}
              onStart={(p) => handleSimAction(api.startSimulation, p)}
              onPause={() => handleSimAction(api.pauseSimulation)}
              onResume={() => handleSimAction(api.resumeSimulation)}
              onReset={(p) => handleSimAction(api.resetSimulation, p)}
              onStep={() => handleSimAction(api.stepSimulation)}
              onChangeSpeed={(spd) => handleSimAction(api.setSimulationSpeed, spd)}
              onToggleMode={(enabled) => handleSimAction(api.setSimulationMode, enabled)}
            />
          )}

          {activeTab === 'settings' && (
            <SettingsView
              building={activeBuilding}
              canAdmin={canAdmin}
              user={user}
              onActionError={showError}
              onUpdateBuilding={async (id, payload) => {
                await api.updateBuilding(id, payload);
                setBuildings(await api.getBuildings());
                await refreshAnalytics();
              }}
            />
          )}
        </main>
      </div>

      <LoginModal open={loginOpen} onClose={() => setLoginOpen(false)} />
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <DashboardShell />
    </AuthProvider>
  );
}
