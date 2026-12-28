import { distanceToPath, MOMENT_AT, rampAt, ROCK, type XZ } from './layout';

/** Who stands where. App design: the places come from the story's order in data/, the exact spots are ours. */
export type Pose = 'stand' | 'ready' | 'point' | 'spear' | 'haul' | 'rule' | 'hunter' | 'butt' | 'rear' | 'snap' | 'wade' | 'listen' | 'walk' | 'offer'
  /** Only in the story: */ | 'run' | 'captive' | 'punch' | 'laugh' | 'struggle' | 'prowl' | 'shout' | 'grieve' | 'think';
export interface Stand {
  model: 'hulk' | 'gladiator' | 'red_king' | 'doc_green' | 'sea_giant' | 'dinosaur' | 'bull' | 'worm' | 'snapper';
  /** `character:id` or `life:name`, looked up in data/. */
  who: string; at: XZ; /** Looks toward this point. */ to: XZ; pose: Pose;
  size?: number; /** Skin colour for the many-coloured Hulks: "Hulks of several colours", "Green, grey, brown and red". */ tint?: string;
  /** Height of the feet above the ground, or of the water line for swimmers. */ lift?: number; radius?: number;
  /** How near you must be to read the name, when it isn't just a few steps. */ reach?: number;
  /** Walks between `at` and here, and back. */ beat?: XZ;
  /** Carries a spear. */ spear?: boolean;
}
const off = (id: string, dx: number, dz: number): XZ => [MOMENT_AT[id]![0] + dx, MOMENT_AT[id]![1] + dz];
const GREY = '#666862', BROWN = '#6a5240', RED = '#754236';
/** Beside the ramp's middle line, on the rock's side, so the road stays open. */
const beside = (deg: number, by: number): XZ => { const [x, z] = rampAt(deg), k = 1 - by / Math.hypot(x - ROCK[0], z - ROCK[1]); return [ROCK[0] + (x - ROCK[0]) * k, ROCK[1] + (z - ROCK[1]) * k]; };
const king = beside(57, 2.1), kingTo = rampAt(46), offer = beside(131, 2.1);

export const CAST: Stand[] = [
  { model: 'gladiator', who: 'character:steve_rogers', at: off('arrival', -4.4, -3.2), to: off('arrival', 9, -10), pose: 'ready' },
  { model: 'dinosaur', who: 'character:devil_dinosaur', at: off('arrival', 1.5, -13.5), to: off('arrival', 14, -4), pose: 'hunter', radius: 1.6 },
  { model: 'worm', who: 'life:Gamma worms', at: off('arrival', 13, -5.5), to: off('arrival', 0, -6), pose: 'rear', radius: 1.2 },
  { model: 'worm', who: 'life:Gamma worms', at: off('arrival', 17, 4), to: off('arrival', -2, 0), pose: 'rear', size: 0.72, radius: 0.9 },
  { model: 'doc_green', who: 'character:doc_green', at: off('doc_green', -4.2, -2.8), to: off('doc_green', 2, 6), pose: 'point' },
  { model: 'gladiator', who: 'character:steve_rogers', at: off('doc_green', 4.6, -3.4), to: off('doc_green', -4.2, -2.8), pose: 'listen' },
  { model: 'snapper', who: 'life:Hulk-eater plant', at: off('river', 5.4, -5.2), to: off('river', 0, 0), pose: 'snap', size: 1.25, radius: 0.9 },
  { model: 'doc_green', who: 'character:doc_green', at: off('river', 3.2, -10.5), to: off('river', 5.4, -5.2), pose: 'stand' },
  { model: 'bull', who: 'life:Bull Hulks', at: off('river', 17.0, 6.6), to: off('river', 23.4, 7.4), pose: 'butt', radius: 1.8 },
  { model: 'bull', who: 'life:Bull Hulks', at: off('river', 22.6, 7.3), to: off('river', 16.2, 6.5), pose: 'butt', size: 0.94, radius: 1.8 },
  { model: 'sea_giant', who: 'life:Sea Hulk', at: [-175, -54.3], to: MOMENT_AT.sea_hulk!, pose: 'wade', lift: -2.0, size: 1.75, reach: 34 },
  { model: 'dinosaur', who: 'character:devil_dinosaur', at: off('sea_hulk', -7.5, 11.5), to: [-175, -54.3], pose: 'hunter', radius: 1.6 },
  { model: 'hulk', who: 'life:Tribal Hulks', at: off('skull_wall', 7.5, -6.5), to: off('skull_wall', 0, 0), pose: 'spear', spear: true },
  { model: 'hulk', who: 'life:Tribal Hulks', at: off('skull_wall', -5.5, -8.2), to: off('skull_wall', 1, 0), pose: 'walk', spear: true, beat: off('skull_wall', -17.5, -8.2), tint: GREY, size: 1.05 },
  { model: 'hulk', who: 'life:Tribal Hulks', at: off('skull_wall', 1.4, -11.5), to: off('skull_wall', 0, 0), pose: 'spear', spear: true, tint: RED, size: 0.95 },
  { model: 'hulk', who: 'life:Tribal Hulks', at: off('skull_wall', -9.5, 4.5), to: off('skull_wall', 0, 0), pose: 'stand', tint: BROWN },
  { model: 'gladiator', who: 'character:steve_rogers', at: off('skull_wall', 3.2, -3.6), to: off('skull_wall', 1.4, -11.5), pose: 'ready' },
  { model: 'hulk', who: 'life:People of the Mud Kingdom', at: off('mines', 5.8, 4.6), to: off('mines', -2, 9), pose: 'haul', tint: BROWN, size: 0.96 },
  { model: 'hulk', who: 'life:People of the Mud Kingdom', at: off('mines', 9.6, 1.6), to: off('mines', 1, 7), pose: 'haul', tint: GREY },
  { model: 'hulk', who: 'life:People of the Mud Kingdom', at: off('mines', 7.8, 7.4), to: off('mines', 5, 3), pose: 'spear', spear: true, tint: RED, size: 1.06 },
  { model: 'hulk', who: 'life:People of the Mud Kingdom', at: [236, -200], to: [226, -206], pose: 'walk', beat: [242, -189.6] },
  { model: 'hulk', who: 'life:People of the Mud Kingdom', at: [214.5, -199.5], to: [222, -207], pose: 'walk', beat: [203.2, -195.4], tint: BROWN, size: 0.93 },
  { model: 'red_king', who: 'character:red_king', at: king, to: kingTo, pose: 'rule' },
  { model: 'red_king', who: 'character:red_king', at: offer, to: rampAt(122), pose: 'offer' },
  { model: 'doc_green', who: 'character:doc_green', at: off('two_steves', -5.2, -3.6), to: off('two_steves', 1, 2), pose: 'point' },
  { model: 'gladiator', who: 'character:steve_rogers', at: off('two_steves', 4.4, -4.4), to: off('two_steves', -5.2, -3.6), pose: 'ready' },
];

const SIGHT = CAST.map((c) => {
  const from = Object.values(MOMENT_AT).reduce((a, b) => (Math.hypot(b[0] - c.at[0], b[1] - c.at[1]) < Math.hypot(a[0] - c.at[0], a[1] - c.at[1]) ? b : a));
  const wide = 1.6 + (c.radius ?? 0.65) + (c.lift === undefined ? 0 : 2.5);
  return [{ path: [from, c.at], wide }, ...(c.beat ? [{ path: [c.at, c.beat], wide }] : [])];
}).flat();
/** Trees keep out of the way between a story stop and whoever stands there, and off the paths people walk. */
export const hides = (x: number, z: number): boolean => SIGHT.some((s) => distanceToPath(x, z, s.path) < s.wide);
