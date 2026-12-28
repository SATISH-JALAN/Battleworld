// Opens every domain's film in Chrome like a visitor and steps through all its pictures: does each clip play, and is it long enough for its words? Needs `npm run dev`, about a minute and a half. node scripts/dev/all.mjs [folder for one picture per domain] [phone]
import { chromium } from '@playwright/test';
import { readFileSync, readdirSync } from 'node:fs';
const [out, small] = process.argv.slice(2), all = readdirSync('stories').filter((f) => f.endsWith('.json')).map((f) => JSON.parse(readFileSync(`stories/${f}`, 'utf8'))).filter((s) => s.ready !== false && s.id !== 'recap' && s.id !== 'greenland');
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--mute-audio', '--enable-gpu', '--use-angle=d3d11'] }); let shots = 0, bad = 0;
const wrong = (...t) => { bad++; console.log('WRONG', ...t); };
const one = async (p, s) => {
  await p.goto(`http://localhost:5173/?test&quality=phone&domain=${s.id}`); await p.waitForFunction(() => globalThis.__battleworld?.flow.state === 'orbit', null, { timeout: 60000 });
  await p.getByRole('button', { name: 'Watch the story' }).click(); await p.waitForFunction(() => globalThis.__battleworld.theatre.teller?.begun, null, { timeout: 20000 });
  await p.evaluate(() => globalThis.__battleworld.theatre.teller.player.allow());
  for (const [c, chapter] of s.chapters.entries()) for (const [n, shot] of chapter.shots.entries()) {
    shots++; const name = `${chapter.moment}/${shot.id}`;
    await p.evaluate(([c, n]) => { const q = globalThis.__battleworld.theatre.teller.player; n ? q.cut(n, false) : q.go(c); }, [c, n]);
    try { await p.waitForFunction((n) => { const v = document.querySelector('#clips video.on'); return v && v.dataset.name === n && v.currentTime > 0.15; }, name, { timeout: 15000 }); } catch { wrong(s.id, name, 'no clip:', await p.evaluate(() => [...document.querySelectorAll('#clips video')].map((v) => `${v.dataset.name} ${v.className} ${v.currentTime.toFixed(1)}`).join(', '))); continue; }
    const words = await p.locator('#story .words').textContent(); if (words !== shot.lines[0].say) wrong(s.id, name, 'says', words);
    if (out && !c && !n) { await p.waitForTimeout(500); await p.screenshot({ path: `${out}/${s.id}${small ? '_phone' : ''}.png` }); }
  }
  await p.evaluate(() => globalThis.__battleworld.theatre.teller.player.go(99)); await p.waitForTimeout(400);
  const card = (await p.locator('#story .card').innerText()).replace(/\n+/g, ' / '); if (!card.includes('Continue the story')) wrong(s.id, 'the last card', card);
};
const queue = [...all];
await Promise.all([1, 2, 3].map(async () => {
  const p = await b.newPage(small ? { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true } : { viewport: { width: 1280, height: 720 } }); let id = '';
  p.on('pageerror', (e) => wrong(id, 'error', e.message)); p.on('console', (m) => { if (m.type() === 'error') wrong(id, 'error', m.text()); });
  for (let s; (s = queue.shift());) { id = s.id; try { await one(p, s); } catch (e) { wrong(id, e.message.split('\n')[0]); } }
}));
console.log(`${all.length} films, ${shots} pictures, ${bad} wrong`); await b.close();
