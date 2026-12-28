import * as THREE from 'three';
import { hash } from './props';

export type BurstKind = 'dirt' | 'splash' | 'thump';
/** How long each lasts in seconds, how far it throws, and its two colours: the cloud and the pieces. */
const KIND: Record<BurstKind, { secs: number; wide: number; tall: number; cloud: [number, number, number]; bits: [number, number, number]; thick: number; /** Share of pieces, and how big they are. */ share: number; grain: number }> = {
  dirt: { secs: 3.4, wide: 4.6, tall: 3.6, cloud: [0.62, 0.38, 0.25], bits: [0.16, 0.085, 0.05], thick: 0.55, share: 0.6, grain: 0.62 },
  splash: { secs: 3.0, wide: 4.6, tall: 5.0, cloud: [0.80, 0.88, 0.88], bits: [0.86, 0.95, 0.96], thick: 0.26, share: 0.78, grain: 0.30 },
  thump: { secs: 1.6, wide: 2.6, tall: 0.9, cloud: [0.105, 0.090, 0.058], bits: [0.05, 0.045, 0.02], thick: 0.26, share: 0.5, grain: 0.5 },
};

/** Earth or water thrown up when something breaks through. A few are kept ready, so nothing is made while you walk. */
export class Bursts {
  readonly object = new THREE.Group();
  private readonly pool: { p: THREE.Points<THREE.BufferGeometry, THREE.ShaderMaterial>; left: number }[] = [];
  constructor(phone: boolean, count = 3) {
    const n = phone ? 110 : 260, a = new Float32Array(n * 4), g = new THREE.BufferGeometry();
    for (let i = 0; i < a.length; i++) a[i] = hash(i, 311);
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('aS', new THREE.BufferAttribute(a, 4));
    const mat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, uniforms: { uT: { value: 0 }, uSecs: { value: 1 }, uSize: { value: new THREE.Vector3() }, uKind: { value: new THREE.Vector2() }, uCloud: { value: new THREE.Color() }, uBits: { value: new THREE.Color() }, uPx: { value: 900 } },
      vertexShader: `attribute vec4 aS; uniform float uT, uSecs, uPx; uniform vec3 uSize; uniform vec2 uKind; varying float vA, vBit, vTurn;
        void main(){ float k = uT / uSecs, a = aS.x * 6.2832, bit = step(1. - uKind.x, fract(aS.w * 7.3)); vec3 way = vec3(cos(a), 0., sin(a)), p;
          // pieces fly up and fall back, the cloud rolls outward, slows down and thins
          float up = sqrt(19.6 * uSize.y * (.25 + .95 * aS.y)); vec3 b = way * (.3 + uSize.x * (.25 + .75 * aS.z) * uT * .55) + vec3(0., up * uT - 4.9 * uT * uT, 0.);
          float slow = 1. - exp(-uT * 2.4); vec3 c = way * uSize.x * slow * (.15 + .75 * aS.z) + vec3(uT * .35, uSize.y * slow * aS.y * aS.y * .75 + .25, 0.);
          p = mix(c, b, bit); vec4 v = viewMatrix * modelMatrix * vec4(p, 1.); vBit = bit; vTurn = a + uT * (aS.y - .5) * mix(.6, 9., bit);
          vA = uT <= 0. || k >= 1. ? 0. : mix(smoothstep(0., .10, k) * pow(1. - k, 1.6), step(-.3, p.y), bit) * smoothstep(.6, 2.2, -v.z);
          gl_PointSize = clamp(mix((.8 + 1.7 * aS.y) * (.45 + slow), (.04 + .20 * aS.w * aS.w * aS.w) * uKind.y, bit) * uSize.x * .32 * uPx / max(-v.z, .5), 1., 420.);
          gl_Position = vA <= 0. ? vec4(2., 2., 2., 1.) : projectionMatrix * v; }`,
      fragmentShader: `uniform vec3 uCloud, uBits, uSize; varying float vA, vBit, vTurn;
        float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); } float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
        void main(){ vec2 q = gl_PointCoord - .5; float s = sin(vTurn), c = cos(vTurn); q = mat2(c, -s, s, c) * q; float r = length(q);
          float cloud = smoothstep(.5, .05, r + (n(q * 7. + vTurn) - .5) * .42) * vA * uSize.z, bit = smoothstep(.5, .36, r * (1. + .35 * n(q * 5. + 3.)) + abs(q.x) * .25) * vA;
          vec3 col = mix(uCloud * (.72 + .5 * (.5 - gl_PointCoord.y)), uBits * (1.25 - gl_PointCoord.y * .9), vBit); float a = mix(cloud, bit, vBit); if (a < .004) discard; gl_FragColor = vec4(col, a); }`,
    });
    for (let i = 0; i < count; i++) { const p = new THREE.Points(g, i ? mat.clone() : mat); p.frustumCulled = false; p.renderOrder = 6; this.pool.push({ p, left: 0 }); this.object.add(p); }
  }
  fire(kind: BurstKind, x: number, y: number, z: number, size = 1): void {
    const b = this.pool.reduce((a, c) => (c.left < a.left ? c : a)), k = KIND[kind], u = b.p.material.uniforms;
    b.p.position.set(x, y, z); b.left = k.secs; u.uT!.value = 0; u.uSecs!.value = k.secs; (u.uSize!.value as THREE.Vector3).set(k.wide * size, k.tall * size, k.thick); (u.uKind!.value as THREE.Vector2).set(k.share, k.grain); (u.uCloud!.value as THREE.Color).setRGB(...k.cloud); (u.uBits!.value as THREE.Color).setRGB(...k.bits);
  }
  dispose(): void { this.pool[0]!.p.geometry.dispose(); for (const b of this.pool) b.p.material.dispose(); }
  /** `px` is how many pixels tall the picture is, divided by the view's spread. */
  update(dt: number, px: number): void { for (const b of this.pool) { b.left = Math.max(0, b.left - dt); const u = b.p.material.uniforms; u.uT!.value = b.left > 0 ? (u.uSecs!.value as number) - b.left : 0; u.uPx!.value = px; } }
}
