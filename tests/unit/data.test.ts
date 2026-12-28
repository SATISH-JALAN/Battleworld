/** The build stops here if anything shown to visitors lacks a source, or if a reference points nowhere. */
import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';
import { rulerLine, sourceLines } from '../../src/data/content';
import type { Domain } from '../../src/data/types';
import { TOUR } from '../../src/data/tour';
import { MOMENT_AT } from '../../src/domains/greenland/layout';

const read = (f: string): unknown => JSON.parse(readFileSync(`data/${f}.json`, 'utf8'));
const text = z.string().trim().min(1), texts = z.array(text);
const SourceS = z.object({ title: text, where: text });
const sources = z.record(z.string(), SourceS).parse(read('sources'));
const DomainS = z.looseObject({ number: z.number().int().min(1).max(41), id: z.string().regex(/^[a-z0-9_]+$/), name: text, ruler: text, ruler_later: text.nullable(), echoes: text, series: texts.min(1), what_it_is: text, places: texts, people: texts, story: text, sources_disagree: text.nullable(), sources: texts.min(1), checked: z.enum(['comic', 'references']), status: text });
const domains = z.looseObject({ domains: z.array(DomainS).length(41) }).parse(read('domains')).domains;
const LineS = z.looseObject({ kind: text, speaker: text, text, at_s: z.number(), source: text });
const greenland = z.looseObject({
  id: text, origin: z.object({ title: text, source: text, what_happens: text }),
  places: z.array(z.looseObject({ id: text, name: text, xz: z.tuple([z.number(), z.number()]), radius_m: z.number().positive(), what: text, source: text, named_in_comic: z.boolean() })).min(1),
  moments: z.array(z.looseObject({ order: z.number().int(), id: text, title: text, place: text, what_happens: text, captions: texts.min(1), source: text, spoiler: z.boolean() })),
  life: z.array(z.looseObject({ name: text, what: text, place: text, source: text })), unknown: texts, sources_disagree: texts,
  comic: z.looseObject({ pages: z.array(z.looseObject({ panels: z.array(z.looseObject({ id: text, lines: z.array(LineS) })) })) }),
}).parse(read('greenland'));
const characters = z.looseObject({ characters: z.array(z.looseObject({ id: text, name: text, domain: text.nullable(), source: text })) }).parse(read('characters')).characters;

describe('data', () => {
  it('has 41 different domains, numbered 1 to 41', () => {
    expect(new Set(domains.map((d) => d.id)).size).toBe(41); expect(domains.map((d) => d.number).sort((a, b) => a - b)).toEqual(Array.from({ length: 41 }, (_, i) => i + 1));
  });
  it('gives every domain a source that exists', () => { for (const d of domains) for (const s of d.sources) expect(sources[s], `${d.id}: ${s}`).toBeDefined(); });
  it('links sources only over https', () => { for (const d of domains) for (const s of sourceLines(d as unknown as Domain)) if (s.link) expect(s.link).toMatch(/^https:\/\//); });
  it('names real places and issues in Greenland', () => {
    const ids = greenland.places.map((p) => p.id);
    for (const x of [...greenland.moments, ...greenland.life]) { expect(ids).toContain(x.place); expect(x.source).toMatch(/#\d|Phoenix Burning/); }
    for (const p of greenland.places) expect(p.source).toMatch(/#\d/);
    expect(greenland.moments.map((m) => m.order)).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
    expect(Object.keys(MOMENT_AT).sort()).toEqual(greenland.moments.map((m) => m.id).sort());
  });
  it('places every character in a domain that exists', () => { for (const c of characters) if (c.domain) expect(domains.some((d) => d.id === c.domain), `${c.id}: ${c.domain}`).toBe(true); });
  it('says "not recorded" instead of guessing a ruler', () => { for (const d of domains) if (/^(None|Not recorded)/.test(d.ruler)) expect(rulerLine(d as unknown as Domain)).toBe('Ruler not recorded'); });
  it('sends the tour only to domains that exist, in the words of the original planet page', () => {
    const page = readFileSync('planet/index.html', 'utf8').replace(/\\u2019/g, '\u2019');
    for (const t of TOUR) { if (t.domain) expect(domains.some((d) => d.id === t.domain)).toBe(true); expect(page).toContain(t.text); }
  });
  it('keeps the planet pictures the same as the original', () => { for (const f of ['color_2k.jpg', 'color_4k.jpg', 'ids.png']) { expect(existsSync(`public/planet/textures/${f}`)).toBe(true); expect(readFileSync(`public/planet/textures/${f}`).equals(readFileSync(`planet/textures/${f}`))).toBe(true); } });
});
