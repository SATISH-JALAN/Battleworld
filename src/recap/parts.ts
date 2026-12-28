import * as THREE from 'three';

const NOISE = `float h(vec3 p){ p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); } float n(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(mix(mix(h(i), h(i + vec3(1,0,0)), f.x), mix(h(i + vec3(0,1,0)), h(i + vec3(1,1,0)), f.x), f.y), mix(mix(h(i + vec3(0,0,1)), h(i + vec3(1,0,1)), f.x), mix(h(i + vec3(0,1,1)), h(i + vec3(1,1,1)), f.x), f.y), f.z); } float fb(vec3 p){ return n(p) * .55 + n(p * 2.1 + 7.) * .3 + n(p * 4.3 + 3.) * .15; }`;
const rnd = (seed: number) => () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };

/** An Earth: sea, land and drifting cloud in sunlight, city lights at night. `uHeat` lights the side that faces `uTo`, `uBreak` opens it along glowing cracks. */
export function earthMaterial(colour: THREE.Texture, sky: THREE.Texture): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    uniforms: { tC: { value: colour }, tS: { value: sky }, uSun: { value: new THREE.Vector3(1, 0.3, 0.6).normalize() }, uTo: { value: new THREE.Vector3(1, 0, 0) }, uHeat: { value: 0 }, uBreak: { value: 0 }, uTime: { value: 0 }, uShift: { value: 0 }, uDim: { value: 1 } },
    vertexShader: `uniform vec3 uTo; uniform float uBreak, uTime; varying vec2 vU; varying vec3 vN, vW, vP; ${NOISE}
      void main(){ vU = uv; vP = normalize(position); vN = normalize(mat3(modelMatrix) * position); float near = smoothstep(-.1, .9, dot(vN, uTo)); vec3 p = position * (1. + uBreak * .10 * near * (n(vP * 6.) - .2)); vec4 w = modelMatrix * vec4(p, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform sampler2D tC, tS; uniform vec3 uSun, uTo; uniform float uHeat, uBreak, uTime, uShift, uDim; varying vec2 vU; varying vec3 vN, vW, vP; ${NOISE}
      void main(){ vec3 N = normalize(vN), V = normalize(cameraPosition - vW); vec2 cu = vU + vec2(uTime * .0009 + uShift, 0.); vec3 S = texture2D(tS, vU).rgb; float wisp = fb(vP * 38.) * .6 + fb(vP * 90.) * .4, cl = mix(texture2D(tS, cu).r, texture2D(tS, cu, 3.).r, .55), sh = texture2D(tS, cu + vec2(.0035, .002), 2.).r; cl = smoothstep(.10, 1.05, cl * (.55 + .9 * wisp)) * (.75 + .5 * wisp);
        float mu = dot(N, uSun), day = smoothstep(-.08, .22, mu); vec3 c = pow(texture2D(tC, vU).rgb, vec3(1.08)) * 1.15; vec3 sunC = mix(vec3(1.3, .62, .34), vec3(1.25, 1.2, 1.12), smoothstep(0., .4, mu));
        vec3 col = c * (sunC * max(mu, 0.) * 1.7 * (1. - .5 * sh) + vec3(.012, .02, .03)); vec3 H = normalize(uSun + V); col += sunC * pow(max(dot(N, H), 0.), 90.) * (1. - S.b) * (1. - cl) * .45 * day;
        col = mix(col, sunC * (max(mu, 0.) * 1.5 + .015), min(.95, cl * 1.15)); col += vec3(1.5, .95, .45) * S.g * S.g * 2.2 * (1. - smoothstep(-.12, .10, mu)) * (1. - cl * .8);
        float rim = pow(1. - max(dot(N, V), 0.), 3.); col = mix(col, vec3(.25, .55, 1.) * day * 1.1 + col * .3, rim * .75 * day);
        float f = dot(N, uTo), warm = uHeat * smoothstep(-.15, 1., f); col += c * vec3(1.7, .55, .18) * warm * 1.4 + vec3(1.5, .42, .10) * pow(max(f, 0.), 5.) * uHeat * .9;
        float r = fb(vP * 5.) + .35 * fb(vP * 16.), crack = pow(1. - abs(fract(r * 3.2) * 2. - 1.), 9.) * smoothstep(1.05 - 1.7 * uBreak, 1.25 - 1.5 * uBreak, .5 + .5 * f + .2 * n(vP * 3.)); col = mix(col, col * .25, uBreak * .8 * smoothstep(-.2, .8, f)); col += vec3(3., .85, .18) * crack * min(1., uBreak * 2.);
        col *= uDim; col = col / (1. + col * .25); gl_FragColor = vec4(col, 1.);
        #include <colorspace_fragment>
      }` });
}
/** Thin air round an Earth. */
export function airMaterial(like: THREE.ShaderMaterial): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({ side: THREE.BackSide, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: like.uniforms,
    vertexShader: 'varying vec3 vN, vW; void main(){ vN = normalize(mat3(modelMatrix) * position); vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: 'uniform vec3 uSun, uTo; uniform float uHeat, uDim; varying vec3 vN, vW; void main(){ vec3 V = normalize(cameraPosition - vW), N = normalize(vN); float e = pow(clamp(dot(-V, N) * 2.6, 0., 1.), 3.2), d = smoothstep(-.35, .5, dot(N, uSun)); vec3 c = vec3(.22, .52, 1.) * d * .8 + vec3(1.6, .45, .12) * uHeat * pow(max(dot(N, uTo), 0.), 2.); gl_FragColor = vec4(c * e * uDim, 1.); }' });
}

/** Many Earths, far off. Each has its own spin and its own moment to go dark: `uGone` runs from 0, all alight, to 1, all but a few gone. */
export function manyEarths(colour: THREE.Texture, sky: THREE.Texture, count: number): THREE.InstancedMesh<THREE.BufferGeometry, THREE.ShaderMaterial> {
  const g = new THREE.SphereGeometry(1, 28, 18), m = new THREE.ShaderMaterial({ uniforms: { tC: { value: colour }, tS: { value: sky }, uGone: { value: 0 }, uTime: { value: 0 }, uSun: { value: new THREE.Vector3(-0.7, 0.35, 0.62).normalize() } },
    vertexShader: 'attribute float aS; uniform float uTime; varying vec2 vU; varying vec3 vN, vW; varying float vS; void main(){ vU = uv + vec2(aS * 7.3 + uTime * .004, 0.); vS = aS; vec4 w = modelMatrix * instanceMatrix * vec4(position, 1.); vW = w.xyz; vN = normalize(mat3(instanceMatrix) * position); gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `uniform sampler2D tC, tS; uniform float uGone, uTime; uniform vec3 uSun; varying vec2 vU; varying vec3 vN, vW; varying float vS; ${NOISE}
      void main(){ vec3 N = normalize(vN), V = normalize(cameraPosition - vW); float t = (uGone * 1.15 - vS) * 9., gone = smoothstep(0., 1.6, t), burn = smoothstep(-.7, .2, t) * (1. - smoothstep(.4, 1.8, t)); vec3 c = texture2D(tC, vU).rgb; float cl = texture2D(tS, vU + .1).r, mu = dot(N, uSun);
        vec3 col = mix(c * 1.2, vec3(1.), min(.9, cl)) * (max(mu, 0.) * 1.6 + .015); float rim = pow(1. - max(dot(N, V), 0.), 2.6); col += vec3(.2, .5, 1.) * rim * smoothstep(-.2, .4, mu) * .8; float q = fb(vN * 3.1 + vS * 40.), crack = pow(1. - abs(fract(q * 2.6) * 2. - 1.), 5.); col = mix(col, vec3(.0012) + c * .006 * max(mu, 0.), max(gone, burn * .75)); col += vec3(2.6, .62, .10) * burn * (crack * 1.3 + rim * .5 + .05);
        gl_FragColor = vec4(col / (1. + col * .25), 1.);
        #include <colorspace_fragment>
      }` });
  const o = new THREE.InstancedMesh(g, m, count), r = rnd(616), M = new THREE.Matrix4(), s = new Float32Array(count);
  for (let i = 0; i < count; i++) {
    // a wide field with an open lane down the middle for the camera
    const a = r() * 6.283, z = 6 - Math.pow(i / count, 0.8) * 120, q = 3.4 + Math.sqrt(r()) * (9 + (6 - z) * 0.42), k = 0.75 + r() * 0.9;
    M.makeRotationFromEuler(new THREE.Euler(r() - 0.5, r() * 6, r() * 0.8)); M.scale(new THREE.Vector3(k, k, k)); M.setPosition(Math.cos(a) * q * 1.35, Math.sin(a) * q * 0.8, z); o.setMatrixAt(i, M); s[i] = 0.04 + r() * 0.96;
  }
  g.setAttribute('aS', new THREE.InstancedBufferAttribute(s, 1)); o.frustumCulled = false;
  return o;
}

export function starfield(count: number): THREE.Points {
  const r = rnd(77), p = new Float32Array(count * 3), c = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) {
    // more of them along one band, as in a real sky
    const band = r() < 0.55, z = band ? (r() + r() + r() - 1.5) * 0.34 : r() * 2 - 1, a = r() * 6.283, q = Math.sqrt(Math.max(0, 1 - z * z)), v = new THREE.Vector3(q * Math.cos(a), z, q * Math.sin(a)).applyEuler(new THREE.Euler(0.5, 0, 0.6)).multiplyScalar(400), b = 0.16 + 0.95 * r() ** 4, w = r();
    p.set([v.x, v.y, v.z], i * 3); c.set([b * (0.85 + 0.3 * w), b * 0.95, b * (1.15 - 0.3 * w)], i * 3);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('color', new THREE.BufferAttribute(c, 3));
  const o = new THREE.Points(g, new THREE.PointsMaterial({ size: 1.7, sizeAttenuation: false, vertexColors: true, transparent: true, depthWrite: false })); o.frustumCulled = false;
  return o;
}

/** A soft ball of light that always faces us. */
export function glow(colour: string, size: number, core = 0.06): THREE.Mesh<THREE.PlaneGeometry, THREE.ShaderMaterial> {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uC: { value: new THREE.Color(colour) }, uA: { value: 1 }, uSize: { value: size }, uCore: { value: core }, uTime: { value: 0 } },
    vertexShader: 'uniform float uSize; varying vec2 p; void main(){ p = position.xy * 2.; vec4 v = modelViewMatrix * vec4(0., 0., 0., 1.); v.xy += position.xy * uSize; gl_Position = projectionMatrix * v; }',
    fragmentShader: 'uniform vec3 uC; uniform float uA, uCore; varying vec2 p; void main(){ float r = length(p), f = pow(max(0., 1. - r), 2.2); vec3 c = uC * (f * .75 + uCore * .5 / (r + .035) * smoothstep(1., .2, r)) + vec3(1.) * smoothstep(uCore * 1.6, 0., r) * 1.2; gl_FragColor = vec4(c * uA, 1.); }' }));
  m.frustumCulled = false; m.renderOrder = 6;
  return m;
}

/** The Beyonders: never shown, only the white light they stand in, taller than any world. */
export function beyond(): THREE.Mesh<THREE.PlaneGeometry, THREE.ShaderMaterial> {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(150, 90), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uTime: { value: 0 }, uA: { value: 1 }, uPull: { value: 0 } },
    vertexShader: 'varying vec2 p; void main(){ p = uv * 2. - 1.; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `uniform float uTime, uA, uPull; varying vec2 p; ${NOISE}
      void main(){ float s = 0.; for (int i = 0; i < 5; i++) { float k = float(i), x = (k - 2.) * .34 + .04 * sin(uTime * .13 + k * 2.1), w = .045 + .02 * sin(k * 4.), d = abs(p.x - x * (1. - .5 * uPull)) / (w * (1.1 + .5 * p.y)); s += (.62 + .38 * sin(uTime * .21 + k * 1.7)) * exp(-d * d * .55) * (.55 + .8 * fb(vec3(p.x * 9. + k, p.y * 1.3 - uTime * .07, uTime * .05 + k))); s += .30 * exp(-d * .55); }
        float f = smoothstep(1., .25, abs(p.y)) * smoothstep(1., .5, abs(p.x)); s = s * f * (1. - uPull * .9); vec3 c = mix(vec3(.55, .72, 1.), vec3(1., .97, .92), clamp(s, 0., 1.)); gl_FragColor = vec4(c * s * uA * .62, 1.); }` }));
  m.frustumCulled = false; m.renderOrder = 3;
  return m;
}

/** Specks of light that travel. `path` is GLSL giving `p` from `aS` (four random numbers) and `t` (0 to 1 along the way). */
export function specks(count: number, path: string, colour: string, size: number, speed: number): THREE.Points<THREE.BufferGeometry, THREE.ShaderMaterial> {
  const r = rnd(4001 + count), a = new Float32Array(count * 4); for (let i = 0; i < a.length; i++) a[i] = r();
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(count * 3), 3)); g.setAttribute('aS', new THREE.BufferAttribute(a, 4));
  const o = new THREE.Points(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uTime: { value: 0 }, uA: { value: 1 }, uK: { value: 0 }, uC: { value: new THREE.Color(colour) }, uPx: { value: 900 } },
    vertexShader: `attribute vec4 aS; uniform float uTime, uK, uPx; varying float vA; void main(){ float t = fract(aS.x + uTime * ${speed.toFixed(3)} * (.6 + .8 * aS.y)); vec3 p = vec3(0.); vA = sin(t * 3.1416); ${path} vec4 v = modelViewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * v; gl_PointSize = clamp(${size.toFixed(3)} * (.5 + aS.z) * uPx / max(-v.z, .1), 1., 26.); }`,
    fragmentShader: 'uniform vec3 uC; uniform float uA; varying float vA; void main(){ float d = length(gl_PointCoord - .5); gl_FragColor = vec4((uC + vec3(.8) * smoothstep(.2, 0., d)) * smoothstep(.5, .0, d) * vA * uA, 1.); }' }));
  o.frustumCulled = false; o.renderOrder = 5;
  return o;
}

/** The same man in every universe: rows of plain figures of light, each in a world of his own. `uWarm` lights the danger inside them. */
export function sameMan(body: THREE.BufferGeometry, count: number): THREE.Group {
  const root = new THREE.Group(), u = { uTime: { value: 0 }, uWarm: { value: 0 } }, M = new THREE.Matrix4();
  const men = new THREE.InstancedMesh(body, new THREE.ShaderMaterial({ uniforms: u, vertexShader: 'varying vec3 vN, vV, vP; void main(){ vP = position; vec4 v = modelViewMatrix * instanceMatrix * vec4(position, 1.); vV = -v.xyz; vN = normalize(normalMatrix * mat3(instanceMatrix) * normal); gl_Position = projectionMatrix * v; }',
    fragmentShader: 'uniform float uWarm, uTime; varying vec3 vN, vV, vP; void main(){ float f = 1. - abs(dot(normalize(vN), normalize(vV))); float d = length((vP - vec3(0., 1.33, .05)) * vec3(1., .9, 1.)); vec3 c = vec3(.010, .015, .024) + vec3(.55, .78, 1.) * pow(f, 2.6) * (.45 + .55 * smoothstep(-.6, .8, normalize(vN).y + normalize(vN).x * -.6)); c += vec3(2.6, 1.15, .30) * uWarm * (exp(-d * 5.5) * (.85 + .15 * sin(uTime * 2.))); c = mix(c, vec3(.004, .006, .012), smoothstep(9., 34., length(vV)) * .85); gl_FragColor = vec4(c, 1.);\n#include <colorspace_fragment>\n}' }), count);
  const cells = new THREE.InstancedMesh(new THREE.SphereGeometry(1.32, 32, 20), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: u, vertexShader: 'varying vec3 vN, vV; void main(){ vec4 v = modelViewMatrix * instanceMatrix * vec4(position, 1.); vV = -v.xyz; vN = normalize(normalMatrix * mat3(instanceMatrix) * normal); gl_Position = projectionMatrix * v; }',
    fragmentShader: 'uniform float uWarm; varying vec3 vN, vV; void main(){ vec3 N = normalize(vN), V = normalize(vV); float f = 1. - abs(dot(N, V)); vec3 c = mix(vec3(.20, .42, .75), vec3(.95, .45, .15), uWarm * .6) * (pow(f, 3.2) * .85 + .015) + vec3(.8, .9, 1.) * pow(max(dot(reflect(-V, N), normalize(vec3(-.5, .8, .5))), 0.), 40.) * .35; gl_FragColor = vec4(c * smoothstep(38., 8., length(vV)), 1.); }' }), count);
  let i = 0; for (let row = 0; i < count; row++) for (let k = -5; k <= 5 && i < count; k++, i++) { M.makeTranslation((k + (row % 2) * 0.5) * 3.1, (row % 3 === 1 ? 0.35 : row % 3 === 2 ? -0.3 : 0), -row * 3.2); cells.setMatrixAt(i, M); M.multiply(new THREE.Matrix4().makeTranslation(0, -0.93, 0)); men.setMatrixAt(i, M); }
  men.frustumCulled = cells.frustumCulled = false; root.add(men, cells); root.userData.u = u;
  return root;
}
