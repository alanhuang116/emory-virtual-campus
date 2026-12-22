import { STREAMS, toCampus } from './format.ts';

/**
 * Shipping form of a page of building geometry (written by tools/buildings/pack, inflated by whoever fetches it), little endian:
 *   u32 vertices, u32 indices, u32 flags (1 = positions only), u32 byte planes of the index | number of frames << 8
 *   frames, one per building: u32 first vertex, f32 cos, sin, x, y, z (format.ts, Frame); positions and normals are relative to them
 *   vertex streams of format.ts: for each byte of the number, for each component, one plane with the differences from vertex to vertex (zigzag)
 *   indices: distance below the next vertex that has not been used yet, in byte planes
 */
export interface PageData { vertices: number; aPos: Uint16Array; aUv?: Uint16Array; aNrm?: Int16Array; aEm?: Uint8Array; index: Uint16Array | Uint32Array }

function undelta16(b: Uint8Array, at: number, n: number, k: number): Uint16Array {
  const o = new Uint16Array(n * k);
  for (let c = 0; c < k; c++) { let p = 0, lo = at + c * n, hi = at + (k + c) * n, q = c; for (let i = 0; i < n; i++, q += k) { const z = b[lo++] | b[hi++] << 8; p = (p + ((z >>> 1) ^ -(z & 1))) & 65535; o[q] = p; } }
  return o;
}
function undelta8(b: Uint8Array, at: number, n: number, k: number): Uint8Array {
  const o = new Uint8Array(n * k); for (let c = 0; c < k; c++) { let p = 0, r = at + c * n, q = c; for (let i = 0; i < n; i++, q += k) { p = (p + b[r++]) & 255; o[q] = p; } } return o;
}
export function decodePage(buf: ArrayBuffer): PageData {
  const [vertices, indices, flags, info] = new Uint32Array(buf, 0, 4), planes = info & 255, frames = info >>> 8, b = new Uint8Array(buf, 16 + frames * 24), out: Record<string, unknown> = { vertices }; let at = 0;
  for (const [name, k, bytes] of flags & 1 ? STREAMS.slice(0, 1) : STREAMS) { const a = bytes === 2 ? undelta16(b, at, vertices, k) : undelta8(b, at, vertices, k); out[name] = name === 'aNrm' ? new Int16Array(a.buffer) : a; at += vertices * k * bytes; }
  const u = new Uint32Array(buf, 16, frames * 6), f = new Float32Array(buf, 16, frames * 6);
  for (let i = 0; i < frames; i++) { const o = i * 6; toCampus({ start: u[o], cos: f[o + 1], sin: f[o + 2], x: f[o + 3], y: f[o + 4], z: f[o + 5] }, i + 1 < frames ? u[o + 6] : vertices, out.aPos as Uint16Array, out.aNrm as Int16Array | undefined); }
  const index = vertices > 65535 ? new Uint32Array(indices) : new Uint16Array(indices); let next = 0;
  for (let i = 0; i < indices; i++) { let c = 0; for (let p = 0; p < planes; p++) c |= b[at + p * indices + i] << (8 * p); index[i] = next - c; if (c === 0) next++; }
  out.index = index; return out as unknown as PageData;
}
