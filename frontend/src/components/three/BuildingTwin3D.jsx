import React, { Suspense, useMemo, useState } from 'react';
import { Canvas } from '@react-three/fiber';
import { ContactShadows, Grid, OrbitControls } from '@react-three/drei';
import { Eye, EyeOff, Layers, Maximize2, RotateCcw } from 'lucide-react';
import RoomMesh, { STATUS_COLORS } from './RoomMesh';
import RoomInspectorPanel from './RoomInspectorPanel';

// Default quadrant layout when room records don't include coordinates directly in telemetry payload
const DEFAULT_QUADRANTS = [
  { pos_x: -5.4, pos_z: -4.1, width: 9.2, depth: 6.8 },
  { pos_x: 5.4, pos_z: -4.1, width: 9.2, depth: 6.8 },
  { pos_x: -5.4, pos_z: 4.1, width: 9.2, depth: 6.8 },
  { pos_x: 5.4, pos_z: 4.1, width: 9.2, depth: 6.8 },
];

function FloorStructure({ floorNumber, yOffset, showRoof }) {
  return (
    <group position={[0, yOffset, 0]}>
      {/* Main Structural Floor Slab */}
      <mesh position={[0, -0.08, 0]} receiveShadow castShadow>
        <boxGeometry args={[21.5, 0.18, 16.5]} />
        <meshStandardMaterial color="#cbd5e1" roughness={0.75} metalness={0.1} />
      </mesh>

      {/* Central Atrium Corridor Strip */}
      <mesh position={[0, 0.02, 0]} receiveShadow>
        <boxGeometry args={[20.5, 0.04, 1.3]} />
        <meshStandardMaterial color="#94a3b8" roughness={0.5} />
      </mesh>

      {/* Structural Corner Columns */}
      {[
        [-10.4, -7.9],
        [10.4, -7.9],
        [-10.4, 7.9],
        [10.4, 7.9],
        [0, -7.9],
        [0, 7.9],
      ].map(([cx, cz], idx) => (
        <mesh key={idx} position={[cx, 1.5, cz]} castShadow receiveShadow>
          <boxGeometry args={[0.38, 3.05, 0.38]} />
          <meshStandardMaterial color="#475569" metalness={0.3} roughness={0.5} />
        </mesh>
      ))}

      {/* Optional Architectural Roof Deck on Top Floor */}
      {showRoof && (
        <group position={[0, 3.05, 0]}>
          <mesh receiveShadow castShadow>
            <boxGeometry args={[21.8, 0.22, 16.8]} />
            <meshStandardMaterial color="#94a3b8" transparent opacity={0.45} />
          </mesh>
          {/* Rooftop HVAC Chiller & Solar Panels */}
          <mesh position={[-6.5, 0.45, 0]} castShadow>
            <boxGeometry args={[3.2, 0.7, 2.2]} />
            <meshStandardMaterial color="#334155" metalness={0.4} />
          </mesh>
          {[-1.5, 2.5, 6.5].map((sx, idx) => (
            <mesh key={idx} position={[sx, 0.25, -2.5]} rotation={[-0.25, 0, 0]} castShadow>
              <boxGeometry args={[3.0, 0.08, 4.2]} />
              <meshStandardMaterial color="#1d4ed8" metalness={0.6} roughness={0.2} />
            </mesh>
          ))}
        </group>
      )}
    </group>
  );
}

export default function BuildingTwin3D({
  rooms = [],
  roomCoordsMap = {},
  selectedRoomId,
  onSelectRoom,
  onToggleDevice,
  canControl = false,
  compact = false,
  hideInspector = false,
}) {
  const [selectedFloor, setSelectedFloor] = useState('all');
  const [exploded, setExploded] = useState(false);
  const [showLabels, setShowLabels] = useState(true);
  const [cameraKey, setCameraKey] = useState(0);

  const roomsByFloor = useMemo(() => {
    const grouped = { 1: [], 2: [], 3: [] };
    rooms.forEach((r) => {
      const fl = r.floor_number || 1;
      if (!grouped[fl]) grouped[fl] = [];
      grouped[fl].push(r);
    });
    return grouped;
  }, [rooms]);

  const selectedRoom = useMemo(
    () => rooms.find((r) => r.id === selectedRoomId) || null,
    [rooms, selectedRoomId]
  );

  const visibleFloors = selectedFloor === 'all' ? [1, 2, 3] : [Number(selectedFloor)];
  const floorSpacing = exploded ? 5.6 : 3.5;

  return (
    <div
      className={
        hideInspector
          ? 'h-full w-full flex flex-col'
          : `grid grid-cols-1 xl:grid-cols-12 gap-4 ${compact ? 'min-h-[520px]' : 'min-h-[calc(100vh-9.5rem)]'}`
      }
    >
      {/* Room Details Side Panel on Left */}
      {!hideInspector && (
        <div className="xl:col-span-4 min-h-[420px] xl:h-full order-2 xl:order-1">
          <RoomInspectorPanel
            room={selectedRoom}
            onClose={() => onSelectRoom(null)}
            onToggleDevice={onToggleDevice}
            canControl={canControl}
          />
        </div>
      )}

      {/* 3D Viewport Capturing Major Part of Screen on Right */}
      <div
        className={`${
          hideInspector ? 'flex-1 h-full' : 'xl:col-span-8 order-1 xl:order-2'
        } bg-slate-900 rounded-xl border border-slate-800 shadow-lg overflow-hidden flex flex-col relative min-h-[480px]`}
      >
        {/* Top Overlay Controls */}
        <div className="z-10 px-4 py-3 bg-slate-900/90 backdrop-blur border-b border-slate-800 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-1.5">
            <Layers className="w-4 h-4 text-teal-400 mr-1" />
            {['all', 1, 2, 3].map((fl) => (
              <button
                key={fl}
                onClick={() => setSelectedFloor(fl)}
                className={`px-2.5 py-1 rounded-md text-xs font-semibold transition-colors ${
                  selectedFloor === fl
                    ? 'bg-blue-600 text-white'
                    : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
                }`}
              >
                {fl === 'all' ? 'Full Building' : `Floor ${fl}`}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setExploded((v) => !v)}
              className={`px-2.5 py-1 rounded-md text-xs font-semibold flex items-center gap-1 ${
                exploded ? 'bg-teal-600 text-white' : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
              }`}
              title="Separate floors vertically"
            >
              <Maximize2 className="w-3.5 h-3.5" />
              {exploded ? 'Stacked' : 'Explode Floors'}
            </button>
            <button
              onClick={() => setShowLabels((v) => !v)}
              className="px-2.5 py-1 rounded-md text-xs font-semibold bg-slate-800 text-slate-300 hover:bg-slate-700 flex items-center gap-1"
            >
              {showLabels ? <Eye className="w-3.5 h-3.5" /> : <EyeOff className="w-3.5 h-3.5" />}
              Labels
            </button>
            <button
              onClick={() => setCameraKey((k) => k + 1)}
              className="px-2.5 py-1 rounded-md text-xs font-semibold bg-slate-800 text-slate-300 hover:bg-slate-700 flex items-center gap-1"
              title="Reset camera angle"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              Reset View
            </button>
          </div>
        </div>

        {/* Status Legend */}
        <div className="z-10 absolute bottom-3 left-3 bg-slate-900/85 backdrop-blur px-3 py-2 rounded-lg border border-slate-700 flex flex-wrap gap-3 text-[11px] text-slate-200">
          {[
            ['available', 'Available'],
            ['occupied', 'Occupied'],
            ['attention', 'Attention Required'],
            ['utility', 'Utility / Maintenance'],
          ].map(([key, label]) => (
            <span key={key} className="flex items-center gap-1.5">
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: STATUS_COLORS[key] }}
              />
              {label}
            </span>
          ))}
        </div>

        <div className="flex-1 w-full h-full">
          <Canvas
            key={cameraKey}
            shadows
            camera={{ position: [21, 16, 23], fov: 42 }}
            onPointerMissed={() => onSelectRoom(null)}
          >
            <color attach="background" args={['#0f172a']} />
            <ambientLight intensity={0.65} />
            <hemisphereLight args={['#e0f2fe', '#1e293b', 0.5]} />
            <directionalLight
              position={[18, 28, 16]}
              intensity={1.3}
              castShadow
              shadow-mapSize={[2048, 2048]}
              shadow-camera-left={-22}
              shadow-camera-right={22}
              shadow-camera-top={22}
              shadow-camera-bottom={-22}
            />

            <Suspense fallback={null}>
              <Grid
                position={[0, -0.18, 0]}
                args={[55, 55]}
                cellSize={2}
                cellThickness={0.5}
                cellColor="#334155"
                sectionSize={10}
                sectionThickness={1}
                sectionColor="#475569"
                fadeDistance={48}
              />

              {visibleFloors.map((flNum) => {
                const yOffset = selectedFloor === 'all' ? (flNum - 1) * floorSpacing : 0;
                const flRooms = roomsByFloor[flNum] || [];
                return (
                  <group key={flNum}>
                    <FloorStructure
                      floorNumber={flNum}
                      yOffset={yOffset}
                      showRoof={selectedFloor === 'all' && flNum === 3}
                    />
                    {flRooms.map((room, idx) => {
                      const coords = roomCoordsMap[room.id] || DEFAULT_QUADRANTS[idx % 4];
                      return (
                        <RoomMesh
                          key={room.id}
                          room={room}
                          floorY={yOffset}
                          isSelected={room.id === selectedRoomId}
                          onSelect={(r) => onSelectRoom(r ? r.id : null)}
                          showLabels={showLabels}
                          posX={coords.pos_x}
                          posZ={coords.pos_z}
                          width={coords.width}
                          depth={coords.depth}
                        />
                      );
                    })}
                  </group>
                );
              })}

              <ContactShadows position={[0, -0.17, 0]} opacity={0.4} scale={40} blur={2} />
            </Suspense>

            <OrbitControls
              enableDamping
              dampingFactor={0.07}
              minDistance={10}
              maxDistance={55}
              maxPolarAngle={Math.PI / 2 - 0.04}
            />
          </Canvas>
        </div>
      </div>
    </div>
  );
}
