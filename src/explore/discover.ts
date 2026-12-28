import type { Moment, Place } from '../data/types';
import { DISCOVER } from '../config';

export interface Spot { moment: Moment; x: number; z: number }

/** The place the visitor is standing in. Where circles overlap, the one they are deepest inside wins. */
export function placeAt(places: readonly Place[], x: number, z: number): Place | null {
  let best: Place | null = null, deep: number = DISCOVER.placeShare;
  for (const p of places) { const d = Math.hypot(p.xz[0] - x, p.xz[1] - z) / p.radius_m; if (d < deep) { best = p; deep = d; } }
  return best;
}
/** The next unread moment in story order, or null when all are read. */
export function nextSpot(spots: readonly Spot[], read: readonly string[]): Spot | null {
  return [...spots].sort((a, b) => a.moment.order - b.moment.order).find((s) => !read.includes(s.moment.id)) ?? null;
}
/** The moment close enough to read. When two overlap, an unread one wins, then the nearer. */
export function spotInReach(spots: readonly Spot[], read: readonly string[], x: number, z: number, reach = DISCOVER.moment): Spot | null {
  let best: Spot | null = null, score = Infinity;
  for (const s of spots) {
    const d = Math.hypot(s.x - x, s.z - z);
    if (d > reach) continue;
    const k = d + (read.includes(s.moment.id) ? 100 : 0);
    if (k < score) { best = s; score = k; }
  }
  return best;
}
/** Which markers show: in story mode the next one always does; otherwise only what is near. */
export function visibleSpots(spots: readonly Spot[], read: readonly string[], x: number, z: number, story: boolean): Spot[] {
  const next = story ? nextSpot(spots, read) : null;
  return spots.filter((s) => s === next || Math.hypot(s.x - x, s.z - z) < DISCOVER.hint);
}
/** Distance along a path to its point nearest (x, z). */
export function alongPath(path: readonly (readonly [number, number])[], x: number, z: number): number {
  let best = Infinity, at = 0, sum = 0;
  for (let i = 1; i < path.length; i++) {
    const [ax, az] = path[i - 1]!, [bx, bz] = path[i]!, dx = bx - ax, dz = bz - az, L = Math.hypot(dx, dz), t = Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / (L * L || 1))), d = Math.hypot(x - ax - t * dx, z - az - t * dz);
    if (d < best) { best = d; at = sum + t * L; }
    sum += L;
  }
  return at;
}
export function pointAlong(path: readonly (readonly [number, number])[], s: number): [number, number] {
  for (let i = 1; i < path.length; i++) {
    const [ax, az] = path[i - 1]!, [bx, bz] = path[i]!, L = Math.hypot(bx - ax, bz - az);
    if (s <= L) return [ax + ((bx - ax) * s) / L, az + ((bz - az) * s) / L];
    s -= L;
  }
  const e = path[path.length - 1]!;
  return [e[0], e[1]];
}
