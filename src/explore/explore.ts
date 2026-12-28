import * as THREE from 'three';
import { WALK } from '../config';
import type { Pose } from '../engine/dive';
import type { Member, World } from '../domains';
import type { Place, WalkData } from '../data/types';
import type { Sound } from '../audio/sound';
import type { Store } from '../state/save';
import { FollowCamera } from './camera';
import { nextSpot, placeAt, spotInReach, type Spot } from './discover';
import { Figure } from './figure';
import type { Input } from './input';
import { Markers } from './markers';
import { Grid, Walker } from './walk';
import type { Circle } from '../domains/greenland/layout';

export interface ExploreEvents { place(p: Place | null, first: boolean): void; spot(s: Spot | null): void }
export interface Heading { spot: Spot; metres: number; turn: number }

/** Walking around: joins input, movement, camera, markers and discovery. Knows nothing about the page. */
export class Explore {
  readonly pose: Pose = { position: new THREE.Vector3(), look: new THREE.Vector3(), fov: 55 };
  readonly walker: Walker;
  private readonly cam: FollowCamera;
  private readonly circles: Circle[] = [];
  private readonly grid: Grid;
  private readonly markers: Markers;
  private here: Place | null = null; private spot: Spot | null = null; private stride = 0; private lastYaw = 0; private tick = 0;
  private readonly focus = new THREE.Vector3();
  constructor(private readonly world: World, private readonly data: WalkData, readonly figure: Figure, private readonly input: Input, private readonly store: Store, private readonly sound: Sound, private readonly on: ExploreEvents, private readonly calm: boolean) {
    this.walker = new Walker(world.ground, world.boxes, this.circles, world.gate);
    this.cam = new FollowCamera(world.ground, world.boxes, this.circles);
    this.grid = new Grid(world.circles);
    this.markers = new Markers(world);
    world.scene.add(figure.object, this.markers.object);
    this.travel(...world.spawn.at, world.spawn.yaw);
    this.markers.update(0.5, ...world.spawn.at, this.read, true, calm);
  }
  get read(): string[] { return this.store.data.found[this.data.id]?.moments ?? []; }
  get places(): string[] { return this.store.data.found[this.data.id]?.places ?? []; }

  /** Which way to face on arriving somewhere: toward whoever is there, the nearest counting most. */
  private toward(x: number, z: number): [number, number] {
    let a = 0, b = 0, up = 0; const eye = this.world.ground.at(x, z) + 1.7;
    for (const m of this.world.cast) { const dx = m.x - x, dz = m.z - z, d = Math.hypot(dx, dz); if (d < Math.max(17, m.reach)) { const k = 1 / (d * (d + 4)); a += dx * k; b += dz * k; up = Math.max(up, Math.atan2(m.y - eye, d + WALK.cameraDistance)); } }
    return a || b ? [Math.atan2(a, b), 0.06 - Math.min(0.24, up * 0.55)] : [this.cam.yaw, 0.06];
  }
  travel(x: number, z: number, face?: number): void {
    const [yaw, tilt] = face === undefined ? this.toward(x, z) : [face, 0.06];
    this.walker.place(x, z, yaw); this.grid.near(x, z, this.circles); this.cam.reset(x, this.walker.y, z, yaw, tilt);
    this.show(0);
    for (let i = 0; i < 30; i++) this.cam.update(1 / 30, x, this.walker.y, z, 0, 1.6, this.pose);
  }
  /** The visitor and the markers stay out of the story's pictures. */
  hide(on: boolean): void { this.figure.object.visible = !on; this.markers.object.visible = !on; }
  private readonly slope = new THREE.Vector3();
  private show(dt: number): void {
    const w = this.walker, o = this.figure.object;
    o.position.set(w.x, w.y, w.z); o.rotation.y = w.yaw; const g = this.world.ground, e = 0.5;
    this.figure.lean(this.slope.set(g.at(w.x - e, w.z) - g.at(w.x + e, w.z), 2 * e, g.at(w.x, w.z - e) - g.at(w.x, w.z + e)).normalize());
    const d = Math.atan2(Math.sin(w.yaw - this.lastYaw), Math.cos(w.yaw - this.lastYaw));
    this.figure.update(dt, w.speed, w.grounded, dt > 0 ? THREE.MathUtils.clamp(d / dt / 6, -1, 1) : 0);
    this.lastYaw = w.yaw;
  }
  update(dt: number, aspect: number, moving: boolean): void {
    const w = this.walker, i = this.input.read(dt);
    if (moving) {
      this.cam.turn(i.turn, i.tilt);
      const s = Math.sin(this.cam.yaw), c = Math.cos(this.cam.yaw), n = Math.max(1, Math.ceil(dt * 60 - 0.01));
      this.grid.near(w.x, w.z, this.circles);
      for (let k = 0; k < n; k++) w.step(dt / n, { x: s * i.y - c * i.x, z: c * i.y + s * i.x, run: i.run, jump: i.jump && k === 0 });
      if (w.grounded && w.speed > 0.6) { this.stride += w.speed * dt; if (this.stride > (w.speed > 4 ? 1.25 : 0.75)) { this.stride = 0; this.sound.step(w.y < 0.05, w.speed > 4); } }
    } else { w.vx *= 0.8; w.vz *= 0.8; }
    this.show(dt);
    this.cam.update(dt, w.x, Math.max(-0.35, w.y), w.z, w.speed, aspect, this.pose);
    this.markers.update(dt, w.x, w.z, this.read, this.store.data.story, this.calm);
    if (!moving || (this.tick += dt) < 0.15) return;
    this.tick = 0;
    this.listen(0.15, w.x, w.z);
    const p = placeAt(this.data.places, w.x, w.z);
    if (p?.id !== this.here?.id) { this.here = p; const first = p ? this.store.find(this.data.id, 'places', p.id) : false; this.on.place(p, first); }
    const near = spotInReach(this.world.spots, this.read, w.x, w.z);
    if (near !== this.spot) { this.spot = near; this.on.spot(near); }
  }
  /** What can be heard from a spot: wind and water, whoever is near, and anything loud they just did. The story uses it too. */
  listen(dt: number, x: number, z: number): void {
    this.sound.update(dt, this.world.near(x, z));
    for (const m of this.world.cast) if (m.did && m.did.n !== this.heard.get(m)) { this.heard.set(m, m.did.n); const d = Math.hypot(m.x - x, m.z - z); if (d < 60) this.sound.event(m.did.what, m.growl ?? 0.6, (1 - d / 60) ** 1.2); this.hush = Math.max(this.hush, 4); }
    if ((this.hush -= dt) < 0) {
      this.hush = 5 + Math.random() * 8;
      const heard = this.world.cast.filter((m) => m.growl !== undefined).map((m) => ({ m, d: Math.hypot(m.x - x, m.z - z) })).filter((q) => q.d < 34).sort((a, b) => a.d - b.d)[0];
      if (heard) this.sound.growl(heard.m.growl!, (1 - heard.d / 34) ** 1.4);
    }
  }
  /** Where the shadows and fine detail should gather. */
  get lookAt(): THREE.Vector3 { return this.focus.set(this.walker.x, this.walker.y, this.walker.z); }
  heading(): Heading | null {
    const s = nextSpot(this.world.spots, this.read);
    if (!s) return null;
    const dx = s.x - this.walker.x, dz = s.z - this.walker.z, a = Math.atan2(dx, dz) - this.cam.yaw;
    return { spot: s, metres: Math.hypot(dx, dz), turn: -Math.atan2(Math.sin(a), Math.cos(a)) };
  }
  private hush = 3; private readonly heard = new Map<Member, number>();
  private met: Member | null = null; private readonly p = new THREE.Vector3();
  /** Whoever stands nearest in view, and where their name belongs on screen (0 to 1 across and down). */
  meet(camera: THREE.PerspectiveCamera): { who: Member; x: number; y: number } | null {
    let best: Member | null = null, far = 1e9;
    for (const m of this.world.cast) {
      const d = Math.hypot(m.x - this.walker.x, m.z - this.walker.z) - (m === this.met ? 1.2 : 0), v = this.p.set(m.x, m.y, m.z).project(camera);
      if (d < m.reach && d < far && v.z < 1 && Math.abs(v.x) < 0.9) { best = m; far = d; }
    }
    this.met = best;
    if (!best) return null;
    this.p.set(best.x, best.y + 0.25, best.z).project(camera);
    return { who: best, x: this.p.x * 0.5 + 0.5, y: 0.5 - this.p.y * 0.5 };
  }
  get facing(): number { return this.cam.yaw; }
  /** A moment has been read: remember it. */
  done(s: Spot): boolean { const first = this.store.find(this.data.id, 'moments', s.moment.id); this.spot = null; return first; }
}
