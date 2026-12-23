// How the pictures of one place are kept: the distances, a small preview and six pictures in one file, see src/views/pano.ts. Used by render.mjs.
import sharp from 'sharp'; import { createHash } from 'node:crypto'; import { mkdirSync, readdirSync, rmSync, writeFileSync } from 'node:fs';

/** In the order in which they are needed: front, right, left, up, down, back (ORDER in src/views/pano.ts). */
export const ORDER = [0, 1, 3, 4, 5, 2], SIGN = 0x32575645, GRID = 64;
/** The sky and the ground at one's feet are looked at least: they get by with less. */
const LESS = [0, 0, 0, 0, 5, 9];

const raw = (b, n) => sharp(b, { raw: { width: n, height: n, channels: 4 } }).removeAlpha(), none = Buffer.alloc(0);
const kinds = {
  avif: (s, q) => s.avif({ quality: q, effort: 5, chromaSubsampling: '4:2:0' }),
  webp: (s, q) => s.webp({ quality: q, effort: 6, smartSubsample: true, smartDeblock: q < 30 }),
};
/** Mean of 1 / distance → one byte: 256 steps from half a metre to two kilometres. */
export function distances(f32) { const v = new Float32Array(f32.buffer.slice(f32.byteOffset, f32.byteOffset + f32.byteLength)), out = Buffer.alloc(v.length); for (let i = 0; i < v.length; i++) out[i] = Math.round(Math.max(0, Math.min(255, (Math.log2(1 / Math.max(v[i], 1e-6) / 0.5) / 12) * 255))); return out; }
/** A third of the room: only how far each number is from what its neighbours suggest. `loosen` in src/views/pano.ts is the way back, step for step. */
export function squeeze(d, G = GRID) {
  const out = [], mean = [96, 96, 96, 96]; let acc = 0, n = 0; const put = (v, k) => { for (let i = k - 1; i >= 0; i--) { acc = (acc << 1) | ((v >> i) & 1); if (++n === 8) { out.push(acc); acc = n = 0; } } };
  for (let i = 0; i < d.length; i++) {
    const x = i % G, y = ((i / G) | 0) % G, a = x ? d[i - 1] : y ? d[i - G] : 128, b = y ? d[i - G] : a, c = x && y ? d[i - G - 1] : b, p = c >= Math.max(a, b) ? Math.min(a, b) : c <= Math.min(a, b) ? Math.max(a, b) : a + b - c, q = Math.min(3, (Math.abs(a - c) + Math.abs(b - c)) >> 3), k = Math.min(7, 31 - Math.clz32(Math.max(1, (mean[q] * 11) >> 8)));
    let e = (d[i] - p) & 255; if (e > 127) e -= 256; const z = e < 0 ? -2 * e - 1 : 2 * e, h = z >> k; for (let j = 0; j < Math.min(12, h); j++) put(1, 1); if (h < 12) { put(0, 1); put(z & ((1 << k) - 1), k); } else put(z, 8); mean[q] += ((z << 4) - mean[q]) >> 3;
  }
  if (n) put(0, 8 - n); return Buffer.from(out);
}
const join = (far, small, l) => { const parts = [squeeze(far), small, ...l], head = Buffer.alloc(36); head.writeUInt32LE(SIGN, 0); parts.forEach((b, i) => head.writeUInt32LE(b.length, 4 + i * 4)); return Buffer.concat([head, ...parts]); };
/** `faces`: raw RGBA of the six pictures. Returns the bytes of the file. */
export const pack = async (faces, n, far, kind, quality) => join(far, none, await Promise.all(ORDER.map((f) => kinds[kind](raw(faces[f], n), quality - LESS[f]).toBuffer())));
/** One place of the net. Sky and ground are smaller than the four sides, and the quality follows from the room there is: a wood takes twice as much as a street. */
export async function packPlace(faces, n, far, room) {
  const small = await sheet(faces, n, 128, 42); let best = null;
  for (const q of [30, 27, 24, 21, 18, 15]) { const l = await Promise.all(ORDER.map((f) => (f < 4 ? kinds.webp(raw(faces[f], n), q) : kinds.webp(raw(faces[f], n).resize(Math.round(n * 0.75), null, { kernel: 'lanczos3' }), q - 2)).toBuffer())); best = { q, bytes: join(far, small, l) }; if (best.bytes.length <= room) break; } return best;
}
/** The four sides once more, twice as fine, for whoever has a large screen and a quick line. In AVIF alone, at half the bytes WebP would need: a browser that does not know it keeps the pictures it has. */
export async function packSharp(faces, n, room) {
  const at = async (q) => join(none, none, await Promise.all(ORDER.map((f) => (f < 4 ? raw(faces[f], n).avif({ quality: q, effort: 4, chromaSubsampling: '4:2:0' }).toBuffer() : none)))); let q = 26, bytes = await at(q);
  if (bytes.length > room) bytes = await at((q = Math.max(12, Math.round(q - 17 * Math.log2(bytes.length / room))))); return { q, bytes };
}
/** Six small pictures in one, three over three, for the first moment. Each has a margin of four pixels in its own colours: without it the blue of the sky ran into the edge of its neighbour. `View.sheet` cuts it off. */
export async function sheet(faces, n, size, quality) {
  const M = 4, S = size + 2 * M, l = await Promise.all(faces.map((b) => raw(b, n).resize(size, size, { kernel: 'lanczos3' }).png().toBuffer().then((p) => sharp(p).extend({ top: M, bottom: M, left: M, right: M, extendWith: 'copy' }).png().toBuffer())));
  return sharp({ create: { width: S * 3, height: S * 2, channels: 3, background: '#000' } }).composite(l.map((input, f) => ({ input, left: (f % 3) * S, top: Math.floor(f / 3) * S }))).webp({ quality, effort: 6, smartSubsample: true }).toBuffer();
}
/** A few bytes for the page itself: what stands there before anything else has arrived. */
export const blur = async (face, n) => `data:image/webp;base64,${(await raw(face, n).resize(32, 32).webp({ quality: 45, effort: 6 }).toBuffer()).toString('base64')}`;

/** Files with the hash of their content in the name: a browser may keep them for ever. Old ones of the same place go when everything is written. */
export class Store {
  constructor(dir) { this.dir = dir; this.now = new Map(); }
  add(name, ext, data) { const file = `${name}.${createHash('sha256').update(data).digest('base64url').replace(/[-_]/g, 'x').slice(0, 8)}.${ext}`; this.now.set(file, data); return file; }
  /** `mine`: does a file that lies there belong to what has just been made? */
  write(mine) { mkdirSync(this.dir, { recursive: true }); for (const [f, b] of this.now) writeFileSync(`${this.dir}/${f}`, b); for (const f of readdirSync(this.dir)) if (!this.now.has(f) && mine(f)) rmSync(`${this.dir}/${f}`); let sum = 0; for (const b of this.now.values()) sum += b.length; return { files: this.now.size, bytes: sum }; }
}
