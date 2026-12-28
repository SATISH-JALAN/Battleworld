// Which parts of a story picture cost the most triangles. Needs `npm run dev`. node scripts/dev/weighstory.mjs phone river/plant throne/demand
import { chromium } from '@playwright/test';
const [tier = 'phone', ...names] = process.argv.slice(2);
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force_high_performance_gpu'] });
const p = await b.newPage({ viewport: { width: 540, height: 1100 } });
await p.goto(`http://localhost:5173/demo.html?quality=${tier}`); await p.waitForFunction('window.__ready', null, { timeout: 60000 });
for (const n of names) console.log(n, await p.evaluate((n) => {
  const D = globalThis.__demo, s = D.land.scene, count = () => D.shoot(n, [2], 5, 540, 1100)[0].tris, all = count(), rows = [];
  for (const o of s.children) {
    if (o.isLight || !o.visible) continue;
    let t = o.name || o.type; o.traverse((k) => { if (k.isMesh && t === o.type) t = `${o.type}/${k.name}/${(k.material?.customProgramCacheKey?.() ?? '').slice(0, 30)}`; });
    const m = new Map(); o.traverse((k) => { m.set(k, k.layers.mask); k.layers.mask = 0; }); const less = all - count(); for (const [k, v] of m) k.layers.mask = v;
    if (less > 6000) rows.push([less, `${Math.round(less / 1000)}k ${t} (${o.children.length})`]);
  }
  return `${Math.round(all / 1000)}k: ` + rows.sort((a, c) => c[0] - a[0]).slice(0, 7).map((r) => r[1]).join(' | ');
}, n));
await b.close();
