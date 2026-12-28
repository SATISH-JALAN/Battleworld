// Draws the guidebook pictures from our own Greenland scene and saves them. Needs `npm run dev` running.
// node scripts/dev/plates.mjs [http://localhost:5173] [name,name]
import { chromium } from '@playwright/test';
import { mkdirSync } from 'node:fs';
import sharp from 'sharp';
const base = process.argv[2] ?? 'http://localhost:5173', only = process.argv[3]?.split(','), out = 'public/assets/comics/greenland';
mkdirSync(out, { recursive: true });
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force_high_performance_gpu'] });
const p = await b.newPage({ viewport: { width: 1440, height: 810 } });
await p.goto(`${base}/demo.html?quality=laptop`);
await p.waitForFunction('window.__ready', null, { timeout: 45000 });
for (const n of only ?? (await p.evaluate('__demo.plates'))) {
  const url = await p.evaluate((k) => globalThis.__demo.plate(k), n), data = Buffer.from(url.split(',')[1], 'base64');
  const { width } = await sharp(data).metadata(), done = await sharp(data).resize(width / 2).webp({ quality: 82, effort: 6 }).toFile(`${out}/${n}.webp`);
  console.log(n, Math.round(done.size / 1024), 'KB');
}
await b.close();
