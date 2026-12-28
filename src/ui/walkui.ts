import type { Moment, Place, WalkData } from '../data/types';
import type { Heading } from '../explore/explore';
import type { Spot } from '../explore/discover';
import type { Member, World } from '../domains';
import { h, panel, show } from './dom';

/** Things we drew that differ from the comic. Said openly so nobody takes them for story facts. */
export const OUR_DRAWING = [
  'Distances are squeezed so you can walk between places in under a minute. Directions follow the map in Planet Hulk #2.',
  'Shapes, colours, plants and buildings are our own designs, not copies of the comic\u2019s art.',
  'We sculpted the people and creatures ourselves, from what the comic says about them. Names and roles come from the comic; faces, clothes and armour are our own work, not copies of its art.',
  'They stand where the story passes. Worms bursting from the ground, bulls charging and the thing in the lake are in the comic; how they move here is our own idea.',
];

export interface WalkEvents { /** Back to the chapter the visitor stepped out of. */ story(): void; use(): void; map(): void; menu(): void; jump(): void }
export class Hud {
  readonly root = h('div', { id: 'hud', hidden: true });
  private readonly arrow: HTMLElement; private readonly title = h('b'); private readonly far = h('small');
  private readonly way: HTMLElement; private readonly place = h('div', { id: 'place', class: 'out', role: 'status' }); private readonly act: HTMLButtonElement;
  private readonly stick = h('div', { id: 'stick', hidden: true }, h('i')); private readonly keys = h('div', { id: 'keys' }, 'W A S D to walk, Shift to run, Space to jump. Click to look around.'); private readonly hold = h('div', { id: 'hold', hidden: true }, 'Keep holding L to return to orbit');
  private readonly who = h('div', { id: 'who', hidden: true }); private whoNow: Member | null = null;
  private timer = 0; private readonly story: HTMLButtonElement;
  constructor(on: WalkEvents) {
    this.story = h('button', { class: 'go', hidden: true, click: () => on.story() }, 'Back to the story');
    this.arrow = h('span'); this.arrow.innerHTML = '<svg viewBox="0 0 28 28" aria-hidden="true"><path d="M14 3l8 20-8-5-8 5z" fill="#9be83c"/></svg>';
    this.way = h('div', { id: 'way' }, this.arrow.firstElementChild!, this.title, this.far);
    this.act = h('button', { id: 'act', hidden: true, click: () => on.use() });
    this.root.append(this.way, h('div', { id: 'tools' }, this.story, h('button', { click: () => on.map() }, 'Map'), h('button', { click: () => on.menu() }, 'Menu')), this.place, this.who, this.stick, this.keys, this.hold, this.act, h('button', { id: 'jump', click: () => on.jump() }, 'Jump'));
  }
  /** Offered to someone who stepped in from a story that isn't over. */
  resumes(on: boolean): void { show(this.story, on); }
  visible(on: boolean): void { show(this.root, on); if (on) { this.keys.classList.remove('out'); setTimeout(() => this.keys.classList.add('out'), 12000); } }
  heading(g: Heading | null, read: number, all: number, story: boolean): void {
    show(this.way, story || !g);
    if (!g) { this.title.textContent = 'You have read every moment'; this.far.textContent = 'Wander, or return to orbit from the menu'; show(this.arrow, false); return; }
    this.title.textContent = g.spot.moment.title; this.far.textContent = `${Math.max(0, Math.round(g.metres / 5) * 5)} m, ${read} of ${all} read`;
    (this.way.firstElementChild as HTMLElement).style.transform = `rotate(${g.turn}rad)`;
  }
  arrive(p: Place, first: boolean): void {
    this.place.replaceChildren(h('h2', {}, p.name), ...(first ? [h('p', {}, p.what), h('p', { class: 'src' }, p.named_in_comic ? p.source : `${p.source}. The comic shows this place without naming it.`)] : []));
    this.place.classList.remove('out');
    clearTimeout(this.timer);
    this.timer = window.setTimeout(() => this.place.classList.add('out'), first ? 6500 : 2600);
  }
  quiet(): void { this.place.classList.add('out'); this.meet(null); }
  /** A name tag that follows whoever is nearest: who they are, in the words of data/, and the comic that says so. */
  meet(m: { who: Member; x: number; y: number } | null): void {
    if (!this.place.classList.contains('out')) m = null; // one thing to read at a time
    show(this.who, !!m);
    if (!m) { this.whoNow = null; return; }
    if (m.who !== this.whoNow) { this.whoNow = m.who; this.who.replaceChildren(h('b', {}, m.who.name), h('span', {}, m.who.line), h('small', {}, m.who.source)); }
    const w = this.who.offsetWidth / 2 + 10, tall = this.who.offsetHeight, top = 78 + tall, hx = m.x * innerWidth, hy = m.y * innerHeight;
    // above the head; with no room there, beside it, so the tag never covers a face
    const side = Math.min(1, Math.max(0, (top - hy) / 40)) * (w + Math.min(110, innerWidth * 0.12)) * (hx > innerWidth / 2 ? -1 : 1);
    const x = Math.min(innerWidth - w, Math.max(w, hx + side)), y = Math.min(innerHeight * 0.62, Math.max(top, hy));
    this.who.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px) translate(-50%,-100%)`;
  }
  spot(s: Spot | null, read: boolean): void { show(this.act, !!s); if (s) this.act.replaceChildren(h('kbd', {}, 'E'), read ? `Read again: ${s.moment.title}` : `Read: ${s.moment.title}`); }
  thumb(s: { x: number; y: number; dx: number; dy: number } | null): void {
    show(this.stick, !!s);
    if (!s) return;
    this.stick.style.left = `${s.x}px`; this.stick.style.top = `${s.y}px`;
    (this.stick.firstElementChild as HTMLElement).style.transform = `translate(${s.dx * 40}px,${s.dy * 40}px)`;
  }
  holding(share: number): void { show(this.hold, share > 0.05); }
}

/** A moment, told in the words of data/. Endings ask first. */
export function momentPanel(m: Moment, d: WalkData, read: () => void): HTMLDialogElement {
  const where = d.places.find((p) => p.id === m.place)!.name, tell = (): Node[] => [h('p', {}, m.what_happens), h('p', { class: 'src' }, `${m.source}. ${where}. Moment ${m.order} of ${d.moments.length}.`), h('div', { class: 'row' }, h('button', { class: 'go', autofocus: true, click: () => p.close() }, 'Continue'))];
  const p = panel('story', m.title);
  const body = p.querySelector('.body')!;
  if (!m.spoiler) { body.append(...tell()); read(); } else body.append(h('p', {}, 'This shows how the story ends. Read it?'), h('div', { class: 'row' }, h('button', { class: 'go', click: () => { body.replaceChildren(...tell()); read(); } }, 'Read it'), h('button', { click: () => p.close() }, 'Not now')));
  return p;
}

export function mapPanel(d: WalkData, w: World, picture: HTMLCanvasElement, at: { x: number; z: number; yaw: number }, places: readonly string[], read: readonly string[], go: (p: Place) => void): HTMLDialogElement {
  const put = (e: HTMLElement, x: number, z: number): HTMLElement => { e.style.left = `${((x + w.map.half) / (2 * w.map.half)) * 100}%`; e.style.top = `${((z + w.map.half) / (2 * w.map.half)) * 100}%`; return e; };
  const you = h('div', { class: 'you', role: 'img', 'aria-label': 'You are here' });
  you.innerHTML = '<svg viewBox="0 0 26 26"><path d="M13 2l8 20-8-5-8 5z" fill="#fff" stroke="#000"/></svg>';
  (you.firstElementChild as SVGElement).style.transform = `rotate(${Math.PI - at.yaw}rad)`;
  // names slide down until they no longer cover a dot
  const H = w.map.half, low = H * 0.8, dots = [...w.spots].sort((a, b) => a.z - b.z);
  const below = (p: Place): number => { let z = p.xz[1] + H * 0.02; for (const s of dots) if (Math.abs(s.x - p.xz[0]) < H * 0.27 && s.z > z - H * 0.03 && s.z < z + H * 0.14) z = s.z + H * 0.04; return z; };
  const frame = h('div', { class: 'frame' }, picture,
    ...w.spots.map((s) => put(h('div', { class: `dot${read.includes(s.moment.id) ? ' read' : ''}` }), s.x, s.z)),
    ...d.places.map((p) => { const f = places.includes(p.id); return put(h('button', { class: `pin${f ? ' found' : ''}`, disabled: !f, title: f ? `Go to ${p.name}` : 'Walk there first', click: () => { m.close(); go(p); } }, p.name), p.xz[0], Math.min(low, below(p))); }), put(you, at.x, at.z));
  const m = panel('map', 'Map', frame, h('p', {}, 'Tap a place you have found to go there. White dots are moments to read, green ones you have read.'), h('p', { class: 'src' }, 'Not to scale. Directions follow the map in Planet Hulk #2. The land is our own drawing.'));
  return m;
}

/** Everything the walk explains, as plain text for people who can't or don't want to walk. */
export function readPanel(name: string, d: WalkData): HTMLDialogElement {
  const item = (t: string, x: string, s: string): HTMLElement => h('article', {}, h('h4', {}, t), h('p', {}, x), h('p', { class: 'src' }, s));
  const spoil = d.moments.filter((m) => m.spoiler);
  return panel('read', `About ${name}`,
    h('section', {}, h('h3', {}, d.origin.title), item('How it began', d.origin.what_happens, d.origin.source)),
    h('section', {}, h('h3', {}, 'Places'), ...d.places.map((p) => item(p.name, p.what, p.named_in_comic ? p.source : `${p.source}. The comic shows this place without naming it.`))),
    h('section', {}, h('h3', {}, 'The story'), ...d.moments.filter((m) => !m.spoiler).map((m) => item(`${m.order}. ${m.title}`, m.what_happens, m.source)), spoil.length ? h('details', {}, h('summary', {}, 'How it ends (spoilers)'), ...spoil.map((m) => item(`${m.order}. ${m.title}`, m.what_happens, m.source))) : null),
    h('section', {}, h('h3', {}, 'Who and what lives here'), ...d.life.map((l) => item(l.name, `${l.what}.`.replace(/\.\.$/, '.'), l.source))),
    h('section', {}, h('h3', {}, 'What we don\u2019t know'), h('ul', {}, ...d.unknown.map((u) => h('li', {}, u))), ...(d.sources_disagree.length ? [h('h3', {}, 'Where the sources disagree'), h('ul', {}, ...d.sources_disagree.map((u) => h('li', {}, u)))] : [])),
    h('section', {}, h('h3', {}, 'About our drawing'), h('ul', {}, ...OUR_DRAWING.map((u) => h('li', {}, u)))));
}
