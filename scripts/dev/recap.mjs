// Pictures of the recap, shot by shot, in the real app. Needs `npm run dev`. node scripts/dev/recap.mjs out.jpg [laptop|phone] [wide|tall] [shot,...] [share,share]
import { chromium } from '@playwright/test';
import { readFileSync, writeFileSync } from 'node:fs';
import sharp from 'sharp';
const [out, tier = 'laptop', shape = 'wide', only = '', shares = '0.1,0.5,0.95'] = process.argv.slice(2), tall = shape === 'tall';
const [w, h] = tall ? [540, 1100] : [1280, 720], width = tall ? 270 : +(process.env.SIZE ?? 480), S = JSON.parse(readFileSync('stories/recap.json', 'utf8'));
const secs = Object.fromEntries(S.chapters.flatMap((c) => c.shots.map((s) => [s.id, s.lines.reduce((a, l) => a + l.say.split(/\s+/).length / 2.7 + 1.75, 0)])));
const names = Object.keys(secs).filter((n) => !only || only.split(',').includes(n)), at = shares.split(',').map(Number);
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force_high_performance_gpu'] });
const p = await b.newPage({ viewport: { width: w, height: h } });
p.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.log(m.type(), m.text().slice(0, 1500)); });
p.on('pageerror', (e) => console.log('PAGEERROR', e.message.slice(0, 500)));
await p.goto(`http://localhost:5173/?quality=${tier}&test`);
await p.waitForFunction('globalThis.__battleworld?.flow.state === "orbit"', null, { timeout: 60000 });
const load = await p.evaluate(async (tier) => {
  const { Recap } = await import('/src/recap/recap.ts'), { Progress } = await import('/src/engine/load.ts'), { QUALITY } = await import('/src/config.ts'), s = globalThis.__battleworld.stage, t = performance.now();
  globalThis.__recap = await Recap.load('/', QUALITY[tier], s.planet, false, s.r, new Progress(() => {})); s.r.setAnimationLoop(null); return performance.now() - t;
}, tier);
console.log(`loads in ${load.toFixed(0)} ms`);
const tiles = [];
for (const n of names) {
  const got = await p.evaluate(([n, secs, at, aspect]) => {
    const R = globalThis.__recap, r = globalThis.__battleworld.stage.r, out = []; R.cut(n); let t = 0;
    R.draw(r, 0, 0, 0.001, aspect);
    for (const a of at) { const to = a * secs; while (t < to) { const dt = Math.min(0.1, to - t); t += dt; R.draw(r, t / secs, t, dt, aspect); } r.info.autoReset = false; r.info.reset(); R.draw(r, a, t, 0.001, aspect); out.push({ url: r.domElement.toDataURL('image/webp', 0.92), tris: r.info.render.triangles }); r.info.autoReset = true; }
    return out;
  }, [n, secs[n], at, w / h]);
  console.log(n, `${secs[n].toFixed(1)}s`, got.map((g) => `${Math.round(g.tris / 1000)}k`).join(' '));
  for (const g of got) tiles.push(await sharp(Buffer.from(g.url.split(',')[1], 'base64')).resize(width).composite([{ input: Buffer.from(`<svg width="${width}" height="22"><text x="6" y="16" font-size="14" font-family="Arial" fill="#fff">${n}</text></svg>`), top: 0, left: 0 }]).toBuffer());
}
const th = (await sharp(tiles[0]).metadata()).height, cols = tall ? 6 : at.length, rows = Math.ceil(tiles.length / cols);
writeFileSync(out, await sharp({ create: { width: width * cols, height: th * rows, channels: 3, background: '#000' } }).composite(tiles.map((input, i) => ({ input, left: (i % cols) * width, top: Math.floor(i / cols) * th }))).jpeg({ quality: 86 }).toBuffer());
await b.close();
