import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { WALK } from '../../src/config';
import { GATE, MOMENT_AT, ROCK, SOLID, SPAWN, TRAIL } from '../../src/domains/greenland/layout';
import { HeightField, type TerrainMeta } from '../../src/domains/greenland/terrain';
import { unpackHeights } from '../../src/engine/load';
import { WALKABLE } from '../../src/data/content';
import { alongPath, placeAt, pointAlong } from '../../src/explore/discover';
import { FollowCamera } from '../../src/explore/camera';
import { type Ground, Walker } from '../../src/explore/walk';

const dir = 'public/assets/greenland/';
const meta = JSON.parse(readFileSync(`${dir}terrain.json`, 'utf8')) as TerrainMeta;
const land = new HeightField(unpackHeights(new Uint8Array(gunzipSync(readFileSync(`${dir}height.dat`))), meta.n, meta.lo, meta.hi), meta.n, meta.half);
const gate = { x: ROCK[0], z: ROCK[1], ...GATE };
const still = { x: 0, z: 0, run: false, jump: false };

describe('walking', () => {
  it('reads the ground where the visitor starts', () => {
    const w = new Walker(land);
    w.place(...SPAWN.at, SPAWN.yaw);
    expect(w.y).toBeGreaterThan(2);
    for (let i = 0; i < 60; i++) w.step(1 / 60, still);
    expect(Math.hypot(w.x - SPAWN.at[0], w.z - SPAWN.at[1])).toBeLessThan(0.05);
  });

  it('can walk the whole story trail, from the desert to inside the gate, without getting stuck', () => {
    const w = new Walker(land, SOLID, [], gate), total = alongPath(TRAIL, ...TRAIL.at(-1)!);
    w.place(...SPAWN.at);
    let t = 0, far = 0;
    const stuck: string[] = [];
    let mark = 0;
    while (far < total - 2 && t < 400) {
      far = Math.max(far, alongPath(TRAIL.slice(0), w.x, w.z) > far + 40 ? far : alongPath(TRAIL, w.x, w.z));
      const [gx, gz] = pointAlong(TRAIL, far + 3), L = Math.hypot(gx - w.x, gz - w.z) || 1;
      w.step(1 / 60, { x: (gx - w.x) / L, z: (gz - w.z) / L, run: true, jump: false });
      t += 1 / 60;
      if (Math.floor(t / 10) > mark) { mark = Math.floor(t / 10); if (process.env.TRACE && mark < 40) console.log(t.toFixed(0), far.toFixed(0), w.x.toFixed(1), w.y.toFixed(1), w.z.toFixed(1)); }
    }
    if (far < total - 2) stuck.push(`${w.x.toFixed(1)}, ${w.y.toFixed(1)}, ${w.z.toFixed(1)} after ${far.toFixed(0)} of ${total.toFixed(0)} m`);
    expect(stuck).toEqual([]);
  }, 30_000);

  it('puts every moment on ground a visitor can stand on', () => {
    for (const [id, [x, z]] of Object.entries(MOMENT_AT)) {
      const w = new Walker(land, SOLID, [], gate);
      w.place(x, z);
      for (let i = 0; i < 30; i++) w.step(1 / 60, still);
      expect(Math.hypot(w.x - x, w.z - z), id).toBeLessThan(1.5);
      expect(land.at(x, z), id).toBeGreaterThan(-WALK.wadeDepth);
    }
  });

  it('can reach every place, and passes the story places in order', () => {
    const G = WALKABLE.greenland!, seen = new Set<string>();
    for (let x = -410; x < 410; x += 6) for (let z = -410; z < 410; z += 6) if (land.at(x, z) > -0.9) { const p = placeAt(G.places, x, z); if (p) seen.add(p.id); }
    expect([...seen].sort()).toEqual(G.places.map((p) => p.id).sort());
    for (const m of G.moments.slice(1)) { const [x, z] = MOMENT_AT[m.id]!; expect(placeAt(G.places, x, z)?.id, m.id).toBe(m.place); }
  });

  it('keeps the camera out of tree trunks', () => {
    const flat: Ground = { at: () => 1 }, trunk = { x: 0, z: -4.6, r: 0.5 }, cam = new FollowCamera(flat, [], [trunk]);
    const pose = { position: new THREE.Vector3(), look: new THREE.Vector3(), fov: 55 };
    for (let yaw = -0.5; yaw <= 0.5; yaw += 0.05) {
      cam.reset(0, 1, 0, yaw);
      for (let i = 0; i < 120; i++) cam.update(1 / 60, 0, 1, 0, 0, 1.6, pose);
      expect(Math.hypot(pose.position.x - trunk.x, pose.position.z - trunk.z)).toBeGreaterThan(trunk.r + 0.4);
    }
  });

  it('never lets anyone into deep water', () => {
    const w = new Walker(land);
    w.place(-60, 325);
    for (let i = 0; i < 1200; i++) w.step(1 / 60, { x: 0, z: 1, run: true, jump: i % 90 === 0 });
    expect(-land.at(w.x, w.z)).toBeLessThanOrEqual(WALK.wadeDepth + 0.01);
  });

  it('stops at a wall and slides along it', () => {
    const w = new Walker({ at: () => 0 }, [{ x: 0, z: 5, hw: 3, hd: 0.5, yaw: 0 }]);
    w.place(0, 0);
    for (let i = 0; i < 180; i++) w.step(1 / 60, { x: 0.3, z: 0.95, run: true, jump: false });
    expect(w.x).toBeGreaterThan(3);
  });

  it('jumps about as high as the setting says', () => {
    const w = new Walker({ at: () => 0 });
    let top = 0;
    for (let i = 0; i < 90; i++) { w.step(1 / 60, { ...still, jump: i === 0 }); top = Math.max(top, w.y); }
    expect(top).toBeGreaterThan(WALK.jump * 0.85); expect(top).toBeLessThan(WALK.jump * 1.1); expect(w.grounded).toBe(true);
  });
});
