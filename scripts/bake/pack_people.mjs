// Makes the laptop and phone versions of the people from scripts/human and the creatures from scripts/sculpt. node scripts/bake/pack_people.mjs [hulk gladiator ...]
// Each file holds the figure twice, in full and light for far away, sharing points and pictures.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { meshopt, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import { existsSync, readdirSync, statSync } from 'node:fs';
import sharp from 'sharp';
await MeshoptEncoder.ready; await MeshoptDecoder.ready; await MeshoptSimplifier.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const RAW = ['scripts/bake/raw/people/', 'scripts/bake/raw/cast/'], out = 'public/assets/models/cast/';
// picture sizes, picture quality, and the share of triangles kept near and far, for the skin and for everything worn on it
const PLAN = {
  laptop: { to: out, size: { skin_col: 2048, skin_nrm: 2048, skin_orm: 512, body_col: 2048, body_nrm: 2048, body_orm: 1024, kit_col: 1536, kit_nrm: 1024, kit_orm: 512 }, q: { col: 84, nrm: 86, orm: 76 }, near: [1, 1], far: [0.16, 0.22], hair: { near: null, far: { share: 0.16, wide: 2.3, rows: 2 } } },
  phone: { to: `${out}phone/`, size: { skin_col: 1024, skin_nrm: 512, skin_orm: 256, body_col: 1024, body_nrm: 512, body_orm: 256, kit_col: 768, kit_nrm: 512, kit_orm: 256 }, q: { col: 78, nrm: 80, orm: 70 }, near: [0.36, 0.50], far: [0.09, 0.16], beast: [0.52, 0.16], hair: { near: { share: 0.42, wide: 1.55, rows: 3 }, far: { share: 0.14, wide: 2.5, rows: 2 } } },
};
// Hair is made of separate strips. From afar a few wide ones look the same as many thin ones; melting them together makes a cap.
const isHair = (u, v) => (v > 0.5 && u < 0.5) || (v > 0.75 && u < 0.5);
/** Splits a mesh into its hair strips (each a list of rows, two points wide) and the other triangles. */
const strips = (T, idx) => {
  const up = new Int32Array(T.length / 2).map((_, i) => i), top = (i) => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  for (let t = 0; t < idx.length; t += 3) { const a = top(idx[t]), b = top(idx[t + 1]); up[b] = a; up[top(idx[t + 2])] = top(a); }
  const parts = new Map(), rest = [];
  for (let t = 0; t < idx.length; t += 3) {
    const i = idx[t];
    if (isHair(T[i * 2], T[i * 2 + 1])) { const k = top(i); if (!parts.has(k)) parts.set(k, new Set()); for (let j = 0; j < 3; j++) parts.get(k).add(idx[t + j]); } else rest.push(idx[t], idx[t + 1], idx[t + 2]);
  }
  const hair = [], odd = new Set();
  for (const [k, set] of parts) {
    const rows = new Map(); for (const i of set) { const v = Math.round(T[i * 2 + 1] * 1e4); if (!rows.has(v)) rows.set(v, []); rows.get(v).push(i); }
    const r = [...rows.entries()].sort((a, b) => a[0] - b[0]).map((x) => x[1].sort((a, b) => T[a * 2] - T[b * 2]));
    if (r.length > 1 && r.every((x) => x.length === 2)) hair.push(r); else odd.add(k);
  }
  if (odd.size) for (let t = 0; t < idx.length; t += 3) if (isHair(T[idx[t] * 2], T[idx[t] * 2 + 1]) && odd.has(top(idx[t]))) rest.push(idx[t], idx[t + 1], idx[t + 2]);
  return { hair, rest };
};
const names = process.argv.slice(2).length ? process.argv.slice(2) : RAW.flatMap((raw) => readdirSync(raw).filter((n) => existsSync(`${raw}${n}/${n}.glb`)));
const from = (n) => RAW.map((raw) => `${raw}${n}/${n}.glb`).find((f) => existsSync(f));
await Promise.all(names.flatMap((n) => Object.values(PLAN).map(async (p) => {
  const doc = await io.read(from(n)), root = doc.getRoot(), scene = root.listScenes()[0], tris = {};
  await doc.transform(weld());
  for (const t of root.listTextures()) {
    if (!t.getName().includes('_')) t.setName(`body_${t.getName()}`);
    const now = (await sharp(t.getImage()).metadata()).width, s = Math.min(now, p.size[t.getName()]), q = p.q[t.getName().split('_')[1]];
    if (!s || !q) throw new Error(`No size for picture "${t.getName()}" in ${n}`);
    t.setImage(await sharp(t.getImage()).resize(s, s, { kernel: 'lanczos3' }).webp({ quality: q, alphaQuality: 90, effort: 5 }).toBuffer());
  }
  for (const node of root.listNodes().filter((x) => x.getMesh())) {
    const mesh = node.getMesh(), i = mesh.getName() === 'kit' ? 1 : 0, prim = mesh.listPrimitives()[0], whole = prim.getIndices().getCount() / 3;
    // eyes, lashes and brows lie so close to the skin that moving them at all would bury them
    const cut = (x, ratio, hold) => {
      const P = x.getAttribute('POSITION'), N = x.getAttribute('NORMAL').getArray(), T = x.getAttribute('TEXCOORD_0').getArray(), n = P.getCount(), lock = new Uint8Array(n), idx = Uint32Array.from(x.getIndices().getArray());
      if (hold && i) for (let v = 0; v < n; v++) lock[v] = T[v * 2] > 0.5 && T[v * 2 + 1] > 0.5 ? 1 : 0;
      const attr = new Float32Array(n * 5); for (let v = 0; v < n; v++) { attr.set(N.subarray(v * 3, v * 3 + 3), v * 5); attr.set(T.subarray(v * 2, v * 2 + 2), v * 5 + 3); }
      const [out] = MeshoptSimplifier.simplifyWithAttributes(idx, P.getArray(), 3, attr, 5, [0.35, 0.35, 0.35, 0.6, 0.6], lock, Math.floor((idx.length * ratio) / 3) * 3, i ? 0.05 : hold ? 0.02 : 0.08);
      x.setIndices(x.getIndices().clone().setArray(out)); return out.length / 3;
    };
    /** Keeps a share of the hair strips, made wider, and returns the triangles that aren't hair. */
    const thin = (x, plan) => {
      const { hair, rest } = strips(x.getAttribute('TEXCOORD_0').getArray(), x.getIndices().getArray());
      if (!hair.length || !plan) return { hair: [], rest: null };
      const names = ['POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0'], P = x.getAttribute('POSITION'), start = P.getCount(), src = [], tri = [], mid = [];
      // an even spread over the head: every strip whose number falls on the beat
      for (let h = 0, sum = 0; h < hair.length; h++) {
        sum += plan.share; if (sum < 1) continue; sum -= 1;
        const r = hair[h], m = Math.min(plan.rows, r.length - 1), at = Array.from({ length: m + 1 }, (_, k) => r[Math.round((k / m) * (r.length - 1))]), base = start + src.length;
        at.forEach(([a, b]) => { src.push(a, b); mid.push(b, a); });
        for (let k = 0; k < m; k++) { const o = base + k * 2; tri.push(o, o + 1, o + 3, o, o + 3, o + 2); }
      }
      const N = x.getAttribute('NORMAL').getArray();
      for (const n of names) {
        const a = x.getAttribute(n), size = a.getElementSize(), was = a.getArray(), arr = new was.constructor(was.length + src.length * size); arr.set(was);
        src.forEach((i, k) => { for (let c = 0; c < size; c++) { const v = was[i * size + c]; arr[was.length + k * size + c] = n === 'POSITION' ? (v + was[mid[k] * size + c]) / 2 + ((v - was[mid[k] * size + c]) / 2) * plan.wide : v; } });
        x.setAttribute(n, a.clone().setArray(arr));
      }
      // keep every triangle facing the way its light says
      const Q = x.getAttribute('POSITION').getArray(), e = (a, b) => [0, 1, 2].map((c) => Q[b * 3 + c] - Q[a * 3 + c]);
      for (let t = 0; t < tri.length; t += 3) { const [a, b, c] = tri.slice(t, t + 3), u = e(a, b), v = e(a, c), n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], s = src[a - start] * 3; if (n[0] * N[s] + n[1] * N[s + 1] + n[2] * N[s + 2] < 0) { tri[t + 1] = c; tri[t + 2] = b; } }
      return { hair: tri, rest };
    };
    const set = (x, arr) => x.setIndices(x.getIndices().clone().setArray(Uint32Array.from(arr)));
    /** One level of detail: hair thinned, everything else simplified to a share of its own triangles. */
    const level = (x, ratio, plan, hold, ofRest) => {
      if (!i || !plan) { if (ratio < 1) cut(x, ratio, hold); return; }
      const { hair, rest } = thin(x, plan);
      if (rest) { set(x, rest); cut(x, Math.min(1, ofRest ? (ratio * ofRest) / (rest.length / 3) : ratio), hold); set(x, [...x.getIndices().getArray(), ...hair]); } else cut(x, ratio, hold);
      tris[`hair${ofRest ? '_far' : ''}`] = hair.length / 3;
    };
    const all = prim.getIndices().getArray().slice(), wholeRest = i ? strips(prim.getAttribute('TEXCOORD_0').getArray(), prim.getIndices().getArray()).rest.length / 3 : whole;
    const beast = mesh.getName() === 'body' && p.beast; // creatures are one mesh, and are met from close by
    level(prim, beast ? beast[0] : p.near[i], p.hair.near, true, 0);
    // the light version starts again from the full one, and both keep sharing one set of points
    const twinPrim = prim.clone(), light = doc.createMesh(`${mesh.getName()}_far`).addPrimitive(twinPrim), hairless = !i || !p.hair.near;
    set(twinPrim, hairless ? prim.getIndices().getArray() : all);
    level(twinPrim, i ? p.far[i] : Math.min(1, ((beast ? beast[1] : p.far[i]) * whole) / (prim.getIndices().getCount() / 3)), p.hair.far, false, wholeRest);
    for (const n of twinPrim.listSemantics()) prim.setAttribute(n, twinPrim.getAttribute(n));
    tris[mesh.getName()] = [prim.getIndices().getCount() / 3, twinPrim.getIndices().getCount() / 3];
    const twin = doc.createNode(light.getName()).setMesh(light).setSkin(node.getSkin());
    (node.getParentNode() ?? scene).addChild(twin);
  }
  await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 14 }));
  await io.write(`${p.to}${n}.glb`, doc);
  console.log(`${p.to}${n}.glb`, JSON.stringify(tris), Math.round(statSync(`${p.to}${n}.glb`).size / 1024), 'KB');
})));
