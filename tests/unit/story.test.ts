import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { pickVoice, type VoiceInfo } from '../../src/audio/narrator';
import { STORY } from '../../src/config';
import { WALKABLE } from '../../src/data/content';
import { TAKES } from '../../src/domains/greenland/film';
import { aimAt, shift } from '../../src/story/clips';
import { about, MEANWHILE, meanwhile, onward, PATH } from '../../src/story/path';
import { glide, Player, readingTime, shotTime, storyTime } from '../../src/story/player';
import { FILMS, lineKey, MAIN, RECAP, SAGA, STORIES, wordCount, WRITTEN, type Script, type StoryLine } from '../../src/story/script';

const read = (p: string): string => readFileSync(p, 'utf8').replace(/\\u2019/g, '\u2019');
/** Everything already checked against a comic: data/, the lore page and the tour. */
const KNOWN = ['data/greenland.json', 'data/domains.json', 'data/characters.json', 'docs/02-world-lore.md', 'src/data/tour.ts', 'docs/research/secret-wars-scenes.md'].map(read).join('\n');
const lines = (s: Script): StoryLine[] => s.chapters.flatMap((c) => c.shots).flatMap((x) => x.lines);
const G = WALKABLE.greenland!, S = STORIES.greenland!;

describe('the words of every story', () => {
  for (const s of [RECAP, ...Object.values(STORIES), ...WRITTEN]) {
    it(`${s.id}: each line retells facts that are already written down, and names its comic`, () => {
      for (const l of lines(s)) {
        expect(l.facts.length, l.say).toBeGreaterThan(0);
        for (const f of l.facts) expect(KNOWN.includes(f) || KNOWN.includes(JSON.stringify(f).slice(1, -1)), `"${f}" is not in data/ or docs/02`).toBe(true);
        expect(l.source, l.say).toMatch(/#\d|\(2015\)/); expect(wordCount(l.say), l.say).toBeLessThanOrEqual(24);
      }
    });
  }
  it('only uses names that the facts of that line contain', () => {
    const who = ['Doom', 'Strange', 'Reece', 'Thanos', 'Reed', 'Johnny', 'Steve', 'Bucky', 'Red King', 'Doc Green', 'Devil Dinosaur', 'Beyonders', 'Molecule', 'Thor'], around = (s: Script): [StoryLine, string][] => s.chapters.flatMap((c) => c.shots.flatMap((x) => x.lines.map((l) => [l, [...c.shots.flatMap((y) => y.lines.flatMap((z) => z.facts)), c.title ?? '', JSON.stringify(G.moments.find((m) => m.id === c.moment) ?? '')].join(' ')] as [StoryLine, string])));
    for (const s of [RECAP, S]) for (const [l, facts] of around(s)) for (const n of who) if (l.say.includes(n)) expect(facts, `${n} in "${l.say}"`).toContain(n);
  });
  it('has a picture for every shot and a chapter for every moment, in story order', () => {
    expect(S.chapters.flatMap((c) => c.shots.map((x) => `${c.moment}/${x.id}`)).sort()).toEqual(Object.keys(TAKES).sort());
    expect(S.chapters.map((c) => c.moment)).toEqual([...G.moments].sort((a, b) => a.order - b.order).map((m) => m.id));
  });
  it('is as long as it should be', () => {
    expect(storyTime(S) / 60).toBeGreaterThan(3); expect(storyTime(S) / 60).toBeLessThan(5); expect(storyTime(RECAP) / 60).toBeLessThan(2.2);
  });
});

/** Plays a story as fast as the computer can and writes down what happened. */
function play(s: Script, voice: (l: StoryLine | null, since: number) => boolean | null): { p: Player; log: string[]; run(secs: number): void } {
  const log: string[] = []; let now: StoryLine | null = null, since = 0;
  const p = new Player(s, (c) => !!G.moments.find((m) => m.id === c.moment)?.spoiler, { line: (l) => { now = l; since = 0; log.push(`say ${l.say}`); }, shot: (c, x) => log.push(`shot ${c.moment ?? c.title}/${x.id}`), ask: () => log.push('ask'), end: () => log.push('end') });
  return { p, log, run(secs) { for (let t = 0; t < secs; t += 1 / 20) { since += 1 / 20; p.update(1 / 20, voice(now, since)); } } };
}
describe('playing a story', () => {
  it('stops before the ending until the visitor says yes, however they get there', () => {
    const a = play(S, () => null); a.p.go(0); a.run(400);
    expect(a.log.at(-1)).toBe('ask'); expect(a.p.phase).toBe('ask'); expect(a.log.join()).not.toMatch(/throne|two_steves/);
    a.p.go(9); expect(a.p.phase).toBe('ask'); a.p.agree(); expect(a.p.phase).toBe('play'); expect(a.p.now.moment).toBe('throne');
    a.run(200); expect(a.log.at(-1)).toBe('end'); expect(a.log.filter((x) => x.startsWith('say')).length).toBe(lines(S).length);
  });
  it('gives a reader the time that was planned, and waits for a slow voice', () => {
    const quiet = play(RECAP, () => null); quiet.p.go(0); quiet.run(storyTime(RECAP) - 3); expect(quiet.p.phase).toBe('play'); quiet.run(6); expect(quiet.p.phase).toBe('end');
    const slow = play(RECAP, (l, t) => t < readingTime(l!) * 1.4); slow.p.go(0); slow.run(storyTime(RECAP)); expect(slow.p.phase).toBe('play'); slow.run(storyTime(RECAP)); expect(slow.p.phase).toBe('end');
  });
  it('is not held up by a voice that got stuck, nor rushed by one that never spoke', () => {
    const stuck = play(RECAP, () => true); stuck.p.go(0); stuck.run(storyTime(RECAP) * 3); expect(stuck.p.phase).toBe('end');
    const mute = play(RECAP, () => false); mute.p.go(0); mute.run(storyTime(RECAP) * 0.4); expect(mute.p.phase).toBe('play');
  });
  it('goes back to the start of a chapter first, then to the one before', () => {
    const a = play(S, () => null); a.p.go(2); a.run(STORY.again + 1); a.p.back(); expect(a.p.chapter).toBe(2); a.p.back(); expect(a.p.chapter).toBe(1);
    a.p.paused = true; const at = a.p.at; a.run(5); expect(a.p.at).toBe(at); a.p.next(); expect(a.p.paused).toBe(false); expect(a.p.chapter).toBe(2);
  });
  it('warns one step before a chapter ends, and the camera never jumps or stops dead', () => {
    const a = play(RECAP, () => null); a.p.go(0); let turns = 0;
    for (let i = 0; i < 4000 && a.p.phase === 'play'; i++) { const c = a.p.chapter, w = a.p.willTurn(0.05, null); a.p.update(0.05, null); if (w) turns++; expect(a.p.phase !== 'play' || a.p.chapter !== c).toBe(w); }
    expect(turns).toBe(RECAP.chapters.length);
    for (let x = 0; x < 3; x += 0.01) { expect(glide(x + 0.01)).toBeGreaterThan(glide(x)); expect(glide(x + 0.01) - glide(x)).toBeLessThan(0.011); expect(glide(x)).toBeLessThan(1); }
    expect(shotTime(RECAP.chapters[0]!.shots[0]!)).toBeGreaterThan(3);
  });
});

describe('the main story', () => {
  const main = WRITTEN.find((s) => s.id === MAIN)!;
  it('follows the comic from its first issue to its last, and keeps only the end behind a question', () => {
    const first = main.chapters.map((c) => Math.min(...c.shots.flatMap((x) => x.lines).flatMap((l) => [...l.source.matchAll(/#(\d+)/g)].map((m) => Number(m[1])))));
    expect(first[0]).toBeLessThanOrEqual(1); for (let i = 2; i < first.length; i++) expect(first[i]!, main.chapters[i]!.title).toBeGreaterThanOrEqual(first[i - 1]! - 1);
    expect(main.chapters.map((c) => !!c.ending)).toEqual(main.chapters.map((_, i) => i === main.chapters.length - 1));
    const names = main.chapters.flatMap((c) => c.shots.map((x) => `${c.moment}/${x.id}`)); expect(new Set(names).size).toBe(names.length);
  });
  it('is not a domain, and is only offered once its pictures are ready', () => {
    expect(FILMS[MAIN]).toBeUndefined(); expect(SAGA === null).toBe(main.ready === false); expect(PATH.some((s) => s.id === MAIN)).toBe(false);
  });
  it('offers each side story after one chapter at most, never after the ending, and none twice', () => {
    const all = Object.values(MEANWHILE).flat(), at = main.chapters.map((c) => c.moment);
    expect(new Set(all).size).toBe(all.length); for (const id of all) expect(PATH.some((s) => s.id === id), id).toBe(true);
    for (const k of Object.keys(MEANWHILE)) { expect(at).toContain(k); expect(at.indexOf(k)).toBeLessThan(at.length - 2); }
    expect(meanwhile('sw2', [], () => true)!.id).toBe('greenland'); expect(meanwhile('sw2', ['greenland'], () => true)!.id).toBe('doomgard');
    expect(about(meanwhile('sw2', [], () => true)!)).toMatch(/^Where everyone/); for (const s of PATH) expect(about(s), s.id).toMatch(/^[A-Z](?!ext )/);
    expect(meanwhile('sw2', MEANWHILE.sw2!, () => true)).toBeNull(); expect(meanwhile('sw1', [], () => true)).toBeNull(); expect(meanwhile(undefined, [])).toBeNull();
  });
});

describe('going on to the next story', () => {
  const says = PATH.flatMap((s) => [s, ...(s.after ? [s.after] : [])]), all = (): boolean => true, D = (JSON.parse(read('data/domains.json')) as { domains: { id: string }[] }).domains.map((d) => d.id);
  it('leads through every domain once, from facts that are already written down', () => {
    expect(PATH.map((s) => s.id).sort()).toEqual([...D].sort()); expect(PATH[0]!.id).toBe('greenland'); expect(PATH.at(-1)!.id).toBe('doomstadt');
    for (const s of says) { expect(s.facts.length, s.say).toBeGreaterThan(0); expect(wordCount(s.say), s.say).toBeLessThanOrEqual(24); for (const f of s.facts) expect(KNOWN.includes(f) || KNOWN.includes(JSON.stringify(f).slice(1, -1)), f).toBe(true); }
    for (const s of PATH) if (s.after && s.after.id !== 'recap') expect(PATH[PATH.indexOf(s) - 1]!.id, 'a special sentence belongs to the story just before').toBe(s.after.id);
  });
  it('offers the next one that is finished and not seen yet, and says when there is none', () => {
    expect(onward('recap', ['recap'], true, all)!.id).toBe('greenland'); expect(onward('greenland', ['recap', 'greenland'], true, all)!.say).toMatch(/Bucky/);
    expect(onward('greenland', [], false, all)!.say).not.toMatch(/Bucky/); // the ending was not seen
    expect(onward('greenland', ['greenland'], true, (id) => id === 'the_shield' || id === 'greenland')!.id).toBe('the_shield');
    expect(onward('the_shield', ['the_shield'], true, (id) => id === 'the_shield' || id === 'greenland')!.id).toBe('greenland');
    expect(onward('the_shield', ['the_shield', 'greenland'], true, (id) => id === 'the_shield' || id === 'greenland')).toBeNull();
  });
  it('keeps a picture as long as it needs, even when the words are over', () => {
    const s: Script = { id: 'x', title: '', read: '', chapters: [{ title: 'a', shots: [{ id: 'long', least: 12, lines: [{ say: 'And the wall falls.', facts: [], source: '' }] }] }] }, a = play(s, () => null);
    expect(shotTime(s.chapters[0]!.shots[0]!)).toBe(12); a.p.go(0); a.run(11.5); expect(a.p.phase).toBe('play'); a.run(1); expect(a.p.phase).toBe('end');
  });
});

describe('the storyteller\u2019s voice', () => {
  it('has recorded every line of every finished story, and the files are there', () => {
    const tape = (JSON.parse(read('public/assets/voice/voices.json')) as { lines: Record<string, string> }).lines;
    for (const s of [RECAP, S, ...WRITTEN.filter((w) => w.ready !== false)]) for (const l of lines(s)) { const f = tape[lineKey(l.say)]; expect(f, `run scripts/voice/google.py record: ${l.say}`).toBeTruthy(); expect(existsSync(`public/assets/voice/${f}`), l.say).toBe(true); }
  });
  const v = (name: string, lang: string, localService = true): VoiceInfo => ({ name, lang, localService, default: false });
  it('prefers Google\u2019s voices, in English, and the visitor\u2019s own choice above all', () => {
    const chrome = [v('Microsoft Hazel - English (United Kingdom)', 'en-GB'), v('Google Deutsch', 'de-DE', false), v('Google US English', 'en-US', false), v('Google UK English Female', 'en-GB', false), v('Google UK English Male', 'en-GB', false)];
    expect(pickVoice(chrome)?.name).toBe('Google UK English Female'); expect(pickVoice(chrome, 'Google UK English Male')?.name).toBe('Google UK English Male'); expect(pickVoice(chrome, 'gone')?.name).toBe('Google UK English Female');
    expect(pickVoice([v('Microsoft Zira', 'en-US'), v('Microsoft Sonia Online (Natural)', 'en-GB', false)])?.name).toContain('Sonia');
    expect(pickVoice([v('English United Kingdom', 'en_GB'), v('Hindi India', 'hi_IN')])?.lang).toBe('en_GB'); expect(pickVoice([v('Google Deutsch', 'de-DE')])).toBeNull(); expect(pickVoice([])).toBeNull();
  });
  it('knows a recording by its exact words', () => {
    const keys = [...lines(RECAP), ...lines(S)].map((l) => lineKey(l.say)); expect(new Set(keys).size).toBe(keys.length); expect(lineKey('a.')).not.toBe(lineKey('a'));
  });
});

describe('film clips', () => {
  it('follows the subject smoothly through a clip', () => {
    expect(aimAt([], 0.5)).toBe(0.5);
    expect(aimAt([0.2, 0.6], 0)).toBeCloseTo(0.2); expect(aimAt([0.2, 0.6], 0.5)).toBeCloseTo(0.4); expect(aimAt([0.2, 0.6], 7)).toBeCloseTo(0.6);
  });
  it('brings the subject to the middle of a narrow screen and never shows the edge', () => {
    expect(shift(0.5, 0.4)).toBeCloseTo(50); expect(shift(0.05, 0.4)).toBe(0); expect(shift(0.98, 0.4)).toBe(100); expect(shift(0.3, 1)).toBe(50);
    // with 40% of the width showing, a subject at 0.35 stands exactly in the middle
    const p = shift(0.35, 0.4) / 100, left = p * (1 - 0.4); expect(left + 0.2).toBeCloseTo(0.35);
  });
  it('only lists clips for pictures that exist', () => {
    for (const s of [STORIES.greenland!, ...WRITTEN]) {
    const f = `public/assets/film/${s.id}/clips.json`; if (!existsSync(f)) continue;
    const known = new Set(s.chapters.flatMap((c) => c.shots.map((s) => `${c.moment}/${s.id}`))), reel = JSON.parse(readFileSync(f, 'utf8')) as Record<string, { secs: number; aim: number[] }>;
    for (const [k, v] of Object.entries(reel)) { expect(known.has(k), k).toBe(true); expect(v.secs).toBeGreaterThan(2); for (const kind of ['av1', 'h264']) expect(existsSync(`public/assets/film/${s.id}/${k.replace('/', '_')}.${kind}.mp4`), `${k} ${kind}`).toBe(true); }
    }
  });
});
