// Close-up pictures of the characters in the real scene. Needs `npm run dev`. node scripts/dev/people.mjs out.jpg [laptop|phone] [name,name]
import { chromium } from '@playwright/test';
import { writeFileSync } from 'node:fs';
import sharp from 'sharp';
const [out, tier = 'laptop', only = '', ink = '0', secs = '0'] = process.argv.slice(2);
// actor number in CAST, which bone to look at, how far back, how far round and up
const VIEWS = {
  hulk_face: [12, 'head', 1.0, 0.45, 0.0], steve_face: [0, 'head', 0.72, 0.35, 0.0], doc_face: [4, 'head', 1.0, 0.35, 0.0], king_face: [22, 'head', 1.15, 0.3, 0.0], dino_all: [1, 'chest', 14, 1.0, -0.05], dino_side: [1, 'hips', 13, 1.57, 0.0], dino_face: [1, 'head', 4.2, 0.9, -0.05],
  hulk: [12, 'head', 1.9, 0.35, 0.05], hulk_all: [12, 'spine', 4.6, 0.5, 0.1], steve: [0, 'head', 1.25, 0.3, 0.0], steve_all: [0, 'spine', 3.6, 0.5, 0.0], doc: [4, 'head', 1.8, 0.3, 0.0], doc_all: [4, 'spine', 4.4, 0.4, 0.05],
  steve_fist: [0, 'knuckL', 0.42, 0.2, 0.0], steve_fist2: [0, 'knuckR', 0.42, 0.2, 0.0],
  spear_hand: [12, 'knuckR', 0.6, 0.6, 0.0],
  steve_hand: [0, 'handL', 0.7, 0.2, 0.0], steve_hand2: [0, 'handR', 0.7, 0.5, 0.0], king_hand: [22, 'handL', 1.1, 0.2, 0.0], doc_hand: [4, 'handR', 1.1, 0.2, 0.0],
  listen: [5, 'spine', 3.6, 0.3, 0.0], miner2: [18, 'spine', 5.2, 0.4, 0.05], wall: [16, 'spine', 3.6, 0.3, 0.0],
  king: [22, 'head', 2.1, 0.3, 0.0], king_all: [22, 'spine', 5.2, 0.5, 0.0], grey: [13, 'head', 2.0, -0.4, 0.05], dino: [1, 'head', 6.5, 0.7, -0.1], sea: [10, 'head', 5.5, 0.4, 0], sea_face: [10, 'head', 2.2, 0.35, 0.0], sea_all: [10, 'spine', 11, 0.5, 0.1], king2: [23, 'spine', 5.0, 0.4, 0.0], bull_face: [8, 'head', 3.4, 0.7, 0.05], tribe: [14, 'spine', 7.5, 0.3, 0.1], miner: [17, 'spine', 5.2, 0.9, 0.05], bull: [8, 'chest', 5.6, 1.1, 0.05], bull_eye: [8, 'head', 1.5, 1.2, 0.10], bull_legs: [8, 'shinR', 2.6, 1.3, 0.05], bull2: [9, 'chest', 5.5, 0.9, 0.05], worm: [2, 'mid', 8, 0.4, 0.0], guard: [13, 'spine', 5.4, 1.2, 0.05], citizen: [20, 'spine', 5.2, 1.2, 0.05], brown: [21, 'spine', 5.0, 0.6, 0.05], plant: [6, 'mid', 5.5, 0.4, 0.0],
};
const names = only ? only.split(',') : ['hulk', 'steve', 'doc', 'king', 'hulk_all', 'steve_all', 'doc_all', 'king_all'], phone = tier === 'phone';
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force_high_performance_gpu'] });
const p = await b.newPage({ viewport: { width: 1000, height: 1000 } });
p.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.log(m.type(), m.text().slice(0, 1200)); });
p.on('pageerror', (e) => console.log('PAGEERROR', e.message.slice(0, 500)));
await p.goto(`http://localhost:5173/demo.html?quality=${tier}`);
await p.waitForFunction('window.__ready', null, { timeout: 60000 });
const shots = [];
for (const n of names) {
  const [who, round, when] = n.split('@'), view = [...VIEWS[who]]; if (round) view[3] = +round; // steve_all@1.5@4 looks from further round, 4 seconds in
  const url = await p.evaluate(([v, k, t]) => globalThis.__demo.portrait(v, k, t), [view, +ink, +(when ?? secs)]);
  shots.push(await sharp(Buffer.from(url.split(',')[1], 'base64')).resize(+(process.env.SIZE ?? (phone ? 480 : 640))).toBuffer());
}
const meta = await sharp(shots[0]).metadata(), cols = 4, rows = Math.ceil(shots.length / cols);
writeFileSync(out, await sharp({ create: { width: meta.width * Math.min(cols, shots.length), height: meta.height * rows, channels: 3, background: '#000' } }).composite(shots.map((input, i) => ({ input, left: (i % cols) * meta.width, top: Math.floor(i / cols) * meta.height }))).jpeg({ quality: 88 }).toBuffer());
await b.close();
