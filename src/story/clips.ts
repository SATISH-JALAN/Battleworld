import { STORY } from '../config';

/** One finished clip: how long it is, and where its subject stands across the picture over time (0 left, 1 right), so a narrow screen can follow. */
export interface Clip { secs: number; aim: readonly number[] }
/** public/assets/film/<story>/clips.json: which pictures of a story exist as film. The others are drawn live. */
export type Reel = Readonly<Record<string, Clip>>;

export const canPlay = (): string => { const v = document.createElement('video'); return v.canPlayType('video/mp4; codecs="av01.0.05M.08"') ? 'av1' : 'h264'; };
/** Where to cut a wide picture on a narrow screen. `at` is 0 to 1 through the clip. */
export function aimAt(aim: readonly number[], at: number): number {
  if (!aim.length) return 0.5;
  const x = Math.min(1, Math.max(0, at)) * (aim.length - 1), i = Math.floor(x), a = aim[i]!, b = aim[Math.min(i + 1, aim.length - 1)]!;
  return a + (b - a) * (x - i);
}
/** Turns "the subject stands at x" into the CSS position that brings x to the middle, without showing the edge. `part` is how much of the width fits. */
export const shift = (x: number, part: number): number => (part >= 1 ? 50 : Math.min(100, Math.max(0, ((x - part / 2) / (1 - part)) * 100)));

/**
 * Plays a story's clips over the live picture. Two players take turns, so the next clip is ready before it is needed.
 * Where a clip is missing or late, the live picture under it simply stays visible.
 */
export class Clips {
  readonly root = document.createElement('div');
  private readonly kind = canPlay(); private reel: Reel = {}; private path = '';
  private readonly two: HTMLVideoElement[]; private front = 0; private name = ''; private paused = false; private showing = false;
  constructor(private readonly base: string, private readonly calm: boolean) {
    this.root.id = 'clips'; this.root.hidden = true; this.root.setAttribute('aria-hidden', 'true');
    this.two = [0, 1].map(() => { const v = document.createElement('video'); v.muted = true; v.playsInline = true; v.preload = 'auto'; v.disablePictureInPicture = true; v.setAttribute('playsinline', ''); this.root.append(v); return v; });
  }
  /** Finds out which clips a story has. A story without any is not an error. */
  async open(story: string): Promise<void> {
    this.path = `${this.base}assets/film/${story}/`; this.reel = {};
    try { const r = await fetch(`${this.path}clips.json`); if (r.ok && (r.headers.get('content-type') ?? '').includes('json')) this.reel = await r.json() as Reel; } catch { /* drawn live instead */ }
  }
  has(name: string): boolean { return name in this.reel; }
  /** Whether film covers the screen now, so nothing has to be drawn under it. */
  get covers(): boolean { return this.showing; }
  private fill(v: HTMLVideoElement, name: string): void { if (v.dataset.name === name) return; v.dataset.name = name; v.classList.remove('on'); v.src = `${this.path}${name.replace('/', '_')}.${this.kind}.mp4`; v.load(); }

  /** Shows a picture's clip, and gets the one after it ready. */
  cut(name: string, next: string | null): void {
    this.name = name; const had = this.two[this.front]!;
    if (!this.has(name)) { this.off(); this.ahead(next); return; }
    const i = this.two.findIndex((v) => v.dataset.name === name), n = i >= 0 ? i : 1 - this.front, v = this.two[n]!;
    this.fill(v, name); this.front = n; this.root.hidden = false; v.playbackRate = 1;
    const show = (): void => { if (this.name !== name) return; v.classList.add('on'); if (had !== v) { had.classList.remove('on'); had.pause(); } this.showing = true; this.aim(); this.ahead(next); };
    if (v.currentTime > 0) v.currentTime = 0;
    if (this.calm) { // no moving pictures: one still from the middle of the clip
      const still = (): void => { v.currentTime = this.reel[name]!.secs * 0.45; v.addEventListener('seeked', show, { once: true }); };
      if (v.readyState >= 1) still(); else v.addEventListener('loadedmetadata', still, { once: true });
      return;
    }
    this.showing = this.showing && had !== v && had.classList.contains('on'); // the last picture of the old clip stays until the new one moves
    v.addEventListener('playing', show, { once: true });
    if (!this.paused) void v.play().catch(() => { /* not allowed or not loaded: the live picture stays */ });
  }
  private ahead(next: string | null): void { if (next && this.has(next)) this.fill(this.two[1 - this.front]!, next); }
  hold(on: boolean): void { if (on === this.paused) return; this.paused = on; if (this.calm || !this.name || !this.has(this.name)) return; const v = this.two[this.front]!; if (on) v.pause(); else void v.play().catch(() => {}); }
  /** Follows the subject on narrow screens, and slows down near the end when the voice needs longer. `left` is about how many seconds the picture must still last. */
  update(left: number): void {
    if (!this.showing || this.calm) return;
    const v = this.two[this.front]!, rest = (this.reel[this.name]?.secs ?? 0) - v.currentTime;
    if (rest > 0.05 && rest < 2.5) v.playbackRate = Math.min(1, Math.max(STORY.slowest, rest / Math.max(0.1, left)));
    this.aim();
  }
  private aim(): void {
    const v = this.two[this.front]!, c = this.reel[this.name], w = v.clientWidth, h = v.clientHeight; if (!c || !w || !h) return;
    v.style.objectPosition = `${shift(aimAt(c.aim, v.currentTime / c.secs), w / h / (16 / 9)).toFixed(1)}% 50%`;
  }
  private off(): void { this.showing = false; for (const v of this.two) { v.classList.remove('on'); v.pause(); } }
  close(): void { this.off(); this.name = ''; this.paused = false; this.root.hidden = true; for (const v of this.two) { delete v.dataset.name; v.removeAttribute('src'); v.load(); } }
}
