import * as THREE from 'three';
import { MOMENT_AT, ROCK } from './layout';
import type { Extra, Shared } from './scene';

/**
 * Moment 1: "Thors fly over the Mud Kingdom and the Hulks fire on them." Seen from the desert, far away.
 * As docs/04-characters.md asks, a Thor is lightning that only suggests a person. The shots are plain sparks.
 */
const COUNT = 6, SHOTS = 46, SEEN = 95;

export function makeThors(s: Shared): Extra & { /** Shown or hidden by the story; null leaves it to where the visitor stands. */ told: boolean | null } {
  const root = new THREE.Group(), [mx, mz] = MOMENT_AT.thors!, base = s.field.at(ROCK[0], ROCK[1]);
  const quad = new THREE.InstancedBufferGeometry().copy(new THREE.PlaneGeometry(1, 1) as unknown as THREE.InstancedBufferGeometry);
  quad.instanceCount = COUNT;
  quad.setAttribute('aSeed', new THREE.InstancedBufferAttribute(new Float32Array(Array.from({ length: COUNT }, (_, i) => i)), 1));
  const show = { value: 0 }, common = { uTime: s.u.uTime, uShow: show, uAt: { value: new THREE.Vector3(ROCK[0], base, ROCK[1]) } };
  // where each one is at a given time, shared by the figures and the shots aimed at them
  const FLY = /* glsl */ `uniform float uTime, uShow; uniform vec3 uAt;
    vec3 fly(float i, float t){ float a = i * 1.047 + t * .10 + sin(t * .21 + i) * .3, r = 62. + 16. * sin(i * 2.3); return uAt + vec3(cos(a) * r, 66. + 13. * sin(i * 1.7 + t * .23), sin(a) * r * .8); }`;
  const bolts = new THREE.Mesh(quad, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: common,
    vertexShader: `${FLY} attribute float aSeed; varying vec2 vU; varying float vS; void main(){ vU = uv; vS = aSeed; vec3 c = fly(aSeed, uTime); vec4 v = viewMatrix * vec4(c, 1.); v.xy += position.xy * vec2(26., 62.) + vec2(0., 20.); gl_Position = projectionMatrix * v; }`,
    fragmentShader: `uniform float uTime, uShow; varying vec2 vU; varying float vS;
      float h(float p){ return fract(sin(p * 127.1) * 43758.5453); } float n(float x){ float i = floor(x), f = fract(x); return mix(h(i), h(i + 1.), f * f * (3. - 2. * f)); }
      float bolt(vec2 p, float k){ float x = (n(p.y * 5. + k) - .5) * .34 + (n(p.y * 17. + k * 3.) - .5) * .13 + (n(p.y * 48. + k * 5.) - .5) * .045; return abs(p.x - x * smoothstep(0., .25, p.y)); }
      void main(){
        float k = floor(uTime * 9. + vS * 3.7) + vS * 31., beat = .55 + .45 * h(k); vec2 p = vec2(vU.x - .5, vU.y - .18);
        // the column rises from the figure into the cloud
        float up = smoothstep(.0, .03, p.y) * smoothstep(.82, .35, p.y), d = bolt(p, k), e = bolt(p * vec2(1., 1.1) + vec2(0., .07), k + 9.);
        float light = up * (.0042 / (d + .0022) + .0016 / (e + .003)) * beat;
        // head, chest, arms and legs, no more than a hint
        vec2 q = p * vec2(26., 62.) / 5.2; float man = length((q - vec2(0., .62)) * vec2(1.2, 1.)) - .17; man = min(man, length((q - vec2(0., .12)) * vec2(1.15, .72)) - .27);
        man = min(man, abs(abs(q.x) - .16 - .05 * q.y) + smoothstep(-.25, -.2, q.y) * 2. + smoothstep(-.95, -1., -q.y - 0.) * 0. + max(0., -1. - q.y) * 3. - .07); vec2 a = q - vec2(sign(q.x) * .28, .28); man = min(man, abs(a.y - abs(a.x) * .7) + max(0., abs(a.x) - .5) * 3. - .06);
        light += (smoothstep(.05, -.03, man) * 1.5 + .035 / (max(man, 0.) + .06)) * (.75 + .25 * beat);
        light = max(0., light - .045) * smoothstep(.5, .12, abs(vU.x - .5)) * smoothstep(0., .10, vU.y) * smoothstep(1., .80, vU.y);
        gl_FragColor = vec4(vec3(.62, .80, 1.) * light * 3.2 * uShow, 1.); }`,
  }));
  const from = new Float32Array(SHOTS * 3), seed = new Float32Array(SHOTS);
  for (let i = 0; i < SHOTS; i++) { const a = i * 2.39996, r = 24 + 40 * ((i * 0.618) % 1), x = ROCK[0] + Math.cos(a) * r, z = ROCK[1] + Math.sin(a) * r; from.set([x, Math.max(s.field.at(x, z), base * 0.7) + 2, z], i * 3); seed[i] = i; }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(from, 3)); g.setAttribute('aSeed', new THREE.BufferAttribute(seed, 1));
  const shots = new THREE.Points(g, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: common,
    vertexShader: `${FLY} attribute float aSeed; varying float vA; void main(){ float p = fract(aSeed * .377), t = uTime * .55 + p * 7., k = fract(t), i = mod(floor(t) + aSeed, ${COUNT}.); vec3 to = fly(i, uTime) + vec3(sin(aSeed * 5. + floor(t)) * 14., cos(aSeed * 3.) * 10., cos(aSeed * 7.) * 14.); vec3 w = mix(position, to, k * 1.15); w.y -= 14. * k * k; vA = smoothstep(0., .05, k) * smoothstep(1., .75, k); vec4 v = viewMatrix * vec4(w, 1.); gl_Position = projectionMatrix * v; gl_PointSize = clamp(1500. / -v.z, 2., 9.); }`,
    fragmentShader: 'uniform float uShow; varying float vA; void main(){ float d = length(gl_PointCoord - .5); gl_FragColor = vec4(mix(vec3(1.7, .42, .06), vec3(3.4, 1.9, .7), smoothstep(.25, .05, d)), smoothstep(.5, .2, d) * vA * uShow); }',
  }));
  for (const o of [bolts, shots]) { o.frustumCulled = false; root.add(o); }
  root.visible = false;
  return {
    object: root, told: null,
    update(dt, focus) {
      const near = this.told ?? Math.hypot(focus.x - mx, focus.z - mz) < SEEN;
      show.value = this.told === null ? THREE.MathUtils.damp(show.value, near ? 1 : 0, 1.6, dt) : near ? 1 : 0;
      root.visible = show.value > 0.02 || near;
    },
  };
}
