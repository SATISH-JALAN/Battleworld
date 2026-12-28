import type { GuideSpec } from '../../book/spec';

/** Greenland's guidebook opens into its story: how the land came to be, then a last page that comes to life. Every caption is looked up in data/greenland.json. */
export const GUIDE: GuideSpec = {
  cover: 'cover',
  pages: [
    { seconds: 6, panels: [{ plate: 'above', wide: [0.03, 0.045, 0.97, 0.92], tall: [0.045, 0.03, 0.955, 0.875], lines: [{ find: 'comic:bomb:0', corner: 'tl' }, { find: 'comic:bomb:1', corner: 'br' }] }] },
    { seconds: 3.6, panels: [{ plate: 'live', wide: [0.04, 0.04, 0.96, 0.96], tall: [0.04, 0.04, 0.96, 0.96], lines: [{ find: 'comic:view:0', corner: 'bl' }] }] },
  ],
};
/**
 * Camera spots for the drawn pictures, used by scripts/dev/plates.mjs. `from` and `to` are x, height above ground, z.
 * `near` draws a circle of people out of the light around that point. `green` is Doom's light: he is never drawn himself.
 */
export interface Plate { size: [number, number]; from: [number, number, number]; to: [number, number, number]; fov?: number; near?: [number, number]; green?: boolean; /** Extra light from the sky, for shady places. */ fill?: number; /** The instant caught, in seconds: bulls lock horns at 4, the Red King rests his fists on his belt at 11. */ time?: number; stage?: Record<string, { at: [number, number]; to: [number, number]; /** Looks where they face, not at us. */ away?: boolean }> }
export const PLATES: Record<string, Plate> = {
  cover: { size: [1400, 1000], from: [-61.6, 1.05, 251.6], to: [-63.6, 2.25, 246.4], fov: 52, near: [-62, 249], fill: 1.35, stage: { 'character:steve_rogers': { at: [-61.9, 248.9], to: [-63.4, 254] }, 'character:devil_dinosaur': { at: [-67.6, 241.0], to: [-58.6, 246.2], away: true } } },
  above: { size: [1440, 810], from: [-250, 190, 430], to: [60, 0, -40], fov: 50 },
  desert: { size: [1440, 420], from: [-58.8, 1.5, 247.6], to: [-50.5, 2.3, 245.0], fov: 40 },
  jungle: { size: [900, 460], from: [-161.2, 1.35, 116.2], to: [-157.4, 1.35, 112.6], fov: 50, near: [-100, 0], fill: 2.4, time: 3.2 },
  king: { size: [900, 460], from: [258.7, 1.25, -201.3], to: [260.5, 2.55, -203.9], fov: 36, near: [262, -205], fill: 1.7, time: 11, stage: { 'character:red_king': { at: [260.6, -204.0], to: [257.6, -199.2] } } },
  steve: { size: [1000, 940], from: [-68.75, 1.55, 245.55], to: [-70.55, 1.42, 246.95], fov: 38, near: [-70, 247], fill: 1.7, stage: { 'character:steve_rogers': { at: [-70.4, 246.8], to: [-66.5, 245.6] } } },
  order: { size: [900, 420], from: [-63.4, 1.05, 251.1], to: [-61.2, 1.86, 250.3], fov: 50, near: [-61, 250], green: true, fill: 1.5, stage: { 'character:steve_rogers': { at: [-61.0, 250.4], to: [-66, 251.0] } } },
  pair: { size: [900, 560], from: [-60.8, 1.3, 253.4], to: [-62.9, 3.15, 246.0], fov: 57, near: [-63, 248], fill: 1.35, stage: { 'character:steve_rogers': { at: [-59.9, 249.6], to: [-61.5, 254] }, 'character:devil_dinosaur': { at: [-67.0, 243.2], to: [-57.3, 246.4], away: true } } },
  guide: { size: [1000, 900], from: [-88.8, 2.0, 221.3], to: [-90.15, 1.98, 219.25], fov: 44, near: [-90, 219], fill: 2.6 },
  bulls: { size: [900, 500], from: [-143.4, 1.55, 131.0], to: [-143.0, 1.55, 124.9], fov: 46, fill: 2.6 },
  tribe: { size: [900, 500], from: [-32.3, 1.75, -190.7], to: [-31.0, 2.02, -193.8], fov: 38, near: [-100, -100], fill: 1.35, stage: { 'life:Tribal Hulks': { at: [-30.4, -193.4], to: [-32.6, -189.6] } } },
};
