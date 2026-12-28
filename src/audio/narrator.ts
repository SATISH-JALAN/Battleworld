import { lineKey } from '../story/script';

/** What the browser tells us about a voice. */
export interface VoiceInfo { name: string; lang: string; localService: boolean; default: boolean }

/**
 * The best storyteller among the voices a device offers. Chrome on a computer brings Google's own voices, free of charge;
 * Android offers the phone's Google voice; Edge has Microsoft's natural ones. A calm British English voice is preferred.
 */
export function pickVoice<T extends VoiceInfo>(all: readonly T[], wanted = ''): T | null {
  const score = (v: T): number => {
    const lang = v.lang.replace('_', '-').toLowerCase(), n = v.name.toLowerCase();
    if (!lang.startsWith('en')) return -1;
    return (n.includes('google') ? 60 : 0) + (/natural|premium|enhanced/.test(n) ? 50 : 0) + (lang === 'en-gb' ? 30 : lang === 'en-us' ? 12 : lang === 'en-in' ? 10 : 4) + (/female|sonia|libby|serena|kate/.test(n) ? 3 : 0) + (v.default ? 1 : 0)
      - (/albert|bad news|bahh|bells|boing|bubbles|cellos|jester|organ|superstar|trinoids|whisper|wobble|zarvox|eloquence|espeak/.test(n) ? 80 : 0);
  };
  const own = wanted && all.find((v) => v.name === wanted);
  if (own) return own;
  return all.reduce<T | null>((best, v) => (score(v) > (best ? score(best) : -0.5) ? v : best), null);
}

/** Reads the story. A recording is used when there is one for exactly these words, and the browser's own voice when there isn't. */
export class Narrator {
  private tape: Record<string, string> = {}; private readonly audio = new Audio(); private readonly next = new Audio();
  private voices: SpeechSynthesisVoice[] = []; private talk: SpeechSynthesisUtterance | null = null;
  private state: 'quiet' | 'tape' | 'voice' = 'quiet'; private held = false; private plain = false; private asked = 0;
  constructor(public on: boolean, private readonly base: string, public wanted = '') {
    const s = globalThis.speechSynthesis;
    const look = (): void => { this.voices = s?.getVoices() ?? []; };
    look(); s?.addEventListener?.('voiceschanged', look);
    this.audio.addEventListener('ended', () => { if (this.state === 'tape') this.state = 'quiet'; });
  }
  /** Which lines have been recorded: assets/voice/voices.json, made by scripts/voice/google.py. */
  async load(): Promise<void> {
    if (this.taped) return;
    try { const r = await fetch(`${this.base}assets/voice/voices.json`); if (r.ok) this.tape = ((await r.json()) as { lines?: Record<string, string> }).lines ?? {}; } catch { /* the browser's voice will do */ }
  }
  get choices(): string[] { return this.voices.filter((v) => v.lang.toLowerCase().startsWith('en')).map((v) => v.name); }
  get chosen(): string | null { return pickVoice(this.voices, this.wanted)?.name ?? null; }
  recorded(text: string): boolean { return lineKey(text) in this.tape; }
  /** Whether the stories have their own recorded storyteller. */
  get taped(): boolean { return Object.keys(this.tape).length > 0; }
  /** Gets the next line's recording ready, so there is no gap before it on a slow connection. */
  ahead(text: string): void { const file = this.on && this.tape[lineKey(text)]; if (file) { this.next.preload = 'auto'; this.next.src = `${this.base}assets/voice/${file}`; } }
  /** True while a line is being spoken, false when it is over, null when there is no voice at all and the words are only shown. */
  get busy(): boolean | null {
    if (!this.on || this.plain) return null;
    if (this.state === 'voice' && !this.held && performance.now() - this.asked > 2500 && !globalThis.speechSynthesis.speaking) this.state = 'quiet';
    return this.state !== 'quiet';
  }
  say(text: string): void {
    this.stop(); this.plain = false;
    if (!this.on) return;
    const file = this.tape[lineKey(text)];
    if (file) {
      this.state = 'tape'; this.audio.src = `${this.base}assets/voice/${file}`;
      this.audio.play().catch(() => { if (this.state === 'tape') this.speak(text, false); });
    } else this.speak(text, false);
  }
  private speak(text: string, local: boolean): void {
    const s = globalThis.speechSynthesis, list = local ? this.voices.filter((v) => v.localService) : this.voices, voice = pickVoice(list, local ? '' : this.wanted);
    if (!s || !voice) { this.state = 'quiet'; this.plain = true; return; }
    const u = new SpeechSynthesisUtterance(text);
    u.voice = voice; u.lang = voice.lang; u.rate = voice.name.includes('Google') ? 0.94 : 0.96; u.pitch = 0.96;
    u.onend = () => { if (this.talk === u) this.state = 'quiet'; };
    // Google's voices come over the internet. Without it, a voice on the device takes over.
    u.onerror = (e) => { if (this.talk !== u || e.error === 'canceled' || e.error === 'interrupted') return; if (!local && this.voices.some((v) => v.localService)) this.speak(text, true); else { this.state = 'quiet'; this.plain = true; } };
    this.talk = u; this.state = 'voice'; this.asked = performance.now(); s.speak(u);
  }
  stop(): void { this.talk = null; this.held = false; this.audio.pause(); globalThis.speechSynthesis?.cancel(); this.state = 'quiet'; }
  /** Holds the voice in the middle of a word, or lets it go on. */
  hold(on: boolean): void {
    if (on === this.held) return;
    this.held = on;
    if (this.state === 'tape') { if (on) this.audio.pause(); else void this.audio.play().catch(() => { this.state = 'quiet'; }); }
    if (this.state === 'voice') { if (on) globalThis.speechSynthesis.pause(); else { this.asked = performance.now(); globalThis.speechSynthesis.resume(); } }
  }
}
