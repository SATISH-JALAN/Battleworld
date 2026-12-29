import type { StoryLine } from '../story/script';
import { h, show } from './dom';

export interface ChapterInfo { title: string; /** Gives the ending away, and the visitor has not asked for it yet. */ shut: boolean }
/** One of the big choices on a card. */
export interface Choice { title: string; text: string; go(): void; /** Seconds after which this happens by itself, unless the visitor touches anything first. */ after?: number }
export interface StoryEvents { back(): void; next(): void; hold(): void; go(chapter: number): void; voice(): void; out(): void; /** Into the world, at this chapter's place. */ step(): void; agree(): void }

/** The screen while a story plays: what is said and where it comes from, the chapters, and a few plain controls. */
export class StoryUI {
  readonly root = h('div', { id: 'story', hidden: true });
  private readonly words = h('p', { class: 'words' }); private readonly source = h('small');
  private readonly line = h('div', { class: 'line' }, this.words, this.source);
  private readonly title = h('b'); private readonly count = h('small');
  private readonly ticks = h('div', { class: 'ticks', role: 'group', 'aria-label': 'Chapters' });
  private readonly hold: HTMLButtonElement; private readonly voice: HTMLButtonElement; private readonly step: HTMLButtonElement; private readonly back: HTMLButtonElement; private readonly next: HTMLButtonElement; private readonly out: HTMLButtonElement;
  private readonly bar: HTMLElement; private readonly card = h('section', { class: 'card', hidden: true });
  private timer = 0; private ends = false; private count_ = 0;
  constructor(private readonly on: StoryEvents) {
    this.back = h('button', { click: () => on.back() }, 'Back'); this.hold = h('button', { click: () => on.hold() }, 'Pause'); this.next = h('button', { click: () => on.next() }, 'Next');
    this.step = h('button', { class: 'go', click: () => on.step() }, 'Step in here'); this.voice = h('button', { click: () => on.voice() }); this.out = h('button', { click: () => on.out() });
    this.bar = h('div', { class: 'bar2' }, this.back, this.hold, this.next, this.step);
    this.root.append(h('div', { class: 'head' }, h('div', { class: 'what' }, this.title, this.count, this.ticks), h('div', { class: 'tools' }, this.voice, this.out)), h('div', { class: 'foot' }, this.line, this.bar), this.card);
    this.root.addEventListener('pointermove', () => this.wake());
    for (const e of ['pointerdown', 'keydown'] as const) this.card.addEventListener(e, () => this.stay());
  }
  /**
   * The first time a browser draws a soft shadow or a fade it has to prepare for it, which stopped the picture for half a second when the first story opened.
   * This draws every look of this screen once, too faint to see, while the loading screen is up.
   */
  warm(): void {
    const looks = [() => { this.film(false); this.say({ say: 'Ready', source: 'Ready' } as StoryLine); }, () => this.film(true), () => { show(this.line, false); this.card.replaceChildren(h('h2', {}, 'Ready'), h('div', { class: 'choices' }, h('button', {}, h('b', {}, 'Ready'), h('span', {}, 'Ready')))); show(this.card, true); }];
    this.title.textContent = this.count.textContent = this.out.textContent = this.voice.textContent = 'Ready'; this.ticks.replaceChildren(h('button', { class: 'now' }, h('i')));
    this.root.classList.add('warm'); this.root.inert = true; show(this.root, true);
    const go = (i: number): void => { if (!this.root.classList.contains('warm')) return; if (i === looks.length) { this.cool(); show(this.root, false); return; } looks[i]!(); setTimeout(() => go(i + 1), 260); };
    go(0);
  }
  private cool(): void { this.root.classList.remove('warm', 'film'); this.root.inert = false; this.card.replaceChildren(); show(this.card, false); if (this.title.textContent === 'Ready') { this.title.textContent = this.count.textContent = ''; this.ticks.replaceChildren(); } }
  /** `step` is false for a story nobody can walk into. */
  open(o: { out: string; step: boolean }): void { this.cool(); this.out.textContent = o.out; this.ends = false; show(this.step, o.step); show(this.root, true); show(this.card, false); show(this.line, false); this.wake(); }
  close(): void { this.stay(); show(this.root, false); }
  get shown(): boolean { return !this.root.hidden && !this.root.classList.contains('warm'); }

  chapter(i: number, all: readonly ChapterInfo[]): void {
    this.stay();
    this.title.textContent = all[i]!.title; this.count.textContent = `${i + 1} of ${all.length}`; this.ends = false;
    this.ticks.replaceChildren(...all.map((c, n) => h('button', { class: n < i ? 'past' : n === i ? 'now' : '', 'aria-current': n === i ? 'step' : undefined, 'aria-label': c.shut ? `Chapter ${n + 1}, part of the ending` : `Chapter ${n + 1}, ${c.title}`, click: () => this.on.go(n) }, h('i'))));
    show(this.card, false); show(this.bar, true); this.wake();
  }
  progress(share: number): void { const e = this.ticks.querySelector<HTMLElement>('.now i'); if (e) e.style.setProperty('--at', String(Math.min(1, share))); }
  say(l: StoryLine): void {
    this.words.textContent = l.say; this.source.textContent = l.source; this.line.className = `line ${l.voice ?? ''}`; show(this.line, true);
    this.line.classList.remove('in'); void this.line.offsetWidth; this.line.classList.add('in');
  }
  /** Real film gets plain captions; the drawn-live picture keeps its comic boxes. */
  film(on: boolean): void { this.root.classList.toggle('film', on); }
  held(on: boolean): void { this.hold.textContent = on ? 'Play' : 'Pause'; this.root.classList.toggle('held', on); }
  voiced(on: boolean): void { this.voice.textContent = on ? 'Voice on' : 'Voice off'; this.voice.setAttribute('aria-pressed', String(on)); }
  /** A question or an ending, in the middle of the screen. With `choices`, those come first and the text is small print. */
  ask(title: string, text: string[], buttons: [string, () => void][], choices: Choice[] = []): void {
    this.stay();
    this.ends = true; show(this.line, false); show(this.bar, false);
    const row = h('div', { class: 'row' }, ...buttons.map(([t, f], i) => h('button', { class: i || choices.length ? '' : 'go', click: f }, t))), words = text.map((t) => h('p', { class: choices.length ? 'src' : '' }, t));
    const big = h('div', { class: 'choices' }, ...choices.map((c) => h('button', { click: () => c.go() }, h('b', {}, c.title), h('span', {}, c.text))));
    this.card.replaceChildren(h('h2', {}, title), ...(choices.length ? [big, row, ...words] : [...words, row])); this.card.classList.toggle('wide', choices.length > 1);
    show(this.card, true); this.root.classList.remove('calm'); this.card.querySelector('button')!.focus({ preventScroll: true });
    const soon = choices.findIndex((c) => c.after); if (soon >= 0) this.soon(choices[soon]!, big.children[soon] as HTMLElement);
  }
  /** Counts down on the button of the choice that happens by itself. */
  private soon(c: Choice, button: HTMLElement): void {
    let left = c.after!; const say = h('small', { 'aria-hidden': 'true' }), tell = (): void => { say.textContent = `Goes on by itself in ${left}`; };
    button.append(say); button.classList.add('soon'); button.style.setProperty('--wait', `${left}s`); tell();
    this.count_ = window.setInterval(() => { if (document.hidden) return; if (--left > 0) tell(); else { this.stay(); c.go(); } }, 1000);
  }
  /** Nothing happens by itself any more. */
  private stay(): void { if (!this.count_) return; clearInterval(this.count_); this.count_ = 0; for (const b of this.card.querySelectorAll('.soon')) { b.classList.remove('soon'); b.querySelector('small')?.remove(); } }
  /** Controls fade while nobody touches anything, so the picture is all there is. */
  wake(): void { this.root.classList.remove('calm'); clearTimeout(this.timer); this.timer = window.setTimeout(() => { if (!this.ends && !this.root.classList.contains('held') && !this.root.querySelector(':focus-visible')) this.root.classList.add('calm'); }, 4200); }
}
