// Compares a build with the budgets in docs/07-technical.md. Needs `npm run preview`. node scripts/dev/budget.mjs [phone|laptop]
import { chromium } from '@playwright/test';
const tier = process.argv[2] ?? 'phone', phone = tier === 'phone';
const b = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force_high_performance_gpu'] });
const p = await b.newPage({ viewport: phone ? { width: 412, height: 870 } : { width: 1600, height: 900 }, deviceScaleFactor: phone ? 2.6 : 1.25, hasTouch: phone, isMobile: phone });
const mb = () => p.evaluate(() => performance.getEntriesByType('resource').reduce((a, r) => a + (r.encodedBodySize || 0), 0) / 1048576);
const is = (s) => p.waitForFunction((x) => globalThis.__battleworld?.flow.state === x, s, { timeout: 45000 });
/** Draw calls, triangles and frame rate, averaged over about a second. */
const look = () => p.evaluate(async () => {
  const i = globalThis.__battleworld.stage.r.info, tick = () => new Promise((ok) => requestAnimationFrame(ok));
  i.autoReset = false; await tick(); i.reset(); const t = performance.now(); let n = 0;
  while (performance.now() - t < 900) { await tick(); n++; }
  const r = { calls: Math.round(i.render.calls / n), triangles: Math.round(i.render.triangles / n / 1000) + 'k', fps: Math.round((n * 1000) / (performance.now() - t)) };
  i.autoReset = true; return r;
});
await p.goto(`http://localhost:4173/?test&quality=${tier}`); await is('orbit'); await p.waitForTimeout(800);
const first = await mb(); console.log(tier, 'to orbit', first.toFixed(1), 'MB', JSON.stringify(await look()));
await p.goto(`http://localhost:4173/?test&quality=${tier}&domain=greenland&enter&skip=comic`); await is('roam');
console.log('Greenland', ((await mb()) - first).toFixed(1), 'MB');
for (const [name, x, z, yaw] of [['desert', 4, 268, 2.6], ['jungle', -120, 90, 3.9], ['bulls', -143, 119, 0], ['lake', -140, -40, 4.4], ['wall', -10, -190, 3.3], ['town', 150, -204, 2], ['fortress', 270, -264, 3.6]]) {
  await p.evaluate(([a, c, y]) => globalThis.__battleworld.explore.travel(a, c, y), [x, z, yaw]); await p.waitForTimeout(500);
  console.log(' ', name.padEnd(9), JSON.stringify(await look()));
}
await b.close();
