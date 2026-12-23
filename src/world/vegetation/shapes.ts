// The branches and boughs of every model, unpacked. tools/vegetation/pack_models.mjs writes them into shapes.bin.gz and uses this same file to check itself; it is three times smaller than the records that the shaders read,
// because a segment of wood only says where it ends: it begins where another one ended, and its direction, its place along the bark and its first shade follow from that.

export interface Shape { E: number; Y: number; card0: number; cards: number; wood0: number; tubes: number; ribbons: number }
/** Metres of one step of a place, and thickness: radius = R0 · 2^(q / RQ). */
export const STEP = 0.004, R0 = 0.002, RQ = 24;
/** Bytes of a segment: distance to the one that it begins at (2), flags, end (3 × 2), thickness of the end, shade of the end; of a card: segment that carries it at its end (2, all bits set = none), size, direction (2), turn round it, light side (2), shade (2), depth (2), sway. */
export const WOOD = 11, CARD = 13;
/** Flags of a segment. ON: it goes on in the line of the one before it. The other six bits of a beginning, if they are not 0: its luck in steps of 1/LUCK. */
export const TRUNK = 1, ON = 2, LUCK = 63;

type V3 = [number, number, number];
export const c16 = (x: number): number => Math.round(Math.min(1, Math.max(0, x)) * 65535), c8 = (x: number): number => Math.round(Math.min(1, Math.max(0, x)) * 255);
/** A direction of any length as two bytes, and back. */
export function oct(x: number, y: number, z: number): number { const s = 1 / (Math.abs(x) + Math.abs(y) + Math.abs(z) || 1); x *= s; z *= s; if (y < 0) { const a = (1 - Math.abs(z)) * (x < 0 ? -1 : 1); z = (1 - Math.abs(x)) * (z < 0 ? -1 : 1); x = a; } return c8(x * 0.5 + 0.5) | (c8(z * 0.5 + 0.5) << 8); }
export function unoct(v: number, o: V3 = [0, 0, 0]): V3 { let x = (v & 255) / 127.5 - 1, z = ((v >>> 8) & 255) / 127.5 - 1; const y = 1 - Math.abs(x) - Math.abs(z), t = Math.max(-y, 0); x += x >= 0 ? -t : t; z += z >= 0 ? -t : t; const l = 1 / Math.sqrt(x * x + y * y + z * z); o[0] = x * l; o[1] = y * l; o[2] = z * l; return o; }
/** Two directions square to d and to each other, from which the turn of a card is counted. */
export function frame(d: V3, u: V3 = [0, 0, 0], v: V3 = [0, 0, 0]): [V3, V3] {
  if (Math.abs(d[1]) < 0.8) { const l = 1 / Math.sqrt(d[0] * d[0] + d[2] * d[2]); u[0] = d[2] * l; u[1] = 0; u[2] = -d[0] * l; } else { const l = 1 / Math.sqrt(d[1] * d[1] + d[2] * d[2]); u[0] = 0; u[1] = -d[2] * l; u[2] = d[1] * l; }
  v[0] = d[1] * u[2] - d[2] * u[1]; v[1] = d[2] * u[0] - d[0] * u[2]; v[2] = d[0] * u[1] - d[1] * u[0]; return [u, v];
}
/** A number between 0 and 1 that hangs on i alone. */
const dice = (i: number): number => { let h = Math.imul(i ^ 0x5bd1e995, 0x9e3779b1); h = Math.imul(h ^ (h >>> 15), 0x85ebca6b); h ^= h >>> 13; return (Math.imul(h, 0xc2b2ae35) >>> 8) / 16777216; };

/**
 * Eight words for each card and each segment of wood, as src/world/vegetation/shaders.ts reads them. `ends`: called with every finished model, so that the work can be spread over several frames.
 * File: u32 numbers of shoots, of free beginnings and of free cards; per model u16 used cards, u16 thick segments, u16 thin ones, filled up to whole words. Then byte by byte (all first bytes, then all second ones …) the segments and the cards; for the shoots, which are the segments without ON, thickness
 * of the beginning and how often the bark goes round; for those of them that begin at no other segment place (3 × 2) and shade; for the cards without a segment their place (3 × 2). Places are in steps from the beginning of the segment, or from the foot of the plant.
 */
export function* unpackShapes(b: ArrayBuffer, models: readonly Shape[]): Generator<number, Uint32Array> {
  const M = models.length, head = new Uint32Array(b, 0, 3), use = new Uint16Array(b, 12, M * 3), last = models.reduce((a, m) => Math.max(a, m.card0 + ((m.cards + 15) & ~15), m.wood0 + (m.tubes + m.ribbons) * 16), 0), out = new Uint32Array(last * 8); let nc = 0, nw = 0; for (let i = 0; i < M; i++) { nc += use[i * 3]; nw += use[i * 3 + 1] + use[i * 3 + 2]; }
  let at = 12 + ((M * 6 + 3) & ~3); const part = (n: number): Uint8Array => { const a = new Uint8Array(b, at, n); at += n; return a; }, W = part(nw * WOOD), C = part(nc * CARD), S = part(head[0] * 2), F = part(head[1] * 7), G = part(head[2] * 6); let w0 = 0, c0 = 0, s = 0, f = 0, g = 0;
  const zig = (v: number): number => (v >>> 1) ^ -(v & 1), thick = Float64Array.from({ length: 256 }, (_, q) => R0 * 2 ** (q / RQ)), [n0, n1] = head, D: V3 = [0, 0, 0], U: V3 = [0, 0, 0], V: V3 = [0, 0, 0];
  for (let mi = 0; mi < M; mi++) {
    const m = models[mi], big = use[mi * 3 + 1], n = big + use[mi * 3 + 2], ke = 0.5 / m.E, ky = 1 / m.Y, X = (x: number): number => c16(x * ke + 0.5), Y = (y: number): number => c16((y + 1) * ky), slot = (i: number): number => (m.wood0 + (i < big ? i : m.tubes * 16 + i - big)) * 8;
    /** Per segment: beginning, end, thickness of the end, shade of the end, place along the bark, luck (see `on` in the shader of the wood: from afar the branches of little luck stay, and none stays without the one that carries it). */ const P = new Float64Array(n * 10), rep = new Uint8Array(n);
    for (let i = 0, p = 0, k = w0; i < n; i++, k++, p += 10) {
      const back = W[k] | (W[nw + k] << 8), flag = W[2 * nw + k], j = back ? i - back : -1, q = j * 10, o = slot(i); let ax: number, ay: number, az: number, ra: number, shade: number, v: number;
      if (back) { ax = P[q + 3]; ay = P[q + 4]; az = P[q + 5]; shade = P[q + 7]; } else { ax = zig(F[f] | (F[n1 + f] << 8)) * STEP; ay = zig(F[2 * n1 + f] | (F[3 * n1 + f] << 8)) * STEP; az = zig(F[4 * n1 + f] | (F[5 * n1 + f] << 8)) * STEP; shade = F[6 * n1 + f++]; }
      const dx = zig(W[3 * nw + k] | (W[4 * nw + k] << 8)) * STEP, dy = zig(W[5 * nw + k] | (W[6 * nw + k] << 8)) * STEP, dz = zig(W[7 * nw + k] | (W[8 * nw + k] << 8)) * STEP, bx = ax + dx, by = ay + dy, bz = az + dz, rb = thick[W[9 * nw + k]], own = oct(dx, dy, dz); let ta = own;
      // where a branch goes on, both pieces take the direction from the beginning of the one to the end of the other
      if (flag & ON) { ra = P[q + 6]; v = P[q + 8]; P[p + 9] = P[q + 9]; rep[i] = rep[j]; ta = oct(bx - P[q], by - P[q + 1], bz - P[q + 2]); const u = slot(j) + 4; out[u] = ((out[u] & 65535) | (ta << 16)) >>> 0; } else { ra = thick[S[s]]; rep[i] = S[n0 + s++]; P[p + 9] = flag >> 2 ? (flag >> 2) / LUCK : dice(k); v = dice(k + 7919) * 3; }
      P[p] = ax; P[p + 1] = ay; P[p + 2] = az; P[p + 3] = bx; P[p + 4] = by; P[p + 5] = bz; P[p + 6] = rb; P[p + 7] = W[10 * nw + k]; const e = (P[p + 8] = v + Math.sqrt(dx * dx + dy * dy + dz * dz));
      out[o] = (X(ax) | (Y(ay) << 16)) >>> 0; out[o + 1] = (X(az) | (X(bx) << 16)) >>> 0; out[o + 2] = (Y(by) | (X(bz) << 16)) >>> 0; out[o + 3] = (c16(ra / 2) | (c16(rb / 2) << 16)) >>> 0; out[o + 4] = (ta | (own << 16)) >>> 0; out[o + 5] = (c16(v / 64) | (c16(e / 64) << 16)) >>> 0; out[o + 6] = (shade | (P[p + 7] << 8) | (rep[i] << 16) | ((flag & TRUNK) << 24)) >>> 0; out[o + 7] = Math.round(P[p + 9] * 65535);
    }
    for (let i = 0, k = c0, o = m.card0 * 8; i < use[mi * 3]; i++, k++, o += 8) {
      const ref = C[k] | (C[nc + k] << 8), s8 = C[2 * nc + k], size = (s8 / 255) * 4, d8 = C[3 * nc + k] | (C[4 * nc + k] << 8), a = (C[5 * nc + k] / 256) * 2 * Math.PI, co = Math.cos(a), si = Math.sin(a), r = ref * 10 + 3; unoct(d8, D); frame(D, U, V); let x: number, y: number, z: number;
      if (ref === 65535) { const h = head[2]; x = zig(G[g] | (G[h + g] << 8)) * STEP; y = zig(G[2 * h + g] | (G[3 * h + g] << 8)) * STEP; z = zig(G[4 * h + g] | (G[5 * h + g] << 8)) * STEP; g++; } else { x = P[r] - D[0] * size * 0.06; y = P[r + 1] - D[1] * size * 0.06; z = P[r + 2] - D[2] * size * 0.06; }
      out[o] = (X(x) | (Y(y) << 16)) >>> 0; out[o + 1] = (X(z) | (s8 << 16) | (Math.floor(dice(k * 3 + 1) * 256) << 24)) >>> 0; out[o + 2] = (d8 | (oct(U[0] * co + V[0] * si, U[1] * co + V[1] * si, U[2] * co + V[2] * si) << 16)) >>> 0;
      out[o + 3] = (C[6 * nc + k] | (C[7 * nc + k] << 8) | (C[8 * nc + k] << 16) | (C[9 * nc + k] << 24)) >>> 0; out[o + 4] = (C[10 * nc + k] | (C[11 * nc + k] << 8) | (C[12 * nc + k] << 16) | (Math.floor(dice(k * 3 + 2) * 4) << 24)) >>> 0; out[o + 7] = Math.round((ref === 65535 ? dice(k * 3 + 3) : P[ref * 10 + 9]) * 65535); // luck of the branch that carries it, for its axis
    }
    w0 += n; c0 += use[mi * 3]; yield mi;
  }
  return out;
}
