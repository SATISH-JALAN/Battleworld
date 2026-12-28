import * as THREE from 'three';
import { LIGHT } from '../../config';

/** Values every material in the domain shares: baked light, sky picture, haze and time. */
export interface WorldUniforms {
  uTime: { value: number }; uHalf: { value: number }; uSun: { value: THREE.Vector3 };
  uGround: { value: THREE.Texture | null }; uSky: { value: THREE.Texture | null };
  uHaze: { value: THREE.Vector2 }; uSkyScale: { value: number };
  /** Where feet touch the ground near the visitor: place, and how wide the soft shade under each is. 0 means unused. */
  uFeet: { value: THREE.Vector4[] };
}
/** How many feet can shade the ground at once. */
export const FEET = 12;
export function makeUniforms(half: number, sun: THREE.Vector3): WorldUniforms {
  return {
    uTime: { value: 0 }, uHalf: { value: half }, uSun: { value: sun }, uGround: { value: null }, uSky: { value: null },
    uHaze: { value: new THREE.Vector2(LIGHT.haze, LIGHT.hazeHeight) }, uSkyScale: { value: LIGHT.skyScale },
    uFeet: { value: Array.from({ length: FEET }, () => new THREE.Vector4()) },
  };
}

export const COMMON = /* glsl */ `
uniform float uTime, uHalf, uSkyScale; uniform vec3 uSun; uniform vec2 uHaze;
uniform sampler2D uGround, uSky;
vec3 skyAt(vec3 d, float lod){
  vec2 uv = vec2(atan(d.z, d.x) * 0.15915494 + 0.5, acos(clamp(d.y, -1., 1.)) * 0.31830989);
  vec3 c = textureLod(uSky, uv, lod).rgb;
  return pow(c, vec3(2.2)) * uSkyScale;
}
// x = sun reaches here, y = open sky. Baked by scripts/bake/terrain.py
vec2 groundLight(vec3 w){
  vec2 uv = w.xz / (2. * uHalf) + .5;
  vec2 e = smoothstep(vec2(.5), vec2(.485), abs(uv - .5));
  return mix(vec2(1.), texture2D(uGround, uv).rg, e.x * e.y);
}
// distance fades into the colour of the sky behind it, thicker near the ground
vec3 haze(vec3 col, vec3 w){
  vec3 v = w - cameraPosition; float d = length(v); vec3 n = v / max(d, 1e-3);
  float h = uHaze.y, y0 = max(cameraPosition.y, 0.), dy = n.y * d;
  float t = abs(dy) < .5 ? exp(-y0 / h) : (exp(-y0 / h) - exp(-max(y0 + dy, 0.) / h)) * h / dy;
  float f = 1. - exp(-uHaze.x * d * t - d * d * 1.6e-8);
  vec3 a = skyAt(normalize(vec3(n.x, max(n.y, .015) + .02, n.z)), 5.5);
  float g = pow(max(dot(n, uSun), 0.), 6.);
  a = mix(a * vec3(.80, .76, .74), vec3(1.5, .98, .62), g * .45);
  return mix(col, a, clamp(f, 0., 1.));
}
`;

export interface Surface {
  /** GLSL run before colour is used. May set diffuseColor, and the variables wRough, wAo, wNormal (world space). */
  fragment?: string;
  /** Extra declarations for the fragment shader. */
  fragmentHead?: string;
  /** GLSL run on `transformed` after instancing is known. Has access to wPos. */
  vertex?: string;
  vertexHead?: string;
  /** Share of sunlight that shines through thin surfaces such as leaves. */
  through?: number;
  /** Share of shine to keep. Leaves are rough on many scales, so they need less than the formula gives. */
  shine?: number;
  uniforms?: Record<string, THREE.IUniform>;
  /** Keep the model's own normal picture instead of wNormal. The GLSL given here may change `mapN`, the bump before it is turned to face the world. */
  mapped?: string;
  /** Living skin: light creeps past the shadow line and turns warm there. */
  skin?: boolean;
  /** Hair shines in bands across its strands. The fragment must set wStrand (view space), wHairy (0 to 1), wTone and wSingle (one strand against its neighbours, about 1). */
  hair?: boolean;
  /** How much more light from around reaches it in shade, 0 to about 0.4. Faces need it to stay readable out of the sun. */
  lift?: number;
  /** Hair and cloth strips are lit the same from both sides. */
  oneFace?: boolean;
  /** Materials with the same key share one shader. */
  key: string;
}

/** Two shines on hair: a white one from the surface and a wider one in the hair's own colour, broken up strand by strand. */
const HAIR = `if (wHairy > 0.) { vec3 hH = normalize(directLight.direction + geometryViewDir); float open = smoothstep(-.15, .45, dot(geometryNormal, directLight.direction)) * wAo * wHairy;
  float t1 = dot(normalize(wStrand + geometryNormal * (wTone * .30 - .06)), hH), t2 = dot(normalize(wStrand - geometryNormal * (.10 + wTone * .20)), hH);
  reflectedLight.directSpecular += directLight.color * open * ((vec3(.012) + diffuseColor.rgb * .35) * pow(max(1. - t1 * t1, 0.), 70.) + diffuseColor.rgb * .55 * pow(max(1. - t2 * t2, 0.), 14.)); }`;

/** The sky, mirrored softly along each strand. Without it dark hair is a flat black shape in the shade. */
const HAIR_SKY = `if (wHairy > 0.) { vec3 t = normalize(wStrand), b = normalize(geometryNormal - t * dot(geometryNormal, t)), up = normalize((vec4(reflect(-geometryViewDir, normalize(b + t * (wSingle - 1.) * .25)), 0.) * viewMatrix).xyz);
  vec3 sky = skyAt(normalize(vec3(up.x, max(up.y, .05), up.z)), 5.); sky = mix(vec3(dot(sky, vec3(.2126, .7152, .0722))), sky, .35);
  reflectedLight.indirectSpecular += min(sky, 1.6) * wHairy * wO * min(1., wSingle * 9.) * (.0020 + .0150 * wSingle * wSingle) * (vec3(1.) + diffuseColor.rgb * 3.); }`;

/** Adds baked light, sky-coloured haze and custom surfaces to a standard material. */
export function worldMaterial(params: THREE.MeshStandardMaterialParameters, u: WorldUniforms, s: Surface): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial(params);
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u, s.uniforms);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vW; varying vec3 vWN; uniform float uTime;\n${s.vertexHead ?? ''}`)
      .replace('#include <project_vertex>', `
        mat4 wM = modelMatrix;
        #ifdef USE_INSTANCING
          wM = modelMatrix * instanceMatrix;
        #endif
        ${s.vertex ?? ''}
        #include <project_vertex>
        vW = (wM * vec4(transformed, 1.)).xyz;
        vWN = normalize(mat3(wM) * objectNormal);`);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vW; varying vec3 vWN;\n${COMMON}\n${s.fragmentHead ?? ''}`)
      .replace('#include <map_fragment>', `#include <map_fragment>
        float wRough = roughness, wMetal = metalness, wAo = 1., wSkin = 0., wGloss = 1., wSun = 0., wFill = 1.; vec3 wNormal = normalize(vWN);
        vec2 wLight = groundLight(vW);
        ${s.fragment ?? ''}`)
      // vertex colour carries data (shade, wind, mix), so it must not tint the surface
      .replace('#include <color_fragment>', '')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = wRough;')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = wMetal;')
      .replace('#include <normal_fragment_maps>', s.mapped !== undefined ? THREE.ShaderChunk.normal_fragment_maps.replace('mapN.xy *= normalScale;', `mapN.xy *= normalScale; ${s.mapped}`) : '#include <normal_fragment_maps>\nnormal = normalize((viewMatrix * vec4(wNormal, 0.)).xyz);')
      .replace('#include <normal_fragment_begin>', s.oneFace ? THREE.ShaderChunk.normal_fragment_begin.replace(/float faceDirection = [^;]+;/, 'float faceDirection = 1.;') : '#include <normal_fragment_begin>')
      .replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace(
        /getDirectionalLightInfo\(\s*directionalLight,\s*directLight\s*\);/,
        `getDirectionalLightInfo( directionalLight, directLight );
         directLight.color *= wLight.x;
         ${s.through ? `reflectedLight.directDiffuse += directLight.color * diffuseColor.rgb * vec3(1.05, 1.15, .55) * ${s.through.toFixed(2)} * RECIPROCAL_PI * (.35 + 1.6 * pow(max(dot(-normalize(vViewPosition), directLight.direction), 0.), 3.)) * wAo;` : ''}
         ${s.skin ? 'vec3 wOpen = directLight.color;' : ''}`)
        // the glow at the edge of a shadow takes the skin's own colour, and is weak where something else blocks the sun
        .replace(/RE_Direct\( directLight,(?=[^;]*;\s*\}\s*#pragma unroll_loop_end\s*#endif\s*#if \( NUM_RECT)/, `${s.skin ? `{ float nl = dot(geometryNormal, directLight.direction); vec3 own = diffuseColor.rgb / max(max(diffuseColor.r, diffuseColor.g), max(diffuseColor.b, .01)); reflectedLight.directDiffuse += mix(directLight.color, wOpen, .22) * diffuseColor.rgb * mix(vec3(1.), own, .80) * wSkin * RECIPROCAL_PI * .19 * smoothstep(-.42, .05, nl) * smoothstep(.55, .05, nl) * wAo; }` : ''}${s.hair ? HAIR : ''}${s.lift ? 'wSun = saturate(dot(geometryNormal, directLight.direction) * 1.6) * min(1., directLight.color.r * .22);' : ''} RE_Direct( directLight,`))
      .replace('#include <aomap_fragment>', `
        float wO = wAo * mix(${(0.45 + (s.lift ?? 0)).toFixed(2)}, 1., wLight.y);
        reflectedLight.indirectDiffuse *= ${s.lift ? 'mix(1.6, 1., wLight.x) * ' : ''}wO * mix(vec3(1.), vec3(1.10, .97, .88), 1. - wLight.y);
        ${s.lift ? 'reflectedLight.indirectDiffuse += diffuseColor.rgb * vec3(.30, .28, .26) * wFill * (1. - wSun) * wO * pow(saturate(dot(geometryNormal, geometryViewDir)), 1.3); // a soft light from our side, so faces can be read in shade' : ''}
        ${s.lift ? 'reflectedLight.directSpecular *= smoothstep(.34, .72, wAo); // no glint inside folds, where the sun cannot reach' : ''}
        reflectedLight.indirectSpecular *= wO * wO * wGloss * ${(s.shine ?? 1).toFixed(2)};
        ${s.hair ? HAIR_SKY : ''}
        ${s.shine === undefined ? '' : `reflectedLight.directSpecular *= ${s.shine.toFixed(2)};`}
        reflectedLight.directDiffuse *= mix(1., wAo, .35);`)
      .replace('#include <opaque_fragment>', '#include <opaque_fragment>\ngl_FragColor.rgb = haze(gl_FragColor.rgb, vW);');
  };
  m.customProgramCacheKey = () => s.key;
  return m;
}
