// Does the untouched globe draw less often, and wake at once? node scripts/dev/rest.mjs (the app must run on 5173)
import { chromium } from '@playwright/test';
const b = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force_high_performance_gpu'] });
const p = await b.newPage({ viewport: { width: 900, height: 520 } });
await p.goto('http://localhost:5173/?test'); await p.waitForFunction(() => globalThis.__battleworld?.flow.state === 'orbit', null, { timeout: 60000 }); await p.waitForTimeout(1500);
const rate = () => p.evaluate(async () => { const i = globalThis.__battleworld.stage.r.info.render, a = i.frame, t = performance.now(); await new Promise((k) => setTimeout(k, 3000)); return +((i.frame - a) / ((performance.now() - t) / 1000)).toFixed(1); });
await p.evaluate(async () => { for (const e of performance.getEntriesByType('resource')) if (/\/src\/config\.ts/.test(e.name)) (await import(/* the copy the app itself uses */ e.name)).PLANET.rest.after = 4; });
await p.mouse.move(100, 100); const busy = await rate(); await p.waitForTimeout(1500); const rest = await rate(); await p.mouse.move(300, 200); const woken = await rate();
console.log({ busy, rest, woken }); await b.close();
