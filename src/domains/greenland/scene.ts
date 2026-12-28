import * as THREE from 'three';
import { LIGHT, type Quality } from '../../config';
import { breathe, disposeTree, getHeights, getImage, getJson, toArrayTexture, toTexture, type Progress } from '../../engine/load';
import { farMesh, HeightField, LAYERS, TerrainMesh, terrainMaterial, type TerrainMeta, type Tile } from './terrain';
import { makeSky, makeWater } from './water';
import { makeUniforms, type WorldUniforms } from './world';

export interface Shared { u: WorldUniforms; field: HeightField; meta: TerrainMeta; splat: Uint8ClampedArray; splatSize: number; col: THREE.DataArrayTexture; nrm: THREE.DataArrayTexture; q: Quality; base: string }
/** Anything added on top of the bare land: plants, buildings, life. */
export interface Extra { object: THREE.Object3D; update?(dt: number, focus: THREE.Vector3, camera: THREE.PerspectiveCamera): void; dispose?(): void }

/** Greenland's land, water, sky and light. Extras are added in a second step so the ground can appear sooner. */
export class GreenlandScene {
  readonly scene = new THREE.Scene();
  readonly camera = new THREE.PerspectiveCamera(55, 1, 0.12, 9000);
  readonly extras: Extra[] = [];
  private readonly sun: THREE.DirectionalLight;
  private readonly terrain: TerrainMesh;
  private readonly lastFocus = new THREE.Vector3(1e9, 0, 0);
  private readonly own: { dispose(): void }[] = [];

  static async load(base: string, q: Quality, r: THREE.WebGLRenderer, progress: Progress): Promise<GreenlandScene> {
    const g = `${base}assets/greenland/`, t = `${base}assets/textures/`;
    const meta = await progress.track(getJson<TerrainMeta>(`${g}terrain.json`));
    const pics = (k: string): Promise<HTMLImageElement[]> => Promise.all(LAYERS.map((n) => progress.track(getImage(`${t}${n}_${k}.webp`))));
    const [h, far, ground, splat, sky, col, nrm] = await Promise.all([
      progress.track(getHeights(`${g}height.dat`, meta.n, meta.lo, meta.hi)), progress.track(getHeights(`${g}far.dat`, meta.farN, meta.lo, meta.hi)),
      progress.track(getImage(`${g}ground.webp`)), progress.track(getImage(`${g}splat.webp`)), progress.track(getImage(g + q.sky)), pics('c'), pics('n'),
    ]);
    const colours = await toArrayTexture(col, q.texture, true), slopes = await toArrayTexture(nrm, q.texture, false), field = new HeightField(h, meta.n, meta.half), tiles = await TerrainMesh.shape(field);
    const land = new GreenlandScene(base, q, meta, field, tiles, far, ground, splat, sky, colours, slopes);
    await breathe(); land.skylight(r); await breathe();
    return land;
  }

  readonly shared: Shared;
  private constructor(base: string, q: Quality, meta: TerrainMeta, field: HeightField, tiles: Tile[], far: Float32Array, ground: HTMLImageElement, splat: HTMLImageElement, sky: HTMLImageElement, col: THREE.DataArrayTexture, nrm: THREE.DataArrayTexture) {
    const sunDir = new THREE.Vector3().fromArray(meta.sun).normalize();
    const u = makeUniforms(meta.half, sunDir);
    u.uGround.value = toTexture(ground); u.uSky.value = toTexture(sky);
    u.uSky.value.wrapS = THREE.RepeatWrapping;
    const S = 1024, c = document.createElement('canvas');
    c.width = c.height = S;
    const g = c.getContext('2d', { willReadFrequently: true })!;
    g.drawImage(splat, 0, 0, S, S);
    const st = toTexture(splat);
    this.shared = { u, field, meta, splat: g.getImageData(0, 0, S, S).data, splatSize: S, col, nrm, q, base };
    const mat = terrainMaterial(u, st, this.shared.col, this.shared.nrm);
    this.terrain = new TerrainMesh(field, tiles, mat, q);
    const skyMesh = makeSky(u), water = makeWater(u, field, meta.farHalf);
    this.scene.add(this.terrain, farMesh(far, meta.farAxis, meta.half, mat), water, skyMesh);
    this.own.push(u.uGround.value, u.uSky.value, st, this.shared.col, this.shared.nrm, ...(water.userData.textures as THREE.Texture[]));

    this.sun = new THREE.DirectionalLight(new THREE.Color(...LIGHT.sunColor), LIGHT.sun);
    this.sun.castShadow = true;
    const s = this.sun.shadow, R = q.shadowRange;
    s.mapSize.set(q.shadow, q.shadow);
    s.camera.left = s.camera.bottom = -R; s.camera.right = s.camera.top = R; s.camera.near = 1; s.camera.far = 260;
    s.bias = -0.0003; s.normalBias = 0.06; s.radius = 2.5;
    this.scene.add(this.sun, this.sun.target);

  }
  /** The sky picture also lights the shaded side of everything. */
  private skylight(r: THREE.WebGLRenderer): void {
    const { u } = this.shared;
    const pm = new THREE.PMREMGenerator(r), envScene = new THREE.Scene();
    envScene.add(makeSky(u));
    const env = pm.fromScene(envScene, 0, 0.1, 100);
    this.scene.environment = env.texture; this.scene.environmentIntensity = LIGHT.ambient;
    pm.dispose(); disposeTree(envScene);
    this.own.push(env);
  }

  /** Changes the light and the air for a picture in the story. Without a mood everything is as it was. */
  mood(m: { sun?: string; strength?: number; sky?: number; haze?: number } = {}): void {
    if (m.sun) this.sun.color.set(m.sun); else this.sun.color.setRGB(...LIGHT.sunColor);
    this.sun.intensity = LIGHT.sun * (m.strength ?? 1); this.scene.environmentIntensity = LIGHT.ambient * (m.sky ?? 1); this.shared.u.uHaze.value.x = LIGHT.haze * (m.haze ?? 1);
  }
  add(e: Extra): void { this.extras.push(e); this.scene.add(e.object); }
  /** `focus` is what the visitor is looking at: detail and shadows gather there. */
  update(dt: number, focus: THREE.Vector3): void {
    this.shared.u.uTime.value += dt;
    const c = this.camera.position, high = Math.max(0, c.y - this.shared.field.at(c.x, c.z) - 60);
    if (this.lastFocus.distanceToSquared(c) > 9) { this.terrain.focus(c.x, c.z, high); this.lastFocus.copy(c); }
    // snap the shadow to its own pixels so edges do not crawl
    const texel = (2 * this.shared.q.shadowRange) / this.shared.q.shadow, d = this.shared.u.uSun.value;
    const right = new THREE.Vector3(0, 1, 0).cross(d).normalize(), up = d.clone().cross(right);
    const a = Math.round(focus.dot(right) / texel) * texel, b = Math.round(focus.dot(up) / texel) * texel;
    this.sun.target.position.set(0, 0, 0).addScaledVector(right, a).addScaledVector(up, b).addScaledVector(d, focus.dot(d));
    this.sun.position.copy(this.sun.target.position).addScaledVector(d, 130);
    for (const e of this.extras) e.update?.(dt, focus, this.camera);
  }
  dispose(): void {
    for (const e of this.extras) e.dispose?.();
    disposeTree(this.scene);
    this.sun.shadow.dispose();
    for (const o of this.own) o.dispose();
  }
}
