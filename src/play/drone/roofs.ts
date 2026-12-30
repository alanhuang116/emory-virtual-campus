import * as THREE from 'three';

/** Half metres of world height; nothing there. */
const UNIT = 0.5, NOTHING = -200, SIDE = 16, CELLS = SIDE * SIDE;
/** Metres kept above a roof and below a ceiling by whoever looks ahead. */
export const AIR = 0.55;

/**
 * The houses for somebody who flies (tools/buildings/pack/tops.mjs).  The campus is solid for somebody on foot: walls up to about twelve metres, no roofs.  Here every square metre says how high a house reaches there,
 * and where something hangs with room below it: a canopy, eaves, a bridge between two houses.  So a drone goes round towers and over roofs, and under a bridge where there is room.
 */
export class Roofs {
  private tx: number; private tz: number; private x0: number; private z0: number; private n: number; private table: Uint16Array; private body: Uint8Array; private layers: Int16Array[] = []; private done = 0; /** Everything has been unpacked. */ ready = false;
  constructor(buf: ArrayBuffer) {
    const v = new DataView(buf); this.tx = v.getUint32(0, true); this.tz = v.getUint32(4, true); this.x0 = v.getFloat32(8, true); this.z0 = v.getFloat32(12, true); this.n = v.getUint32(20, true) * CELLS; this.table = new Uint16Array(buf, 24, this.tx * this.tz); this.body = new Uint8Array(buf, 24 + this.table.byteLength);
    if (this.body.length < this.n * 6) throw new Error('tops: the file is too short'); for (let l = 0; l < 3; l++) this.layers.push(new Int16Array(this.n));
  }
  /** Unpacks for so many milliseconds and says whether that was all. */
  work(ms: number): boolean {
    const end = performance.now() + ms, { n, body, layers } = this; while (this.done < n * 3) { const l = Math.floor(this.done / n), a = layers[l], o = l * n * 2, from = this.done - l * n, to = Math.min(n, from + CELLS * 32); for (let i = from; i < to; i++) { const z = body[o + i] | (body[o + n + i] << 8), d = z & 1 ? -((z + 1) >> 1) : z >> 1; a[i] = d + (i & 15 ? a[i - 1] : (i & 255) > 15 ? a[i - SIDE] : NOTHING); } this.done = l * n + to; if (performance.now() > end) break; }
    if (this.done >= n * 3 && !this.ready) { this.ready = true; this.body = new Uint8Array(0); } return this.ready;
  }
  private at(c: number, r: number): number { if (c < 0 || r < 0 || c >= this.tx * SIDE || r >= this.tz * SIDE) return -1; const t = this.table[(r >> 4) * this.tx + (c >> 4)]; return t ? (t - 1) * CELLS + (r & 15) * SIDE + (c & 15) : -1; }
  /** Does this square stand in the way at this height? */
  private blocks(i: number, y: number, m: number): boolean { if (i < 0) return false; const [S, U, O] = this.layers, s = S[i], o = O[i]; return (s !== NOTHING && y < s * UNIT + m) || (o !== NOTHING && y > U[i] * UNIT - m && y < o * UNIT + m); }
  solid(x: number, y: number, z: number, m = 0): boolean { return this.ready && this.blocks(this.at(Math.floor(x - this.x0), Math.floor(z - this.z0)), y, m); }
  /** The top of the houses round there, −∞ where there are none. */
  top(x: number, z: number, r = 1): number { let h = -Infinity; if (!this.ready) return h; const c = Math.floor(x - this.x0), q = Math.floor(z - this.z0), [S, , O] = this.layers; for (let a = -r; a <= r; a++) for (let b = -r; b <= r; b++) { const i = this.at(c + a, q + b); if (i >= 0) { const t = Math.max(S[i], O[i]); if (t !== NOTHING) h = Math.max(h, t * UNIT); } } return h; }
  /** The highest thing that somebody at this height, `r` wide, has under him. */
  floor(x: number, y: number, z: number, r = 0.5): number {
    let h = -Infinity; if (!this.ready) return h; const [S, , O] = this.layers, c0 = Math.floor(x - r - this.x0), c1 = Math.floor(x + r - this.x0), r0 = Math.floor(z - r - this.z0), r1 = Math.floor(z + r - this.z0);
    for (let a = r0; a <= r1; a++) for (let b = c0; b <= c1; b++) { const i = this.at(b, a); if (i < 0) continue; const s = S[i] * UNIT, o = O[i] * UNIT; if (O[i] !== NOTHING && y > o - 0.4) h = Math.max(h, o); else if (S[i] !== NOTHING && y > s - 0.4) h = Math.max(h, s); } return h;
  }
  /** Is there a roof over this point? */
  covers(p: THREE.Vector3): boolean { return this.top(p.x, p.z, 0) > p.y; }
  /** Metres from o along d (of length 1) to the first house, at most `far`; `n`: which way its surface looks there. */
  meets(o: THREE.Vector3, d: THREE.Vector3, far: number, n?: THREE.Vector3): number {
    if (!this.ready) return far; const [S, U, O] = this.layers, x = o.x - this.x0, z = o.z - this.z0, sx = d.x > 0 ? 1 : -1, sz = d.z > 0 ? 1 : -1, ix = Math.abs(d.x) > 1e-9 ? 1 / Math.abs(d.x) : 1e30, iz = Math.abs(d.z) > 1e-9 ? 1 / Math.abs(d.z) : 1e30; let c = Math.floor(x), r = Math.floor(z), t = 0, nx = (d.x > 0 ? c + 1 - x : x - c) * ix, nz = (d.z > 0 ? r + 1 - z : z - r) * iz;
    for (let k = 0; k < 1600 && t < far; k++) {
      const e = Math.min(nx, nz, far), i = this.at(c, r); if (i >= 0) {
        const a = o.y + d.y * t, b = o.y + d.y * e; let hit = Infinity, up = 0; if (S[i] !== NOTHING) { const h = S[i] * UNIT + AIR; if (a < h) hit = t; else if (b < h) { hit = (h - o.y) / d.y; up = 1; } }
        if (O[i] !== NOTHING) { const u = U[i] * UNIT - AIR, h = O[i] * UNIT + AIR; if (a > u && a < h) { hit = t; up = 0; } else if (a >= h && b < h) { const q = (h - o.y) / d.y; if (q < hit) { hit = q; up = 1; } } else if (a <= u && b > u) { const q = (u - o.y) / d.y; if (q < hit) { hit = q; up = -1; } } }
        if (hit < Infinity) { if (n) { if (up) n.set(0, up, 0); else this.normal(o.x + d.x * hit, o.y + d.y * hit, o.z + d.z * hit, d, n); } return hit; }
      }
      if (e >= far) break; t = e; if (nx < nz) { c += sx; nx += ix; } else { r += sz; nz += iz; }
    }
    return far;
  }
  /** Away from the squares round this point that stand in the way: along a slanting wall the steps of the grid even out. */
  private normal(x: number, y: number, z: number, d: THREE.Vector3, n: THREE.Vector3): void {
    const u = x - this.x0, v = z - this.z0, c = Math.floor(u), r = Math.floor(v); let a = 0, b = 0; for (let i = -3; i <= 3; i++) for (let j = -3; j <= 3; j++) if (this.blocks(this.at(c + j, r + i), y, AIR)) { const p = c + j + 0.5 - u, q = r + i + 0.5 - v, w = 1 / (p * p + q * q + 0.6); a -= p * w; b -= q * w; }
    const l = Math.hypot(a, b); if (l > 1e-3 && (a * d.x + b * d.z) / l < -0.05) n.set(a / l, 0, b / l); else { const f = Math.hypot(d.x, d.z) || 1; n.set(-d.x / f, 0, -d.z / f); }
  }
  /** How far somebody `r` wide has to go aside to be clear of the houses, and which way. */
  out(p: THREE.Vector3, r: number, n: THREE.Vector3): number {
    if (!this.ready) return 0; const u = p.x - this.x0, v = p.z - this.z0, c0 = Math.floor(u - r), c1 = Math.floor(u + r), r0 = Math.floor(v - r), r1 = Math.floor(v + r); let best = r, a = 0, b = 0;
    if (this.blocks(this.at(Math.floor(u), Math.floor(v)), p.y, -0.1)) { // within: the nearest square that is free
      let near = Infinity; for (let i = -4; i <= 4; i++) for (let j = -4; j <= 4; j++) { const c = Math.floor(u) + j, q = Math.floor(v) + i; if (this.blocks(this.at(c, q), p.y, -0.1)) continue; const x = c + 0.5 - u, y = q + 0.5 - v, l = Math.hypot(x, y); if (l < near) { near = l; a = x / l; b = y / l; } } const up = this.floor(p.x, 1e4, p.z, 0) + 0.1 - p.y; if (up < near) { n.set(0, 1, 0); return up; } n.set(a, 0, b); return near;
    }
    for (let i = r0; i <= r1; i++) for (let j = c0; j <= c1; j++) if (this.blocks(this.at(j, i), p.y, -0.1)) { const x = u - Math.min(j + 1, Math.max(j, u)), y = v - Math.min(i + 1, Math.max(i, v)), l = Math.hypot(x, y); if (l < best && l > 1e-6) { best = l; a = x / l; b = y / l; } }
    if (best >= r) return 0; n.set(a, 0, b); return r - best;
  }
}
