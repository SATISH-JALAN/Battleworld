import * as THREE from 'three';
import { getImage, toTexture } from '../../engine/load';
import type { Extra, Shared } from './scene';
import { compose, hash, loadModel, solidMaterial, splatAt } from './props';
import { worldMaterial } from './world';
import { hides } from './castlist';
import { BOXES, distanceToPath, TRAIL, WRECK } from './layout';

const WIND = /* glsl */ `{ vec3 o = wM[3].xyz; float g = sin(uTime * 1.3 + o.x * .21 + o.z * .17) * .5 + sin(uTime * 2.9 + o.x * .7 + position.y * .8) * .3; transformed.xz += vec2(g, g * .6) * WINDY; }`;

interface Tree { x: number; y: number; z: number; a: number; s: number; k: number }

/** Solid tree trunks, for bumping into. Filled when the forest is planted. */
export const trunks: { x: number; z: number; r: number }[] = [];

function plant(s: Shared): Tree[] {
  const out: Tree[] = [], cell = s.q.tier === 'phone' ? 8.2 : 6.4;
  for (let j = Math.floor(-240 / cell); j < 345 / cell; j++) for (let i = Math.floor(-330 / cell); i < -10 / cell; i++) {
    const x = (i + 0.15 + 0.7 * hash(i, j, 31)) * cell, z = (j + 0.15 + 0.7 * hash(i, j, 32)) * cell, y = s.field.at(x, z), sp = splatAt(s, x, z);
    if (y < 0.9 || sp[1] < 0.42 + 0.35 * hash(i, j, 33) || sp[0] > 0.4) continue;
    if (distanceToPath(x, z, TRAIL) < 3.6 || hides(x, z) || Math.hypot(x - WRECK.at[0], z - WRECK.at[1]) < 13) continue;
    out.push({ x, y: y - 0.15, z, a: hash(i, j, 34) * 6.28, s: 0.72 + 0.5 * hash(i, j, 35), k: (hash(i, j, 36) * 3) | 0 });
  }
  trunks.length = 0;
  for (const t of out) trunks.push({ x: t.x, z: t.z, r: 0.42 * t.s });
  return out;
}

/** Pictures of each tree taken from the side, used for every tree that is far away. */
function impostors(r: THREE.WebGLRenderer, geo: Map<string, THREE.BufferGeometry>, map: THREE.Texture, size: number): { col: THREE.WebGLRenderTarget; nor: THREE.WebGLRenderTarget; box: number } {
  const box = 18.5, col = new THREE.WebGLRenderTarget(size * 3, size, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }), nor = new THREE.WebGLRenderTarget(size * 3, size, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  const cam = new THREE.OrthographicCamera(-box / 2, box / 2, box, 0, 0.1, 60);
  cam.position.set(0, 0, 30);
  const mk = (leaf: boolean, normal: boolean): THREE.ShaderMaterial => new THREE.ShaderMaterial({
    side: THREE.DoubleSide, vertexColors: true, uniforms: { map: { value: map } },
    vertexShader: 'varying vec2 vU; varying vec3 vN; varying vec3 vC; varying float vZ; void main(){ vU = uv; vN = normalize(mat3(modelMatrix) * normal); vC = color.rgb; vZ = position.z; gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(position, 1.); }',
    fragmentShader: `varying vec2 vU; varying vec3 vN; varying vec3 vC; varying float vZ; uniform sampler2D map; void main(){ vec3 c = vec3(.105, .080, .062); ${leaf ? 'vec4 t = texture2D(map, vU); if (t.a < .4) discard; c = t.rgb * clamp(pow(dot(t.rgb, vec3(.3, .6, .1)) / .105, 1.1), .34, 2.1) * mix(.30, 1.25, smoothstep(-1.5, 5.5, vZ));' : ''} gl_FragColor = ${normal ? 'vec4(vN * .5 + .5, 1.)' : `vec4(sqrt(c * mix(.35, 1., vC.r)), 1.)`}; }`,
  });
  const old = r.getRenderTarget(), clear = new THREE.Color();
  r.getClearColor(clear);
  const alpha = r.getClearAlpha();
  for (const [target, normal] of [[col, false], [nor, true]] as const) {
    const leaf = mk(true, normal), bark = mk(false, normal), sc = new THREE.Scene();
    r.setRenderTarget(target);
    r.setClearColor(normal ? 0x8080ff : 0x22330f, 0);
    r.clear();
    for (let k = 0; k < 3; k++) {
      sc.clear();
      sc.add(new THREE.Mesh(geo.get(`tree${k}_bark`)!, bark), new THREE.Mesh(geo.get(`tree${k}_leaf`)!, leaf));
      target.viewport.set(k * size, 0, size, size); target.scissor.set(k * size, 0, size, size); target.scissorTest = true;
      r.setRenderTarget(target);
      r.render(sc, cam);
    }
    leaf.dispose(); bark.dispose();
  }
  r.setClearColor(clear, alpha);
  r.setRenderTarget(old);
  return { col, nor, box };
}

export async function loadPlants(s: Shared, r: THREE.WebGLRenderer, track: <T>(p: Promise<T>) => Promise<T>): Promise<Extra[]> {
  const [geo, c] = await Promise.all([track(loadModel(`${s.base}assets/models/trees.glb`)), track(getImage(`${s.base}assets/textures/foliage_c.webp`))]);
  const map = toTexture(c, { srgb: true, flip: true });
  // glTF counts picture rows from the top
  for (let k = 0; k < 3; k++) { const uv = geo.get(`tree${k}_leaf`)!.attributes.uv as THREE.BufferAttribute; for (let i = 0; i < uv.count; i++) uv.setY(i, 1 - uv.getY(i)); uv.needsUpdate = true; }
  return [forest(s, r, geo, map), undergrowth(s, map)];
}

/** No two plants share quite the same green: some are deep, some yellowed. */
const GREENS = 'mix(vec3(.58, .72, .60), vec3(1.24, 1.02, .78), smoothstep(.1, .95, fract(vI * 5.13)))';
const LEAF_LIGHT = 'float tone = mix(.78, 1.28, fract(vI * 7.31)); diffuseColor.rgb *= tone * mix(vec3(1.14, 1.0, .74), vec3(.94, 1.0, .86), fract(vI * 3.17));';

/** Pale leaves paler, dark ones darker: in one even tone a crown looks painted. */
const LEAF_CONTRAST = 'diffuseColor.rgb *= clamp(pow(dot(diffuseColor.rgb, vec3(.3, .6, .1)) / .105, 1.1), .34, 2.1);';

/** Each leaf tilts its own way, and none may face away from the eye: that would make it mirror the sky. */
const LEAF_TILT = `{ vec3 eye = normalize(cameraPosition - vW); float lf = texture2D(map, vMapUv).g; wNormal = normalize(wNormal + .34 * vec3(sin(lf * 61.), .4 * sin(lf * 37.), cos(lf * 47.)));
  float nv = dot(wNormal, eye); wNormal = normalize(wNormal + eye * max(.42 - nv, 0.)); }`;
/** Leaf clusters are flat pictures. Seen edge-on they would smear, so they thin out instead. */
const LEAF_EDGE = `{ vec3 face = normalize(cross(dFdx(vW), dFdy(vW))); float ed = abs(dot(face, normalize(cameraPosition - vW))), lf = texture2D(map, vMapUv).g; if (ed < .20 + .34 * fract(lf * 23.7)) discard; }`;

function forest(s: Shared, r: THREE.WebGLRenderer, geo: Map<string, THREE.BufferGeometry>, map: THREE.Texture): Extra {
  const root = new THREE.Group(), all = plant(s), phone = s.q.tier === 'phone', cap = phone ? 40 : 130;
  const bark = solidMaterial(s, 'bark', 1.5, { dust: 0, bump: 1.3 });
  const leaf = worldMaterial({ map, alphaTest: 0.42, side: THREE.DoubleSide, vertexColors: true, roughness: 0.62 }, s.u, {
    key: 'leaf', through: 0.5, shine: 0.12, vertexHead: 'varying float vI;', vertex: `vI = fract(wM[3].x * .37 + wM[3].z * .71); ${WIND.replace('WINDY', '.10 * color.g')}`,
    fragmentHead: 'varying float vI;', fragment: `${LEAF_EDGE} ${LEAF_CONTRAST} ${LEAF_LIGHT} ${LEAF_TILT} wAo = vColor.r; diffuseColor.rgb *= mix(.55, 1.15, vColor.b); wRough = .58;`,
  });
  const imp = impostors(r, geo, map, phone ? 256 : 512);
  const card = new THREE.PlaneGeometry(imp.box, imp.box).translate(0, imp.box / 2, 0);
  const flat = worldMaterial({ roughness: 0.8, alphaTest: 0.35, transparent: false }, s.u, {
    key: 'impostor', through: 0.32, shine: 0.1, uniforms: { uIc: { value: imp.col.texture }, uIn: { value: imp.nor.texture } },
    vertexHead: 'varying vec3 vR, vF; varying vec2 vIU; varying float vI; attribute float kind;',
    vertex: 'vec3 dd = cameraPosition - wM[3].xyz; dd.y = 0.; vF = normalize(dd); vR = vec3(vF.z, 0., -vF.x); transformed = vR * position.x + vec3(0., position.y, 0.); vI = fract(wM[3].x * .37 + wM[3].z * .71); float fl = vI > .5 ? 1. : -1.; vIU = vec2((kind + .5 + fl * (uv.x - .5) * .996) / 3., uv.y); vR *= fl;',
    fragmentHead: 'varying vec3 vR, vF; varying vec2 vIU; varying float vI; uniform sampler2D uIc, uIn;',
    fragment: `vec4 t = texture2D(uIc, vIU, -.7); if (t.a < .38) discard; diffuseColor.rgb = pow(t.rgb / max(t.a, .4), vec3(2.)); ${LEAF_LIGHT} vec3 q = texture2D(uIn, vIU).rgb / max(t.a, .4) * 2. - 1.; wNormal = normalize(vR * q.x + vec3(0., 1., 0.) * (q.y + .15) + vF * abs(q.z)); wAo = mix(.45, 1., smoothstep(.05, .75, vIU.y)); diffuseColor.a = 1.;`,
  });
  const near = [0, 1, 2].map((k) => [`tree${k}_bark`, `tree${k}_leaf`].map((n, i) => { const m = new THREE.InstancedMesh(geo.get(n)!, i ? leaf : bark, cap); m.castShadow = !phone || i === 0; m.receiveShadow = i === 0 || !phone; m.frustumCulled = false; m.count = 0; root.add(m); return m; }));
  const far = new THREE.InstancedMesh(card, flat, all.length), kind = new THREE.InstancedBufferAttribute(new Float32Array(all.length), 1);
  card.setAttribute('kind', kind);
  far.frustumCulled = false; far.count = 0; root.add(far);
  const last = new THREE.Vector3(1e9, 0, 0);
  return {
    object: root,
    update(_dt, f) {
      if (last.distanceToSquared(f) < 9) return;
      last.copy(f);
      const n = [0, 0, 0];
      let w = 0;
      const d = all.map((t) => (t.x - f.x) ** 2 + (t.z - f.z) ** 2), R = s.q.treeNear ** 2;
      all.forEach((t, i) => {
        if (d[i]! < R && n[t.k]! < cap) { compose(t.x, t.y, t.z, 0, t.a, 0, t.s); for (const m of near[t.k]!) m.setMatrixAt(n[t.k]!, compose(t.x, t.y, t.z, 0, t.a, 0, t.s)); n[t.k]!++; } else { far.setMatrixAt(w, compose(t.x, t.y, t.z, 0, 0, 0, t.s)); kind.setX(w++, t.k); }
      });
      near.forEach((p, k) => p.forEach((m) => { m.count = n[k]!; m.instanceMatrix.needsUpdate = true; }));
      far.count = w; far.instanceMatrix.needsUpdate = true; kind.needsUpdate = true;
    },
    dispose() { imp.col.dispose(); imp.nor.dispose(); map.dispose(); },
  };
}

/** Builds a plant from flat cut-outs. Each strip: turn, lean, length, width, picture cell and bend. */
function strips(list: { turn: number; lean: number; len: number; wide: number; cell: [number, number]; bend: number; seg: number }[], /** Goes to the shader: below 0.4 it is grass, and takes the colour of the near blades. */ mark = 0.5): THREE.BufferGeometry {
  const p: number[] = [], n: number[] = [], u: number[] = [], c: number[] = [], ix: number[] = [];
  for (const { turn, lean, len, wide, cell, bend, seg } of list) {
    const b = p.length / 3, dx = Math.cos(turn), dz = Math.sin(turn);
    let a = lean, x = 0, y = 0;
    for (let i = 0; i <= seg; i++) {
      for (const e of [-1, 1]) {
        p.push(dx * x - dz * e * wide * 0.5, y, dz * x + dx * e * wide * 0.5);
        const q = new THREE.Vector3(-dx * Math.sin(a) * 0.6 + dx * 0.35, Math.abs(Math.cos(a)) * 0.6 + 0.75, -dz * Math.sin(a) * 0.6 + dz * 0.35).normalize();
        n.push(q.x, q.y, q.z); u.push(cell[0] + 0.25 + e * 0.24, cell[1] + 0.006 + (i / seg) * 0.488);
        const t = i / seg; c.push(0.30 + 0.70 * t, t * t, mark);
      }
      x += (Math.cos(a) * len) / seg; y += (Math.sin(a) * len) / seg; a -= bend / seg;
    }
    for (let i = 0; i < seg; i++) { const k = b + i * 2; ix.push(k, k + 2, k + 1, k + 1, k + 2, k + 3); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); g.setIndex(ix);
  return g;
}

/** Grass from single blades, for the few steps around the visitor. Farther off a picture of a tuft does the job. */
const BLADES = { laptop: { count: 34, near: 10.5 }, phone: { count: 14, near: 9 }, fade: 2.5, cap: 420 };
function blades(count: number): THREE.BufferGeometry {
  const p: number[] = [], n: number[] = [], c: number[] = [], ix: number[] = [], seg = 3;
  for (let k = 0; k < count; k++) {
    const h = (i: number): number => hash(k, i, 71), turn = h(1) * 6.283, dx = Math.cos(turn), dz = Math.sin(turn), out = 0.13 * Math.sqrt(h(2)), side = h(3) * 6.283, b = p.length / 3;
    const len = 0.34 + 0.52 * h(4) ** 1.3, wide = 0.010 + 0.009 * h(5), bend = 0.5 + 1.5 * h(6) * (0.5 + out * 4), old = h(7);
    let a = 1.52 - out * 3.2 * h(8), x = Math.cos(side) * out, z = Math.sin(side) * out, y = 0;
    for (let i = 0; i <= seg; i++) {
      const t = i / seg, w = wide * (1 - t ** 1.6) * (0.75 + 0.5 * Math.min(t * 3, 1)), q = [-dx * Math.sin(a), Math.cos(a) + 0.55, -dz * Math.sin(a)] as const;
      for (const e of i === seg ? [0] : [-1, 1]) { p.push(x - dz * e * w, y, z + dx * e * w); n.push(q[0] - dz * e * 0.45, q[1], q[2] + dx * e * 0.45); c.push(0.22 + 0.78 * Math.min(1, t * 1.5), t * t, old); }
      x += (dx * Math.cos(a) * len) / seg; z += (dz * Math.cos(a) * len) / seg; y += (Math.sin(a) * len) / seg; a -= bend / seg;
    }
    for (let i = 0; i < seg; i++) { const q = b + i * 2; if (i < seg - 1) ix.push(q, q + 2, q + 1, q + 1, q + 2, q + 3); else ix.push(q, q + 2, q + 1); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); g.setIndex(ix);
  return g;
}
/** Slow waves over the forest floor, 0 to 1: grass gathers in patches and leaves bare litter between them. */
function patch(x: number, z: number, size: number): number {
  const a = x / size, b = z / size, i = Math.floor(a), j = Math.floor(b), f = (v: number): number => v * v * (3 - 2 * v), u = f(a - i), v = f(b - j), h = (m: number, n: number): number => hash(i + m, j + n, 77);
  return (h(0, 0) * (1 - u) + h(1, 0) * u) * (1 - v) + (h(0, 1) * (1 - u) + h(1, 1) * u) * v;
}

/** A picture of a tuft turns into a square block when it is small. Cutting it into pointed blades that fan out keeps it grass. */
const GRASS_CUT = `if (vColor.b < .4) { float t = sqrt(vColor.g), u = .5 + ((vMapUv.x - .01) / .48 - .5) / mix(.42, 1.05, t), k = u * 17. + vI * 9., tall = (.30 + .70 * fract(sin(floor(k) * 12.99) * 437.5)) * (1. - 1.5 * (u - .5) * (u - .5));
  if (u < 0. || u > 1. || abs(fract(k) - .5) > .5 * (1. - t / tall)) discard; }`;

/** Ferns, grass and dry shrubs grown around the visitor. The same spot always grows the same plant. */
function undergrowth(s: Shared, map: THREE.Texture): Extra {
  const root = new THREE.Group(), F = s.field, D = s.q.plants;
  const mat = worldMaterial({ map, alphaTest: 0.36, side: THREE.DoubleSide, vertexColors: true, roughness: 0.7 }, s.u, {
    key: 'under', through: 0.36, shine: 0.16, vertexHead: 'varying float vI;', vertex: `vI = fract(wM[3].x * .37 + wM[3].z * .71); ${WIND.replace('WINDY', '.09 * color.g')}`,
    fragmentHead: 'varying float vI;', fragment: `${GRASS_CUT} ${LEAF_LIGHT} ${LEAF_TILT} diffuseColor.rgb *= vec3(.86, .84, .92) * ${GREENS} * mix(vec3(.85, 1.08, .80), vec3(1.), step(.4, vColor.b)); wAo = vColor.r;`,
  });
  const lawn = BLADES[s.q.tier], blade = worldMaterial({ color: '#ffffff', side: THREE.DoubleSide, vertexColors: true, roughness: 0.55 }, s.u, {
    key: 'blade', through: 0.42, shine: 0.22, vertexHead: 'varying float vI;', vertex: `vI = fract(wM[3].x * .37 + wM[3].z * .71); ${WIND.replace('WINDY', '.10 * color.g')}`,
    // darker and paler at the root, straw-coloured where a blade is old
    fragmentHead: 'varying float vI;', fragment: `float tip = clamp(vColor.r * 1.28 - .28, 0., 1.); vec3 g = mix(vec3(.085, .105, .030), vec3(.110, .190, .034), tip); g = mix(g, vec3(.260, .205, .085), smoothstep(.74, .98, vColor.b + .16 * tip)); diffuseColor.rgb = g * mix(.72, 1.25, fract(vColor.b * 7.7)) * ${GREENS};
      vec3 eye = normalize(cameraPosition - vW); wNormal = normalize(wNormal + eye * max(.38 - dot(wNormal, eye), 0.)); wAo = vColor.r;`,
  }), turf = new THREE.InstancedMesh(blades(lawn.count), blade, BLADES.cap);
  turf.receiveShadow = true; turf.frustumCulled = false; turf.count = 0; root.add(turf);
  const fern = strips(Array.from({ length: 9 }, (_, i) => ({ turn: i * 0.698 + hash(i, 1) * 0.35, lean: 1.15 - hash(i, 2) * 0.35, len: 1.15 + hash(i, 3) * 0.45, wide: 0.62, cell: [0.5, 0.5] as [number, number], bend: 1.25 + hash(i, 4) * 0.5, seg: 4 })));
  const cross = (cell: [number, number], w: number, h: number, k: number, mark?: number): THREE.BufferGeometry => strips(Array.from({ length: k }, (_, i) => ({ turn: (i * Math.PI) / k + 0.3, lean: 1.45, len: h, wide: w, cell, bend: 0.12, seg: 2 })), mark);
  const kinds = [
    { g: fern, cell: 2.1 / Math.sqrt(D), R: 34, need: (sp: number[], y: number) => sp[1]! > 0.42 && y > 0.7, p: 0.62, s: [0.65, 0.75], cap: 900 },
    { g: cross([0, 0], 0.95, 0.8, 3, 0.2), cell: 0.92 / Math.sqrt(D), R: 24, need: (sp: number[], y: number) => (sp[1]! > 0.22 && y > 0.35) || (y > 0.5 && y < 1.6), p: 0.72, s: [0.5, 0.9], cap: 2100 },
    { g: cross([0.5, 0], 1.3, 1.05, 3), cell: 5.2 / Math.sqrt(D), R: 62, need: (sp: number[], y: number) => sp[1]! < 0.35 && sp[0]! < 0.45 && y > 1.4, p: 0.30, s: [0.45, 0.85], cap: 260 },
  ].map((k) => { const m = new THREE.InstancedMesh(k.g, mat, k.cap); m.receiveShadow = true; m.frustumCulled = false; m.count = 0; root.add(m); return { ...k, m }; });
  const last = new THREE.Vector3(1e9, 0, 0);
  return {
    object: root,
    update(_dt, f) {
      if (last.distanceToSquared(f) < 5) return;
      last.copy(f);
      kinds.forEach((k, id) => {
        let n = 0, near = 0;
        const c = k.cell, r = Math.ceil(k.R / c), ci = Math.round(f.x / c), cj = Math.round(f.z / c);
        for (let j = cj - r; j <= cj + r && n < k.cap; j++) for (let i = ci - r; i <= ci + r && n < k.cap; i++) {
          if (hash(i, j, 40 + id) > k.p) continue;
          const x = (i + hash(i, j, 43 + id)) * c, z = (j + hash(i, j, 46 + id)) * c, d = Math.hypot(x - f.x, z - f.z);
          if (d > k.R) continue;
          const y = F.at(x, z);
          if (!k.need(splatAt(s, x, z), y) || distanceToPath(x, z, TRAIL) < 1.1 || BOXES.some((b) => Math.hypot(b.x - x, b.z - z) < Math.max(b.hw, b.hd) + 0.6)) continue;
          // between a story stop and whoever stands there it stays low, so they can be seen from head to foot
          let z0 = (k.s[0]! + k.s[1]! * hash(i, j, 49 + id)) * Math.min(1, (k.R - d) / 5) * (hides(x, z) ? 0.38 : 1);
          if (id === 1) {
            const g = patch(x, z, 7.5); // thin and low between the patches
            if (hash(i, j, 60) > 0.25 + 1.5 * g) continue;
            z0 *= 0.55 + 0.75 * g;
            const far = THREE.MathUtils.smoothstep(d, lawn.near - BLADES.fade, lawn.near);
            if (far < 1 && near < BLADES.cap) { const q = z0 * (1 - 0.6 * far); turf.setMatrixAt(near++, compose(x, y - 0.03, z, 0, hash(i, j, 52) * 6.28, 0, q * 1.35, q * 1.15, q * 1.35)); }
            if (far < 0.35) continue;
            z0 *= far;
          }
          k.m.setMatrixAt(n++, compose(x, y - 0.03, z, 0, hash(i, j, 52 + id) * 6.28, 0, z0));
        }
        if (id === 1) { turf.count = near; turf.instanceMatrix.needsUpdate = true; }
        k.m.count = n; k.m.instanceMatrix.needsUpdate = true;
      });
    },
  };
}
