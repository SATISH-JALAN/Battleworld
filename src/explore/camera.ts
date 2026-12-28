import * as THREE from 'three';
import { WALK } from '../config';
import type { Pose } from '../engine/dive';
import type { Box, Circle } from '../domains/greenland/layout';
import type { Ground } from './walk';

/** Upright phones see a narrow slice, so they get a wider lens. */
export const lens = (aspect: number): number => (aspect >= 1.2 ? 55 : aspect >= 0.8 ? 62 : 72);

/** Follows from behind and stays out of hills and walls. */
export class FollowCamera {
  yaw = 0; tilt = 0.06;
  private dist: number = WALK.cameraDistance;
  private readonly at = new THREE.Vector3();
  constructor(private readonly ground: Ground, private readonly boxes: readonly Box[], private readonly trunks: readonly Circle[] = []) {}
  reset(x: number, y: number, z: number, yaw: number, tilt = 0.06): void { this.yaw = yaw; this.tilt = tilt; this.at.set(x, y, z); this.dist = WALK.cameraDistance; }
  turn(a: number, b: number): void { this.yaw -= a; this.tilt = THREE.MathUtils.clamp(this.tilt + b, -0.62, 1.05); }

  private blocked(x: number, y: number, z: number): boolean {
    if (y < Math.max(0.15, this.ground.at(x, z)) + 0.3) return true;
    for (const b of this.boxes) {
      const dx = x - b.x, dz = z - b.z;
      if (dx * dx + dz * dz > (b.hw + b.hd) ** 2) continue;
      const c = Math.cos(b.yaw), s = Math.sin(b.yaw);
      if (Math.abs(c * dx - s * dz) < b.hw + 0.3 && Math.abs(s * dx + c * dz) < b.hd + 0.3 && y < this.ground.at(b.x, b.z) + 5.4) return true;
    }
    return false;
  }
  /** Writes the camera pose for a visitor standing at (x, y, z). */
  update(dt: number, x: number, y: number, z: number, speed: number, aspect: number, out: Pose): void {
    const k = 1 - Math.exp(-dt * 14), ky = 1 - Math.exp(-dt * 9);
    this.at.x += (x - this.at.x) * k; this.at.z += (z - this.at.z) * k; this.at.y += (y - this.at.y) * ky;
    const want = (WALK.cameraDistance + Math.min(1.2, Math.max(0, speed - 3) * 0.3)) * (aspect < 0.8 ? 1.15 : 1);
    const ct = Math.cos(this.tilt), bx = -Math.sin(this.yaw) * ct, by = Math.sin(this.tilt), bz = -Math.cos(this.yaw) * ct;
    const px = this.at.x, py = this.at.y + WALK.cameraHeight, pz = this.at.z;
    let d = want;
    for (let i = 1; i <= 12; i++) { const t = (want * i) / 12; if (this.blocked(px + bx * t, py + by * t, pz + bz * t)) { d = Math.max(0.9, (want * (i - 1)) / 12); break; } }
    // a trunk may pass between us and the visitor, but the camera never sits inside one
    while (d > 1.2 && this.trunks.some((c) => Math.hypot(px + bx * d - c.x, pz + bz * d - c.z) < c.r + 0.55)) d -= 0.2;
    this.dist += (d - this.dist) * (d < this.dist ? 1 - Math.exp(-dt * 22) : 1 - Math.exp(-dt * 3.5));
    out.position.set(px + bx * this.dist, py + by * this.dist, pz + bz * this.dist);
    const floor = Math.max(0, this.ground.at(out.position.x, out.position.z)) + WALK.cameraClearance;
    if (out.position.y < floor) out.position.y = floor;
    out.look.set(px - bx * 6, py - by * 6 + 0.1, pz - bz * 6);
    out.fov = lens(aspect) + Math.min(4, Math.max(0, speed - 3));
  }
}
