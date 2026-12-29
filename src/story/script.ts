import greenlandFile from '../../stories/greenland.json';
import recapFile from '../../stories/recap.json';

/** One spoken sentence or two. `facts` are the exact sentences it retells; tests/unit/story.test.ts checks that each exists. */
export interface StoryLine { say: string; facts: string[]; source: string; /** Said by someone in the scene, shown as a balloon or in Doom's green box. */ voice?: 'balloon' | 'doom' }
export interface Shot { id: string; lines: StoryLine[]; /** Seconds the picture stays at least, when there is more to see than to say. */ least?: number; /** Something heavy falls: the second it starts, how many seconds it lasts, and how loud it is, 0 to 1. */ rumble?: [number, number, number] }
/** `moment` names an entry in the domain's data, which supplies the title and says whether this gives the ending away. */
export interface Chapter { moment?: string; title?: string; /** Gives the ending away, in a story whose domain has no land with moments of its own yet. */ ending?: boolean; shots: Shot[] }
export interface Script { id: string; title: string; /** The comic to read. */ read: string; /** False while its pictures are still being made: visitors don't see it yet. */ ready?: boolean; chapters: Chapter[] }

export const RECAP = recapFile as unknown as Script;
/** The story of each finished domain. */
export const STORIES: Record<string, Script> = { greenland: greenlandFile as unknown as Script };
/** Every other file in stories/: domains that can be watched but not walked through yet. All of their pictures are film (public/assets/film). A new file needs no change here. */
export const WRITTEN: Script[] = Object.values(import.meta.glob<Script>('../../stories/*.json', { eager: true, import: 'default' })).filter((s) => s.id !== RECAP.id && !STORIES[s.id]);
/** The main story: the comic from its first page to its last. It belongs to no single domain. Null while its pictures are being made. */
export const MAIN = 'secret_wars';
export const SAGA: Script | null = WRITTEN.find((s) => s.id === MAIN && s.ready !== false) ?? null;
/** The domains whose pictures are finished. */
export const FILMS: Record<string, Script> = Object.fromEntries(WRITTEN.filter((s) => s.id !== MAIN && s.ready !== false).map((s) => [s.id, s]));

export const wordCount = (t: string): number => t.trim().split(/\s+/).length;
/** Short and stable, so a recording is only used for exactly the words it speaks. */
export function lineKey(text: string): string {
  let a = 0x811c9dc5;
  for (const c of text) a = Math.imul(a ^ c.codePointAt(0)!, 0x01000193) >>> 0;
  return a.toString(16).padStart(8, '0');
}
