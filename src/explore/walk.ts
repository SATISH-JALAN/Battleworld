import { WALK } from '../config';
import type { Box, Circle } from '../domains/greenland/layout';

/** The ground, as far as walking cares. */
export interface Ground { at(x: number, z: number): number }
export interface Wish { x: number; z: number; run: boolean; jump: boolean }
export interface GateRing { x: number; z: number; r0: number; r1: number; angle: number; half: number }

/** Moves the visitor. No physics engine: the ground is a height lookup and obstacles are circles and turned boxes. */
export class Walker {
  x = 0; y = 0; z = 0; vx = 0; vy = 0; vz = 0;
  yaw = 0;
  grounded = true;
  private safe: [number, number] = [0, 0];
  constructor(private readonly ground: Ground, private readonly boxes: readonly Box[] = [], private readonly circles: readonly Circle[] = [], private readonly ring?: GateRing) {}

  place(x: number, z: number, yaw = 0): void { this.x = x; this.z = z; this.y = this.ground.at(x, z); this.vx = this.vy = this.vz = 0; this.yaw = yaw; this.safe = [x, z]; this.grounded = true; }
  get speed(): number { return Math.hypot(this.vx, this.vz); }

  /** One fixed step. `wish` is a direction on the ground, up to length 1. */
  step(dt: number, w: Wish): void {
    const depth = -this.ground.at(this.x, this.z), wade = depth > 0 ? Math.max(0.35, 1 - depth * 0.5) : 1;
    const top = (w.run ? WALK.run : WALK.walk) * wade, k = 1 - Math.exp(-WALK.accel * dt * (this.grounded ? 1 : 0.25));
    this.vx += (w.x * top - this.vx) * k; this.vz += (w.z * top - this.vz) * k;
    if (w.jump && this.grounded) { this.vy = Math.sqrt(2 * WALK.gravity * WALK.jump); this.grounded = false; }
    let nx = this.x + this.vx * dt, nz = this.z + this.vz * dt;
    [nx, nz] = this.clear(nx, nz);
    // steep ground: slide along it instead of climbing
    const h0 = this.ground.at(this.x, this.z), h1 = this.ground.at(nx, nz), run = Math.hypot(nx - this.x, nz - this.z);
    if (this.grounded && run > 1e-5 && (h1 - h0) / run > WALK.maxSlope) {
      const e = 0.6, gx = this.ground.at(this.x + e, this.z) - this.ground.at(this.x - e, this.z), gz = this.ground.at(this.x, this.z + e) - this.ground.at(this.x, this.z - e), g = Math.hypot(gx, gz) || 1;
      const dx = nx - this.x, dz = nz - this.z, up = Math.max(0, (dx * gx + dz * gz) / g);
      nx -= (gx / g) * up; nz -= (gz / g) * up;
      if ((this.ground.at(nx, nz) - h0) / Math.max(1e-5, Math.hypot(nx - this.x, nz - this.z)) > WALK.maxSlope * 1.25) { nx = this.x; nz = this.z; }
    }
    const b = WALK.bounds;
    nx = Math.max(-b, Math.min(b, nx)); nz = Math.max(-b, Math.min(b, nz));
    // deep water turns the visitor back; it never hurts
    if (-this.ground.at(nx, nz) > WALK.wadeDepth) {
      if (-this.ground.at(nx, this.z) <= WALK.wadeDepth) nz = this.z; else if (-this.ground.at(this.x, nz) <= WALK.wadeDepth) nx = this.x; else { nx = this.x; nz = this.z; }
    }
    this.x = nx; this.z = nz;
    const h = this.ground.at(nx, nz);
    if (this.grounded) {
      if (h < this.y - 0.7) this.grounded = false; else this.y = h;
    }
    if (!this.grounded) {
      this.vy -= WALK.gravity * dt; this.y += this.vy * dt;
      if (this.y <= h && this.vy <= 0) { this.y = h; this.vy = 0; this.grounded = true; }
    }
    if (-h <= WALK.wadeDepth) this.safe = [nx, nz]; else [this.x, this.z] = this.safe;
    if (this.speed > 0.25) { const t = Math.atan2(this.vx, this.vz); let d = (t - this.yaw) % (2 * Math.PI); if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; this.yaw += d * (1 - Math.exp(-12 * dt)); }
  }

  private clear(x: number, z: number): [number, number] {
    const R = WALK.radius;
    for (const c of this.circles) {
      const dx = x - c.x, dz = z - c.z, m = c.r + R, d2 = dx * dx + dz * dz;
      if (d2 < m * m && d2 > 1e-8) { const k = m / Math.sqrt(d2); x = c.x + dx * k; z = c.z + dz * k; }
    }
    for (const b of this.boxes) {
      const dx = x - b.x, dz = z - b.z;
      if (dx * dx + dz * dz > (b.hw + b.hd + R) ** 2) continue;
      // three.js turns y the other way round from a flat angle
      const c = Math.cos(b.yaw), s = Math.sin(b.yaw), u = c * dx - s * dz, v = s * dx + c * dz, pu = b.hw + R - Math.abs(u), pv = b.hd + R - Math.abs(v);
      if (pu <= 0 || pv <= 0) continue;
      const nu = pu < pv ? Math.sign(u || 1) * (b.hw + R) : u, nv = pu < pv ? v : Math.sign(v || 1) * (b.hd + R);
      x = b.x + c * nu + s * nv; z = b.z - s * nu + c * nv;
    }
    const g = this.ring;
    if (g) {
      const dx = x - g.x, dz = z - g.z, r = Math.hypot(dx, dz);
      let a = Math.atan2(dz, dx) - g.angle;
      if (a > Math.PI) a -= 2 * Math.PI; if (a < -Math.PI) a += 2 * Math.PI;
      if (r > g.r0 - R && r < g.r1 + R && Math.abs(a) > g.half) {
        const was = Math.hypot(this.x - g.x, this.z - g.z);
        if (was > g.r0 && was < g.r1) { x = this.x; z = this.z; } else { const m = (was >= (g.r0 + g.r1) / 2 ? g.r1 + R : g.r0 - R) / r; x = g.x + dx * m; z = g.z + dz * m; }
      }
    }
    return [x, z];
  }
}

/** Tall things are looked up by neighbourhood, so hundreds of trees cost nothing. */
export class Grid {
  private readonly m = new Map<string, Circle[]>();
  constructor(all: readonly Circle[], private readonly cell = 8) {
    for (const c of all) { const k = `${Math.floor(c.x / cell)},${Math.floor(c.z / cell)}`; const l = this.m.get(k); if (l) l.push(c); else this.m.set(k, [c]); }
  }
  near(x: number, z: number, out: Circle[]): Circle[] {
    out.length = 0;
    const i = Math.floor(x / this.cell), j = Math.floor(z / this.cell);
    for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) { const l = this.m.get(`${i + a},${j + b}`); if (l) out.push(...l); }
    return out;
  }
}
