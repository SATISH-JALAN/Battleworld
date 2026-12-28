import * as THREE from 'three';
import { DIVE } from '../config';

const smooth = (x: number): number => { const t = Math.min(1, Math.max(0, x)); return t * t * (3 - 2 * t); };
const smoother = (x: number): number => { const t = Math.min(1, Math.max(0, x)); return t * t * t * (t * (t * 6 - 15) + 10); };

export interface Pose { position: THREE.Vector3; look: THREE.Vector3; fov: number }
export interface DiveFrame { phase: 'orbit' | 'cloud' | 'fall' | 'done'; plunge: number; cover: number; speed: number; warm: number }

/** Times the fall from orbit. The cloud holds until the ground is ready, so a slow phone sees more cloud, never a freeze. */
export class DiveClock {
  t = 0;
  private held = 0;
  /** `ready` says the ground has been drawn once behind the cloud. */
  step(dt: number, ready: boolean): DiveFrame {
    const { orbit, cloud, fall, holdCloud } = DIVE, full = orbit + cloud * 0.5;
    let next = this.t + dt;
    if (next > full) {
      this.held += dt;
      if (!ready || this.held < holdCloud) next = full;
    }
    this.t = next;
    const t = this.t, end = orbit + cloud + fall;
    const cover = t < full ? smooth((t - orbit * 0.6) / (full - orbit * 0.6)) : 1 - smooth((t - full) / (cloud * 0.5 + fall * 0.22));
    return { phase: t < orbit ? 'orbit' : t < full + 0.001 ? 'cloud' : t < end ? 'fall' : 'done', plunge: Math.min(1, t / full), cover, speed: 0.6 + 1.6 * smooth(t / orbit) * (1 - smooth((t - full) / fall)), warm: smooth((t - full) / 1.2) };
  }
  /** 0 at the cloud, 1 on the ground. */
  get fall(): number { const s = DIVE.orbit + DIVE.cloud * 0.5; return Math.min(1, Math.max(0, (this.t - s) / (DIVE.cloud * 0.5 + DIVE.fall))); }
}

/** A long curve from high above down to the resting camera. */
export function fallPose(k: number, end: Pose, out: Pose): Pose {
  // high and far back at first, already facing the land ahead, then a long glide down to the visitor
  const f = 1 - smoother(k), drop = Math.pow(1 - k, 1.7) * (1 - smooth((k - 0.82) / 0.18));
  const back = end.position.clone().sub(end.look).setY(0).normalize(), side = new THREE.Vector3(-back.z, 0, back.x);
  out.position.copy(end.position).addScaledVector(back, 300 * f).addScaledVector(side, 170 * Math.sin(f * 2.4) * f).setY(end.position.y + DIVE.startHeight * drop);
  out.look.copy(end.look).addScaledVector(back, -640 * f).setY(end.look.y + 20 * f);
  out.fov = end.fov + 16 * Math.sin(Math.PI * Math.min(1, k * 1.15)) * f;
  return out;
}
