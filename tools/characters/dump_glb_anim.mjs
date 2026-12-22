#!/usr/bin/env node
// Animation GLB (meshopt-compressed) → plain JSON with node names, parents, rest transforms and sampled tracks, for build_anim.py.
//   node tools/characters/dump_glb_anim.mjs in.glb… (writes .cache/work/characters/m2m/<name>.json)
import { mkdirSync, writeFileSync } from 'node:fs';
import { basename, dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..'), out = join(root, '.cache/work/characters/m2m'); mkdirSync(out, { recursive: true });
await MeshoptDecoder.ready; const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
for (const f of process.argv.slice(2)) {
  const doc = await io.read(f), nodes = doc.getRoot().listNodes(), id = new Map(nodes.map((n, i) => [n, i])), parent = nodes.map(() => -1);
  nodes.forEach((n, i) => n.listChildren().forEach((c) => (parent[id.get(c)] = i)));
  const tracks = []; let end = 0;
  for (const a of doc.getRoot().listAnimations()) for (const c of a.listChannels()) {
    const s = c.getSampler(), t = s.getInput(), v = s.getOutput(), n = t.getCount(), w = v.getElementSize(), T = [], V = []; for (let i = 0; i < n; i++) { T.push(t.getElement(i, [])[0]); V.push(v.getElement(i, new Array(w).fill(0))); } end = Math.max(end, T[n - 1]);
    tracks.push({ node: id.get(c.getTargetNode()), path: c.getTargetPath(), interpolation: s.getInterpolation(), times: T, values: V });
  }
  const o = { nodes: nodes.map((n, i) => ({ name: n.getName(), parent: parent[i], t: n.getTranslation(), r: n.getRotation(), s: n.getScale() })), tracks, end };
  writeFileSync(join(out, basename(f, '.glb') + '.json'), JSON.stringify(o)); console.log(basename(f), nodes.length, 'nodes', tracks.length, 'tracks', end.toFixed(2), 's');
}
