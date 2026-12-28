/** The riskiest part, alone: fall from orbit to realistic ground with no cut, and measure it. */
import * as THREE from 'three';
import { pickTier, QUALITY } from '../config';
import { WALKABLE } from '../data/content';
import { loadCast } from '../domains/greenland/cast';
import { makeFilm, TAKES } from '../domains/greenland/film';
import { loadSets } from '../domains/greenland/sets';
import { makeThors } from '../domains/greenland/thors';
import { loadPlants } from '../domains/greenland/plants';
import { loadProps } from '../domains/greenland/props';
import { PLATES } from '../domains/greenland/guide';
import { GreenlandScene } from '../domains/greenland/scene';
import { CloudVeil } from '../engine/cloud';
import { DiveClock, fallPose, type Pose } from '../engine/dive';
import { Progress } from '../engine/load';
import { Post } from '../engine/post';
import { Scaler } from '../engine/scaler';
import { Planet } from '../planet/planet';

const q = QUALITY[pickTier()], canvas = document.querySelector<HTMLCanvasElement>('#view')!, stat = document.querySelector('#stat')!;
const r = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
r.shadowMap.enabled = true; r.autoClear = false;
const progress = new Progress((s) => { stat.textContent = `Loading ${Math.round(s * 100)}%`; });
const planet = await Planet.load('./planet/', q, false, progress), veil = new CloudVeil(), post = new Post(r, q), scaler = new Scaler(q.tier === 'phone' ? 30 : 60);
const land = await GreenlandScene.load('./', q, r, progress);
const props = await loadProps(land.shared, (p) => progress.track(p)); for (const e of props) land.add(e);
const plants = await loadPlants(land.shared, r, (p) => progress.track(p)); for (const e of plants) land.add(e);
const cast = await loadCast(land.shared, r, WALKABLE.greenland!, (p) => progress.track(p)); land.add(cast.extra);
const thors = makeThors(land.shared), sets = await loadSets(land.shared, (p) => progress.track(p)); land.add(thors); land.add(sets);
const story = makeFilm(land, cast, thors, sets, plants.map((x) => x.object), props);
planet.choose(1);
const f = land.shared.field, spawn = new THREE.Vector3(-60, f.at(-60, 300), 300);
const end: Pose = { position: spawn.clone().add(new THREE.Vector3(-2.4, 2.6, 5)), look: spawn.clone().add(new THREE.Vector3(6, 2.4, -10)), fov: 55 }, pose: Pose = { position: new THREE.Vector3(), look: new THREE.Vector3(), fov: 55 };
const stalls: string[] = [];
let manual = false;
let clock: DiveClock | null = null, ready = false, last = 0, worst = 0, n = 0, sum = 0, ms = 0;
const size = (): void => {
  r.setPixelRatio(Math.min(devicePixelRatio, q.maxPixelRatio)); r.setSize(innerWidth, innerHeight, false);
  planet.resize(innerWidth / innerHeight); land.camera.aspect = innerWidth / innerHeight; land.camera.updateProjectionMatrix();
  post.setSize(r.domElement.width * scaler.scale, r.domElement.height * scaler.scale);
};
addEventListener('resize', size); size();
const draw = (): void => { land.camera.position.copy(pose.position); land.camera.lookAt(pose.look); land.camera.fov = pose.fov; land.camera.updateProjectionMatrix(); land.update(ms, manual ? new THREE.Vector3(pose.position.x, 0, pose.position.z).lerp(new THREE.Vector3(pose.look.x, 0, pose.look.z), .35) : spawn); post.render(land.scene, land.camera, null); };
document.querySelector('#go')!.addEventListener('click', () => { clock = new DiveClock(); worst = 0; ready = false; });
/** Draws one guidebook picture at twice its size, for smooth edges, and returns it as WebP. Used by scripts/dev/plates.mjs. */
const plate = (name: string, ink = 1): string => {
  const p = PLATES[name]!, [w, h] = [p.size[0] * 2, p.size[1] * 2], at = (v: number[]): THREE.Vector3 => new THREE.Vector3(v[0]!, Math.max(0, f.at(v[0]!, v[2]!)) + v[1]!, v[2]!);
  manual = true; clock = null; pose.position.copy(at(p.from)); pose.look.copy(at(p.to)); pose.fov = p.fov ?? 50;
  r.setPixelRatio(1); r.setSize(w, h, false); post.setSize(w, h); land.camera.aspect = w / h;
  post.final.uniforms.uBrush!.value = Math.max(1.2, Math.min(w, h) / 850);
  land.camera.position.copy(pose.position); land.camera.lookAt(pose.look); land.camera.fov = pose.fov; land.camera.updateProjectionMatrix();
  for (const [k, v] of Object.entries(p.stage ?? {})) cast.stage(k, v.at, v.to, v.away);
  // everyone forms around the point the picture is about; one long step settles them, then they look toward whoever holds the brush
  const focus = new THREE.Vector3().copy(pose.position).lerp(pose.look, 0.18), who = p.near ? new THREE.Vector3(p.near[0], 0, p.near[1]) : focus, sun = land.scene.children.find((o): o is THREE.DirectionalLight => o instanceof THREE.DirectionalLight)!, was = [sun.color.getHex(), sun.intensity, land.scene.environmentIntensity] as const;
  for (let i = 0; i < 3; i++) land.update(0.01, who); cast.clock((p.time ?? 4) - 11); land.update(9, who); const eye = pose.position.clone(); eye.y -= 1.6; for (let i = 0; i < 10; i++) land.update(0.2, eye); land.update(0.001, focus);
  if (p.green) { sun.color.set('#7dffb0'); land.scene.environmentIntensity *= 0.6; (post.final.uniforms.uGel!.value as THREE.Color).setRGB(0.42, 0.92, 0.50); }
  land.scene.environmentIntensity *= p.fill ?? 1;
  post.render(land.scene, land.camera, null, ink);
  sun.color.setHex(was[0]); sun.intensity = was[1]; land.scene.environmentIntensity = was[2]; (post.final.uniforms.uGel!.value as THREE.Color).setRGB(1, 1, 1); cast.reset();
  const url = r.domElement.toDataURL('image/webp', 0.96);
  size(); return url;
};
/** A close look at one character where they stand. Used by scripts/dev/people.mjs. view: number in CAST, bone, metres back, turn, height. */
const portrait = (view: [number, string, number, number, number], ink = 0, wait = 0): string => {
  const [i, bone, back, turn, up] = view, a = cast.actors[i]!, w = 900, h = 1000, at = new THREE.Vector3();
  manual = true; clock = null; r.setPixelRatio(1); r.setSize(w, h, false); post.setSize(w, h); land.camera.aspect = w / h; land.camera.fov = 32; land.camera.updateProjectionMatrix();
  const o = a.object, yaw = o.rotation.y + turn, who = o.position.clone().add(new THREE.Vector3(Math.sin(yaw) * back, 0, Math.cos(yaw) * back)), cam = land.camera;
  const place = (): void => { o.updateMatrixWorld(true); (a.rig.bone(bone) ?? o).getWorldPosition(at); if (bone === 'head') at.y += 0.045 * a.tall; cam.position.set(at.x + Math.sin(yaw) * back * 1.35, at.y + up * back, at.z + Math.cos(yaw) * back * 1.35); cam.position.y = Math.max(cam.position.y, f.at(cam.position.x, cam.position.z) + 0.3); cam.lookAt(at); cam.updateMatrixWorld(); };
  place(); for (let k = 0; k < 3; k++) land.update(0.01, who); for (let k = 0; k < 30; k++) land.update(0.1, who); for (let k = 0; k < wait * 20; k++) land.update(0.05, who); place(); land.update(0.01, who);
  post.render(land.scene, cam, null, ink);
  const url = r.domElement.toDataURL('image/webp', 0.9); size(); return url;
};
/** A few frames of something happening. `eye` and `to` are x, height above ground, z; `who` is where the visitor stands; `at` lists the seconds to photograph. */
const film = (eye: [number, number, number], to: [number, number, number], who: [number, number], at: number[], fov = 42): string[] => {
  const w = 960, h = 600, cam = land.camera, out: string[] = [], v = new THREE.Vector3(who[0], f.at(...who), who[1]);
  manual = true; clock = null; r.setPixelRatio(1); r.setSize(w, h, false); post.setSize(w, h); cam.aspect = w / h; cam.fov = fov; cam.updateProjectionMatrix();
  const place = (): void => { cam.position.set(eye[0], f.at(eye[0], eye[2]) + eye[1], eye[2]); cam.lookAt(to[0], Math.max(0, f.at(to[0], to[2])) + to[1], to[2]); cam.updateMatrixWorld(); };
  place(); for (let k = 0; k < 4; k++) land.update(0.001, new THREE.Vector3(9e3, 0, 9e3)); let t = 0;
  for (const s of at) { while (t < s) { land.update(1 / 60, v); t += 1 / 60; } place(); post.render(land.scene, cam, null, 0); out.push(r.domElement.toDataURL('image/webp', 0.9)); }
  size(); return out;
};
/** Pictures of one shot of the story: `at` is seconds into it, `secs` how long it lasts. Used by scripts/dev/story.mjs. */
const shoot = (name: string, at: number[], secs: number, w: number, h: number): { url: string; tris: number }[] => {
  const cam = land.camera, out: { url: string; tris: number }[] = [], [c, x] = name.split('/') as [string, string];
  manual = true; clock = null; r.setPixelRatio(1); r.setSize(w, h, false); post.setSize(w, h); cam.aspect = w / h;
  const aim = (t: number, dt: number): ReturnType<typeof story.frame> => { const g = story.frame(Math.min(1, t / secs), t, w / h, false, pose); cam.position.copy(pose.position); cam.lookAt(pose.look); cam.fov = pose.fov; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); land.update(dt, g.focus); return g; };
  story.cut(c, x, false); let t = 0; aim(0, 0.001);
  for (const s of at) { let g = aim(t, 0.0001); while (t < s) { t += 1 / 40; g = aim(t, 1 / 40); } post.gel(...g.gel); r.info.autoReset = false; r.info.reset(); post.render(land.scene, cam, null, g.ink); out.push({ url: r.domElement.toDataURL('image/webp', 0.9), tris: r.info.render.triangles }); r.info.autoReset = true; post.gel(1, 1, 1); }
  story.stop(); size(); return out;
};
/** Everything that stands still in the picture right now, for the offline renderer: shapes once each, and where every copy stands. */
const sentShapes = new Set<string>();
const scenery = (): { shapes: { id: string; name: string; parts: Record<string, string>; index: string }[]; things: { shape: string; look: string; kinds: number[] | null; at: string }[] } => {
  const enc = (a: Float32Array | Uint32Array): string => { const u = new Uint8Array(a.buffer, a.byteOffset, a.byteLength); let t = ''; for (let i = 0; i < u.length; i += 32768) t += String.fromCharCode(...u.subarray(i, i + 32768)); return btoa(t); };
  const shapes: ReturnType<typeof scenery>['shapes'] = [], things: ReturnType<typeof scenery>['things'] = [], M = new THREE.Matrix4();
  const seen = (o: THREE.Object3D | null): boolean => !o || (o.visible && seen(o.parent));
  land.scene.updateMatrixWorld(true);
  land.scene.traverse((o) => {
    const m = o as THREE.InstancedMesh, mat = m.material as THREE.MeshStandardMaterial;
    if (!m.isMesh || (o as unknown as THREE.SkinnedMesh).isSkinnedMesh || !mat.isMeshStandardMaterial || !seen(o) || (m.isInstancedMesh && !m.count)) return;
    const look = mat.customProgramCacheKey(), g = m.geometry; if (/^terrain|^far|^sea|^water|^sky/.test(look)) return;
    const n = m.isInstancedMesh ? m.count : 1, at = new Float32Array(n * 16);
    for (let i = 0; i < n; i++) { if (m.isInstancedMesh) { m.getMatrixAt(i, M); M.premultiply(m.matrixWorld); } else M.copy(m.matrixWorld); at.set(M.elements, i * 16); }
    if (!sentShapes.has(g.uuid)) {
      sentShapes.add(g.uuid); const parts: Record<string, string> = {};
      for (const k of ['position', 'normal', 'uv', 'color']) { const a = g.getAttribute(k) as THREE.BufferAttribute | undefined; if (!a) continue; const f = new Float32Array(a.count * a.itemSize); for (let i = 0; i < a.count; i++) for (let c = 0; c < a.itemSize; c++) f[i * a.itemSize + c] = a.getComponent(i, c); parts[`${k}${a.itemSize}`] = enc(f); }
      shapes.push({ id: g.uuid, name: m.name, parts, index: g.index ? enc(new Uint32Array(g.index.array)) : '' });
    }
    const kind = g.getAttribute('kind') as THREE.BufferAttribute | undefined;
    things.push({ shape: g.uuid, look, kinds: kind ? Array.from({ length: n }, (_, i) => kind.getX(i)) : null, at: enc(at) });
  });
  return { shapes, things };
};
/** Writes a shot down for the offline renderer: camera, bones and props for every frame. Used by scripts/film/takes.mjs. */
const record = (name: string, secs: number, fps: number, tall = false): { meta: object; data: string; set: ReturnType<typeof scenery> | null } => {
  const cam = land.camera, [c, x] = name.split('/') as [string, string], frames = Math.ceil((secs + 1.2) * fps), aspect = tall ? 9 / 16 : 16 / 9, take = TAKES[name]!, sub = 3;
  manual = true; clock = null; cam.aspect = aspect; const out: number[] = [];
  const step = (t: number, dt: number): ReturnType<typeof story.frame> => { const g = story.frame(Math.min(1, t / secs), t, aspect, false, pose); cam.position.copy(pose.position); cam.lookAt(pose.look); cam.fov = pose.fov; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); land.update(dt, g.focus); return g; };
  story.cut(c, x, false); let g = step(0, 0.0001);
  const who = cast.actors.filter((a) => a.act !== null), bones = who.map((a) => a.full[0]!.skeleton.bones), props = who.map((a) => { const u = a.object.userData as { spear?: [THREE.Object3D, unknown]; load?: THREE.Object3D }; return u.spear ? { kind: 'spear', o: u.spear[0] } : u.load ? { kind: 'load', o: u.load } : null; });
  let set: ReturnType<typeof scenery> | null = null;
  for (let f = 0; f < frames; f++) {
    if (f === frames >> 1) set = scenery();
    out.push(...cam.matrixWorld.elements, cam.fov, pose.look.distanceTo(pose.position), g.focus.x, g.focus.y, g.focus.z);
    who.forEach((a, i) => { a.object.updateMatrixWorld(true); out.push(a.object.visible ? (a.show ? a.show.value : 1) : 0); for (const q of bones[i]!) out.push(...q.matrixWorld.elements); if (props[i]) out.push(...props[i]!.o.matrixWorld.elements); });
    for (let k = 1; k <= sub; k++) g = step((f + k / sub) / fps, 1 / fps / sub);
  }
  const meta = { frames, aspect, camera: 21, who: who.map((a, i) => ({ model: a.spec.model, tint: a.spec.tint ?? null, size: a.spec.size ?? 1, act: a.act, bones: bones[i]!.map((q) => q.name), prop: props[i]?.kind ?? null, form: !!a.show })), light: take.light ?? 1, mood: take.mood ?? {}, gel: take.gel ?? [1, 1, 1], ink: take.ink ?? 0, thors: !!take.thors, arena: !!take.arena, beam: take.beam ?? null, formed: take.formed ?? null };
  story.stop(); size();
  const u = new Uint8Array(new Float32Array(out).buffer); let t = ''; for (let i = 0; i < u.length; i += 32768) t += String.fromCharCode(...u.subarray(i, i + 32768));
  return { meta, data: btoa(t), set };
};
Object.assign(globalThis, { __demo: { shoot, record, takes: Object.keys(TAKES), plate, portrait, film, cast, plates: Object.keys(PLATES), land, planet, r, get ms() { return n ? (sum / n) * 1000 : 0; }, stalls, get worst() { return worst; }, still(px: number, py: number, pz: number, lx: number, ly: number, lz: number, fov = 55) { clock = null;  manual = true; document.body.classList.add('still'); pose.position.set(px, f.at(px, pz) + py, pz); pose.look.set(lx, f.at(lx, lz) + ly, lz); pose.fov = fov; } } });
// draw the ground once while the loading text is up, so pictures and shaders are ready before anyone dives
fallPose(0, end, pose); await r.compileAsync(land.scene, land.camera); draw(); fallPose(1, end, pose); draw();
veil.set(.5, 1, 0, 1); r.setRenderTarget(null); planet.plunge = .5; planet.update(0, { width: 1, height: 1, cardOpen: false }); r.render(planet.scene, planet.camera); r.render(veil.scene, veil.camera); planet.plunge = 0;
r.getContext().readPixels(0, 0, 1, 1, 0x1908, 0x1401, new Uint8Array(4)); // waits until the graphics chip has really finished
document.querySelector<HTMLButtonElement>('#go')!.disabled = false; Object.assign(globalThis, { __ready: true });
r.setAnimationLoop((now) => {
  const real = (now - last) / 1000 || 0, dt = Math.min(0.1, real); last = now; ms = dt; n++; sum += dt;
  r.setRenderTarget(null); r.clear(); veil.update(dt);
  if (manual) draw();
  else if (!clock) { planet.plunge = 0; planet.update(dt, { width: innerWidth, height: innerHeight, cardOpen: false }); r.render(planet.scene, planet.camera); } else {
    const d = clock.step(dt, ready);
    if (d.phase !== 'done') { worst = Math.max(worst, real); if (real > 0.03) (stalls as string[]).push(`${d.phase} ${clock.t.toFixed(2)}s ${Math.round(real * 1000)}`); }
    if (d.phase === 'orbit' || (d.phase === 'cloud' && !ready)) { planet.plunge = d.plunge; planet.update(dt, { width: innerWidth, height: innerHeight, cardOpen: false }); r.render(planet.scene, planet.camera); }
    if (d.phase === 'cloud' || d.phase === 'fall' || d.phase === 'done') { fallPose(clock.fall, end, pose); draw(); ready = true; }
    veil.set(d.cover, d.speed, d.warm, innerWidth / innerHeight);
    if (veil.visible) { r.setRenderTarget(null); r.render(veil.scene, veil.camera); }
  }
  if (scaler.frame(dt)) size();
  if (n >= 30) { stat.textContent = `${Math.round(n / sum)} fps · slowest dive frame ${Math.round(worst * 1000)} ms · ${q.tier} settings · ${Math.round(scaler.scale * 100)}% sharpness`; n = 0; sum = 0; }
});
