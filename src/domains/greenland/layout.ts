/** Where things stand in our version of Greenland. App design: directions follow data/greenland.json, distances are compressed. */
export type XZ = readonly [number, number];
/** Yaw 0 looks south (+z). This one looks along the road to the kingdom. */
export const SPAWN: { at: XZ; yaw: number } = { at: [-60, 300], yaw: 2.61 };
export const ROCK: XZ = [285, -285];
export const TOWN: XZ = [214, -214];

/** The road that winds up the red rock. Same numbers as `ramp` in scripts/bake/terrain.py. */
export const rampAt = (deg: number): XZ => { const t = (deg - 12) / 116, r = 66 - 19 * t, a = (deg * Math.PI) / 180; return [ROCK[0] + r * Math.cos(a), ROCK[1] + r * Math.sin(a)]; };

/** Where each story point can be read. Moment 1 is read from the start, looking toward the kingdom where it happens. */
export const MOMENT_AT: Record<string, XZ> = {
  thors: [-52, 283], arrival: [-66, 250], doc_green: [-86, 222], river: [-163, 118], sea_hulk: [-150, -52], skull_wall: [-34, -186],
  mines: [186, -190], throne: rampAt(48), offer: rampAt(124), two_steves: [269, -266],
};
export const TRAIL: XZ[] = [
  [-60, 300], [-52, 283], [-66, 250], [-86, 222], [-124, 178], [-163, 118], [-166, 62], [-152, 6], [-150, -52], [-118, -104], [-72, -150], [-34, -186],
  [20, -216], [92, -222], [150, -204], [186, -190], [214, -206], [262, -204], [316, -212], [350, -240], [354, -262],
  ...[13, 24, 36, 48, 60, 72, 84, 96, 108, 118, 127].map(rampAt), [262, -256], [269, -266],
];
export const WRECK = { at: [-96, 262] as XZ, yaw: 0.9 };
/** The long wall across the Barrens. */
export const WALL: XZ[] = [[-132, -214], [-96, -200], [-58, -205], [-20, -198], [22, -204], [60, -196], [96, -206]];
export const WALL_GAP: XZ = [-10, -199.5];

/** Shortest way from a point to a path. */
export function distanceToPath(x: number, z: number, p: readonly XZ[]): number {
  let best = 1e9;
  for (let i = 1; i < p.length; i++) {
    const [ax, az] = p[i - 1]!, [bx, bz] = p[i]!, dx = bx - ax, dz = bz - az, t = Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1)));
    best = Math.min(best, Math.hypot(x - ax - t * dx, z - az - t * dz));
  }
  return best;
}
const HALF_SIZE = [4.0, 4.2, 5.1, 2.9];
/** Huts keep clear of the road and of the places where people stop to read. */
export const HUTS = ([
  // kind, x, z, turn
  [0, 196, -222, 0.4], [1, 206, -234, 1.2], [2, 226, -224, -0.5], [3, 204, -205, 0], [0, 222, -198, 2.6], [3, 232, -206, 0], [2, 190, -238, 0.9], [1, 180, -224, 2.2],
  [3, 176, -208, 0], [0, 172, -192, 1.9], [2, 200, -184, 3.0], [1, 216, -182, 0.2], [3, 232, -188, 0], [0, 246, -198, -1.0], [2, 208, -252, 0.2], [3, 194, -254, 0], [0, 176, -248, 1.4],
  [1, 164, -214, 0.7], [3, 160, -232, 0], [0, 188, -172, 2.4], [3, 250, -184, 0], [2, 262, -190, 0.6], [0, 160, -198, 0.3], [1, 218, -262, 1.0], [3, 206, -270, 0],
] as [number, number, number, number][]).filter(([k, x, z]) => distanceToPath(x, z, TRAIL) > HALF_SIZE[k]! + 1.4);
export const MINES: [number, number, number][] = [[246, -224, 2.4], [232, -246, 2.0], [226, -276, 1.55]];
export const FIRES: XZ[] = [[210, -216], [219, -209], [186, -198], [168, -222], [238, -214], [200, -262], [252, -243], [261, -243], [274, -262], [230, -192], [180, -236]];

export interface Box { x: number; z: number; hw: number; hd: number; yaw: number }
export interface Circle { x: number; z: number; r: number }
/** The citadel's blocks, matching scripts/blender/models.py. Blender's y is our minus z. */
const KEEP: [number, number, number, number, number][] = [[2, 3, 25, 21, 0.2], [-9, 9, 10, 10, 0.6], [12, -5, 9, 11, 0.1], [-8, -7, 12, 9, -0.3], [-14, 2, 8, 9, 0.5], [13, 12, 8, 8, 0.9], [1, -13, 9, 7, 0.15], [-3, 17, 12, 8, 0.3], [18, 3, 7, 9, -0.2]];
export const BOXES: Box[] = [
  ...KEEP.map(([x, y, w, d, a]) => ({ x: ROCK[0] + x, z: ROCK[1] - y, hw: w / 2 + 0.7, hd: d / 2 + 0.7, yaw: a })),
  ...HUTS.map(([k, x, z, a]) => { const [w, d] = ([[6, 5], [5, 5], [8, 5.5], [4.9, 4.9]] as const)[k]!; return { x, z, hw: w / 2 + 0.3, hd: d / 2 + 0.3, yaw: a }; }), // the feet of the walls stick out
];
const WRECK_BOX: Box = { x: WRECK.at[0], z: WRECK.at[1], hw: 3.1, hd: 9.4, yaw: WRECK.yaw };
/** The wall in short pieces, open where it has slumped. */
const WALL_BOXES: Box[] = WALL.slice(1).flatMap(([bx, bz], i) => {
  const [ax, az] = WALL[i]!, L = Math.hypot(bx - ax, bz - az), n = Math.round(L / 3);
  return Array.from({ length: n }, (_, k) => ({ x: ax + ((bx - ax) * (k + 0.5)) / n, z: az + ((bz - az) * (k + 0.5)) / n, hw: L / n / 2, hd: 0.9, yaw: -Math.atan2(bz - az, bx - ax) }))
    .filter((b) => Math.hypot(b.x - WALL_GAP[0], b.z - WALL_GAP[1]) > 5.5);
});
export const SOLID: Box[] = [...BOXES, WRECK_BOX, ...WALL_BOXES];
export const GATE = { r0: 30.8, r1: 36.4, angle: (128 * Math.PI) / 180, half: 0.062 };
export const PORT_BANNER_VIEW: XZ = [122, 236];
