// Mesh simplification for the Python builders: node simplify.mjs in.bin out.bin  (called by geo.py, never by hand)
// in: u32 vertexCount, indexCount, attributes, targetTriangles, flags(1 lock border, 2 has vertex locks), f32 error, f32 weight[attributes], f32 xyz[], f32 attr[], [u8 lock[]], u32 index[]
import { readFileSync, writeFileSync } from 'node:fs';
import { MeshoptSimplifier as S } from 'meshoptimizer';
await S.ready; S.useExperimentalFeatures = true;
const b = readFileSync(process.argv[2]), d = b.buffer.slice(b.byteOffset, b.byteOffset + b.length), u = new Uint32Array(d, 0, 5), [nv, ni, na, target, flags] = u; let o = 20;
const take = (T, n) => { const r = new T(d.slice(o, o + n * T.BYTES_PER_ELEMENT)); o += n * T.BYTES_PER_ELEMENT; return r; };
const err = take(Float32Array, 1)[0], w = take(Float32Array, na), xyz = take(Float32Array, nv * 3), attr = take(Float32Array, nv * na), lock = flags & 2 ? take(Uint8Array, nv) : null; if (o % 4) o += 4 - (o % 4); const idx = take(Uint32Array, ni), f = flags & 1 ? ['LockBorder'] : [];
const [r, e] = na ? S.simplifyWithAttributes(idx, xyz, 3, attr, na, Array.from(w), lock, target * 3, err, f) : S.simplify(idx, xyz, 3, target * 3, err, f);
writeFileSync(process.argv[3], Buffer.from(r.buffer, r.byteOffset, r.byteLength)); console.log(`simplify ${ni / 3} -> ${r.length / 3} error ${e.toFixed(5)}`);
