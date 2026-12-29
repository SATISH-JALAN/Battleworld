import { STORY } from '../config';
import type { Narrator } from '../audio/narrator';
import type { StoryUI } from '../ui/storyui';
import { Player, storyTime } from './player';
import type { Chapter, Script, Shot, StoryLine } from './script';

/** What a story needs from the pictures it is told with. */
export interface Screen { cut(c: Chapter, s: Shot, opens: boolean): void }
export interface Telling {
  script: Script; screen: Screen;
  title(c: Chapter): string; ending(c: Chapter): boolean;
  /** The words on the button that leaves. */ out: string;
  /** Whether a visitor can walk into it. */ step: boolean;
  /** Before the first chapter that gives the ending away. */ ask(t: Teller): void;
  over(t: Teller): void;
  /** Before chapter `n`, when the story gets there by itself. Return true to put up a card and wait; `go(n)` goes on. */ between?(t: Teller, n: number): boolean;
}

/** Tells one story: joins its timing, its voice and its words on screen. The recap and every domain use the same one. */
export class Teller {
  readonly player: Player; /** Whether anything has been shown yet. */ begun = false; private stopped = false; private dark = 0; private waits = false; private readonly timers = new Set<number>();
  constructor(private readonly t: Telling, private readonly ui: StoryUI, private readonly voice: Narrator, private readonly fade: (on: boolean) => void, heard: (l: StoryLine) => void) {
    this.player = new Player(t.script, t.ending, {
      line: (l) => { ui.say(l); this.speak(l); heard(l); const next = this.player.coming; if (next) voice.ahead(next.say); },
      shot: (c, s, opens) => {
        if (opens) { this.headline(); if (this.dark) { this.later(() => { fade(false); this.dark = 0; }, 90); } }
        t.screen.cut(c, s, opens);
      },
      ask: () => { voice.stop(); this.light(); t.ask(this); }, end: () => { voice.stop(); this.light(); t.over(this); },
    });
  }
  start(chapter = 0, agreed = false): void { this.stopped = false; this.waits = false; this.begun = true; this.ui.open({ out: this.t.out, step: this.t.step }); this.ui.held(false); this.ui.voiced(this.voice.on); if (agreed) this.player.allow(); this.player.go(chapter); }
  private later(f: () => void, ms: number): void { const id = window.setTimeout(() => { this.timers.delete(id); if (!this.stopped) f(); }, ms); this.timers.add(id); }
  private light(): void { this.dark = 0; this.fade(false); }
  private headline(): void { const p = this.player; this.ui.held(false); this.ui.chapter(p.chapter, this.t.script.chapters.map((c) => ({ title: this.t.title(c), shut: this.t.ending(c) && !p.open }))); }
  private speak(l: StoryLine): void { this.voice.say(l.say); }
  /** A moment of black between chapters, never a flash. */
  private through(f: () => void): void { if (this.dark) return; this.waits = false; this.dark = 1; this.voice.stop(); this.fade(true); this.later(f, STORY.fade * 1000); this.later(() => this.light(), STORY.fade * 1000 + 700); }

  update(dt: number): void {
    const p = this.player; if (!this.begun || this.stopped || this.dark || this.waits) return; // nothing runs behind the card that asks whether to begin
    const before = p.chapter, last = p.willTurn(dt, this.voice.busy);
    if (last && before + 1 < this.t.script.chapters.length) {
      if (this.t.between?.(this, before + 1)) { this.waits = true; this.voice.stop(); return; }
      this.through(() => p.go(before + 1)); return;
    }
    p.update(dt, this.voice.busy);
    if (p.phase === 'play') this.ui.progress(p.share);
  }
  back(): void { this.through(() => this.player.back()); }
  next(): void { if (this.player.phase === 'play') this.through(() => this.player.next()); }
  go(i: number): void { this.through(() => this.player.go(i)); }
  agree(): void { this.through(() => this.player.agree()); }
  hold(on = !this.player.paused): void { if (this.player.phase !== 'play' || this.waits) return; this.player.paused = on; this.voice.hold(on); this.ui.held(on); if (!on) this.ui.wake(); }
  /** The voice was switched on or off: the line that is showing is read from its start. */
  voiced(): void { this.ui.voiced(this.voice.on); this.voice.stop(); if (this.voice.on && this.player.phase === 'play' && !this.waits) { this.player.again(); if (this.player.paused) this.hold(false); } }
  get playing(): boolean { return this.begun && !this.stopped && !this.waits && this.player.phase === 'play' && !this.player.paused; }
  /** A card stands between two chapters. */ get waiting(): boolean { return this.waits; }
  get minutes(): number { return Math.max(1, Math.round(storyTime(this.t.script) / 60)); }
  stop(): void { this.stopped = true; for (const t of this.timers) clearTimeout(t); this.timers.clear(); this.light(); this.voice.stop(); this.ui.close(); }
}
