// Lists which parts of Greenland cost the most triangles. Needs `npm run preview`. node scripts/dev/weigh.mjs phone x z yaw
import { chromium } from '@playwright/test';
const [tier = 'phone', x = '-10', z = '-190', yaw = '3.3'] = process.argv.slice(2);
const b = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force_high_performance_gpu'] });
const p = await b.newPage({ viewport: { width: 412, height: 870 } });
await p.goto(`http://localhost:4173/?test&quality=${tier}&domain=greenland&enter&skip=comic`);
await p.waitForFunction(() => globalThis.__battleworld?.flow.state === 'roam', null, { timeout: 45000 });
await p.evaluate(([a, c, y]) => globalThis.__battleworld.explore.travel(a, c, y), [+x, +z, +yaw]); await p.waitForTimeout(700);
console.log(await p.evaluate(async () => {
  const { stage } = globalThis.__battleworld, i = stage.r.info, s = stage.visit.world.scene, tick = () => new Promise((ok) => requestAnimationFrame(ok));
  i.autoReset = false;
  const count = async () => { await tick(); i.reset(); await tick(); return i.render.triangles; };
  const all = await count(), rows = [];
  for (const o of [...s.children]) {
    if (o.isLight || !o.visible) continue;
    const l = o.layers.mask, off = (v) => o.traverse((k) => { k.userData.__l ??= k.layers.mask; k.layers.mask = v ? 0 : k.userData.__l; });
    off(true); const n = all - (await count()); off(false); void l;
    let name = o.name || o.type; o.traverse((k) => { if (k.isMesh && name === o.type) name = `${o.type}/${k.name || k.material?.customProgramCacheKey?.().slice(0, 24) || k.type}`; });
    rows.push(`${String(Math.round(n / 1000)).padStart(5)}k  ${name} (${o.children.length} parts)`);
  }
  return `${Math.round(all / 1000)}k in all\n` + rows.sort((a, c) => parseInt(c) - parseInt(a)).slice(0, 14).join('\n');
}));
await b.close();
