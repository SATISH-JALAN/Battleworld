/** Which story to offer after which, and the sentence that leads into it. The order is our own (stories/path/path.json), not one the comic gives. */
import file from '../../stories/path/path.json';
import { FILMS, STORIES } from './script';

export interface Step { id: string; /** Leads into this story, from anywhere. */ say: string; facts: string[]; /** Used instead when the visitor comes straight from that story. */ after?: { id: string; say: string; facts: string[] } }
export interface Onward { id: string; say: string }
export const PATH = file.steps as Step[];
/** Chapter of the main story -> the side stories offered after it. */
export const MEANWHILE = file.meanwhile as Readonly<Record<string, readonly string[]>>;
const ready = (id: string): boolean => !!STORIES[id] || !!FILMS[id];

/** The next story that is finished and that this visitor has not seen, looking on from `from` and then from the start. Null when all have been seen. `seenEnd` is false when they left before its ending. */
export function onward(from: string | null, watched: readonly string[], seenEnd = true, can = ready): Onward | null {
  const at = PATH.findIndex((s) => s.id === from), order = [...PATH.slice(at + 1), ...PATH.slice(0, at + 1)];
  const next = order.find((s) => s.id !== from && can(s.id) && !watched.includes(s.id));
  return next ? { id: next.id, say: seenEnd && next.after?.id === from ? next.after.say : next.say } : null;
}

/** The same sentence for a card that already names the place: "Next is Greenland, where …" becomes "Where …". */
export const about = (on: Onward): string => { const s = on.say.replace(/^(Next (is|are)|Now to) [^,.]+[,.] /, ''); return s.charAt(0).toUpperCase() + s.slice(1); };

/** A side story to offer after this chapter of the main one: the first that is finished and not seen yet, or null. */
export function meanwhile(chapter: string | undefined, watched: readonly string[], can = ready): Onward | null {
  const id = (MEANWHILE[chapter ?? ''] ?? []).find((x) => can(x) && !watched.includes(x)), step = PATH.find((s) => s.id === id);
  return step ? { id: step.id, say: step.say } : null;
}
