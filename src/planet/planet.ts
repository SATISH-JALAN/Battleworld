import * as THREE from 'three';
import { PLANET, type Quality } from '../config';
import { getImage, type Progress } from '../engine/load';
import { AIR_FRAGMENT, AIR_VERTEX, COMMON, GLOBE_FRAGMENT, GLOBE_VERTEX } from './shaders';
import { directionOf, ID_H, ID_W, idAt, nearestTurn } from './sphere';

/** Random values on a 64-step lattice, equal to the original shader's h13. */
function lattice(): THREE.Data3DTexture {
  const n = 64, d = new Uint8Array(n * n * n), fr = (x: number): number => x - Math.floor(x);
  for (let z = 0; z < n; z++) for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    let a = fr((x - 32) * 0.1031), b = fr((y - 32) * 0.1031), c = fr((z - 32) * 0.1031);
    const k = a * (c + 31.32) + b * (b + 31.32) + c * (a + 31.32);
    a += k; b += k; c += k;
    d[(z * n + y) * n + x] = fr((a + b) * c) * 255;
  }
  const t = new THREE.Data3DTexture(d, n, n, n);
  t.format = THREE.RedFormat; t.unpackAlignment = 1;
  t.minFilter = t.magFilter = THREE.LinearFilter;
  t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping;
  t.needsUpdate = true;
  return t;
}

export interface PlanetView { width: number; height: number; cardOpen: boolean }

/** The globe in orbit: turning, picking, flying to a domain and starting the fall. */
export class Planet {
  readonly scene = new THREE.Scene();
  readonly camera = new THREE.PerspectiveCamera(32, 1, 0.02, 60);
  private readonly globe = new THREE.Group();
  private readonly ids: Uint8Array;
  private readonly mid = new Map<number, THREE.Vector3>();
  private readonly U: Record<string, THREE.IUniform>;
  private readonly textures: THREE.Texture[] = [];
  private dist = PLANET.homeDistance; private want = PLANET.homeDistance;
  private yaw = 0.5; private pitch = 0.22; private vy = 0; private vp = 0;
  private fly: { y: number; p: number } | null = null;
  private idle = 0; private nextPulse = 14; private hotTarget = 0;
  private aspect = 1;
  intro: number;
  selected: number | null = null;
  /** 0 in orbit, 1 at the cloud tops. Set by the dive. */
  plunge = 0;
  held = false;

  static async load(base: string, q: Quality, calm: boolean, progress: Progress): Promise<Planet> {
    const names = ['color', 'relief', 'masks', 'lights'].map((n) => `${base}textures/${n}_${q.planet}.jpg`);
    const im = await Promise.all([...names, `${base}textures/ids.png`].map((u) => progress.track(getImage(u))));
    return new Planet(im, q, calm);
  }

  private constructor(im: HTMLImageElement[], q: Quality, private readonly calm: boolean) {
    this.intro = calm ? 1 : 0;
    const c = document.createElement('canvas');
    c.width = ID_W; c.height = ID_H;
    const g = c.getContext('2d', { willReadFrequently: true })!;
    g.drawImage(im[4]!, 0, 0);
    const px = g.getImageData(0, 0, ID_W, ID_H).data;
    this.ids = new Uint8Array(ID_W * ID_H);
    for (let i = 0; i < this.ids.length; i++) this.ids[i] = px[i * 4]!;
    this.findCentres();
    const tex = (i: HTMLImageElement, srgb = false): THREE.Texture => {
      const t = new THREE.Texture(i);
      t.wrapS = THREE.RepeatWrapping; t.anisotropy = q.tier === 'phone' ? 4 : 8;
      if (srgb) t.colorSpace = THREE.SRGBColorSpace;
      t.needsUpdate = true;
      this.textures.push(t);
      return t;
    };
    const id = tex(im[4]!);
    id.magFilter = id.minFilter = THREE.NearestFilter; id.generateMipmaps = false;
    const rnd = lattice();
    this.textures.push(rnd);
    this.U = {
      tC: { value: tex(im[0]!, true) }, tN: { value: tex(im[1]!) }, tM: { value: tex(im[2]!) }, tL: { value: tex(im[3]!, true) }, tI: { value: id }, tR: { value: rnd },
      sun: { value: new THREE.Vector3() }, time: { value: 0 }, hot: { value: -1 }, pick: { value: -1 }, hotA: { value: 0 }, pulse: { value: -1 }, pulseAt: { value: new THREE.Vector3(1, 0, 0) },
    };
    const seg = q.tier === 'phone' ? [256, 128] : [512, 256];
    this.globe.add(new THREE.Mesh(new THREE.SphereGeometry(1, seg[0], seg[1]), new THREE.ShaderMaterial({ uniforms: this.U, vertexShader: GLOBE_VERTEX, fragmentShader: COMMON + GLOBE_FRAGMENT })));
    this.scene.add(this.globe);
    this.scene.add(new THREE.Mesh(new THREE.SphereGeometry(1.16, 96, 64), new THREE.ShaderMaterial({ uniforms: this.U, side: THREE.BackSide, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexShader: AIR_VERTEX, fragmentShader: COMMON + AIR_FRAGMENT })));
    this.scene.add(stars());
  }

  /** The true middle of each finished slab. They are warped away from their seed points. */
  private findCentres(): void {
    const sum = new Map<number, THREE.Vector3>(), all: [number, THREE.Vector3][] = [];
    for (let j = 2; j < ID_H; j += 6) {
      const la = 90 - (180 * (j + 0.5)) / ID_H, w = Math.cos((la * Math.PI) / 180);
      for (let i = 0; i < ID_W; i += 6) {
        const n = this.ids[j * ID_W + i]!;
        if (!n) continue;
        const d = directionOf(la, (360 * (i + 0.5)) / ID_W - 180);
        all.push([n, d]);
        if (!sum.has(n)) sum.set(n, new THREE.Vector3());
        sum.get(n)!.addScaledVector(d, w);
      }
    }
    const best = new Map<number, number>();
    for (const s of sum.values()) s.normalize();
    for (const [n, d] of all) {
      const k = d.distanceToSquared(sum.get(n)!);
      if (k < (best.get(n) ?? 9)) { best.set(n, k); this.mid.set(n, d); }
    }
    this.mid.set(41, directionOf(-54, 0));
    this.mid.set(1, directionOf(64, -70));
  }

  home(): number { return Math.max(PLANET.homeDistance, 1.12 / (Math.tan((16 * Math.PI) / 180) * this.aspect)); }
  resize(aspect: number): void {
    this.aspect = aspect; this.camera.aspect = aspect; this.camera.updateProjectionMatrix();
    if (this.selected === null) this.want = this.home();
  }
  pick(nx: number, ny: number): number | null {
    const ray = new THREE.Raycaster();
    ray.setFromCamera(new THREE.Vector2(nx, ny), this.camera);
    const p = ray.ray.intersectSphere(new THREE.Sphere(new THREE.Vector3(), 1.002), new THREE.Vector3());
    if (!p) return null;
    return idAt(this.ids, p.applyQuaternion(this.globe.quaternion.clone().invert()).normalize());
  }
  hover(n: number | null): void { this.hotTarget = n === null ? 0 : 1; if (n !== null) this.U.hot!.value = n; }
  choose(n: number | null): void {
    this.selected = n; this.idle = 0; this.U.pick!.value = n ?? -1;
    if (n === null) { this.want = this.home(); this.fly = null; return; }
    const v = this.mid.get(n)!;
    this.fly = { y: nearestTurn(this.yaw, -Math.atan2(v.x, v.z)), p: Math.asin(v.y) };
    this.want = this.aspect < 1 ? PLANET.nearPortrait : PLANET.near;
    this.vy = this.vp = 0;
    if (this.calm) { this.yaw = this.fly.y; this.pitch = this.fly.p; this.dist = this.want; } else this.pulse(n);
  }
  pulse(n: number): void { (this.U.pulseAt!.value as THREE.Vector3).copy(this.mid.get(n)!); this.U.pulse!.value = 0; }
  drag(dx: number, dy: number): void {
    const s = 0.0021 * (this.dist - 1) * 1.25;
    this.yaw += dx * s; this.pitch = THREE.MathUtils.clamp(this.pitch + dy * s, -1.35, 1.35);
    this.vy = dx * s; this.vp = dy * s; this.fly = null; this.idle = 0; this.intro = 1;
  }
  stop(): void { this.vy = this.vp = 0; }
  zoom(k: number): void { this.want = THREE.MathUtils.clamp(this.want * k, PLANET.minZoom, PLANET.maxZoom); this.idle = 0; this.intro = 1; }

  update(dt: number, view: PlanetView): void {
    const U = this.U, k = 1 - Math.exp(-dt * 3.2);
    if (!this.calm) U.time!.value += dt;
    this.idle += dt;
    if (this.fly) { this.yaw += (this.fly.y - this.yaw) * k; this.pitch += (this.fly.p - this.pitch) * k; } else if (!this.held) {
      this.yaw += this.vy; this.pitch = THREE.MathUtils.clamp(this.pitch + this.vp, -1.35, 1.35);
      const f = Math.exp(-dt * 3.5);
      this.vy *= f; this.vp *= f;
      if (this.selected === null && this.idle > 1.5 && !this.calm) this.yaw += dt * 0.035;
    }
    this.dist += (this.want - this.dist) * k;
    this.globe.quaternion.setFromEuler(new THREE.Euler(this.pitch, this.yaw, 0, 'XYZ'));
    // the opening shot skims the lit edge, then pulls back
    if (this.intro < 1) this.intro = Math.min(1, this.intro + dt / PLANET.introSeconds);
    const o = Math.pow(1 - this.intro, 3), c = this.camera, open = view.cardOpen && this.plunge === 0;
    const pl = this.plunge * this.plunge * (3 - 2 * this.plunge), z = THREE.MathUtils.lerp(this.dist - o * (this.dist - 1.75), 1.035, pl);
    c.position.set(-o * 0.62, o * 0.34, z);
    const side = open && this.aspect >= 1 ? 0.3 : 0, low = open && this.aspect < 1 ? -0.36 : 0;
    c.position.x -= side; c.position.y += low;
    if (o > 0) c.lookAt(-o * 0.95, o * 0.52, 0); else c.lookAt(-side, low + pl * 0.35, pl * 0.4);
    c.rotation.z += pl * 0.25;
    const s = new THREE.Vector3(-0.8, 0.5, 0.1).normalize();
    if (this.selected !== null) s.lerp(new THREE.Vector3(-0.62, 0.42, 0.66), 0.9).normalize();
    const sun = U.sun!.value as THREE.Vector3;
    sun.lerp(s, sun.lengthSq() ? k * 0.7 : 1).normalize();
    U.hotA!.value += (this.hotTarget - U.hotA!.value) * Math.min(1, k * 2);
    if (U.pulse!.value >= 0) { U.pulse!.value += dt / 3.2; if (U.pulse!.value >= 1) U.pulse!.value = -1; } else if (!this.calm && this.selected === null && (this.nextPulse -= dt) < 0) { this.nextPulse = PLANET.idlePulse; this.pulse(19); }
  }
  /** What the recap needs to build the same world from pieces. */
  get borders(): { ids: Uint8Array; colour: THREE.Texture } { return { ids: this.ids, colour: this.U.tC!.value as THREE.Texture }; }
  /** Where the middle of a domain is now, seen from the planet's centre. */
  where(n: number, out: THREE.Vector3): THREE.Vector3 { return out.copy(this.mid.get(n)!).applyQuaternion(this.globe.quaternion); }
  /** The turn that brings a domain to the front. */
  front(n: number): { yaw: number; pitch: number } { const v = this.mid.get(n)!; return { yaw: -Math.atan2(v.x, v.z), pitch: Math.asin(v.y) }; }
  /** Turns the globe and moves the sun for the recap, which brings its own camera. */
  pose(dt: number, yaw: number, pitch: number, sun: THREE.Vector3): void {
    if (!this.calm) this.U.time!.value += dt;
    this.globe.quaternion.setFromEuler(new THREE.Euler(pitch, yaw, 0, 'XYZ')); (this.U.sun!.value as THREE.Vector3).copy(sun).normalize();
    if (this.U.pulse!.value >= 0) { this.U.pulse!.value += dt / 3.2; if (this.U.pulse!.value >= 1) this.U.pulse!.value = -1; }
  }
  /** Where the globe is turned to, so the recap can end exactly where the visitor picks it up again. */
  get turned(): { yaw: number; pitch: number; far: number } { return { yaw: this.yaw, pitch: this.pitch, far: this.dist }; }
  /** Marks finished domains with a soft steady glow. */
  settle(): void { if (this.fly) { this.yaw = this.fly.y; this.pitch = this.fly.p; } this.dist = this.want; (this.U.sun!.value as THREE.Vector3).set(0, 0, 0); }
}

function stars(): THREE.Points {
  const a: number[] = [], s: number[] = [];
  let r = 7;
  const rnd = (): number => (r = (r * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 70; i++) {
    const z = rnd() * 2 - 1, t = rnd() * 6.283, q = Math.sqrt(1 - z * z), b = 0.25 + rnd() * 0.6;
    a.push(30 * q * Math.cos(t), 30 * z, 30 * q * Math.sin(t)); s.push(b * 0.8, b * 0.9, b);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(a, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(s, 3));
  return new THREE.Points(g, new THREE.PointsMaterial({ size: 1.6, sizeAttenuation: false, vertexColors: true, transparent: true, opacity: 0.8 }));
}
