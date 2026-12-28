import * as THREE from 'three';
import { clone } from 'three/addons/utils/SkeletonUtils.js';
import { person } from '../../data/content';
import type { WalkData } from '../../data/types';
import { breathe, getImage, toTexture } from '../../engine/load';
import { Feet } from '../../explore/feet';
import { Rig } from '../../explore/rig';
import type { Member } from '../index';
import { ACTS, LOAD, ROAR } from './acting';
import { Bursts } from './burst';
import { CAST, type Pose, type Stand } from './castlist';
import { castMaterial, type Part } from './castlook';
import { COAT, coatMaterial, hairs } from './coat';
import { heap } from './heap';
import type { Circle, XZ } from './layout';
import { loadModel, loadScene, solidMaterial } from './props';
import type { Extra, Shared } from './scene';
import { worldMaterial } from './world';

const HEIGHT: Record<Stand['model'], number> = { hulk: 2.5, gladiator: 1.88, red_king: 2.95, doc_green: 2.42, sea_giant: 4.1, dinosaur: 5.0, bull: 2.9, worm: 3.9, snapper: 2.3 };
/** Creatures you can hear, and how deep. */
const GROWL: Partial<Record<Stand['model'], number>> = { dinosaur: 1, sea_giant: 0.85, bull: 0.6, worm: 0.35, snapper: 0.1 };
const WIDE: Record<Stand['model'], number> = { hulk: 2, gladiator: 1.5, red_king: 2.4, doc_green: 2, sea_giant: 4, dinosaur: 7.5, bull: 3.6, worm: 3.4, snapper: 2.4 };
/** Story characters form out of drifting light when you reach their moment, so nobody is seen in two places at once. */
const FORM = { near: 27, far: 32, seconds: 1.5 };
/** Beyond this many metres people are drawn with far fewer triangles. For anything taller the distance grows with it. */
const LIGHT_FROM = { laptop: 17, phone: 8 };
/** Scaly hides: how often the scales repeat across the picture, and how strongly they stand out. */
const SCALY: Record<string, [number, number] | undefined> = { dinosaur: [26, 0.9], sea_giant: [44, 0.8] };
/** Those with dark skin who mostly stand in shade or against the sun get more soft light, so their faces can be read. */
const FILL: Partial<Record<Stand['model'], number>> = { doc_green: 1.7, red_king: 2.3, bull: 1.5 };
/** Animals with fur (their picture holds a map of hair length). */
const FURRY = new Set<string>(['bull']);
/** Two-legged people, whose feet follow the slope. */
const PEOPLE = new Set<Stand['model']>(['hulk', 'gladiator', 'red_king', 'doc_green']);
/** What touches the ground, and how wide the shade under it is, in metres. */
const TOUCH: Record<Stand['model'], [string, number][]> = {
  hulk: [['footL', 0.60], ['footR', 0.60]], gladiator: [['footL', 0.42], ['footR', 0.42]], red_king: [['footL', 0.68], ['footR', 0.68]], doc_green: [['footL', 0.56], ['footR', 0.56]], sea_giant: [],
  dinosaur: [['footL', 1.4], ['footR', 1.4]], bull: [['foreL', 0.6], ['foreR', 0.6], ['shinL', 0.6], ['shinR', 0.6]], worm: [['base', 1.5]], snapper: [['base', 1.7]],
};
const WALK = { speed: 1.15, rest: 5.5, stride: 0.42 };

/** Those who wait out of sight, and come up when the visitor is this near: "worms burst out of the ground at once". They go back when nobody is around. */
const RISE: Partial<Record<Stand['model'], { near: number; far: number; deep: number; seconds: number; kind: 'dirt' | 'splash' }>> = {
  worm: { near: 23, far: 55, deep: 4.6, seconds: 0.75, kind: 'dirt' }, sea_giant: { near: 44, far: 80, deep: 3.6, seconds: 1.7, kind: 'splash' },
};
/** Two bulls push, back off, charge and crash: seconds, and metres they back off. */
const CHARGE = { every: 10, back: 5.2, wait: 7.6, go: 8.5, metres: 2.1 };

/** What one figure does in one shot of the story. Whatever is left out stays as in castlist.ts. */
export interface Role {
  model: Stand['model']; /** Which one of that kind, in the order of castlist.ts. */ n?: number; at?: XZ; to?: XZ; pose?: Pose;
  /** Walks here, at `pace` metres a second, after `after` seconds. */ go?: XZ; pace?: number; after?: number;
  /** Looks at this point with head and eyes. */ eyes?: XZ;
  /** How much of them has taken shape: from, to, starting at, over how many seconds. */ form?: readonly [number, number, number, number];
  /** Feet height above the ground (or water line for swimmers): from, to, starting at, over how many seconds. */ lift?: readonly [number, number, number, number];
  /** Bursts out of the ground or water after this many seconds. */ rise?: number; /** Roars after this many seconds. */ roar?: number;
}

export interface Actor {
  /** In the story: how it moves now, and whether its step comes from a part. */ act: Pose | null; move: { pace: number; step: number } | null;
  /** For the bulls. */ run: { pace: number; step: number; off: number } | null;
  spec: Stand; object: THREE.Group; rig: Rig; /** Null for swimmers and creatures. */ feet: Feet | null; seed: number; look: number; tilt: number; tall: number;
  /** Seconds since the visitor came near; below 0 while waiting. */ met: number; /** 0 hidden below, 1 fully up. */ up: number; /** Posed for a picture, looking straight ahead. */ away: boolean; hit: number; roars: number; member: Member; home: THREE.Vector3;
  /** The full figure and the light one for far away. Creatures have only the first. */
  full: THREE.SkinnedMesh[]; light: THREE.SkinnedMesh[]; /** Layers of fur, from the skin outward. */ coat: THREE.SkinnedMesh[];
  /** How much of them has formed, 0 to 1. Null for creatures, who are always there. */ show: { value: number } | null;
  /** For those who walk up and down between two places. */ beat: { from: XZ; to: XZ; at: number; dir: 1 | -1; wait: number; pace: number; step: number; circle: Circle | null } | null;
}

export async function loadCast(s: Shared, r: THREE.WebGLRenderer, data: WalkData, track: <T>(p: Promise<T>) => Promise<T>): Promise<{ extra: Extra; members: Member[]; circles: Circle[]; stage(who: string, at: XZ, to: XZ, away?: boolean): void; reset(): void; clock(v: number): void; actors: readonly Actor[]; direct(parts: readonly Role[] | null, clock?: number): void }> {
  const names = [...new Set(CAST.map((c) => c.model))], far = s.q.tier === 'phone' ? 85 : 170, lightFrom = LIGHT_FROM[s.q.tier];
  const heaps = new Map<Member, THREE.Mesh>(), own: { dispose(): void }[] = [], root = new THREE.Group(), actors: Actor[] = [], mats = new Map<string, THREE.Material>();
  const got = new Map(await Promise.all(names.map(async (n) => [n, (await track(loadScene(`${s.base}assets/models/cast/${s.q.tier === 'phone' ? 'phone/' : ''}${n}.glb`))).scene] as const)));
  const pores = toTexture(await track(getImage(`${s.base}assets/textures/pores.webp`)), { srgb: false, repeat: true });
  const scales = toTexture(await track(getImage(`${s.base}assets/textures/scales.webp`)), { srgb: false, repeat: true });
  for (const p of [pores, scales]) { own.push(p); r.initTexture(p); }
  // the paintings go to the graphics card one at a time, so the planet keeps turning meanwhile
  const pictures = new Set<THREE.Texture>();
  for (const g of got.values()) g.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; for (const t of m ? [m.map, m.normalMap, m.roughnessMap] : []) if (t) pictures.add(t); });
  for (const t of pictures) { t.anisotropy = 6; r.initTexture(t); own.push(t); await breathe(); }
  const material = (n: string, part: Part, src: THREE.MeshStandardMaterial, tint: string | undefined, show: { value: number } | null): THREE.Material => {
    const key = `${n}/${part}/${part === 'kit' ? '' : tint ?? ''}`, had = show ? null : mats.get(key);
    if (had) return had;
    const m = castMaterial({ part, src, pores: SCALY[n] ? scales : pores, grain: SCALY[n], tint, fill: FILL[n as Stand['model']], furry: FURRY.has(n), show }, s.u);
    if (!show) mats.set(key, m);
    own.push(m);
    return m;
  };
  // a plain wooden spear with a stone point, for the people the data says carry them
  const wood = worldMaterial({ color: '#4a3320', roughness: 0.85 }, s.u, { key: 'spear' }), stone = worldMaterial({ color: '#5c5650', roughness: 0.55 }, s.u, { key: 'spear' });
  const shaft = new THREE.CylinderGeometry(0.022, 0.030, 3.1, 8), point = new THREE.ConeGeometry(0.060, 0.42, 5).scale(1, 1, 0.45).translate(0, 1.72, 0);
  // the stones they carry are the boulders lying about, brought to one size
  const stones = await track(loadModel(`${s.base}assets/models/rocks.glb`)), load = stones.get('rock1')!; load.computeBoundingBox();
  { const c = load.boundingBox!.getCenter(new THREE.Vector3()), w = load.boundingBox!.getSize(new THREE.Vector3()); load.translate(-c.x, -c.y, -c.z).scale(LOAD.size * 2 / w.x, LOAD.size * 1.5 / w.y, LOAD.size * 1.6 / w.z); load.computeVertexNormals(); }
  const rock = solidMaterial(s, 'rock', 1.3, { dust: 0.25, bump: 1.2, carried: true });
  own.push(wood, stone, shaft, point, load, rock);

  const layers = COAT.layers[s.q.tier], [furAll, furHalf] = COAT.near[s.q.tier], dots = hairs(), furs = new Map<string, THREE.Material[]>(); own.push(dots); r.initTexture(dots);
  /** Copies of the skin that carry the hairs. All animals of one kind share their materials. */
  const fur = (n: Stand['model'], m: THREE.SkinnedMesh, src: THREE.MeshStandardMaterial): THREE.SkinnedMesh[] => {
    if (!furs.has(n)) { furs.set(n, Array.from({ length: layers }, (_, i) => coatMaterial(src, dots, (i + 1) / (layers + 1), s.u, FILL[n]))); own.push(...furs.get(n)!); }
    return furs.get(n)!.map((mat, i) => { const c = new THREE.SkinnedMesh(m.geometry, mat); c.name = `coat_${i}`; c.position.copy(m.position); c.quaternion.copy(m.quaternion); c.scale.copy(m.scale); m.parent!.add(c); c.bind(m.skeleton, m.bindMatrix); c.boundingSphere = m.boundingSphere; c.receiveShadow = true; return c; });
  };

  const members: Member[] = [], circles: Circle[] = [];
  root.userData.apart = true; // each is made ready in a frame of its own
  CAST.forEach((spec, i) => {
    const o = clone(got.get(spec.model)!) as THREE.Object3D, g = new THREE.Group(), k = spec.size ?? 1;
    const show = spec.who.startsWith('character:') ? { value: 0 } : null, full: THREE.SkinnedMesh[] = [], light: THREE.SkinnedMesh[] = [], coat: THREE.SkinnedMesh[] = [], looks = new Map<Part, THREE.Material>();
    o.traverse((x) => { if ((x as THREE.SkinnedMesh).isSkinnedMesh) (x.name.endsWith('_far') ? light : full).push(x as THREE.SkinnedMesh); });
    for (const m of [...full, ...light]) {
      const part: Part = m.name.startsWith('skin') ? 'skin' : m.name.startsWith('kit') ? 'kit' : 'body';
      const src = m.material as THREE.MeshStandardMaterial;
      if (!looks.has(part)) looks.set(part, material(spec.model, part, src, spec.tint, show));
      m.material = looks.get(part)!; m.castShadow = m.receiveShadow = true;
      m.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, HEIGHT[spec.model] / 2, 0), WIDE[spec.model]);
      // skin, clothes and the light version all move with one set of bones
      if (m !== full[0] && m.skeleton.boneInverses.every((x, n) => x.equals(full[0]!.skeleton.boneInverses[n]!))) m.bind(full[0]!.skeleton, m.bindMatrix);
      if (FURRY.has(spec.model) && full.includes(m)) coat.push(...fur(spec.model, m, src));
    }
    const rig = new Rig(o), [x, z] = spec.at, y = (spec.lift !== undefined ? spec.lift : s.field.at(x, z) - 0.03);
    g.add(o); g.position.set(x, y, z); g.rotation.y = Math.atan2(spec.to[0] - x, spec.to[1] - z); g.scale.setScalar(k);
    if (spec.spear) { const b = rig.bone('handR'); const p = new THREE.Group(); const a = new THREE.Mesh(shaft, wood), c = new THREE.Mesh(point, stone); a.castShadow = true; p.add(a, c); if (b) { g.add(p); g.userData.spear = [p, b]; } }
    if (spec.pose === 'haul') { const q = new THREE.Mesh(load, rock); q.castShadow = q.receiveShadow = true; q.position.set(...LOAD.at); q.rotation.y = i; g.add(q); g.userData.load = q; }
    root.add(g);
    const circle = spec.lift === undefined ? { x, z, r: (spec.radius ?? 0.65) * k } : null;
    if (circle) circles.push(circle);
    const feet = spec.lift === undefined && PEOPLE.has(spec.model) ? new Feet(rig, o, HEIGHT[spec.model] * k) : null;
    const member: Member = { ...person(data, spec.who), x, y: y + HEIGHT[spec.model] * k, z, growl: GROWL[spec.model], reach: spec.reach ?? 7 + WIDE[spec.model] * k };
    actors.push({ act: null, move: null, spec, object: g, rig, feet, run: spec.pose === 'butt' ? { pace: 0, step: 0, off: 0 } : null, met: -1, up: RISE[spec.model] ? 0 : 1, hit: 0, away: false, roars: 0, member, home: g.position.clone(), full, light, coat, seed: i * 1.913, look: 0, tilt: 0, tall: HEIGHT[spec.model] * k, show, beat: spec.beat ? { from: spec.at, to: spec.beat, at: 0, dir: 1, wait: 1 + (i % 3), pace: 0, step: 0, circle } : null });
    members.push(member);
    if (RISE[spec.model]?.kind === 'dirt') { const h = heap(s, x, z, k, i + 3); h.visible = false; heaps.set(member, h); root.add(h); own.push(h.geometry, h.material as THREE.Material); }
  });
  let t = 0, warm = 0;
  const hand = new THREE.Vector3(), v = new THREE.Vector3(), lifted = new Set<Actor>();
  const pose = (a: Actor, dt: number, focus: THREE.Vector3): void => {
    v.copy(focus).sub(a.object.position);
    const near = Math.hypot(v.x, v.z), d = Math.atan2(v.x, v.z) - a.object.rotation.y, turn = Math.atan2(Math.sin(d), Math.cos(d));
    // people notice someone within a dozen metres, if they needn't twist right round
    const seen = !a.away && near < 13 && Math.abs(turn) < 1.7;
    a.look = THREE.MathUtils.damp(a.look, seen ? THREE.MathUtils.clamp(turn, -1, 1) : 0, 2.2, dt);
    a.tilt = THREE.MathUtils.damp(a.tilt, seen ? THREE.MathUtils.clamp(Math.atan2(a.tall * 0.93 - (v.y + 1.6), Math.max(near, 1.2)), -0.25, 0.45) : 0, 2.2, dt);
    ACTS[a.act ?? a.spec.pose](a.rig, { t, s: a.seed, look: a.look, tilt: a.tilt, pace: (a.move ?? a.beat ?? a.run)?.pace ?? 0, step: (a.move ?? a.beat ?? a.run)?.step ?? 0, armed: !!a.spec.spear, tall: a.tall, met: a.met, hit: a.hit });
    if (!lifted.has(a)) a.feet?.plant(s.field, Math.min(1, ((a.move ?? a.beat)?.pace ?? 0) / 0.6)); else a.feet?.hang();
    const w = a.object.userData as { spear?: [THREE.Group, THREE.Object3D]; load?: THREE.Mesh };
    if (w.load) w.load.position.y = LOAD.at[1] + LOAD.lift * Math.sin(t * LOAD.pace + a.seed);
    if (w.spear) { a.object.updateMatrixWorld(true); const p = (n: string, to: THREE.Vector3): THREE.Vector3 => (a.rig.bone(n) ?? w.spear![1]).getWorldPosition(to); /* the middle of the closed hand */ p('handR', hand).lerp(p('knuckR', v), 0.62).lerp(p('tipsR', v), 0.55); hand.y = s.field.at(hand.x, hand.z); a.object.worldToLocal(hand); /* its end rests on the ground, or is carried just above it */ w.spear[0].position.set(hand.x, hand.y + 1.53 + 0.10 * Math.min(1, (a.move ?? a.beat)?.pace ?? 0), hand.z); w.spear[0].rotation.set(0.03, 0, 0.02); }
  };
  /** Walks someone up and down their beat, waiting for the visitor to step out of the way. */
  const stroll = (a: Actor, dt: number, focus: THREE.Vector3): void => {
    const b = a.beat!, long = Math.hypot(b.to[0] - b.from[0], b.to[1] - b.from[1]), p = a.object.position, goal = b.dir > 0 ? b.to : b.from;
    const want = Math.atan2(goal[0] - p.x, goal[1] - p.z), off = Math.atan2(Math.sin(want - a.object.rotation.y), Math.cos(want - a.object.rotation.y));
    const gap = Math.hypot(focus.x - p.x, focus.z - p.z), ahead = gap < 2.6 && (focus.x - p.x) * Math.sin(want) + (focus.z - p.z) * Math.cos(want) > 0;
    b.wait -= dt;
    const go = b.wait <= 0 && !ahead;
    if (b.wait <= 0) a.object.rotation.y += THREE.MathUtils.clamp(off, -1.5 * dt, 1.5 * dt);
    b.pace = THREE.MathUtils.damp(b.pace, go && Math.abs(off) < 0.5 ? WALK.speed : 0, 3, dt);
    b.at = THREE.MathUtils.clamp(b.at + (b.dir * b.pace * dt) / long, 0, 1); b.step += ((b.pace * dt) / (WALK.stride * a.tall)) * Math.PI;
    if ((b.dir > 0 && b.at >= 0.999) || (b.dir < 0 && b.at <= 0.001)) { b.dir = b.dir > 0 ? -1 : 1; b.wait = WALK.rest; }
    p.x = b.from[0] + (b.to[0] - b.from[0]) * b.at; p.z = b.from[1] + (b.to[1] - b.from[1]) * b.at; p.y = s.field.at(p.x, p.z) - 0.03;
    if (b.circle) { b.circle.x = p.x; b.circle.z = p.z; }
    a.member.x = p.x; a.member.z = p.z; a.member.y = p.y + a.tall;
  };
  const bursts = new Bursts(s.q.tier === 'phone'), px = new THREE.Vector2(); root.add(bursts.object);
  const does = (a: Actor, what: NonNullable<Member['did']>['what']): void => { a.member.did = { what, n: (a.member.did?.n ?? 0) + 1 }; };
  /** Notices the visitor: hidden ones come up, hunters roar. */
  const notice = (a: Actor, dt: number, focus: THREE.Vector3): void => {
    const e = RISE[a.spec.model], far = Math.hypot(focus.x - a.home.x, focus.z - a.home.z), near = (e?.near ?? 26) * (a.spec.size && e ? Math.max(0.8, a.spec.size) : 1);
    if (a.met < 0 ? far < near : far < (e?.far ?? 48)) {
      if (a.met < 0) a.met = 0;
      const was = a.met; a.met += dt;
      // the smaller worm follows the bigger one
      const wait = a.spec.size && a.spec.size < 0.9 ? 1.4 : 0.15;
      if (e && was < wait && a.met >= wait) { const y = a.spec.lift === undefined ? s.field.at(a.home.x, a.home.z) : 0; bursts.fire(e.kind, a.home.x, y, a.home.z, a.spec.size ?? 1); does(a, e.kind); }
      if (e && a.met > wait) a.up = Math.min(1, a.up + dt / e.seconds);
      if (a.spec.pose === 'hunter' && (!a.show || a.show.value > 0.6)) { const n = Math.floor((a.met - ROAR.at) / ROAR.every) + 1; if (n > a.roars) { a.roars = n; does(a, 'roar'); } }
    } else { a.met = -1; a.roars = 0; if (e) a.up = Math.max(0, a.up - dt / 3); }
    if (e) { const k = 1 - (1 - a.up) ** 3, over = Math.sin(Math.min(1, a.up) * Math.PI) * 0.12; a.object.position.y = a.home.y - e.deep * (a.spec.size ?? 1) * (1 - k - over * k); a.object.visible &&= a.up > 0; const h = heaps.get(a.member); if (h) { h.visible = a.object.visible; h.scale.y = THREE.MathUtils.smoothstep(a.up, 0, 0.6) + 0.001; } }
  };
  /** Bulls lock horns and push, then back off and charge again. Both keep the same time, so they always meet. */
  const charge = (a: Actor, dt: number): void => {
    const q = a.run!, c = CHARGE, k = t % c.every, ease = THREE.MathUtils.smoothstep, off = c.metres * (ease(k, c.back, c.wait) - THREE.MathUtils.clamp((k - (c.wait + 0.5)) / (c.go - c.wait - 0.1), 0, 1) ** 1.8), way = a.object.rotation.y;
    const v = dt > 0 ? (q.off - off) / dt : 0, struck = q.off > 0.02 && off <= 0.02 && k > c.wait;
    q.pace = THREE.MathUtils.damp(q.pace, v, 12, dt); q.step += v * dt * 2.6; q.off = off; a.hit = struck ? 1 : a.hit * Math.exp(-5 * dt);
    const p = a.object.position; p.x = a.home.x - Math.sin(way) * off; p.z = a.home.z - Math.cos(way) * off; p.y = s.field.at(p.x, p.z) - 0.03;
    if (struck && a.spec.size === undefined) { bursts.fire('thump', p.x + Math.sin(way) * 2.6, p.y, p.z + Math.cos(way) * 2.6); does(a, 'thump'); }
  };
  /** Soft shade where the nearest people and creatures touch the ground. */
  const soles: THREE.Vector3[] = [], shade = (eye: THREE.Vector3): void => {
    let n = 0; const spots = s.u.uFeet.value, near = actors.filter((a) => a.object.visible && a.spec.lift === undefined && a.object.position.distanceTo(eye) < 40).sort((a, b) => a.object.position.distanceToSquared(eye) - b.object.position.distanceToSquared(eye));
    for (const a of near) for (const [bone, wide] of TOUCH[a.spec.model]) {
      if (n >= spots.length) break;
      const b = a.rig.bone(bone); if (!b) continue;
      const p = b.getWorldPosition(v); if (a.feet) { a.feet.soles(soles); p.copy(soles[bone.endsWith('L') ? 0 : 1]!); }
      const h = s.field.at(p.x, p.z), up = a.feet ? Math.max(0, p.y - h) : 0, w = wide * (a.spec.size ?? 1) * (a.show ? a.show.value : 1) * Math.max(0, 1 - up * 3);
      if (w > 0.02) spots[n++]!.set(p.x, h, p.z, w);
    }
    for (; n < spots.length; n++) spots[n]!.w = 0;
  };
  for (const a of actors) pose(a, 1, a.object.position);
  /** The story in charge: who is in the picture and what they do. Null while people walk about on their own. */
  let film: Map<Actor, Role> | null = null, ft = 0;
  const eyes = new THREE.Vector3(), ramp = (p: readonly [number, number, number, number]): number => THREE.MathUtils.lerp(p[0], p[1], THREE.MathUtils.smoothstep(ft, p[2], p[2] + p[3]));
  const act = (a: Actor, p: Role, dt: number, camera: THREE.PerspectiveCamera): void => {
    const o = a.object, d = o.position.distanceTo(camera.position), few = a.light.length > 0 && d > (film!.size > 3 ? 0.6 : 1) * lightFrom * Math.max(1, a.tall / 2.6), from = p.at ?? a.spec.at, m = a.move!;
    if (a.light.length) { for (const x of a.full) x.visible = !few; for (const x of a.light) x.visible = few; }
    for (let i = 0; i < a.coat.length; i++) a.coat[i]!.visible = d < furAll || (d < furHalf && i % 2 === 0);
    if (a.show) { a.show.value = p.form ? ramp(p.form) : 1; o.visible = a.show.value > 0; for (const x of [...a.full, ...a.light]) x.castShadow = a.show.value > 0.55; }
    if (p.go) {
      const long = Math.hypot(p.go[0] - from[0], p.go[1] - from[1]), want = p.pace ?? 1.25, gone = Math.min(long, Math.max(0, ft - (p.after ?? 0)) * want), on = gone < long && ft >= (p.after ?? 0);
      m.pace = ft - dt <= 0 ? (on ? want : 0) : THREE.MathUtils.damp(m.pace, on ? want : 0, 7, dt); m.step += ((m.pace * dt) / ((a.act === 'run' ? 0.62 : a.act === 'prowl' ? 0.44 : WALK.stride) * a.tall)) * Math.PI;
      o.position.x = from[0] + ((p.go[0] - from[0]) / long) * gone; o.position.z = from[1] + ((p.go[1] - from[1]) / long) * gone; o.rotation.y = Math.atan2(p.go[0] - from[0], p.go[1] - from[1]);
    }
    const ground = a.spec.lift ?? s.field.at(o.position.x, o.position.z) - 0.03;
    a.home.set(a.run ? a.home.x : o.position.x, ground, a.run ? a.home.z : o.position.z); o.position.y = p.lift ? ramp(p.lift) : ground;
    // a swimmer that goes down does so with a splash
    if (p.lift && a.spec.lift !== undefined && ft - dt < p.lift[2] && ft >= p.lift[2]) { bursts.fire('splash', o.position.x, 0, o.position.z, a.spec.size ?? 1); does(a, 'splash'); }
    if (p.rise !== undefined) notice(a, dt, ft >= p.rise ? a.home : eyes.set(1e5, 0, 0)); else if (heaps.has(a.member)) heaps.get(a.member)!.visible = true;
    if (p.roar !== undefined) { const r0 = ft - p.roar; a.met = r0 < 0 ? -1 : ROAR.at + r0; if (r0 >= 0 && a.roars === 0) { a.roars = 1; does(a, 'roar'); } }
    if (a.run) charge(a, dt);
    pose(a, dt, p.eyes ? eyes.set(p.eyes[0], o.position.y, p.eyes[1]) : eyes.set(1e5, 0, 0));
    const w = o.userData as { load?: THREE.Mesh }; if (w.load) w.load.visible = a.act === 'haul';
  };
  const put = (a: Actor, at: XZ, to: XZ): void => { a.object.position.x = at[0]; a.object.position.z = at[1]; if (a.spec.lift === undefined) a.object.position.y = s.field.at(at[0], at[1]) - 0.03; a.object.rotation.y = Math.atan2(to[0] - at[0], to[1] - at[1]); a.home.set(at[0], a.spec.lift ?? s.field.at(at[0], at[1]) - 0.03, at[1]); heaps.get(a.member)?.position.copy(a.home); };
  return {
    members, circles, actors,
    /** Sets everyone's clock, so a posed picture catches the same instant every time. */
    clock(v) { t = v; },
    /** Moves the first figure of that name, to pose a picture for the guidebook. */
    stage(who, at, to, away = false) { const a = actors.find((x) => x.spec.who === who); if (a) { put(a, at, to); a.away = away; } },
    /** Hands everyone over to the story, shot by shot, or lets them go back to their places. `at` sets the clock their habits run on. */
    direct(parts, at) {
      lifted.clear(); ft = 0; if (at !== undefined) t = at;
      for (const a of actors) { put(a, a.spec.at, a.spec.to); a.act = null; a.move = null; a.away = false; a.met = -1; a.roars = 0; a.look = a.tilt = a.hit = 0; a.up = RISE[a.spec.model] ? 0 : 1; a.object.visible = false; if (a.show) a.show.value = 0; const h = heaps.get(a.member), w = a.object.userData as { load?: THREE.Mesh }; if (h) h.visible = false; if (w.load) w.load.visible = true; }
      film = parts && new Map(parts.map((p) => {
        const a = actors.filter((x) => x.spec.model === p.model)[p.n ?? 0];
        if (!a) throw new Error(`The story asks for ${p.model} ${p.n ?? 0}, who is not in castlist.ts`);
        if (p.at || p.to) put(a, p.at ?? a.spec.at, p.to ?? a.spec.to);
        a.act = p.pose ?? a.spec.pose; a.move = { pace: 0, step: a.seed * 2 }; a.object.visible = true; if (p.rise === undefined) { a.up = 1; a.met = 9; } if (p.lift) lifted.add(a);
        // heads are already turned when the picture opens
        if (p.eyes) pose(a, 9, eyes.set(p.eyes[0], a.object.position.y, p.eyes[1]));
        return [a, p] as const;
      }));
    },
    reset() { for (const a of actors) { put(a, a.spec.at, a.spec.to); a.away = false; } },
    extra: {
      object: root,
      update(dt, focus, camera) {
        t += dt;
        // the first two pictures are drawn out of sight: everyone joins them, so nothing has to load when you meet
        if (warm < 3) {
          const all = ++warm < 3;
          for (const a of actors) { for (const m of [...a.full, ...a.light, ...a.coat]) { m.frustumCulled = !all; if (all) { m.visible = true; if (!a.coat.includes(m)) m.castShadow = true; } } const h = heaps.get(a.member); if (h) h.visible = all; if (all) a.object.visible = true; if (a.show) a.show.value = all ? 0.5 : 0; }
          if (all) return;
        }
        if (film) {
          for (const [a, p] of film) { a.object.visible = true; act(a, p, dt, camera); }
          ft += dt; shade(camera.position); bursts.update(dt, r.getDrawingBufferSize(px).y * 0.5 * camera.projectionMatrix.elements[5]!);
          return;
        }
        for (const a of actors) {
          const d = a.object.position.distanceTo(camera.position);
          a.object.visible = d < far;
          if (a.light.length) { const few = d > lightFrom * Math.max(1, a.tall / 2.6) * (a.light[0]!.visible ? 0.92 : 1); for (const m of a.full) m.visible = !few; for (const m of a.light) m.visible = few; }
          for (let i = 0; i < a.coat.length; i++) a.coat[i]!.visible = a.full[0]!.visible && (d < furAll || (d < furHalf && i % 2 === 0)); // it only fits the full body
          if (a.show) {
            const from = (b: Actor): number => Math.hypot(b.object.position.x - focus.x, b.object.position.z - focus.z), m = from(a);
            const here = m < (a.show.value > 0 ? FORM.far : FORM.near) && !actors.some((b) => b !== a && b.spec.who === a.spec.who && from(b) < m);
            a.show.value = THREE.MathUtils.clamp(a.show.value + (here ? dt : -dt) / FORM.seconds, 0, 1);
            a.object.visible &&= a.show.value > 0; for (const m of [...a.full, ...a.light]) m.castShadow = a.show.value > 0.55;
          }
          if (a.beat && d < 90) stroll(a, dt, focus);
          notice(a, dt, focus);
          if (a.run && d < 70) charge(a, dt);
          if (d < 60) pose(a, dt, focus);
        }
        shade(camera.position);
        bursts.update(dt, r.getDrawingBufferSize(px).y * 0.5 * camera.projectionMatrix.elements[5]!);
      },
      dispose() { bursts.dispose(); for (const o of own) o.dispose(); },
    },
  };
}
