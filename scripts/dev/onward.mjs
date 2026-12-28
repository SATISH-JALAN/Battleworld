// Plays the end of each story and goes on to the next, in Chrome with the sound muted. Pictures go to the folder given. Needs `npm run dev`. node scripts/dev/onward.mjs folder [phone]
import { chromium } from '@playwright/test';
const [out, small] = process.argv.slice(2), b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--mute-audio', '--enable-gpu', '--use-angle=d3d11'] }), p = await b.newPage(small ? { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true } : { viewport: { width: 1280, height: 720 } });
p.on('pageerror', (e) => console.log('ERROR', e.message)); p.on('console', (m) => { if (m.type() === 'error') console.log('ERROR', m.text()); });
const state = () => p.evaluate(() => globalThis.__battleworld?.flow.state), shot = (n) => p.screenshot({ path: `${out}/${n}${small ? '_phone' : ''}.png` }), until = (s, ms = 40000) => p.waitForFunction((s) => globalThis.__battleworld?.flow.state === s, s, { timeout: ms });
const end = () => p.evaluate(() => { const t = globalThis.__battleworld.theatre.teller.player; t.allow(); t.go(99); }), words = () => p.locator('#story .words').textContent(), card = async (n) => { await p.waitForTimeout(900); console.log(n, '|', (await p.locator('#story .card').innerText()).replace(/\n+/g, ' / ')); await shot(n); };
const t0 = Date.now(), say = (t) => console.log(((Date.now() - t0) / 1000).toFixed(0) + ' s', t);
await p.goto('http://localhost:5173/?test&quality=phone'); await until('orbit'); await p.waitForTimeout(800); await shot('0_globe_first');
await p.getByRole('button', { name: 'Recap', exact: true }).click(); await p.getByRole('button', { name: 'Play the recap' }).click(); await p.waitForTimeout(1200); await end(); await card('1_recap_end');
await p.getByRole('button', { name: /^Start the story/ }).click(); await until('orbit', 5000); await p.waitForTimeout(1300); await shot('2_to_greenland'); say(await state());
await until('book', 90000); say('book'); await p.waitForTimeout(1500); await p.getByRole('button', { name: 'Skip' }).click(); await until('story'); await p.waitForTimeout(1500); say(await words()); await end(); await card('3_greenland_end');
await p.getByRole('button', { name: /^Continue the story/ }).click(); await until('recap', 20000); await p.waitForTimeout(600); say(await words()); await shot('4_way'); await p.waitForTimeout(3500); await shot('5_way_later');
await p.waitForFunction((w) => document.querySelector('#story .words').textContent !== w, await words(), { timeout: 20000 }); await p.waitForTimeout(1500); say(await words()); await shot('6_next_story');
await end(); await card('7_shield_end'); await p.getByRole('button', { name: 'Back to the planet', exact: true }).last().click(); await until('orbit', 5000); await p.waitForTimeout(1800); await shot('8_globe_after');
await b.close();
