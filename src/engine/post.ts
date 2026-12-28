import * as THREE from 'three';
import { LIGHT, type Quality } from '../config';

const VERT = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }';

/** Draws the world in high range, adds glow, then develops it like film. Also holds the ink look for the guidebook. */
export class Post {
  readonly target: THREE.WebGLRenderTarget;
  private readonly a: THREE.WebGLRenderTarget;
  private readonly b: THREE.WebGLRenderTarget;
  private readonly tri: THREE.Mesh;
  private readonly cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private readonly bright: THREE.ShaderMaterial;
  private readonly blur: THREE.ShaderMaterial;
  readonly final: THREE.ShaderMaterial;
  constructor(private readonly r: THREE.WebGLRenderer, private readonly q: Quality) {
    this.target = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: q.msaa });
    this.target.depthTexture = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType);
    this.a = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false });
    this.b = this.a.clone();
    const mk = (fragmentShader: string, uniforms: Record<string, THREE.IUniform>): THREE.ShaderMaterial =>
      new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader, uniforms, depthTest: false, depthWrite: false });
    this.bright = mk(`varying vec2 vUv; uniform sampler2D t; uniform vec2 px;
      void main(){ vec3 c = vec3(0.); for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) c += min(texture2D(t, vUv + (vec2(i, j) - .5) * px * 2.).rgb, vec3(24.));
      c *= .25; float l = max(c.r, max(c.g, c.b)); gl_FragColor = vec4(c * smoothstep(1.1, 3.4, l), 1.); }`, { t: { value: null }, px: { value: new THREE.Vector2() } });
    this.blur = mk(`varying vec2 vUv; uniform sampler2D t; uniform vec2 dir;
      void main(){ vec3 c = texture2D(t, vUv).rgb * .19; float w[4]; w[0] = .16; w[1] = .115; w[2] = .075; w[3] = .055;
      for (int i = 0; i < 4; i++){ vec2 o = dir * (float(i) * 2. + 1.4); c += (texture2D(t, vUv + o).rgb + texture2D(t, vUv - o).rgb) * w[i]; } gl_FragColor = vec4(c, 1.); }`, { t: { value: null }, dir: { value: new THREE.Vector2() } });
    this.final = mk(`varying vec2 vUv; uniform sampler2D t, g, z; uniform vec2 px; uniform float uExp, uInk, uTime, near, far, uBrush; uniform vec3 uGel;
      #define REACH ${q.tier === 'phone' ? 2 : 3}
      float ld(vec2 u){ float d = texture2D(z, u).r; return near * far / (far - d * (far - near)); }
      // filmic curve with soft shoulders, close to AgX
      vec3 film(vec3 x){ x = max(x, 0.); vec3 a = x * (2.51 * x + .03), b = x * (2.43 * x + .59) + .14; return clamp(a / b, 0., 1.); }
      vec3 grade(vec3 c){
        c *= uExp;
        mat3 m = mat3(.842, .042, .042, .078, .878, .078, .080, .080, .880); c = m * c;
        c = film(c); mat3 im = mat3(1.197, -.053, -.053, -.098, 1.152, -.098, -.099, -.099, 1.151); c = clamp(im * c, 0., 1.);
        float l = dot(c, vec3(.3, .59, .11)); c = mix(vec3(l), c, .98); return clamp(c, 0., 1.); }
      vec3 dev(vec2 u){ return grade((texture2D(t, u).rgb + texture2D(g, u).rgb * .30) * uGel); }
      float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
      vec3 enc(vec3 c){ return mix(c * 12.92, 1.055 * pow(max(c, 1e-5), vec3(1. / 2.4)) - .055, step(.0031308, c)); }
      // the book's pictures: laid down in brush strokes that follow the shapes, with a fine dark line round people and things
      vec3 squash(vec2 u){ vec3 c = texture2D(t, u).rgb; return c / (1. + max(c.r, max(c.g, c.b))); }
      vec3 ink(vec2 u){
        vec2 o = px * uBrush; float d = ld(u);
        float gx = dot(squash(u + vec2(o.x * 2., 0.)) - squash(u - vec2(o.x * 2., 0.)), vec3(1.)), gy = dot(squash(u + vec2(0., o.y * 2.)) - squash(u - vec2(0., o.y * 2.)), vec3(1.)), g2 = length(vec2(gx, gy));
        vec2 along = g2 > .02 ? vec2(-gy, gx) / g2 : vec2(.8, .6); float pull = 1. + .9 * smoothstep(.02, .3, g2);
        // four overlapping windows; the calmest one wins, which keeps edges sharp and flattens what lies between
        vec4 m[4]; vec3 q[4]; for (int k = 0; k < 4; k++) { m[k] = vec4(0.); q[k] = vec3(0.); }
        for (int j = -REACH; j <= REACH; j++) for (int i = -REACH; i <= REACH; i++) {
          vec2 r = along * float(i) * pull + vec2(-along.y, along.x) * float(j) / pull; vec3 c = squash(u + r * o); vec4 a = vec4(c, 1.);
          if (i <= 0 && j <= 0) { m[0] += a; q[0] += c * c; } if (i >= 0 && j <= 0) { m[1] += a; q[1] += c * c; } if (i <= 0 && j >= 0) { m[2] += a; q[2] += c * c; } if (i >= 0 && j >= 0) { m[3] += a; q[3] += c * c; }
        }
        vec4 all = vec4(0.); for (int k = 0; k < 4; k++) { vec3 c = m[k].rgb / m[k].a, v = abs(q[k] / m[k].a - c * c); float w = 1. / (2e-5 + pow(dot(v, vec3(1.)), 1.5)); all += vec4(c, 1.) * w; }
        vec3 c = all.rgb / all.a; c = c / max(1. - max(c.r, max(c.g, c.b)), .02) + texture2D(g, u).rgb * .30; c = enc(grade(c * uGel));
        // richer colour and firmer darks than a photograph, on paper with a little tooth
        float l = dot(c, vec3(.3, .59, .11)); c = mix(vec3(l), c, 1.16); c = mix(c, c * c * (3. - 2. * c), .38);
        vec2 w = u / px / uBrush; float tooth = h(floor(w * .9)) * .5 + h(floor(w * .31 + 7.)) * .5; c *= .965 + .07 * tooth;
        vec2 e2 = o * 1.05; float e = abs(ld(u + vec2(e2.x, 0.)) + ld(u - vec2(e2.x, 0.)) - 2. * d) + abs(ld(u + vec2(0., e2.y)) + ld(u - vec2(0., e2.y)) - 2. * d);
        float line = smoothstep(.022, .075, e / (d + .5)) * (1. - smoothstep(30., 140., d) * .55) * (.75 + .25 * tooth);
        return mix(c, vec3(.055, .042, .045), clamp(line, 0., 1.) * .80); }
      void main(){
        vec3 c; if (uInk < .999) { c = enc(dev(vUv)); vec2 v = vUv - .5; c *= 1. - dot(v, v) * .34; c += (h(vUv * 913. + fract(uTime)) - .5) * .016; } else c = vec3(0.);
        if (uInk > .001) c = mix(c, ink(vUv), uInk);
        gl_FragColor = vec4(c, 1.); }`, {
      t: { value: null }, g: { value: null }, z: { value: null }, px: { value: new THREE.Vector2() }, uExp: { value: LIGHT.exposure }, uInk: { value: 0 }, uTime: { value: 0 }, near: { value: 0.1 }, far: { value: 100 }, uBrush: { value: 1.3 }, uGel: { value: new THREE.Color(1, 1, 1) },
    });
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2));
    this.tri = new THREE.Mesh(g, this.final);
    this.tri.frustumCulled = false;
  }
  setSize(w: number, h: number): void {
    w = Math.max(2, Math.round(w)); h = Math.max(2, Math.round(h));
    if (this.target.width === w && this.target.height === h) return;
    this.target.setSize(w, h);
    const k = this.q.tier === 'phone' ? 6 : 4;
    this.a.setSize(Math.ceil(w / k), Math.ceil(h / k)); this.b.setSize(Math.ceil(w / k), Math.ceil(h / k));
  }
  /** Builds every pass in the background. The last one draws into the book's live panel and onto the screen, which are two shaders. */
  async build(live: THREE.WebGLRenderTarget): Promise<void> {
    const go = (m: THREE.ShaderMaterial, to: THREE.WebGLRenderTarget | null): Promise<unknown> => { this.tri.material = m; this.r.setRenderTarget(to); const p = this.r.compileAsync(this.tri, this.cam); this.r.setRenderTarget(null); return p; };
    await Promise.all([go(this.bright, this.a), go(this.blur, this.a), go(this.final, live)]);
    await go(this.final, null);
  }
  private pass(m: THREE.ShaderMaterial, to: THREE.WebGLRenderTarget | null): void {
    this.tri.material = m;
    this.r.setRenderTarget(to);
    this.r.render(this.tri, this.cam);
  }
  /** Colours the light, as a stage lamp's filter does. White changes nothing. */
  gel(r: number, g: number, b: number): void { (this.final.uniforms.uGel!.value as THREE.Color).setRGB(r, g, b); }
  /** The scene and its shadows alone, without the glow or the final colours. */
  scene(scene: THREE.Scene, cam: THREE.PerspectiveCamera): void { this.r.setRenderTarget(this.target); this.r.clear(); this.r.render(scene, cam); }
  render(scene: THREE.Scene, cam: THREE.PerspectiveCamera, out: THREE.WebGLRenderTarget | null, ink = 0): void {
    this.scene(scene, cam);
    this.bright.uniforms.t!.value = this.target.texture;
    (this.bright.uniforms.px!.value as THREE.Vector2).set(1 / this.target.width, 1 / this.target.height);
    this.pass(this.bright, this.a);
    for (const s of [1, 2.2]) {
      this.blur.uniforms.t!.value = this.a.texture;
      (this.blur.uniforms.dir!.value as THREE.Vector2).set(s / this.a.width, 0);
      this.pass(this.blur, this.b);
      this.blur.uniforms.t!.value = this.b.texture;
      (this.blur.uniforms.dir!.value as THREE.Vector2).set(0, s / this.a.height);
      this.pass(this.blur, this.a);
    }
    const f = this.final.uniforms;
    f.t!.value = this.target.texture; f.g!.value = this.a.texture; f.z!.value = this.target.depthTexture;
    (f.px!.value as THREE.Vector2).set(1 / this.target.width, 1 / this.target.height);
    f.near!.value = cam.near; f.far!.value = cam.far; f.uInk!.value = ink;
    this.pass(this.final, out);
  }
  dispose(): void {
    for (const t of [this.target, this.a, this.b]) t.dispose();
    this.target.depthTexture?.dispose();
    for (const m of [this.bright, this.blur, this.final]) m.dispose();
    this.tri.geometry.dispose();
  }
}
