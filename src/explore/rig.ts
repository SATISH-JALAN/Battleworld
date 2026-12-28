import * as THREE from 'three';

const SIDE = new THREE.Vector3(1, 0, 0);
/** Where a hand should go, measured from its shoulder in arm lengths: out from the body, up, and ahead. */
export interface Reach { out: number; up: number; ahead: number; /** Measure from the ground between the feet instead, in metres. */ ground?: boolean; /** Which way the elbow points, in the same directions. */ elbow?: readonly [number, number, number]; /** Turns the palm up (above 0) or down, in radians. */ palm?: number; /** 0 leaves the arm as it was, 1 goes all the way. */ much?: number }
/** How much of an upper arm's roll its skin can follow without pinching. */
const ROLL = 0.6;
interface Arm { a: THREE.Vector3; e: THREE.Vector3; h: THREE.Vector3; upper: number; lower: number }
/** Turns bones about axes given in the figure's own space (x to its left, y up, z ahead), whatever way each bone points. */
export class Rig {
  private readonly b = new Map<string, { o: THREE.Object3D; rest: THREE.Quaternion; up: THREE.Quaternion; down: THREE.Quaternion; at: THREE.Vector3 }>();
  private readonly e = new THREE.Euler(0, 0, 0, 'YXZ'); private readonly q = new THREE.Quaternion(); private readonly r = new THREE.Quaternion(); private readonly axis = new THREE.Vector3();
  constructor(readonly root: THREE.Object3D) {
    root.updateMatrixWorld(true);
    const base = root.getWorldQuaternion(new THREE.Quaternion()).invert();
    root.traverse((o) => {
      if (!(o as THREE.Bone).isBone) return;
      const up = base.clone().multiply(o.parent!.getWorldQuaternion(new THREE.Quaternion()));
      this.b.set(o.name, { o, rest: o.quaternion.clone(), up, down: up.clone().invert(), at: o.position.clone() });
    });
  }
  has(n: string): boolean { return this.b.has(n); }
  bone(n: string): THREE.Object3D | null { return this.b.get(n)?.o ?? null; }
  /** Positive x leans or swings back, negative x forward. Positive y turns to the figure's left. */
  turn(n: string, x: number, y = 0, z = 0): void {
    const k = this.b.get(n);
    if (k) k.o.quaternion.copy(k.down).multiply(this.q.setFromEuler(this.e.set(x, y, z, 'YXZ'))).multiply(k.up).multiply(k.rest);
  }
  /** Leans a bone a little further than its pose, about the line from side to side. */
  add(n: string, x: number): void {
    const k = this.b.get(n);
    if (k) k.o.quaternion.premultiply(this.q.copy(k.down).multiply(this.r.setFromAxisAngle(SIDE, x)).multiply(k.up));
  }
  private readonly folds = new Map<string, { axis: THREE.Vector3; far: number }>();
  /** Bends the fingers of one hand round the line across the knuckles. 0 is relaxed, about 0.8 is a fist. */
  curl(side: 'L' | 'R', knuckles: number, tips: number): void {
    const k = this.b.get(`knuck${side}`), t = this.b.get(`tips${side}`), a = this.b.get(`side${side}`);
    if (!k || !t || !a) return;
    const line = this.axis.copy(a.at).sub(k.at).applyQuaternion(k.up).normalize(), s = side === 'L' ? -1 : 1;
    k.o.quaternion.copy(k.down).multiply(this.q.setFromAxisAngle(line, knuckles * s)).multiply(k.up).multiply(k.rest);
    t.o.quaternion.copy(t.down).multiply(this.q.setFromAxisAngle(line, tips * s)).multiply(t.up).multiply(t.rest);
    // the thumb folds over the closing fingers
    const m = this.b.get(`thumb${side}`), n = this.b.get(`nail${side}`);
    if (!m || !n) return;
    if (!this.folds.has(side)) {
      const own = (b: typeof m, v: THREE.Vector3): THREE.Vector3 => v.clone().applyQuaternion(b.up), finger = own(t, t.at), palm = line.clone().multiplyScalar(s).cross(finger), way = own(n, n.at);
      const goal = own(k, k.at).addScaledVector(finger, 0.35).addScaledVector(palm, 0.7).sub(own(m, m.at)), axis = way.clone().cross(goal);
      this.folds.set(side, { axis: axis.normalize(), far: Math.min(1.15, way.angleTo(goal)) });
    }
    const f = this.folds.get(side)!, close = THREE.MathUtils.clamp(knuckles, -0.35, 1);
    m.o.quaternion.copy(m.down).multiply(this.q.setFromAxisAngle(f.axis, f.far * close)).multiply(m.up).multiply(m.rest);
    n.o.quaternion.copy(n.down).multiply(this.q.setFromAxisAngle(f.axis, 0.55 * close)).multiply(n.up).multiply(n.rest);
  }
  private readonly arms = new Map<string, Arm | null>();
  /** Where the arm's joints are when the figure rests, in its own space. */
  private arm(side: 'L' | 'R'): Arm | null {
    if (!this.arms.has(side)) {
      const [a, e, h] = ['arm', 'fore', 'hand'].map((n) => this.b.get(n + side)), rest = (k: NonNullable<typeof a>, o: NonNullable<typeof a>, at: THREE.Vector3): THREE.Vector3 => k.at.clone().applyQuaternion(o.up.clone().multiply(o.rest)).add(at);
      if (!a || !e || !h) this.arms.set(side, null);
      else { const p = new THREE.Vector3(), q = rest(e, a, p), w = rest(h, e, q); this.arms.set(side, { a: p, e: q, h: w, upper: q.length(), lower: w.distanceTo(q) }); }
    }
    return this.arms.get(side)!;
  }
  /** Puts a hand somewhere and lets the elbow follow, as an arm does. Call it after the back and chest are posed. */
  reach(side: 'L' | 'R', to: Reach): void {
    const arm = this.arm(side), much = to.much ?? 1;
    if (!arm || much <= 0) return;
    const d = side === 'L' ? 1 : -1, a = this.b.get(`arm${side}`)!, e = this.b.get(`fore${side}`)!, h = this.b.get(`hand${side}`)!, long = arm.upper + arm.lower;
    const dir = new THREE.Vector3(to.out * d, to.up, to.ahead).multiplyScalar(to.ground ? 1 : long);
    if (to.ground) { a.o.updateWorldMatrix(true, false); dir.sub(this.root.worldToLocal(a.o.getWorldPosition(new THREE.Vector3()))); }
    const far = THREE.MathUtils.clamp(dir.length(), Math.abs(arm.upper - arm.lower) + 0.02, long * 0.995); dir.normalize();
    // the elbow lies on a ring round the line from shoulder to hand; the hint picks the place on it
    const pole = new THREE.Vector3((to.elbow?.[0] ?? 0.4) * d, to.elbow?.[1] ?? -0.7, to.elbow?.[2] ?? -0.6).addScaledVector(dir, -dir.dot(new THREE.Vector3((to.elbow?.[0] ?? 0.4) * d, to.elbow?.[1] ?? -0.7, to.elbow?.[2] ?? -0.6))).normalize();
    const c = (arm.upper ** 2 + far ** 2 - arm.lower ** 2) / (2 * arm.upper * far), up = dir.clone().multiplyScalar(c).addScaledVector(pole, Math.sqrt(Math.max(0, 1 - c * c))).normalize(), low = dir.clone().multiplyScalar(far).addScaledVector(up, -arm.upper).normalize();
    // the upper arm swings to its new line, then rolls so the elbow's hinge faces the right way
    const rest = arm.e.clone().normalize(), swing = new THREE.Quaternion().setFromUnitVectors(rest, up), was = new THREE.Vector3(-1, 0, 0).addScaledVector(rest, rest.x).normalize().applyQuaternion(swing), hinge = up.clone().cross(low);
    if (hinge.lengthSq() > 1e-4) { hinge.normalize(); const roll = Math.atan2(was.clone().cross(hinge).dot(up), was.dot(hinge)); swing.premultiply(this.r.setFromAxisAngle(up, roll * ROLL)); }
    const lower = new THREE.Quaternion().setFromUnitVectors(arm.h.clone().sub(arm.e).normalize().applyQuaternion(swing), low).multiply(swing), palm = (to.palm ?? 0) * -d;
    lower.premultiply(this.r.setFromAxisAngle(low, palm * 0.5));
    const hand = new THREE.Quaternion().setFromAxisAngle(low, palm * 0.5).multiply(lower);
    // from the figure's space into each bone's own
    const base = this.root.getWorldQuaternion(new THREE.Quaternion()).invert(), body = base.multiply(a.o.parent!.getWorldQuaternion(new THREE.Quaternion())).multiply(a.down).invert();
    const put = (k: typeof a, own: THREE.Quaternion, over: THREE.Quaternion): void => { const q = k.down.clone().multiply(over).multiply(own).multiply(k.up).multiply(k.rest); if (much >= 1) k.o.quaternion.copy(q); else k.o.quaternion.slerp(q, much); };
    put(a, swing, body); put(e, lower, swing.clone().invert()); put(h, hand, lower.clone().invert());
  }
  lift(n: string, y: number): void { const k = this.b.get(n); if (k) k.o.position.copy(new THREE.Vector3(0, y, 0).applyQuaternion(k.down)).add(k.at); }
}
