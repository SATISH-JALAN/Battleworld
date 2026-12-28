import * as THREE from 'three';

/** One thing's place: x, y, z, which shape it is, then its matrix. */
export type Place = Float32Array;
export const placeOf = (x: number, y: number, z: number, shape: number, m: THREE.Matrix4): Place => { const o = new Float32Array(20); o.set([x, y, z, shape]); o.set(m.elements, 4); return o; };

/** Draws many copies of a few shapes, but only those in front of the camera, with room to spare on each side. */
export class Scatter {
  private readonly groups: THREE.InstancedMesh[] = [];
  private n: number[] = [];
  private readonly from = new THREE.Vector3(1e9, 0, 0);
  private readonly aim = new THREE.Vector3();
  private readonly way = new THREE.Vector3();
  private wide = 0;
  constructor(private readonly root: THREE.Object3D) {}

  /** A shape with a material, for at most `max` copies. Gives back its number, for `add`. */
  group(g: THREE.BufferGeometry, m: THREE.Material, max: number, light: { casts?: boolean; receives?: boolean } = {}): number {
    const o = new THREE.InstancedMesh(g, m, max);
    o.castShadow = !!light.casts; o.receiveShadow = light.receives ?? true; o.frustumCulled = false; o.count = 0;
    this.root.add(o);
    return this.groups.push(o) - 1;
  }
  /** Starts again if the camera has moved or turned enough for it to matter. */
  begin(c: THREE.PerspectiveCamera, force: boolean): boolean {
    c.getWorldDirection(this.way);
    if (!force && this.way.dot(this.aim) > 0.985 && this.from.distanceToSquared(c.position) < 9) return false;
    this.aim.copy(this.way); this.from.copy(c.position);
    this.wide = Math.cos(Math.min(3.1, Math.atan(Math.tan(THREE.MathUtils.degToRad(c.fov / 2)) * Math.hypot(1, c.aspect)) + 0.24));
    this.n = this.groups.map(() => 0);
    return true;
  }
  distance(q: Place): number { return Math.hypot(q[0]! - this.from.x, q[1]! - this.from.y, q[2]! - this.from.z); }
  /** Whether something `d` metres away can be in the picture. */
  sees(q: Place, d: number): boolean { const { from: f, aim: a } = this; return d < 8 || (q[0]! - f.x) * a.x + (q[1]! - f.y) * a.y + (q[2]! - f.z) * a.z > d * this.wide; }
  full(group: number): boolean { return this.n[group]! >= this.groups[group]!.instanceMatrix.count; }
  add(q: Place, group: number): void { if (!this.full(group)) this.groups[group]!.instanceMatrix.array.set(q.subarray(4), this.n[group]!++ * 16); }
  end(): void {
    this.groups.forEach((m, k) => {
      const a = m.instanceMatrix;
      m.count = this.n[k]!; m.visible = m.count > 0;
      a.clearUpdateRanges(); a.addUpdateRange(0, m.count * 16); a.needsUpdate = true;
    });
  }
}
