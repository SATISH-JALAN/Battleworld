import * as THREE from 'three';
import { worldMaterial, type WorldUniforms } from './world';

/** `body`: one picture for everything (creatures). `skin`: bare skin of a person. `kit`: eyes, hair and clothes, with see-through edges. */
export type Part = 'body' | 'skin' | 'kit';
export interface Look { part: Part; src: THREE.MeshStandardMaterial; /** Fine repeating relief: pores for skin, scales for reptiles. */ pores: THREE.Texture; /** How often it repeats across the picture, and how strongly it shows. */ grain?: [number, number]; tint?: string | undefined; /** How much soft light it gets where the sun doesn't reach. Dark skin needs more. */ fill?: number | undefined; /** A furry animal: the picture's third colour says how long the hair is, not what is metal. */ furry?: boolean; show?: { value: number } | null }

const NOISE = `float cH(vec3 p){ p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float cN(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(mix(mix(cH(i), cH(i + vec3(1,0,0)), f.x), mix(cH(i + vec3(0,1,0)), cH(i + vec3(1,1,0)), f.x), f.y), mix(mix(cH(i + vec3(0,0,1)), cH(i + vec3(1,0,1)), f.x), mix(cH(i + vec3(0,1,1)), cH(i + vec3(1,1,1)), f.x), f.y), f.z); }`;
/** Story characters take shape out of drifting light. It is gamma green unless the story says otherwise. */
export const GAMMA = '#4dffa0', FORMED = { value: new THREE.Color(GAMMA) };
const FORM = `if (uShow < .999) { vec3 q = vW * vec3(5.5, 4.2, 5.5) - vec3(0., uTime * .9, 0.); float f = cN(q) * .55 + cN(q * 3.1) * .30 + cN(q * 9.) * .15, line = uShow * 1.25 - .12; if (f > line) discard; totalEmissiveRadiance += uFormed * 1.5 * (smoothstep(line - .16, line, f) * 1.6 + (1. - uShow) * .5); }`;
/** Where the picture of a person's kit holds what (scripts/human/finish.py, SPOT). */
const KIT = `vec2 k = vMapUv; float row2 = step(.5, k.y), wHair = row2 * (step(.75, k.y) * step(.25, k.x) + step(k.y, .75) * step(.25, k.x) * step(k.x, .5)), wEye = row2 * step(k.y, .75) * step(.5, k.x) * step(k.x, .75), wTeeth = row2 * step(k.y, .75) * step(.75, k.x), wCloth = (1. - row2) * step(.5, k.x);`;

export function castMaterial(l: Look, u: WorldUniforms): THREE.MeshStandardMaterial {
  const { map, normalMap, roughnessMap } = l.src, kit = l.part === 'kit', skin = l.part === 'skin', show = l.show ?? null;
  const c = new THREE.Color(l.tint || '#ffffff'), lum = c.r * 0.2126 + c.g * 0.7152 + c.b * 0.0722;
  // the face has its own, larger share of the skin picture, so pores repeat less often there
  const [often, strong] = l.grain ?? [34, 0.62];
  const pore = skin ? `vMapUv * mix(${l.grain ? `${often.toFixed(1)}, ${(often * 0.5).toFixed(1)}` : '74., 30.'}, step(.4965, vMapUv.x))` : `vMapUv * ${often.toFixed(1)}`;
  return worldMaterial({ map, normalMap, normalScale: new THREE.Vector2(1.3, 1.3), ...(kit ? { alphaTest: 0.42, alphaToCoverage: true, side: THREE.DoubleSide } : {}) }, u, {
    key: `cast-${l.part}-${often}-${strong}${show ? '-formed' : ''}${l.furry ? '-furry' : ''}`, skin: !kit, oneFace: kit, hair: kit, lift: 0.38,
    mapped: kit ? '' : `mapN.xy += (texture2D(uPores, ${pore}).rg * 2. - 1.) * mix(.16, ${strong.toFixed(2)}, wSkin) * (1. - wMetal);`,
    uniforms: { uFormed: FORMED, uFill: { value: l.fill ?? 1 }, uPores: { value: l.pores }, uShow: show ?? { value: 1 }, uOrm: { value: roughnessMap }, uTint: { value: new THREE.Vector4(c.r / lum, c.g / lum, c.b / lum, l.tint ? 1 : 0) } },
    fragmentHead: `uniform sampler2D uOrm, uPores; uniform vec4 uTint; uniform float uShow, uFill; uniform vec3 uFormed; ${show ? NOISE : ''}`,
    fragment: `wFill = uFill; vec3 orm = texture2D(uOrm, vMapUv).rgb; wAo = ${kit ? '.14 + .86' : '.30 + .70'} * pow(orm.r, 1.35); // soft shade was measured with the arms down, so it never goes quite black
      ${kit ? `${KIT}
        // thin hairs would fade away in the small copies of the picture used from afar
        vec2 dx = dFdx(vMapUv) * 1536., dy = dFdy(vMapUv) * 1536.; float lod = max(0., .5 * log2(max(dot(dx, dx), dot(dy, dy)))); diffuseColor.a *= 1. + lod * .30 * wHair;
        // the weave of cloth, seen only from close by
        vec2 w = vMapUv * 4200.; float near = clamp(1. - lod * 1.6, 0., 1.) * wCloth; diffuseColor.rgb *= 1. + near * .13 * (sin(w.x) * sin(w.y));
        wMetal = smoothstep(.70, .86, orm.b); wRough = clamp(orm.g, .05, 1.); wAo *= 1. - .30 * wEye; diffuseColor.rgb *= 1. - .55 * wTeeth; wRough = mix(wRough, .7, wTeeth); // lips shade the teeth
        // which way the strands run, from how the picture lies on the strip
        vec3 q0 = dFdx(-vViewPosition), q1 = dFdy(-vViewPosition); vec2 s0 = dFdx(vMapUv), s1 = dFdy(vMapUv); vec3 wStrand = normalize(q1 * s0.x - q0 * s1.x + vec3(1e-7));
        vec3 grey = vec3(.2126, .7152, .0722); float wSingle = clamp((dot(diffuseColor.rgb, grey) + .0015) / (dot(texture2D(map, vMapUv, 3.).rgb, grey) + .0015), .2, 1.9) * step(k.x, .5); // not on brows and lashes, which are too fine for it
        float wHairy = wHair, wTone = clamp(dot(diffuseColor.rgb, vec3(3.)), 0., 1.); wRough = mix(wRough, .9, wHair); wGloss = 1. - .72 * wHair; diffuseColor.rgb = mix(diffuseColor.rgb, mix(vec3(dot(diffuseColor.rgb, vec3(.2126, .7152, .0722))), diffuseColor.rgb, .70) * .85, wHair); // sunlit hair goes pale, not yellow`
    : l.furry ? 'float hairy = smoothstep(.03, .10, orm.b); diffuseColor.rgb *= 1. - .35 * hairy; wSkin = 0.; wRough = clamp(orm.g + .15 * hairy, .06, 1.); wGloss = mix(mix(.60, .30, smoothstep(.16, .30, orm.g)), .55, hairy);' : `wMetal = smoothstep(.70, .86, orm.b); wSkin = ${skin ? '1.' : 'smoothstep(.22, .42, orm.b) * (1. - smoothstep(.62, .76, orm.b))'};
        float lum = dot(diffuseColor.rgb, vec3(.2126, .7152, .0722)); diffuseColor.rgb = mix(diffuseColor.rgb, uTint.rgb * lum, uTint.a * wSkin * .92);
        diffuseColor.rgb = mix(diffuseColor.rgb, mix(vec3(lum), diffuseColor.rgb, .82) * .88, wSkin); // full sunlight makes skin colours stronger than they were painted
        float pit = texture2D(uPores, ${pore}).b; diffuseColor.rgb *= mix(1., .84 + .28 * pit, wSkin);
        wRough = clamp(orm.g + (.5 - pit) * .22 * wSkin, .06, 1.); wGloss = 1. - .45 * wSkin;`}
      ${show ? FORM : ''}`,
  });
}
