import React from 'react';
import { act, render, screen, waitFor } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import App from '../App';

// Mock Three.js Canvas and Drei so JSDOM tests run cleanly without WebGL context
vi.mock('@react-three/fiber', () => ({
  Canvas: () => <div data-testid="mock-3d-canvas" />,
}));

vi.mock('@react-three/drei', () => ({
  OrbitControls: () => null,
  Grid: () => null,
  ContactShadows: () => null,
  Html: ({ children }) => <div>{children}</div>,
}));

// Mock Recharts ResponsiveContainer for JSDOM
vi.mock('recharts', async () => {
  const actual = await vi.importActual('recharts');
  return {
    ...actual,
    ResponsiveContainer: ({ children }) => <div style={{ width: 500, height: 300 }}>{children}</div>,
  };
});

class MockWebSocket {
  static instances = [];
  constructor(url) {
    this.url = url;
    this.readyState = 1;
    MockWebSocket.instances.push(this);
    setTimeout(() => {
      if (this.onopen) this.onopen();
    }, 0);
  }
  send() {}
  close() {}
}
MockWebSocket.OPEN = 1;

describe('Smart Building Digital Twin Dashboard', () => {
  beforeEach(() => {
    MockWebSocket.instances = [];
    global.WebSocket = MockWebSocket;

    const initialRooms = [
      {
        id: 1,
        room_code: 'F1-O1',
        name: 'Operations Office 101',
        floor_id: 1,
        floor_number: 1,
        room_type: 'office',
        capacity: 12,
        occupancy: 0,
        temperature: 22.4,
        light_status: 'OFF',
        ac_status: 'OFF',
        power_kw: 0.14,
        status: 'available',
        pos_x: -5.5,
        pos_z: -4.0,
        width: 9.5,
        depth: 7.0,
        equipment: [],
      },
    ];

    global.fetch = vi.fn((url) => {
      const path = String(url);
      let body = {};
      if (path.includes('/api/buildings')) body = [{ id: 1, name: 'Apex Engineering Tower', code: 'AET-01', total_floors: 3, electricity_tariff: 0.18, comfort_temp_min: 20, comfort_temp_max: 25.5 }];
      else if (path.includes('/api/floors')) body = [{ id: 1, building_id: 1, floor_number: 1, name: 'Floor 1', area_sqm: 440, elevation_m: 0 }];
      else if (path.includes('/api/rooms')) body = initialRooms;
      else if (path.includes('/api/scenarios')) body = [{ id: 1, name: 'Standard Office Weekday', seed: 42, speed_multiplier: 60 }];
      else if (path.includes('/api/telemetry/latest')) {
        body = {
          type: 'telemetry_update',
          is_simulated: true,
          simulation: { status: 'idle', speed_multiplier: 60, simulated_time: '2026-05-14T07:30:00Z', outdoor_temp_c: 22 },
          summary: {
            total_floors: 3,
            total_rooms: 12,
            occupied_rooms: 0,
            available_rooms: 10,
            total_occupancy: 0,
            current_power_kw: 3.5,
            daily_energy_kwh: 0.2,
            estimated_daily_cost_usd: 0.04,
            active_alerts: 0,
          },
          rooms: initialRooms,
        };
      } else if (path.includes('/api/optimization/results')) {
        body = { baseline_energy_kwh: 180, optimized_energy_kwh: 110, energy_saved_kwh: 70, energy_savings_percent: 38.89, estimated_cost_savings_usd: 12.6, hourly_comparison: [], room_comparison: [] };
      } else if (path.includes('/api/energy/summary')) body = { current_power_kw: 3.5, daily_energy_kwh: 0.2, estimated_cost_usd: 0.04, hourly_energy: [] };
      else if (path.includes('/api/energy/floor-wise')) body = [];
      else if (path.includes('/api/energy/room-wise')) body = [];
      else if (path.includes('/api/energy/equipment-wise')) body = [];
      else if (path.includes('/api/alerts')) body = { alerts: [] };
      else if (path.includes('/api/equipment')) body = [];
      else if (path.includes('/api/reports/energy')) body = { summary: {}, floor_wise: [], room_wise: [] };
      else if (path.includes('/api/reports/occupancy')) body = { building_utilization_percent: 0, current_occupancy: 0, total_capacity: 12, rooms: [] };

      return Promise.resolve({
        ok: true,
        status: 200,
        text: () => Promise.resolve(JSON.stringify(body)),
      });
    });
  });

  it('renders dashboard and updates KPI values when WebSocket telemetry changes', async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Smart Building Digital Twin')).toBeInTheDocument();
      expect(screen.getByText('3.50 kW')).toBeInTheDocument();
    });

    // Simulate live WebSocket push from FastAPI backend
    const ws = MockWebSocket.instances[0];
    expect(ws).toBeDefined();

    await act(async () => {
      ws.onmessage({
        data: JSON.stringify({
          type: 'telemetry_update',
          is_simulated: true,
          simulation: {
            status: 'running',
            speed_multiplier: 120,
            simulated_time: '2026-05-14T10:15:00Z',
            outdoor_temp_c: 27.5,
          },
          summary: {
            total_floors: 3,
            total_rooms: 12,
            occupied_rooms: 7,
            available_rooms: 3,
            total_occupancy: 64,
            current_power_kw: 24.85,
            daily_energy_kwh: 48.6,
            estimated_daily_cost_usd: 8.75,
            active_alerts: 2,
          },
          rooms: [
            {
              id: 1,
              room_code: 'F1-O1',
              name: 'Operations Office 101',
              floor_id: 1,
              floor_number: 1,
              room_type: 'office',
              capacity: 12,
              occupancy: 9,
              temperature: 23.1,
              light_status: 'ON',
              ac_status: 'ON',
              power_kw: 3.4,
              status: 'occupied',
              equipment: [],
            },
          ],
        }),
      });
    });

    await waitFor(() => {
      expect(screen.getByText('24.85 kW')).toBeInTheDocument();
      expect(screen.getByText('48.60 kWh')).toBeInTheDocument();
      expect(screen.getByText('64')).toBeInTheDocument();
    });
  });
});
