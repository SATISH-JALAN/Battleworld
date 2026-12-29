/** Every number worth tuning lives here. Distances are metres, times are seconds. */
export const WALK = {
  walk: 3, run: 7, accel: 14, jump: 1.4, gravity: 18, wadeDepth: 1.15, maxSlope: 1.15, radius: 0.35,
  cameraDistance: 5, cameraHeight: 1.75, cameraClearance: 0.45, bounds: 415,
};
export const DIVE = { orbit: 2.1, cloud: 1.0, fall: 4.8, startHeight: 420, holdCloud: 0.15 };
export const DISCOVER = { hint: 40, moment: 7, placeShare: 0.92, trailAhead: 70 };
export const BOOK = { turn: 0.9, skipAfter: 2, push: 2.6, arrive: 1.1 };
/** Stories: words per second for a calm reader, seconds to take a line in, the fastest a voice can be, the rest between pictures, how long a chapter must have run before Back starts it again, and how long its first picture takes to turn from ink to life. */
export const STORY = { /** Seconds a card between two chapters waits before the story goes on by itself. */ wait: 12, /** Seconds the globe takes, at least, to turn to the next story. */ way: 6.5, words: 2.7, settle: 1.0, quick: 4, gap: 0.75, again: 4, ink: 2.4, fade: 0.32, /** The slowest a clip may run while the voice finishes. */ slowest: 0.45 };
export const LEAVE = { rise: 1.5, out: 2.2 };
export const PLANET = { homeDistance: 4.3, near: 2.75, nearPortrait: 4.7, minZoom: 1.75, maxZoom: 12, introSeconds: 5.5, idlePulse: 20, /** Left alone for `after` seconds, the globe is drawn only every `every` seconds, to spare the battery. */ rest: { after: 120, every: 1 / 15 } };
export const LIGHT = { sun: 4.6, sunColor: [1.0, 0.86, 0.70] as const, ambient: 0.95, exposure: 0.66, haze: 0.00052, hazeHeight: 95, skyScale: 4 };

export type Tier = 'phone' | 'laptop';
export interface Quality {
  tier: Tier; texture: number; sky: string; maxPixelRatio: number; msaa: number; shadow: number; shadowRange: number;
  treeNear: number; plants: number; lod: [number, number, number]; planet: '2k' | '4k'; planetDetail: number;
}
export const QUALITY: Record<Tier, Quality> = {
  phone: { tier: 'phone', texture: 512, sky: 'sky_2k.webp', maxPixelRatio: 1.5, msaa: 2, shadow: 1024, shadowRange: 26, treeNear: 24, plants: 0.45, lod: [55, 130, 300], planet: '2k', planetDetail: 0 },
  laptop: { tier: 'laptop', texture: 1024, sky: 'sky.webp', maxPixelRatio: 1.75, msaa: 4, shadow: 2048, shadowRange: 42, treeNear: 48, plants: 1, lod: [85, 190, 420], planet: '4k', planetDetail: 1 },
};
export function pickTier(): Tier {
  const q = new URLSearchParams(location.search).get('quality');
  if (q === 'phone' || q === 'laptop') return q;
  const touch = matchMedia('(pointer: coarse)').matches;
  return touch || Math.min(innerWidth, innerHeight) < 600 ? 'phone' : 'laptop';
}
