// A strip of frames from something happening in Greenland. Needs `npm run dev`. node scripts/dev/film.mjs out.jpg [laptop|phone] [worms|sea|bulls|roar|king|offer|walk] [seconds,seconds,...]
import { chromium } from '@playwright/test';
import { writeFileSync } from 'node:fs';
import sharp from 'sharp';
const [out, tier = 'laptop', name = 'worms', secs] = process.argv.slice(2);
// camera, what it looks at, where the visitor stands (x and z, or x, height, z), then the moments to photograph
const SCENES = {
  worms: [[-66.5, 1.7, 252], [-52.5, 1.8, 246], [-66, 250], [0.3, 0.55, 0.9, 1.4, 2.2, 4], 50], roar: [[-55.5, 1.8, 243.5], [-65, 3.4, 236.5], [-62, 244], [1.2, 1.7, 2.4, 3.4, 4.2, 6], 52],
  sea: [[-152, 2.0, -50], [-175, 2.6, -54.3], [-150, -52], [0.4, 0.9, 1.5, 2.2, 3.4, 5], 34], bulls: [[-144.5, 1.9, 133], [-143, 1.4, 125], [-146, 120], [4.5, 6.6, 7.9, 8.5, 8.95, 9.3], 52],
};
const [eye, to, who, at, fov] = SCENES[name];
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force_high_performance_gpu'] });
const p = await b.newPage({ viewport: { width: 960, height: 600 } });
p.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.log(m.type(), m.text().slice(0, 1200)); });
p.on('pageerror', (e) => console.log('PAGEERROR', e.message.slice(0, 500)));
await p.goto(`http://localhost:5173/demo.html?quality=${tier}`);
await p.waitForFunction('window.__ready', null, { timeout: 60000 });
const shots = await p.evaluate((a) => globalThis.__demo.film(...a), [eye, to, who, secs ? secs.split(',').map(Number) : at, fov]);
const small = await Promise.all(shots.map((s) => sharp(Buffer.from(s.split(',')[1], 'base64')).resize(800, 500).toBuffer())), cols = Math.min(3, small.length), rows = Math.ceil(small.length / cols);
writeFileSync(out, await sharp({ create: { width: 800 * cols, height: 500 * rows, channels: 3, background: '#000' } }).composite(small.map((input, i) => ({ input, left: (i % cols) * 800, top: Math.floor(i / cols) * 500 }))).jpeg({ quality: 86 }).toBuffer());
await b.close();
