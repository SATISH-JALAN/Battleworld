/** Every sound is made here from noise and simple waves. No recordings, so there is nothing to license. */
export type Place = 'orbit' | 'cloud' | 'land' | 'off';
export interface Near { water: number; trees: number; fire: number; high: number }

export class Sound {
  private c: AudioContext | null = null;
  private out!: GainNode; /** For what must be heard while somebody speaks. */ private loud!: GainNode; private noise!: AudioBuffer;
  private readonly bus: Partial<Record<Place, GainNode>> = {};
  private layer: { water: GainNode; trees: GainNode; fire: GainNode; wind: GainNode } | null = null;
  private place: Place = 'off'; private next = 0; private crackle = 0;
  constructor(public on: boolean) {}

  /** Browsers only allow sound after a tap or key press, so this is called from one. */
  wake(): void {
    if (!this.on) return;
    if (!this.c) { try { this.build(new AudioContext()); } catch { this.on = false; return; } }
    if (this.c?.state === 'suspended') void this.c.resume();
  }
  toggle(on: boolean): void {
    this.on = on;
    if (on) this.wake();
    if (this.c) { this.out.gain.setTargetAtTime(on ? 0.55 : 0, this.c.currentTime, 0.15); this.loud.gain.setTargetAtTime(on ? 0.4 : 0, this.c.currentTime, 0.15); }
  }
  sleep(): void { if (this.c?.state === 'running') void this.c.suspend(); }

  private build(c: AudioContext): void {
    this.c = c;
    this.out = c.createGain(); this.out.gain.value = this.on ? 0.55 : 0;
    const lim = c.createDynamicsCompressor(); this.out.connect(lim).connect(c.destination);
    this.loud = c.createGain(); this.loud.gain.value = this.on ? 0.4 : 0; this.loud.connect(lim);
    const n = c.sampleRate * 4; this.noise = c.createBuffer(1, n, c.sampleRate);
    const d = this.noise.getChannelData(0);
    for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
    for (const p of ['orbit', 'cloud', 'land'] as const) { const g = c.createGain(); g.gain.value = 0; g.connect(this.out); this.bus[p] = g; }

    // orbit: a low hum with a few high voices far away
    const soft = c.createBiquadFilter(); soft.type = 'lowpass'; soft.frequency.value = 520; soft.connect(this.bus.orbit!);
    for (const [f, v] of [[55, 0.20], [55.4, 0.16], [82.5, 0.09], [110.3, 0.05]] as const) this.tone('sawtooth', f, v, soft);
    for (const [f, v] of [[329.6, 0.012], [392, 0.010], [493.9, 0.008], [659.3, 0.005]] as const) { const g = this.tone('sine', f, v, this.bus.orbit!); this.sway(g.gain, v * 0.9, 0.05 + f / 9000); }
    this.hiss('bandpass', 240, 0.7, 0.05, this.bus.orbit!);
    // cloud: rushing air
    this.sway(this.hiss('bandpass', 520, 0.5, 0.34, this.bus.cloud!).filter.frequency, 190, 0.21);
    this.hiss('lowpass', 140, 0.4, 0.4, this.bus.cloud!);
    // land: wind, water, insects and fire, each louder when you are near it
    const L = this.bus.land!, sub = (v: number): GainNode => { const g = c.createGain(); g.gain.value = v; g.connect(L); return g; };
    this.layer = { wind: sub(0.6), water: sub(0), trees: sub(0), fire: sub(0) };
    const w = this.hiss('bandpass', 380, 0.8, 0.17, this.layer.wind); this.sway(w.filter.frequency, 170, 0.07); this.sway(w.gain.gain, 0.09, 0.11);
    this.sway(this.hiss('bandpass', 1500, 0.35, 0.10, this.layer.water).gain.gain, 0.03, 0.4); this.hiss('lowpass', 420, 0.5, 0.14, this.layer.water);
    this.sway(this.hiss('bandpass', 2600, 0.8, 0.05, this.layer.trees).gain.gain, 0.035, 0.16);
    for (const [f, r] of [[4350, 17], [5120, 23], [3780, 11]] as const) { const g = this.tone('triangle', f, 0.0022, this.layer.trees); this.sway(g.gain, 0.0022, r); }
    this.hiss('lowpass', 260, 0.6, 0.16, this.layer.fire);
    this.go(this.place);
  }
  private tone(type: OscillatorType, f: number, v: number, to: AudioNode): GainNode { const o = this.c!.createOscillator(), g = this.c!.createGain(); o.type = type; o.frequency.value = f; g.gain.value = v; o.connect(g).connect(to); o.start(); return g; }
  private sway(p: AudioParam, by: number, hz: number): void { const o = this.c!.createOscillator(), g = this.c!.createGain(); o.frequency.value = hz; g.gain.value = by; o.connect(g).connect(p); o.start(); }
  private hiss(type: BiquadFilterType, f: number, q: number, v: number, to: AudioNode): { filter: BiquadFilterNode; gain: GainNode } {
    const s = this.c!.createBufferSource(), filter = this.c!.createBiquadFilter(), gain = this.c!.createGain();
    s.buffer = this.noise; s.loop = true; filter.type = type; filter.frequency.value = f; filter.Q.value = q; gain.gain.value = v;
    s.connect(filter).connect(gain).connect(to); s.start(0, Math.random() * 3);
    return { filter, gain };
  }

  /** Steps back while somebody speaks. */
  duck(on: boolean): void { if (this.c && this.on) this.out.gain.setTargetAtTime(on ? 0.26 : 0.55, this.c.currentTime, on ? 0.12 : 0.5); }
  go(p: Place, over = 1.2): void {
    this.place = p;
    if (this.c) for (const k of ['orbit', 'cloud', 'land'] as const) this.bus[k]!.gain.setTargetAtTime(k === p ? 1 : 0, this.c.currentTime, over / 3);
  }
  /** Called every frame while walking. */
  update(dt: number, near: Near): void {
    const c = this.c, l = this.layer;
    if (!c || !l || !this.on || this.place !== 'land') return;
    const t = c.currentTime, set = (g: GainNode, v: number): void => { g.gain.setTargetAtTime(v, t, 0.4); };
    set(l.water, near.water); set(l.trees, near.trees); set(l.fire, near.fire); set(l.wind, 0.35 + 0.65 * Math.min(1, near.high) - near.trees * 0.2);
    if ((this.crackle -= dt) < 0) { this.crackle = 0.03 + Math.random() * 0.2; if (near.fire > 0.05) this.burst(0.012 + Math.random() * 0.02, 'highpass', 1800 + Math.random() * 3000, near.fire * 0.12, l.fire); }
    if ((this.next -= dt) < 0) { this.next = 7 + Math.random() * 11; if (Math.random() < 0.65) this.drum(); else this.horn(); }
  }
  private burst(len: number, type: BiquadFilterType, f: number, v: number, to: AudioNode, end = f): void {
    const c = this.c;
    if (!c || !this.on) return;
    const s = c.createBufferSource(), b = c.createBiquadFilter(), g = c.createGain(), t = c.currentTime;
    s.buffer = this.noise; b.type = type; b.frequency.setValueAtTime(f, t); b.frequency.exponentialRampToValueAtTime(Math.max(30, end), t + len); b.Q.value = 0.9;
    g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(v, t + len * 0.18); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
    s.connect(b).connect(g).connect(to); s.start(t, Math.random() * 3); s.stop(t + len + 0.02);
  }
  private drum(): void {
    const c = this.c!, n = 2 + Math.floor(Math.random() * 3);
    for (let i = 0; i < n; i++) { const o = c.createOscillator(), g = c.createGain(), t = c.currentTime + i * 0.62; o.frequency.setValueAtTime(78, t); o.frequency.exponentialRampToValueAtTime(41, t + 0.3); g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(0.16 / (1 + i * 0.4), t + 0.012); g.gain.exponentialRampToValueAtTime(0.0001, t + 1.1); o.connect(g).connect(this.bus.land!); o.start(t); o.stop(t + 1.2); }
  }
  private horn(): void {
    const c = this.c!, t = c.currentTime, f = c.createBiquadFilter(), g = c.createGain(); f.type = 'lowpass'; f.frequency.setValueAtTime(140, t); f.frequency.linearRampToValueAtTime(330, t + 1.6); f.frequency.linearRampToValueAtTime(130, t + 3.8);
    g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(0.05, t + 1.3); g.gain.exponentialRampToValueAtTime(0.0001, t + 4);
    for (const k of [1, 1.006, 1.5]) { const o = c.createOscillator(); o.type = 'sawtooth'; o.frequency.value = 65.4 * k; o.connect(f); o.start(t); o.stop(t + 4.1); }
    f.connect(g).connect(this.bus.land!);
  }
  page(): void { if (this.c) this.burst(0.5, 'bandpass', 900, 0.32, this.out, 3800); }
  whoosh(): void { if (this.c) this.burst(2.6, 'bandpass', 160, 0.7, this.out, 900); }
  step(wet: boolean, run: boolean): void { if (this.c) this.burst(wet ? 0.2 : 0.09, 'bandpass', wet ? 900 : 420 + Math.random() * 200, run ? 0.11 : 0.06, this.out, wet ? 400 : 180); }
  /** A creature's breath or growl. `size` 0 to 1 makes it deeper and longer, `v` is how loud it is from here. */
  growl(size: number, v: number): void {
    const c = this.c;
    if (!c || !this.on || v < 0.02) return;
    const t = c.currentTime, len = 0.8 + 1.5 * size, g = c.createGain(), f = c.createBiquadFilter(), shape = c.createGain(), rough = c.createGain(), n = c.createBufferSource(), nf = c.createBiquadFilter();
    f.type = 'lowpass'; f.Q.value = 3; f.frequency.setValueAtTime(130, t); f.frequency.linearRampToValueAtTime(560 - 200 * size, t + len * 0.35); f.frequency.linearRampToValueAtTime(110, t + len);
    g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(v * 0.42, t + len * 0.25); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
    // slow noise shakes the voice, which is what makes it sound like a throat
    n.buffer = this.noise; nf.type = 'lowpass'; nf.frequency.value = 26; rough.gain.value = 9; shape.gain.value = 0.35; n.connect(nf).connect(rough).connect(shape.gain); n.start(t, Math.random() * 3); n.stop(t + len);
    for (const k of [1, 1.51, 2.03]) { const o = c.createOscillator(); o.type = 'sawtooth'; o.frequency.setValueAtTime((78 - 38 * size) * k, t); o.frequency.linearRampToValueAtTime((92 - 42 * size) * k, t + len * 0.3); o.frequency.linearRampToValueAtTime((58 - 28 * size) * k, t + len); o.connect(shape); o.start(t); o.stop(t + len); }
    shape.connect(f).connect(g).connect(this.bus.land!);
    this.burst(len, 'bandpass', 420 - 200 * size, v * 0.16, this.bus.land!, 160);
  }
  /** Something loud nearby: a roar, earth or water breaking open, or two heavy heads meeting. */
  event(what: 'roar' | 'dirt' | 'splash' | 'thump', size: number, v: number): void {
    const c = this.c, to = this.bus.land;
    if (!c || !to || !this.on || v < 0.02) return;
    if (what === 'roar') { this.growl(size, Math.min(2.2, v * 2.2)); this.burst(2.2, 'bandpass', 900, v * 0.30, to, 260); return; }
    const o = c.createOscillator(), g = c.createGain(), t = c.currentTime, len = what === 'thump' ? 0.35 : 1.1;
    o.frequency.setValueAtTime(what === 'thump' ? 110 : 62, t); o.frequency.exponentialRampToValueAtTime(28, t + len); g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(v * 0.45, t + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t + len); o.connect(g).connect(to); o.start(t); o.stop(t + len + 0.05);
    if (what === 'thump') this.burst(0.12, 'bandpass', 700, v * 0.35, to, 200);
    else { this.burst(what === 'splash' ? 2.4 : 1.6, what === 'splash' ? 'highpass' : 'lowpass', what === 'splash' ? 500 : 900, v * 0.42, to, what === 'splash' ? 1800 : 120); this.growl(size, v * 0.9); }
  }
  /** Stone giving way: a deep roll that grows and fades, with single blocks landing in it. `v` is how loud, 0 to 1. */
  rumble(secs: number, v: number): void {
    const c = this.c;
    if (!c || !this.on) return;
    this.burst(secs, 'lowpass', 170, v * 2.6, this.loud, 70); this.burst(secs * 0.9, 'bandpass', 460, v * 0.6, this.loud, 170);
    for (let i = 0, n = Math.round(secs * 2.6 * (0.5 + v)); i < n; i++) {
      const at = c.currentTime + secs * (0.08 + 0.82 * Math.random()), len = 0.25 + 0.5 * Math.random(), o = c.createOscillator(), g = c.createGain(), k = v * (0.12 + 0.3 * Math.random());
      o.frequency.setValueAtTime(70 + 50 * Math.random(), at); o.frequency.exponentialRampToValueAtTime(27, at + len); g.gain.setValueAtTime(0.0001, at); g.gain.linearRampToValueAtTime(k, at + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, at + len); o.connect(g).connect(this.loud); o.start(at); o.stop(at + len + 0.05);
    }
  }
  /** Two soft notes when something new is found. */
  found(): void {
    const c = this.c;
    if (!c || !this.on) return;
    [392, 587.3, 784].forEach((f, i) => { const o = c.createOscillator(), g = c.createGain(), t = c.currentTime + i * 0.11; o.type = 'sine'; o.frequency.value = f; g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(0.07, t + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t + 1.4); o.connect(g).connect(this.out); o.start(t); o.stop(t + 1.5); });
  }
}
/** Reads a line out with the device's own voice, only when the visitor asks for it. */
export function speak(text: string, on: boolean): void {
  const s = globalThis.speechSynthesis;
  if (!s) return;
  s.cancel();
  if (!on || !text) return;
  const u = new SpeechSynthesisUtterance(text);
  u.lang = 'en-GB'; u.rate = 0.98;
  s.speak(u);
}
