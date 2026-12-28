// Plays the dive again and again with Chrome's own trace running, and names what was busy during any stall.
// An empty page in a second Chrome runs beside it. If both stop at the same moment, the computer paused, not the app.
// node scripts/dev/stall.mjs [phone|laptop] [times]
import { chromium } from '@playwright/test';
const [tier = 'phone', times = '3'] = process.argv.slice(2), phone = tier === 'phone';
const wall = () => { globalThis.__gaps = []; let last = 0; const f = (t) => { if (last && t - last > 100) globalThis.__gaps.push([Math.round(performance.timeOrigin + last), Math.round(t - last)]); last = t; requestAnimationFrame(f); }; requestAnimationFrame(f); };
const other = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist'] }), empty = await other.newPage();
await empty.addInitScript(wall); await empty.goto('http://localhost:4173/assets/greenland/terrain.json'); await empty.waitForTimeout(1500);
let tick = Date.now(); const node = []; setInterval(() => { const t = Date.now(); if (t - tick > 100) node.push([tick, t - tick]); tick = t; }, 10);
const near = (list, [at, ms]) => list.filter(([a, d]) => a < at + ms && a + d > at).map(([a, d]) => `${d} ms`).join(', ') || 'none';
for (let n = 0; n < +times; n++) {
  const b = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force_high_performance_gpu', '--autoplay-policy=no-user-gesture-required'] });
  const p = await b.newPage({ viewport: phone ? { width: 390, height: 844 } : { width: 1280, height: 720 }, hasTouch: phone, isMobile: phone });
  await p.addInitScript(() => { let last = 0; const f = (t) => { if (last && t - last > 100) performance.mark(`STALL ${Math.round(t - last)} ${globalThis.__battleworld?.flow.state}`); last = t; requestAnimationFrame(f); }; requestAnimationFrame(f); });
  await p.addInitScript(wall);
  const is = (x) => p.waitForFunction((v) => globalThis.__battleworld?.flow.state === v, x, { timeout: 45000 });
  await p.goto(`http://localhost:4173/?test&quality=${tier}&domain=greenland&enter`); await is('book'); const since = Date.now();
  await b.startTracing(p, { categories: ['toplevel', 'gpu', 'gpu.angle', 'viz', 'cc', 'blink.user_timing', 'devtools.timeline', 'v8', 'disabled-by-default-v8.gc', 'disabled-by-default-gpu.service', '__metadata'] });
  await p.waitForTimeout(1800); for (let i = 0; i < 5; i++) { await p.evaluate(() => globalThis.__battleworld.stage.book?.next()); await p.waitForTimeout(1150); }
  await is('roam');
  const ev = JSON.parse((await b.stopTracing()).toString()).traceEvents, worst = await p.evaluate(() => `${Math.round(globalThis.__battleworld.worst * 1000)} ms (${globalThis.__battleworld.worstAt})`);
  console.log(`${tier} run ${n + 1}: slowest ${worst}`);
  const gaps = await empty.evaluate(() => globalThis.__gaps);
  for (const g of (await p.evaluate(() => globalThis.__gaps)).slice(-6)) if (g[0] > since) console.log(`  app stopped ${g[1]} ms at ${new Date(g[0]).toISOString().slice(11, 23)}; empty page stopped: ${near(gaps, g)}; this script stopped: ${near(node, g)}`);
  const who = {}; for (const e of ev) if (e.ph === 'M' && (e.name === 'thread_name' || e.name === 'process_name')) who[e.name === 'thread_name' ? `${e.pid}/${e.tid}` : e.pid] = e.args.name;
  for (const m of ev.filter((e) => e.name?.startsWith('STALL'))) {
    const to = m.ts, from = to - +m.name.split(' ')[1] * 1000;
    console.log(' ', m.name);
    const hit = ev.filter((e) => e.ph === 'X' && e.dur > 40000 && e.ts < to && e.ts + e.dur > from && e.dur < 5e6).sort((a, c) => c.dur - a.dur).slice(0, 14);
    for (const e of hit) console.log('   ', Math.round(e.dur / 1000), 'ms', `starts ${Math.round((e.ts - from) / 1000)}`, who[e.pid], who[`${e.pid}/${e.tid}`], e.name, JSON.stringify(e.args ?? {}).slice(0, 170));
  }
  await b.close();
}
console.log('empty page, every stop:', JSON.stringify((await empty.evaluate(() => globalThis.__gaps)).map((g) => g[1])));
await other.close(); process.exit(0);
