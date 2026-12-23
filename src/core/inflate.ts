import { pace } from './pace.ts';

/**
 * Unpacks a gzip file. For browsers without DecompressionStream (Safari before 16.4, so every iPhone that has stayed at iOS 15): slower than the browser's own, but the campus is not closed to them.
 * RFC 1951 and 1952. `size`: length once unpacked, if it is known.
 */
export async function gunzip(src: Uint8Array, size = 0): Promise<Uint8Array> {
  if (src[0] !== 0x1f || src[1] !== 0x8b || src[2] !== 8) throw new Error('decompress: not a gzip file'); const flags = src[3]; let p = 10;
  if (flags & 4) p += 2 + src[p] + (src[p + 1] << 8); if (flags & 8) while (src[p++]); if (flags & 16) while (src[p++]); if (flags & 2) p += 2;
  const end = src.length, told = src[end - 4] | (src[end - 3] << 8) | (src[end - 2] << 16) | (src[end - 1] * 0x1000000), job = new Inflate(src, p, size || told || 65536);
  while (job.block()) await pace(); const sum = src[end - 8] | (src[end - 7] << 8) | (src[end - 6] << 16) | (src[end - 5] << 24); if (job.n >>> 0 !== told >>> 0 || (await checksum(job.out, job.n)) !== sum) throw new Error('decompress: damaged file'); return job.out.subarray(0, job.n);
}

let table: Int32Array | null = null;
async function checksum(b: Uint8Array, n: number): Promise<number> {
  const T = (table ??= Int32Array.from({ length: 256 }, (_, i) => { for (let k = 0; k < 8; k++) i = i & 1 ? (i >>> 1) ^ 0xedb88320 : i >>> 1; return i; })); let c = -1;
  for (let i = 0; i < n; ) { for (const e = Math.min(n, i + (1 << 20)); i < e; i++) c = T[(c ^ b[i]) & 255] ^ (c >>> 8); await pace(); } return ~c;
}

/** Code lengths to a table: the first BITS bits lead to `length | symbol << 4`, or, for longer codes, to a walk through the canonical code. */
const BITS = 10;
class Code {
  readonly quick = new Uint16Array(1 << BITS); readonly count = new Uint16Array(16); readonly symbol = new Uint16Array(288);
  build(len: Uint8Array, from: number, n: number): this {
    const { quick, count, symbol } = this, at = new Uint16Array(16); quick.fill(0); count.fill(0); for (let i = 0; i < n; i++) count[len[from + i]]++; count[0] = 0; for (let i = 1; i < 15; i++) at[i + 1] = at[i] + count[i];
    for (let i = 0; i < n; i++) { const l = len[from + i]; if (l) symbol[at[l]++] = i; }
    // Short codes at once: a code comes with its first bit in the lowest place, so the bits are turned round.
    for (let l = 1, code = 0, k = 0; l <= BITS; l++, code <<= 1) for (let i = 0; i < count[l]; i++, code++, k++) { let r = 0; for (let b = 0; b < l; b++) if (code & (1 << b)) r |= 1 << (l - 1 - b); const v = l | (symbol[k] << 4); for (; r < 1 << BITS; r += 1 << l) quick[r] = v; }
    return this;
  }
}

const LONG = new Uint16Array([3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258]), LONG_MORE = new Uint8Array([0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0]);
const BACK = new Uint16Array([1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577]), BACK_MORE = new Uint8Array([0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13]);
const ORDER = [16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15];

class Inflate {
  out: Uint8Array; n = 0; private hold = 0; private have = 0; private last = false; private lit = new Code(); private dist = new Code(); private len = new Uint8Array(320);
  constructor(private src: Uint8Array, private p: number, size: number) { this.out = new Uint8Array(size); }
  private bits(k: number): number { while (this.have < k) { if (this.p >= this.src.length) throw new Error('decompress: the file ends too early'); this.hold |= this.src[this.p++] << this.have; this.have += 8; } const v = this.hold & ((1 << k) - 1); this.hold >>>= k; this.have -= k; return v; }
  private room(k: number): void { if (this.n + k <= this.out.length) return; const a = new Uint8Array(Math.max(this.out.length * 2, this.n + k)); a.set(this.out.subarray(0, this.n)); this.out = a; }
  /** One block of the file; false when there is none left. */
  block(): boolean {
    if (this.last) return false; this.last = this.bits(1) === 1; const kind = this.bits(2);
    if (kind === 0) {
      this.p -= this.have >> 3; this.hold = this.have = 0; const { src } = this, l = src[this.p] | (src[this.p + 1] << 8); this.p += 4; if (this.p + l > src.length) throw new Error('decompress: the file ends too early'); this.room(l); this.out.set(src.subarray(this.p, this.p + l), this.n); this.n += l; this.p += l; return true;
    }
    const { len } = this; if (kind === 3) throw new Error('decompress: damaged file');
    if (kind === 1) { len.fill(8, 0, 144); len.fill(9, 144, 256); len.fill(7, 256, 280); len.fill(8, 280, 288); this.lit.build(len, 0, 288); len.fill(5, 0, 30); this.dist.build(len, 0, 30); }
    else {
      const a = this.bits(5) + 257, b = this.bits(5) + 1, c = this.bits(4) + 4; len.fill(0); for (let i = 0; i < c; i++) len[ORDER[i]] = this.bits(3); const code = this.lit.build(len, 0, 19); len.fill(0);
      for (let i = 0; i < a + b; ) { const s = this.one(code); if (s < 16) { len[i++] = s; continue; } const v = s === 16 ? len[i - 1] : 0; let k = s === 16 ? 3 + this.bits(2) : s === 17 ? 3 + this.bits(3) : 11 + this.bits(7); if (i + k > a + b) throw new Error('decompress: damaged file'); while (k--) len[i++] = v; }
      this.lit.build(len, 0, a); this.dist.build(len, a, b);
    }
    this.run(); return true;
  }
  /** The next symbol, slowly: for the lengths at the head of a block. */
  private one(c: Code): number { for (let code = 0, first = 0, index = 0, l = 1; l < 16; l++) { code |= this.bits(1); const n = c.count[l]; if (code - n < first) return c.symbol[index + (code - first)]; index += n; first = (first + n) << 1; code <<= 1; } throw new Error('decompress: damaged file'); }
  private run(): void {
    const { src, lit, dist } = this, top = src.length, L = lit.quick, D = dist.quick, mask = (1 << BITS) - 1; let { p, hold, have, n, out } = this;
    /** A code of more than BITS bits. */
    const far = (c: Code): number => { let code = 0, first = 0, index = 0; for (let l = 1; l < 16; l++) { if (!have) { if (p >= top) throw new Error('decompress: the file ends too early'); hold = src[p++]; have = 8; } code |= hold & 1; hold >>>= 1; have--; const k = c.count[l]; if (code - k < first) return c.symbol[index + (code - first)]; index += k; first = (first + k) << 1; code <<= 1; } throw new Error('decompress: damaged file'); };
    for (;;) {
      while (have < 16 && p < top) { hold |= src[p++] << have; have += 8; } let q = L[hold & mask], s: number; if (q && (q & 15) <= have) { hold >>>= q & 15; have -= q & 15; s = q >> 4; } else s = far(lit);
      if (s < 256) { if (n >= out.length) { this.n = n; this.room(1); out = this.out; } out[n++] = s; continue; } if (s === 256) break; s -= 257; if (s > 28) throw new Error('decompress: damaged file');
      while (have < 16 && p < top) { hold |= src[p++] << have; have += 8; } let l = LONG[s]; const e = LONG_MORE[s]; if (e) { l += hold & ((1 << e) - 1); hold >>>= e; have -= e; }
      while (have < 16 && p < top) { hold |= src[p++] << have; have += 8; } q = D[hold & mask]; if (q && (q & 15) <= have) { hold >>>= q & 15; have -= q & 15; s = q >> 4; } else s = far(dist); if (s > 29) throw new Error('decompress: damaged file');
      while (have < 16 && p < top) { hold |= src[p++] << have; have += 8; } let d = BACK[s]; const m = BACK_MORE[s]; if (m) { d += hold & ((1 << m) - 1); hold >>>= m; have -= m; } if (have < 0 || d > n) throw new Error('decompress: damaged file');
      if (n + l > out.length) { this.n = n; this.room(l); out = this.out; } if (d >= l && l > 24) { out.copyWithin(n, n - d, n - d + l); n += l; } else for (const z = n + l; n < z; n++) out[n] = out[n - d];
    }
    this.p = p; this.hold = hold; this.have = have; this.n = n;
  }
}
