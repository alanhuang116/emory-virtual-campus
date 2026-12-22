#!/usr/bin/env node
// Reduce a mesh to several triangle counts with meshoptimizer; called by tools/props/solid.py.
//   node simplify.mjs in.bin out.bin     in: u32 nv, ni, nt, na | f32 pos[nv*3] | f32 attr[nv*na] | f32 weight[na] | u32 idx[ni] | nt * (f32 triangles, f32 max error, f32 lockBorder) | nt * u8 fixed[nv]
//   out: per target u32 count then u32 idx[count]
import { readFileSync, writeFileSync } from 'node:fs';
import { MeshoptSimplifier as S } from 'meshoptimizer';
await S.ready; const b = readFileSync(process.argv[2]), a = b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), [nv, ni, nt, na] = new Uint32Array(a, 0, 4); let o = 16;
const f = (n) => { const r = new Float32Array(a, o, n); o += n * 4; return r; }, pos = f(nv * 3), attr = f(nv * na), w = Array.from(f(na)), idx = new Uint32Array(a, o, ni); o += ni * 4; const T = f(nt * 3), out = [], fixed = Array.from({ length: nt }, (_, i) => new Uint8Array(a, o + i * nv, nv));
let src = idx; for (let i = 0; i < nt; i++) {
  const [n, e, lock] = T.subarray(i * 3, i * 3 + 3), flags = ['ErrorAbsolute', 'Prune']; if (lock) flags.push('LockBorder');
  let [r] = S.simplifyWithAttributes(src, pos, 3, attr, na, w, fixed[i], Math.round(n) * 3, e, flags); if (r.length > n * 3 * 1.35) { const [q] = S.simplifyWithAttributes(src, pos, 3, attr, na, w.map((x) => x * 0.25), fixed[i], Math.round(n) * 3, e * 4, [...flags, 'Permissive']); if (q.length < r.length) r = q; }
  out.push(new Uint32Array([r.length]), new Uint32Array(r)); src = r;
}
writeFileSync(process.argv[3], Buffer.concat(out.map((x) => Buffer.from(x.buffer, x.byteOffset, x.byteLength))));
