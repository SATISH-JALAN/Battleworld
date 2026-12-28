import * as THREE from 'three';
import { directionOf, idAt } from '../planet/sphere';

/**
 * The world as loose pieces, one for each domain, cut along the planet's own borders. `uK` is 0 far apart and 1 joined.
 * Doom's light burns on the broken sides, as it does in the planet's cracks.
 */
export function makeShards(ids: Uint8Array, colour: THREE.Texture, wide: number): THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial> {
  const nx = wide, ny = wide / 2, IN = 0.80, id = new Int16Array(nx * ny), dir = (i: number, j: number): THREE.Vector3 => directionOf(90 - (180 * j) / ny, (360 * i) / nx - 180);
  const mid = new Map<number, THREE.Vector3>();
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const d = dir(i + 0.5, j + 0.5), n = idAt(ids, d) ?? 0; id[j * nx + i] = n;
    if (n) { if (!mid.has(n)) mid.set(n, new THREE.Vector3()); mid.get(n)!.addScaledVector(d, Math.cos(Math.PI * (0.5 - (j + 0.5) / ny))); }
  }
  for (const m of mid.values()) m.normalize();
  const pos: number[] = [], uv: number[] = [], own: number[] = [], kind: number[] = [], nor: number[] = [];
  const put = (n: number, side: number, normal: THREE.Vector3 | null, ...p: [THREE.Vector3, number, number, number][]): void => { const c = mid.get(n)!, r = ((n * 0.61803) % 1); for (const [d, k, u, v] of p) { pos.push(d.x * k, d.y * k, d.z * k); uv.push(u, v); own.push(c.x, c.y, c.z, r); kind.push(side); const q = normal ?? d; nor.push(q.x, q.y, q.z); } };
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const n = id[j * nx + i]!; if (!n) continue;
    const a = dir(i, j), b = dir(i + 1, j), c = dir(i + 1, j + 1), d = dir(i, j + 1), U = i / nx, V = 1 - j / ny, u1 = (i + 1) / nx, v1 = 1 - (j + 1) / ny;
    put(n, 0, null, [d, 1, U, v1], [c, 1, u1, v1], [b, 1, u1, V], [d, 1, U, v1], [b, 1, u1, V], [a, 1, U, V]);
    put(n, 1, mid.get(n)!.clone().negate(), [d, IN, U, v1], [b, IN, u1, V], [c, IN, u1, v1], [d, IN, U, v1], [a, IN, U, V], [b, IN, u1, V]);
    // walls where the neighbour belongs to another piece
    const wall = (p: THREE.Vector3, q: THREE.Vector3): void => { const w = q.clone().sub(p).cross(p).normalize().negate(); put(n, 1, w, [p, 1, U, V], [q, 1, U, V], [q, IN, U, V], [p, 1, U, V], [q, IN, U, V], [p, IN, U, V]); };
    if (id[j * nx + ((i + 1) % nx)] !== n) wall(c, b); if (id[j * nx + ((i - 1 + nx) % nx)] !== n) wall(a, d);
    if (j > 0 && id[(j - 1) * nx + i] !== n) wall(b, a); if (j < ny - 1 && id[(j + 1) * nx + i] !== n) wall(d, c);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('aOwn', new THREE.Float32BufferAttribute(own, 4)); g.setAttribute('aSide', new THREE.Float32BufferAttribute(kind, 1));
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({
    side: THREE.DoubleSide, uniforms: { tC: { value: colour }, uK: { value: 0 }, uTime: { value: 0 }, uSun: { value: new THREE.Vector3(-0.6, 0.45, 0.65).normalize() } },
    vertexShader: `attribute vec4 aOwn; attribute float aSide; uniform float uK, uTime; varying vec2 vU; varying vec3 vN, vP; varying float vS, vGo;
      vec3 turn(vec3 p, vec3 a, float t){ float c = cos(t), s = sin(t); return p * c + cross(a, p) * s + a * dot(a, p) * (1. - c); }
      void main(){ vU = uv; vS = aSide; vP = position; float r = aOwn.w, e = clamp((uK * 1.5 - r * .38), 0., 1.), go = 1. - e * e * (3. - 2. * e); vGo = go;
        vec3 c = aOwn.xyz, axis = normalize(cross(c, vec3(.3, 1., r)) + .3), far = c * (1.1 + 2.4 * fract(r * 7.3)) + cross(axis, c) * (1.6 * fract(r * 3.7) - .8);
        float t = go * (1.6 + 2.4 * fract(r * 5.1)) + go * uTime * (.12 + .2 * r); vec3 p = turn(position - c * .92, axis, t) + c * .92 + far * go * go; vN = normalize(normalMatrix * turn(normal, axis, t));
        gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.); }`,
    fragmentShader: `uniform sampler2D tC; uniform vec3 uSun; uniform float uTime; varying vec2 vU; varying vec3 vN, vP; varying float vS, vGo;
      float h(vec3 p){ return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453); } float n(vec3 p){ vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(h(i), h(i + vec3(1,0,0)), f.x), mix(h(i + vec3(0,1,0)), h(i + vec3(1,1,0)), f.x), f.y), mix(mix(h(i + vec3(0,0,1)), h(i + vec3(1,0,1)), f.x), mix(h(i + vec3(0,1,1)), h(i + vec3(1,1,1)), f.x), f.y), f.z); }
      void main(){ vec3 N = normalize(vN); 
        float way = dot(N, normalize(mat3(viewMatrix) * uSun)), l = vS < .01 ? max(0., way) : abs(way) * .7, deep = clamp((1. - length(vP)) / .2, 0., 1.), g = n(vP * 14.) * .6 + n(vP * 52.) * .4; vec3 c = pow(texture2D(tC, vU).rgb, vec3(1.1)) * 1.3, rock = mix(vec3(.20, .135, .10), vec3(.09, .06, .05), smoothstep(.35, .75, n(vec3(vP * vec3(6., 40., 6.))))) * (.6 + .8 * g);
        c = mix(c, rock, step(.01, vS)); vec3 col = c * (l * vec3(1.9, 1.75, 1.6) + vec3(.030, .055, .05)); float vein = pow(1. - abs(n(vP * 11. + uTime * .15) * 2. - 1.), 6.);
        col += vec3(.10, 1.3, .42) * step(.01, vS) * (pow(deep, 5.) * .05 + pow(vein, 2.2) * .9 * smoothstep(.1, .7, deep)) * (.10 + .55 * smoothstep(0., .4, vGo)); col += vec3(.05, .5, .2) * step(.01, vS) * .03;
        gl_FragColor = vec4(col / (1. + col * .28), 1.);
        #include <colorspace_fragment>
      }` }));
  m.frustumCulled = false;
  // the sea between the domains wells up as the pieces meet
  const sea = new THREE.Mesh(new THREE.SphereGeometry(0.985, 96, 64), new THREE.ShaderMaterial({ transparent: true, uniforms: m.material.uniforms,
    vertexShader: 'varying vec2 vU; varying vec3 vN; void main(){ vU = uv; vN = normalize(normalMatrix * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `uniform sampler2D tC; uniform vec3 uSun; uniform float uK; varying vec2 vU; varying vec3 vN; void main(){ float l = max(0., dot(normalize(vN), normalize(mat3(viewMatrix) * uSun))), a = smoothstep(.90, 1., uK); vec3 c = texture2D(tC, vU).rgb * (l * 1.6 + .04) + vec3(.05, .8, .3) * (1. - a) * .5; gl_FragColor = vec4(c, a);
      #include <colorspace_fragment>
    }` }));
  sea.renderOrder = 1; m.add(sea);
  return m;
}
