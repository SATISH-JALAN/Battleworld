import * as THREE from 'three';
import { hash, loadModel, solidMaterial } from './props';
import type { XZ } from './layout';
import type { Extra, Shared } from './scene';
import { worldMaterial } from './world';

/** Things that exist only while the story is told. The arena stands far outside the walk, on level sand behind the hills. */
export const ARENA: XZ = [-448, 218];
/** Ring radius of the arena floor, as in scripts/blender/models.py. */
const RING = 17;

export interface Sets extends Extra { /** Shows the arena, or puts it away. */ arena(on: boolean): void; /** A column of Strange's light standing here, 0 to 1 strong. */ beam(at: XZ | null, strength?: number): void }

/** People on the seats: plain hooded shapes in the shade. */
function crowd(s: Shared, y: number): THREE.InstancedMesh {
  const shape = [[0.26, 0], [0.25, 0.5], [0.27, 0.86], [0.24, 1.02], [0.08, 1.10], [0.075, 1.14], [0.115, 1.22], [0.105, 1.34], [0, 1.42]].map(([x, h]) => new THREE.Vector2(x, h)), g = new THREE.LatheGeometry(shape, 7), phone = s.q.tier === 'phone';
  g.scale(1, 1, 0.72); g.deleteAttribute('uv');
  const cloth = worldMaterial({ color: '#ffffff', roughness: 0.95 }, s.u, { key: 'crowd', vertexHead: 'uniform float uSway;', vertex: 'float who = fract(instanceMatrix[3].x * 3.71 + instanceMatrix[3].z * 1.37); transformed.y += .07 * position.y * max(0., sin(uSway * (2.6 + 1.8 * who) + who * 40.)); transformed.x += .05 * position.y * sin(uSway * 1.3 + who * 60.);', fragment: 'diffuseColor.rgb = vColor.rgb; wAo = .55 + .45 * smoothstep(3., 8., vW.y);', uniforms: { uSway: s.u.uTime } });
  const n = phone ? 260 : 620, m = new THREE.InstancedMesh(g, cloth, n), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), c = new THREE.Color(), shades = ['#2b2320', '#3a2d24', '#23262b', '#4a3a2c', '#33291f', '#1d1f22', '#50392c'];
  for (let i = 0; i < n; i++) {
    const row = Math.floor(hash(i, 1, 90) * 6), a = hash(i, 2, 90) * 6.283, r = RING + 1.95 + row * 1.15, k = 0.92 + hash(i, 3, 90) * 0.28;
    m.setMatrixAt(i, M.compose(new THREE.Vector3(ARENA[0] + Math.cos(a) * r, y + 3.86 + row * 0.62, ARENA[1] + Math.sin(a) * r), Q.setFromAxisAngle(up, -a - Math.PI / 2), new THREE.Vector3(k, k * (0.9 + 0.25 * hash(i, 4, 90)), k))); m.setColorAt(i, c.set(shades[Math.floor(hash(i, 5, 90) * shades.length)]!).multiplyScalar(0.22 + 0.3 * hash(i, 6, 90)));
  }
  m.frustumCulled = false; m.receiveShadow = true;
  return m;
}
/** Light standing in the desert, with sparks rising in it. Our own idea of "by magic". */
function light(s: Shared): { object: THREE.Object3D; k: { value: number } } {
  const k = { value: 0 }, u = { uTime: s.u.uTime, uK: k }, root = new THREE.Group();
  const column = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 1, 48, 1, true).translate(0, 0.5, 0), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: u,
    vertexShader: 'varying vec2 vU; varying float vF; void main(){ vU = uv; vec4 v = modelViewMatrix * vec4(position, 1.); vec3 n = normalize(normalMatrix * normal); vF = abs(dot(n, normalize(v.xyz))); gl_Position = projectionMatrix * v; }',
    fragmentShader: `uniform float uTime, uK; varying vec2 vU; varying float vF; float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); } float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); float w = 24.; return mix(mix(h(vec2(mod(i.x, w), i.y)), h(vec2(mod(i.x + 1., w), i.y)), f.x), mix(h(vec2(mod(i.x, w), i.y + 1.)), h(vec2(mod(i.x + 1., w), i.y + 1.)), f.x), f.y); }
      void main(){ float a = n(vec2(vU.x * 24., vU.y * 5. - uTime * .9)) * .6 + n(vec2(vU.x * 24. + 7., vU.y * 14. - uTime * 2.1)) * .4; float l = pow(a, 2.4) * 2.6 + .16; l *= pow(clamp(1. - vU.y, 0., 1.), 1.7) * pow(clamp(vF, 0., 1.), 2.4) * .62; l = max(l, 0.); gl_FragColor = vec4(vec3(1.9, 1.15, .42) * l * uK, 1.); }`,
  }));
  column.scale.set(3.4, 24, 3.4); column.renderOrder = 4;
  const N = 220, a = new Float32Array(N * 3); for (let i = 0; i < a.length; i++) a[i] = hash(i, 5, 71);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(a, 3));
  const sparks = new THREE.Points(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: u,
    vertexShader: 'uniform float uTime, uK; varying float vA; void main(){ float t = fract(position.y + uTime * (.10 + .16 * position.z)), r = 3.1 * sqrt(position.x), an = position.z * 6.283 + uTime * (.5 + position.x) + t * 2.; vec3 p = vec3(cos(an) * r, t * 9., sin(an) * r); vA = sin(t * 3.1416) * uK; vec4 v = modelViewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * v; gl_PointSize = clamp((24. + 40. * position.x * position.z) / -v.z, 1.5, 9.); }',
    fragmentShader: 'varying float vA; void main(){ float d = length(gl_PointCoord - .5); gl_FragColor = vec4(vec3(3.4, 2.1, .8) * smoothstep(.5, .05, d) * vA, 1.); }' }));
  sparks.renderOrder = 5;
  const floor = new THREE.Mesh(new THREE.CircleGeometry(7, 40).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: u, vertexShader: 'varying vec2 p; void main(){ p = position.xz / 7.; vec4 v = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * v; vec4 n = projectionMatrix * vec4(v.xyz * (1. - .5 / max(length(v.xyz), 1.)), 1.); gl_Position.z = n.z / n.w * gl_Position.w; }', fragmentShader: 'uniform float uK; varying vec2 p; void main(){ gl_FragColor = vec4(vec3(1.5, .85, .30) * pow(max(0., 1. - length(p)), 2.2) * uK * .9, 1.); }' }));
  floor.position.y = 0.1;
  root.add(column, sparks, floor); root.traverse((o) => { o.frustumCulled = false; });
  return { object: root, k };
}

export async function loadSets(s: Shared, track: <T>(p: Promise<T>) => Promise<T>): Promise<Sets> {
  const root = new THREE.Group(), ring = new THREE.Group(), m = await track(loadModel(`${s.base}assets/models/arena.glb`)), y = s.field.at(...ARENA);
  const stone = solidMaterial(s, 'rock', 2.4, { tint: '#8d8a86', dust: 0.5 }), wood = solidMaterial(s, 'timber', 0.9, { tint: '#c9ab8a', dust: 0.2 });
  for (const [name, mat] of [['arena_stone', stone], ['arena_timber', wood]] as const) { const o = new THREE.Mesh(m.get(name)!, mat); o.position.set(ARENA[0], y - 0.05, ARENA[1]); o.castShadow = o.receiveShadow = true; ring.add(o); }
  ring.add(crowd(s, y - 0.05));
  const l = light(s); root.add(ring, l.object);
  let warm = 0, arena = false, beam = false;
  return {
    object: root,
    arena(on) { arena = on; }, beam(at, strength = 1) { beam = !!at; if (at) { l.object.position.set(at[0], s.field.at(...at), at[1]); l.k.value = strength; } },
    // drawn once at the start, out of sight, so nothing has to load when the story begins
    update() { const first = ++warm < 3; ring.visible = arena || first; l.object.visible = beam || first; if (first) l.k.value = 0; },
  };
}
