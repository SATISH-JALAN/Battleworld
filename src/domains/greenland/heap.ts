import * as THREE from 'three';
import { hash, solidMaterial } from './props';
import type { Shared } from './scene';

/** Size in metres for a full-grown worm: where the hole ends, where the earth is highest, where it runs out, and how high it is. */
const HEAP = { hole: 0.50, crest: 0.92, edge: 2.5, high: 0.36, around: 44, rings: 9, lumps: 46 };

const wave = (a: number, s: number): number => 0.5 + 0.5 * (0.5 * Math.sin(a * 3 + s) + 0.3 * Math.sin(a * 7 + s * 2.3) + 0.2 * Math.sin(a * 13 + s * 5.1));

/** Earth pushed up round the hole where something came out of the ground, with loose lumps lying on it. It follows the slope. */
export function heap(s: Shared, x: number, z: number, size: number, seed: number): THREE.Mesh {
  const p: number[] = [], c: number[] = [], ix: number[] = [], { around, rings } = HEAP, y0 = s.field.at(x, z);
  const height = (r: number, a: number): number => {
    const up = HEAP.high * (0.55 + 0.9 * wave(a, seed)), crest = HEAP.crest * (0.9 + 0.25 * wave(a * 2, seed + 4)), edge = HEAP.edge * (0.72 + 0.5 * wave(a, seed + 9));
    return r < crest ? up * (1 - 1.9 * ((crest - r) / (crest - HEAP.hole * 0.8)) ** 2) : up * Math.max(0, 1 - (r - crest) / (edge - crest)) ** 1.7 - 0.09 * THREE.MathUtils.smoothstep(r, edge * 0.8, edge * 1.15);
  };
  const at = (r: number, a: number, lift = 0): [number, number, number] => { const dx = Math.cos(a) * r * size, dz = Math.sin(a) * r * size; return [dx, s.field.at(x + dx, z + dz) - y0 + (height(r, a) + lift) * size, dz]; };
  for (let j = 0; j <= rings; j++) for (let i = 0; i < around; i++) {
    const t = j / rings, r = HEAP.hole * 0.8 + (HEAP.edge * 1.2 - HEAP.hole * 0.8) * t ** 1.25, a = ((i + (j % 2) * 0.5) / around) * Math.PI * 2;
    p.push(...at(r * (1 + 0.05 * (hash(i, j, seed) - 0.5)), a, 0.09 * (hash(i, j, seed + 1) - 0.5))); c.push(THREE.MathUtils.lerp(0.25, 1, Math.min(1, t * 3.2)), 1, 1);
    if (j < rings) { const b = j * around + i, n = j * around + ((i + 1) % around); ix.push(b, n, b + around, n, n + around, b + around); }
  }
  for (let k = 0; k < HEAP.lumps; k++) {
    const r = HEAP.crest * 0.85 + (HEAP.edge * 1.25 - HEAP.crest) * hash(k, seed, 2) ** 1.4, a = hash(k, seed, 3) * 6.283, big = 0.035 + 0.13 * hash(k, seed, 4) ** 3, [mx, my, mz] = at(r, a, big * 0.35);
    const g = new THREE.IcosahedronGeometry(1, big > 0.07 ? 1 : 0), q = g.attributes.position!, b = p.length / 3;
    for (let i = 0; i < q.count; i++) {
      const v = new THREE.Vector3().fromBufferAttribute(q, i), w = 0.72 + 0.5 * hash(Math.round(v.x * 9) + k, Math.round(v.y * 9), Math.round(v.z * 9) + seed);
      p.push(mx + v.x * big * size * w * 1.2, my + v.y * big * size * w * 0.85, mz + v.z * big * size * w); c.push(v.y < -0.3 ? 0.45 : 1, 1, 1); ix.push(b + i);
    }
    g.dispose();
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); g.setIndex(ix); g.computeVertexNormals();
  const m = new THREE.Mesh(g, solidMaterial(s, 'mud', 2.1, { tint: '#cdb8a6', dust: 0.12, bump: 1.2 }));
  m.position.set(x, y0, z); m.castShadow = m.receiveShadow = true;
  return m;
}
