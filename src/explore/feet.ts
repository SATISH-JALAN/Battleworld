import * as THREE from 'three';
import type { Rig } from './rig';

interface Leg { side: 'L' | 'R'; thigh: THREE.Object3D; shin: THREE.Object3D; foot: THREE.Object3D; upper: number; lower: number; /** Heel and ball of the foot, as the foot bone sees them. */ sole: THREE.Vector3[]; gap: number }
/** Where the heel and the ball of the foot are from the ankle, as a share of the height. */
const HEEL = -0.028, BALL = 0.070;
const angle = (a: number, b: number, c: number): number => Math.acos(THREE.MathUtils.clamp((a * a + b * b - c * c) / (2 * a * b), -1, 1));

/** Keeps people's feet on uneven ground: the body sinks until the feet touch, and the uphill knee bends. */
export class Feet {
  private readonly legs: Leg[] = []; private readonly v = new THREE.Vector3(); private readonly w = new THREE.Vector3();
  /** `rig` must still be at rest, with the soles at height 0 of `figure`. */
  constructor(private readonly rig: Rig, private readonly figure: THREE.Object3D, tall: number) {
    const top = figure.parent; figure.updateWorldMatrix(true, true);
    const away = (a: THREE.Object3D, b: THREE.Object3D): number => a.getWorldPosition(this.v).distanceTo(b.getWorldPosition(this.w));
    for (const side of ['L', 'R'] as const) {
      const thigh = rig.bone(`thigh${side}`), shin = rig.bone(`shin${side}`), foot = rig.bone(`foot${side}`);
      if (!thigh || !shin || !foot || !top) continue;
      const at = figure.worldToLocal(foot.getWorldPosition(new THREE.Vector3()));
      const sole = [HEEL, BALL].map((z) => foot.worldToLocal(figure.localToWorld(new THREE.Vector3(at.x, 0, at.z + z * tall))));
      this.legs.push({ side, thigh, shin, foot, upper: away(thigh, shin), lower: away(shin, foot), sole, gap: 0 });
    }
  }
  /** Heel and ball of each foot where they are now, in the world. */
  legsNow(): THREE.Vector3[][] { return this.legs.map((g) => g.sole.map((s) => s.clone().applyMatrix4(g.foot.matrixWorld))); }
  /** Fills `out` with the middle of each sole, for the shade under it. */
  soles(out: THREE.Vector3[]): THREE.Vector3[] {
    this.legs.forEach((g, i) => { (out[i] ??= new THREE.Vector3()).copy(g.sole[0]!).lerp(g.sole[1]!, 0.5).applyMatrix4(g.foot.matrixWorld); });
    return out;
  }
  /** Feet that touch nothing, in water or in the air. */
  hang(): void { this.figure.position.y = 0; }
  /** Call after the pose is set. `walking` runs from 0, both feet down, to 1, one foot down at a time. */
  plant(ground: { at(x: number, z: number): number }, walking: number): void {
    if (this.legs.length < 2) return;
    const top = this.figure.parent!, k = top.scale.y;
    this.figure.position.y = 0; top.updateMatrixWorld(true);
    for (const g of this.legs) { g.gap = Infinity; for (const s of g.sole) { this.v.copy(s).applyMatrix4(g.foot.matrixWorld); g.gap = Math.min(g.gap, this.v.y - ground.at(this.v.x, this.v.z)); } }
    const [a, b] = this.legs.map((g) => g.gap) as [number, number], low = Math.min(a, b), high = Math.min(Math.max(a, b), low + 0.35 * k);
    const down = THREE.MathUtils.lerp(high, low, walking) + 0.012;
    this.figure.position.y = -down / k;
    for (const g of this.legs) {
      const sunk = down - 0.012 - g.gap;
      if (sunk < 0.004) continue;
      const long = g.thigh.getWorldPosition(this.v).distanceTo(g.foot.getWorldPosition(this.w)), short = Math.max(long - sunk, Math.abs(g.upper - g.lower) + 0.05);
      const knee = angle(g.upper, g.lower, long) - angle(g.upper, g.lower, short), hip = angle(g.upper, short, g.lower) - angle(g.upper, long, g.lower);
      this.rig.add(`thigh${g.side}`, -hip); this.rig.add(`shin${g.side}`, knee); this.rig.add(`foot${g.side}`, hip - knee);
    }
  }
}
