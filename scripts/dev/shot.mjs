// Opens a page in the installed Chrome, runs steps and saves pictures. Usage: node scripts/dev/shot.mjs <url> <steps.json>
// steps: [{"eval":"js"},{"wait":ms},{"shot":"file.jpg"},{"click":[x,y]},{"key":"KeyW","ms":500}]
import { chromium } from '@playwright/test';
import { readFileSync } from 'node:fs';
const [url, steps, w = '1440', h = '810', touch = ''] = process.argv.slice(2);
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force_high_performance_gpu'] });
const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: touch ? 2 : 1, hasTouch: !!touch, isMobile: !!touch });
p.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.log(m.type(), m.text().slice(0, 900)); });
p.on('pageerror', (e) => console.log('PAGEERROR', e.message.slice(0, 500), (e.stack ?? '').split('\n')[1] ?? ''));
const t0 = Date.now();
await p.goto(url, { waitUntil: 'load' });
for (const s of JSON.parse(readFileSync(steps, 'utf8'))) {
  try {
    if (s.until) { await p.waitForFunction(s.until, null, { timeout: s.ms ?? 45000 }); console.log('ready after', Date.now() - t0, 'ms'); }
    if (s.eval) { const v = await p.evaluate(s.eval); if (v !== undefined) console.log(JSON.stringify(v)); }
    if (s.click) await p.mouse.click(...s.click);
    if (s.key) { await p.keyboard.down(s.key); await p.waitForTimeout(s.ms ?? 100); await p.keyboard.up(s.key); }
    if (s.wait) await p.waitForTimeout(s.wait);
    if (s.shot) await p.screenshot({ path: s.shot, type: 'jpeg', quality: 86, timeout: 20000 });
  } catch (e) { console.log('STEP FAILED', JSON.stringify(s).slice(0, 120), e.message.split('\n')[0]); break; }
}
await b.close();
