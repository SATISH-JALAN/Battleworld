// Lists every slow step of our own code during the dive and the guidebook. Needs `npm run preview`. node scripts/dev/hitch.mjs [laptop|phone] [ms]
import { chromium } from '@playwright/test';
const [tier = 'laptop', limit = '14'] = process.argv.slice(2);
const b = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force_high_performance_gpu'] });
const p = await b.newPage({ viewport: { width: 1440, height: 810 } });
await p.goto(`http://localhost:4173/?test&quality=${tier}&domain=greenland&enter`);
await p.waitForFunction(() => globalThis.__battleworld?.stage, null, { timeout: 45000 });
await p.evaluate((max) => {
  const w = globalThis.__battleworld, out = (globalThis.__slow = []), wrap = (o, k, name) => { const f = o[k]; if (typeof f !== 'function') return; o[k] = function (...a) { const n = w.stage.r.info.programs.length, t = performance.now(), v = f.apply(this, a), d = performance.now() - t; if (d > max) out.push(`${w.flow.state} page ${w.stage.book?.page ?? '-'} ${name} ${d.toFixed(0)} ms, built ${w.stage.r.info.programs.length - n} shaders, ${w.stage.r.info.programs.slice(n).map((x) => (x.name || x.cacheKey.slice(0, 60).replace(/\s+/g, ' '))).join(' | ')}`); return v; }; };
  const g = w.stage.r; wrap(g, 'render', 'draw'); wrap(g, 'initTexture', 'picture');
  // names whatever makes the graphics card build a new shadow shader
  let base = Object.getPrototypeOf(w.stage.planet.scene); while (!Object.hasOwn(base, 'onBeforeShadow')) base = Object.getPrototypeOf(base);
  let count = 0;
  base.onBeforeShadow = () => { count = g.info.programs.length; };
  base.onAfterShadow = (_r, o) => { if (g.info.programs.length > count) out.push(`   ^ ${w.flow.state} page ${w.stage.book?.page ?? '-'}: shadow shader for ${o.type} ${o.name || o.material?.type} in ${o.parent?.type} ${o.parent?.name}, ${o.geometry?.type} ${o.count ?? ''}, side ${o.material?.side}, see-through ${o.material?.alphaTest} ${o.material?.alphaToCoverage}`); };
  const seen = setInterval(() => { const v = w.stage.visit; if (!v) return; clearInterval(seen); wrap(v.world, 'update', 'world'); for (const e of v.world.scene.children) void e; wrap(w.stage, 'draw', 'stage.draw'); wrap(w.stage, 'frame', 'stage.frame'); }, 20);
}, +limit);
await p.waitForFunction(() => globalThis.__battleworld.flow.state === 'book', null, { timeout: 45000 });
for (let i = 0; i < 9 && !(await p.getByRole('button', { name: 'Step inside' }).isVisible()); i++) { await p.getByRole('button', { name: 'Next page' }).click(); await p.waitForTimeout(1300); }
await p.waitForTimeout(1200);
console.log(await p.evaluate(() => `programs ${globalThis.__battleworld.stage.r.info.programs.length}`));
console.log((await p.evaluate(() => globalThis.__slow)).join('\n') || 'nothing slow');
await b.close();
