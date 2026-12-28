// Goes through the recap and the story as a visitor would, and photographs each step. Needs `npm run dev`. node scripts/dev/tour.mjs outdir [laptop|phone]
import { chromium } from '@playwright/test';
const [dir, tier = 'laptop', port = '5173'] = process.argv.slice(2), phone = tier === 'phone';
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force_high_performance_gpu', '--autoplay-policy=no-user-gesture-required'] });
const c = await b.newContext(phone ? { viewport: { width: 412, height: 880 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true } : { viewport: { width: 1366, height: 768 } }), p = await c.newPage(), t0 = Date.now();
p.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.log(m.type(), m.text().slice(0, 700)); }); p.on('pageerror', (e) => console.log('PAGEERROR', e.message.slice(0, 700)));
const state = (s) => p.waitForFunction((x) => globalThis.__battleworld?.flow.state === x, s, { timeout: 60000 }), snap = async (n) => { await p.screenshot({ path: `${dir}/${tier}_${n}.jpg`, type: 'jpeg', quality: 80 }); console.log(((Date.now() - t0) / 1000).toFixed(1), n); }, press = (name) => p.getByRole('button', { name, exact: true }).click(), wait = (ms) => p.waitForTimeout(ms);
await p.goto(`http://localhost:${port}/?test&quality=${tier}`); await state('orbit'); await wait(1500);
await press('Recap'); await p.getByText('How everyone ended up here').waitFor(); await snap('01_recap_card');
await press('Play the recap'); await wait(1600); await snap('02_recap'); await p.getByRole('button', { name: /Chapter 5/ }).click(); await wait(5200); await snap('03_recap_pieces');
await press('Pause'); await wait(300); await press('Play'); await press('Next'); await wait(1500); await p.evaluate(() => { const t = globalThis.__battleworld.theatre.teller.player; t.go(99); }); await wait(500); await snap('04_recap_end');
await press('See Greenland'); await wait(2500); await state('orbit'); await snap('05_card');
await press('Watch the story'); await state('book'); await wait(1800); await snap('06_book'); await press('Skip'); await state('story'); await wait(1500); await snap('07_story_ink'); await wait(3500); await snap('08_story');
await press('Next'); await wait(3500); await snap('09_arena'); await press('Step in here'); await state('roam'); await wait(900); await snap('10_stepped_in');
await press('Back to the story'); await state('story'); await wait(1200); await snap('11_back'); await p.getByRole('button', { name: /Chapter 8/ }).click(); await wait(1100); await snap('12_ask');
await press('Show the ending'); await wait(4500); await snap('13_throne'); await p.evaluate(() => globalThis.__battleworld.theatre.teller.player.go(99)); await wait(600); await snap('14_end');
await press('Step into Greenland'); await state('roam'); await wait(900); await snap('15_walk'); await b.close();
