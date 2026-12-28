// Plays the ending of a film-only story in Chrome and notes which clip shows when, and how loud the sound is. Needs `npm run dev`. node scripts/dev/ending.mjs story folder
import { chromium } from '@playwright/test';
const [id, out] = process.argv.slice(2), b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--mute-audio', '--enable-gpu', '--use-angle=d3d11'] }), p = await b.newPage({ viewport: { width: 1280, height: 720 } });
p.on('pageerror', (e) => console.log('ERROR', e.message)); p.on('console', (m) => { if (m.type() === 'error') console.log('ERROR', m.text()); });
await p.goto(`http://localhost:5173/?test&quality=phone&domain=${id}`); await p.waitForFunction(() => globalThis.__battleworld?.flow.state === 'orbit', null, { timeout: 40000 });
await p.getByRole('button', { name: 'Watch the story' }).click(); await p.waitForFunction(() => globalThis.__battleworld.theatre.teller?.begun, null, { timeout: 20000 }); await p.waitForTimeout(500);
await p.evaluate(() => { const B = globalThis.__battleworld, t = B.theatre, s = t.p.sound, a = s.c.createAnalyser(); a.fftSize = 2048; s.out.connect(a); s.loud.connect(a); globalThis.__a = a; t.teller.agree(); });
const t0 = Date.now(); let last = '', loud = 0;
for (let i = 0; i < 400; i++) {
  const r = await p.evaluate(() => { const t = globalThis.__battleworld.theatre, pl = t.teller?.player, d = new Float32Array(2048); globalThis.__a.getFloatTimeDomainData(d); const v = document.querySelector('#clips video.on'); return { shot: pl?.picture.id, at: pl?.at ?? 0, phase: pl?.phase, film: v && t.clips.covers ? v.dataset.name : 'globe', vt: v?.currentTime ?? 0, dur: v?.duration ?? 0, rms: Math.sqrt(d.reduce((a, x) => a + x * x, 0) / 2048), words: document.querySelector('#story .words').textContent }; });
  loud = Math.max(loud, r.rms); const k = `${r.shot} ${r.film}`;
  if (k !== last) { console.log(`${((Date.now() - t0) / 1000).toFixed(1)} s  ${k}  "${r.words.slice(0, 50)}"  loudest before ${loud.toFixed(3)}`); last = k; loud = 0; }
  if (out && i % 24 === 12) await p.screenshot({ path: `${out}/end_${String(i).padStart(3, '0')}.png` });
  if (r.phase === 'end') { console.log(`${((Date.now() - t0) / 1000).toFixed(1)} s  the end, loudest ${loud.toFixed(3)}, clip at ${r.vt.toFixed(1)} of ${r.dur.toFixed(1)}`); break; }
  await p.waitForTimeout(150);
}
await b.close();
