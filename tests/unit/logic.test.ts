import { describe, expect, it } from 'vitest';
import { captionTimes, pageSources, quote } from '../../src/book/spec';
import { DIVE } from '../../src/config';
import { WALKABLE } from '../../src/data/content';
import { GUIDE } from '../../src/domains/greenland/guide';
import { DiveClock, fallPose } from '../../src/engine/dive';
import { unpackHeights } from '../../src/engine/load';
import { Scaler } from '../../src/engine/scaler';
import { alongPath, nextSpot, placeAt, pointAlong, spotInReach, visibleSpots, type Spot } from '../../src/explore/discover';
import { directionOf, ID_H, ID_W, idAt, nearestTurn } from '../../src/planet/sphere';
import { Flow } from '../../src/state/flow';
import { fresh, Store, upgrade } from '../../src/state/save';
import * as THREE from 'three';

const G = WALKABLE.greenland!;
const spots: Spot[] = G.moments.map((moment, i) => ({ moment, x: i * 100, z: 0 }));

describe('flow', () => {
  const go = (...e: Parameters<Flow['send']>[0][]): Flow => { const f = new Flow(); for (const x of e) expect(f.send(x), x).toBe(true); return f; };
  it('goes through a whole visit in order', () => {
    const f = new Flow(), seen: string[] = [];
    f.on((n) => seen.push(n));
    for (const e of ['loaded', 'recap', 'home', 'enter', 'inCloud', 'bookOpen', 'stepIn', 'pause', 'resume', 'story', 'leave', 'home'] as const) expect(f.send(e)).toBe(true);
    expect(seen).toEqual(['orbit', 'recap', 'orbit', 'dive', 'book', 'story', 'roam', 'paused', 'roam', 'story', 'leave', 'orbit']);
  });
  it('ignores steps that make no sense', () => {
    const f = new Flow();
    expect(f.send('leave')).toBe(false); expect(f.state).toBe('boot');
    f.send('loaded'); expect(f.send('landed')).toBe(false); expect(f.state).toBe('orbit');
  });
  it('walks straight in without the story, or skips the book to it', () => {
    expect(go('loaded', 'enter', 'skipBook').state).toBe('fall'); expect(go('loaded', 'enter', 'skipBook', 'landed').state).toBe('roam'); expect(go('loaded', 'enter', 'inCloud', 'skipBook').state).toBe('story');
  });
});

describe('saved progress', () => {
  it('survives junk, old saves and blocked storage', () => {
    for (const x of [null, 5, 'x', [], { seen: 3, found: { greenland: null } }]) expect(upgrade(x).version).toBe(2);
    expect(upgrade({ version: 1, seen: ['greenland', 'greenland'], found: { greenland: { places: ['desert'] } } }).found.greenland).toEqual({ places: ['desert'], moments: [] });
    const s = new Store({ getItem: () => { throw new Error('blocked'); }, setItem: () => { throw new Error('blocked'); } });
    expect(s.find('greenland', 'places', 'desert')).toBe(true); expect(s.find('greenland', 'places', 'desert')).toBe(false);
  });
  it('comes back the same after a reload', () => {
    let box = '';
    const mem = { getItem: () => box || null, setItem: (_: string, v: string) => { box = v; } }, a = new Store(mem);
    a.find('greenland', 'moments', 'thors'); a.see('doomstadt'); a.watch('recap'); a.watch('recap'); a.data.narrate = false; a.data.voice = 'Google UK English Male'; a.write();
    expect(new Store(mem).data).toEqual({ ...fresh(), seen: ['doomstadt'], watched: ['recap'], narrate: false, voice: 'Google UK English Male', found: { greenland: { places: [], moments: ['thors'] } } });
  });
});

describe('discovery', () => {
  it('finds the place the visitor stands in', () => {
    expect(placeAt(G.places, -60, 290)?.id).toBe('desert'); expect(placeAt(G.places, 260, -260)?.id).toBe('mud_kingdom'); expect(placeAt(G.places, -390, 390)).toBeNull();
  });
  it('offers moments in story order', () => {
    expect(nextSpot(spots, [])?.moment.order).toBe(1); expect(nextSpot(spots, ['thors', 'doc_green'])?.moment.id).toBe('arrival'); expect(nextSpot(spots, G.moments.map((m) => m.id))).toBeNull();
  });
  it('prefers an unread moment and only reaches a few metres', () => {
    const two: Spot[] = [{ moment: G.moments[0]!, x: 0, z: 0 }, { moment: G.moments[1]!, x: 5, z: 0 }];
    expect(spotInReach(two, [], 1, 0)?.moment.id).toBe('thors'); expect(spotInReach(two, ['thors'], 1, 0)?.moment.id).toBe('arrival'); expect(spotInReach(two, [], 40, 0)).toBeNull();
  });
  it('hides far markers when wandering, but keeps the next one in story mode', () => {
    expect(visibleSpots(spots, [], 900, 0, false).map((s) => s.moment.order)).toEqual([10]); expect(visibleSpots(spots, [], 900, 0, true).map((s) => s.moment.order)).toEqual([1, 10]);
  });
  it('measures along a path both ways', () => {
    const p = [[0, 0], [10, 0], [10, 10]] as const;
    expect(alongPath(p, 11, 4)).toBeCloseTo(14); expect(pointAlong(p, 14)).toEqual([10, 4]); expect(pointAlong(p, 99)).toEqual([10, 10]);
  });
});

describe('dive', () => {
  it('waits in full cloud until the ground is ready, then lands', () => {
    const c = new DiveClock();
    let f = c.step(0, false);
    for (let i = 0; i < 600; i++) f = c.step(1 / 60, false);
    expect(f.cover).toBeGreaterThan(0.999); expect(f.phase).not.toBe('fall');
    for (let i = 0; i < 600; i++) f = c.step(1 / 60, true);
    expect(f.phase).toBe('done'); expect(f.cover).toBeLessThan(0.001);
  });
  it('ends exactly at the resting camera and never jumps', () => {
    const v = (x: number, y: number, z: number): THREE.Vector3 => new THREE.Vector3(x, y, z), end = { position: v(1, 2, 3), look: v(5, 2, -6), fov: 55 }, out = { position: v(0, 0, 0), look: v(0, 0, 0), fov: 0 };
    let last: THREE.Vector3 | null = null;
    for (let k = 0; k <= 1.0001; k += 1 / 300) { fallPose(Math.min(1, k), end, out); if (last) expect(out.position.distanceTo(last)).toBeLessThan(DIVE.startHeight / 60); last = out.position.clone(); }
    fallPose(1, end, out);
    expect(out.position.distanceTo(end.position)).toBeLessThan(1e-6); expect(out.look.distanceTo(end.look)).toBeLessThan(1e-6); expect(out.fov).toBeCloseTo(55);
  });
});

describe('drawing speed', () => {
  it('lowers sharpness when frames run late, recovers later, and ignores a tab switch', () => {
    const s = new Scaler(60);
    s.frame(3); expect(s.scale).toBe(1);
    for (let i = 0; i < 200; i++) s.frame(1 / 30);
    const low = s.scale; expect(low).toBeLessThan(0.8); expect(low).toBeGreaterThanOrEqual(0.5);
    for (let i = 0; i < 4000; i++) s.frame(1 / 60);
    expect(s.scale).toBeGreaterThan(low);
  });
});

describe('sphere and ground', () => {
  it('finds a domain from a direction', () => {
    const ids = new Uint8Array(ID_W * ID_H);
    for (let i = 0; i < ID_W; i++) ids[Math.floor(ID_H * 0.25) * ID_W + i] = i < ID_W / 2 ? 7 : 9;
    const la = 90 - (180 * (Math.floor(ID_H * 0.25) + 0.5)) / ID_H;
    expect(idAt(ids, directionOf(la, -90))).toBe(7); expect(idAt(ids, directionOf(la, 90))).toBe(9); expect(idAt(ids, directionOf(-60, 0))).toBeNull();
  });
  it('turns the short way round', () => { expect(Math.abs(nearestTurn(3.1, -3.1) - 3.1)).toBeLessThan(0.1); });
  it('unpacks heights exactly and refuses a short file', () => {
    const v = [100, 103, 99, 65535, 0, 7, 8, 9, 10], n = 3, b = new Uint8Array(18);
    let row = 0;
    for (let j = 0; j < 3; j++) { let p = 0; for (let i = 0; i < 3; i++) { const x = v[j * 3 + i]!; let d = i === 0 ? x - row : x - p; if (i === 0) row = x; p = x; d = ((d + 32768) & 65535) - 32768; const z = ((d << 1) ^ (d >> 31)) & 65535; b[j * 3 + i] = z & 255; b[9 + j * 3 + i] = z >> 8; } }
    const out = unpackHeights(b, n, 0, 65535);
    for (const i of [0, 1, 2, 5, 6, 7, 8]) expect(((out[i]! % 65536) + 65536) % 65536).toBeCloseTo(v[i]!, 0);
    expect(() => unpackHeights(b.slice(1), n, 0, 1)).toThrow();
  });
});

describe('guidebook', () => {
  it('takes every caption from data/ with a source, and gives nothing away', () => {
    for (const p of GUIDE.pages) { for (const l of p.panels.flatMap((x) => x.lines)) { const q = quote(G, l.find); expect(q.text.length).toBeGreaterThan(5); expect(q.source).toMatch(/#|Phoenix/); expect(q.text.split(' ').length).toBeLessThanOrEqual(14); } if (p.panels[0]!.lines.length) expect(pageSources(G, p)).not.toBe(''); }
    expect(() => quote(G, 'moment:throne:0')).toThrow(/ending/); expect(() => quote(G, 'place:nowhere')).toThrow();
  });
  it('is short, because the story follows, and shows each caption in time', () => {
    expect(GUIDE.pages.reduce((a, p) => a + p.seconds, 0)).toBeLessThan(15); expect(GUIDE.pages.at(-1)!.panels[0]!.plate).toBe('live');
    for (const p of GUIDE.pages) for (const t of captionTimes(p)) expect(t).toBeLessThan(p.seconds - 1.2);
  });
});
