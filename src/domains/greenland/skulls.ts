import * as THREE from 'three';
import type { Extra, Shared } from './scene';
import { WALL, WALL_GAP } from './layout';
import { compose, hash, loadScene, plain as unpacked, plainStone } from './props';
import { placeOf, Scatter, type Place } from './scatter';
import { worldMaterial } from './world';

/** Slow noise, for shade that differs from place to place. */
const NOISE = 'float sH(vec2 p){ return fract(sin(dot(p, vec2(12.98, 78.23))) * 43758.5); } float sN(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(sH(i), sH(i + vec2(1, 0)), f.x), mix(sH(i + vec2(0, 1)), sH(i + vec2(1, 1)), f.x), f.y); }';

/** Sizes in metres, and how far each amount of detail reaches. */
const LOOK = {
  phone: { near: 6.5, most: 10, light: 24, shadow: 26 },
  laptop: { near: 15, most: 60, light: 80, shadow: 42 },
  step: 0.60, row: 0.47, small: 0.70, large: 0.94,
};

/** The long wall in the Barrens, built of Hulk skulls and slumped in places. */
export async function skullWall(s: Shared): Promise<Extra> {
  const gltf = await loadScene(`${s.base}assets/models/skulls.glb`), parts = new Map<string, THREE.Mesh>(), root = new THREE.Group(), L = LOOK[s.q.tier], F = s.field;
  gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse((o) => { if ((o as THREE.Mesh).isMesh) parts.set(o.name, o as THREE.Mesh); });
  const bone = [0, 1].map((k) => {
    const src = parts.get(`skull${k}`)!.material as THREE.MeshStandardMaterial;
    return worldMaterial({ map: src.map, normalMap: src.normalMap, normalScale: new THREE.Vector2(1.25, 1.25) }, s.u, {
      key: 'skulls', mapped: '', uniforms: { uOrm: { value: src.roughnessMap } }, fragmentHead: `varying vec3 vL; uniform sampler2D uOrm; ${NOISE}`,
      vertexHead: 'varying vec3 vL;', vertex: 'vL = position;',
      // each has its own shade; red dust lies on whatever faces up
      fragment: `vec3 orm = texture2D(uOrm, vMapUv).rgb; vec2 id = floor(vW.xz * 1.6 + floor(vW.y * 2.1) * 7.3); float own = sH(id), big = sN(vW.xz * .45 + vW.y * .8), fine = sN(vW.xz * 5. + vW.y * 6.);
        vec3 b = diffuseColor.rgb; float lum = dot(b, vec3(.2126, .7152, .0722)); b = mix(vec3(lum), b, .52) * vec3(1.04, .97, .90) * mix(.50, .92, own * .45 + big * .55);
        float up = smoothstep(.25, .95, wNormal.y + (fine - .5) * .9);
        b = mix(b, vec3(.34, .175, .105) * mix(.7, 1.15, fine), clamp(up * .55 + smoothstep(.62, .9, big * .6 + fine * .4) * .35, 0., .8));
        // neighbours keep the light off the sides and the underneath
        float gap = mix(.30, 1., smoothstep(-.46, .12, vL.y)) * mix(1., .45, smoothstep(.20, .40, abs(vL.x)));
        wAo = pow(orm.r, 1.15) * gap; b *= mix(.30, 1., wAo); wRough = .92; wGloss = .4; diffuseColor.rgb = b;`,
    });
  });
  const geo = (n: string): THREE.BufferGeometry => { const m = parts.get(n)!; return unpacked(m.geometry.clone()).applyMatrix4(m.matrixWorld); };
  const plain = plainStone().scale(0.36, 0.40, 0.46);
  const afar = worldMaterial({ color: '#7a6d60', roughness: 0.95 }, s.u, { key: 'skulls-afar', fragmentHead: NOISE, fragment: 'float big = sN(vW.xz * 1.9 + vW.y * 2.3); diffuseColor.rgb *= mix(.42, 1.15, big); wAo = .8;' });
  // a small plain shape throws each skull's shadow, so the real ones needn't be drawn twice
  const unseen = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false });

  const all: Place[] = [], out = new THREE.Vector3();
  for (let i = 1, n = 0; i < WALL.length; i++) {
    const [ax, az] = WALL[i - 1]!, [bx, bz] = WALL[i]!, long = Math.hypot(bx - ax, bz - az), along = Math.atan2(bz - az, bx - ax);
    out.set(-Math.sin(along), 0, Math.cos(along)); // toward the side visitors come from
    for (let d = 0; d < long; d += LOOK.step, n++) {
      const x = ax + ((bx - ax) * d) / long, z = az + ((bz - az) * d) / long, ruin = Math.min(1, Math.hypot(x - WALL_GAP[0], z - WALL_GAP[1]) / 9) ** 2;
      const tall = Math.round((4.1 + 2.0 * Math.sin(n * 0.063) + 1.2 * Math.sin(n * 0.41 + 1) + hash(n, 3) * 1.1) * (0.12 + 0.88 * ruin));
      if (ruin < 0.10) continue;
      for (let r = 0; r < tall; r++) for (let w = 0; w < (r < 2 ? 2 : 1); w++) {
        const deep = r < 2 ? (w ? -0.36 : 0.36) : (hash(n, r, 5) - 0.5) * 0.25, slide = (r % 2 ? 0.5 : 0) * LOOK.step + (hash(n, r, w) - 0.5) * 0.12;
        const px = x + Math.cos(along) * slide + out.x * deep, pz = z + Math.sin(along) * slide + out.z * deep, size = LOOK.small + (LOOK.large - LOOK.small) * hash(n, r, w + 7);
        const face = (r < 2 ? w === 0 : hash(n, r, 13) < 0.68) ? 1 : -1, yaw = Math.atan2(out.x * face, out.z * face) + (hash(n, r, w + 21) - 0.5) * 0.75, fallen = hash(n, r, w + 31) > 0.93 ? 1.2 : 0;
        const y = F.at(px, pz) + 0.16 + r * LOOK.row + (hash(n, r, w + 9) - 0.5) * 0.06;
        all.push(placeOf(px, y, pz, hash(n, r, w + 17) > 0.62 ? 1 : 0, compose(px, y, pz, (hash(n, r, w + 23) - 0.5) * 0.34 + fallen, yaw, (hash(n, r, w + 29) - 0.5) * 0.40 + fallen * 0.6, size)));
      }
    }
  }
  const S = new Scatter(root), hi = [0, 1].map((k) => S.group(geo(`skull${k}`), bone[k]!, L.most)), lo = [0, 1].map((k) => S.group(geo(`skull${k}_lo`), bone[k]!, all.length)), far = S.group(plain, afar, all.length), shade = S.group(plain, unseen, all.length, { casts: true, receives: false });
  const last = new THREE.Vector3(1e9, 0, 0);
  return {
    object: root,
    update(_dt, f, camera) {
      const moved = last.distanceToSquared(f) > 9;
      if (!S.begin(camera, moved)) return;
      last.copy(f);
      for (const q of all) {
        const d = S.distance(q), k = q[3]!;
        if (Math.hypot(q[0]! - f.x, q[2]! - f.z) < L.shadow) S.add(q, shade);
        if (!S.sees(q, d)) continue;
        if (d < L.near && !S.full(hi[k]!)) S.add(q, hi[k]!); else S.add(q, d < L.light ? lo[k]! : far);
      }
      S.end();
    },
    dispose() { for (const m of bone) { m.map?.dispose(); m.normalMap?.dispose(); } for (const p of parts.values()) (p.material as THREE.MeshStandardMaterial).roughnessMap?.dispose(); },
  };
}
