/** Height of what one can stand on at x, z, looked for from a little above y. */
type Look = (x: number, z: number, y: number) => number;
/** Metres between two looks. */
const STRIDE = 0.075;

/** The ground along a line over which a foot will go: places in metres from its start, and how high it lies there. Between two of them it is even; where a step breaks off they lie a centimetre apart. */
export class Way {
  n = 0; readonly p = new Float32Array(64); readonly h = new Float32Array(64); /** The highest step on it, metres, how many there are, and where. */ edge = 0; steps = 0; private readonly cuts = new Float32Array(32);
  private put(p: number, h: number): void { if (this.n < this.p.length) { this.p[this.n] = p; this.h[this.n++] = h; } }
  /** From `from` to `to` along the direction ux, uz, beginning at the height y. `k`: metres of the world in one unit of length here. The way may be an arc: in the middle of its first `over` metres it lies `bend` metres to the right of the straight line. */
  read(see: Look, x: number, z: number, ux: number, uz: number, from: number, to: number, y: number, k: number, bend = 0, over = 1): this {
    const look: Look = bend ? (X, Z, Y) => { const t = Math.min(1, Math.max(0, ((X - x) * ux + (Z - z) * uz) / over)), b = 4 * bend * t * (1 - t); return see(X - uz * b, Z + ux * b, Y); } : see;
    this.n = this.edge = this.steps = 0; const m = Math.max(1, Math.min(26, Math.ceil((to - from) / STRIDE))), d = (to - from) / m; let a = look(x + ux * from, z + uz * from, y), p = from; this.put(p, a);
    for (let i = 1; i <= m; i++) {
      const q = from + d * i, b = look(x + ux * q, z + uz * q, a), up = Math.abs(b - a); if (up > 0.045 + d * k * 0.35) {   // more than a slope would rise: where does it break off?
        let l = p, r = q, hl = a, hr = b; for (let j = 0; j < 3; j++) { const c = (l + r) / 2, v = look(x + ux * c, z + uz * c, a); if (Math.abs(v - hl) < Math.abs(v - hr)) { l = c; hl = v; } else { r = c; hr = v; } } this.edge = Math.max(this.edge, Math.abs(hr - hl)); this.cuts[this.steps++] = (l + r) / 2; this.put(l, hl); this.put(r, hr);
      }
      this.put(q, b); p = q; a = b;
    }
    return this;
  }
  at(q: number): number { const { p, h, n } = this; if (q <= p[0]) return h[0]; for (let i = 1; i < n; i++) if (q < p[i]) return h[i - 1] + ((h[i] - h[i - 1]) * (q - p[i - 1])) / (p[i] - p[i - 1]); return h[n - 1]; }
  /** Does a step lie between two places? */
  cut(a: number, b: number): boolean { for (let i = 0; i < this.steps; i++) if (this.cuts[i] > a && this.cuts[i] < b) return true; return false; }
  /** The highest ground between two places. */
  top(a: number, b: number): number { const { p, h, n } = this; let t = Math.max(this.at(a), this.at(b)); for (let i = 0; i < n; i++) if (p[i] > a && p[i] < b && h[i] > t) t = h[i]; return t; }
}
