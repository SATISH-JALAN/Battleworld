// Goes through every picture of a story: looks at each for a moment, moves on, opens the ending. Says which pictures were film and which were drawn live.
// node scripts/dev/through.mjs <domain> <wide|phone> <out folder> [port]
import { chromium } from '@playwright/test';
import { mkdirSync } from 'node:fs';
const [id = 'greenland', shape = 'wide', out = 'through', port = '5173'] = process.argv.slice(2), phone = shape === 'phone';
mkdirSync(out, { recursive: true });
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
const p = await b.newPage(phone ? { viewport: { width: 412, height: 915 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true } : { viewport: { width: 960, height: 540 } });
p.on('pageerror', (e) => console.log('PAGEERROR', e.message.slice(0, 300))); p.on('console', (m) => { if (m.type() === 'error') console.log('ERR', m.text().slice(0, 200)); });
await p.goto(`http://localhost:${port}/?test&domain=${id}`); await p.waitForFunction('window.__battleworld?.flow.state === "orbit"', null, { timeout: 90000 });
await p.waitForTimeout(1500); await p.getByRole('button', { name: 'Watch the story' }).click();
if (id === 'greenland') { await p.waitForFunction('window.__battleworld.flow.state === "book"', null, { timeout: 90000 }); await p.waitForTimeout(2500); await p.getByRole('button', { name: 'Skip' }).click(); }
await p.waitForFunction('window.__battleworld.theatre.playing', null, { timeout: 60000 });
const state = () => p.evaluate(() => { const t = globalThis.__battleworld.theatre, pl = t.teller?.player; return { name: `${pl?.now.moment ?? pl?.now.title}/${pl?.picture.id}`, phase: pl?.phase, film: t.clips.covers }; });
let last = '', film = 0, live = [], cards = [], i = 0;
for (let n = 0; n < 120; n++) {
  const s = await state(); if (!s.phase) break;
  if (s.phase !== 'play') {
    const words = await p.evaluate(() => [...document.querySelectorAll('button')].filter((x) => x.offsetParent).map((x) => x.textContent)); await p.screenshot({ path: `${out}/card${cards.length}.png` }); cards.push(`${s.phase}: ${words.join(' | ')}`);
    const go = p.getByRole('button', { name: 'Show the ending' }); if (s.phase === 'end' || !(await go.isVisible().catch(() => false))) break; await go.click(); await p.waitForFunction('window.__battleworld.theatre.teller?.player.phase === "play"', null, { timeout: 15000 }); continue;
  }
  if (s.name === last) { await p.waitForTimeout(250); }
  let t = 0; while (t < 2500 && !(await state()).film) { await p.waitForTimeout(100); t += 100; }
  const q = await state(); if (q.name !== last) { if (q.film) film++; else live.push(q.name); last = q.name; await p.waitForTimeout(350); if (i++ % 4 === 0) await p.screenshot({ path: `${out}/${String(i).padStart(2, '0')}.png` }); }
  if (await p.evaluate(() => { const pl = globalThis.__battleworld.theatre.teller?.player; if (pl && pl.phase === 'play' && pl.shot + 1 < pl.now.shots.length) { pl.cut(pl.shot + 1, false); return true; } return false; })) await p.waitForTimeout(60);
  else { await p.getByRole('button', { name: 'Next' }).click().catch(() => {}); await p.waitForTimeout(600); }
}
console.log(`${id} ${shape}: ${film} pictures as film, live: ${live.join(', ') || 'none'}\ncards: ${cards.join('\n       ')}\nend: ${JSON.stringify(await state())}`);
await b.close();
