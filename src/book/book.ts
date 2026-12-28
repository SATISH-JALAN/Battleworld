import * as THREE from 'three';
import { BOOK } from '../config';
import type { WalkData } from '../data/types';
import { captionTimes, pageSources, quote, reveal, type GuideSpec, type PageSpec, type Rect } from './spec';

const FOV = 40, HALF = Math.tan((FOV / 2) * (Math.PI / 180));
const VERT = /* glsl */ `
uniform float uTurn, uA; varying vec2 vU; varying float vTh; varying vec2 vP;
const float R = .085;
void main(){
  vU = uv; vec3 p = vec3(position.x * uA, position.y, 0.); vP = p.xy; vTh = 0.;
  if (uTurn > 0.) {
    float a = mix(.42, .04, smoothstep(0., .8, uTurn)); vec2 dir = vec2(cos(a), sin(a) * -1.);
    float m = uA * .5 * dir.x + .5 * abs(dir.y), line = mix(m, -m - 3.1416 * R, uTurn), over = dot(p.xy, dir) - line;
    if (over > 0.) { float th = over / R; vTh = th; if (th < 3.1416) { p.xy -= dir * (over - R * sin(th)); p.z += R * (1. - cos(th)); } else { p.xy -= dir * (2. * over - 3.1416 * R); p.z += 2. * R; } }
  }
  gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.);
}`;
const FRAG = /* glsl */ `
uniform sampler2D uP0, uP1, uP2, uCap; uniform vec4 uR[3], uC[6]; uniform vec2 uFit[3]; uniform float uV[3], uCv[6], uA, uTime, uTurn, uUnder, uLive, uFade, uCover, uFoot; uniform vec3 uTint;
varying vec2 vU, vP; varying float vTh;
float h(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
vec3 pic(int k, vec2 q){ return k == 0 ? texture2D(uP0, q).rgb : k == 1 ? texture2D(uP1, q).rgb : texture2D(uP2, q).rgb; }
void main(){
  vec2 w = vec2(vU.x * uA, vU.y), uv = vec2(vU.x, 1. - vU.y);
  float grain = n(w * 420.) * .5 + n(w * 60.) * .5; vec3 paper = vec3(.945, .914, .847) * (.955 + .075 * grain);
  float rim = min(min(vU.x * uA, (1. - vU.x) * uA), min(vU.y, 1. - vU.y)); paper *= mix(.86, 1., smoothstep(0., .03, rim + n(w * 18.) * .012));
  vec3 c = mix(paper, uTint * (.82 + .3 * grain), uCover);
  float torn = (n(w * 34.) - .5) * .010 + (n(w * 110.) - .5) * .004;
  for (int k = 0; k < 3; k++) {
    vec4 r = uR[k]; if (r.z <= r.x) continue;
    vec2 a = (uv - r.xy) / (r.zw - r.xy); float d = min(min(uv.x - r.x, r.z - uv.x) * uA, min(uv.y - r.y, r.w - uv.y)) + torn * (1. - uLive);
    float on = smoothstep(0., .0016, d); if (on <= 0.) continue;
    vec2 q = (a - .5) * uFit[k]; if (uLive < .5) { float z = 1. - .055 * smoothstep(0., 9., uTime + float(k)) ; q = q * z + vec2(.012 * sin(uTime * .22 + float(k) * 2.), 0.); } q += .5;
    vec3 g = pic(k, vec2(q.x, 1. - q.y));
    float l = dot(g, vec3(.3, .59, .11)); vec3 line = mix(vec3(.05, .045, .05), paper, smoothstep(.10, .24, l));
    float v = uV[k], ink = smoothstep(0., .22, v * 1.35 - n(w * 7. + float(k) * 9.) * .35 - a.x * .5 * (1. - v)), wash = smoothstep(.45, 1., v + (n(w * 5.) - .5) * .5 * (1. - v));
    g = mix(mix(paper, line, ink), g, wash);
    // something always moves: motes drifting across the picture
    if (uLive < .5) { vec2 m = w * 26. + vec2(uTime * .8, uTime * -.35 + float(k) * 4.); vec2 id = floor(m); float s = h(id + 7.); vec2 o = fract(m) - vec2(.3 + .4 * h(id), .3 + .4 * h(id + 3.)); g = mix(g, vec3(.97, .93, .84), smoothstep(.10, .02, length(o)) * step(.86, s) * .8 * wash); }
    g = mix(vec3(.05, .045, .05), g, max(smoothstep(.0030, .0052, d), uLive * smoothstep(0., .003, d)));
    c = mix(c, g, on * smoothstep(0., .05, v));
  }
  vec4 t = texture2D(uCap, vU); float show = uCover;
  for (int k = 0; k < 6; k++) { vec4 r = uC[k]; if (uv.x > r.x && uv.x < r.z && uv.y > r.y && uv.y < r.w) show = max(show, uCv[k]); }
  if (uv.y > uFoot && uLive < .5) show = 1.;
  c = mix(c, t.rgb / max(t.a, .001), t.a * show);
  if (!gl_FrontFacing) { c = mix(paper * .97, c, .05); }
  // light over the curl, and the shadow it throws on the page below
  if (uTurn > 0.) { float th = min(vTh, 3.1416); c *= .80 + .24 * cos(th * 1.0) * (vTh > 3.14 ? -1. : 1.) + .12 * sin(th); }
  if (uUnder > 0.) { float a = mix(.42, .04, smoothstep(0., .8, uUnder)); vec2 dir = vec2(cos(a), -sin(a)); float m = uA * .5 * dir.x + .5 * abs(dir.y), line = mix(m, -m - .267, uUnder), d = dot(vP, dir) - line; c *= 1. - .5 * exp(-max(d, 0.) * 6.) * smoothstep(-.12, .02, d) * smoothstep(1., .8, uUnder); }
  gl_FragColor = vec4(c, uFade);
}`;

interface Page { spec: PageSpec | null; mesh: THREE.Mesh<THREE.PlaneGeometry, THREE.ShaderMaterial>; times: number[]; words: { text: string; source: string }[]; cap: THREE.CanvasTexture }
export interface BookFrame { phase: 'arrive' | 'pages' | 'push' | 'done'; ink: number; said: { text: string; source: string } | null }

/** The guidebook that opens in the cloud. Its last panel is the live world, and the camera goes through it. */
export class Book {
  readonly scene = new THREE.Scene();
  readonly camera = new THREE.PerspectiveCamera(FOV, 1, 0.01, 50);
  private readonly geo = new THREE.PlaneGeometry(1, 1, 90, 60);
  private readonly root = new THREE.Group();
  private pages: Page[] = [];
  private at = 0; private t = 0; private age = 0; private turn = 0; private turning = false; private drag: number | null = null; private push = -1; private told = 0;
  private aspect = 1;
  private readonly back: THREE.Mesh<THREE.PlaneGeometry, THREE.ShaderMaterial>;
  constructor(private readonly guide: GuideSpec, private readonly data: WalkData, private readonly name: string, private readonly line: string, private readonly plates: Map<string, THREE.Texture>, private readonly live: THREE.Texture, private readonly tint: string, private readonly calm: boolean) {
    this.back = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'varying vec2 p; void main(){ p = uv - .5; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec2 p; void main(){ vec2 d = max(abs(p) - .36, 0.) / .14; gl_FragColor = vec4(.05, .07, .09, .5 * pow(max(0., 1. - length(d)), 2.)); }' }));
    this.root.add(this.back);
    this.scene.add(this.root);
  }
  get page(): number { return this.at; }
  get count(): number { return this.guide.pages.length + 1; }
  get seconds(): number { return this.age; }

  /** Starts from the closed cover. */
  open(): void { this.at = 0; this.t = this.age = this.turn = 0; this.turning = false; this.drag = null; this.push = -1; this.told = 0; this.paint(0); }
  /** Draws every page once, so turning them never waits for the graphics card. */
  warm(r: THREE.WebGLRenderer): void {
    for (const p of this.pages) { p.mesh.visible = true; r.initTexture(p.cap); }
    r.render(this.scene, this.camera);
  }

  private shape = '';
  /** Lays the pages out for the current screen shape. */
  layout(width: number, height: number): void {
    const shape = `${width}x${height}`, keep = this.pages.length > 0;
    if (shape === this.shape) return;
    this.shape = shape;
    this.clear();
    this.aspect = width / height;
    this.camera.aspect = this.aspect; this.camera.updateProjectionMatrix();
    const H = Math.min(1600, Math.round(height * Math.min(2, devicePixelRatio))), W = Math.round(H * this.aspect), px = H / height;
    this.pages.push(this.make(null, W, H, px), ...this.guide.pages.map((p) => this.make(p, W, H, px)));
    this.pages.forEach((p, i) => { p.mesh.position.z = -i * 0.0015; this.root.add(p.mesh); });
    this.back.scale.set(this.aspect * 1.2, 1.24, 1); this.back.position.set(0, -0.02, -0.03);
    if (keep) this.paint(0);
  }
  private make(spec: PageSpec | null, W: number, H: number, px: number): Page {
    const c = document.createElement('canvas'), tall = this.aspect < 1;
    c.width = W; c.height = H;
    const g = c.getContext('2d')!, words: Page['words'] = [], boxes: THREE.Vector4[] = [], rects: THREE.Vector4[] = [], fits: THREE.Vector2[] = [], tex: THREE.Texture[] = [];
    const size = Math.max(16.5 * px, Math.min(H * 0.030, W * 0.046)), font = (s: number, w = 700): string => `${w} ${Math.round(s)}px "Comic Neue", "Comic Sans MS", sans-serif`;
    const wrap = (text: string, max: number): string[] => { const out: string[] = []; let l = ''; for (const w of text.split(' ')) { const n = l ? `${l} ${w}` : w; if (g.measureText(n).width > max && l) { out.push(l); l = w; } else l = n; } out.push(l); return out; };
    const plate = (name: string, r: Rect): void => {
      const t = name === 'live' ? this.live : this.plates.get(name)!, i = t.image as { width: number; height: number } | undefined, ra = ((r[2] - r[0]) * this.aspect) / (r[3] - r[1]), ta = name === 'live' || !i ? ra : i.width / i.height;
      tex.push(t); rects.push(new THREE.Vector4(...r)); fits.push(ra > ta ? new THREE.Vector2(1, ta / ra) : new THREE.Vector2(ra / ta, 1));
    };
    if (!spec) {
      const r: Rect = tall ? [0.07, 0.24, 0.93, 0.86] : [0.36, 0.07, 0.96, 0.93];
      plate(this.guide.cover, r);
      const x = W * (tall ? 0.07 : 0.05), max = W * (tall ? 0.86 : 0.28);
      g.fillStyle = '#f6efe0'; g.textBaseline = 'top';
      g.font = font(size * 0.92); g.fillText('A guide to Battleworld', x, H * (tall ? 0.055 : 0.1));
      let s = size * (tall ? 3 : 3.2);
      g.font = `700 ${s}px "Archivo Variable", Archivo, sans-serif`; while (g.measureText(this.name).width > max) { s *= 0.94; g.font = `700 ${s}px "Archivo Variable", Archivo, sans-serif`; }
      g.fillText(this.name, x, H * (tall ? 0.095 : 0.15));
      g.font = font(size * 0.9, 400); wrap(this.line, max).forEach((l, i) => g.fillText(l, x, H * (tall ? 0.885 : 0.3) + i * size * 1.25 + (tall ? 0 : s * 0.4)));
    } else for (const p of spec.panels) {
      const r = tall ? p.tall : p.wide;
      plate(p.plate, r);
      for (const l of p.lines) {
        const q = quote(this.data, l.find), pw = (r[2] - r[0]) * W, inset = size * 0.7, pad = size * 0.62;
        g.font = font(size); g.textBaseline = 'top';
        const rows = wrap(q.text, Math.min(pw - inset * 2 - pad * 2, size * 17)), bw = Math.max(...rows.map((x) => g.measureText(x).width)) + pad * 2, bh = rows.length * size * 1.22 + pad * 1.5;
        const corner = tall ? l.tallCorner ?? l.corner : l.corner;
        const x = corner[1] === 'l' ? r[0] * W + inset : r[2] * W - inset - bw, y = corner[0] === 't' ? r[1] * H + inset : r[3] * H - inset - bh;
        g.lineWidth = Math.max(1.5, size * 0.09); g.strokeStyle = '#0d0c0e'; g.lineJoin = 'round';
        const say = q.voice === 'balloon', tail = say ? size * 1.05 : 0;
        if (say) {
          // the tail points into the picture, toward whoever is talking
          const up = corner[0] === 'b', tx = l.tail === undefined ? x + bw * (corner[1] === 'l' ? 0.72 : 0.28) : Math.min(x + bw - size * 1.4, Math.max(x + size * 1.4, (r[0] + (r[2] - r[0]) * l.tail) * W)), ey = up ? y : y + bh, d = up ? -tail : tail;
          g.beginPath(); g.roundRect(x, y, bw, bh, Math.min(bh / 2, size * 1.1)); g.fillStyle = '#fffdf6'; g.fill(); g.stroke();
          g.beginPath(); g.moveTo(tx - size * 0.42, ey); g.quadraticCurveTo(tx, ey + d * 0.4, tx + size * 0.35, ey + d); g.quadraticCurveTo(tx + size * 0.45, ey + d * 0.4, tx + size * 0.42, ey); g.fill(); g.stroke();
          g.fillRect(tx - size * 0.38, ey - size * 0.14, size * 0.76, size * 0.28);
        } else {
          g.fillStyle = '#0d0c0e'; g.fillRect(x + size * 0.16, y + size * 0.18, bw, bh);
          g.fillStyle = q.voice === 'doom' ? '#0f3a22' : '#fbf4e2'; g.fillRect(x, y, bw, bh); g.strokeRect(x, y, bw, bh);
        }
        g.fillStyle = q.voice === 'doom' ? '#dcffe4' : '#141216'; rows.forEach((t, i) => g.fillText(t, x + pad, y + pad * 0.85 + i * size * 1.22));
        boxes.push(new THREE.Vector4((x - 4) / W, (y - 4 - (corner[0] === 'b' ? tail : 0)) / H, (x + bw + size * 0.3) / W, (y + bh + size * 0.3 + (corner[0] === 't' ? tail : 0)) / H)); words.push(q);
      }
    }
    if (spec && spec.panels[0]!.plate !== 'live') { g.fillStyle = '#5b5148'; g.font = font(Math.max(12.5 * px, size * 0.62), 400); g.textBaseline = 'middle'; g.fillText(`Sources: ${pageSources(this.data, spec)}`, W * (tall ? 0.045 : 0.03), H * (tall ? 0.897 : 0.957), W * 0.8); g.textAlign = 'right'; g.fillText(String(this.guide.pages.indexOf(spec) + 1), W * (tall ? 0.955 : 0.5), H * (tall ? 0.897 : 0.957)); g.textAlign = 'left'; }
    const cap = new THREE.CanvasTexture(c);
    cap.anisotropy = 4; cap.premultiplyAlpha = true;
    while (rects.length < 3) { rects.push(new THREE.Vector4(0, 0, 0, 0)); fits.push(new THREE.Vector2(1, 1)); tex.push(tex[0]!); }
    while (boxes.length < 6) boxes.push(new THREE.Vector4(2, 2, 2, 2));
    const m = new THREE.ShaderMaterial({ side: THREE.DoubleSide, transparent: true, vertexShader: VERT, fragmentShader: FRAG, uniforms: {
      uP0: { value: tex[0] }, uP1: { value: tex[1] }, uP2: { value: tex[2] }, uCap: { value: cap }, uR: { value: rects }, uC: { value: boxes }, uFit: { value: fits }, uV: { value: [0, 0, 0] }, uCv: { value: [0, 0, 0, 0, 0, 0] },
      uA: { value: this.aspect }, uTime: { value: 0 }, uTurn: { value: 0 }, uUnder: { value: 0 }, uLive: { value: spec?.panels[0]?.plate === 'live' ? 1 : 0 }, uFade: { value: 1 }, uCover: { value: spec ? 0 : 1 }, uFoot: { value: tall ? 0.88 : 0.925 }, uTint: { value: new THREE.Color(this.tint).convertLinearToSRGB() } } });
    const mesh = new THREE.Mesh(this.geo, m);
    mesh.frustumCulled = false;
    return { spec, mesh, times: spec ? captionTimes(spec) : [], words, cap };
  }

  /** Turns to the next page at once. On the last page it goes through the picture. */
  next(): void {
    if (this.age < BOOK.arrive || this.push >= 0) return;
    if (this.at >= this.pages.length - 1) { this.push = 0; return; }
    if (this.turning) return;
    this.turning = true;
  }
  /** Follows a finger. `share` is how far the page has been pulled across. */
  pull(share: number): void { if (this.calm || this.turning || this.at >= this.pages.length - 1 || this.age < BOOK.arrive) return; this.drag = THREE.MathUtils.clamp(share, 0, 1); this.turn = this.drag * 0.8; }
  release(): void { if (this.drag === null) return; if (this.drag > 0.22) this.turning = true; this.drag = null; }

  update(dt: number): BookFrame {
    this.age += dt;
    const last = this.pages.length - 1, page = this.pages[this.at]!;
    let said: BookFrame['said'] = null;
    if (this.age > BOOK.arrive) this.t += dt;
    if (this.turning) {
      this.turn += dt / (this.calm ? 0.35 : BOOK.turn);
      if (this.turn >= 1) { this.turn = 0; this.turning = false; this.at++; this.t = 0; this.told = 0; }
    } else if (this.drag === null) {
      this.turn = Math.max(0, this.turn - dt * 3);
      const wait = page.spec ? page.spec.seconds : 1.5;
      if (!this.calm && this.t > wait && this.push < 0) this.next();
    }
    const now = this.pages[this.at]!;
    if (now.times[this.told] !== undefined && this.t > now.times[this.told]!) said = now.words[this.told++] ?? null;
    if (this.push >= 0) this.push += dt / (this.calm ? 0.6 : BOOK.push);
    const p = this.push >= 0 ? Math.min(1, this.push) : 0, ink = 1 - THREE.MathUtils.smoothstep(p, 0.12, 0.85);
    this.paint(p);
    if (this.at === last && this.push >= 1) return { phase: 'done', ink: 0, said };
    return { phase: this.push >= 0 ? 'push' : this.age < BOOK.arrive ? 'arrive' : 'pages', ink, said };
  }

  private paint(p: number): void {
    const u = (k: number): Record<string, THREE.IUniform> => this.pages[k]!.mesh.material.uniforms;
    this.pages.forEach((q, i) => {
      const v = i === this.at || i === this.at + 1;
      q.mesh.visible = v;
      if (!v) return;
      const t = i === this.at ? this.t : 0, un = u(i), cover = !q.spec, still = this.calm;
      un.uTime!.value = still ? 0 : i === this.at ? this.t : 0;
      un.uV!.value = [0, 1, 2].map((k) => (cover ? 1 : still ? 1 : q.spec!.panels[0]!.plate === 'live' ? 1 : reveal(t + 0.25, k * 0.8, 1.5)));
      un.uCv!.value = Array.from({ length: 6 }, (_, k) => (q.times[k] === undefined ? 0 : still && i === this.at ? 1 : reveal(t, q.times[k]!, 0.22) * (1 - THREE.MathUtils.smoothstep(p, 0, 0.25))));
      const curl = i === this.at && !this.calm ? this.turn : 0;
      un.uTurn!.value = curl * curl * (3 - 2 * curl); un.uUnder!.value = i === this.at + 1 && !this.calm ? this.turn * this.turn * (3 - 2 * this.turn) : 0;
      un.uFade!.value = this.calm && i === this.at ? 1 - this.turn : 1;
    });
    // the book tumbles out of the white and settles
    const a = this.calm ? 1 : Math.min(1, this.age / BOOK.arrive), e = 1 - Math.pow(1 - a, 3), sway = this.calm ? 0 : Math.sin(this.age * 0.7) * 0.006 * (1 - p);
    this.root.position.set((1 - e) * 0.5, (1 - e) * 0.7 + sway, (1 - e) * -7);
    this.root.rotation.set((1 - e) * -1.9 + sway * 1.6, (1 - e) * 1.4 + sway, (1 - e) * 2.3);
    const d0 = (0.5 / HALF) * 1.045, d1 = (0.46 / HALF) * 1.0, k = p * p * (3 - 2 * p);
    this.camera.position.set(0, 0, THREE.MathUtils.lerp(d0, d1, k) - this.at * 0.0015 * k);
    this.back.material.opacity = 1 - p;
    if (p >= 1) { this.root.position.set(0, 0, 0); this.root.rotation.set(0, 0, 0); }
  }
  private clear(): void { this.root.remove(...this.pages.map((p) => p.mesh)); for (const p of this.pages) { p.mesh.removeFromParent(); p.mesh.material.dispose(); p.cap.dispose(); } this.pages = []; }
  dispose(): void { this.clear(); this.geo.dispose(); this.back.geometry.dispose(); this.back.material.dispose(); }
}
