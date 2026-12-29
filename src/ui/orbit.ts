import { DOMAINS, byId, rulerLine, sourceLines, WALKABLE } from '../data/content';
import { TOUR, TOUR_SOURCE } from '../data/tour';
import type { Domain } from '../data/types';
import type { Store } from '../state/save';
import { onward, PATH, type Onward } from '../story/path';
import { FILMS, SAGA } from '../story/script';
import { h, show } from './dom';

export interface OrbitEvents { choose(d: Domain | null): void; /** Plays its story. */ enter(d: Domain): void; /** Straight to walking. */ walk(d: Domain): void; recap(): void; /** Plays the film of a domain that has no land yet. */ watch(d: Domain): void; /** Goes on to the next story. */ onward(on: Onward): void; /** The main story, from where the visitor left it. */ saga(): void; read(d: Domain): void; share(d: Domain): void; menu(): void; touched(): void }
export const NOTICE = 'Unofficial fan project, not affiliated with or endorsed by Marvel or Disney. Battleworld and its characters belong to their owners. Facts from Secret Wars (2015) and its tie-in series. Shapes and drawings are our own.';

/** Everything on screen while the planet turns: title, tour, list and cards. Texts come from data/ only. */
export class OrbitUI {
  readonly root = h('div', { class: 'pass' });
  private readonly hint = h('p', { id: 'hint' }, 'Drag to spin. Tap a domain to fly there.');
  private readonly tag = h('div', { id: 'tag' });
  private readonly note = h('p', { id: 'note' }, NOTICE);
  private readonly card = h('section', { id: 'card', 'aria-live': 'polite', hidden: true });
  private readonly list: HTMLElement; private readonly listButton: HTMLButtonElement; private readonly find: HTMLInputElement; private readonly rows: HTMLElement;
  private readonly label = 'Watch the story';
  private enterButton: HTMLButtonElement | null = null; private stop = -1; private domain: Domain | null = null;

  private readonly go = h('button', { class: 'go', hidden: true, click: () => { this.on.touched(); if (this.main) { this.on.saga(); return; } const on = this.next; if (on) this.on.onward(on); } }, 'Continue the story');
  private readonly tourButton = h('button', { class: 'go', click: () => { this.on.touched(); this.tour(0); } }, 'Take the tour');

  constructor(private readonly store: Store, private readonly on: OrbitEvents) {
    this.find = h('input', { type: 'search', placeholder: 'Search domains', 'aria-label': 'Search domains by name, ruler or person', autocomplete: 'off', input: () => this.filter() });
    this.rows = h('ul');
    const none = h('p', { class: 'none', hidden: true }, 'No domain matches. Try a ruler or a character.');
    this.list = h('aside', { id: 'list', hidden: true }, this.find, this.rows, none);
    for (const d of [...DOMAINS].sort((a, b) => a.name.localeCompare(b.name))) {
      const dot = h('i');
      dot.style.background = d.illustration.colour;
      const li = h('li', {}, h('button', { click: () => this.choose(d) }, dot, d.name, WALKABLE[d.id] ? h('small', {}, 'Walk') : FILMS[d.id] ? h('small', {}, 'Watch') : null));
      li.dataset.k = [d.name, d.ruler, ...d.people].join(' ').toLowerCase();
      this.rows.append(li);
    }
    this.listButton = h('button', { 'aria-expanded': 'false', 'aria-controls': 'list', click: () => this.toggleList() }, 'All domains');
    this.root.append(
      h('header', {}, h('div', {}, h('h1', {}, 'Battleworld'), this.hint), h('div', { id: 'top' }, this.go, this.tourButton, h('button', { click: () => { this.on.touched(); this.on.recap(); } }, 'Recap'), this.listButton, h('button', { click: () => this.on.menu() }, 'Menu'))),
      this.list, this.tag, this.note, this.card);
  }
  get cardOpen(): boolean { return !this.card.hidden; }
  get listOpen(): boolean { return !this.list.hidden; }
  /** The next story, for someone who has begun watching them. */
  private get next(): Onward | null { const w = this.store.data.watched; return w.length ? onward([...w].reverse().find((id) => PATH.some((s) => s.id === id)) ?? null, w) : null; }
  /** The main story is there and not over: it comes before all others. */
  private get main(): boolean { return !!SAGA && this.store.data.saga < SAGA.chapters.length; }
  visible(on: boolean): void {
    show(this.root, on); if (!on) { this.hover(null, 0, 0); return; }
    const main = this.main, begun = this.store.data.saga, next = main ? null : this.next; show(this.go, main || !!next);
    this.go.textContent = main ? (begun ? 'Go on with the story' : 'Play the story') : 'Continue the story'; this.go.title = main ? `${SAGA!.title}: ${SAGA!.chapters[begun]!.title}` : next ? next.say : ''; this.tourButton.classList.toggle('go', !main && !next);
  }
  quiet(): void { this.hint.style.opacity = '0'; }

  toggleList(): void {
    const open = !this.listOpen;
    show(this.list, open); this.listButton.setAttribute('aria-expanded', String(open));
    if (open && matchMedia('(pointer: fine)').matches) this.find.focus();
  }
  private filter(): void {
    const q = this.find.value.trim().toLowerCase();
    let n = 0;
    for (const li of this.rows.children as HTMLCollectionOf<HTMLElement>) { li.hidden = !li.dataset.k!.includes(q); if (!li.hidden) n++; }
    show(this.list.querySelector<HTMLElement>('.none')!, n === 0);
  }
  hover(d: Domain | null, x: number, y: number): void {
    const on = !!d && d !== this.domain;
    this.tag.style.opacity = on ? '1' : '0';
    if (!on) return;
    this.tag.textContent = d.name;
    this.tag.style.transform = `translate(${Math.min(x + 16, innerWidth - this.tag.offsetWidth - 8)}px,${y + 14}px)`;
  }

  tour(i: number): void {
    const t = TOUR[i];
    if (!t) return this.choose(null);
    this.stop = i; this.domain = null; this.enterButton = null;
    show(this.list, false); this.listButton.setAttribute('aria-expanded', 'false');
    this.on.choose(byId(t.domain));
    this.open(h('h2', {}, t.title), h('p', { class: 'who' }, `Tour, ${i + 1} of ${TOUR.length}`), h('p', {}, t.text), h('p', { class: 'src' }, TOUR_SOURCE),
      h('div', { class: 'row' }, h('button', { disabled: i === 0, click: () => this.tour(i - 1) }, 'Back'), h('button', { class: 'go', click: () => (i === TOUR.length - 1 ? this.choose(null) : this.tour(i + 1)) }, i === TOUR.length - 1 ? 'Explore' : 'Next')));
  }

  choose(d: Domain | null): void {
    this.stop = -1; this.domain = d; this.enterButton = null;
    show(this.list, false); this.listButton.setAttribute('aria-expanded', 'false');
    this.on.choose(d);
    if (!d) { show(this.card, false); show(this.note, true); return; }
    this.store.see(d.id);
    const rows: [string, string | null][] = [['People', d.people.slice(0, 5).join('; ')], ['Places', d.places.join('; ')], ['Based on', d.echoes], ['Read it in', d.series.join(', ')], ['Sources differ', d.sources_disagree]];
    const world = WALKABLE[d.id], got = world && this.store.data.found[d.id];
    if (world) this.enterButton = h('button', { class: 'go watch', click: () => this.on.enter(d) }, this.label);
    this.open(
      h('h2', {}, d.name), h('p', { class: 'who' }, rulerLine(d)), h('p', {}, d.what_it_is),
      got && (got.places.length || got.moments.length) ? h('p', { class: 'got' }, `You have found ${got.places.length} of ${world.places.length} places and read ${got.moments.length} of ${world.moments.length} moments.`) : null,
      world ? h('div', { class: 'row' }, this.enterButton, h('button', { click: () => this.on.walk(d) }, 'Walk around'), h('button', { click: () => this.on.read(d) }, 'Read instead')) : FILMS[d.id] ? h('div', { class: 'row' }, h('button', { class: 'go watch', click: () => this.on.watch(d) }, this.label)) : h('p', { class: 'soon' }, 'Its story is still to come'),
      h('dl', {}, ...rows.filter((r) => r[1]).flatMap(([a, b]) => [h('dt', {}, a), h('dd', {}, b)])),
      h('details', {}, h('summary', {}, 'What happens here (spoilers)'), h('p', {}, d.story + (d.ruler_later ? ` Who rules next: ${d.ruler_later.replace(/\.$/, '')}.` : ''))),
      h('details', {}, h('summary', {}, 'Where this comes from'), ...sourceLines(d).map((s) => h('p', {}, s.link ? h('a', { href: s.link, target: '_blank', rel: 'noopener' }, s.title) : s.title, s.note ? h('span', { class: 'src' }, ` ${s.note}`) : null)), d.checked === 'comic' ? null : h('p', { class: 'src' }, 'This entry rests on reference pages. The comic itself has not been checked yet.')),
      h('div', { class: 'row' }, h('button', { click: () => this.on.share(d) }, 'Share')));
  }
  private open(...kids: (Node | null)[]): void {
    this.card.replaceChildren(h('button', { class: 'x', 'aria-label': 'Back to orbit', click: () => this.choose(null) }, '\u00d7'), ...kids.filter((x): x is Node => !!x));
    this.card.scrollTop = 0; show(this.card, true); show(this.note, false); this.quiet();
    this.tag.style.opacity = '0';
  }
  /** Shows loading on the Enter button once it has been pressed. */
  progress(share: number | null): void {
    if (!this.enterButton || !this.domain) return;
    this.enterButton.disabled = share !== null;
    this.enterButton.textContent = share === null ? this.label : `Getting ${this.domain.name} ready, ${Math.round(share * 100)}%`;
  }
  /** Escape steps back one level. Returns false when there was nothing to close. */
  back(): boolean {
    if (this.listOpen) { this.toggleList(); this.listButton.focus(); return true; }
    if (this.cardOpen) { this.choose(null); return true; }
    return false;
  }
  get touring(): boolean { return this.stop >= 0; }
}
