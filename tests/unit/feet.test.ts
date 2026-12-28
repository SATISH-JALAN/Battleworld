/** People's feet must meet the ground on slopes, and nobody may sink into it or float. */
import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { ACTS } from '../../src/domains/greenland/acting';
import { Feet } from '../../src/explore/feet';
import { Rig } from '../../src/explore/rig';

/** Two legs of plain bones, 2 m tall, standing at rest with the soles at height 0. */
function legs(at: [number, number], turn: number): { top: THREE.Group; rig: Rig; feet: Feet } {
  const top = new THREE.Group(), figure = new THREE.Group(), bone = (n: string, x: number, y: number, z: number, p: THREE.Object3D): THREE.Bone => { const b = new THREE.Bone(); b.name = n; b.position.set(x, y, z); p.add(b); return b; };
  const hips = bone('hips', 0, 1, 0, figure);
  for (const [n, x] of [['L', 0.15], ['R', -0.15]] as const) bone(`foot${n}`, 0, -0.44, -0.02, bone(`shin${n}`, 0, -0.45, 0.02, bone(`thigh${n}`, x, -0.02, 0, hips)));
  top.add(figure);
  const rig = new Rig(figure), feet = new Feet(rig, figure, 2);
  top.position.set(at[0], 0, at[1]); top.rotation.y = turn;
  return { top, rig, feet };
}
const cue = { t: 3.1, s: 0.7, look: 0, tilt: 0, pace: 0, step: 0, armed: false, tall: 2, met: -1, hit: 0 };
const lowest = (feet: Feet, ground: { at(x: number, z: number): number }): number[] => feet.legsNow().map((sole) => Math.min(...sole.map((p) => p.y - ground.at(p.x, p.z))));

describe('feet', () => {
  for (const [name, slope] of [['flat ground', 0], ['a gentle slope', 0.12], ['a steep slope', 0.3]] as const) {
    it(`stand on ${name} with both soles down`, () => {
      const ground = { at: (x: number, z: number) => 5 + slope * x + 0.05 * z }, { top, rig, feet } = legs([12, -7], 0.6);
      top.position.y = ground.at(12, -7); ACTS.stand(rig, cue); feet.plant(ground, 0); top.updateMatrixWorld(true);
      for (const gap of lowest(feet, ground)) expect(Math.abs(gap)).toBeLessThan(0.05);
    });
  }
  it('keep one foot down through every part of a step', () => {
    const ground = { at: (x: number) => 2 + 0.1 * x }, { top, rig, feet } = legs([3, 4], -0.4);
    for (let step = 0; step < Math.PI * 2; step += 0.3) {
      top.position.y = ground.at(3); ACTS.walk(rig, { ...cue, pace: 1.15, step }); feet.plant(ground, 1); top.updateMatrixWorld(true);
      const low = Math.min(...lowest(feet, ground)); expect(low).toBeGreaterThan(-0.05); expect(low).toBeLessThan(0.02);
    }
  });
});
