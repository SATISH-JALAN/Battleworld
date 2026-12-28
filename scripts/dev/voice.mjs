// Checks the storyteller in Chrome, with the sound muted: that each line starts its own recording and ends. Needs `npm run dev`. node scripts/dev/voice.mjs [seconds]
import { chromium } from '@playwright/test';
const secs = +(process.argv[2] ?? 22), b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--mute-audio'] }), p = await b.newPage();
await p.goto('http://localhost:5173/?test&quality=phone'); await p.waitForFunction(() => globalThis.__battleworld?.flow.state === 'orbit', null, { timeout: 40000 });
await p.getByRole('button', { name: 'Recap', exact: true }).click(); await p.getByRole('button', { name: 'Play the recap' }).click(); await p.waitForTimeout(400);
console.log(await p.evaluate(() => { const v = globalThis.__battleworld.theatre.voice; return { recorded: v.taped, backup: v.chosen }; }));
console.log(await p.evaluate(async (secs) => {
  const T = globalThis.__battleworld.theatre, v = T.voice, out = []; let words = '', busy = null; const t0 = performance.now(), at = () => ((performance.now() - t0) / 1000).toFixed(1);
  while (performance.now() - t0 < secs * 1000) { const w = document.querySelector('#story .words').textContent; if (w !== words) { words = w; out.push(`${at()} line: ${w.slice(0, 60)}`); } const s = v.busy; if (s !== busy) { busy = s; out.push(`${at()}   speaking: ${s} ${s ? `${v.state} ${v.audio.src.split('/').pop()} ${v.audio.duration.toFixed(1)} s` : ''}`); } await new Promise((r) => setTimeout(r, 50)); }
  return out.join('\n');
}, secs));
await b.close();
