import * as THREE from 'three';
import { worldMaterial, type WorldUniforms } from './world';

/** Fur: the skin is drawn again a few times, each copy a little further out and with fewer dots left, so the dots line up into hairs. */
export const COAT = {
  /** Copies per hairy animal. */ layers: { laptop: 10, phone: 5 },
  /** Up to how many metres all of them are drawn, and half of them. */ near: { laptop: [7.5, 19], phone: [6, 12] },
  /** Metres of hair where the picture says 0.7. */ long: 0.10,
  /** How often the pattern of hairs repeats across the skin picture. */ often: 30,
} as const;

/** One small square of hairs seen from the tips. Red: how high the hair reaches there. Green: its own shade. */
export function hairs(px = 256, across = 44): THREE.DataTexture {
  const d = new Uint8Array(px * px * 4), rnd = (i: number, j: number, k: number): number => { const x = Math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453; return x - Math.floor(x); };
  const cell = px / across, wrap = (v: number): number => ((v % across) + across) % across;
  for (let y = 0; y < px; y++) for (let x = 0; x < px; x++) {
    const cx = Math.floor(x / cell), cy = Math.floor(y / cell); let top = 0, tone = 0;
    for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) {
      const i = wrap(cx + a), j = wrap(cy + b), dx = (x + 0.5) / cell - (cx + a + 0.1 + 0.8 * rnd(i, j, 1)), dy = (y + 0.5) / cell - (cy + b + 0.1 + 0.8 * rnd(i, j, 2));
      const r = 0.42 + 0.24 * rnd(i, j, 3), q = 1 - (dx * dx + dy * dy) / (r * r); if (q <= 0) continue;
      // thick at the root, thin at the tip
      const h = (0.45 + 0.55 * rnd(i, j, 4)) * Math.sqrt(q); if (h > top) { top = h; tone = rnd(i, j, 5); }
    }
    d.set([top * 255, tone * 255, 0, 255], (y * px + x) * 4);
  }
  const t = new THREE.DataTexture(d, px, px, THREE.RGBAFormat);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true;
  return t;
}

/** One layer. `at` runs from 0 at the skin to 1 at the tips. */
export function coatMaterial(src: THREE.MeshStandardMaterial, dots: THREE.Texture, at: number, u: WorldUniforms, fill = 1): THREE.MeshStandardMaterial {
  return worldMaterial({ map: src.map, alphaTest: 0.5, alphaToCoverage: true }, u, {
    key: 'coat', hair: true, lift: 0.38,
    uniforms: { uOrm: { value: src.roughnessMap }, uDots: { value: dots }, uAt: { value: at }, uFill: { value: fill } },
    vertexHead: 'uniform sampler2D uOrm; uniform float uAt; varying vec3 vComb;',
    // hair lies back along the body and down the legs, more so towards its tip
    vertex: `float long_ = max(textureLod(uOrm, vMapUv, 0.).b - .03, 0.) * ${(COAT.long / 0.7).toFixed(4)}; vec3 out_ = normalize(objectNormal);
      vec3 comb = vec3(0., -mix(1.3, .55, smoothstep(.9, 1.5, transformed.y)), -smoothstep(.6, 1.2, transformed.y)); comb = normalize(comb - out_ * dot(comb, out_) * .9 + vec3(1e-4));
      transformed += (out_ * uAt * (1. - .35 * uAt) + comb * uAt * uAt * 1.1) * long_; vComb = normalize((modelViewMatrix * vec4(comb + out_ * .35, 0.)).xyz);`,
    fragmentHead: 'uniform sampler2D uOrm, uDots; uniform float uAt, uFill; varying vec3 vComb;',
    fragment: `vec3 orm = texture2D(uOrm, vMapUv).rgb; if (orm.b < .075) discard; wFill = uFill;
      vec2 dot_ = texture2D(uDots, vMapUv * ${COAT.often.toFixed(1)}).rg; diffuseColor.a = clamp(.5 + (dot_.r - uAt) * 5., 0., 1.); if (diffuseColor.a < .05) discard;
      diffuseColor.rgb *= mix(.55, 1.30, uAt) * mix(.70, 1.35, dot_.g); wAo = (.30 + .70 * pow(orm.r, 1.35)) * mix(.55, 1., uAt); wRough = .82; wGloss = .5;
      wNormal = normalize(vWN + (dot_.g - .5) * .5 * vec3(1., .3, -1.));
      vec3 wStrand = normalize(vComb); float wHairy = .55, wTone = dot_.g, wSingle = mix(.4, 1.5, dot_.g);`,
  });
}
