/** Progress and settings, kept on this device only. The app works the same when storage is blocked. */
export interface Save {
  version: 2;
  seen: string[];
  found: Record<string, { places: string[]; moments: string[] }>;
  sound: boolean; story: boolean; calm: boolean | null; readAloud: boolean; /** The storyteller's voice, and which one. */ narrate: boolean; voice: string; /** Stories watched to the end, or `recap`. */ watched: string[]; /** The chapter of the main story to go on with: 0 before it has begun, and one more than the last once it is over. */ saga: number; quality: 'auto' | 'phone' | 'laptop';
}
const KEY = 'battleworld';
export const fresh = (): Save => ({ version: 2, seen: [], found: {}, sound: true, story: true, calm: null, readAloud: false, narrate: true, voice: '', watched: [], saga: 0, quality: 'auto' });

const words = (v: unknown): string[] => (Array.isArray(v) ? [...new Set(v.filter((x): x is string => typeof x === 'string'))] : []);

/** Accepts anything, including older or damaged saves, and returns a usable one. */
export function upgrade(raw: unknown): Save {
  const s = fresh();
  if (typeof raw !== 'object' || raw === null) return s;
  const o = raw as Record<string, unknown>;
  s.seen = words(o.seen);
  if (typeof o.found === 'object' && o.found !== null) for (const [id, f] of Object.entries(o.found as Record<string, unknown>)) {
    const g = (f ?? {}) as Record<string, unknown>;
    s.found[id] = { places: words(g.places), moments: words(g.moments) };
  }
  if (typeof o.sound === 'boolean') s.sound = o.sound;
  if (typeof o.story === 'boolean') s.story = o.story;
  if (typeof o.calm === 'boolean') s.calm = o.calm;
  if (typeof o.readAloud === 'boolean') s.readAloud = o.readAloud;
  if (typeof o.narrate === 'boolean') s.narrate = o.narrate;
  if (typeof o.voice === 'string') s.voice = o.voice;
  s.watched = words(o.watched);
  if (Number.isInteger(o.saga) && (o.saga as number) >= 0) s.saga = o.saga as number;
  if (o.quality === 'phone' || o.quality === 'laptop') s.quality = o.quality;
  return s;
}

export class Store {
  readonly data: Save;
  constructor(private readonly box: Pick<Storage, 'getItem' | 'setItem'> | null = safeBox()) {
    let raw: unknown = null;
    try { raw = JSON.parse(box?.getItem(KEY) ?? 'null'); } catch { /* a damaged save starts again */ }
    this.data = upgrade(raw);
  }
  write(): void { try { this.box?.setItem(KEY, JSON.stringify(this.data)); } catch { /* storage full or blocked */ } }
  /** Returns true the first time something is found. */
  find(domain: string, kind: 'places' | 'moments', id: string): boolean {
    const f = (this.data.found[domain] ??= { places: [], moments: [] });
    if (f[kind].includes(id)) return false;
    f[kind].push(id); this.write();
    return true;
  }
  watch(id: string): void { if (!this.data.watched.includes(id)) { this.data.watched.push(id); this.write(); } }
  see(domain: string): void { if (!this.data.seen.includes(domain)) { this.data.seen.push(domain); this.write(); } }
}
function safeBox(): Storage | null { try { return globalThis.localStorage ?? null; } catch { return null; } }
