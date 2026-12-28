/** Everything that is watched: the recap on the globe and each domain's story, with the way in and out of them. */
import * as THREE from 'three';
import { Narrator } from '../audio/narrator';
import type { Sound } from '../audio/sound';
import { QUALITY, STORY } from '../config';
import { byId, WALKABLE } from '../data/content';
import type { Domain, WalkData } from '../data/types';
import type { Film, Frame } from '../domains';
import type { Pose } from '../engine/dive';
import { Progress } from '../engine/load';
import type { Explore } from '../explore/explore';
import type { Recap } from '../recap/recap';
import type { Flow } from '../state/flow';
import type { Store } from '../state/save';
import { Clips } from '../story/clips';
import { onward, type Onward } from '../story/path';
import { shotTime } from '../story/player';
import { FILMS, RECAP, STORIES, type Chapter, type Script, type Shot, type StoryLine } from '../story/script';
import { Teller } from '../story/teller';
import { StoryUI, type Choice } from '../ui/storyui';
import type { Stage, Visit } from './stage';

export interface ShowParts {
  base: string; calm: boolean; flow: Flow; store: Store; sound: Sound;
  stage(): Stage; explore(): Explore | null;
  /** Darkens the screen, or clears it. */ fade(on: boolean): void;
  /** For screen readers, when no voice reads the line. */ tell(text: string): void;
  loading(text: string | null): void; toast(text: string): void;
  /** Whether the story the visitor stepped out of is still waiting. */ resumes(on: boolean): void;
  /** From the globe into a domain that can be walked: its story starts as soon as it has loaded. */ enter(id: string): void;
}
/** The spoken lines never quote the comic. This says what they are and where to read the real thing. */
const told = (read: string): string => `Told here in our own words. How the people and places look is our own design. The real thing is ${read}, written and drawn far better than this.`;

export class Show {
  readonly ui: StoryUI; readonly voice: Narrator; /** Finished film, where there is any. */ readonly clips: Clips;
  private teller: Teller | null = null; private space: Recap | null = null; private film: Film | null = null;
  private readonly pose: Pose = { position: new THREE.Vector3(), look: new THREE.Vector3(), fov: 50 };
  private wait: { chapter: number; agreed: boolean } | null = null; private tick = 0; private quiet = false; /** Whether what is watched now is film over the globe, not the recap. */ private reel = false;
  /** The story to go on to once the camera is back over the globe. */ private then: Onward | null = null; /** The film that was watched last, so the globe can show its card. */ last: string | null = null;
  constructor(private readonly p: ShowParts) {
    this.clips = new Clips(p.base, p.calm);
    this.voice = new Narrator(p.store.data.narrate, p.base, p.store.data.voice); void this.voice.load();
    this.ui = new StoryUI({
      back: () => this.teller?.back(), next: () => this.teller?.next(), hold: () => this.teller?.hold(), go: (i) => this.teller?.go(i), agree: () => this.teller?.agree(),
      voice: () => this.narrate(!this.voice.on), out: () => this.out(), step: () => this.step(),
    });
    this.ui.warm();
  }
  narrate(on: boolean): void { this.voice.on = on; this.p.store.data.narrate = on; this.p.store.write(); if (this.teller) this.teller.voiced(); else this.ui.voiced(on); }
  speaker(name: string): void { this.voice.wanted = name; this.p.store.data.voice = name; this.p.store.write(); }
  get shown(): boolean { return this.teller !== null; }
  get playing(): boolean { return this.teller?.playing ?? false; }
  hold(on: boolean): void { this.teller?.hold(on); }
  /** The clip for this picture, and the one that follows it, so it can load meanwhile. Endings are not loaded before the visitor asked for them. */
  private roll(s: Script, c: Chapter, x: Shot, key: (c: Chapter, x: Shot) => string, shut: (c: Chapter) => boolean): void {
    const all = s.chapters.flatMap((ch) => ch.shots.map((sh) => [ch, sh] as const)), n = all.findIndex(([ch, sh]) => ch === c && sh === x), next = all[n + 1];
    this.clips.cut(key(c, x), next && !shut(next[0]) ? key(...next) : null);
  }

  private turning = false;
  private dark(f: () => void): void { if (this.turning) return; this.turning = true; this.p.fade(true); setTimeout(() => { this.turning = false; f(); setTimeout(() => this.p.fade(false), 60); }, STORY.fade * 1000); }
  private readonly heard = (l: StoryLine): void => { if (!this.voice.on) this.p.tell(l.say); };
  private readonly fade = (on: boolean): void => this.p.fade(on);

  // ---------- the recap ----------
  async recap(): Promise<void> {
    const { flow, base, calm } = this.p, s = this.p.stage();
    if (!flow.send('recap')) return;
    this.reel = false; this.last = null;
    try {
      const { Recap } = await import('../recap/recap');
      this.space ??= await Recap.load(base, QUALITY[s.q.tier], s.planet, calm, s.r, new Progress((x) => this.p.loading(`Getting the recap ready, ${Math.round(x * 100)}%`)), this.voice.load());
    } catch (e) { console.error(e); this.p.loading(null); flow.send('home'); this.p.toast('The recap didn\u2019t load. Check your connection and try again.'); return; }
    this.p.loading(null);
    if (flow.state !== 'recap') return;
    this.teller = new Teller({
      script: RECAP, out: 'Back to the planet', step: false, title: (c) => c.title!, ending: () => false, screen: { cut: (_c, x) => this.space!.cut(x.id) }, ask() { /* nothing here is held back */ },
      over: (t) => {
        this.p.store.watch(RECAP.id);
        const on = onward(RECAP.id, this.p.store.data.watched);
        this.ui.ask('And that is Battleworld', [told('Secret Wars #1 to #6 (2015)')], [['Watch again', () => t.go(0)]], [...(on ? [this.forth(on, 'Start the story')] : []), { title: 'Choose for yourself', text: 'Go back to the planet and pick any domain.', go: () => this.out() }]);
      },
    }, this.ui, this.voice, this.fade, this.heard);
    const t = this.teller;
    this.ui.open({ out: 'Back to the planet', step: false }); this.ui.voiced(this.voice.on);
    this.ui.ask('How everyone ended up here', [`A recap of what happened before the story begins, in about ${t.minutes} minutes.`, 'It tells how Doom got his power, which the comic keeps for issue #5.'], [['Play the recap', () => this.dark(() => t.start())], ['Not now', () => this.out()]]);
  }

  // ---------- a story that is only watched ----------
  /** For a domain without land to walk on yet: its film, over the globe. */
  async watch(d: Domain, way?: string): Promise<void> {
    const { flow } = this.p, film = FILMS[d.id];
    if (!film || !(flow.state === 'recap' || flow.send('recap'))) return;
    this.reel = true; this.last = d.id;
    // on the way from another story, the globe turns to this domain while the storyteller leads over to it
    const script: Script = way ? { ...film, chapters: [{ title: `On to ${d.name.replace(/^The /, 'the ')}`, shots: [{ id: 'way', least: STORY.way, lines: [{ say: way, facts: [], source: d.series.join(', ') }] }] }, ...film.chapters] } : film;
    if (way) this.p.stage().planet.choose(d.number);
    await Promise.all([this.voice.load(), this.clips.open(d.id)]);
    if (flow.state !== 'recap') return;
    const shut = (c: Chapter): boolean => !!c.ending;
    this.teller = new Teller({
      script, out: 'Back to the planet', step: false, title: (c) => c.title!, ending: shut,
      screen: { cut: (c, x) => this.roll(script, c, x, (ch, sh) => `${ch.moment}/${sh.id}`, (ch) => shut(ch) && !this.teller?.player.open) },
      ask: (t) => { this.ui.ask('The rest gives the ending away', [`The last chapter tells how the story of ${d.name} ends. You can stop here and read it in the comic instead.`], [['Show the ending', () => t.agree()], ...this.past(d.id), ['Back to the planet', () => this.out()]]); },
      over: (t) => this.finish(d.id, script, t, 'Back to the planet'),
    }, this.ui, this.voice, this.fade, this.heard);
    const t = this.teller; this.ui.voiced(this.voice.on); if (way) t.start(); else this.dark(() => t.start());
  }

  // ---------- a domain's story ----------
  private get data(): WalkData { return WALKABLE[this.p.stage().visit!.id]!; }
  has(id: string): boolean { return !!STORIES[id]; }
  /** Sets up the first picture, so the book's last page can show it. */
  ready(v: Visit): void {
    const first = STORIES[v.id]!.chapters[0]!; let set = false;
    this.film = v.world.film; this.wait = null; void this.voice.load(); void this.clips.open(v.id);
    this.p.stage().opening = () => { if (!set) { set = true; this.p.explore()?.hide(true); this.film!.cut(first.moment!, first.shots[0]!.id, true); } return { pose: this.pose, frame: this.look(0, 0) }; };
  }
  private look(k: number, at: number): Frame { return this.film!.frame(k, at, this.p.stage().aspect, this.p.calm, this.pose); }
  /** Starts the story, or goes on where the visitor stepped out of it. */
  story(chapter = this.wait?.chapter ?? 0, agreed = this.wait?.agreed ?? false): void {
    const v = this.p.stage().visit!, script = STORIES[v.id]!, data = this.data, name = byId(v.id)!.name, moment = (c: Chapter) => data.moments.find((m) => m.id === c.moment)!;
    this.film = v.world.film; this.p.stage().opening = null; this.p.explore()?.hide(true); this.wait = null;
    this.teller = new Teller({
      script, out: 'Back to orbit', step: true, title: (c) => moment(c).title, ending: (c) => moment(c).spoiler, screen: { cut: (c, x, opens) => { this.film!.cut(c.moment!, x.id, opens); this.roll(script, c, x, (ch, sh) => `${ch.moment}/${sh.id}`, (ch) => moment(ch).spoiler && !this.teller?.player.open); } },
      ask: (t) => { this.ui.ask('The rest gives the ending away', [`The last ${script.chapters.length - t.player.guarded} chapters tell how ${script.title} ends. You can stop here, walk around ${name}, and read the ending in the comic instead.`], [['Show the ending', () => t.agree()], [`Walk around ${name}`, () => this.step()], ...this.past(v.id), ['Back to orbit', () => this.out()]]); },
      over: (t) => this.finish(v.id, script, t, 'Back to orbit'),
    }, this.ui, this.voice, this.fade, this.heard);
    this.teller.start(chapter, agreed);
  }
  // ---------- from one story to the next ----------
  private forth(on: Onward, title = 'Continue the story'): Choice { return { title, text: on.say, go: () => this.go(on) }; }
  /** For someone who would rather read the ending: on to the next story. */
  private past(id: string): [string, () => void][] { const on = onward(id, this.p.store.data.watched, false); return on ? [['Skip to the next story', () => this.go(on)]] : []; }
  /** A story is over: step inside, or go on to the next one. */
  private finish(id: string, s: Script, t: Teller, out: string): void {
    const { store } = this.p, name = byId(id)!.name; store.watch(id);
    const on = onward(id, store.data.watched), inside: Choice[] = WALKABLE[id] ? [{ title: `Go inside ${name}`, text: 'Walk around, and stand where it all happened.', go: () => this.step() }] : [];
    this.ui.ask(s.title, [...(on ? [] : ['You have now seen every story that is ready. More are on the way.']), told(s.read)], [['Watch again', () => t.go(0)], [out, () => this.out()]], [...inside, ...(on ? [this.forth(on)] : [])]);
  }
  /** On to another story, by way of the globe. */
  go(on: Onward): void {
    const { flow } = this.p, d = byId(on.id)!;
    if (flow.state === 'story') { this.then = on; this.out(); }
    else if (WALKABLE[on.id]) { if (flow.state === 'recap') this.leave(() => this.p.enter(on.id)); else this.p.enter(on.id); }
    else if (flow.state === 'recap') this.dark(() => { this.teller?.stop(); this.clips.close(); this.ui.film(false); void this.watch(d, on.say); });
    else void this.watch(d, on.say);
  }
  /** Back over the globe. Returns whether there is a story to go on to, which then starts. */
  carry(): boolean { const on = this.then; this.then = null; if (on) setTimeout(() => this.go(on), 250); return !!on; }

  /** Out of the picture and into the world, at the place this chapter tells about. */
  step(): void {
    const { flow } = this.p, t = this.teller, v = this.p.stage().visit;
    if (!t || !v || flow.state !== 'story') return;
    const pl = t.player, over = pl.phase === 'end', spot = over ? undefined : v.world.spots.find((s) => s.moment.id === pl.now.moment);
    this.wait = over ? null : { chapter: pl.phase === 'ask' ? pl.guarded : pl.chapter, agreed: pl.open };
    this.dark(() => { this.close(); const e = this.p.explore()!; e.hide(false); if (spot) e.travel(spot.x, spot.z + 2); else e.travel(...v.world.spawn.at, v.world.spawn.yaw); this.p.resumes(!!this.wait); flow.send('stepIn'); });
  }
  /** From walking back to the story. */
  again(fromStart = false): void { if (fromStart) this.wait = null; this.dark(() => { if (this.p.flow.send('story')) this.story(); }); }
  private close(): void { this.teller?.stop(); this.teller = null; this.clips.close(); this.film?.stop(); this.hush(false); }
  /** Leaves: from the recap to the globe, from a story to orbit. */
  out(): void {
    const { flow } = this.p;
    if (flow.state === 'recap') this.leave();
    else if (flow.state === 'story') { this.teller?.stop(); this.teller = null; this.clips.close(); this.hush(false); flow.send('leave'); }
  }
  private leave(after?: () => void): void { this.dark(() => { this.teller?.stop(); this.teller = null; this.clips.close(); this.ui.film(false); this.hush(false); this.p.flow.send('home'); after?.(); }); }
  /** Where the camera is, for the flight out. */
  get from(): Pose { return this.pose; }
  gone(): void { this.film = null; this.wait = null; }

  key(e: KeyboardEvent): void {
    const t = this.teller; if (!t) return;
    const button = !!(e.target as HTMLElement).closest?.('button');
    if (e.key === 'Escape') this.out();
    else if (e.key === 'ArrowRight') t.next(); else if (e.key === 'ArrowLeft') t.back();
    else if (e.key === ' ' && !button) { e.preventDefault(); t.hold(); }
    this.ui.wake();
  }
  private shook: Shot | null = null;
  /** The deep sound of falling stone, once for each picture that asks for it. */
  private shake(x: Shot, at: number): void { if (!x.rumble || at < x.rumble[0]) { if (this.shook === x) this.shook = null; return; } if (this.shook !== x) { this.shook = x; this.p.sound.rumble(x.rumble[1], x.rumble[2]); } }
  /** Music and wind step back while someone speaks. */
  private hush(on: boolean): void { if (on !== this.quiet) { this.quiet = on; this.p.sound.duck(on); } }
  draw(dt: number): void {
    const s = this.p.stage(), t = this.teller, pl = t?.player, go = pl?.paused ? 0 : dt;
    t?.update(dt); this.hush(this.playing && this.voice.on);
    // the globe turns behind the recap's first card
    if (this.p.flow.state === 'recap' && this.reel) {
      if (pl) { if (this.playing) this.shake(pl.picture, pl.at); this.clips.hold(pl.paused || pl.phase !== 'play'); this.clips.update(shotTime(pl.picture) - pl.at); this.ui.film(this.clips.covers); }
      if (!this.clips.covers) s.globe(dt, false);
      return;
    }
    if (this.p.flow.state === 'recap') { if (this.space && t?.begun) s.space((r, a) => this.space!.draw(r, pl!.phase === 'end' ? 1 : pl!.move, pl!.at, go, a)); else s.globe(dt, false); return; }
    if (!pl) return;
    this.clips.hold(pl.paused || pl.phase !== 'play'); this.clips.update(shotTime(pl.picture) - pl.at); this.ui.film(this.clips.covers);
    const f = this.look(pl.move, pl.at); if (!this.clips.covers) s.film(this.pose, f, go);
    if (!pl.paused && (this.tick += dt) > 0.15) { this.tick = 0; this.p.explore()?.listen(0.15, f.focus.x, f.focus.z); }
  }
}
