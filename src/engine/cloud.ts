import * as THREE from 'three';

/** The cloud we fall through. It covers the whole screen while one world is swapped for the other. */
export class CloudVeil {
  readonly scene = new THREE.Scene();
  readonly camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private readonly m: THREE.ShaderMaterial;
  constructor() {
    this.m = new THREE.ShaderMaterial({
      transparent: true, depthTest: false, depthWrite: false,
      uniforms: { cover: { value: 0 }, time: { value: 0 }, speed: { value: 0 }, aspect: { value: 1 }, warm: { value: 0 } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = position.xy; gl_Position = vec4(position.xy, 0., 1.); }',
      fragmentShader: `varying vec2 vUv; uniform float cover, time, speed, aspect, warm;
      float h(vec3 p){ p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
      float n(vec3 p){ vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(h(i), h(i + vec3(1,0,0)), f.x), mix(h(i + vec3(0,1,0)), h(i + vec3(1,1,0)), f.x), f.y), mix(mix(h(i + vec3(0,0,1)), h(i + vec3(1,0,1)), f.x), mix(h(i + vec3(0,1,1)), h(i + vec3(1,1,1)), f.x), f.y), f.z); }
      float fb(vec3 p){ return n(p) * .5 + n(p * 2.1 + 5.) * .27 + n(p * 4.3 + 9.) * .15 + n(p * 8.7) * .08; }
      void main(){
        if (cover < .002) discard;
        vec2 p = vUv * vec2(aspect, 1.); float r = length(p);
        // layers rush outward from the middle, as if falling straight through them
        float d = 0., lit = 0.;
        for (int i = 0; i < 4; i++){
          float z = fract(float(i) * .25 + time * speed * .32), s = mix(3.4, .28, z), w = smoothstep(0., .25, z) * smoothstep(1., .75, z);
          vec3 q = vec3(p * s + float(i) * 7.3, time * .05 + float(i) * 3.);
          float a = fb(q); d += a * w; lit += (a - fb(q + vec3(-.16, .20, 0.))) * w;
        }
        d /= 2.; float a = smoothstep(1.02 - cover * 1.12, 1.30 - cover * 1.28, d + .12 * cover);
        vec3 c = mix(vec3(.60, .70, .78), vec3(.97, .98, .99), clamp(.62 + lit * 1.3 + (1. - r) * .10, 0., 1.));
        c = mix(c, c * vec3(1.05, .95, .84), warm);
        gl_FragColor = vec4(c, clamp(a, 0., 1.));
      }`,
    });
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
    const q = new THREE.Mesh(g, this.m);
    q.frustumCulled = false;
    this.scene.add(q);
  }
  set(cover: number, speed: number, warm: number, aspect: number): void {
    const u = this.m.uniforms;
    u.cover!.value = cover; u.speed!.value = speed; u.warm!.value = warm; u.aspect!.value = aspect;
  }
  get visible(): boolean { return this.m.uniforms.cover!.value > 0.002; }
  update(dt: number): void { this.m.uniforms.time!.value += dt; }
}
