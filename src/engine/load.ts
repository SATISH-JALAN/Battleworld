import * as THREE from 'three';

/** Counts finished files so the screen can show real progress. */
export class Progress {
  private done = 0;
  private total = 0;
  constructor(private readonly onChange: (share: number) => void = () => {}) {}
  async track<T>(p: Promise<T>): Promise<T> {
    this.total++;
    const v = await p;
    this.done++;
    this.onChange(this.done / this.total);
    return v;
  }
}

/** Lets the screen draw a frame, so long work never freezes it. Goes on by itself when the page is hidden and draws nothing. */
export const breathe = (): Promise<void> => new Promise((ok) => { const late = setTimeout(ok, 150); requestAnimationFrame(() => { clearTimeout(late); setTimeout(ok); }); });

export async function getJson<T>(url: string): Promise<T> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url} answered ${r.status}`);
  return (await r.json()) as T;
}

export async function getImage(url: string): Promise<HTMLImageElement> {
  const i = new Image();
  i.decoding = 'async';
  i.src = url;
  await i.decode().catch(() => { throw new Error(`${url} did not load`); });
  return i;
}

export function toTexture(image: HTMLImageElement, o: { srgb?: boolean; repeat?: boolean; mip?: boolean; flip?: boolean } = {}): THREE.Texture {
  const t = new THREE.Texture(image);
  t.flipY = o.flip ?? false;
  if (o.srgb) t.colorSpace = THREE.SRGBColorSpace;
  if (o.repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.generateMipmaps = o.mip ?? true;
  t.minFilter = t.generateMipmaps ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter;
  t.anisotropy = 4;
  t.needsUpdate = true;
  return t;
}

/** Same-size pictures stacked into one texture, so the ground needs only two texture slots. */
export async function toArrayTexture(images: HTMLImageElement[], size: number, srgb: boolean): Promise<THREE.DataArrayTexture> {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d', { willReadFrequently: true })!;
  const all = new Uint8Array(size * size * 4 * images.length);
  for (const [i, im] of images.entries()) {
    g.drawImage(im, 0, 0, size, size);
    all.set(g.getImageData(0, 0, size, size).data, i * size * size * 4);
    await breathe();
  }
  const t = new THREE.DataArrayTexture(all, size, size, images.length);
  t.format = THREE.RGBAFormat;
  t.type = THREE.UnsignedByteType;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 6;
  t.needsUpdate = true;
  return t;
}

/** Undoes the packing in scripts/bake/terrain.py: gzip, split bytes, small signed steps. */
export async function getHeights(url: string, n: number, lo: number, hi: number): Promise<Float32Array> {
  const r = await fetch(url);
  if (!r.ok || !r.body) throw new Error(`${url} answered ${r.status}`);
  const b = new Uint8Array(await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
  return unpackHeights(b, n, lo, hi);
}

export function unpackHeights(b: Uint8Array, n: number, lo: number, hi: number): Float32Array {
  const c = n * n;
  if (b.length !== c * 2) throw new Error('Height file has the wrong size');
  const out = new Float32Array(c);
  const k = (hi - lo) / 65535;
  let row = 0;
  for (let j = 0; j < n; j++) {
    let v = 0;
    for (let i = 0; i < n; i++) {
      const p = j * n + i;
      const z = b[p]! | (b[c + p]! << 8);
      const d = (z >>> 1) ^ -(z & 1);
      if (i === 0) { row += d; v = row; } else v += d;
      out[p] = lo + v * k;
    }
  }
  return out;
}

/** Frees everything a scene put on the graphics card. */
export function disposeTree(root: THREE.Object3D): void {
  const seen = new Set<unknown>();
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (m.geometry && !seen.has(m.geometry)) { seen.add(m.geometry); m.geometry.dispose(); }
    for (const mat of m.material ? (Array.isArray(m.material) ? m.material : [m.material]) : []) {
      if (!seen.has(mat)) { seen.add(mat); mat.dispose(); }
    }
    if ((o as THREE.InstancedMesh).isInstancedMesh) (o as THREE.InstancedMesh).dispose();
    // three keeps each skeleton's bone positions in a texture of its own
    if ((o as THREE.SkinnedMesh).isSkinnedMesh) (o as THREE.SkinnedMesh).skeleton.dispose();
  });
}
