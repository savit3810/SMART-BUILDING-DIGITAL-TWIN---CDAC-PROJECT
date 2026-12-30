import React, { useMemo, useState } from 'react';
import { Html } from '@react-three/drei';
import * as THREE from 'three';

export const STATUS_COLORS = {
  available: '#10b981', // Green
  occupied: '#ef4444', // Red
  attention: '#f97316', // Orange
  utility: '#3b82f6', // Blue
};

export const STATUS_LABELS = {
  available: 'Available',
  occupied: 'Occupied',
  attention: 'Attention Required',
  utility: 'Utility / Maintenance',
};

function RoomFurniture({ roomType, width, depth, lightOn, acOn }) {
  if (roomType === 'office') {
    const deskPositions = [
      [-width * 0.22, -depth * 0.18],
      [width * 0.22, -depth * 0.18],
      [-width * 0.22, depth * 0.18],
      [width * 0.22, depth * 0.18],
    ];
    return (
      <group>
        {deskPositions.map(([dx, dz], idx) => (
          <group key={idx} position={[dx, 0, dz]}>
            {/* Desk */}
            <mesh position={[0, 0.38, 0]} castShadow receiveShadow>
              <boxGeometry args={[1.6, 0.08, 0.85]} />
              <meshStandardMaterial color="#e2e8f0" roughness={0.6} />
            </mesh>
            {/* Desk legs */}
            <mesh position={[-0.7, 0.19, 0]} castShadow>
              <boxGeometry args={[0.06, 0.38, 0.75]} />
              <meshStandardMaterial color="#475569" />
            </mesh>
            <mesh position={[0.7, 0.19, 0]} castShadow>
              <boxGeometry args={[0.06, 0.38, 0.75]} />
              <meshStandardMaterial color="#475569" />
            </mesh>
            {/* Monitor */}
            <mesh position={[0, 0.62, -0.2]} castShadow>
              <boxGeometry args={[0.65, 0.38, 0.05]} />
              <meshStandardMaterial
                color="#0f172a"
                emissive={lightOn ? '#38bdf8' : '#000000'}
                emissiveIntensity={lightOn ? 0.35 : 0}
              />
            </mesh>
            {/* Chair */}
            <mesh position={[0, 0.28, 0.55]} castShadow>
              <boxGeometry args={[0.45, 0.48, 0.42]} />
              <meshStandardMaterial color="#334155" />
            </mesh>
          </group>
        ))}
      </group>
    );
  }

  if (roomType === 'meeting') {
    const chairs = [-1.6, -0.55, 0.55, 1.6];
    return (
      <group>
        {/* Conference Table */}
        <mesh position={[0, 0.42, 0]} castShadow receiveShadow>
          <boxGeometry args={[4.4, 0.1, 1.8]} />
          <meshStandardMaterial color="#cbd5e1" roughness={0.4} metalness={0.1} />
        </mesh>
        <mesh position={[0, 0.21, 0]} castShadow>
          <boxGeometry args={[2.8, 0.42, 0.8]} />
          <meshStandardMaterial color="#475569" />
        </mesh>
        {chairs.map((cx, i) => (
          <React.Fragment key={i}>
            <mesh position={[cx, 0.28, -1.2]} castShadow>
              <boxGeometry args={[0.45, 0.48, 0.42]} />
              <meshStandardMaterial color="#1e293b" />
            </mesh>
            <mesh position={[cx, 0.28, 1.2]} castShadow>
              <boxGeometry args={[0.45, 0.48, 0.42]} />
              <meshStandardMaterial color="#1e293b" />
            </mesh>
          </React.Fragment>
        ))}
        {/* Wall Conferencing Screen */}
        <mesh position={[0, 1.35, -depth / 2 + 0.18]} castShadow>
          <boxGeometry args={[2.6, 1.2, 0.08]} />
          <meshStandardMaterial
            color="#0f172a"
            emissive={lightOn ? '#0ea5e9' : '#000000'}
            emissiveIntensity={lightOn ? 0.45 : 0}
          />
        </mesh>
      </group>
    );
  }

  if (roomType === 'training') {
    const rows = [-1.4, 0.4, 2.0];
    const cols = [-2.0, 2.0];
    return (
      <group>
        {/* Instructor Podium */}
        <mesh position={[0, 0.5, -depth / 2 + 1.0]} castShadow>
          <boxGeometry args={[1.6, 0.9, 0.7]} />
          <meshStandardMaterial color="#334155" />
        </mesh>
        {/* Projection Screen */}
        <mesh position={[0, 1.45, -depth / 2 + 0.18]} castShadow>
          <boxGeometry args={[3.8, 1.4, 0.08]} />
          <meshStandardMaterial
            color="#f8fafc"
            emissive={lightOn ? '#bae6fd' : '#000000'}
            emissiveIntensity={lightOn ? 0.4 : 0}
          />
        </mesh>
        {rows.map((rz, rIdx) =>
          cols.map((cx, cIdx) => (
            <group key={`${rIdx}-${cIdx}`} position={[cx, 0, rz]}>
              <mesh position={[0, 0.38, 0]} castShadow>
                <boxGeometry args={[2.8, 0.08, 0.65]} />
                <meshStandardMaterial color="#e2e8f0" />
              </mesh>
              <mesh position={[-0.7, 0.25, 0.5]} castShadow>
                <boxGeometry args={[0.42, 0.45, 0.4]} />
                <meshStandardMaterial color="#1e293b" />
              </mesh>
              <mesh position={[0.7, 0.25, 0.5]} castShadow>
                <boxGeometry args={[0.42, 0.45, 0.4]} />
                <meshStandardMaterial color="#1e293b" />
              </mesh>
            </group>
          ))
        )}
      </group>
    );
  }

  // Utility / Server Room
  const racks = [-2.2, -0.75, 0.75, 2.2];
  return (
    <group>
      {racks.map((rx, idx) => (
        <group key={idx} position={[rx, 0, -0.6]}>
          <mesh position={[0, 1.05, 0]} castShadow receiveShadow>
            <boxGeometry args={[0.95, 2.1, 1.1]} />
            <meshStandardMaterial color="#1e293b" metalness={0.5} roughness={0.4} />
          </mesh>
          {/* Status LED bar */}
          <mesh position={[0, 1.6, 0.57]}>
            <boxGeometry args={[0.6, 0.08, 0.03]} />
            <meshStandardMaterial
              color="#38bdf8"
              emissive={acOn ? '#38bdf8' : '#f59e0b'}
              emissiveIntensity={0.9}
            />
          </mesh>
        </group>
      ))}
    </group>
  );
}

export default function RoomMesh({
  room,
  floorY,
  isSelected,
  onSelect,
  showLabels = true,
  posX = 0,
  posZ = 0,
  width = 9.0,
  depth = 6.8,
}) {
  const [hovered, setHovered] = useState(false);

  const statusColor = STATUS_COLORS[room.status] || STATUS_COLORS.available;
  const wallHeight = 2.85;
  const wallThickness = 0.14;
  const lightOn = room.light_status === 'ON';
  const acOn = room.ac_status === 'ON';

  const doorSideSign = posZ >= 0 ? -1 : 1; // Face central corridor (z=0)
  const extSideSign = -doorSideSign;

  const outlineGeom = useMemo(() => new THREE.BoxGeometry(width + 0.16, wallHeight + 0.1, depth + 0.16), [width, depth]);

  return (
    <group
      position={[posX, floorY, posZ]}
      onClick={(e) => {
        e.stopPropagation();
        onSelect(room);
      }}
      onPointerOver={(e) => {
        e.stopPropagation();
        setHovered(true);
        document.body.style.cursor = 'pointer';
      }}
      onPointerOut={() => {
        setHovered(false);
        document.body.style.cursor = 'default';
      }}
    >
      {/* Room Floor Pad tinted by live telemetry status */}
      <mesh position={[0, 0.06, 0]} receiveShadow>
        <boxGeometry args={[width - 0.12, 0.1, depth - 0.12]} />
        <meshStandardMaterial
          color={statusColor}
          transparent
          opacity={isSelected ? 0.55 : hovered ? 0.42 : 0.28}
          roughness={0.5}
        />
      </mesh>

      {/* Ceiling light fixture strip */}
      <mesh position={[0, wallHeight - 0.08, 0]}>
        <boxGeometry args={[width * 0.55, 0.06, 0.35]} />
        <meshStandardMaterial
          color={lightOn ? '#fef08a' : '#64748b'}
          emissive={lightOn ? '#fde047' : '#000000'}
          emissiveIntensity={lightOn ? 1.1 : 0}
        />
      </mesh>

      {/* Wall-mounted HVAC unit */}
      <mesh position={[0, wallHeight - 0.45, extSideSign * (depth / 2 - 0.22)]} castShadow>
        <boxGeometry args={[1.5, 0.32, 0.28]} />
        <meshStandardMaterial
          color="#f1f5f9"
          emissive={acOn ? '#0ea5e9' : '#000000'}
          emissiveIntensity={acOn ? 0.35 : 0}
        />
      </mesh>

      {/* Back / Exterior Wall with large glass window */}
      <group position={[0, wallHeight / 2, extSideSign * (depth / 2)]}>
        {/* Lower wall sill */}
        <mesh position={[0, -wallHeight * 0.32, 0]} castShadow receiveShadow>
          <boxGeometry args={[width, wallHeight * 0.36, wallThickness]} />
          <meshStandardMaterial color="#e2e8f0" roughness={0.7} />
        </mesh>
        {/* Glass window pane */}
        <mesh position={[0, wallHeight * 0.12, 0]}>
          <boxGeometry args={[width - 0.5, wallHeight * 0.48, 0.05]} />
          <meshPhysicalMaterial
            color="#bae6fd"
            transparent
            opacity={0.38}
            roughness={0.1}
            metalness={0.1}
          />
        </mesh>
        {/* Top lintel */}
        <mesh position={[0, wallHeight * 0.42, 0]} castShadow>
          <boxGeometry args={[width, wallHeight * 0.16, wallThickness]} />
          <meshStandardMaterial color="#cbd5e1" />
        </mesh>
      </group>

      {/* Corridor Wall with Door Opening */}
      <group position={[0, wallHeight / 2, doorSideSign * (depth / 2)]}>
        <mesh position={[-width * 0.28, 0, 0]} castShadow receiveShadow>
          <boxGeometry args={[width * 0.44, wallHeight, wallThickness]} />
          <meshStandardMaterial color="#f1f5f9" transparent opacity={0.72} />
        </mesh>
        <mesh position={[width * 0.28, 0, 0]} castShadow receiveShadow>
          <boxGeometry args={[width * 0.44, wallHeight, wallThickness]} />
          <meshStandardMaterial color="#f1f5f9" transparent opacity={0.72} />
        </mesh>
        {/* Door Frame & Leaf */}
        <mesh position={[0, -0.25, 0.06]} castShadow>
          <boxGeometry args={[1.05, 2.2, 0.07]} />
          <meshStandardMaterial color="#0f766e" roughness={0.5} />
        </mesh>
      </group>

      {/* Left & Right Partition Walls */}
      <mesh position={[-width / 2, wallHeight / 2, 0]} castShadow receiveShadow>
        <boxGeometry args={[wallThickness, wallHeight, depth]} />
        <meshStandardMaterial color="#f8fafc" transparent opacity={0.55} />
      </mesh>
      <mesh position={[width / 2, wallHeight / 2, 0]} castShadow receiveShadow>
        <boxGeometry args={[wallThickness, wallHeight, depth]} />
        <meshStandardMaterial color="#f8fafc" transparent opacity={0.55} />
      </mesh>

      {/* Interior Furniture */}
      <RoomFurniture
        roomType={room.room_type}
        width={width}
        depth={depth}
        lightOn={lightOn}
        acOn={acOn}
      />

      {/* Selection / Hover Highlight Frame */}
      {(isSelected || hovered) && (
        <lineSegments geometry={new THREE.EdgesGeometry(outlineGeom)} position={[0, wallHeight / 2, 0]}>
          <lineBasicMaterial color={isSelected ? '#2563eb' : statusColor} linewidth={2} />
        </lineSegments>
      )}

      {/* 3D Floating Label */}
      {showLabels && (
        <Html position={[0, wallHeight + 0.35, 0]} center distanceFactor={28}>
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              onSelect(room);
            }}
            className={`px-2 py-1 rounded-md shadow-md border text-left whitespace-nowrap transition-transform ${
              isSelected
                ? 'bg-navy-900 text-white border-blue-400 scale-105'
                : 'bg-white/95 text-slate-800 border-slate-300 hover:scale-105'
            }`}
          >
            <div className="flex items-center gap-1.5 text-[10px] font-bold">
              <span
                className="h-2 w-2 rounded-full inline-block shrink-0"
                style={{ backgroundColor: statusColor }}
              />
              <span>{room.room_code}</span>
              <span className="opacity-70">· {room.temperature?.toFixed(1)}°C</span>
            </div>
            <div className="text-[9px] opacity-80">
              {room.occupancy}/{room.capacity} occ · {room.power_kw?.toFixed(2)} kW
            </div>
          </button>
        </Html>
      )}
    </group>
  );
}
