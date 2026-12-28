import * as THREE from 'three';
import { STORY } from '../../config';
import type { Pose } from '../../engine/dive';
import type { Film, Frame } from '../index';
import type { loadCast, Role } from './cast';
import { FORMED, GAMMA } from './castlook';
import { MOMENT_AT, rampAt, ROCK, type XZ } from './layout';
import type { Extra, GreenlandScene } from './scene';
import { ARENA, type Sets } from './sets';

/**
 * How each picture of the story looks: camera, light, who is there and what they do. The words are in stories/greenland.json.
 * Points are x, height above the ground, z. Our own staging and angles, never a copy of a page.
 */
type V3 = readonly [number, number, number];
type Ramp = readonly [from: number, to: number, start: number, seconds: number];
interface Take {
  /** Where the camera is and what it looks at, at the start and at the end. */ eye: readonly [V3, V3]; look: readonly [V3, V3]; fov: number | readonly [number, number];
  cast?: readonly Role[]; /** Sets the clock people's habits run on: bulls crash at 8.3. */ clock?: number;
  focus?: XZ; mood?: Parameters<GreenlandScene['mood']>[0]; /** Opens the lens a little for shady places. */ light?: number; /** Colour of the light people take shape from, or fade into. */ formed?: string; gel?: readonly [number, number, number]; /** Heights are above the sea, not the ground. */ high?: boolean;
  /** Told as a drawn picture: the hardest moments. */ ink?: number; thors?: boolean; arena?: boolean; beam?: { at: XZ; up: Ramp; down: Ramp };
  /** Big things that are out of sight here, so a phone needn't draw them. */ without?: readonly ('buildings' | 'skulls')[];
  /** Turns the picture a little for screens taller than wide. */ tall?: { eye?: readonly [V3, V3]; look?: readonly [V3, V3]; fov?: number; without?: readonly ('buildings' | 'skulls')[] };
}
const from = (id: string) => { const [x, z] = MOMENT_AT[id]!; return { p: (dx: number, h: number, dz: number): V3 => [x + dx, h, z + dz], g: (dx: number, dz: number): XZ => [x + dx, z + dz] }; };
type Near = ReturnType<typeof from>;
/** On the ramp round the red rock: degrees, and metres toward the rock from its middle line. */
const ramp = (deg: number, by = 0): XZ => { const [x, z] = rampAt(deg), k = 1 - by / Math.hypot(x - ROCK[0], z - ROCK[1]); return [ROCK[0] + (x - ROCK[0]) * k, ROCK[1] + (z - ROCK[1]) * k]; };
const up = ([x, z]: XZ, h: number): V3 => [x, h, z], at = up;
const A = { p: (dx: number, h: number, dz: number): V3 => [ARENA[0] + dx, h, ARENA[1] + dz], g: (dx: number, dz: number): XZ => [ARENA[0] + dx, ARENA[1] + dz] };
const [M, D, R, K, N, W] = ['arrival', 'doc_green', 'river', 'skull_wall', 'mines', 'two_steves'].map((n) => from(n)) as [Near, Near, Near, Near, Near, Near];
const steve = (o: Omit<Role, 'model'>): Role => ({ model: 'gladiator', ...o }), dino = (o: Omit<Role, 'model'>): Role => ({ model: 'dinosaur', pose: 'hunter', ...o }), doc = (o: Omit<Role, 'model'>): Role => ({ model: 'doc_green', ...o }), king = (o: Omit<Role, 'model'>): Role => ({ model: 'red_king', ...o }), hulk = (n: number, o: Omit<Role, 'model' | 'n'>): Role => ({ model: 'hulk', n, ...o });
const KING = ramp(57, 2.1), FACE = ramp(49.5, 0.4), OFFER = ramp(131, 2.1), ASKED = ramp(124.5, 0.6);

export const TAKES: Record<string, Take> = {
  // ---------- 1 the Thors visit
  'thors/land': { high: true, eye: [[-250, 190, 430], [-96, 74, 262]], look: [[60, 0, -40], [215, 34, -190]], fov: [50, 46] },
  'thors/thors': { eye: [N.p(-6, 1.7, 13), N.p(-4, 1.8, 11)], look: [[258, 19, -256], [262, 27, -260]], fov: [60, 54], thors: true, focus: N.g(1, 7), cast: [
    hulk(0, { at: N.g(-2.2, 6.2), to: ROCK, pose: 'shout' }), hulk(2, { at: N.g(2.0, 9.4), to: ROCK, pose: 'shout' }), hulk(3, { at: N.g(2.4, 3.2), to: ROCK, pose: 'shout' }), hulk(6, { at: N.g(7.2, 6.0), to: ROCK, pose: 'shout' })] },
  'thors/hold': { high: true, eye: [[196, 74, -196], [206, 92, -204]], look: [[285, 128, -285], [285, 134, -285]], fov: [54, 48], thors: true },
  // ---------- 2 a gladiator arrives
  'arrival/arena': { without: ['buildings', 'skulls'], arena: true, light: 1.3, eye: [A.p(-8.8, 0.8, 7.4), A.p(-5.6, 1.1, 4.8)], look: [A.p(5, 4.0, -5), A.p(3.4, 2.9, -3.6)], fov: [56, 46], focus: ARENA, mood: { sky: 1.9, strength: 1.3 }, cast: [steve({ at: A.g(-0.8, 0.6), to: A.g(-6.8, 4.6), pose: 'punch' }), dino({ at: A.g(3.2, -7.4), to: A.g(-4.5, 4.4), roar: 1.4 })] },
  'arrival/order': { without: ['buildings', 'skulls'], arena: true, eye: [A.p(-6.9, 1.45, -6.6), A.p(-8.0, 1.6, -7.9)], look: [A.p(-10.2, 1.60, -9.6), A.p(-10.2, 1.72, -9.6)], fov: [40, 30], focus: A.g(-10, -9), mood: { sun: '#7dffb0', strength: 2, sky: 2.6 }, gel: [0.46, 1.05, 0.58], cast: [steve({ at: A.g(-10.2, -9.6), to: A.g(-6.4, -7.4), pose: 'think' })] },
  'arrival/portal': { eye: [M.p(7.2, 1.3, 7.4), M.p(5.6, 1.5, 5.8)], look: [M.p(-1.5, 3.0, -4), M.p(-1.2, 2.5, -3.6)], fov: [52, 46], beam: { at: M.g(-1.0, -3.0), up: [0, 1, 0, 1.4], down: [1, 0, 3.8, 2.2] }, cast: [steve({ at: M.g(0.9, -0.6), to: M.g(6, 6), pose: 'think', form: [0, 1, 1.4, 1.8] }), dino({ at: M.g(-3.6, -6), to: M.g(4.5, 2.8), form: [0, 1, 1.7, 2.0], roar: 4.6 })], formed: '#ffb45a' },
  'arrival/worms': { eye: [M.p(-8.4, 1.5, 4.6), M.p(-7, 1.7, 3.8)], look: [M.p(9, 2.2, -3.6), M.p(9, 2.4, -3.6)], fov: [50, 46], cast: [steve({ at: M.g(-2.6, 0.6), to: M.g(12, -4), pose: 'ready' }), dino({ at: M.g(-3.4, -8.6), to: M.g(12, -3.5), roar: 2 }), { model: 'worm', at: M.g(8.6, -4), to: M.g(-2, 0), pose: 'rear', rise: 0.5 }, { model: 'worm', n: 1, at: M.g(11, 2.6), to: M.g(-2, 0.4), pose: 'rear', rise: 0.5 }] },
  // ---------- 3 Doc Green
  'doc_green/meet': { without: ['buildings', 'skulls'], light: 1.5, mood: { sky: 1.5 }, eye: [D.p(0.2, 1.55, 5.4), D.p(-0.6, 1.6, 4.0)], look: [D.p(-4.0, 1.8, -3.6), D.p(-3.6, 1.9, -2.4)], fov: [46, 38], cast: [doc({ at: D.g(-6.0, -7.6), to: D.g(0, 3.4), pose: 'walk', go: D.g(-3.0, -1.2), pace: 1.3 }), steve({ at: D.g(0.4, 1.8), to: D.g(-3.6, -2.8), pose: 'ready' })] },
  'doc_green/guide': { without: ['buildings', 'skulls'], light: 1.45, mood: { sky: 1.5 }, eye: [D.p(-1.9, 1.8, 1.0), D.p(-2.4, 1.9, 0.2)], look: [D.p(-4.5, 1.95, -3.0), D.p(-4.4, 2.0, -3.0)], fov: [48, 42], cast: [doc({ at: D.g(-4.2, -2.8), to: D.g(-0.6, 1.0), pose: 'point' }), steve({ at: D.g(-6.1, -2.5), to: D.g(-3.4, -1.6), pose: 'listen', eyes: D.g(-4.2, -2.8) })] },
  'doc_green/set_out': { tall: { fov: 58 }, without: ['buildings', 'skulls'], light: 1.4, mood: { sky: 1.4 }, eye: [D.p(2.0, 1.6, 4.4), D.p(1.4, 2.0, 3.4)], look: [D.p(-7, 2.4, -7), D.p(-12, 2.6, -13)], fov: [52, 44], cast: [steve({ at: D.g(-0.9, 0.2), pose: 'walk', go: D.g(-14.4, -15.4), pace: 1.35 }), doc({ at: D.g(-2.5, 1.0), pose: 'walk', go: D.g(-15.9, -14.6), pace: 1.35 }), dino({ at: D.g(0.4, -6.2), pose: 'prowl', go: D.g(-11.8, -20.4), pace: 1.35 })] },
  // ---------- 4 the jungle road
  'river/path': { without: ['buildings', 'skulls'], light: 1.3, eye: [R.p(-1.2, 1.35, -12.6), R.p(-1.5, 1.45, -11.6)], look: [R.p(-0.6, 2.0, -2), R.p(-0.8, 1.9, -4)], fov: [44, 42], mood: { sky: 1.4 }, cast: [steve({ at: R.g(0.9, 1.6), pose: 'walk', go: R.g(0.1, -12), pace: 1.3 }), doc({ at: R.g(-1.5, 0.2), pose: 'walk', go: R.g(-2.2, -14), pace: 1.3 }), dino({ at: R.g(-0.2, 9), pose: 'prowl', go: R.g(-0.9, -5), pace: 1.3 })] },
  'river/plant': { without: ['buildings', 'skulls'], light: 1.15, eye: [R.p(1.2, 1.35, -0.8), R.p(1.6, 1.4, -1.6)], look: [R.p(4.7, 1.55, -6.0), R.p(4.7, 1.6, -6.4)], fov: [56, 50], mood: { sky: 1.6 }, clock: 2.2, cast: [{ model: 'snapper' }, doc({ n: 1, at: R.g(3.7, -8.2), to: R.g(5.2, -5.4), pose: 'ready' })] },
  'river/bulls': { tall: { eye: [R.p(16.6, 2.0, 20.4), R.p(17.6, 2.0, 18.8)], fov: 60 }, without: ['buildings', 'skulls'], light: 1.5, eye: [R.p(18.2, 1.7, 16.4), R.p(19.2, 1.7, 14.8)], look: [R.p(20.0, 1.5, 6.9), R.p(20.0, 1.5, 6.9)], fov: [54, 46], mood: { sky: 1.6 }, clock: 5.3, cast: [{ model: 'bull' }, { model: 'bull', n: 1 }] },
  // ---------- 5 the thing in the lake
  'sea_hulk/lake': { high: true, eye: [[-116, 44, -16], [-134, 36, -30]], look: [[-214, 0, -66], [-210, 0, -62]], fov: [46, 44] },
  'sea_hulk/rise': { high: true, eye: [[-175.6, 1.1, -44.6], [-176.6, 1.25, -45.8]], look: [[-186.5, 2.9, -56], [-185.6, 2.2, -55]], fov: [48, 38], cast: [{ model: 'sea_giant', at: [-188, -57], to: [-177, -46], rise: 0.4 }, steve({ at: [-182.2, -52.2], to: [-176, -45], pose: 'struggle', lift: [-0.8, -2.7, 3.0, 2.4] })] },
  'sea_hulk/save': { tall: { fov: 64 }, without: ['buildings', 'skulls'], high: true, eye: [[-179.5, 1.7, -37.4], [-179.0, 1.9, -39]], look: [[-179, 3.0, -52], [-180, 2.6, -53]], fov: [54, 48], cast: [{ model: 'sea_giant', at: [-185.5, -53.5], to: [-172, -49], lift: [-2.0, -8.8, 3.0, 2.4] }, dino({ n: 1, at: [-166.8, -49.4], pose: 'prowl', go: [-175.6, -51.6], pace: 3.4, roar: 0.8 })] },
  'sea_hulk/inland': { without: ['buildings', 'skulls'], light: 1.4, mood: { sky: 1.5 }, eye: [[-159.8, 1.9, -50.6], [-160.8, 1.9, -50.9]], look: [[-170, 1.4, -51.4], [-170, 1.4, -51.4]], fov: [48, 42], cast: [doc({ at: [-165.6, -49.4], to: [-180, -55], pose: 'think' }), steve({ at: [-164.2, -52.2], to: [-180, -55], pose: 'listen', eyes: [-165.6, -49.4] })] },
  // ---------- 6 the wall of skulls
  'skull_wall/choice': { eye: [[-121.6, 1.7, -101.8], [-120.8, 1.8, -101.2]], look: [[-100, 7, -88], [-100, 8, -88]], fov: [50, 44], cast: [doc({ at: [-115.2, -99.4], to: [-98, -86], pose: 'point' }), steve({ at: [-116.4, -96.6], to: [-100, -88], pose: 'listen', eyes: [-115.2, -99.4] })] },
  'skull_wall/wall': { tall: { without: ['buildings'] }, eye: [K.p(-34, 1.7, -4), K.p(-22, 1.7, -3)], look: [K.p(-27, 1.8, -14), K.p(-14, 1.7, -12)], fov: [50, 48], cast: [steve({ at: K.g(-29.5, -9.4), pose: 'walk', go: K.g(-13, -8), pace: 1.5 }), doc({ at: K.g(-32.4, -9.0), pose: 'walk', go: K.g(-15.4, -7.8), pace: 1.5 }), dino({ at: K.g(-41, -8), pose: 'prowl', go: K.g(-23, -6.4), pace: 1.5 })] },
  'skull_wall/storm': { eye: [K.p(-9, 1.5, 1.6), K.p(-8, 1.6, 1.2)], look: [K.p(6, 2.0, -3), K.p(6, 2.0, -3)], fov: [46, 42], mood: { haze: 62, strength: 0.5, sky: 0.8 }, gel: [1.05, 0.88, 0.70], cast: [steve({ at: K.g(-5.2, 0.4), to: K.g(8, -3), pose: 'ready' }), hulk(0, { at: K.g(13, -4.2), pose: 'walk', go: K.g(1.4, -2.6), pace: 1.1 }), hulk(1, { at: K.g(15.5, 1.4), pose: 'walk', go: K.g(3.4, 1.2), pace: 1.1 }), hulk(2, { at: K.g(18, -8), pose: 'walk', go: K.g(5, -5.6), pace: 1.1 }), hulk(3, { at: K.g(20, -1.6), pose: 'walk', go: K.g(7, -1.2), pace: 1.1 })] },
  'skull_wall/caught': { tall: { without: ['buildings'] }, eye: [K.p(5.2, 1.0, 5.2), K.p(4.0, 1.2, 5.6)], look: [K.p(-0.4, 1.7, -0.6), K.p(-0.4, 1.7, -0.6)], fov: [48, 42], mood: { haze: 26, strength: 0.6, sky: 0.9 }, gel: [1.0, 0.90, 0.78], cast: [steve({ at: K.g(0, 0), to: K.g(4, 4.4), pose: 'captive' }), hulk(0, { at: K.g(-2.4, 0.8), to: K.g(0.2, 0.3), pose: 'spear', eyes: K.g(0, 0) }), hulk(1, { at: K.g(2.3, -1.6), to: K.g(0, 0.2), pose: 'spear', eyes: K.g(0, 0) }), hulk(2, { at: K.g(-1.0, -3.0), to: K.g(0.4, 0), pose: 'spear' }), hulk(3, { at: K.g(-4.6, -2.4), to: K.g(0, 0), pose: 'stand' })] },
  // ---------- 7 carried into the mud
  'mines/captive': { without: ['skulls'], eye: [N.p(7.6, 1.35, -5.0), N.p(6.4, 1.5, -4.4)], look: [N.p(-5, 1.8, -2.8), N.p(-2.4, 1.75, -2.8)], fov: [38, 36], light: 1.1, mood: { sky: 1.4 }, cast: [steve({ at: N.g(-6.6, -3), pose: 'captive', go: N.g(4.6, -3.6), pace: 1.05 }), hulk(0, { at: N.g(-7.6, -5.4), pose: 'walk', go: N.g(3.4, -6), pace: 1.05 }), hulk(1, { at: N.g(-8, -0.6), pose: 'walk', go: N.g(3, -1.2), pace: 1.05 }), hulk(2, { at: N.g(-10.2, -3.2), pose: 'walk', go: N.g(0.6, -3.8), pace: 1.05 })] },
  'mines/haul': { without: ['skulls'], eye: [N.p(2.0, 1.2, 9.6), N.p(3.0, 1.3, 9.0)], look: [N.p(7.4, 1.4, 3.6), N.p(7.6, 1.5, 3.8)], fov: [48, 42], cast: [hulk(4, {}), hulk(5, {}), hulk(6, { at: N.g(9.4, 7.4), to: N.g(5, 3.4), pose: 'spear' })] },
  'mines/free': { without: ['skulls'], eye: [N.p(3.6, 1.2, -11.6), N.p(3.0, 1.3, -11.0)], look: [N.p(13, 1.8, -12), N.p(10, 1.7, -11.6)], fov: [42, 40], cast: [steve({ at: N.g(18, -13.0), pose: 'run', go: N.g(4.8, -12.6), pace: 3.6 }), doc({ at: N.g(20.4, -11.2), pose: 'run', go: N.g(6.8, -9.8), pace: 3.6 })] },
  'mines/castle': { without: ['skulls'], high: true, eye: [[204, 22, -194], [212, 46, -202]], look: [[285, 62, -285], [285, 78, -285]], fov: [50, 46] },
  // ---------- 8 the Red King
  'throne/climb': { light: 1.35, mood: { sky: 1.4 }, eye: [up(ramp(40.6, 1.6), 1.7), up(ramp(41.4, 1.6), 1.9)], look: [up(ramp(26, -1.5), 0.2), up(ramp(28, -1), 0.4)], fov: [48, 46], cast: [steve({ at: ramp(29.5, 1.0), pose: 'run', go: ramp(39, 0.2), pace: 2.2 }), dino({ at: ramp(17, -3), to: ramp(9, -5), roar: 1.2 }), hulk(0, { at: ramp(11.4, -2), to: ramp(17, -3), pose: 'spear' }), hulk(2, { at: ramp(12, -6.4), to: ramp(17, -3), pose: 'shout' })] },
  'throne/demand': { tall: { eye: [up(ramp(46.0, -3.4), 2.6), up(ramp(46.5, -3.2), 2.6)], fov: 46 }, without: ['buildings', 'skulls'], light: 1.3, mood: { sky: 1.7 }, eye: [up(ramp(46.2, -2.4), 2.3), up(ramp(46.8, -2.2), 2.3)], look: [up(KING, 1.62), up(KING, 1.72)], fov: [35, 28], cast: [king({ at: KING, to: FACE, pose: 'rule', eyes: FACE }), steve({ at: FACE, to: KING, pose: 'ready' })] },
  'throne/laugh': { without: ['buildings', 'skulls'], light: 1.4, mood: { sky: 2.0 }, eye: [up(ramp(53.0, 0.7), 3.6), up(ramp(53.7, 1.0), 3.5)], look: [up(KING, 2.3), up(KING, 2.45)], fov: [40, 32], cast: [king({ at: KING, to: ramp(51, 0.3), pose: 'laugh' })] },
  'throne/news': { without: ['buildings', 'skulls'], eye: [up(ramp(51.7, 0.9), 0.55), up(ramp(53.0, 1.2), 0.75)], look: [up(FACE, 1.62), up(FACE, 1.45)], fov: [36, 44], light: 1.1, mood: { strength: 0.8, sky: 1.4 }, gel: [0.84, 0.90, 1.0], cast: [steve({ at: FACE, to: ramp(54, 1.4), pose: 'grieve' })] },
  // ---------- 9 the offer
  'offer/blame': { high: true, eye: [at(ramp(136, 6.6), 68.4), at(ramp(135.2, 6.0), 68.5)], look: [at(ramp(122, -14), 65.6), at(ramp(120, -14), 66.2)], fov: [48, 44], light: 1.1, mood: { sky: 1.4 }, cast: [king({ n: 1, at: ramp(130.6, 2.0), to: ramp(121, -14), pose: 'think' })] },
  'offer/join': { without: ['skulls'], light: 1.3, mood: { sky: 1.9 }, eye: [up(ramp(124.0, -0.6), 2.6), up(ramp(125.2, -0.2), 2.5)], look: [up(ramp(132, 2.8), 1.9), up(ramp(131.6, 2.5), 2.0)], fov: [50, 44], cast: [king({ n: 1, at: OFFER, to: ramp(125, 0.3), pose: 'offer', eyes: ASKED }), hulk(0, { at: ramp(130.9, 5.2), to: ASKED, pose: 'spear' }), hulk(2, { at: ramp(128.9, 6.4), to: ASKED, pose: 'spear' }), hulk(3, { at: ramp(134.2, 4.0), to: ASKED, pose: 'stand' })] },
  'offer/revenge': { eye: [up(ramp(126.9, 0.9), 0.75), up(ramp(126.3, 0.8), 0.9)], look: [up(ASKED, 1.66), up(ASKED, 1.68)], fov: [40, 30], mood: { sky: 1.4 }, cast: [steve({ at: ASKED, to: OFFER, pose: 'grieve' })] },
  'offer/strike': { without: ['skulls'], ink: 1, eye: [up(ramp(128.4, -3.0), 1.3), up(ramp(128.2, -3.6), 1.4)], look: [up(ramp(128, 1.4), 1.8), up(ramp(128, 1.4), 1.7)], fov: [54, 52], gel: [1.05, 0.92, 0.84], formed: '#ff7a3c', cast: [steve({ at: ASKED, pose: 'run', go: ramp(128.4, 1.4), pace: 3.4 }), king({ n: 1, at: OFFER, to: ASKED, pose: 'ready', form: [1, 0, 1.5, 2.2] })] },
  // ---------- 10 who Doc Green was
  'two_steves/claim': { without: ['skulls'], light: 1.5, mood: { sky: 1.7 }, eye: [W.p(-1.0, 1.2, 1.4), W.p(-1.8, 1.3, 0.6)], look: [W.p(-5.0, 2.0, -3.6), W.p(-4.9, 2.05, -3.6)], fov: [50, 44], cast: [doc({ n: 2, at: W.g(-5.2, -3.6), to: W.g(1, 2), pose: 'point' })] },
  'two_steves/change': { without: ['skulls'], light: 1.5, mood: { sky: 1.7 }, eye: [W.p(-2.0, 1.6, 0.4), W.p(-3.2, 1.6, -1.0)], look: [W.p(-5.2, 1.85, -3.6), W.p(-5.2, 1.65, -3.6)], fov: [44, 38], cast: [doc({ n: 2, at: W.g(-5.2, -3.6), to: W.g(0, 2), pose: 'grieve', form: [1, 0, 1.6, 3.4] }), steve({ n: 3, at: W.g(-5.2, -3.6), to: W.g(0, 2), pose: 'think', form: [0, 1, 1.8, 2.6] })] },
  'two_steves/last_fight': { without: ['skulls'], ink: 1, light: 1.4, mood: { sky: 1.6 }, eye: [W.p(0.2, 1.4, 1.8), W.p(0.6, 2.4, 3.0)], look: [W.p(-2.2, 1.6, -4.4), W.p(-1.8, 1.6, -5)], fov: [50, 54], cast: [steve({ n: 2, at: W.g(-0.5, -3.4), to: W.g(-5.2, -3.6), pose: 'punch' }), steve({ n: 3, at: W.g(-2.8, -3.6), to: W.g(0, -3.4), pose: 'ready', form: [1, 0, 1.8, 2] }), hulk(0, { at: W.g(-7.6, -5.6), to: W.g(-1, -3), pose: 'spear' }), hulk(2, { at: W.g(-5.6, -7.4), to: W.g(-1, -3), pose: 'spear' }), hulk(3, { at: W.g(-3.2, -8.4), to: W.g(-1, -3), pose: 'stand' }), hulk(7, { at: W.g(-0.4, -8.8), to: W.g(-1, -3), pose: 'stand' }), hulk(8, { at: W.g(2.4, -8.2), to: W.g(-1, -3), pose: 'stand' })] },
  'two_steves/away': { tall: { look: [[84, 2.6, -226], [80, 4.6, -226]], fov: 56 }, eye: [[116, 1.4, -219], [117.5, 3.4, -218.4]], look: [[84, 2.6, -221], [80, 4.6, -221]], fov: [44, 48], cast: [steve({ at: [108, -220.6], pose: 'walk', go: [70, -222.4], pace: 1.35 }), dino({ at: [104.5, -225.4], pose: 'prowl', go: [66, -226], pace: 1.35 })] },
};

/** People look right at a picture 16 wide and 9 high. On a tall phone the camera opens up, so the same people still fit. */
export function openUp(fov: number, aspect: number): number {
  const t = Math.tan((fov * Math.PI) / 360), wide = t * (16 / 9) * 0.60;
  return Math.min(78, (Math.atan(Math.max(t, wide / aspect)) * 360) / Math.PI);
}

export function makeFilm(land: GreenlandScene, cast: Awaited<ReturnType<typeof loadCast>>, thors: Extra & { told: boolean | null }, sets: Sets, plants: readonly THREE.Object3D[], props: readonly Extra[]): Film {
  const F = land.shared.field, a = new THREE.Vector3(), b = new THREE.Vector3(), focus = new THREE.Vector3();
  let take: Take = TAKES['thors/land']!, opens = false;
  const big = props.map((e) => e.object).filter((o) => o.name), leave = (names: readonly string[] = []): void => { for (const o of big) o.visible = !names.includes(o.name); };
  const put = (p: V3, out: THREE.Vector3): THREE.Vector3 => out.set(p[0], take.high ? p[1] : Math.max(0, F.at(p[0], p[2])) + p[1], p[2]);
  const ease = (k: number): number => k * k * (3 - 2 * k) * 0.55 + k * 0.45, along = (r: Ramp, t: number): number => THREE.MathUtils.lerp(r[0], r[1], THREE.MathUtils.smoothstep(t, r[2], r[2] + r[3]));
  const gel: [number, number, number] = [1, 1, 1], frame: Frame = { ink: 0, gel, focus };
  return {
    pictures: Object.keys(TAKES),
    cut(chapter, shot, first) {
      const t = TAKES[`${chapter}/${shot}`];
      if (!t) throw new Error(`No picture for ${chapter}/${shot} in film.ts`);
      take = t; opens = first; cast.direct(t.cast ?? [], t.clock); thors.told = !!t.thors; land.mood(t.mood); sets.arena(!!t.arena); sets.beam(null); for (const p of plants) p.visible = !t.arena; FORMED.value.set(t.formed ?? GAMMA);
    },
    frame(k, at, aspect, calm, out: Pose) {
      const t = take, e = calm ? 0.65 : ease(k), tall = aspect < 1 ? t.tall : undefined, eye = tall?.eye ?? t.eye, look = tall?.look ?? t.look, fov = typeof t.fov === 'number' ? t.fov : THREE.MathUtils.lerp(t.fov[0], t.fov[1], e);
      leave(tall?.without ?? t.without);
      out.position.lerpVectors(put(eye[0], a), put(eye[1], b), e);
      if (!t.high) out.position.y = Math.max(out.position.y, Math.max(0, F.at(out.position.x, out.position.z)) + 0.5);
      out.look.lerpVectors(put(look[0], a), put(look[1], b), e);
      if (!calm) { out.position.x += 0.02 * Math.sin(at * 0.9); out.position.y += 0.012 * Math.sin(at * 1.3 + 1); } // a camera held by hand, only just
      out.fov = openUp(tall?.fov ?? fov, aspect);
      if (t.focus) focus.set(t.focus[0], F.at(...t.focus), t.focus[1]); else { a.copy(out.look).sub(out.position); focus.copy(out.position).addScaledVector(a.normalize(), Math.min(14, out.look.distanceTo(out.position))); }
      if (t.beam) sets.beam(t.beam.at, along(t.beam.up, at) * along(t.beam.down, at));
      // each chapter opens as a drawing that comes to life
      frame.ink = t.ink ?? (opens && !calm ? 1 - THREE.MathUtils.smoothstep(at, 0.7, 0.7 + STORY.ink) : 0); const g = t.gel ?? [1, 1, 1], l = t.light ?? 1; gel[0] = g[0] * l; gel[1] = g[1] * l; gel[2] = g[2] * l;
      return frame;
    },
    stop() { leave(); cast.direct(null); thors.told = null; land.mood(); sets.arena(false); sets.beam(null); for (const p of plants) p.visible = true; FORMED.value.set(GAMMA); },
  };
}
