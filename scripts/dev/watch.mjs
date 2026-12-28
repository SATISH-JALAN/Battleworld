// Watches a story in the real app and takes pictures of it. node scripts/dev/watch.mjs <domain> <wide|phone> <seconds between pictures> <how many> <out folder> [port]
import { chromium } from '@playwright/test';
import { mkdirSync } from 'node:fs';
const [id = 'greenland', shape = 'wide', every = '3', count = '6', out = 'shots', port = '5173'] = process.argv.slice(2), phone = shape === 'phone';
mkdirSync(out, { recursive: true });
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
const p = await b.newPage(phone ? { viewport: { width: 412, height: 915 }, deviceScaleFactor: 1.5, isMobile: true, hasTouch: true } : { viewport: { width: 1280, height: 720 } });
p.on('pageerror', (e) => console.log('PAGEERROR', e.message.slice(0, 300))); p.on('console', (m) => { if (m.type() === 'error') console.log('ERR', m.text().slice(0, 200)); });
await p.goto(`http://localhost:${port}/?test&domain=${id}`); await p.waitForFunction('window.__battleworld?.flow.state === "orbit"', null, { timeout: 90000 });
await p.waitForTimeout(2500); await p.screenshot({ path: `${out}/0_card.png` });
const go = p.getByRole('button', { name: 'Watch the story' }); await go.click();
if (id === 'greenland') { await p.waitForFunction('window.__battleworld.flow.state === "book"', null, { timeout: 90000 }); await p.waitForTimeout(3500); await p.getByRole('button', { name: 'Skip' }).click(); }
await p.waitForFunction('window.__battleworld.theatre.playing', null, { timeout: 60000 });
for (let i = 1; i <= +count; i++) {
  await p.waitForTimeout(+every * 1000); await p.screenshot({ path: `${out}/${i}.png` });
  console.log(i, await p.evaluate(() => { const t = globalThis.__battleworld.theatre, pl = t.teller?.player, v = [...document.querySelectorAll('#clips video')].map((x) => `${x.dataset.name ?? '-'}:${x.classList.contains('on') ? 'on' : 'off'}:${x.currentTime.toFixed(1)}@${x.playbackRate.toFixed(2)}`); return `${pl?.now.moment ?? pl?.now.title}/${pl?.picture.id} ${pl?.phase} at ${pl?.at.toFixed(1)} film ${t.clips.covers} ${v.join(' ')}`; }));
}
await b.close();
