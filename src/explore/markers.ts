import * as THREE from 'three';
import { DISCOVER } from '../config';
import { alongPath, nextSpot, pointAlong, visibleSpots, type Spot } from './discover';
import type { World } from '../domains';

const N = 84;
/** Lights that show where something can be read, and motes that lead along the road. */
export class Markers {
  readonly object = new THREE.Group();
  private readonly orbs = new Map<Spot, THREE.Mesh<THREE.PlaneGeometry, THREE.ShaderMaterial>>();
  private readonly beam: THREE.Mesh<THREE.PlaneGeometry, THREE.ShaderMaterial>;
  private readonly motes: THREE.Points<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private readonly pos = new Float32Array(N * 4);
  private t = 0;
  private readonly shown = new Map<Spot, number>();
  constructor(private readonly w: World) {
    const accent = new THREE.Color(w.accent), quad = new THREE.PlaneGeometry(1, 1);
    const board = 'varying vec2 p; uniform float uSize; void main(){ p = uv - .5; vec4 v = modelViewMatrix * vec4(0., 0., 0., 1.); v.xy += position.xy * uSize; gl_Position = projectionMatrix * v; }';
    for (const s of w.spots) {
      const m = new THREE.Mesh(quad, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uSize: { value: 1.7 }, uA: { value: 0 }, uC: { value: accent.clone() }, uT: { value: 0 } }, vertexShader: board,
        fragmentShader: 'varying vec2 p; uniform float uA, uT; uniform vec3 uC; void main(){ float r = length(p) * 2., a = atan(p.y, p.x); float core = smoothstep(.17, .10, r) * 2.2, ring = smoothstep(.035, .0, abs(r - .34 - .02 * sin(uT * 2.))) * step(.35, fract(a * .955 + uT * .12)) * .9, glow = pow(max(0., 1. - r), 2.6) * .7; gl_FragColor = vec4((uC * (ring + glow) + vec3(1., 1., .92) * core) * uA * 1.9, 1.); }' }));
      m.position.set(s.x, w.ground.at(s.x, s.z) + 1.55, s.z); m.visible = false; m.renderOrder = 6;
      this.orbs.set(s, m); this.object.add(m);
    }
    this.beam = new THREE.Mesh(quad, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uA: { value: 0 }, uC: { value: accent.clone() }, uT: { value: 0 } },
      vertexShader: 'varying vec2 p; void main(){ p = vec2(uv.x - .5, uv.y); vec3 c = (modelMatrix * vec4(0., 0., 0., 1.)).xyz; vec3 d = cameraPosition - c; float far = length(d); d.y = 0.; d = normalize(d); float w = 1.1 + far * .010; vec3 q = c + vec3(d.z, 0., -d.x) * position.x * w + vec3(0., (position.y + .5) * 46., 0.); gl_Position = projectionMatrix * viewMatrix * vec4(q, 1.); }',
      fragmentShader: 'varying vec2 p; uniform float uA, uT; uniform vec3 uC; void main(){ float a = pow(max(0., 1. - abs(p.x) * 2.), 3.) * pow(max(0., 1. - p.y), 1.6) * (.8 + .2 * sin(p.y * 40. - uT * 3.)); gl_FragColor = vec4(uC * a * uA * .8, 1.); }' }));
    this.beam.frustumCulled = false; this.beam.renderOrder = 6; this.object.add(this.beam);
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(this.pos, 4));
    this.motes = new THREE.Points(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uC: { value: accent.clone() }, uPx: { value: 1 } },
      vertexShader: 'varying float vA; uniform float uPx; void main(){ vec4 v = viewMatrix * vec4(position.xyz, 1.); vA = 1.; gl_PointSize = clamp(70. * uPx / -v.z, 2., 16. * uPx); gl_Position = projectionMatrix * v; }',
      fragmentShader: 'uniform vec3 uC; void main(){ float r = length(gl_PointCoord - .5) * 2.; gl_FragColor = vec4(mix(uC, vec3(1., 1., .9), smoothstep(.5, .0, r)) * pow(max(0., 1. - r), 2.) * 1.5, 1.); }' }));
    this.motes.frustumCulled = false; this.motes.renderOrder = 6; this.object.add(this.motes);
  }
  update(dt: number, x: number, z: number, read: readonly string[], story: boolean, calm: boolean): void {
    if (!calm) this.t += dt;
    const near = visibleSpots(this.w.spots, read, x, z, story), next = story ? nextSpot(this.w.spots, read) : null;
    for (const [s, m] of this.orbs) {
      const a = THREE.MathUtils.damp(this.shown.get(s) ?? 0, near.includes(s) ? (read.includes(s.moment.id) ? 0.35 : 1) : 0, 5, dt);
      this.shown.set(s, a); m.visible = a > 0.01;
      m.material.uniforms.uA!.value = a; m.material.uniforms.uT!.value = this.t;
      m.position.y = this.w.ground.at(s.x, s.z) + 1.55 + Math.sin(this.t * 1.4 + s.x) * 0.06;
    }
    const b = this.beam.material.uniforms;
    b.uT!.value = this.t;
    if (next) { this.beam.position.set(next.x, this.w.ground.at(next.x, next.z), next.z); b.uA!.value = THREE.MathUtils.smoothstep(Math.hypot(next.x - x, next.z - z), 8, 30); }
    this.beam.visible = !!next;
    this.motes.visible = !!next;
    if (!next) return;
    const T = this.w.trail, s0 = alongPath(T, x, z), s1 = alongPath(T, next.x, next.z), way = Math.sign(s1 - s0) || 1, len = Math.min(DISCOVER.trailAhead, Math.abs(s1 - s0)), n = Math.min(N, Math.floor(len / 0.85));
    for (let i = 0; i < n; i++) {
      const d = 2.5 + ((i * 0.85 + this.t * 1.1) % Math.max(1, len - 2.5)), [px, pz] = pointAlong(T, s0 + way * d), w = Math.sin(d * 0.7 + i) * 0.28;
      this.pos[i * 4] = px + w; this.pos[i * 4 + 1] = Math.max(0, this.w.ground.at(px, pz)) + 0.28 + 0.16 * Math.sin(this.t * 1.8 + i * 2.1); this.pos[i * 4 + 2] = pz - w;
    }
    this.motes.geometry.setDrawRange(0, n); this.motes.geometry.attributes.position!.needsUpdate = true;
  }
}
