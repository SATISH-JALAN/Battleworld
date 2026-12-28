import * as THREE from 'three';
import { COMMON, type WorldUniforms } from './world';
import type { HeightField } from './terrain';

/** A repeating ripple picture, made once from sine waves that fit the tile exactly. */
function ripples(size = 256): THREE.DataTexture {
  const w: [number, number, number, number][] = [];
  let s = 7;
  const r = (): number => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 46; i++) {
    const k = 2 + Math.floor(r() ** 1.7 * 26), a = r() * Math.PI * 2;
    w.push([Math.round(Math.cos(a) * k), Math.round(Math.sin(a) * k), r() * 6.28, 1 / (1 + k * 0.55)]);
  }
  const d = new Uint8Array(size * size * 4), T = Math.PI * 2;
  // every wave fits the tile, so each only ever needs `size` different heights
  const sum = new Float32Array(size * size * 3), c = new Float32Array(size), v = new Float32Array(size);
  for (const [a, b, p, m] of w) {
    for (let k = 0; k < size; k++) { const t = (k / size) * T + p; c[k] = Math.cos(t) * m; v[k] = Math.sin(t) * m; }
    for (let j = 0, o = 0; j < size; j++) for (let i = 0; i < size; i++, o += 3) {
      const k = (((a * i + b * j) % size) + size) % size;
      sum[o]! += c[k]! * a; sum[o + 1]! += c[k]! * b; sum[o + 2]! += v[k]!;
    }
  }
  for (let i = 0; i < size * size; i++) { d[i * 4] = 128 + sum[i * 3]! * 4.2; d[i * 4 + 1] = 128 + sum[i * 3 + 1]! * 4.2; d[i * 4 + 2] = 128 + sum[i * 3 + 2]! * 22; d[i * 4 + 3] = 255; }
  const t = new THREE.DataTexture(d, size, size);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4;
  t.needsUpdate = true;
  return t;
}

function depthMap(f: HeightField): THREE.DataTexture {
  const d = new Uint8Array(f.n * f.n);
  for (let i = 0; i < d.length; i++) d[i] = Math.max(0, Math.min(255, 32 - f.h[i]! * 28));
  const t = new THREE.DataTexture(d, f.n, f.n, THREE.RedFormat);
  t.unpackAlignment = 1;
  t.magFilter = t.minFilter = THREE.LinearFilter;
  t.needsUpdate = true;
  return t;
}

export function makeWater(u: WorldUniforms, field: HeightField, farHalf: number): THREE.Mesh {
  const g = new THREE.PlaneGeometry(farHalf * 2, farHalf * 2, 24, 24).rotateX(-Math.PI / 2);
  const rip = ripples(), dep = depthMap(field);
  const m = new THREE.ShaderMaterial({
    transparent: true,
    uniforms: { ...u, uRip: { value: rip }, uDepth: { value: dep } },
    vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `varying vec3 vW; uniform sampler2D uRip, uDepth; ${COMMON}
    void main(){
      vec2 p = vW.xz; vec3 V = cameraPosition - vW; float d = length(V); V /= d;
      vec2 uv = p / (2. * uHalf) + .5; float in_ = step(max(abs(uv.x - .5), abs(uv.y - .5)), .499);
      float depth = in_ > .5 ? max(0., (texture2D(uDepth, uv).r * 255. - 32.) / 28.) : 8.;
      float t = uTime; float sea = smoothstep(300., 380., p.y);
      vec2 flow = mix(vec2(.02, .10), vec2(.05, -.13), sea);
      vec3 a = texture2D(uRip, p * .085 + flow * t * .55).rgb, b = texture2D(uRip, p * vec2(-.043, .047) + flow.yx * t * .35 + .3).rgb, c = texture2D(uRip, p * .0113 - flow * t * .08).rgb;
      vec2 n = (a.xy - .5) * .85 + (b.xy - .5) * .8 + (c.xy - .5) * (.35 + .9 * sea);
      n *= mix(.10, .24, sea) * (1. - .72 * smoothstep(60., 900., d));
      vec3 N = normalize(vec3(-n.x, 1., -n.y));
      vec3 R = reflect(-V, N); R.y = abs(R.y) + .01;
      float fr = .02 + .98 * pow(1. - max(dot(N, V), 0.), 5.);
      vec2 gl = groundLight(vW);
      vec3 sky = skyAt(normalize(R), 1.5 + 3. * smoothstep(100., 1500., d)) * mix(.62, 1., gl.y);
      // sun path: sharp near, broad far
      float s = max(dot(normalize(R), uSun), 0.); float w = smoothstep(80., 1400., d);
      vec3 sun = vec3(1.0, .74, .48) * (pow(s, mix(900., 160., w)) * mix(46., 9., w) + pow(s, 24.) * .35) * gl.x;
      // the bottom shows through shallow water; deep water scatters blue-green light
      vec3 body = mix(vec3(.060, .135, .105), vec3(.012, .060, .070), smoothstep(.5, 6., depth)) * (.35 + .9 * gl.x);
      float alpha = 1. - exp(-depth * 1.05);
      float wave = sin(depth * 9. - t * 1.5 + (b.z - .5) * 9.) * .5 + .5;
      float foam = (smoothstep(.75, .0, depth) * smoothstep(.52, .78, a.z * .55 + b.z * .45 + wave * .22) + smoothstep(.12, .02, depth) * .5) * mix(.35, 1., sea);
      vec3 col = mix(body, sky, fr) + sun;
      float o = max(max(alpha, fr), min(1., foam)) * smoothstep(0., .05, depth);
      col = mix(col, vec3(.95, .90, .84) * (.35 + 1.15 * gl.x), clamp(foam, 0., .85));
      gl_FragColor = vec4(haze(col, vW), o);
    }`,
  });
  const mesh = new THREE.Mesh(g, m);
  mesh.renderOrder = 2;
  mesh.frustumCulled = false;
  mesh.userData.textures = [rip, dep];
  return mesh;
}

export function makeSky(u: WorldUniforms): THREE.Mesh {
  const m = new THREE.ShaderMaterial({
    uniforms: { ...u }, side: THREE.BackSide, depthWrite: false,
    vertexShader: 'varying vec3 vD; void main(){ vD = position; vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.); gl_Position = p.xyww; }',
    fragmentShader: `varying vec3 vD; ${COMMON}
    void main(){
      vec3 d = normalize(vD); vec3 c = skyAt(vec3(d.x, max(d.y, -.02), d.z), 0.);
      float s = max(dot(d, uSun), 0.); float clear = 1. - smoothstep(1.2, 3.6, c.b) * .6;
      c += vec3(1., .78, .50) * (smoothstep(.99990, .99997, s) * 34. * clear + pow(s, 700.) * 2.2 + pow(s, 60.) * .28);
      // the same haze as the ground, so the horizon has no edge
      float g = pow(s, 6.);
      vec3 a = mix(skyAt(normalize(vec3(d.x, .035, d.z)), 5.5) * vec3(.80, .76, .74), vec3(1.5, .98, .62), g * .45);
      c = mix(c, a, exp(-max(d.y, 0.) * 26.) * .92);
      gl_FragColor = vec4(c, 1.);
    }`,
  });
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(10, 48, 24), m);
  mesh.frustumCulled = false;
  mesh.renderOrder = -10;
  return mesh;
}
