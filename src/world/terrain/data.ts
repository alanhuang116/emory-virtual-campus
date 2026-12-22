/** The planar ground mesh of tools/ground/pack.py, decoded tile by tile. Runs inside the ground worker. */
export interface GroundTable { x0: number; y0: number; tiles: [number, number]; size: [number, number]; chains: number; sections: Record<string, { at: number; n: number; w: number }>; heights?: unknown }

/** One face: triangles from `t0` to `t1` (triangle numbers) of one material. flag: 1 lifted by the kerb, 2 fades into soft ground, 4 under a building. frame: on beds 0 pine straw, -1 bark. */
export interface Face { mat: number; flag: number; frame: number; t0: number; t1: number }
/** x, y in metres from the tile's south-west corner; e = metres to the nearest soft edge (2.55 = far); up = kerb upstand in metres. */
export interface FlatTile { nv: number; x: Float64Array; y: Float64Array; e: Float32Array; up: Float32Array; tri: Uint16Array; faces: Face[]; kerbs: Float64Array }
/** v: wear of a walk, age 0 (new) to 3 and 4 x how far its smooth skin has gone (0 to 3). */
export interface Chain { x: Float64Array; y: Float64Array; l: Float64Array; w: number; v: number }

const unz = (v: number): number => (v >>> 1) ^ -(v & 1);

export class GroundData {
  private b: Uint8Array; private first: { v: number; f: number; t: number; k: number; c: number }[] = []; readonly chains: Chain[] = [];
  constructor(readonly table: GroundTable, buf: ArrayBuffer) {
    this.b = new Uint8Array(buf); const n = this.table.sections.tile.n / 4, op = this.table.sections.op; let v = 0, f = 0, t = 0, k = 0, c = 0;
    for (let i = 0; i < n; i++) {
      this.first.push({ v, f, t, k, c }); const nt = this.get('tile', i * 4 + 2); for (let j = 0; j < nt; j++) c += this.b[op.at + t + j] === 3 ? 3 : 1;
      v += this.get('tile', i * 4); f += this.get('tile', i * 4 + 1); t += nt; k += this.get('tile', i * 4 + 3);
    }
    for (let i = 0, o = 0; i < table.chains; i++) {
      const m = this.get('cn', i), x = new Float64Array(m), y = new Float64Array(m), l = new Float64Array(m); let px = 0, py = 0;
      for (let j = 0; j < m; j++) { px += unz(this.get('cx', o + j)); py += unz(this.get('cy', o + j)); x[j] = px / 128; y[j] = py / 128; if (j) l[j] = l[j - 1] + Math.hypot(x[j] - x[j - 1], y[j] - y[j - 1]); } o += m; this.chains.push({ x, y, l, w: this.get('cw', i) / 20, v: this.get('cv', i) });
    }
  }
  private get(name: string, i: number): number { const s = this.table.sections[name]; if (!s) return 0; let v = this.b[s.at + i]; if (s.w > 1) v |= this.b[s.at + s.n + i] << 8; if (s.w > 2) v |= this.b[s.at + 2 * s.n + i] << 16; return v; }

  tile(lod: 0 | 1, ix: number, iy: number): FlatTile {
    const n = this.table.tiles[lod], i = (lod ? this.table.tiles[0] ** 2 : 0) + iy * n + ix, o = this.first[i], nv = this.get('tile', i * 4), nf = this.get('tile', i * 4 + 1), nt = this.get('tile', i * 4 + 2), nk = this.get('tile', i * 4 + 3);
    const x = new Float64Array(nv), y = new Float64Array(nv), e = new Float32Array(nv), up = new Float32Array(nv), tri = new Uint16Array(nt * 3), faces: Face[] = [], kerbs = new Float64Array(nk * 6); let px = 0, py = 0;
    for (let j = 0; j < nv; j++) { px += unz(this.get('x', o.v + j)); py += unz(this.get('y', o.v + j)); x[j] = px / 256; y[j] = py / 256; e[j] = this.get('e', o.v + j) / 100; up[j] = this.get('up', o.v + j) / 1000; }
    let a = 0, b = 0, c = 0, next = 0, code = o.c; const vert = (): number => { const k = this.get('vx', code++); return k ? next - k : next++; };
    for (let t = 0; t < nt; t++) {
      const k = this.get('op', o.t + t);
      if (k === 3) { a = vert(); b = vert(); c = vert(); } else { const p = k === 0 ? a : k === 1 ? b : c, q = k === 0 ? b : k === 1 ? c : a; a = q; b = p; c = vert(); }
      tri[t * 3] = a; tri[t * 3 + 1] = b; tri[t * 3 + 2] = c;
    }
    for (let j = 0, t = 0; j < nf; j++) { const m = this.get('ntri', o.f + j); faces.push({ mat: this.get('mat', o.f + j), flag: this.get('flag', o.f + j), frame: unz(this.get('frame', o.f + j)), t0: t, t1: t + m }); t += m; }
    for (let j = 0; j < nk; j++) { const p = o.k + j, x0 = unz(this.get('kx', p)), y0 = unz(this.get('ky', p)); kerbs.set([x0 / 256, y0 / 256, (x0 + unz(this.get('kdx', p))) / 256, (y0 + unz(this.get('kdy', p))) / 256, this.get('kh', p * 2) / 1000, this.get('kh', p * 2 + 1) / 1000], j * 6); }
    return { nv, x, y, e, up, tri, faces, kerbs };
  }

  /** Paving coordinates of a point (metres from the core's south-west corner): along and across a walk, or along a plaza's own direction. */
  frame(id: number, x: number, y: number, out: Float64Array): void {
    if (id < 0) { const a = ((-id - 1) / 250) * (Math.PI / 2), c = Math.cos(a), s = Math.sin(a); out[0] = x * c + y * s; out[1] = -x * s + y * c; out[2] = a; return; }
    const q = this.chains[id - 1], n = q.x.length - 1; let best = 1e18, bu = 0, bv = 0, bt = 0;
    for (let i = 0; i < n; i++) {
      const ax = q.x[i], ay = q.y[i], dx = q.x[i + 1] - ax, dy = q.y[i + 1] - ay, L2 = dx * dx + dy * dy || 1e-12; let t = ((x - ax) * dx + (y - ay) * dy) / L2; if (i > 0 && t < 0) t = 0; if (i < n - 1 && t > 1) t = 1;
      const rx = x - ax - t * dx, ry = y - ay - t * dy, d = rx * rx + ry * ry; if (d < best - 1e-9) { best = d; bu = q.l[i] + t * Math.sqrt(L2); bv = Math.sign(dx * ry - dy * rx) * Math.sqrt(d); bt = Math.atan2(dy, dx); }
    }
    out[0] = bu; out[1] = bv; out[2] = bt;
  }
}
