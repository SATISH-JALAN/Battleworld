// Pictures of the Greenland story, shot by shot. Needs `npm run dev`. node scripts/dev/story.mjs out.jpg [laptop|phone] [wide|tall] [chapter or chapter/shot,...] [share,share]
import { chromium } from '@playwright/test';
import { readFileSync, writeFileSync } from 'node:fs';
import sharp from 'sharp';
const [out, tier = 'laptop', shape = 'wide', only = '', shares = '0.15,0.75'] = process.argv.slice(2), tall = shape === 'tall';
const [w, h] = tall ? [540, 1100] : [1280, 720], show = tall ? 300 : +(process.env.SIZE ?? 640), S = JSON.parse(readFileSync('stories/greenland.json', 'utf8'));
const secs = Object.fromEntries(S.chapters.flatMap((c) => c.shots.map((s) => [`${c.moment}/${s.id}`, s.lines.reduce((a, l) => a + l.say.split(/\s+/).length / 2.7 + 1.75, 0)])));
const want = only.split(',').filter(Boolean), names = Object.keys(secs).filter((n) => !want.length || want.some((x) => n === x || n.startsWith(`${x}/`)));
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force_high_performance_gpu'] });
const p = await b.newPage({ viewport: { width: w, height: h } });
p.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.log(m.type(), m.text().slice(0, 1200)); });
p.on('pageerror', (e) => console.log('PAGEERROR', e.message.slice(0, 500)));
await p.goto(`http://localhost:5173/demo.html?quality=${tier}`);
await p.waitForFunction('window.__ready', null, { timeout: 60000 });
const tiles = [];
for (const n of names) {
  const got = await p.evaluate((a) => globalThis.__demo.shoot(...a), [n, shares.split(',').map((x) => +x * secs[n]), secs[n], w, h]);
  console.log(n, `${secs[n].toFixed(1)}s`, got.map((g) => `${Math.round(g.tris / 1000)}k`).join(' '));
  for (const g of got) tiles.push(await sharp(Buffer.from(g.url.split(',')[1], 'base64')).resize(show).composite([{ input: Buffer.from(`<svg width="${show}" height="26"><rect width="${show}" height="26" fill="#000a"/><text x="6" y="18" font-size="15" font-family="Arial" fill="#fff">${n}</text></svg>`), top: 0, left: 0 }]).toBuffer());
}
const th = (await sharp(tiles[0]).metadata()).height, cols = tall ? 6 : shares.split(',').length * (tiles.length > 8 ? 2 : 1), rows = Math.ceil(tiles.length / cols);
writeFileSync(out, await sharp({ create: { width: show * cols, height: th * rows, channels: 3, background: '#000' } }).composite(tiles.map((input, i) => ({ input, left: (i % cols) * show, top: Math.floor(i / cols) * th }))).jpeg({ quality: 84 }).toBuffer());
await b.close();
