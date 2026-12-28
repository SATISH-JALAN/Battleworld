// Writes down how a shot of the story moves, frame by frame, so Blender can film exactly the same thing: the camera, and every bone of everyone in it.
// Needs `npm run dev`. node scripts/film/takes.mjs [chapter or chapter/shot,...] [frames per second]
import { chromium } from '@playwright/test';
import { mkdirSync, writeFileSync } from 'node:fs';
import { readFileSync } from 'node:fs';
const [only = '', fps = '24', shape = 'wide'] = process.argv.slice(2), S = JSON.parse(readFileSync('stories/greenland.json', 'utf8')), want = only.split(',').filter(Boolean);
const shots = S.chapters.flatMap((c) => c.shots.map((s) => ({ name: `${c.moment}/${s.id}`, secs: s.lines.reduce((a, l) => a + l.say.trim().split(/\s+/).length / 2.7 + 1.75, 0) }))).filter((s) => !want.length || want.some((x) => s.name === x || s.name.startsWith(`${x}/`)));
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force_high_performance_gpu'] }), p = await b.newPage({ viewport: { width: 640, height: 360 } });
p.on('pageerror', (e) => console.log('PAGEERROR', e.message.slice(0, 500)));
await p.goto('http://localhost:5173/demo.html?quality=laptop'); await p.waitForFunction('window.__ready', null, { timeout: 60000 });
const bytes = (s) => Buffer.from(s, 'base64');
const land = await p.evaluate(() => {
  const s = globalThis.__demo.land.shared, enc = (a) => { const u = new Uint8Array(a.buffer, a.byteOffset, a.byteLength); let t = ''; for (let i = 0; i < u.length; i += 32768) t += String.fromCharCode(...u.subarray(i, i + 32768)); return btoa(t); };
  return { n: s.field.n, half: s.field.half, h: enc(s.field.h instanceof Float32Array ? s.field.h : new Float32Array(s.field.h)), sun: s.u.uSun.value.toArray() };
});
mkdirSync('scripts/film/raw/shapes', { recursive: true }); writeFileSync('scripts/film/raw/height.f32', bytes(land.h)); writeFileSync('scripts/film/raw/land.json', JSON.stringify({ n: land.n, half: land.half, sun: land.sun }));
for (const { name, secs } of shots) {
  const got = await p.evaluate(([name, secs, fps, tall]) => globalThis.__demo.record(name, secs, fps, tall), [name, secs, +fps, shape === 'tall']);
  const dir = `scripts/film/raw/${name.replace('/', '_')}${shape === 'tall' ? '_tall' : ''}`; mkdirSync(dir, { recursive: true });
  writeFileSync(`${dir}/take.json`, JSON.stringify({ name, secs, fps: +fps, ...got.meta })); writeFileSync(`${dir}/take.f32`, bytes(got.data));
  for (const g of got.set.shapes) { // one file for each shape: a line that says what is inside, then the numbers
    const at = Object.entries({ ...g.parts, index: g.index }).filter(([, v]) => v).map(([k, v]) => [k, bytes(v)]), head = Buffer.from(JSON.stringify({ name: g.name, parts: at.map(([k, b]) => [k, b.length]) }) + '\n');
    writeFileSync(`scripts/film/raw/shapes/${g.id}.bin`, Buffer.concat([head, ...at.map(([, b]) => b)]));
  }
  writeFileSync(`${dir}/set.json`, JSON.stringify(got.set.things));
  console.log(name, `${secs.toFixed(1)} s`, `${got.meta.frames} frames`, got.meta.who.map((w) => w.model).join(', '));
}
await b.close();
