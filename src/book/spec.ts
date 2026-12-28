import { person } from '../data/content';
import type { Line, Quote, WalkData } from '../data/types';

/** Where a panel sits on its page, as shares of the page: left, top, right, bottom. */
export type Rect = [number, number, number, number];
export type Corner = 'tl' | 'tr' | 'bl' | 'br';
export interface PanelSpec { plate: string | 'live'; wide: Rect; tall: Rect; lines: { find: string; corner: Corner; /** Another corner on a tall screen, where captions take more of the picture. */ tallCorner?: Corner; /** Where a balloon's tail points, as a share of the panel's width. */ tail?: number }[] }
export interface PageSpec { seconds: number; panels: PanelSpec[] }
export interface GuideSpec { cover: string; pages: PageSpec[] }

/**
 * Looks a caption up in data/. The guidebook holds no text of its own, so nothing can be made up here.
 * `comic:panel:n` is a narrator line, `moment:id:n` a moment's caption, `place:id` a place description,
 * `character:id` and `life:name` say who someone is, `say:panel:n` is something said in a panel.
 */
export function quote(d: WalkData, find: string): Quote {
  const [kind, id, n = '0'] = find.split(':'), i = Number(n);
  if (kind === 'character' || kind === 'life') { const p = person(d, find); return { text: `${p.name}. ${p.line}`, source: p.source }; }
  if (kind === 'comic') {
    const l: Line | undefined = d.comic.pages.flatMap((p) => p.panels).find((p) => p.id === id)?.lines.filter((x) => x.kind === 'caption')[i];
    if (l) return { text: l.text, source: l.source };
  } else if (kind === 'say') {
    const l: Line | undefined = d.comic.pages.flatMap((p) => p.panels).find((p) => p.id === id)?.lines.filter((x) => x.kind !== 'caption')[i];
    if (l && (l.kind === 'balloon' || l.kind === 'doom')) return { text: l.text, source: l.source, voice: l.kind };
  } else if (kind === 'moment') {
    const m = d.moments.find((x) => x.id === id);
    if (m && m.spoiler) throw new Error(`The guidebook must not give away the ending: ${find}`);
    if (m?.captions[i]) return { text: m.captions[i], source: m.source };
  } else if (kind === 'place') {
    const p = d.places.find((x) => x.id === id);
    if (p) return { text: p.what, source: p.source };
  }
  throw new Error(`No line in data/ for ${find}`);
}
export const pageSources = (d: WalkData, p: PageSpec): string => [...new Set(p.panels.flatMap((x) => x.lines).flatMap((l) => quote(d, l.find).source.split(/;\s*/)))].join('; ');

const smooth = (x: number): number => { const t = Math.min(1, Math.max(0, x)); return t * t * (3 - 2 * t); };
/** When each caption appears, spread over the page's time. Pure, so it can be tested. */
export function captionTimes(p: PageSpec): number[] {
  const n = p.panels.reduce((a, x) => a + x.lines.length, 0);
  return Array.from({ length: n }, (_, i) => 0.7 + (i * Math.max(1.6, p.seconds - 2.8)) / Math.max(1, n));
}
export const reveal = (t: number, at: number, over: number): number => smooth((t - at) / over);
