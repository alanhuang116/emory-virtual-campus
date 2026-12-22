#!/usr/bin/env node
// Mesh simplification for the Python tools (far.py).   node simplify.mjs in.bin out.bin
// in:  a file of common.save_pack with pos (n,3), attr (n,k), index (m,3); header: weights [k], targets [triangles …], flags [[…] per target], error
// out: the same kind of file with one index array t0, t1 … per target, and in the header the error each one ended with.
import { readFileSync, writeFileSync } from 'node:fs';
import { MeshoptSimplifier } from 'meshoptimizer';

await MeshoptSimplifier.ready; MeshoptSimplifier.useExperimentalFeatures = true;
const [src, dst] = process.argv.slice(2), b = readFileSync(src), n = b.readUInt32LE(0), h = JSON.parse(b.subarray(4, 4 + n).toString('utf8')), T = { float32: Float32Array, uint32: Uint32Array };
const get = (k) => { const a = h.arrays[k], C = T[a.type], len = a.shape.reduce((x, y) => x * y, 1), o = b.byteOffset + 4 + n + a.offset; return new C(b.buffer.slice(o, o + len * 4)); };
const pos = get('pos'), attr = get('attr'), index = get('index'), k = h.weights.length, out = {}, errors = []; let from = index;
for (const [i, t] of h.targets.entries()) {
  const [r, e] = MeshoptSimplifier.simplifyWithAttributes(h.chain ? from : index, pos, 3, attr, k, h.weights, null, t * 3, h.error ?? 1, h.flags[i]); out['t' + i] = r; errors.push(e); from = r;
}
const arrays = {}, blobs = []; let off = 0; for (const [name, a] of Object.entries(out)) { const c = Buffer.from(a.buffer, a.byteOffset, a.byteLength), pad = (8 - (c.length & 7)) & 7; arrays[name] = { type: 'uint32', shape: [a.length / 3, 3], offset: off }; blobs.push(c, Buffer.alloc(pad)); off += c.length + pad; }
let head = Buffer.from(JSON.stringify({ errors, arrays }), 'utf8'); head = Buffer.concat([head, Buffer.alloc((8 - ((head.length + 4) & 7)) & 7, 32)]); const len = Buffer.alloc(4); len.writeUInt32LE(head.length); writeFileSync(dst, Buffer.concat([len, head, ...blobs]));
