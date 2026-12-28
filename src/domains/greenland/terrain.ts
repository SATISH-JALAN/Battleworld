import * as THREE from 'three';
import type { Quality } from '../../config';
import { breathe } from '../../engine/load';
import { FEET, worldMaterial, type WorldUniforms } from './world';

export interface TerrainMeta { half: number; n: number; farHalf: number; farN: number; /** Where the far land's points stand along each side: close together near the walkable land. */ farAxis: number[]; lo: number; hi: number; sun: number[]; rock: number[]; town: number[]; river: number[][] }

/** The one source of truth for how high the ground is. Used by drawing, walking and placing. */
export class HeightField {
  constructor(readonly h: Float32Array, readonly n: number, readonly half: number) {}
  at(x: number, z: number): number {
    const k = (this.n - 1) / (2 * this.half);
    const u = Math.min(this.n - 1.001, Math.max(0, (x + this.half) * k)), v = Math.min(this.n - 1.001, Math.max(0, (z + this.half) * k));
    const i = u | 0, j = v | 0, a = u - i, b = v - j, p = j * this.n + i, h = this.h;
    return (h[p]! * (1 - a) + h[p + 1]! * a) * (1 - b) + (h[p + this.n]! * (1 - a) + h[p + this.n + 1]! * a) * b;
  }
  normal(x: number, z: number, out: THREE.Vector3, e = 1.2): THREE.Vector3 {
    return out.set(this.at(x - e, z) - this.at(x + e, z), 2 * e, this.at(x, z - e) - this.at(x, z + e)).normalize();
  }
}

export const LAYERS = ['sand', 'rock', 'forest', 'mud', 'metal', 'adobe', 'bark'] as const;
export const layerIndex = (n: (typeof LAYERS)[number]): number => LAYERS.indexOf(n);

/** Reads close-up materials at two sizes so repeats do not show, and wraps them round steep faces. */
export const LAYER_GLSL = /* glsl */ `
precision highp sampler2DArray;
uniform sampler2DArray uCol, uNrm;
float wh(vec2 p){ p = fract(p * vec2(.1031, .1137)); p += dot(p, p.yx + 19.19); return fract((p.x + p.y) * p.x); }
float wn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(wh(i), wh(i + vec2(1, 0)), f.x), mix(wh(i + vec2(0, 1)), wh(i + vec2(1, 1)), f.x), f.y); }
void flat2(float L, vec2 uv, vec2 dx, vec2 dy, float mixer, inout vec3 c, inout vec3 n){
  vec2 u2 = mat2(.8, -.6, .6, .8) * uv * .31 + .37; vec2 ax = mat2(.8, -.6, .6, .8) * dx * .31, ay = mat2(.8, -.6, .6, .8) * dy * .31;
  c = mix(textureGrad(uCol, vec3(uv, L), dx, dy).rgb, textureGrad(uCol, vec3(u2, L), ax, ay).rgb, mixer);
  n = mix(textureGrad(uNrm, vec3(uv, L), dx, dy).xyz, textureGrad(uNrm, vec3(u2, L), ax, ay).xyz, mixer * .8);
}
// colour, detail direction in world space, height
void layerTop(float L, float s, vec3 w, vec3 wx, vec3 wy, float m, out vec3 c, out vec3 d, out float h){
  vec3 n; flat2(L, w.xz / s, wx.xz / s, wy.xz / s, m, c, n); d = vec3(n.x * 2. - 1., 0., -(n.y * 2. - 1.)); h = n.z;
}
void layerSide(float L, float s, vec3 w, vec3 wx, vec3 wy, vec3 N, out vec3 c, out vec3 d, out float h){
  vec3 b = pow(abs(N), vec3(5.)); b /= b.x + b.y + b.z; c = vec3(0.); d = vec3(0.); h = 0.;
  vec3 cc, n;
  if (b.x > .02){ cc = textureGrad(uCol, vec3(w.zy / s, L), wx.zy / s, wy.zy / s).rgb; n = textureGrad(uNrm, vec3(w.zy / s, L), wx.zy / s, wy.zy / s).xyz; c += cc * b.x; d += vec3(0., n.y * 2. - 1., n.x * 2. - 1.) * b.x; h += n.z * b.x; }
  if (b.y > .02){ cc = textureGrad(uCol, vec3(w.xz / s, L), wx.xz / s, wy.xz / s).rgb; n = textureGrad(uNrm, vec3(w.xz / s, L), wx.xz / s, wy.xz / s).xyz; c += cc * b.y; d += vec3(n.x * 2. - 1., 0., 1. - n.y * 2.) * b.y; h += n.z * b.y; }
  if (b.z > .02){ cc = textureGrad(uCol, vec3(w.xy / s, L), wx.xy / s, wy.xy / s).rgb; n = textureGrad(uNrm, vec3(w.xy / s, L), wx.xy / s, wy.xy / s).xyz; c += cc * b.z; d += vec3(n.x * 2. - 1., n.y * 2. - 1., 0.) * b.z; h += n.z * b.z; }
}
// gullies run by rain: ridges between them are sharp, and because the pattern ignores height they run straight down a steep face
float gully(vec2 p){ return (1. - abs(2. * wn(p * .017 + 3.) - 1.)) * 11. + (1. - abs(2. * wn(mat2(.8, .6, -.6, .8) * p * .043) - 1.)) * 4.6 + (1. - abs(2. * wn(mat2(.6, .8, -.8, .6) * p * .105) - 1.)) * 1.9; }
`;

const TERRAIN_FRAGMENT = /* glsl */ `
  vec2 guv = vW.xz / (2. * uHalf) + .5; vec2 ed = abs(guv - .5);
  float inside = 1. - smoothstep(.478, .498, max(ed.x, ed.y));
  vec3 N = wNormal; float dist = length(vW - cameraPosition);
  vec3 sp = texture2D(uSplat, guv).rgb * inside;
  float steep = 1. - smoothstep(.74, .90, N.y);
  sp.r = max(sp.r, steep); sp.gb *= 1. - sp.r * .85;
  float sand = max(0., 1. - sp.r - sp.g - sp.b);
  vec3 wx = dFdx(vW), wy = dFdy(vW);
  float big = wn(vW.xz * .021) * .6 + wn(vW.xz * .083) * .4, m = smoothstep(.30, .72, wn(vW.xz * .11)) * .55 + smoothstep(18., 95., dist) * .35;
  vec3 c[4]; vec3 d[4]; float h[4]; vec4 wgt = vec4(sand, sp.r, sp.g, sp.b); vec4 sc = vec4(0.);
  for (int i = 0; i < 4; i++){ c[i] = vec3(0.); d[i] = vec3(0.); h[i] = 0.; }
  if (wgt.x > .01) layerTop(0., 3.4, vW, wx, wy, m, c[0], d[0], h[0]);
  if (wgt.y > .01) {
    layerSide(1., 7.5, vW, wx, wy, N, c[1], d[1], h[1]);
    // the same stone again, four times larger and stretched along its beds, so cliffs keep their shape from far away
    vec3 c2, d2; float h2; vec3 bed = vec3(.23, .34, .23);
    layerSide(1., 7.5, vW.zyx * bed + 3.7, wx.zyx * bed, wy.zyx * bed, N.zyx, c2, d2, h2);
    float fk = mix(.45, .85, smoothstep(12., 90., dist));
    c[1] = mix(c[1], c2, fk); d[1] = d[1] * (1. - fk * .7) + d2.zyx * fk * 1.1; h[1] = mix(h[1], h2, fk);
  }
  if (wgt.z > .01) layerTop(2., 2.7, vW, wx, wy, m, c[2], d[2], h[2]);
  if (wgt.w > .01) layerTop(3., 5.2, vW, wx, wy, m, c[3], d[3], h[3]);
  // from far above, repeats would show as a woven grid: the pictures give way to their own average colour, and the broad bands below take over
  float afar = smoothstep(140., 620., dist) * .92;
  if (afar > 0.) for (int i = 0; i < 4; i++) if (wgt[i] > .01) { c[i] = mix(c[i], textureLod(uCol, vec3(.5, .5, float(i)), 12.).rgb, afar); d[i] *= 1. - afar; h[i] = mix(h[i], .5, afar); }
  // the higher grain wins where two materials meet, so stones poke through sand
  float top = 0.; for (int i = 0; i < 4; i++){ sc[i] = wgt[i] > .01 ? wgt[i] + h[i] * .38 * min(1., wgt[i] * 4.) : 0.; top = max(top, sc[i]); }
  float sum = 0.; for (int i = 0; i < 4; i++){ sc[i] = max(0., sc[i] - top + .16); sum += sc[i]; } sc /= sum;
  vec3 col = vec3(0.), dt = vec3(0.); float hh = 0.;
  for (int i = 0; i < 4; i++){ col += c[i] * sc[i]; dt += d[i] * sc[i]; hh += h[i] * sc[i]; }
  // broad colour changes: bands in the cliffs, darker hollows, paler ridges
  float band = wn(vec2(vW.y * .16 + big * 2.2, vW.y * .031)) * .6 + wn(vec2(vW.y * .55 + big * 3., 4.)) * .4;
  band = mix(band, band * .6 + .4 * wn(vec2(vW.y * 1.3 + big * 5., vW.x * .012 + vW.z * .012)), afar);
  col = mix(col, col * mix(vec3(.66, .56, .52), vec3(1.26, 1.14, 1.02), band), sc.y * .85);
  col *= mix(vec3(.80, .78, .78), vec3(1.18, 1.14, 1.08), big);
  // sun-bleached dust: less colour than the raw picture, most of all on open sand
  col = mix(vec3(dot(col, vec3(.35, .5, .15))), col, mix(.92, .74, sc.x)) * mix(vec3(1.), vec3(1.10, 1.09, 1.06), sc.x);
  // canopy colour stands in for undergrowth seen from far away
  col = mix(col, vec3(.050, .085, .026) * (.6 + .9 * big), sc.z * smoothstep(30., 130., dist) * .8);
  float wet = (1. - smoothstep(.05, 1.15, vW.y + (big - .5) * .5)) * inside;
  float under = smoothstep(.0, -5., vW.y);
  col *= mix(1., .42, wet); col = mix(col, vec3(.035, .060, .050), under * .8);
  float fade = 1. - smoothstep(45., 260., dist) * .75;
  wNormal = normalize(N + dt * vec3(mix(.72, 1.2, sc.y)) * fade);
  // land far away has few points: its gullies and ledges are drawn by light alone
  if (dist > 130.) {
    float lean = smoothstep(.985, .80, N.y) * mix(1., .55, inside) * smoothstep(130., 330., dist), g0 = gully(vW.xz), e = 2.5; vec2 gr = vec2(gully(vW.xz + vec2(e, 0.)), gully(vW.xz + vec2(0., e))) - g0;
    float by = vW.y * .15 + big * 1.6, le = wn(vec2(by, 5.)) - wn(vec2(by + .22, 5.));
    wNormal = normalize(wNormal + lean * (vec3(-gr.x, 0., -gr.y) / e * .95 + vec3(0., le * 1.5, 0.)));
    diffuseColor.rgb = col = col * mix(1., .70 + .52 * smoothstep(5., 14., g0), lean);
  }
  wAo = mix(1., mix(.70, .52, sc.y) + mix(.40, .62, sc.y) * hh, fade * .9);
  wRough = mix(mix(.97, .86, sc.y), .30, wet * .85);
  // the ground darkens right where someone stands on it
  if (dist < 45.) { float touch = 1.; for (int i = 0; i < FEET; i++) { vec4 f = uFeet[i]; if (f.w <= 0.) break; vec3 v = (vW - f.xyz) / f.w; touch *= 1. - .88 * pow(max(1. - dot(v, v), 0.), 1.4); } wAo *= touch; col *= mix(1., touch, .85); }
  diffuseColor.rgb = col;
`;

export function terrainMaterial(u: WorldUniforms, splat: THREE.Texture, col: THREE.DataArrayTexture, nrm: THREE.DataArrayTexture): THREE.MeshStandardMaterial {
  return worldMaterial({ roughness: 1, metalness: 0 }, u, {
    key: 'terrain', fragment: TERRAIN_FRAGMENT, fragmentHead: `#define FEET ${FEET}\nuniform sampler2D uSplat; uniform vec4 uFeet[FEET];\n${LAYER_GLSL}`,
    uniforms: { uSplat: { value: splat }, uCol: { value: col }, uNrm: { value: nrm } },
  });
}

const TILES = 16, QUADS = 64;
/** One square of ground: its middle, points and slopes. */
export interface Tile { x: number; z: number; pos: Float32Array; nor: Int8Array }

/** The near ground: 256 tiles, each with four levels of detail that share the same points. */
export class TerrainMesh extends THREE.Group {
  private tiles: { x: number; z: number; levels: THREE.Mesh[] }[] = [];
  /** Works out every tile's points, one row of tiles at a time so the screen keeps moving. */
  static async shape(field: HeightField): Promise<Tile[]> {
    const out: Tile[] = [], { h, n, half } = field, step = (2 * half) / (n - 1), per = QUADS + 1, count = per * per + per * 4;
    for (let tj = 0; tj < TILES; tj++) for (let ti = 0; ti < TILES; ti++) {
      const pos = new Float32Array(count * 3), nor = new Int8Array(count * 4);
      const put = (p: number, gi: number, gj: number, drop: number): void => {
        const y = h[gj * n + gi]!;
        pos[p * 3] = -half + gi * step; pos[p * 3 + 1] = y - drop; pos[p * 3 + 2] = -half + gj * step;
        const l = h[gj * n + Math.max(0, gi - 1)]!, r = h[gj * n + Math.min(n - 1, gi + 1)]!, a = h[Math.max(0, gj - 1) * n + gi]!, b = h[Math.min(n - 1, gj + 1) * n + gi]!;
        const nx = l - r, ny = 2 * step, nz = a - b, s = 127 / Math.hypot(nx, ny, nz);
        nor[p * 4] = nx * s; nor[p * 4 + 1] = ny * s; nor[p * 4 + 2] = nz * s;
      };
      const oi = ti * QUADS, oj = tj * QUADS;
      for (let j = 0; j < per; j++) for (let i = 0; i < per; i++) put(j * per + i, oi + i, oj + j, 0);
      // skirts hide the tiny gaps between levels of detail
      let p = per * per;
      for (let i = 0; i < per; i++) put(p++, oi + i, oj, 5);
      for (let i = 0; i < per; i++) put(p++, oi + i, oj + QUADS, 5);
      for (let i = 0; i < per; i++) put(p++, oi, oj + i, 5);
      for (let i = 0; i < per; i++) put(p++, oi + QUADS, oj + i, 5);
      out.push({ x: -half + (oi + QUADS / 2) * step, z: -half + (oj + QUADS / 2) * step, pos, nor });
      if (ti === TILES - 1 && tj % 4 === 3) await breathe();
    }
    return out;
  }
  constructor(readonly field: HeightField, tiles: Tile[], material: THREE.Material, private readonly q: Quality) {
    super();
    const idx = [1, 2, 4, 8].map(tileIndex);
    for (const { x, z, pos, nor } of tiles) {
      const pa = new THREE.BufferAttribute(pos, 3), na = new THREE.BufferAttribute(nor, 4, true);
      const levels = idx.map((ix) => {
        const g = new THREE.BufferGeometry();
        g.setAttribute('position', pa); g.setAttribute('normal', na); g.setIndex(ix);
        const m = new THREE.Mesh(g, material);
        m.receiveShadow = true; m.visible = false; m.matrixAutoUpdate = false;
        this.add(m);
        return m;
      });
      levels[0]!.geometry.computeBoundingSphere();
      for (const l of levels) l.geometry.boundingSphere = levels[0]!.geometry.boundingSphere;
      this.tiles.push({ x, z, levels });
    }
    this.focus(0, 0, 500);
  }
  /** Chooses detail by distance from the viewer. */
  focus(x: number, z: number, height: number): void {
    const r = (this.field.half * 2) / TILES / 2;
    for (const t of this.tiles) {
      const d = Math.hypot(Math.max(0, Math.abs(t.x - x) - r), Math.max(0, Math.abs(t.z - z) - r), height);
      const l = this.q.lod.findIndex((k) => d < k), pick = l < 0 ? 3 : l;
      t.levels.forEach((m, i) => { m.visible = i === pick; });
    }
  }
}

function tileIndex(s: number): THREE.BufferAttribute {
  const per = QUADS + 1, out: number[] = [];
  for (let j = 0; j < QUADS; j += s) for (let i = 0; i < QUADS; i += s) {
    const a = j * per + i, b = a + s, c = a + s * per, d = c + s;
    // flip the diagonal every other square so slopes do not show a grain
    if (((i / s) ^ (j / s)) & 1) out.push(a, c, b, b, c, d); else out.push(a, c, d, a, d, b);
  }
  const base = per * per;
  for (let i = 0; i < QUADS; i += s) {
    const e = i + s;
    out.push(i, e, base + e, i, base + e, base + i);
    const s0 = QUADS * per + i, s1 = QUADS * per + e, b1 = base + per;
    out.push(s0, b1 + e, s1, s0, b1 + i, b1 + e);
    const w0 = i * per, w1 = e * per, b2 = base + per * 2;
    out.push(w0, b2 + e, w1, w0, b2 + i, b2 + e);
    const e0 = i * per + QUADS, e1 = e * per + QUADS, b3 = base + per * 3;
    out.push(e0, e1, b3 + e, e0, b3 + e, b3 + i);
  }
  return new THREE.BufferAttribute(new Uint16Array(out), 1);
}

/** The land beyond the walkable area, out to four kilometres. */
export function farMesh(h: Float32Array, axis: number[], inner: number, material: THREE.Material): THREE.Mesh {
  const n = axis.length, pos = new Float32Array(n * n * 3), out: number[] = [];
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const p = j * n + i, x = axis[i]!, z = axis[j]!;
    pos[p * 3] = x; pos[p * 3 + 1] = h[p]!; pos[p * 3 + 2] = z;
  }
  for (let j = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) {
    const a = j * n + i;
    // nothing under the near land: walls hidden there would bend the light along the seam
    if (Math.max(Math.abs(axis[i]! + axis[i + 1]!), Math.abs(axis[j]! + axis[j + 1]!)) / 2 < inner) continue;
    if (h[a]! < -4 && h[a + 1]! < -4 && h[a + n]! < -4 && h[a + n + 1]! < -4) continue;
    out.push(a, a + n, a + 1, a + 1, a + n, a + n + 1);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setIndex(new THREE.BufferAttribute(new Uint32Array(out), 1));
  g.computeVertexNormals();
  const m = new THREE.Mesh(g, material);
  m.matrixAutoUpdate = false;
  m.frustumCulled = false;
  return m;
}
