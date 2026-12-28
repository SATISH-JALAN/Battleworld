import { STORY } from '../config';
import { wordCount, type Chapter, type Script, type Shot, type StoryLine } from './script';

export interface PlayerEvents {
  /** A new sentence begins. */ line(l: StoryLine): void;
  /** The picture changes. */ shot(c: Chapter, s: Shot, opens: boolean): void;
  /** The next chapter gives the ending away: ask first. */ ask(): void;
  end(): void;
}
/** Seconds a line needs without a voice, for a calm reader. */
export const readingTime = (l: StoryLine): number => wordCount(l.say) / STORY.words + STORY.settle;
export const shotTime = (s: Shot): number => Math.max(s.least ?? 0, s.lines.reduce((a, l) => a + readingTime(l) + STORY.gap, 0));
export const storyTime = (s: Script): number => s.chapters.flatMap((c) => c.shots).reduce((a, x) => a + shotTime(x), 0);

/** Keeps a story's time. It knows nothing about pictures, voices or the page, so it can be tested. */
export class Player {
  chapter = 0; shot = 0; line = 0;
  /** `ask` and `end` wait for the visitor. */
  phase: 'play' | 'ask' | 'end' = 'play';
  paused = false;
  /** Seconds since this picture and this chapter began. */
  at = 0; since = 0;
  private said = 0; private rest = 0; private agreed = false;
  constructor(readonly script: Script, private readonly ending: (c: Chapter) => boolean, private readonly on: PlayerEvents) {}

  get now(): Chapter { return this.script.chapters[this.chapter]!; }
  get picture(): Shot { return this.now.shots[this.shot]!; }
  /** The first chapter that gives the ending away, or the number of chapters when none does. */
  get guarded(): number { const i = this.script.chapters.findIndex(this.ending); return i < 0 ? this.script.chapters.length : i; }
  get open(): boolean { return this.agreed; }

  /** Goes to the start of a chapter. An ending is only shown after the visitor said yes. */
  go(i: number): void {
    const n = Math.max(0, i);
    this.paused = false;
    if (n >= this.script.chapters.length) { this.phase = 'end'; this.on.end(); return; }
    if (this.ending(this.script.chapters[n]!) && !this.agreed) { this.phase = 'ask'; this.on.ask(); return; }
    this.phase = 'play'; this.chapter = n; this.since = 0; this.cut(0, true);
  }
  /** Yes, show the ending. */
  agree(): void { this.agreed = true; this.go(this.guarded); }
  /** The visitor said yes earlier in this visit. */
  allow(): void { this.agreed = true; }
  /** Says the line that is showing once more. */
  again(): void { if (this.phase === 'play') this.speak(this.line); }
  next(): void { if (this.phase === 'play') this.go(this.chapter + 1); }
  /** Back to the start of this chapter, or to the one before when it has only just begun. */
  back(): void { this.go(this.phase !== 'play' ? this.chapter : this.since > STORY.again ? this.chapter : this.chapter - 1); }

  private cut(shot: number, opens: boolean): void {
    this.shot = shot; this.at = 0; this.on.shot(this.now, this.picture, opens); this.speak(0);
  }
  private speak(line: number): void { this.line = line; this.said = 0; this.rest = 0; this.on.line(this.picture.lines[line]!); }

  private over(voice: boolean | null, said: number): boolean {
    const l = this.picture.lines[this.line]!, need = readingTime(l);
    // a voice may take longer than planned; one that got stuck must not hold up the story
    return voice === null ? said >= need : (!voice && said >= wordCount(l.say) / STORY.quick + 0.8) || said > need * 1.8 + 5;
  }
  /** The line after this one, within the chapter. */
  get coming(): StoryLine | undefined { return this.picture.lines[this.line + 1] ?? this.now.shots[this.shot + 1]?.lines[0]; }
  private get lastLine(): boolean { return this.line + 1 >= this.picture.lines.length; }
  /** Whether the next step leaves this chapter, so the screen can darken first. */
  willTurn(dt: number, voice: boolean | null): boolean {
    return this.phase === 'play' && !this.paused && this.lastLine && this.shot + 1 >= this.now.shots.length && this.over(voice, this.said + dt) && this.rest + dt >= STORY.gap && this.at + dt >= (this.picture.least ?? 0);
  }
  /** `voice` is whether someone is still speaking, or null when nobody speaks and people read. */
  update(dt: number, voice: boolean | null): void {
    if (this.phase !== 'play' || this.paused) return;
    this.at += dt; this.since += dt; this.said += dt;
    if (!this.over(voice, this.said)) { this.rest = 0; return; }
    this.rest += dt;
    const last = this.lastLine;
    if (this.rest < (last ? STORY.gap : STORY.gap * 0.5) || (last && this.at < (this.picture.least ?? 0))) return;
    if (!last) this.speak(this.line + 1);
    else if (this.shot + 1 < this.now.shots.length) this.cut(this.shot + 1, false);
    else this.go(this.chapter + 1);
  }
  /** How much of the chapter is over, 0 to 1. */
  get share(): number { const S = this.now.shots, all = S.reduce((a, x) => a + shotTime(x), 0); return (S.slice(0, this.shot).reduce((a, x) => a + shotTime(x), 0) + shotTime(this.picture) * this.move) / all; }
  /** How far the camera has moved, 0 to 1. Its last fifth takes as long as it must, because a voice can't be hurried. */
  get move(): number { return glide(this.at / shotTime(this.picture)); }
}
export const glide = (x: number): number => (x < 0.8 ? Math.max(0, x) : 0.8 + 0.2 * (1 - Math.exp(-(x - 0.8) / 0.2)));
