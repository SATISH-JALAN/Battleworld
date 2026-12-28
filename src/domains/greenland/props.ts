import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import type { Extra, Shared } from './scene';
import { LAYER_GLSL, layerIndex, type HeightField } from './terrain';
import { placeOf, Scatter, type Place } from './scatter';
import { skullWall } from './skulls';
import { worldMaterial } from './world';
import { BOXES, distanceToPath, FIRES, HUTS, MINES, ROCK, TRAIL, WRECK, type XZ } from './layout';

export function hash(a: number, b: number, c = 0): number {
  let n = Math.imul(a | 0, 374761393) + Math.imul(b | 0, 668265263) + Math.imul(c | 0, 1442695041);
  n = Math.imul(n ^ (n >>> 13), 1274126177);
  return ((n ^ (n >>> 16)) >>> 0) / 4294967295;
}
export function splatAt(s: Shared, x: number, z: number): [number, number, number] {
  const h = s.meta.half, i = Math.min(s.splatSize - 1, Math.max(0, ((x + h) / (2 * h)) * s.splatSize | 0)), j = Math.min(s.splatSize - 1, Math.max(0, ((z + h) / (2 * h)) * s.splatSize | 0)), o = (j * s.splatSize + i) * 4;
  return [s.splat[o]! / 255, s.splat[o + 1]! / 255, s.splat[o + 2]! / 255];
}

/** Packed models store small whole numbers. Moving them needs plain ones first. */
export function plain(g: THREE.BufferGeometry): THREE.BufferGeometry {
  for (const [name, a] of Object.entries(g.attributes)) {
    if (name === 'color' || (a.array instanceof Float32Array && !(a as unknown as THREE.InterleavedBufferAttribute).isInterleavedBufferAttribute)) continue;
    const n = a.count, k = a.itemSize, out = new Float32Array(n * k);
    for (let i = 0; i < n; i++) for (let c = 0; c < k; c++) out[i * k + c] = a.getComponent(i, c);
    g.setAttribute(name, new THREE.BufferAttribute(out, k));
  }
  return g;
}
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
export async function loadModel(url: string): Promise<Map<string, THREE.BufferGeometry>> {
  const g = await loader.loadAsync(url), out = new Map<string, THREE.BufferGeometry>();
  g.scene.updateMatrixWorld(true);
  g.scene.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) out.set(m.name, plain(m.geometry.clone()).applyMatrix4(m.matrixWorld)); });
  return out;
}
export const loadScene = (url: string) => loader.loadAsync(url);

/** Solid things wrapped in the same close-up materials as the ground. */
/** Mud bricks in rows, bare where the plaster has fallen off: most often low on the wall and along the top. Measured on the house itself, so the rows stay level and straight. */
const BRICKS = `
varying vec3 vOwn, vOwnN; varying float vWhich; uniform float uBricks;
float bare(vec2 q, float y){ return wn(q * .42 + vWhich) * .60 + wn(q * 1.7 + vWhich * 1.7) * .25 + wn(q * 6.) * .10 + wn(q * 19.) * .05 + .13 * smoothstep(1.3, .1, y) - .30 * smoothstep(.25, -.2, y); }
void bricks(vec3 N, inout vec3 c, inout vec3 d, inout float h){
  bool side = abs(vOwnN.x) > abs(vOwnN.z); vec2 q = vec2(side ? vOwn.z : vOwn.x, vOwn.y); float wall = smoothstep(.55, .25, abs(normalize(vOwnN).y));
  float b = bare(q, q.y), gone = smoothstep(.645, .675, b) * wall; if (gone <= 0.) return;
  float lip = smoothstep(.635, .690, bare(q + vec2(-.015, .05), q.y)); // the plaster's edge throws a small shadow on the bricks below it
  float row = floor(q.y / .19), along = q.x / .44 + .5 * mod(row, 2.) + .16 * wn(vec2(row * 7.3, vWhich)), nr = floor(along); vec2 f = vec2(fract(along), fract(q.y / .19)), wear = vec2(wn(q * 8.) + wn(q * 23.) * .6, wn(q.yx * 9. + 4.) + wn(q.yx * 27.) * .6) - .8;
  float sharp = 1. - smoothstep(.25, .8, fwidth(q.y / .19)); vec2 e = min(f, 1. - f) * vec2(.44, .19) + wear * .030; float joint = (1. - smoothstep(.000, .030, min(e.x, e.y))) * sharp * (.35 + .65 * wn(q * 2.3 + 9.)); // mud fills many of the gaps
  float tone = wn(vec2(nr * 3.7 + vWhich, row * 5.1)); vec3 clay = c * mix(vec3(.66, .57, .51), vec3(1.10, .98, .87), mix(.5, tone, sharp)) * (.84 + .32 * wn(q * 13.)) * (1. - .42 * joint);
  vec3 T = normalize(vec3(-N.z, 0., N.x)); vec2 g = vec2(e.x < e.y ? sign(f.x - .5) : 0., e.x < e.y ? 0. : sign(f.y - .5)) * smoothstep(.050, .004, min(e.x, e.y)) * sharp;
  float s = side ? -sign(vOwnN.x) : sign(vOwnN.z); // which way along the wall the rows are counted
  c = mix(c, clay * mix(.50, 1., lip), gone); d = mix(d, d * .8 + (T * g.x * -s + vec3(0., 1., 0.) * g.y) * .55, gone); h = mix(h, h * .7 - .25 * joint, gone);
}`;
export function solidMaterial(s: Shared, layer: 'rock' | 'mud' | 'metal' | 'adobe' | 'bark' | 'timber', scale: number, o: { tint?: string; rough?: number; metal?: number; dust?: number; bump?: number; /** It moves, so its surface is measured from its own middle and doesn't slide. */ carried?: boolean; /** Old plaster has come off in places and shows the mud bricks: 1 yes, 0 no. Walls with either share one shader, so the graphics card has less to learn. */ bricks?: 0 | 1 } = {}): THREE.MeshStandardMaterial {
  const tint = new THREE.Color(o.tint ?? '#ffffff'), L = layerIndex(layer === 'timber' ? 'bark' : layer);
  return worldMaterial({ roughness: o.rough ?? 0.92, metalness: o.metal ?? 0, vertexColors: true }, s.u, {
    key: `solid-${layer}-${scale}-${o.tint}-${o.dust}${o.carried ? '-carried' : ''}${o.bricks === undefined ? '' : '-bricks'}`, fragmentHead: `uniform vec3 uTint; ${o.carried ? 'varying vec3 vAt;' : ''}\n${LAYER_GLSL}${o.bricks === undefined ? '' : BRICKS}`,
    ...(o.carried ? { vertexHead: 'varying vec3 vAt;', vertex: 'vAt = mat3(wM) * transformed;' } : {}),
    ...(o.bricks !== undefined ? { vertexHead: 'varying vec3 vOwn, vOwnN; varying float vWhich;', vertex: 'vOwn = transformed; vOwnN = objectNormal; vWhich = fract(wM[3].x * .371 + wM[3].z * .613) * 40.;' } : {}),
    uniforms: { ...(o.bricks === undefined ? {} : { uBricks: { value: o.bricks } }), uTint: { value: tint }, uCol: { value: s.col }, uNrm: { value: s.nrm } },
    fragment: `vec3 c, d; float h; vec3 N = wNormal; layerSide(${L}., ${scale.toFixed(2)}, ${o.carried ? 'vAt' : 'vW'}, dFdx(vW), dFdy(vW), N, c, d, h);
      ${layer === 'adobe' ? 'vec3 c2, d2; float h2; layerSide(5., 1., vW.zyx * .083 + 2.3, dFdx(vW).zyx * .083, dFdy(vW).zyx * .083, N.zyx, c2, d2, h2); float fk = mix(.45, .8, smoothstep(6., 45., length(vW - cameraPosition))); c = mix(c, c2, fk); d *= 1. - fk * .6;' : ''}
      ${o.bricks === undefined ? '' : 'if (uBricks > .5) bricks(N, c, d, h);'}
      float big = wn(vW.xz * .33 + vW.y * .21) * .6 + wn(vW.xz * 1.1 + vW.y * .7) * .4;
      c *= uTint * mix(.74, 1.22, big);
      float ao = vColor.r;
      // dust settles on ledges, in the colour of the ground
      float up = smoothstep(.45, .95, N.y + (h - .5) * .5) * ${(o.dust ?? 0.55).toFixed(2)}; c = mix(c, vec3(.40, .195, .105) * mix(.8, 1.2, big), up);
      wNormal = normalize(N + d * ${(o.bump ?? 1).toFixed(2)} * (1. - .7 * smoothstep(40., 300., length(vW - cameraPosition))));
      wAo = ao * (.55 + .55 * h); c *= mix(.55, 1., ao); wRough = roughness * mix(.85, 1.05, h); diffuseColor.rgb = c;`,
  });
}

const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), P = new THREE.Vector3(), S = new THREE.Vector3();
export function compose(x: number, y: number, z: number, rx: number, ry: number, rz: number, sx: number, sy = sx, sz = sx): THREE.Matrix4 {
  return M.compose(P.set(x, y, z), Q.setFromEuler(E.set(rx, ry, rz)), S.set(sx, sy, sz));
}

/** Boulders big enough to walk round. Filled when they are placed. */
export const boulders: { x: number; z: number; r: number }[] = [];

interface Stone { x: number; y: number; z: number; rx: number; ry: number; rz: number; s: number; k: number }

/** Boulders that stay put, with two levels of detail, and small stones that follow the visitor. */
function rocks(s: Shared, geo: Map<string, THREE.BufferGeometry>): Extra {
  const root = new THREE.Group(), mat = solidMaterial(s, 'rock', 2.6, { dust: 0.6, bump: 1.1 });
  const all: Stone[] = [], F = s.field, n = new THREE.Vector3();
  boulders.length = 0;
  const clear = (x: number, z: number, r: number): boolean => distanceToPath(x, z, TRAIL) > 2.4 + r && !BOXES.some((b) => Math.hypot(b.x - x, b.z - z) < Math.max(b.hw, b.hd) + r + 0.8) && Math.hypot(x - WRECK.at[0], z - WRECK.at[1]) > 12 + r && Math.hypot(x - ROCK[0], z - ROCK[1]) > 44;
  for (let j = -38; j < 32; j++) for (let i = -40; i < 40; i++) {
    const a = hash(i, j, 1), x = (i + hash(i, j, 2)) * 11, z = (j + hash(i, j, 3)) * 11, y = F.at(x, z), sp = splatAt(s, x, z);
    F.normal(x, z, n, 3);
    // more stones at the foot of cliffs
    const near = Math.max(0, F.at(x + 9, z) - y, F.at(x - 9, z) - y, F.at(x, z + 9) - y, F.at(x, z - 9) - y);
    if (a > 0.055 + Math.min(0.5, near * 0.05) || y < 0.4 || n.y < 0.72) continue;
    const size = 0.5 + 2.6 * hash(i, j, 4) ** 3 + Math.min(1.3, near * 0.06);
    if (!clear(x, z, size * 1.2) || (sp[1] > 0.5 && size > 1.6)) continue;
    all.push({ x, y: y - size * 0.18, z, rx: hash(i, j, 5) * 0.5, ry: hash(i, j, 6) * 6.28, rz: hash(i, j, 7) * 0.5, s: size, k: (hash(i, j, 8) * 4) | 0 });
    if (size > 0.85) boulders.push({ x, z, r: size * 0.82 });
  }
  const S = new Scatter(root), hi = [0, 1, 2, 3].map((k) => S.group(geo.get(`rock${k}`)!, mat, 60, { casts: true })), lo = [0, 1, 2, 3].map((k) => S.group(geo.get(`rock${k}_lo`)!, mat, 700)), tiny = S.group(plainStone(geo.get('rock0_lo')!), mat, 1400);
  const phone = s.q.tier === 'phone', round = phone ? 26 : 48, plainFrom = phone ? 60 : 130, pebbleFrom = phone ? 7 : 14;
  const last = new THREE.Vector3(1e9, 0, 0);
  /** Every stone's place is worked out once; the pebbles follow the visitor. */
  const place = (q: Stone): Place => placeOf(q.x, q.y, q.z, q.k, compose(q.x, q.y, q.z, q.rx, q.ry, q.rz, q.s));
  const big = all.map(place); let pebbles: Place[] = [];
  return {
    object: root,
    update(_dt, f, camera) {
      const moved = last.distanceToSquared(f) > 25;
      if (moved) {
        last.copy(f);
        const R = 15, cell = 2.3, ci = Math.round(f.x / cell), cj = Math.round(f.z / cell);
        pebbles = [];
        for (let j = cj - R; j <= cj + R; j++) for (let i = ci - R; i <= ci + R; i++) {
          if (hash(i, j, 21) > 0.34) continue;
          const x = (i + hash(i, j, 22)) * cell, z = (j + hash(i, j, 23)) * cell, y = F.at(x, z);
          if (y < -0.6 || Math.hypot(x - ROCK[0], z - ROCK[1]) < 40) continue;
          const e = Math.min(1, (R * cell - Math.hypot(x - f.x, z - f.z)) / 6), z0 = (0.05 + 0.2 * hash(i, j, 25) ** 3) * Math.max(0, e);
          if (z0 > 0.004) pebbles.push(place({ x, y: y - z0 * 0.1, z, rx: hash(i, j, 26), ry: hash(i, j, 27) * 6.28, rz: 0, s: z0, k: hash(i, j, 24) > 0.5 ? 2 : 0 }));
        }
      }
      if (!S.begin(camera, moved)) return;
      for (const q of big) {
        const k = q[3]!, d = S.distance(q);
        // the nearest ones throw shadows, which can fall into the picture from behind us
        if (Math.hypot(q[0]! - f.x, q[2]! - f.z) < round && !S.full(hi[k]!)) S.add(q, hi[k]!);
        else if (S.sees(q, d)) S.add(q, d > plainFrom ? tiny : lo[k]!);
      }
      for (const q of pebbles) { const d = S.distance(q); if (S.sees(q, d)) S.add(q, d > pebbleFrom ? tiny : lo[q[3]!]!); }
      S.end();
    },
  };
}

/** Twenty flat sides: enough for a pebble, or for a boulder a few pixels high. */
export function plainStone(like?: THREE.BufferGeometry): THREE.BufferGeometry {
  const g = mergeVertices(new THREE.IcosahedronGeometry(1.02, 0).deleteAttribute('uv').deleteAttribute('normal')), n = g.attributes.position!.count; let sum = 0;
  g.computeVertexNormals();
  if (!like) return g;
  const c = like.attributes.color!;
  // the same average shade as the stone it stands in for: the material reads it from the vertex colour
  for (let i = 0; i < c.count; i++) sum += c.getX(i);
  g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 3).fill(sum / c.count), 3));
  return g;
}

/** Walks from each mine's rough place toward the red rock until the slope is steep enough for a doorway. */
export function mineSpots(F: HeightField): { x: number; y: number; z: number; yaw: number }[] {
  const used: number[] = [];
  return MINES.map(([x0, z0]) => {
    const L = Math.hypot(x0 - ROCK[0], z0 - ROCK[1]), a0 = Math.atan2(z0 - ROCK[1], x0 - ROCK[0]);
    let best = { x: x0, y: 1e9, z: z0, yaw: 0 }, at = a0;
    for (let k = -8; k <= 8; k++) {
      const a = a0 + k * 0.05;
      if (used.some((u) => Math.abs(u - a) < 0.24)) continue;
      const dx = -Math.cos(a), dz = -Math.sin(a);
      for (let r = L + 14; r > 48; r -= 0.25) {
        const x = ROCK[0] - dx * r, z = ROCK[1] - dz * r, y = F.at(x, z);
        if (F.at(x + dx * 2.6, z + dz * 2.6) - y < 2.9) continue;
        if (y + Math.abs(k) * 0.15 < best.y) { best = { x, y: F.at(x - dx * 0.4, z - dz * 0.4) - 0.1, z, yaw: Math.atan2(-dx, -dz) }; at = a; }
        break;
      }
    }
    used.push(at);
    return best;
  });
}

/** A timbered shaft seen through a doorway. The depth is worked out in the shader, so no hole is needed in the hill. */
function shafts(s: Shared, at: { x: number; y: number; z: number; yaw: number }[]): THREE.InstancedMesh {
  const m = new THREE.ShaderMaterial({
    uniforms: { uTime: s.u.uTime, uHaze: s.u.uHaze },
    vertexShader: 'varying vec3 vP, vE; void main(){ vP = position; vE = (inverse(modelMatrix * instanceMatrix) * vec4(cameraPosition, 1.)).xyz; gl_Position = projectionMatrix * viewMatrix * modelMatrix * instanceMatrix * vec4(position, 1.); }',
    fragmentShader: `varying vec3 vP, vE; uniform float uTime; uniform vec2 uHaze;
      float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); } float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
      void main(){
        if (uHaze.x > .008) discard; // nothing dark shows through a dust storm
        vec3 d = normalize(vP - vE); vec3 lo = vec3(-1.62, 0., -26.), hi = vec3(1.62, 3.25, 0.);
        vec3 t = max((lo - vP) / d, (hi - vP) / d); float k = min(t.x, min(t.y, t.z)); vec3 q = vP + d * k;
        float z = -q.z; vec2 uv = t.x <= k + 1e-4 ? q.zy : t.y <= k + 1e-4 ? q.xz : q.xy;
        float g = n(uv * vec2(2.2, 3.1)) * .6 + n(uv * 9.) * .4; vec3 c = mix(vec3(.10, .050, .030), vec3(.26, .135, .080), g);
        float fr = smoothstep(.30, .22, abs(mod(z + 1.05, 2.1) - 1.05)); if (t.y > k + 1e-4 || d.y > 0.) c = mix(c, vec3(.075, .052, .036) * (.6 + .8 * n(vec2(uv.y * 1.5, uv.x * 14.))), fr);
        float day = exp(-z * .42) * .55, lamp = exp(-abs(z - 14.) * .22) * (.62 + .10 * sin(uTime * 7.) * sin(uTime * 3.1));
        gl_FragColor = vec4(c * (vec3(1., .92, .84) * day + vec3(1.5, .62, .20) * lamp * step(z, 25.9)), 1.); }`,
  });
  const o = new THREE.InstancedMesh(new THREE.PlaneGeometry(3.24, 3.25).translate(0, 1.625, -0.32), m, at.length);
  at.forEach((p, i) => o.setMatrixAt(i, compose(p.x, p.y, p.z, 0, p.yaw, 0, 1)));
  o.frustumCulled = false;
  return o;
}

function buildings(s: Shared, fort: Map<string, THREE.BufferGeometry>, vil: Map<string, THREE.BufferGeometry>, wreck: Map<string, THREE.BufferGeometry>): Extra {
  const root = new THREE.Group(), F = s.field, adobe = solidMaterial(s, 'adobe', 3.1, { dust: 0.3, bricks: 0 }), house = solidMaterial(s, 'adobe', 3.1, { dust: 0.3, bricks: 1 }), timber = solidMaterial(s, 'timber', 0.9, { tint: '#fbe6cb', dust: 0.25 }), metal = solidMaterial(s, 'metal', 3.6, { rough: 0.62, metal: 0.45, dust: 0.75 });
  const add = (g: THREE.BufferGeometry | undefined, m: THREE.Material, x: number, y: number, z: number, yaw = 0): void => {
    if (!g) return;
    const o = new THREE.Mesh(g, m);
    o.position.set(x, y, z); o.rotation.y = yaw; o.castShadow = o.receiveShadow = true; o.updateMatrix(); o.matrixAutoUpdate = false; root.add(o);
  };
  add(fort.get('fortress'), adobe, ROCK[0], s.meta.rock[2]!, ROCK[1]); add(fort.get('stakes'), timber, ROCK[0], s.meta.rock[2]!, ROCK[1]);
  for (let k = 0; k < 4; k++) for (const [name, mat] of [[`hut${k}`, house], [`hut${k}_timber`, timber]] as const) {
    const list = HUTS.filter((h) => h[0] === k), g = vil.get(name);
    if (!g || !list.length) continue;
    const m = new THREE.InstancedMesh(g, mat, list.length);
    list.forEach(([, x, z, a], i) => m.setMatrixAt(i, compose(x, Math.min(F.at(x - 2, z), F.at(x + 2, z), F.at(x, z - 2), F.at(x, z + 2)) + 0.05, z, 0, a, 0, 0.94 + hash(i, k) * 0.2)));
    m.castShadow = m.receiveShadow = true; m.computeBoundingSphere(); root.add(m);
  }
  const doors = mineSpots(F);
  for (const d of doors) add(vil.get('mine'), timber, d.x, d.y, d.z, d.yaw);
  root.add(shafts(s, doors));
  for (const [x, z] of firesOn(F)) add(vil.get('brazier'), metal, x, F.at(x, z), z);
  add(wreck.get('wreck'), metal, WRECK.at[0], F.at(...WRECK.at) - 0.6, WRECK.at[1], WRECK.yaw);
  return { object: root };
}

/** Fire bowls only stand on level ground. */
export const firesOn = (F: HeightField): XZ[] => FIRES.filter(([x, z]) => F.normal(x, z, new THREE.Vector3(), 1.5).y > 0.9);

/** Flames in the bowls and slow smoke over the town. */
function fires(s: Shared): Extra {
  const root = new THREE.Group(), F = s.field, quad = new THREE.PlaneGeometry(1, 1).translate(0, 0.5, 0);
  const vert = (grow: string): string => `varying vec2 vU; varying float vS, vA; varying vec3 vW; uniform float uTime;
    void main(){ vU = uv; vec3 c = (modelMatrix * instanceMatrix * vec4(0., 0., 0., 1.)).xyz; vS = fract(c.x * 1.37 + c.z * .73); float s = length(instanceMatrix[1].xyz); ${grow}
      vec3 d = cameraPosition - c; d.y = 0.; d = normalize(d); vec3 r = vec3(d.z, 0., -d.x); vW = c + r * position.x * w + vec3(0., 1., 0.) * position.y * hh; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.); }`;
  const noise = 'float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); } float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); } float fb(vec2 p){ return n(p) * .55 + n(p * 2.1 + 3.) * .3 + n(p * 4.4) * .15; }';
  const flame = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { uTime: s.u.uTime }, vertexShader: vert('float w = s * .75, hh = s; vA = 1.;'),
    fragmentShader: `varying vec2 vU; varying float vS; uniform float uTime; ${noise} void main(){ vec2 p = vec2((vU.x - .5) * 2., vU.y); float t = uTime * 1.7 + vS * 40.; p.x += (fb(vec2(p.x * 1.5 + vS * 9., p.y * 2.2 - t)) - .5) * p.y * 1.5; float w = .62 * pow(max(0., 1. - p.y), .7) * smoothstep(0., .16, p.y + .06); float a = smoothstep(w, w * .15, abs(p.x)) * smoothstep(1., .35, p.y + fb(vec2(p.x * 3., p.y * 3. - t * 1.6)) * .65); vec3 c = mix(vec3(1., .16, .02), vec3(1., .72, .28), smoothstep(.15, .85, a)); gl_FragColor = vec4(c * a * 9., 1.); }`,
  });
  const smoke = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uTime: s.u.uTime }, vertexShader: vert('float w = s * .55, hh = s; vA = 1.;'),
    fragmentShader: `varying vec2 vU; varying float vS; uniform float uTime; ${noise} void main(){ vec2 p = vec2((vU.x - .5) * 2., vU.y); float t = uTime * .12 + vS * 30.; p.x -= p.y * p.y * .62 - .1; p.x += (fb(vec2(p.x * 1.2, p.y * 3. - t * 1.6)) - .5) * (.25 + p.y); float w = .05 + .38 * p.y; float a = smoothstep(w, 0., abs(p.x)) * smoothstep(0., .05, p.y) * pow(max(0., 1. - p.y), 1.4) * smoothstep(.22, .75, fb(vec2(p.x * 3.4 + 4., p.y * 7. - t * 3.))); vec3 c = mix(vec3(.20, .16, .14), vec3(.95, .72, .54), .25 + .55 * smoothstep(.3, -.3, p.x)); gl_FragColor = vec4(c, a * .62); }`,
  });
  const lit = firesOn(F), f = new THREE.InstancedMesh(quad, flame, lit.length), at = lit.filter((_, i) => i % 2 === 0), k = new THREE.InstancedMesh(quad, smoke, at.length + 3);
  lit.forEach(([x, z], i) => f.setMatrixAt(i, compose(x, F.at(x, z) + 0.95, z, 0, 0, 0, 1.35 + hash(i, 5) * 0.5)));
  at.forEach(([x, z], i) => k.setMatrixAt(i, compose(x, F.at(x, z) + 1.6, z, 0, 0, 0, 22 + hash(i, 9) * 16)));
  ([[ROCK[0] - 6, ROCK[1] - 6, 14], [ROCK[0] + 14, ROCK[1] + 4, 20], [ROCK[0] - 12, ROCK[1] + 8, 9]] as const).forEach(([x, z, y], i) => k.setMatrixAt(at.length + i, compose(x, s.meta.rock[2]! + y, z, 0, 0, 0, 34 + i * 9)));
  f.frustumCulled = k.frustumCulled = false; f.renderOrder = 4; k.renderOrder = 3;
  root.add(k, f);
  return { object: root };
}

/** Dark birds circling, as recorded in data/greenland.json. A plain bird shape of our own. */
function birds(s: Shared): Extra {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, -0.55, 0.09, 0, 0, 0, 0, 0.5, 0, 0, -0.55, 0, 0, 0.5, -0.09, 0, 0, 0.07, 0, -0.2, 1.25, 0, 0.12, 0.07, 0, 0.2, 0.62, 0, -0.26, 1.25, 0, 0.12, 0.07, 0, -0.2, -0.07, 0, -0.2, -0.07, 0, 0.2, -1.25, 0, 0.12, -0.62, 0, -0.26, -0.07, 0, -0.2, -1.25, 0, 0.12], 3));
  const N = 18, centre: XZ[] = [[-20, -200], [90, 20], [250, 110]];
  const m = new THREE.ShaderMaterial({
    side: THREE.DoubleSide, uniforms: { uTime: s.u.uTime },
    vertexShader: `uniform float uTime; varying float vF; void main(){ vec4 a = instanceMatrix[0]; vec3 c = instanceMatrix[3].xyz; float sp = .10 + a.y * .06, t = uTime * sp + a.x * 6.283, r = 20. + a.z * 46.; vec3 q = position * (1.15 + a.y * .7);
      float beat = sin(uTime * (5. + a.y * 3.) + a.x * 40.) * smoothstep(-.2, .6, sin(uTime * .4 + a.z * 20.)); q.y += abs(position.x) * (beat * .75 + .16); float ca = cos(t), sa = sin(t); vec3 f = vec3(-sa, 0., ca), rt = vec3(ca, .28, sa);
      vec3 w = c + vec3(ca * r, sin(t * 2.3 + a.z * 9.) * 4., sa * r) + rt * q.x + vec3(0., 1., 0.) * q.y - f * q.z; vF = length(w - cameraPosition); gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.); }`,
    fragmentShader: 'varying float vF; void main(){ gl_FragColor = vec4(mix(vec3(.030, .024, .022), vec3(.62, .46, .38), 1. - exp(-vF * .0012)), 1.); }',
  });
  const o = new THREE.InstancedMesh(g, m, N);
  for (let i = 0; i < N; i++) {
    const c = centre[i % 3]!, x = new THREE.Matrix4();
    x.elements[0] = hash(i, 1); x.elements[1] = hash(i, 2); x.elements[2] = hash(i, 3);
    x.setPosition(c[0], Math.max(12, s.field.at(...c)) + 26 + 30 * hash(i, 4), c[1]);
    o.setMatrixAt(i, x);
  }
  o.frustumCulled = false;
  return { object: o };
}

/** Dust carried by the wind around the viewer. */
function dust(s: Shared): Extra {
  const n = s.q.tier === 'phone' ? 260 : 620, a = new Float32Array(n * 3);
  for (let i = 0; i < n * 3; i++) a[i] = hash(i, 77);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(a, 3));
  const m = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { uTime: s.u.uTime, uPx: { value: 1 } },
    vertexShader: 'uniform float uTime, uPx; varying float vA; void main(){ vec3 b = vec3(34., 13., 34.); vec3 p = position * b + vec3(uTime * 1.5, sin(uTime * .5 + position.x * 40.) * .5, uTime * -.55); vec3 w = mod(p - cameraPosition, b) - b * .5 + cameraPosition; vec4 v = viewMatrix * vec4(w, 1.); float d = -v.z; vA = smoothstep(17., 7., d) * smoothstep(.4, 2., d) * (.35 + .65 * position.y); gl_PointSize = clamp((.5 + position.z) * 26. * uPx / max(d, .5), 1., 5.); gl_Position = projectionMatrix * v; }',
    fragmentShader: 'varying float vA; void main(){ float r = length(gl_PointCoord - .5); gl_FragColor = vec4(vec3(1.5, 1.05, .74), vA * .42 * smoothstep(.5, .1, r)); }',
  });
  const p = new THREE.Points(g, m);
  p.frustumCulled = false; p.renderOrder = 5;
  return { object: p };
}

export async function loadProps(s: Shared, track: <T>(p: Promise<T>) => Promise<T>): Promise<Extra[]> {
  const u = `${s.base}assets/models/`;
  const [[r, f, v, w], wall] = await Promise.all([Promise.all(['rocks', 'fortress', 'village', 'wreck'].map((n) => track(loadModel(`${u}${n}.glb`)))), track(skullWall(s))]);
  const town = buildings(s, f!, v!, w!);
  wall.object.name = 'skulls'; town.object.name = 'buildings'; // the story leaves these out where nobody could see them
  return [rocks(s, r!), wall, town, fires(s), birds(s), dust(s)];
}
