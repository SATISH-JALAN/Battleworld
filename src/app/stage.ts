import * as THREE from 'three';
import { BOOK, DIVE, LEAVE, QUALITY, type Quality } from '../config';
import { Book } from '../book/book';
import { WALKABLE, byId, rulerLine } from '../data/content';
import { KITS, type DomainKit, type Frame, type World } from '../domains';
import { CloudVeil } from '../engine/cloud';
import { DiveClock, fallPose, type Pose } from '../engine/dive';
import { breathe, disposeTree, getImage, Progress, toTexture } from '../engine/load';
import { Post } from '../engine/post';
import { Scaler } from '../engine/scaler';
import { Figure } from '../explore/figure';
import { lens } from '../explore/camera';
import { Planet } from '../planet/planet';

export interface Visit { id: string; kit: DomainKit; world: World; figure: Figure; plates: Map<string, THREE.Texture> }
const smooth = (x: number): number => { const t = Math.min(1, Math.max(0, x)); return t * t * (3 - 2 * t); };

/** Owns the graphics card: the planet, the cloud, the ground and the book, and how each is drawn. */
export class Stage {
  readonly r: THREE.WebGLRenderer;
  planet!: Planet;
  visit: Visit | null = null;
  book: Book | null = null;
  readonly veil = new CloudVeil();
  readonly q: Quality;
  private readonly post: Post;
  private readonly live: THREE.WebGLRenderTarget;
  private readonly globeScale: Scaler; private readonly landScale: Scaler;
  private clock = new DiveClock(); private fallT = 0; private leaveT = 0; private viaBook = false;
  private readonly pose: Pose = { position: new THREE.Vector3(), look: new THREE.Vector3(), fov: 55 };
  private readonly from: Pose = { position: new THREE.Vector3(), look: new THREE.Vector3(), fov: 55 };
  private mode: 'globe' | 'land' = 'globe';
  aspect = 1;

  constructor(readonly canvas: HTMLCanvasElement, tier: 'phone' | 'laptop', readonly calm: boolean) {
    this.q = QUALITY[tier];
    this.r = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    this.r.shadowMap.enabled = true; this.r.autoClear = false;
    this.post = new Post(this.r, this.q);
    this.live = new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false });
    this.globeScale = new Scaler(tier === 'phone' ? 30 : 60, 0.6); this.landScale = new Scaler(tier === 'phone' ? 30 : 60);
  }
  async open(base: string, progress: Progress): Promise<void> { this.planet = await Planet.load(`${base}planet/`, this.q, this.calm, progress); this.resize(); }

  resize(): void {
    const { r, q } = this, w = innerWidth, h = innerHeight, cap = Math.min(devicePixelRatio, q.maxPixelRatio);
    r.setPixelRatio(this.mode === 'globe' ? cap * this.globeScale.scale : cap); r.setSize(w, h, false);
    this.aspect = w / h;
    this.planet?.resize(this.aspect);
    const W = r.domElement.width, H = r.domElement.height;
    if (this.visit) { this.post.setSize(W * this.landScale.scale, H * this.landScale.scale); const c = this.visit.world.camera; c.aspect = this.aspect; c.updateProjectionMatrix(); }
    if (this.book) { this.live.setSize(W, H); this.book.layout(w, h); }
  }
  private use(m: 'globe' | 'land'): void { if (this.mode !== m) { this.mode = m; this.resize(); } }

  /** Loads a domain and draws it once out of sight, so nothing has to wait later. */
  async prepare(id: string, base: string, onShare: (s: number) => void, ready: (v: Visit) => void): Promise<void> {
    const make = KITS[id];
    if (!make) throw new Error(`${id} has no walkable version`);
    const p = new Progress((s) => onShare(s * 0.9)), kit = await p.track(make()), plates = new Map<string, THREE.Texture>();
    const names = [...new Set([kit.guide.cover, ...kit.guide.pages.flatMap((x) => x.panels.map((y) => y.plate))])].filter((n) => n !== 'live');
    const pictures = Promise.all(names.map(async (n) => { plates.set(n, toTexture(await p.track(getImage(`${base}${kit.plates}${n}.webp`)), { flip: true })); }));
    const fonts = Promise.all(['700 20px "Comic Neue"', '400 20px "Comic Neue"', '700 40px "Archivo Variable"'].map((f) => document.fonts.load(f)));
    const world = await kit.load(base, this.q, this.r, p, WALKABLE[id]!);
    const figure = await p.track(Figure.load(world.figure));
    await Promise.all([pictures, fonts]);
    this.visit = { id, kit, world, figure, plates };
    // the visitor and the markers join now, so their shaders are ready before the fall
    ready(this.visit);
    for (const t of plates.values()) { this.r.initTexture(t); await breathe(); }
    this.makeBook();
    this.resize();
    fallPose(0, this.restPose(), this.pose);
    this.aim(this.pose);
    // A shader is built for the kind of picture it draws into. Naming ours here lets the browser build them all side by side,
    // instead of one after another during the first real draw, which froze the planet for seconds on a first visit.
    // Writing the shaders takes a while too, so the planet draws a frame between one thing and the next.
    const lone = (o: THREE.Object3D): THREE.Object3D[] => (o.userData.apart ? o.children : [o]), things = [figure.object, ...world.scene.children.filter((o) => o !== figure.object && !(o as THREE.Light).isLight)].flatMap(lone);
    const built: Promise<unknown>[] = [];
    for (const one of things) { this.r.setRenderTarget(this.post.target); built.push(this.r.compileAsync(one, world.camera, world.scene)); this.r.setRenderTarget(null); await breathe(); }
    await Promise.all([...built, this.post.build(this.live), this.r.compileAsync(this.book!.scene, this.book!.camera), this.r.compileAsync(this.veil.scene, this.veil.camera)]);
    onShare(0.96);
    await new Promise((ok) => setTimeout(ok, 30));
    world.update(0.016, figure.object.position);
    // the first draw also builds shadow shaders and sends every shape to the graphics card, so it is done part by part
    // The visitor goes first: Three.js only checks which shadow shader it needs when the thing drawn before was of another kind,
    // so the visitor and the other people must not follow each other here.
    const parts = things, shown = parts.map((o) => o.visible);
    const culled: THREE.Object3D[] = [];
    world.scene.traverse((o) => { if (o.frustumCulled && (o as THREE.Mesh).castShadow) { culled.push(o); o.frustumCulled = false; } });
    for (const one of parts) {
      for (const o of parts) o.visible = o === one;
      this.post.scene(world.scene, world.camera);
      parts.forEach((o, i) => { o.visible = shown[i]!; });
      this.r.setRenderTarget(null);
      await breathe();
    }
    for (const o of culled) o.frustumCulled = true;
    this.post.render(world.scene, world.camera, this.live);
    fallPose(1, this.restPose(), this.pose); this.aim(this.pose); world.update(0.016, figure.object.position); this.post.render(world.scene, world.camera, this.live, 0.5); this.post.render(world.scene, world.camera, null);
    this.r.readRenderTargetPixels(this.live, 0, 0, 1, 1, new Uint8Array(4));
    // cloud and book are drawn to the screen, so they are warmed there too, just before the planet covers them
    this.veil.set(0.004, 1, 0, 1); this.r.setRenderTarget(null); this.r.render(this.veil.scene, this.veil.camera);
    this.book!.warm(this.r); this.r.clear(); this.r.render(this.planet.scene, this.planet.camera);
    onShare(1);
  }
  /** The visitor's first view, standing on the ground. Explore replaces it as soon as it exists. */
  rest: Pose | null = null;
  private restPose(): Pose {
    if (this.rest) return this.rest;
    const { world } = this.visit!, [x, z] = world.spawn.at, y = world.ground.at(x, z), s = Math.sin(world.spawn.yaw), c = Math.cos(world.spawn.yaw);
    return { position: new THREE.Vector3(x - s * 5, y + 2, z - c * 5), look: new THREE.Vector3(x + s * 6, y + 1.5, z + c * 6), fov: lens(this.aspect) };
  }
  private aim(p: Pose): void { const c = this.visit!.world.camera; c.position.copy(p.position); c.lookAt(p.look); c.fov = p.fov; c.updateProjectionMatrix(); }

  /** Frees everything a visit put on the graphics card. */
  drop(): void {
    this.closeBook();
    const v = this.visit;
    if (!v) return;
    disposeTree(v.figure.object); v.world.dispose();
    for (const t of v.plates.values()) t.dispose();
    this.visit = null; this.rest = null;
    this.r.renderLists.dispose();
  }

  globe(dt: number, cardOpen: boolean): void {
    this.use('globe');
    const { r, planet } = this;
    r.setRenderTarget(null); r.clear();
    planet.update(dt, { width: innerWidth, height: innerHeight, cardOpen }); r.render(planet.scene, planet.camera);
    if (planet.plunge === 0 && this.globeScale.frame(dt)) { this.resize(); r.clear(); r.render(planet.scene, planet.camera); }
  }
  /** The recap draws itself, on the same screen as the globe. */
  space(draw: (r: THREE.WebGLRenderer, aspect: number) => void): void { this.use('globe'); draw(this.r, this.aspect); }
  private cloud(cover: number, speed: number, warm: number): void {
    this.veil.set(cover, speed, warm, this.aspect);
    if (this.veil.visible) { this.r.setRenderTarget(null); this.r.render(this.veil.scene, this.veil.camera); }
  }
  private land(p: Pose, dt: number, focus: THREE.Vector3, to: THREE.WebGLRenderTarget | null, ink = 0): void {
    const w = this.visit!.world;
    this.aim(p); w.update(dt, focus);
    if (!to) { this.r.setRenderTarget(null); this.r.clear(); }
    this.post.render(w.scene, w.camera, to, ink);
  }

  startDive(): void { this.clock = new DiveClock(); this.viaBook = false; this.fallT = 0; }
  /** Falls toward the planet. Returns true once the screen is all cloud. */
  dive(dt: number): boolean {
    this.veil.update(dt);
    const d = this.clock.step(dt, false);
    this.planet.plunge = this.calm ? 0 : d.plunge;
    this.globe(dt, false); this.cloud(d.cover, this.calm ? 0.05 : d.speed, 0);
    return d.cover > 0.995;
  }
  openBook(): void { this.use('land'); this.viaBook = true; this.book!.open(); }
  private makeBook(): void {
    const v = this.visit!, d = byId(v.id)!;
    this.live.setSize(this.r.domElement.width, this.r.domElement.height);
    this.book = new Book(v.kit.guide, WALKABLE[v.id]!, d.name, `${rulerLine(d)}. Domain ${d.number} of 41.`, v.plates, this.live.texture, '#7a3a26', this.calm);
    this.book.layout(innerWidth, innerHeight);
  }
  /** Draws the book over the cloud. Its last page shows the real place, still inked. */
  reading(dt: number, focus: THREE.Vector3): ReturnType<Book['update']> {
    this.veil.update(dt);
    const b = this.book!, f = b.update(dt), r = this.r;
    if (b.page >= b.count - 2) {
      const first = this.opening?.();
      if (first) { this.post.gel(...first.frame.gel); this.land(first.pose, dt, first.frame.focus, this.live, Math.max(f.ink, first.frame.ink)); this.post.gel(1, 1, 1); } else { fallPose(0, this.restPose(), this.pose); this.land(this.pose, dt, focus, this.live, f.ink); }
    }
    r.setRenderTarget(null); r.clear(); this.cloud(1, this.calm ? 0 : 0.16, 0.25);
    r.render(b.scene, b.camera);
    return f;
  }
  /** The picture behind the book's living panel goes too: it fills the screen, and nothing else uses it. */
  closeBook(): void { this.book?.dispose(); this.book = null; this.live.dispose(); }
  /** One picture of the story. */
  film(p: Pose, f: Frame, dt: number): void {
    this.use('land'); this.post.gel(...f.gel);
    this.land(p, dt, f.focus, null, f.ink); this.post.gel(1, 1, 1);
    if (this.landScale.frame(dt)) this.resize();
  }
  /** What the book's last page shows, when it isn't the visitor's own view: the first picture of the story. */
  opening: (() => { pose: Pose; frame: Frame }) | null = null;
  /** From the cloud tops, or out of the last page, down to the visitor. Returns true on arrival. */
  fall(dt: number, focus: THREE.Vector3): boolean {
    this.veil.update(dt); this.use('land');
    this.fallT += dt;
    const all = this.calm ? 0.8 : DIVE.fall, k = Math.min(1, this.fallT / all);
    fallPose(this.calm ? 1 : k, this.restPose(), this.pose);
    this.land(this.pose, dt, focus, null);
    if (!this.viaBook || this.calm) this.cloud(1 - smooth(this.fallT / (this.calm ? 0.7 : 1.5)), this.calm ? 0 : 1.2 * (1 - k), smooth(this.fallT));
    if (this.landScale.frame(dt)) this.resize();
    return k >= 1;
  }
  walk(p: Pose, dt: number, focus: THREE.Vector3): void { this.veil.update(dt); this.land(p, dt, focus, null); if (this.landScale.frame(dt)) this.resize(); }

  startLeave(p: Pose): void { this.leaveT = 0; this.from.position.copy(p.position); this.from.look.copy(p.look); this.from.fov = p.fov; }
  /** Up through the cloud and back to orbit. Calls `gone` while the screen is white. */
  leave(dt: number, focus: THREE.Vector3, gone: () => void): boolean {
    this.veil.update(dt);
    const before = this.leaveT, up = this.calm ? 0.5 : LEAVE.rise, out = this.calm ? 0.5 : LEAVE.out;
    this.leaveT += dt;
    if (this.leaveT < up && this.visit) {
      const k = this.leaveT / up, p = this.pose, back = this.from.position.clone().sub(this.from.look).setY(0).normalize();
      p.position.copy(this.from.position).addScaledVector(back, this.calm ? 0 : 60 * k * k).setY(this.from.position.y + (this.calm ? 0 : 190 * k * k)); p.look.copy(this.from.look); p.fov = this.from.fov + 8 * k;
      this.land(p, dt, focus, null); this.cloud(smooth(k * 1.08), 1.3 * k, 0.4 * (1 - k));
      return false;
    }
    if (before < up || this.visit) { this.planet.plunge = this.calm ? 0 : 1; this.cloud(1, 1, 0); gone(); this.leaveT = up; return false; }
    const k = Math.min(1, (this.leaveT - up) / out);
    this.planet.plunge = this.calm ? 0 : 1 - smooth(k);
    this.globe(dt, false); this.cloud(1 - smooth(k * 1.7), 1.2 * (1 - k), 0);
    return k >= 1;
  }
  get arriveSeconds(): number { return BOOK.arrive; }
}
