const API_BASE = import.meta.env.VITE_API_URL || '';

const TOKEN_KEY = 'sbdt_auth_token';

export function getAuthToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setAuthToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request(path, options = {}) {
  const token = getAuthToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }

  if (!res.ok) {
    const err = new Error(data?.detail || data?.message || `HTTP ${res.status}`);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

export const api = {
  // Auth
  login: (username_or_email, password) =>
    request('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username_or_email, password }),
    }),
  register: (payload) =>
    request('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  me: () => request('/api/auth/me'),

  // Buildings, Floors, Rooms, Equipment, Scenarios
  getBuildings: () => request('/api/buildings'),
  createBuilding: (payload) =>
    request('/api/buildings', { method: 'POST', body: JSON.stringify(payload) }),
  updateBuilding: (id, payload) =>
    request(`/api/buildings/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),

  getFloors: (buildingId) =>
    request(`/api/floors${buildingId ? `?building_id=${buildingId}` : ''}`),
  createFloor: (payload) =>
    request('/api/floors', { method: 'POST', body: JSON.stringify(payload) }),
  updateFloor: (id, payload) =>
    request(`/api/floors/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),

  getRooms: () => request('/api/rooms'),
  getRoom: (id) => request(`/api/rooms/${id}`),
  createRoom: (payload) =>
    request('/api/rooms', { method: 'POST', body: JSON.stringify(payload) }),
  updateRoom: (id, payload) =>
    request(`/api/rooms/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteRoom: (id) => request(`/api/rooms/${id}`, { method: 'DELETE' }),

  getEquipment: () => request('/api/equipment'),
  updateEquipment: (id, payload) =>
    request(`/api/equipment/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),

  getSchedules: () => request('/api/schedules'),
  getScenarios: () => request('/api/scenarios'),

  // Telemetry & Energy
  getLatestTelemetry: () => request('/api/telemetry/latest'),
  getTelemetryHistory: (roomId = null, limit = 160) =>
    request(`/api/telemetry/history?limit=${limit}${roomId ? `&room_id=${roomId}` : ''}`),
  getEnergySummary: () => request('/api/energy/summary'),
  getFloorWiseEnergy: () => request('/api/energy/floor-wise'),
  getRoomWiseEnergy: () => request('/api/energy/room-wise'),
  getEquipmentWiseEnergy: () => request('/api/energy/equipment-wise'),

  // Alerts
  getAlerts: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v));
    });
    const str = qs.toString();
    return request(`/api/alerts${str ? `?${str}` : ''}`);
  },
  updateAlert: (id, status) =>
    request(`/api/alerts/${id}`, { method: 'PUT', body: JSON.stringify({ status }) }),

  // Simulation Controls
  getSimulationStatus: () => request('/api/simulation/status'),
  startSimulation: (payload = {}) =>
    request('/api/simulation/start', { method: 'POST', body: JSON.stringify(payload) }),
  pauseSimulation: () => request('/api/simulation/pause', { method: 'POST' }),
  resumeSimulation: () => request('/api/simulation/resume', { method: 'POST' }),
  resetSimulation: (payload = {}) =>
    request('/api/simulation/reset', { method: 'POST', body: JSON.stringify(payload) }),
  setSimulationSpeed: (speed_multiplier) =>
    request('/api/simulation/speed', {
      method: 'POST',
      body: JSON.stringify({ speed_multiplier }),
    }),
  setSimulationMode: (occupancy_aware) =>
    request('/api/simulation/mode', {
      method: 'POST',
      body: JSON.stringify({ occupancy_aware }),
    }),
  stepSimulation: () => request('/api/simulation/step', { method: 'POST' }),

  // Optimization & Reports
  runOptimization: (payload = {}) =>
    request('/api/optimization/run', { method: 'POST', body: JSON.stringify(payload) }),
  getOptimizationResults: () => request('/api/optimization/results'),
  getEnergyReport: () => request('/api/reports/energy'),
  getOccupancyReport: () => request('/api/reports/occupancy'),
};
