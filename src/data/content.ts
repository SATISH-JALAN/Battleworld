/** The only door to data/. Everything a visitor reads about Battleworld comes through here, with its source. */
import charactersFile from '../../data/characters.json';
import domainsFile from '../../data/domains.json';
import greenlandFile from '../../data/greenland.json';
import sourcesFile from '../../data/sources.json';
import type { Character, Domain, Person, Source, WalkData } from './types';

export const DOMAINS = domainsFile.domains as unknown as Domain[];
export const SOURCES = sourcesFile as unknown as Record<string, Source>;
/** Domains you can walk through, by id. Adding one means adding its data here and its scene in src/domains/. */
export const WALKABLE: Record<string, WalkData> = { greenland: greenlandFile as unknown as WalkData };

export const CHARACTERS = charactersFile.characters as Character[];

/** Looks up `character:id` or `life:name`. Only the role is used, never `in_the_story`, which gives the ending away. */
export function person(d: WalkData, who: string): Person {
  const [kind, key] = [who.slice(0, who.indexOf(':')), who.slice(who.indexOf(':') + 1)];
  if (kind === 'character') {
    const c = CHARACTERS.find((x) => x.id === key);
    if (c) return { name: c.name, line: `${c.role}.`, source: c.source.split(/,\s*/).map((k) => SOURCES[k]?.title ?? k).join('; ') };
  } else if (kind === 'life') {
    const l = d.life.find((x) => x.name === key);
    if (l) return { name: l.name, line: `${l.what.replace(/\.$/, '')}.`, source: l.source };
  }
  throw new Error(`Nobody in data/ for ${who}`);
}

export const byId = (id: string | null): Domain | null => DOMAINS.find((d) => d.id === id) ?? null;
export const byNumber = (n: number | null): Domain | null => DOMAINS.find((d) => d.number === n) ?? null;

/** "Not recorded" is said plainly instead of being filled in. */
export function rulerLine(d: Domain): string {
  if (d.ruler.startsWith('Outside')) return d.ruler;
  if (/^(None|Not recorded)/.test(d.ruler) || !d.ruler) return 'Ruler not recorded';
  return `Ruled by ${d.ruler.replace(/^The /, 'the ')}`;
}
export interface SourceLine { title: string; link: string | null; note: string }
export function sourceLines(d: Domain): SourceLine[] {
  return d.sources.map((k) => {
    const s = SOURCES[k];
    if (!s) throw new Error(`Source ${k} is missing from data/sources.json`);
    const web = /^https?:/.test(s.where);
    return { title: s.title, link: web ? s.where : null, note: web ? '' : 'Read in the issue' };
  });
}
export const firstSentence = (t: string): string => /^.*?[.!?](?=\s|$)/.exec(t)?.[0] ?? t;
