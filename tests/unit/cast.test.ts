/** Everyone who stands in Greenland must be somebody in data/, and must not block the road or the story. */
import { describe, expect, it } from 'vitest';
import { CHARACTERS, person, WALKABLE } from '../../src/data/content';
import { CAST, type Stand } from '../../src/domains/greenland/castlist';
import { GUIDE, PLATES } from '../../src/domains/greenland/guide';
import { distanceToPath, MOMENT_AT, SOLID, TRAIL } from '../../src/domains/greenland/layout';

const G = WALKABLE.greenland!;
/** Everywhere someone stands: one place, or points along the path they walk. */
const steps = (c: Stand): [number, number][] => (c.beat ? [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1].map((k) => [c.at[0] + (c.beat![0] - c.at[0]) * k, c.at[1] + (c.beat![1] - c.at[1]) * k]) : [[...c.at]]);
describe('cast', () => {
  it('has a name, a role and a source from data/ for everyone', () => {
    for (const c of CAST) { const p = person(G, c.who); expect(p.name.length).toBeGreaterThan(2); expect(p.line.length).toBeGreaterThan(5); expect(p.source).toMatch(/Planet Hulk/); }
    expect(() => person(G, 'character:nobody')).toThrow(/Nobody/);
  });
  it('gives no ending away in a name tag', () => {
    for (const c of CAST) if (c.who.startsWith('character:')) { const x = CHARACTERS.find((k) => k.id === c.who.slice(10))!; expect(x.domain).toBe('greenland'); expect(person(G, c.who).line).not.toContain(x.in_the_story.slice(0, 20)); expect(person(G, c.who).line).not.toMatch(/killed|dead|reveal/i); }
  });
  it('never draws the people the data marks as absent, or Doom', () => {
    const absent = CHARACTERS.filter((c) => c.display === 'absent').map((c) => `character:${c.id}`);
    for (const c of CAST) { expect(absent).not.toContain(c.who); expect(c.who).not.toMatch(/doom$/); }
  });
  it('leaves the road and the reading spots free', () => {
    for (const c of CAST) for (const [x, z] of steps(c)) {
      const r = (c.radius ?? 0.65) * (c.size ?? 1), name = `${c.who} at ${Math.round(x)}, ${Math.round(z)}`;
      expect(distanceToPath(x, z, TRAIL), `${name} blocks the road`).toBeGreaterThan(r + 0.55);
      for (const [id, m] of Object.entries(MOMENT_AT)) expect(Math.hypot(m[0] - x, m[1] - z), `${name} blocks ${id}`).toBeGreaterThan(r + 1.2);
    }
  });
  it('puts nobody inside a building or inside each other', () => {
    for (const c of CAST) for (const [x, z] of steps(c)) for (const b of SOLID) { const dx = x - b.x, dz = z - b.z, k = Math.cos(b.yaw), s = Math.sin(b.yaw); expect(Math.abs(k * dx - s * dz) < b.hw + 0.4 && Math.abs(s * dx + k * dz) < b.hd + 0.4, `${c.who} at ${c.at.map(Math.round).join(', ')} is inside a wall`).toBe(false); }
    CAST.forEach((a, i) => CAST.forEach((b, j) => { if (i !== j) for (const [x, z] of steps(a)) expect(Math.hypot(x - b.at[0], z - b.at[1]), `${a.who} and ${b.who}`).toBeGreaterThan(1.6); }));
  });
  it('gives spears only to those the data arms: tribal Hulks, and the guards of the Mud Kingdom', () => {
    for (const c of CAST) if (c.spear) expect(['life:Tribal Hulks', 'life:People of the Mud Kingdom']).toContain(c.who);
    for (const c of CAST) if (c.pose === 'walk') expect(c.beat).toBeDefined();
  });
  it('has a picture for every guidebook panel', () => { for (const p of [GUIDE.cover, ...GUIDE.pages.flatMap((x) => x.panels.map((k) => k.plate))]) if (p !== 'live') expect(PLATES[p], p).toBeDefined(); });
});
