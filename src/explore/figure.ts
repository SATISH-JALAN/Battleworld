import * as THREE from 'three';
import { loadScene } from '../domains/greenland/props';

type Bones = Record<string, THREE.Object3D>;
const UP = new THREE.Vector3(0, 1, 0), v = new THREE.Vector3(), turned = new THREE.Quaternion();

/** The visitor: a small plain figure made of light, so nobody mistakes them for part of the comic. */
export class Figure {
  readonly object = new THREE.Group();
  private readonly rest = new Map<THREE.Object3D, THREE.Quaternion>();
  private phase = 0; private gait = 0; private air = 0; private t = 0;
  private readonly glow = { value: 1 };
  private readonly patch: THREE.Mesh;
  private constructor(private readonly b: Bones, root: THREE.Object3D) {
    this.object.add(root);
    const m = new THREE.ShaderMaterial({
      transparent: true, uniforms: { uGlow: this.glow, uT: { value: 0 } },
      vertexShader: `#include <common>
        #include <skinning_pars_vertex>
        varying vec3 vN, vV; varying float vY;
        void main(){
          #include <beginnormal_vertex>
          #include <skinbase_vertex>
          #include <skinnormal_vertex>
          #include <begin_vertex>
          #include <skinning_vertex>
          vec4 v = modelViewMatrix * vec4(transformed, 1.); vN = normalize(normalMatrix * objectNormal); vV = -v.xyz; vY = position.y; gl_Position = projectionMatrix * v; }`,
      fragmentShader: `varying vec3 vN, vV; varying float vY; uniform float uGlow, uT;
        void main(){ vec3 n = normalize(vN); float f = 1. - abs(dot(n, normalize(vV))), rim = pow(f, 2.2), top = .5 + .5 * n.y;
          float thread = pow(.5 + .5 * sin(vY * 46. - uT * 3.1 + sin(vY * 9. + uT) * 1.4), 6.);
          vec3 c = mix(vec3(.30, .40, .44), vec3(.78, .84, .82), top) + vec3(2.1, 2.0, 1.75) * rim + vec3(.75, .80, .70) * thread * (.25 + .5 * f);
          gl_FragColor = vec4(c * uGlow, clamp(.34 + .16 * top + .7 * rim + .12 * thread, 0., 1.)); }`,
    });
    root.traverse((o) => { const s = o as THREE.SkinnedMesh; if (s.isSkinnedMesh) { s.material = m; s.castShadow = true; s.frustumCulled = false; s.renderOrder = 1; } });
    this.object.userData.material = m;
    for (const k of Object.values(b)) this.rest.set(k, k.quaternion.clone());
    // a hint of light on the ground around the feet
    const g = new THREE.Mesh(new THREE.CircleGeometry(0.9, 32).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexShader: `varying vec2 p; void main(){ p = position.xz; vec4 v = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * v;
      // judged as if 40 cm nearer, so bumps in the ground don't cut pieces out of it
      vec4 n = projectionMatrix * vec4(v.xyz * (1. - .4 / max(length(v.xyz), 1.)), 1.); gl_Position.z = n.z / n.w * gl_Position.w; }`, fragmentShader: 'varying vec2 p; void main(){ float r = length(p) / .9; gl_FragColor = vec4(vec3(.9, .85, .7) * pow(max(0., 1. - r), 2.) * .35, 1.); }' }));
    g.position.y = 0.05; g.renderOrder = 1;
    this.object.add(g); this.patch = g;
  }
  /** Lays the light round the feet flat on sloping ground. `up` is the ground's direction in the world. */
  lean(up: THREE.Vector3): void {
    const q = this.object.quaternion; v.copy(up).applyQuaternion(turned.copy(q).invert());
    this.patch.quaternion.setFromUnitVectors(UP, v);
  }
  static async load(url: string): Promise<Figure> {
    const g = await loadScene(url), b: Bones = {};
    g.scene.traverse((o) => { if ((o as THREE.Bone).isBone) b[o.name] = o; });
    return new Figure(b, g.scene);
  }
  /** Turns a bone about an axis given in the figure's own space, whatever way the bone points. */
  private turn(name: string, x: number, y = 0, z = 0): void {
    const o = this.b[name];
    if (!o) return;
    const q = this.rest.get(o)!, parent = new THREE.Quaternion();
    for (let p = o.parent; p && this.rest.has(p); p = p.parent) parent.premultiply(this.rest.get(p)!);
    const r = new THREE.Quaternion().setFromEuler(new THREE.Euler(x, y, z, 'YXZ'));
    // world turn, expressed in the parent's resting frame
    o.quaternion.copy(parent.clone().invert().multiply(r).multiply(parent).multiply(q));
  }
  update(dt: number, speed: number, grounded: boolean, lean: number): void {
    this.t += dt;
    (this.object.userData.material as THREE.ShaderMaterial).uniforms.uT!.value = this.t;
    const run = THREE.MathUtils.smoothstep(speed, 3.2, 6.4), go = Math.min(1, speed / 1.4), k = 1 - Math.exp(-dt * 10);
    this.gait += (go - this.gait) * k; this.air += ((grounded ? 0 : 1) - this.air) * k;
    this.phase += (dt * speed * Math.PI) / THREE.MathUtils.lerp(0.78, 1.38, run);
    const p = this.phase, s = Math.sin(p), a = this.gait * (1 - this.air), stride = THREE.MathUtils.lerp(0.46, 0.80, run) * a, breath = Math.sin(this.t * 1.7) * 0.014;
    const leg = (side: 'L' | 'R', o: number): void => {
      const q = p + o, w = Math.sin(q), lift = Math.max(0, Math.cos(q));
      const knee = (0.10 + THREE.MathUtils.lerp(0.75, 1.55, run) * lift ** 1.4) * a + this.air * (side === 'L' ? 1.0 : 0.45);
      this.turn(`thigh${side}`, w * stride * 1.0 + 0.12 * a * (1 + run) + this.air * (side === 'L' ? 0.75 : 0.1));
      this.turn(`shin${side}`, -knee);
      this.turn(`foot${side}`, (w * 0.28 + lift * -0.2) * a - this.air * 0.35);
      this.turn(`arm${side}`, -w * stride * 0.85 - this.air * 0.5, 0, (side === 'L' ? 1 : -1) * (this.air * 0.55 - 0.27 * (1 - this.air)));
      this.turn(`fore${side}`, (0.22 + 1.25 * run) * a + 0.10 + Math.max(0, -w) * 0.3 * a);
    };
    leg('L', 0); leg('R', Math.PI);
    this.turn('hips', 0, s * 0.10 * a, 0); this.turn('spine', -(0.03 + 0.15 * run) * a + breath, -s * 0.08 * a, -lean * 0.08);
    this.turn('chest', -(0.02 + 0.06 * run) * a, -s * 0.12 * a, 0); this.turn('head', (0.04 + 0.12 * run) * a - breath, s * 0.10 * a, 0);
    const h = this.b.hips;
    if (h) { const y0 = (h.userData.y ??= h.position.y) as number; h.position.y = y0 + (Math.abs(Math.cos(p)) * 0.05 * (1 + run) - 0.035) * a; }
  }
}
