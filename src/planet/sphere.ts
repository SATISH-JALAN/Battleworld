import { Vector3 } from 'three';

export const ID_W = 2048;
export const ID_H = 1024;

/** The direction formula shared with planet/bake/bake.c. Angles in degrees. */
export function directionOf(lat: number, lon: number): Vector3 {
  const a = (lat * Math.PI) / 180, o = (lon * Math.PI) / 180;
  return new Vector3(Math.cos(a) * Math.cos(o), Math.sin(a), -Math.cos(a) * Math.sin(o));
}

/** Which domain number is under this direction, or null over a chasm. */
export function idAt(ids: Uint8Array, d: { x: number; y: number; z: number }): number | null {
  const lat = Math.asin(Math.max(-1, Math.min(1, d.y))), lon = Math.atan2(-d.z, d.x);
  const i = Math.min(ID_W - 1, Math.floor((lon / (2 * Math.PI) + 0.5) * ID_W)), j = Math.min(ID_H - 1, Math.floor((0.5 - lat / Math.PI) * ID_H));
  return ids[j * ID_W + i] || null;
}

/** The angle equal to `to` that is closest to `from`, so the globe never spins the long way round. */
export function nearestTurn(from: number, to: number): number {
  const t = 2 * Math.PI;
  return from + ((((to - from) % t) + t * 1.5) % t) - Math.PI;
}
