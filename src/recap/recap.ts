import * as THREE from 'three';
import type { Quality } from '../config';
import { byId } from '../data/content';
import { loadScene } from '../domains/greenland/props';
import { getImage, toTexture, type Progress } from '../engine/load';
import type { Planet } from '../planet/planet';
import { nearestTurn } from '../planet/sphere';
import { airMaterial, beyond, earthMaterial, glow, manyEarths, sameMan, specks, starfield } from './parts';
import { makeShards } from './shards';

const ease = (x: number): number => { const t = Math.min(1, Math.max(0, x)); return t * t * (3 - 2 * t); };
const mix = THREE.MathUtils.lerp, V = (x: number, y: number, z: number): THREE.Vector3 => new THREE.Vector3(x, y, z);
/** The capital, and the two domains where data/domains.json says a raft was found or kept. */
const number = (id: string): number => { const d = byId(id); if (!d) throw new Error(`${id} is not in data/domains.json`); return d.number; };
const DOOMSTADT = number('doomstadt'), UTOPOLIS = number('utopolis'), EYE = number('eye_of_agamotto');

interface View { eye: THREE.Vector3; look: THREE.Vector3; fov: number }

/**
 * How everyone ended up on Battleworld, as pictures in space. The words are in stories/recap.json.
 * Everything here is our own idea of it: Doom is green light, the Beyonders white light, and nobody's face is shown.
 */
export class Recap {
  readonly scene = new THREE.Scene(); readonly camera = new THREE.PerspectiveCamera(36, 1, 0.05, 900);
  private readonly shots: Record<string, (k: number, t: number, dt: number) => View>;
  private readonly things: Record<string, THREE.Object3D> = {}; private readonly times: { value: number }[] = [];
  private shot = 'many'; private world = false; private clock = 0; private readonly own: THREE.Texture[] = [];

  static async load(base: string, q: Quality, planet: Planet, calm: boolean, r: THREE.WebGLRenderer, p: Progress, also: Promise<void> = Promise.resolve()): Promise<Recap> {
    const [colour, sky, raft, man] = await Promise.all([p.track(getImage(`${base}assets/recap/earth.webp`)), p.track(getImage(`${base}assets/recap/sky.webp`)), p.track(loadScene(`${base}assets/models/raft.glb`)), p.track(loadScene(`${base}assets/models/figure.glb`)), also]);
    const it = new Recap(toTexture(colour, { srgb: true, repeat: true, flip: true }), toTexture(sky, { srgb: false, repeat: true, flip: true }), raft.scene, man.scene, q, planet, calm);
    await r.compileAsync(it.scene, it.camera);
    return it;
  }
  private constructor(colour: THREE.Texture, sky: THREE.Texture, raft: THREE.Object3D, man: THREE.Object3D, q: Quality, private readonly planet: Planet, private readonly calm: boolean) {
    const phone = q.tier === 'phone', S = this.scene, add = <T extends THREE.Object3D>(n: string, o: T): T => { this.things[n] = o; S.add(o); return o; }, tick = (o: { uTime?: THREE.IUniform }): void => { if (o.uTime) this.times.push(o.uTime as { value: number }); };
    colour.anisotropy = sky.anisotropy = 4; this.own.push(colour, sky);
    add('stars', starfield(phone ? 1400 : 3200)); this.things.stars!.renderOrder = -1;
    const many = add('many', manyEarths(colour, sky, phone ? 90 : 170)); tick(many.material.uniforms);
    const ball = new THREE.SphereGeometry(1, phone ? 72 : 128, phone ? 48 : 80), earth = (n: string): THREE.ShaderMaterial => { const m = earthMaterial(colour, sky), g = new THREE.Group(); g.add(new THREE.Mesh(ball, m)); const a = new THREE.Mesh(ball, airMaterial(m)); a.scale.setScalar(1.055); g.add(a); add(n, g); tick(m.uniforms); return m; };
    const A = earth('a'), B = earth('b'); B.uniforms.uShift!.value = 0.37;
    const white = add('beyond', beyond()); tick(white.material.uniforms);
    const body = new THREE.BufferGeometry(); man.updateMatrixWorld(true); man.traverse((o) => { const m = o as THREE.SkinnedMesh; if (!m.isSkinnedMesh) return; const g = m.geometry.clone(), P = g.attributes.position!, out = new Float32Array(P.count * 3), v = V(0, 0, 0); m.skeleton.update(); for (let i = 0; i < P.count; i++) { m.getVertexPosition(i, v); v.applyMatrix4(m.matrixWorld); out.set([v.x, v.y, v.z], i * 3); } body.setAttribute('position', new THREE.BufferAttribute(out, 3)); body.setIndex(g.index); body.computeVertexNormals(); });
    const men = add('men', sameMan(body, phone ? 33 : 77)), mu = men.userData.u as { uTime: { value: number }; uWarm: { value: number } }; tick(mu);
    // two rafts
    const steel = new THREE.MeshStandardMaterial({ color: '#6d7480', roughness: 0.55, metalness: 0.75, vertexColors: false }), raftOf = (n: string): THREE.Group => { const g = new THREE.Group(), o = raft.clone(true); o.traverse((m) => { if ((m as THREE.Mesh).isMesh) (m as THREE.Mesh).material = steel; }); o.scale.setScalar(0.022); g.add(o); const fire = glow('#ffb066', 0.30, 0.05); fire.position.set(-0.125, 0, 0); g.add(fire); const lamp = glow('#bfe4ff', 0.05, 0.10); lamp.position.set(0.06, 0.028, 0); g.add(lamp); add(n, g); return g; };
    const one = raftOf('one'), two = raftOf('two');
    const sun = add('key', new THREE.DirectionalLight('#fff2e0', 3.2)), hot = add('hot', new THREE.PointLight('#ff8a3c', 0, 0, 1)); S.add(new THREE.AmbientLight('#5d7596', 0.55));
    // what flies between the last two Earths, and the pieces that are left
    const fight = add('fight', specks(phone ? 90 : 220, 'float s = step(.5, aS.w) * 2. - 1.; vec3 a = vec3(-1.5 + 1.0 * abs(cos(aS.y * 9.)) * .35, (aS.y - .5) * 1.3, (aS.z - .5) * 1.1), b = vec3(1.5 - .3 * abs(sin(aS.z * 9.)), (aS.z - .5) * 1.2, (aS.y - .5) * 1.1); p = mix(a, b, s > 0. ? t : 1. - t); p.y += sin(t * 3.14) * (aS.x - .5) * .9;', '#8fc7ff', 0.02, 0.22)); tick(fight.material.uniforms);
    const dust = add('dust', specks(phone ? 500 : 1500, 'float a = aS.x * 6.283, b = acos(2. * aS.y - 1.), r = .3 + uK * (2.5 + 7. * aS.z); p = vec3(sin(b) * cos(a) * .55, sin(b) * sin(a), cos(b)) * r; vA = 1.;', '#ff9a4d', 0.013, 0.02)); tick(dust.material.uniforms);
    const flash = add('light', glow('#ffd9a8', 9, 0.10)), green = add('green', glow('#2cff86', 1.4, 0.05)), gold = add('gold', glow('#ffb84a', 0.7, 0.05)), pale = add('pale', glow('#cfe0ff', 0.7, 0.05));
    const drain = add('drain', specks(phone ? 500 : 1300, 'float x = (aS.y - .5) * 34.; vec3 a = vec3(x, (aS.z - .5) * 20., -22.); float e = t * t; p = mix(a, vec3(0.), e); float w = (1. - e) * 2.2; p += vec3(sin(t * 9. + aS.w * 6.283), cos(t * 8. + aS.w * 6.283), 0.) * w; vA *= smoothstep(1., .85, t);', '#d9ffe6', 0.05, 0.20)); tick(drain.material.uniforms);
    const near = planet.borders, shards = add('shards', makeShards(near.ids, near.colour, phone ? 160 : 288)); tick(shards.material.uniforms);
    const star = add('sun', glow('#ffc46b', 1, 0.10)), l1 = add('mark1', glow('#fff0c8', 0.10, 0.16)), l2 = add('mark2', glow('#fff0c8', 0.10, 0.16));

    const show = (...n: string[]): void => { for (const [k, o] of Object.entries(this.things)) o.visible = n.includes(k); this.world = n.includes('world'); };
    const lit = (m: THREE.ShaderMaterial, sunAt: THREE.Vector3, to: THREE.Vector3, heat: number, broken: number, dim = 1): void => { (m.uniforms.uSun!.value as THREE.Vector3).copy(sunAt).normalize(); (m.uniforms.uTo!.value as THREE.Vector3).copy(to).normalize(); m.uniforms.uHeat!.value = heat; m.uniforms.uBreak!.value = broken; m.uniforms.uDim!.value = dim; };
    const a = this.things.a!, b = this.things.b!, SUN = V(-0.55, 0.5, 0.85), at = V(0, 0, 0), size = (g: typeof green, s: number, k = 1): void => { g.material.uniforms.uSize!.value = s; g.material.uniforms.uA!.value = k; };
    /** The two last Earths, `gap` apart, spinning slowly. */
    const pair = (gap: number, heat: number, broken: number, dim = 1): void => { a.position.set(-gap, 0, 0); b.position.set(gap, 0.06, 0); a.rotation.set(0.35, 1.2 + this.clock * 0.02, 0.2); b.rotation.set(-0.2, 4.1 - this.clock * 0.02, -0.25); lit(A, SUN, V(1, 0, 0), heat, broken, dim); lit(B, SUN, V(-1, 0, 0), heat, broken, dim); };
    const HOME = (): View => ({ eye: V(0, 0, planet.home()), look: V(0, 0, 0), fov: 32 });

    this.shots = {
      many: (k, t) => { show('stars', 'many'); many.material.uniforms.uGone!.value = 0.10 + 0.55 * ease((k - 0.25) / 0.75); return { eye: V(0.8 * Math.sin(t * 0.1), 0.3, 9 - 13 * k), look: V(1.2, -0.2, -40), fov: 46 }; },
      incursion: (k) => { show('stars', 'a', 'b', 'light'); const c = ease(k / 0.8), gap = mix(1.9, 1.02, c); pair(gap, c * c * 1.1, Math.max(0, (k - 0.55) / 0.45) * 0.85); size(flash, 1 + 5.5 * ease((k - 0.45) / 0.55), 0.75 * ease((k - 0.4) / 0.6)); flash.position.set(0, 0, 0.9); return { eye: V(mix(1.6, 0.6, k), mix(1.0, 0.4, k), mix(7.0, 5.6, k)), look: V(0, 0, 0), fov: 36 }; },
      beyonders: (k) => { show('stars', 'beyond', 'a'); a.position.set(-1.2, -2.0, -2); a.rotation.set(0.3, 2 + this.clock * 0.02, 0.1); a.scale.setScalar(1); lit(A, V(0.1, 0.5, -1), V(0, 0, 1), 0, 0, 0.8); white.position.set(0, 6, -60); white.material.uniforms.uA!.value = ease(k * 2.2); white.material.uniforms.uPull!.value = 0; return { eye: V(mix(-1.4, 0.4, k), mix(-1.5, -1.0, k), 4.2), look: V(0, 1.9, -20), fov: 46 }; },
      reece: (k, t) => { show('stars', 'men'); mu.uWarm.value = ease((k - 0.45) / 0.35); return { eye: V(0.9 + 0.3 * Math.sin(t * 0.15), 0.55, mix(5.4, 3.4, k)), look: V(mix(0.1, -0.5, k), 0.05, -8), fov: 44 }; },
      last_two: (k) => { show('stars', 'a', 'b', 'fight'); pair(mix(2.9, 2.2, k), 0.12 + 0.2 * k, 0); fight.material.uniforms.uA!.value = ease((k - 0.15) * 3); fight.scale.setScalar(1.5); return { eye: V(mix(-3.0, 2.0, ease(k)), 0.8, 8.0), look: V(0, 0, 0), fov: 36 }; },
      rafts: (k, t) => { show('stars', 'a', 'b', 'one', 'two', 'key', 'light'); pair(1.75, 0.5, 0.10); size(flash, 3, 0.16); flash.position.set(0, 0, -0.4); one.position.set(mix(-0.55, 0.42, k), mix(0.10, 0.34, k), mix(5.6, 6.1, k)); one.rotation.set(0.25 + 0.04 * Math.sin(t * 0.7), 0.42, 0.20); two.position.set(mix(0.9, 1.9, k), mix(-0.30, -0.62, k), mix(2.9, 3.4, k)); two.rotation.set(-0.2, -0.1, -0.35); sun.position.copy(SUN); hot.visible = true; hot.position.set(0, 0, 0); hot.intensity = 5; return { eye: V(mix(-0.1, 0.36, k), mix(0.28, 0.42, k), 7.15), look: V(mix(0.0, 0.5, k), mix(0.08, 0.2, k), 3), fov: 42 }; },
      collide: (k) => { show('stars', 'a', 'b', 'light', 'dust', 'one', 'two', 'key'); const c = ease(k / 0.45), burst = ease((k - 0.34) / 0.34), fade = ease((k - 0.62) / 0.38); pair(mix(1.6, 0.72, c), 1 + c, 0.2 + 0.8 * c, 1 - ease((k - 0.50) / 0.2)); a.visible = b.visible = k < 0.72; size(flash, mix(2.5, 30, burst), mix(0.35, 0.92, burst) * (1 - fade * 0.93)); flash.position.set(0, 0, 1.2); dust.material.uniforms.uK!.value = Math.max(0, k - 0.38) * 1.7; dust.material.uniforms.uA!.value = burst * (1 - 0.55 * fade); one.position.set(-1.7 - 0.5 * k, 1.0 + 0.3 * k, 6.6 + 1.0 * k); one.rotation.set(0.1, 2.3, 0.35); two.position.set(2.2 + 0.7 * k, -0.9 - 0.2 * k, 6.0 + 1.0 * k); two.rotation.set(0.2, -0.75, -0.3); sun.position.set(0, 0, -1); return { eye: V(0.3, 0.3, 9.6 + 1.2 * k), look: V(0, 0, 0), fov: 36 }; },
      doom: (k, t) => { show('stars', 'beyond', 'green', 'gold', 'pale'); white.position.set(0, 4, -52); white.material.uniforms.uA!.value = 0.9; white.material.uniforms.uPull!.value = 0; green.position.set(0, -0.15 + 0.03 * Math.sin(t), 0); gold.position.set(-0.75, -0.42 + 0.03 * Math.sin(t * 1.2 + 1), 0.3); pale.position.set(0.72, -0.46 + 0.03 * Math.sin(t * 1.1 + 2), 0.35); size(green, 1.9, ease(k * 3)); size(gold, 0.75, ease(k * 3 - 1) * 0.8); size(pale, 0.7, ease(k * 3 - 1.4) * 0.7); return { eye: V(mix(0.9, -0.2, k), mix(-0.35, -0.1, k), mix(7.0, 5.2, k)), look: V(0, 0.55, -6), fov: 42 }; },
      power: (k) => { show('stars', 'beyond', 'green', 'drain'); white.material.uniforms.uPull!.value = ease(k * 1.15); white.material.uniforms.uA!.value = 0.9; green.position.set(0, 0, 0); size(green, 2 + 6.5 * ease((k - 0.1) / 0.8), 0.9); drain.material.uniforms.uA!.value = ease(k * 4) * (1 - ease((k - 0.85) / 0.15) * 0.7); return { eye: V(mix(-0.8, 0.5, k), 0.4, mix(5.6, 9.4, ease(k))), look: V(0, 0.2, -4), fov: 42 }; },
      pieces: (k) => { show('stars', 'shards', 'green'); const j = ease(k * 1.22), y = 0.9 - 0.9 * (1 - k); shards.material.uniforms.uK!.value = j; shards.rotation.set(0.22, y, 0); green.position.set(0, 0, 0); size(green, 2.6 * (1 - j * 0.85), 0.75 * (1 - ease((k - 0.45) / 0.3))); return { eye: V(0, mix(0.9, 0, k), mix(8.6, planet.home() * 1.02, ease(k))), look: V(0, 0, 0), fov: 32 }; },
      sun: (k, t, dt) => { show('world', 'stars', 'sun'); const s = ease((k - 0.42) / 0.5), an = mix(2.8, 1.16, s); at.set(-Math.sin(an) * 0.9, 0.36, Math.cos(an)).normalize(); planet.pose(dt, 0.9 + t * 0.012, 0.22, at); star.position.copy(at).multiplyScalar(1.95); size(star, 0.7 + 2.2 * s, ease((k - 0.38) / 0.22)); return { ...HOME(), eye: V(0, 0.1, planet.home() * mix(0.82, 1.12, k)) }; },
      rule: (k, t, dt) => { show('world', 'stars'); if (t - dt <= 0 && !calm) planet.pulse(DOOMSTADT); planet.pose(dt, 0.95 + t * 0.05, 0.34, V(-0.62, 0.42, 0.66)); return { eye: V(mix(0.5, 0, k), 0.05, planet.home() * mix(0.80, 0.62, ease(k))), look: V(0, mix(0, 0.12, k), 0), fov: 32 }; },
      forget: (k, t, dt) => { show('world', 'stars', 'many'); many.material.uniforms.uGone!.value = 0.2 + 0.8 * ease(k * 1.1); many.position.set(0, 0, -14); planet.pose(dt, 1.5 + t * 0.04, 0.2, V(-0.62, 0.42, 0.66)); return { eye: V(mix(-1.0, -0.3, k), 0.2, planet.home() * 1.25), look: V(0, 0, 0), fov: 40 }; },
      wake: (k, t, dt) => { show('world', 'stars', 'mark1', 'mark2'); const m = ease((k - 0.42) / 0.5), u = planet.front(UTOPOLIS), e = planet.front(EYE); planet.pose(dt, mix(u.yaw, nearestTurn(u.yaw, e.yaw), m), mix(u.pitch * 0.7, e.pitch * 0.7, m), V(-0.93, 0.36, 0.02)); for (const [g, n, from] of [[l1, UTOPOLIS, 0.05], [l2, EYE, 0.72]] as const) { planet.where(n, at); g.position.copy(at).multiplyScalar(1.03); size(g, 0.55, ease((k - from) / 0.15) * ease((at.z - 0.05) / 0.3) * (0.8 + 0.2 * Math.sin(t * 2.2))); } return { eye: V(0, 0, planet.home() * 0.72), look: V(0, 0, 0), fov: 32 }; },
      begin: (k, _t, dt) => { show('world', 'stars'); const f = planet.front(EYE), g = planet.turned, e = ease(k * 1.15); planet.pose(dt, mix(f.yaw, nearestTurn(f.yaw, g.yaw), e), mix(f.pitch * 0.7, g.pitch, e), V(mix(-0.93, -0.8, e), mix(0.36, 0.5, e), mix(0.02, 0.1, e))); const h = HOME(); h.eye.z = mix(planet.home() * 0.72, g.far, e); return h; },
    };
  }
  get pictures(): string[] { return Object.keys(this.shots); }
  cut(shot: string): void { if (!this.shots[shot]) throw new Error(`No picture for ${shot} in recap.ts`); this.shot = shot; this.things.many!.position.set(0, 0, 0); }
  /** Draws one instant. `k` is 0 to 1 through the shot, `t` its seconds. */
  draw(r: THREE.WebGLRenderer, k: number, t: number, dt: number, aspect: number): void {
    this.clock += this.calm ? 0 : dt; for (const u of this.times) u.value = this.clock;
    const v = this.shots[this.shot]!(this.calm ? 0.85 : k, t, dt), c = this.camera, px = r.domElement.height / 2 / Math.tan((v.fov * Math.PI) / 360);
    // a tall screen steps back, so the same things still fit side by side
    const wide = Math.max(1, 1.18 / aspect), back = this.world || this.shot === 'pieces' ? 1 : Math.min(2.1, wide);
    c.aspect = aspect; c.fov = Math.min(74, (Math.atan(Math.tan((v.fov * Math.PI) / 360) * back) * 360) / Math.PI); c.position.copy(v.eye); c.lookAt(v.look); c.updateProjectionMatrix();
    this.scene.traverse((o) => { const u = ((o as THREE.Mesh).material as THREE.ShaderMaterial | undefined)?.uniforms; if (u?.uPx) u.uPx.value = px; });
    this.things.stars!.position.copy(c.position);
    r.setRenderTarget(null); r.clear();
    if (this.world) { r.render(this.planet.scene, c); r.clearDepth(); this.shade(true); r.render(this.scene, c); this.shade(false); } else r.render(this.scene, c);
  }
  /** Things behind the planet are hidden by it, though it is drawn in a scene of its own. */
  private readonly mask = new THREE.Mesh(new THREE.SphereGeometry(0.995, 96, 64), new THREE.MeshBasicMaterial({ colorWrite: false }));
  private shade(on: boolean): void { if (!this.mask.parent) { this.mask.renderOrder = -5; this.scene.add(this.mask); } this.mask.visible = on; }
  dispose(): void {
    this.scene.traverse((o) => { const m = o as THREE.Mesh; m.geometry?.dispose(); const x = m.material as THREE.Material | THREE.Material[] | undefined; for (const y of Array.isArray(x) ? x : x ? [x] : []) y.dispose(); });
    for (const t of this.own) t.dispose();
  }
}
