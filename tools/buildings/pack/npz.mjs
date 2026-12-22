// Minimal reader for numpy .npz archives (no pickles): name → { data: TypedArray, shape } or a string for unicode scalars.
import { readFileSync } from 'node:fs';
import { unzipSync } from 'fflate';
const T = { '<f4': Float32Array, '<f8': Float64Array, '|u1': Uint8Array, '<u2': Uint16Array, '<u4': Uint32Array, '<i2': Int16Array, '<i4': Int32Array, '|i1': Int8Array };

function npy(b) {
  if (b[0] !== 0x93 || b[1] !== 0x4e) throw new Error('not a .npy member'); const v = b[6], d = new DataView(b.buffer, b.byteOffset, b.byteLength), hl = v >= 2 ? d.getUint32(8, true) : d.getUint16(8, true), o = v >= 2 ? 12 : 10;
  const h = Buffer.from(b.subarray(o, o + hl)).toString('latin1'), descr = /'descr':\s*'([^']+)'/.exec(h)?.[1], shape = (/'shape':\s*\(([^)]*)\)/.exec(h)?.[1] ?? '').split(',').map((s) => s.trim()).filter(Boolean).map(Number), body = b.subarray(o + hl);
  if (/'fortran_order':\s*True/.test(h)) throw new Error('Fortran order is not supported');
  if (descr?.startsWith('<U')) { let s = ''; for (let i = 0; i + 3 < body.length; i += 4) { const c = body[i] | body[i + 1] << 8 | body[i + 2] << 16; if (c) s += String.fromCodePoint(c); } return s; }
  if (descr?.startsWith('|S')) return Buffer.from(body).toString('utf8').replace(/\0+$/, '');
  if (descr === '<i8') { const n = body.length / 8, dv = new DataView(body.buffer, body.byteOffset, body.byteLength), a = new Float64Array(n); for (let i = 0; i < n; i++) a[i] = Number(dv.getBigInt64(i * 8, true)); return { data: a, shape }; }
  const C = T[descr]; if (!C) throw new Error(`unsupported array type ${descr}`); return { data: new C(body.slice().buffer), shape };
}
export function readNpz(path) { const z = unzipSync(new Uint8Array(readFileSync(path))), o = {}; for (const [k, v] of Object.entries(z)) o[k.replace(/\.npy$/, '')] = npy(v); return o; }
