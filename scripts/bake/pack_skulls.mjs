// Joins the two skulls of the wall in the Barrens into one small file, each near and light. node scripts/bake/pack_skulls.mjs
import { Document, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { meshopt, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import { statSync } from 'node:fs';
import sharp from 'sharp';
await MeshoptEncoder.ready; await MeshoptDecoder.ready; await MeshoptSimplifier.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const RAW = 'scripts/bake/raw/cast/', OUT = 'public/assets/models/skulls.glb', PX = { col: 512, nrm: 512, orm: 256 }, LIGHT = 190;
const out = new Document(), buf = out.createBuffer(), scene = out.createScene();
for (const [k, n] of ['skull', 'skull_old'].entries()) {
  const doc = await io.read(`${RAW}${n}/${n}.glb`); await doc.transform(weld());
  const prim = doc.getRoot().listNodes().find((x) => x.getMesh()).getMesh().listPrimitives()[0], src = prim.getMaterial(), mat = out.createMaterial(`skull${k}`);
  const pic = async (t, kind) => out.createTexture(`${kind}${k}`).setMimeType('image/webp').setImage(await sharp(t.getImage()).resize(PX[kind], PX[kind], { kernel: 'lanczos3' }).webp({ quality: kind === 'nrm' ? 84 : 80 }).toBuffer());
  mat.setBaseColorTexture(await pic(src.getBaseColorTexture(), 'col')).setNormalTexture(await pic(src.getNormalTexture(), 'nrm')).setMetallicRoughnessTexture(await pic(src.getMetallicRoughnessTexture(), 'orm'));
  const at = {}; for (const [name, type] of [['POSITION', 'VEC3'], ['NORMAL', 'VEC3'], ['TEXCOORD_0', 'VEC2']]) at[name] = out.createAccessor().setType(type).setArray(prim.getAttribute(name).getArray().slice()).setBuffer(buf);
  const P = at.POSITION.getArray(), N = at.NORMAL.getArray(), T = at.TEXCOORD_0.getArray(), c = P.length / 3, near = Uint32Array.from(prim.getIndices().getArray()), attr = new Float32Array(c * 5);
  for (let i = 0; i < c; i++) { attr.set(N.subarray(i * 3, i * 3 + 3), i * 5); attr.set(T.subarray(i * 2, i * 2 + 2), i * 5 + 3); }
  const [light, err] = MeshoptSimplifier.simplifyWithAttributes(near, P, 3, attr, 5, [0.3, 0.3, 0.3, 0.4, 0.4], new Uint8Array(c), LIGHT * 3, 0.5, ['Permissive', 'Prune']);
  for (const [name, idx] of [[`skull${k}`, near], [`skull${k}_lo`, light]]) {
    const p = out.createPrimitive().setMaterial(mat).setIndices(out.createAccessor().setType('SCALAR').setArray(idx).setBuffer(buf)); for (const [q, a] of Object.entries(at)) p.setAttribute(q, a);
    scene.addChild(out.createNode(name).setMesh(out.createMesh(name).addPrimitive(p)));
  }
  console.log(n, near.length / 3, light.length / 3, 'triangles, error', err.toFixed(3));
}
await out.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 14 }));
await io.write(OUT, out);
console.log(OUT, Math.round(statSync(OUT).size / 1024), 'KB');
