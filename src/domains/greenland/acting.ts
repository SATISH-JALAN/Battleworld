import * as THREE from 'three';
import type { Rig } from '../../explore/rig';
import type { Pose } from './castlist';

/** What an actor knows about the moment: time, a number of its own so no two move alike, and where the visitor is. */
export interface Cue { t: number; s: number; /** -1 to 1, the visitor's side, 0 when nobody is near. */ look: number; /** Up (negative) or down to the visitor's face. */ tilt: number; /** Metres per second, for those who walk. */ pace: number; step: number; /** Holds a spear in the right hand. */ armed: boolean; tall: number; /** Seconds since the visitor came near, or below 0. */ met: number; /** For bulls: 1 at the moment they crash together, fading. */ hit: number }
type Act = (r: Rig, c: Cue) => void;

const wave = (t: number, f: number, s: number): number => Math.sin(t * f + s);
/** Rises and falls once every `every` seconds, and rests in between. */
const now = (t: number, every: number, s: number, share = 0.35): number => { const k = (((t / every + s * 0.37) % 1) + 1) % 1; return k < share ? Math.sin((k / share) * Math.PI) ** 2 : 0; };
const jump = (n: number): number => { const x = Math.sin(n * 127.1) * 43758.5453; return x - Math.floor(x); };

/** Breathing, a slow shift of weight, blinking, and eyes that lead the head toward whoever comes near. */
function person(r: Rig, c: Cue, bend = 0): void {
  const { t, s, look, tilt } = c, b = wave(t, 1.35, s), w = wave(t, 0.33, s * 1.7), idle = 1 - Math.min(1, Math.abs(look) * 2 + (tilt ? 0.5 : 0));
  const glance = (jump(Math.floor(t * 0.55 + s * 3)) - 0.5) * idle, turn = look * 0.55 + 0.30 * glance;
  r.lift('hips', -0.008 + 0.004 * b - 0.010 * Math.abs(w)); r.turn('hips', 0, 0.04 * w, 0.028 * w); r.turn('spine', bend + 0.012 * b, 0.03 * w, -0.030 * w); r.turn('chest', bend * 0.6 - 0.026 * b, look * 0.22, -0.008 * w);
  r.turn('neck', -bend * 0.6 + 0.010 * b, turn * 0.45); r.turn('head', -bend * 0.8 + tilt * 0.75 + 0.03 * wave(t, 0.41, s), turn * 0.55 + 0.05 * wave(t, 0.27, s * 3), 0.03 * wave(t, 0.23, s * 2));
  r.turn('thighL', 0, 0.04, -0.022 * w); r.turn('thighR', 0, -0.04, -0.022 * w); r.turn('shinL', 0.03 + 0.05 * Math.max(0, w)); r.turn('shinR', 0.03 + 0.05 * Math.max(0, -w)); r.turn('footL', -0.02); r.turn('footR', -0.02); r.turn('handL', 0); r.turn('handR', 0);
  // eyes jump, they don't glide
  const dart = (jump(Math.floor(t * 1.9 + s * 7)) - 0.5) * 0.10, ex = THREE.MathUtils.clamp(look * 0.35 + 0.25 * glance + dart, -0.45, 0.45), ey = tilt * 0.3 + (jump(Math.floor(t * 1.9 + s * 5)) - 0.5) * 0.05;
  r.turn('eyeL', ey, ex); r.turn('eyeR', ey, ex);
  const k = (t * 0.24 + s * 0.31) % 1, shut = Math.max(0, 1 - Math.abs(k - 0.5) / 0.018) + (jump(Math.floor(t * 0.24 + s * 0.31)) > 0.6 ? Math.max(0, 1 - Math.abs(k - 0.57) / 0.018) : 0);
  r.turn('lidL', Math.min(1, shut * 1.4) * LID); r.turn('lidR', Math.min(1, shut * 1.4) * LID); r.turn('jaw', 0.004 + 0.006 * b); r.curl('L', 0.04 * b, 0.03 * b); r.curl('R', 0.04 * b, 0.03 * b);
}
/** Big hunters roar soon after you come near, and again now and then: seconds. */
export const ROAR = { at: 1.1, every: 21 };
/** The stone a worker carries, in metres: its place before the body, how far the hands are apart, and how much it moves with the back. */
export const LOAD = { at: [0, 0.98, 0.88], wide: 0.40, lift: 0.045, pace: 0.9, size: 0.50 } as const;
/** How far a lid turns to close. */
const LID = 0.55;

/** A fist resting on the belt, elbow out. */
function onBelt(r: Rig, side: 'L' | 'R', b: number): void { r.reach(side, { out: 0.10, up: -0.66 + b, ahead: 0.14, elbow: [1, -0.1, -0.55], palm: -0.6 }); r.curl(side, 0.8, 0.65); }

/** Every way of standing, as gentle bone turns. People rest with their arms already at their sides. */
export const ACTS: Record<Pose, Act> = {
  stand(r, c) {
    const { t, s } = c, h = now(t, 13, s), b = wave(t, 1.35, s) * 0.015; person(r, c, 0.05 * h);
    // now and then the shoulders roll and the fists come up a little
    r.turn('armL', -0.10 - 0.16 * h, 0, 0.02 + 0.10 * h + b); r.turn('armR', 0.04 - 0.20 * h, 0, -0.02 - 0.10 * h - b); r.turn('foreL', -0.08 - 0.42 * h); r.turn('foreR', -0.02 - 0.46 * h); r.curl('L', 0.75 * h, 0.55 * h); r.curl('R', 0.75 * h, 0.55 * h);
  },
  /** One hand on the belt, the other hanging; now and then the thumb goes to the chin. */
  listen(r, c) {
    const b = wave(c.t, 1.35, c.s) * 0.006, k = now(c.t, 17, c.s, 0.4); person(r, c); onBelt(r, 'L', b); r.turn('armR', 0.02, 0, -0.02); r.turn('foreR', -0.12);
    if (k > 0) { r.reach('R', { out: -0.30, up: 0.02 + b, ahead: 0.42, elbow: [0.25, -1, 0.1], palm: -0.3, much: k }); r.curl('R', 0.6 * k, 0.5 * k); }
  },
  ready(r, c) {
    const { t, s } = c, b = wave(t, 1.9, s) * 0.05, g = now(t, 7, s, 0.25); person(r, c, 0.12);
    r.lift('hips', -0.080 - 0.03 * g); r.turn('thighL', -0.52 - 0.08 * g, 0.10, 0.10); r.turn('shinL', 0.64 + 0.10 * g); r.turn('footL', -0.12); r.turn('thighR', 0.16, -0.12, -0.14); r.turn('shinR', 0.36 + 0.10 * g); r.turn('footR', -0.44);
// a low guard: fists up and elbows in, ready for whatever comes
    r.reach('L', { out: -0.12, up: -0.26 + b * 0.5 + 0.10 * g, ahead: 0.66, elbow: [0.35, -1, -0.2], palm: -0.45 }); r.reach('R', { out: -0.14, up: -0.36 - b * 0.5 + 0.12 * g, ahead: 0.42, elbow: [0.45, -0.7, -0.6], palm: -0.45 }); r.curl('L', 0.85, 0.50); r.curl('R', 0.85, 0.50);
  },
  point(r, c) {
    const { t, s } = c, g = wave(t, 0.6, s) * 0.05, talk = 0.5 + 0.5 * wave(t, 0.35, s); person(r, c, 0.06 + 0.05 * Math.max(0, wave(t, 0.35, s)));
    r.turn('armL', -1.12 + g, 0.55, 0.34); r.turn('foreL', -0.10 - g); r.turn('handL', -0.12); r.curl('L', -0.30, -0.55); // the other hand talks along
    r.reach('R', { out: -0.02 - 0.10 * talk, up: -0.62 + 0.20 * talk, ahead: 0.48 + 0.08 * talk, elbow: [0.45, -0.8, -0.6], palm: 0.9 * talk }); r.curl('R', 0.25 - 0.4 * talk, 0.2 - 0.4 * talk);
  },
  spear(r, c) { person(r, c); r.turn('armR', -0.58, -0.10, -0.12); r.turn('foreR', -0.86); r.turn('handR', 0.05); r.turn('armL', 0.02, 0, 0.03); r.turn('foreL', -0.10 - 0.10 * now(c.t, 11, c.s)); r.curl('R', 0.62, 0.42); },
  haul(r, c) {
    const w = wave(c.t, LOAD.pace, c.s); person(r, { ...c, look: 0 });
    r.lift('hips', -0.16 + 0.05 * w); r.turn('hips', 0.10); r.turn('spine', 0.34 + 0.05 * w); r.turn('chest', 0.22 + 0.03 * w); r.turn('neck', -0.16); r.turn('head', -0.24 + 0.05 * wave(c.t, 0.5, c.s), 0.1 * w);
for (const n of ['L', 'R'] as const) { r.reach(n, { ground: true, out: LOAD.wide, up: LOAD.at[1] + LOAD.lift * w - 0.20, ahead: LOAD.at[2] - 0.10, elbow: [0.9, -0.2, -0.7], palm: 0.9 }); r.curl(n, 0.12, 0.10); }
    r.turn('jaw', 0.05 + 0.08 * Math.max(0, w));
    r.turn('thighL', -0.62 + 0.10 * w); r.turn('shinL', 0.72 - 0.12 * w); r.turn('footL', -0.12); r.turn('thighR', -0.30 + 0.10 * w); r.turn('shinR', 0.55 - 0.12 * w); r.turn('footR', -0.26);
  },
  rule(r, c) {
    const { t, s } = c, g = 0.5 + 0.5 * wave(t, 0.5, s); person(r, c, -0.04);
    // he laughs at the question, as the data says
    const l = now(t, 16, s, 0.17), ha = l * Math.abs(Math.sin(t * 9.5)); if (l > 0.01) { r.turn('head', -0.26 * l + 0.05 * ha, 0.1 * l); r.turn('neck', -0.10 * l); r.turn('chest', -0.12 * l + 0.05 * ha); r.turn('jaw', 0.20 * l + 0.10 * ha); }
    // fists on the belt, and one lifted now and then to press a point home
    const k = THREE.MathUtils.smoothstep(now(t, 12, s + 1, 0.45), 0.05, 0.8); onBelt(r, 'L', 0); onBelt(r, 'R', 0);
    if (k > 0) { r.reach('R', { out: -0.06, up: -0.20 + 0.10 * g, ahead: 0.62, elbow: [0.5, -0.8, -0.4], palm: -0.3, much: k }); r.curl('R', 0.85, 0.65); }
  },
  /** He asks: an open hand held out, now and then drawn back. The data says he offers Steve a place in his revolt. */
  offer(r, c) {
    const { t, s } = c, g = 0.5 + 0.5 * wave(t, 0.45, s), k = 1 - 0.55 * now(t, 11, s, 0.3); person(r, c, 0.05 + 0.03 * g);
    r.reach('R', { out: -0.06, up: -0.52 + 0.24 * k, ahead: 0.45 + 0.35 * k, elbow: [0.35, -1, -0.3], palm: 1.35 * k }); r.curl('R', -0.10 + 0.3 * (1 - k), -0.15); onBelt(r, 'L', 0); r.turn('jaw', 0.02 + 0.05 * Math.max(0, wave(t, 5.1, s)) * g);
  },
  walk(r, c) {
    const go = Math.min(1, c.pace / 0.6), p = c.step, w = Math.sin(p); person(r, { ...c, look: c.look * (1 - go * 0.7) }, 0.05 * go);
    if (go >= 0.02) {
      r.lift('hips', -0.02 * go + 0.022 * go * Math.cos(p * 2)); r.turn('hips', 0.02 * go, -0.10 * w * go, 0.05 * Math.cos(p) * go); r.turn('spine', 0.05 * go, 0.08 * w * go, -0.05 * Math.cos(p) * go); r.turn('chest', 0.03 * go, 0.10 * w * go);
      for (const [n, o, d] of [['L', 0, 1], ['R', Math.PI, -1]] as const) {
        const q = Math.sin(p + o), up = Math.max(0, Math.cos(p + o)), even = q - Math.sin(3 * (p + o)) / 9; // the planted foot moves back at a steady pace, so it doesn't slide
        r.turn(`thigh${n}`, (-0.42 * even - 0.10 * up) * go, 0.05 * d); r.turn(`shin${n}`, (0.10 + 0.72 * up ** 1.5 + 0.10 * Math.max(0, -q)) * go); r.turn(`foot${n}`, (0.10 * q - 0.16 * up) * go);
        // each arm swings against its own leg
        r.turn(`arm${n}`, 0.34 * q * go, 0, 0.02 * d); r.turn(`fore${n}`, (-0.18 - 0.16 * Math.max(0, -q)) * go);
      }
    }
    if (c.armed) { r.turn('armR', -0.58 + 0.06 * w * go, -0.10, -0.12); r.turn('foreR', -0.86); r.curl('R', 0.62, 0.42); }
  },
  hunter(r, { t, s, look: k, met }) {
    const b = wave(t, 0.9, s), w = wave(t, 0.45, s * 2), q = met % ROAR.every, roar = met < 0 ? 0 : THREE.MathUtils.smoothstep(q, ROAR.at, ROAR.at + 0.45) * (1 - THREE.MathUtils.smoothstep(q, ROAR.at + 1.9, ROAR.at + 2.8)), shake = roar * Math.sin(t * 23) * 0.018;
    r.lift('hips', b * 0.035); r.turn('hips', 0.015 * b, 0.02 * w); r.turn('chest', -0.03 * b, 0.05 * w); r.turn('neck', 0.05 * wave(t, 0.7, s) + 0.16 * roar, k * 0.45 + 0.08 * w); r.turn('head', 0.07 * wave(t, 0.7, s + 1) - 0.20 * roar + shake, k * 0.55 + 0.10 * w, 0.05 * w + shake);
    r.turn('jaw', -0.13 + 0.15 * Math.max(0, wave(t, 0.55, s)) ** 3 * (1 - roar) + 0.42 * roar + 0.015 * b + shake); // modelled open, held nearly shut
    ['tail1', 'tail2', 'tail3', 'tail4'].forEach((n, i) => r.turn(n, 0.03 * wave(t, 0.8, s - i * 0.6), 0.09 * wave(t, 0.62, s - i * 0.75)));
    for (const [n, o] of [['L', 0.03], ['R', -0.03]] as const) { r.turn(`thigh${n}`, -0.015 * b + o); r.turn(`shin${n}`, 0.03 * b - o); r.turn(`foot${n}`, -0.015 * b); }
  },
  butt(r, { t, s, pace, step, hit }) {
    const run = Math.min(1, Math.abs(pace) / 1.2), p = (Math.sin(t * 1.25) * 0.5 + Math.sin(t * 3.1) * 0.12) * (1 - run) + hit * 0.9;
    r.turn('hips', 0.02 * p, 0.05 * wave(t, 0.6, s)); r.turn('chest', 0.05 + 0.04 * p); r.turn('head', 0.30 + 0.10 * p, 0.12 * Math.sin(t * 0.9), 0.10 * Math.sin(t * 0.7));
    for (const [n, f] of [['armL', 1], ['armR', -1], ['thighL', -1], ['thighR', 1]] as const) r.turn(n, 0.14 * f + 0.06 * p);
    for (const [n, f] of [['foreL', 1], ['foreR', -1], ['shinL', -1], ['shinR', 1]] as const) r.turn(n, -0.10 * f - 0.05 * p);
    if (run > 0.02) {
      r.lift('hips', 0.05 * run * Math.abs(Math.sin(step))); r.turn('head', 0.38 * run, 0, 0.05 * Math.sin(step));
      for (const [n, o] of [['armL', 0], ['armR', 2.6], ['thighL', 3.4], ['thighR', 0.8]] as const) r.turn(n, 0.42 * Math.sin(step + o) * run);
      for (const [n, o] of [['foreL', 0], ['foreR', 2.6], ['shinL', 3.4], ['shinR', 0.8]] as const) r.turn(n, 0.45 * Math.max(0, Math.cos(step + o)) * run * (n.startsWith('fore') ? 1 : -1));
    }
  },
  rear(r, { t, s, met }) { const w = 1 + 1.6 * Math.exp(-Math.max(0, met) * 0.8); r.turn('base', 0.10 * wave(t, 0.7, s), 0.10 * wave(t, 0.5, s), 0.09 * w * wave(t, 0.6, s * 2)); r.turn('mid', 0.12 * w * wave(t, 0.9, s + 1), 0.16 * wave(t, 0.55, s), 0.10 * w * wave(t, 0.8, s)); r.turn('head', 0.20 * w * wave(t, 1.3, s), 0.24 * wave(t, 0.8, s)); },
  snap(r, { t, s }) {
    const c = (t * 0.28 + s) % 1, open = c < 0.78 ? THREE.MathUtils.smoothstep(c, 0.08, 0.55) : 1 - THREE.MathUtils.smoothstep(c, 0.78, 0.80), k = (1 - open) * 0.46;
    r.turn('mid', 0.05 * wave(t, 0.8, s) + (1 - open) * 0.10, 0.08 * wave(t, 0.5, s)); r.turn('head', k); r.turn('jaw', -k);
  },
  wade(r, c) {
    const w = wave(c.t, 0.8, c.s); person(r, { ...c, tilt: c.tilt * 0.35 }, 0.12);
    // one long arm reaches out for you, the other hangs ready, and both open wide now and then
    const h = Math.max(now(c.t, 8, c.s), Math.exp(-Math.max(0, c.met - 1.2) * 0.7) * (c.met > 0 ? 1 : 0)); r.lift('hips', 0.12 * Math.sin(c.t * 0.7));
    r.turn('armL', -0.95 + 0.14 * w - 0.30 * h, -0.20 + 0.25 * h, -0.20 + 0.45 * h); r.turn('foreL', -0.75 - 0.15 * w + 0.35 * h); r.turn('handL', -0.35 * h); r.curl('L', 0.45 - 0.7 * h, 0.35 - 0.7 * h);
    r.turn('armR', -0.30 - 0.12 * w - 0.60 * h, 0.10 - 0.20 * h, 0.12 - 0.45 * h); r.turn('foreR', -0.95 + 0.15 * w + 0.35 * h); r.turn('handR', -0.35 * h); r.curl('R', 0.45 - 0.7 * h, 0.35 - 0.7 * h); r.turn('jaw', 0.08 + 0.26 * h);
  },  // ---------- only in the story ----------
  run(r, c) {
    const p = c.step, go = Math.min(1, c.pace / 2.5), w = Math.sin(p); person(r, { ...c, look: c.look * 0.3 }, 0.14 * go);
    r.lift('hips', (-0.05 + 0.05 * Math.abs(Math.cos(p))) * go); r.turn('hips', 0.10 * go, -0.16 * w * go, 0.05 * Math.cos(p) * go); r.turn('spine', 0.12 * go, 0.12 * w * go); r.turn('chest', 0.04 * go, 0.16 * w * go);
    for (const [n, o, d] of [['L', 0, 1], ['R', Math.PI, -1]] as const) {
      const q = Math.sin(p + o), up = Math.max(0, Math.cos(p + o));
      r.turn(`thigh${n}`, (-0.78 * q - 0.22) * go, 0.05 * d); r.turn(`shin${n}`, (0.25 + 1.30 * up ** 1.3 + 0.20 * Math.max(0, -q)) * go); r.turn(`foot${n}`, (0.14 * q - 0.22 * up) * go);
      r.turn(`arm${n}`, 0.72 * q * go, 0, 0.06 * d); r.turn(`fore${n}`, (-1.35 - 0.20 * q) * go); r.curl(n, 0.7, 0.5);
    }
  },
  /** Led away: wrists held together before the belt, head down. */
  captive(r, c) {
    const go = Math.min(1, c.pace / 0.6); ACTS.walk(r, { ...c, look: 0, tilt: 0, armed: false }); r.turn('neck', 0.20 + 0.03 * wave(c.t, 0.7, c.s)); r.turn('head', 0.24 + 0.04 * wave(c.t, 0.5, c.s), 0.10 * wave(c.t, 0.3, c.s)); r.turn('spine', 0.10 + 0.02 * go, 0.05 * Math.sin(c.step) * go);
    for (const n of ['L', 'R'] as const) { r.reach(n, { out: -0.30, up: -0.70, ahead: 0.42, elbow: [0.8, -0.4, -0.5], palm: -0.3 }); r.curl(n, 0.75, 0.55); }
  },
  /** Two quick punches and back to a guard, over and over. */
  punch(r, c) {
    const k = (c.t * 0.62 + c.s) % 1, hit = (at: number): number => { const d = k - at; return d < -0.07 || d > 0.20 ? 0 : d < 0 ? THREE.MathUtils.smoothstep(d, -0.07, 0) : 1 - THREE.MathUtils.smoothstep(d, 0.03, 0.20); }, l = hit(0.30), x = hit(0.46), sway = wave(c.t, 2.6, c.s);
    ACTS.ready(r, { ...c, look: 0, tilt: 0 }); r.lift('hips', -0.09 + 0.015 * sway); r.turn('hips', 0.04, 0.10 * sway - 0.30 * l + 0.50 * x); r.turn('chest', 0.04, -0.34 * l + 0.62 * x); r.turn('neck', 0, 0.18 * l - 0.30 * x); r.turn('head', 0.02, 0.26 * l - 0.44 * x);
    r.reach('L', { out: -0.12 - 0.05 * l, up: -0.10 + 0.13 * l, ahead: 0.55 + 0.43 * l, elbow: [0.45, -1, -0.2], palm: -0.45 }); r.reach('R', { out: -0.14 - 0.16 * x, up: -0.12 + 0.13 * x, ahead: 0.42 + 0.56 * x, elbow: [0.5, -0.8, -0.5], palm: -0.45 });
  },
  /** The Red King laughs at the question. */
  laugh(r, c) {
    const { t, s } = c, ha = Math.abs(Math.sin(t * 8.6)), swell = 0.75 + 0.25 * wave(t, 0.8, s); person(r, { ...c, tilt: 0 }, -0.10); onBelt(r, 'L', 0); onBelt(r, 'R', 0);
    r.turn('head', -0.10 * swell + 0.05 * ha, 0.10 * wave(t, 0.7, s)); r.turn('neck', -0.05 * swell); r.turn('chest', -0.13 * swell + 0.05 * ha, 0.05 * wave(t, 0.6, s)); r.turn('jaw', (0.23 + 0.16 * ha) * swell);
  },
  /** Something in the water has hold of him. */
  struggle(r, c) {
    const a = wave(c.t, 6.1, c.s), b = wave(c.t, 5.2, c.s + 2); person(r, { ...c, look: 0, tilt: 0 }, -0.10); r.turn('head', -0.42 + 0.08 * a, 0.25 * b); r.turn('neck', -0.16); r.turn('chest', -0.12, 0.22 * b, 0.10 * a); r.turn('jaw', 0.16 + 0.05 * a);
    r.reach('L', { out: 0.35 + 0.18 * b, up: 0.75 + 0.18 * a, ahead: 0.35, elbow: [1, -0.4, 0.2] }); r.reach('R', { out: 0.42 - 0.15 * a, up: 0.62 + 0.24 * b, ahead: 0.45, elbow: [1, -0.5, 0.1] }); r.curl('L', -0.2, -0.3); r.curl('R', -0.1, -0.3);
  },
  /** The dinosaur walking: hips over the standing leg, head level, tail swinging against the step. */
  prowl(r, c) {
    const p = c.step, go = Math.min(1, c.pace / 1), w = Math.sin(p); ACTS.hunter(r, { ...c, met: c.met });
    r.lift('hips', 0.05 * go * Math.cos(p * 2)); r.turn('hips', 0.02 * Math.cos(p * 2) * go, 0.07 * w * go, 0.045 * Math.cos(p) * go); r.turn('chest', -0.02 * Math.cos(p * 2) * go, -0.05 * w * go);
    for (const [n, o] of [['L', 0], ['R', Math.PI]] as const) { const q = Math.sin(p + o), up = Math.max(0, Math.cos(p + o)); r.turn(`thigh${n}`, (-0.36 * q - 0.10 * up) * go); r.turn(`shin${n}`, (0.10 * q + 0.42 * up) * go); r.turn(`foot${n}`, (0.26 * q - 0.40 * up) * go); }
    ['tail1', 'tail2', 'tail3', 'tail4'].forEach((n, i) => r.turn(n, 0.02 * wave(c.t, 0.8, c.s - i * 0.6), (0.10 + 0.02 * i) * Math.sin(p - 0.5 - i * 0.55) * go + 0.05 * wave(c.t, 0.6, c.s - i * 0.7)));
  },
  /** Arm and voice raised at something above. */
  shout(r, c) {
    const { t, s } = c, k = 0.5 + 0.5 * wave(t, 2.7, s), y = 0.5 + 0.5 * wave(t, 1.9, s + 1); person(r, { ...c, look: 0, tilt: 0 }, -0.08); r.turn('head', -0.36, 0.08 * wave(t, 0.8, s)); r.turn('neck', -0.18); r.turn('jaw', 0.10 + 0.22 * y); r.turn('chest', -0.12, 0.08 * wave(t, 1.4, s));
    if (c.armed) { r.turn('armR', -0.58, -0.10, -0.12); r.turn('foreR', -0.86); r.curl('R', 0.62, 0.42); r.reach('L', { out: 0.25, up: 0.70 + 0.22 * k, ahead: 0.30, elbow: [1, -0.3, 0.2] }); r.curl('L', 0.85, 0.65); } else { r.reach('R', { out: 0.25, up: 0.66 + 0.26 * k, ahead: 0.30, elbow: [1, -0.3, 0.2] }); r.curl('R', 0.85, 0.65); r.turn('armL', 0.10, 0, 0.14); r.turn('foreL', -0.55); r.curl('L', 0.8, 0.6); }
  },
  /** Bad news: the head goes down, the fists close. */
  grieve(r, c) {
    const b = wave(c.t, 1.6, c.s); person(r, { ...c, look: 0, tilt: 0 }, 0.06); r.turn('neck', 0.09 + 0.01 * b); r.turn('head', 0.13 + 0.02 * b, 0.05 * wave(c.t, 0.3, c.s)); r.turn('chest', 0.06 - 0.03 * b); r.turn('eyeL', 0.12); r.turn('eyeR', 0.12);
    r.turn('armL', 0.03, 0, 0.05); r.turn('armR', 0.03, 0, -0.05); r.turn('foreL', -0.18); r.turn('foreR', -0.18); r.curl('L', 0.85, 0.65); r.curl('R', 0.85, 0.65);
  },
  /** Looks far off, one hand at the belt. */
  think(r, c) { person(r, { ...c, tilt: 0 }, -0.02); r.turn('head', -0.08 + 0.03 * wave(c.t, 0.4, c.s), 0.10 * wave(c.t, 0.25, c.s)); onBelt(r, 'L', 0); r.turn('armR', 0.04, 0, -0.04); r.turn('foreR', -0.14); r.curl('R', 0.5, 0.35); },
};
