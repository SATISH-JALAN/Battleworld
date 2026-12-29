/** Joins the parts: what is on screen, what the visitor does, and which part of the visit we are in. */
import '@fontsource-variable/archivo/standard.css';
import '@fontsource/comic-neue/latin-400.css';
import '@fontsource/comic-neue/latin-700.css';
import '../ui/app.css';
import * as THREE from 'three';
import { Sound, speak } from '../audio/sound';
import { BOOK, PLANET, pickTier, type Tier } from '../config';
import { byId, byNumber, DOMAINS, WALKABLE } from '../data/content';
import type { Domain } from '../data/types';
import { Progress } from '../engine/load';
import type { Spot } from '../explore/discover';
import { Explore } from '../explore/explore';
import { Input } from '../explore/input';
import { Flow } from '../state/flow';
import { Store } from '../state/save';
import { h, panel, show } from '../ui/dom';
import { NOTICE, OrbitUI } from '../ui/orbit';
import { Hud, mapPanel, momentPanel, readPanel } from '../ui/walkui';
import { Show } from './show';
import { share } from './share';
import { Stage, type Visit } from './stage';

const BASE = import.meta.env.BASE_URL, Q = new URLSearchParams(location.search);
const canvas = document.querySelector<HTMLCanvasElement>('#view')!, ui = document.querySelector<HTMLElement>('#ui')!;
const flow = new Flow(), store = new Store(), sound = new Sound(store.data.sound);
const calm = store.data.calm ?? matchMedia('(prefers-reduced-motion: reduce)').matches;
const tier: Tier = Q.get('quality') || store.data.quality === 'auto' ? pickTier() : store.data.quality as Tier;

/** What the visitor asked for: the story, or straight to walking. */
let mode: 'story' | 'walk' = 'story';
let stage: Stage | null = null, explore: Explore | null = null, wanted: Domain | null = null, loading: Promise<void> | null = null, share01 = 0, readySince = 0;
const middle = new THREE.Vector3();

// ---------- what is on screen ----------
const bar = h('b'), loadText = h('span', {}, 'Assembling what survived'), load = h('div', { id: 'load', role: 'status' }, loadText, h('span', { class: 'track' }, bar));
const fade = h('div', { id: 'fade' }), said = h('div', { class: 'sr', 'aria-live': 'polite' }), toastBox = h('div', { id: 'toast', role: 'status', hidden: true });
let toastTimer = 0;
const toast = (t: string): void => { toastBox.textContent = t; show(toastBox, !!t); clearTimeout(toastTimer); toastTimer = window.setTimeout(() => show(toastBox, false), 5000); };
const open = (d: HTMLDialogElement, after?: () => void): void => {
  ui.append(d);
  const walking = flow.state === 'roam';
  if (walking) flow.send('pause');
  d.addEventListener('close', () => { d.remove(); after?.(); if (walking && !document.querySelector('dialog[open]')) { flow.send('resume'); canvas.focus({ preventScroll: true }); } });
  d.showModal();
};
const orbit = new OrbitUI(store, {
  choose(d) { stage?.planet.choose(d?.number ?? null); wanted = null; if (d && WALKABLE[d.id] && !saver()) void prepare(d); },
  enter(d) { start(d, 'story'); }, walk(d) { start(d, 'walk'); },
  recap() { sound.wake(); orbit.choose(null); void theatre.recap(); },
  watch(d) { sound.wake(); void theatre.watch(d); },
  onward(on) { sound.wake(); orbit.choose(null); theatre.go(on); },
  saga() { sound.wake(); orbit.choose(null); theatre.journey(); },
  read(d) { open(readPanel(d.name, WALKABLE[d.id]!)); },
  share(d) { if (stage) { stage.globe(0, true); void share(d, canvas, store.data.seen.length).then(toast); } },
  menu() { open(menuPanel()); },
  touched() { if (stage) stage.planet.intro = 1; },
});
function start(d: Domain, how: typeof mode): void { sound.wake(); mode = how; wanted = d; orbit.progress(share01); void prepare(d); }
const hud = new Hud({ use, map, menu: () => press('menu'), jump: () => input.tapJump(), story: () => theatre.again() });
const theatre = new Show({
  base: BASE, calm, flow, store, sound, stage: () => stage!, explore: () => explore, fade: (on) => { fade.classList.toggle('on', on); }, tell: (t) => { said.textContent = t; },
  loading(t) { show(load, t !== null); if (t !== null) { loadText.textContent = t; bar.parentElement!.hidden = true; } }, toast: (t) => toast(t), resumes: (on) => hud.resumes(on),
  enter(id) { const d = byId(id)!; orbit.choose(d); setTimeout(() => { if (flow.state === 'orbit') start(d, 'story'); }, 1600); },
});
const skipBook = (): void => { fade.classList.add('on'); setTimeout(() => { flow.send('skipBook'); setTimeout(() => fade.classList.remove('on'), 60); }, 300); };
const skip = h('button', { click: skipBook }, 'Skip'), turn = h('button', { class: 'go', click: () => turnPage() }, 'Next page'), bookBar = h('div', { id: 'bookbar', hidden: true, class: 'wait' }, skip, turn);
const input = new Input(canvas, press, (s) => hud.thumb(s));
canvas.after(theatre.clips.root);
ui.append(orbit.root, hud.root, theatre.ui.root, bookBar, load, said, toastBox, fade);

/** People who asked their browser to save data only load a domain when they press Enter. */
const saver = (): boolean => (navigator as { connection?: { saveData?: boolean } }).connection?.saveData === true;

// ---------- loading a domain ----------
async function prepare(d: Domain): Promise<void> {
  if (!stage || stage.visit?.id === d.id && !loading) return;
  if (!loading) {
    share01 = 0;
    loading = stage.prepare(d.id, BASE, (s) => { share01 = s; if (wanted) orbit.progress(s); }, arrive).then(() => { readySince = performance.now(); }).finally(() => { loading = null; });
  }
  try { await loading; } catch (e) {
    console.error(e); explore = null; stage.drop(); wanted = null; orbit.progress(null);
    toast(`${d.name} didn\u2019t load. Check your connection and try again.`);
  }
}

// ---------- the visit ----------
const ORBIT_LABEL = 'Battleworld globe. Arrow keys spin it, plus and minus zoom. Use the domain list to choose a place.';
flow.on((now, before) => {
  const s = stage;
  orbit.visible(now === 'orbit'); show(bookBar, now === 'book'); bookBar.classList.add('wait');
  hud.visible(now === 'roam' || now === 'paused'); if (now === 'paused') hud.quiet();
  input.active = now === 'roam'; if (now !== 'roam') input.clear();
  canvas.classList.toggle('walk', now === 'roam');
  if (!s) return;
  if (now === 'dive') { s.startDive(); sound.go('cloud', 2); sound.whoosh(); }
  if (now === 'book') { theatre.ready(s.visit!); s.openBook(); hud.resumes(false); }
  if (now === 'story' && before === 'book') { s.closeBook(); s.planet.plunge = 0; sound.go('land', 3); const c = Math.max(0, Number(Q.get('chapter') ?? 1) - 1); theatre.story(c, false); canvas.setAttribute('aria-label', 'The story. Space pauses, the left and right arrow keys change chapter, Escape returns to orbit.'); }
  if (now === 'recap') canvas.setAttribute('aria-label', 'The recap. Space pauses, the left and right arrow keys change chapter, Escape returns to the planet.');
  if (now === 'fall') { hud.resumes(false); s.closeBook(); s.planet.plunge = 0; sound.go('land', 3); if (before === 'book') sound.whoosh(); begin(); }
  if (now === 'roam' && (before === 'fall' || before === 'story')) { canvas.setAttribute('aria-label', 'Greenland. W, A, S and D walk, arrow keys look and walk, E reads, M opens the map, hold L to leave.'); canvas.focus({ preventScroll: true }); }
  if (now === 'leave') { s.startLeave(before === 'story' ? theatre.from : explore!.pose); sound.go('cloud', 0.8); sound.whoosh(); speak('', false); }
  if (now === 'orbit' && before === 'recap') { sound.go('orbit', 2); canvas.setAttribute('aria-label', ORBIT_LABEL); if (theatre.last) orbit.choose(byId(theatre.last)); }
  if (now === 'orbit' && before === 'leave') { sound.go('orbit', 2); canvas.setAttribute('aria-label', ORBIT_LABEL); if (!theatre.carry()) orbit.choose(byNumber(s.planet.selected)); }
});
/** Puts the visitor into a freshly loaded domain. */
function arrive(v: Visit): void {
  const data = WALKABLE[v.id]!;
  explore = new Explore(v.world, data, v.figure, input, store, sound, {
    place(p, first) { if (!p) return; hud.arrive(p, first); if (first) { sound.found(); say(`${p.name}. ${p.what}`); } },
    spot(x) { hud.spot(x, !!x && explore!.read.includes(x.moment.id)); },
  }, calm);
  explore.update(0, stage!.aspect, false);
  stage!.rest = explore.pose;
}
function begin(): void {
  const v = stage!.visit!, jump = Number(Q.get('moment')), to = v.world.spots.find((x) => x.moment.order === jump);
  if (to) explore!.travel(to.x, to.z + 2);
}
const say = (t: string): void => { said.textContent = t; speak(t, store.data.readAloud); };

function use(): void {
  const s = explore && flow.state === 'roam' ? near() : null;
  if (!s) return;
  const e = explore!;
  open(momentPanel(s.moment, WALKABLE[stage!.visit!.id]!, () => { if (e.done(s)) sound.found(); speak(s.moment.what_happens, store.data.readAloud); }), () => { speak('', false); hud.spot(null, false); });
}
const near = (): Spot | null => { const e = explore!, w = e.walker; return stage!.visit!.world.spots.map((s) => ({ s, d: Math.hypot(s.x - w.x, s.z - w.z) - (e.read.includes(s.moment.id) ? 0 : 50) })).filter((x) => x.d < 7).sort((a, b) => a.d - b.d)[0]?.s ?? null; };
let picture: HTMLCanvasElement | null = null;
function map(): void {
  if (!explore || flow.state !== 'roam') return;
  const v = stage!.visit!, e = explore;
  picture ??= v.world.map.paint(512);
  open(mapPanel(WALKABLE[v.id]!, v.world, picture, { x: e.walker.x, z: e.walker.z, yaw: e.facing }, e.places, e.read, (p) => {
    fade.classList.add('on');
    setTimeout(() => { const [x, z] = landing(p.xz[0], p.xz[1]); e.travel(x, z); fade.classList.remove('on'); }, 200);
  }));
}
/** The nearest dry, walkable point: some places are the middle of a lake or a cliff. */
function landing(x: number, z: number): [number, number] {
  const w = stage!.visit!.world, g = w.ground, T = w.trail;
  for (let r = 0; r < 90; r += 3) for (let a = 0; a < 16; a++) {
    const px = x + Math.cos(a * 0.3927) * r, pz = z + Math.sin(a * 0.3927) * r, y = g.at(px, pz);
    if (y > 0.4 && Math.abs(g.at(px + 1.5, pz) - y) < 0.8 && Math.abs(g.at(px, pz + 1.5) - y) < 0.8 && !w.boxes.some((b) => Math.hypot(b.x - px, b.z - pz) < b.hw + b.hd + 1) && !w.circles.some((c) => Math.hypot(c.x - px, c.z - pz) < c.r + 1)) return [px, pz];
  }
  return [T[0]![0], T[0]![1]];
}
function press(p: 'use' | 'map' | 'menu' | 'leave'): void {
  if (flow.state !== 'roam') return;
  if (p === 'use') use(); else if (p === 'map') map(); else if (p === 'menu') open(menuPanel()); else flow.send('leave');
}
function turnPage(): void { if (flow.state === 'book' && stage?.book) { sound.page(); stage.book.next(); } }

/** Who reads lines that have no recording. The list is whatever this browser offers. Not needed once every story has its recorded storyteller. */
function voices(): HTMLElement | null {
  const v = theatre.voice, all = v.choices; if (!all.length || v.taped) return null;
  const pick = h('select', { change: () => { theatre.speaker(pick.value); if (v.on) v.say('Battleworld is made of pieces of many worlds.'); } }, h('option', { value: '', selected: !v.wanted }, 'Best one here'), ...all.map((n) => h('option', { value: n, selected: v.wanted === n }, n)));
  return h('label', { class: 'set' }, 'Who tells it', pick);
}
function menuPanel(): HTMLDialogElement {
  const s = store.data, walking = flow.state === 'roam', v = stage?.visit;
  const box = (label: string, on: boolean, change: (v: boolean) => void): HTMLElement => { const c = h('input', { type: 'checkbox', checked: on, change: () => { change(c.checked); store.write(); } }); return h('label', { class: 'set' }, label, c); };
  const pick = h('select', { change: () => { s.quality = pick.value as typeof s.quality; store.write(); toast('The new setting starts next time you open the guide.'); } }, ...([['auto', 'Choose for me'], ['phone', 'Lighter'], ['laptop', 'Best']] as const).map(([a, b]) => h('option', { value: a, selected: s.quality === a }, b)));
  const m = panel('menu', 'Menu',
    walking ? h('button', { class: 'go', click: () => m.close() }, 'Keep walking') : null,
    walking ? h('button', { click: () => { m.close(); flow.send('leave'); } }, 'Return to orbit') : null,
    walking && v && theatre.has(v.id) ? h('button', { click: () => { m.close(); theatre.again(true); } }, 'Watch the story') : null,
    walking && v ? h('button', { click: () => { m.close(); open(readPanel(byId(v.id)!.name, WALKABLE[v.id]!)); } }, 'Read it as a list') : null,
    walking ? box('Show the story trail', s.story, (x) => { s.story = x; }) : null,
    box('Sound', s.sound, (x) => { s.sound = x; sound.toggle(x); }), box('Storyteller\u2019s voice', s.narrate, (x) => theatre.narrate(x)), voices(),
    box('Read other text aloud', s.readAloud, (x) => { s.readAloud = x; if (!x) speak('', false); }),
    box('Reduce motion (starts next time)', s.calm ?? calm, (x) => { s.calm = x; }), h('label', { class: 'set' }, 'Picture quality', pick),
    h('button', { click: () => { m.close(); open(credits()); } }, 'Credits and notice'));
  return m;
}
const credits = (): HTMLDialogElement => panel('credits', 'Credits and notice', h('p', {}, NOTICE), h('p', {}, 'That is honest labelling, not permission. A rights holder can ask for changes.'),
  h('p', {}, 'Land, creatures, buildings, textures and sounds were made for this guide with Blender, Python and code. Nothing was taken from the comics or films.'),
  h('p', {}, 'The people start from the free MakeHuman body and skin library (makehumancommunity.org, released as CC0), reshaped, painted and dressed by us.'),
  h('p', {}, 'Built with Three.js (MIT). Lettering: Archivo and Comic Neue (SIL Open Font License 1.1).'), h('p', {}, 'Your progress and settings stay on this device. We collect nothing.'),
  h('p', {}, 'Stories are read by a voice your browser provides. Chrome\u2019s Google voices are made on Google\u2019s servers, so Chrome sends them each sentence of the story to be read. Nothing about you is added by this guide. Switch the storyteller\u2019s voice off in the menu and no sentence is sent.'));

// ---------- planet input ----------
const pts = new Map<number, [number, number]>();
let moved = 0, pinch = 0, pageFrom = 0;
const domainAt = (x: number, y: number): Domain | null => byNumber(stage!.planet.pick((x / innerWidth) * 2 - 1, 1 - (y / innerHeight) * 2));
canvas.addEventListener('pointerdown', (e) => {
  sound.wake(); if (flow.state === 'story' || flow.state === 'recap') theatre.ui.wake();
  if (flow.state === 'book') { pageFrom = e.clientX; moved = 0; canvas.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); return; }
  if (flow.state !== 'orbit' || !stage) return;
  canvas.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; pinch = 0;
  stage.planet.held = true; stage.planet.stop(); stage.planet.intro = 1; orbit.quiet(); canvas.classList.add('drag');
});
canvas.addEventListener('pointermove', (e) => {
  const p = pts.get(e.pointerId);
  if (flow.state === 'book' && p) { moved += Math.abs(e.clientX - p[0]); pts.set(e.pointerId, [e.clientX, e.clientY]); stage?.book?.pull((pageFrom - e.clientX) / (innerWidth * 0.7)); return; }
  if (flow.state !== 'orbit' || !stage) return;
  if (!p) { if (e.pointerType === 'mouse') { const d = domainAt(e.clientX, e.clientY); stage.planet.hover(d?.number ?? null); canvas.classList.toggle('hit', !!d); orbit.hover(d, e.clientX, e.clientY); } return; }
  const dx = e.clientX - p[0], dy = e.clientY - p[1];
  pts.set(e.pointerId, [e.clientX, e.clientY]); moved += Math.abs(dx) + Math.abs(dy);
  if (pts.size === 2) { const [a, b] = [...pts.values()] as [[number, number], [number, number]], l = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) stage.planet.zoom(pinch / l); pinch = l; moved = 99; return; }
  stage.planet.drag(dx, dy);
});
const lift = (e: PointerEvent): void => {
  if (!pts.delete(e.pointerId)) return;
  canvas.classList.remove('drag');
  if (flow.state === 'book') { if (moved < 9 && e.type === 'pointerup') turnPage(); else { stage?.book?.release(); if (pageFrom - e.clientX > innerWidth * 0.16) sound.page(); } return; }
  if (!stage) return;
  if (!pts.size) stage.planet.held = false;
  if (flow.state === 'orbit' && e.type === 'pointerup' && moved < 9 && !pts.size) { stage.planet.stop(); const d = domainAt(e.clientX, e.clientY); if (d) orbit.choose(d); else if (orbit.cardOpen) orbit.choose(null); }
};
canvas.addEventListener('pointerup', lift); canvas.addEventListener('pointercancel', lift);
canvas.addEventListener('pointerleave', () => { stage?.planet?.hover(null); orbit.hover(null, 0, 0); });
canvas.addEventListener('wheel', (e) => { e.preventDefault(); if (flow.state === 'orbit') stage?.planet.zoom(Math.exp(e.deltaY * 0.001)); }, { passive: false });
canvas.addEventListener('keydown', (e) => {
  const P = stage?.planet;
  if (flow.state !== 'orbit' || !P) return;
  const k = ({ ArrowLeft: [40, 0], ArrowRight: [-40, 0], ArrowUp: [0, 34], ArrowDown: [0, -34] } as Record<string, [number, number]>)[e.key];
  if (k) { P.drag(...k); e.preventDefault(); }
  if (e.key === '+' || e.key === '=') P.zoom(0.88);
  if (e.key === '-') P.zoom(1.13);
});
addEventListener('keydown', (e) => {
  sound.wake();
  if (document.querySelector('dialog[open]')) return;
  if (flow.state === 'orbit' && e.key === 'Escape') orbit.back();
  if (flow.state === 'story' || flow.state === 'recap') theatre.key(e);
  if (flow.state === 'book') { if (e.key === 'Escape') skipBook(); if (['ArrowRight', 'Enter', ' '].includes(e.key) && !(e.target as HTMLElement).closest?.('button')) { e.preventDefault(); turnPage(); } }
});
// the outline around the picture is only for people moving through the page with the Tab key
addEventListener('keydown', (e) => { if (e.key === 'Tab') document.body.classList.add('tabs'); }, true);
addEventListener('pointerdown', () => document.body.classList.remove('tabs'), true);
addEventListener('resize', () => stage?.resize());
document.addEventListener('visibilitychange', () => { if (document.hidden) { sound.sleep(); if (flow.state === 'roam') press('menu'); if (theatre.playing) theatre.hold(true); } else sound.wake(); });
canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); fail('The picture stopped.', 'This can happen when the device runs short of memory. Reload to carry on; your progress is saved.'); });

// ---------- every frame ----------
let last = 0, worst = 0, worstAt = '', work = 0, touched = 0;
for (const e of ['pointermove', 'pointerdown', 'keydown', 'wheel']) addEventListener(e, () => { touched = performance.now(); }, { capture: true, passive: true });
/** Draws one frame and notes how long our own part took, so a stall can be told apart from a busy computer. */
function frame(now: number): void {
  const t = performance.now();
  if (flow.state !== 'orbit' || wanted) touched = t; else if (t - touched > PLANET.rest.after * 1000 && now - last < PLANET.rest.every * 1000) return;
  draw(now); work = performance.now() - t;
}
function draw(now: number): void {
  const real = (now - last) / 1000 || 0, dt = Math.min(0.1, real), s = stage!;
  last = now;
  if (['dive', 'book', 'fall', 'leave'].includes(flow.state)) if (real > worst) { worst = real; worstAt = `${flow.state}, our work before it ${work.toFixed(0)} ms, page visible ${!document.hidden}`; }
  if (explore) middle.copy(explore.lookAt); else if (s.visit) middle.set(s.visit.world.spawn.at[0], 0, s.visit.world.spawn.at[1]);
  switch (flow.state) {
    case 'orbit':
      s.globe(dt, orbit.cardOpen);
      // a short breath after loading, so the first frames of the fall are not shared with leftovers
      if (wanted && s.visit?.id === wanted.id && !loading && now - readySince > 350) { wanted = null; orbit.progress(null); worst = 0; flow.send('enter'); }
      break;
    case 'dive': if (s.dive(dt)) flow.send(mode === 'walk' ? 'skipBook' : 'inCloud'); break;
    case 'book': {
      const f = s.reading(dt, middle);
      bookBar.classList.toggle('wait', f.phase === 'arrive' || s.book!.seconds < BOOK.skipAfter || f.phase === 'push');
      const label = s.book!.page >= s.book!.count - 1 ? 'Begin' : 'Next page';
      if (turn.textContent !== label) turn.textContent = label;
      if (f.said) say(f.said.text);
      if (Q.get('skip') === 'book') { flow.send('skipBook'); break; }
      if (f.phase === 'done') flow.send('bookOpen');
      break;
    }
    case 'story': case 'recap': theatre.draw(dt); break;
    case 'fall': explore!.update(dt, s.aspect, false); if (s.fall(dt, middle)) flow.send('landed'); break;
    case 'roam': case 'paused': {
      const e = explore!;
      e.update(dt, s.aspect, flow.state === 'roam'); s.walk(e.pose, dt, middle);
      hud.heading(e.heading(), e.read.length, WALKABLE[s.visit!.id]!.moments.length, store.data.story); hud.holding(input.leaving); hud.meet(flow.state === 'roam' ? e.meet(s.visit!.world.camera) : null);
      break;
    }
    case 'leave': if (s.leave(dt, middle, () => { explore = null; picture = null; theatre.gone(); s.drop(); sound.go('orbit', 2); })) flow.send('home'); break;
    default:
  }
}
function fail(title: string, text: string): void {
  stage?.r.setAnimationLoop(null);
  if (flow.state !== 'error') flow.send('fail');
  show(load, false);
  ui.append(h('div', { id: 'fail', role: 'alert' }, h('h2', {}, title), h('p', {}, text), h('div', { class: 'row' }, h('button', { class: 'go', click: () => location.reload() }, 'Try again'), h('button', { click: () => open(plainPanel()) }, 'Read without the planet'))));
}
/** The whole guide as text, for devices that can't draw the planet. */
const plainPanel = (): HTMLDialogElement => panel('read', 'All 41 domains', ...DOMAINS.map((d) => h('section', {}, h('h3', {}, d.name), h('p', {}, d.what_it_is), h('p', { class: 'src' }, d.series.join(', ')), WALKABLE[d.id] ? h('button', { click: () => open(readPanel(d.name, WALKABLE[d.id]!)) }, `Read about ${d.name}`) : null)));

try {
  stage = new Stage(canvas, tier, calm);
  await stage.open(BASE, new Progress((x) => { bar.style.width = `${x * 100}%`; }));
  show(load, false);
  flow.send('loaded'); sound.go('orbit');
  const d = byId(Q.get('domain'));
  if (d) { stage.planet.intro = 1; orbit.choose(d); if (Q.has('enter') && WALKABLE[d.id]) start(d, Q.get('skip') === 'comic' ? 'walk' : 'story'); }
  else if (Q.has('recap')) void theatre.recap();
  else if (Q.has('story')) theatre.toMain(Math.max(0, Number(Q.get('story')) - 1 || 0));
  stage.r.setAnimationLoop(frame);
} catch (e) {
  console.error(e);
  fail('The planet didn\u2019t load', 'Your browser or connection couldn\u2019t open it. You can try again, or read the guide as text.');
}
if (import.meta.env.DEV || Q.has('test')) Object.assign(globalThis, { __battleworld: { flow, store, stage, orbit, input, theatre, get explore() { return explore; }, get worst() { return worst; }, get worstAt() { return worstAt; }, clearWorst() { worst = 0; } } });
