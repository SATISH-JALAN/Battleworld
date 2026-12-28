// Shrinks the props Blender exported, in place. Already packed files are skipped. People and creatures have their own: pack_people.mjs. node scripts/bake/pack_models.mjs
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { meshopt } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { readdirSync, statSync } from 'node:fs';
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder }), dir = 'public/assets/models/';
const files = readdirSync(dir).filter((x) => x.endsWith('.glb') && x !== 'figure.glb');
for (const f of files) {
  const doc = await io.read(dir + f), before = statSync(dir + f).size;
  if (doc.getRoot().listExtensionsUsed().some((e) => e.extensionName === 'EXT_meshopt_compression')) { console.log(f, 'already packed'); continue; }
  await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 12, quantizeColor: 8 }));
  await io.write(dir + f, doc);
  console.log(f, Math.round(before / 1024), '->', Math.round(statSync(dir + f).size / 1024), 'KB');
}
