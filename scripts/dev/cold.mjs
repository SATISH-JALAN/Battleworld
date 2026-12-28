// Plays a first-ever visit: every shader is made slightly different so the graphics driver can't reuse one it has kept.
// Lists each slow frame and each slow graphics call. Usage: node scripts/dev/cold.mjs [phone|laptop] [warm]
import { chromium } from '@playwright/test';
const [tier = 'laptop', warm = ''] = process.argv.slice(2), phone = tier === 'phone';
const b = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force_high_performance_gpu'] });
const p = await b.newPage({ viewport: phone ? { width: 390, height: 844 } : { width: 1280, height: 720 }, hasTouch: phone, isMobile: phone });
p.on('pageerror', (e) => console.log('PAGEERROR', e.message.slice(0, 300)));
p.on('console', (m) => { if (m.type() === 'error') console.log('error', m.text().slice(0, 400)); });
await p.addInitScript((cold) => {
  const G = WebGL2RenderingContext.prototype, nonce = (Math.random() * 9 + 1).toFixed(6), log = (globalThis.__slow = []);
  const src = G.shaderSource;
  if (cold) G.shaderSource = function (s, t) {
    const i = t.lastIndexOf('}'), frag = t.includes('gl_FragColor');
    return src.call(this, s, t.slice(0, i) + (frag ? ` gl_FragColor.r += ${nonce}e-9; }` : t.includes('gl_Position') ? ` gl_Position.x += ${nonce}e-9 * gl_Position.w; }` : '}') + t.slice(i + 1));
  };
  for (const k of ['getProgramParameter', 'getProgramInfoLog', 'getShaderParameter', 'getActiveUniform', 'linkProgram', 'useProgram', 'drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced', 'texImage2D', 'texSubImage2D', 'texImage3D', 'bufferData', 'generateMipmap', 'readPixels', 'clear', 'renderbufferStorageMultisample', 'texStorage2D', 'texStorage3D', 'finish']) {
    const f = G[k]; if (!f) continue;
    G[k] = function (...a) { const t = performance.now(), r = f.apply(this, a), d = performance.now() - t; if (d > 25) log.push([globalThis.__battleworld?.flow.state ?? 'boot', k, Math.round(d), Math.round(t), new Error().stack.split('\n').slice(2, 7).map((x) => x.trim().replace(/^at /, '').replace(/https?:\/\/[^/]+\//, '')).join(' < ')]); return r; };
  }
  let last = 0; const frame = (n) => { const d = n - last, s = globalThis.__battleworld?.flow.state; if (last && d > 45 && s && s !== 'orbit') log.push([s, 'FRAME', Math.round(d), Math.round(n)]); last = n; requestAnimationFrame(frame); };
  requestAnimationFrame(frame);
}, warm !== 'warm');
await p.goto(`http://localhost:4173/?test&quality=${tier}`);
const is = (x) => p.waitForFunction((v) => globalThis.__battleworld?.flow.state === v, x, { timeout: 45000 });
await is('orbit');
await p.getByRole('button', { name: 'All domains' }).click(); await p.getByRole('searchbox').fill('greenl');
await p.getByRole('button', { name: /^Greenland/ }).click(); await p.getByRole('button', { name: 'Enter Greenland' }).click();
await is('book');
for (let i = 0; i < 4; i++) { await p.getByRole('button', { name: 'Next page' }).click(); await p.waitForTimeout(1100); }
await p.getByRole('button', { name: 'Step inside' }).click();
await is('roam'); await p.waitForTimeout(800);
console.log(tier, warm || 'cold', 'slowest frame', Math.round(await p.evaluate(() => globalThis.__battleworld.worst * 1000)), 'ms');
const log = await p.evaluate(() => globalThis.__slow), load = log.filter((l) => l[0] === 'orbit' || l[0] === 'boot');
console.log(`  while loading: ${load.length} slow calls, ${load.reduce((a, l) => a + l[2], 0)} ms in all, longest ${Math.max(0, ...load.map((l) => l[2]))} ms`);
for (const l of log.filter((l) => !load.includes(l))) console.log('  ' + l.join(' | ').slice(0, 330));
await b.close();
