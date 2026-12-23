import * as THREE from 'three';
import { pace } from '../../core/pace.ts';
import { slimGeometry } from '../../core/slim.ts';
import type { HeightGrid, TerrainData } from '../terrainData.ts';
import { RunMesh, type Run } from './runs.ts';

const ORIGIN = [-1700, -1500] as const; // south-west corner of the outer box (tools/ground/far.py)

type Index = Uint16Array | Uint32Array;
/** Numbers one after the other in a typed array that doubles when it is full. */
class List<T extends Float32Array | Int8Array | Uint32Array> { n = 0; constructor(public a: T) {} push(...v: number[]): void { if (this.n + v.length > this.a.length) { const b = new (this.a.constructor as new (n: number) => T)(this.a.length * 2); b.set(this.a); this.a = b; } for (const x of v) this.a[this.n++] = x; } }
/** level 0: 64 m, 1: 128 m, 2: the land around the core. side: the curtains along the south, east, north and west side. */
interface Cell { level: number; x0: number; y0: number; x1: number; y1: number; tri: Index; side: Index[]; run: Run; way: number }
interface Head { levels: [number, number, number][]; cells: number; verts: number; tris: number }

/** Without its file the distance is a plain net, in the same form: 8 x 8 squares in every cell. */
function plain(): { head: Head; b: Uint8Array } {
  const box: number[][] = []; for (const [s, n] of [[64, 23], [128, 12]]) for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) box.push([1080 + i * s, 1020 + j * s, Math.min(s, 1440 - i * s), Math.min(s, 1440 - j * s)]);
  const inner = box.length, cut = (a: number, b: number): number[] => { const l = [0]; for (let v = b % 240; v < a; v += 240) if (v > 0) l.push(v); return [...l, a]; }, xs = cut(3800, 1080), ys = cut(3800, 1020);
  for (let j = 0; j + 1 < ys.length; j++) for (let i = 0; i + 1 < xs.length; i++) if (xs[i] < 1080 || xs[i + 1] > 2520 || ys[j] < 1020 || ys[j + 1] > 2460) box.push([xs[i], ys[j], xs[i + 1] - xs[i], ys[j + 1] - ys[j]]);
  const N = 8, m = box.length, nv = (N + 1) ** 2, nt = N * N * 2, buf = new ArrayBuffer(m * 8 + m * nv * 2 + m * nt * 3), v = new DataView(buf), b = new Uint8Array(buf), t: number[][] = []; let o = m * 8;
  box.forEach(([x, y], k) => { v.setInt16(k * 2, x, true); v.setInt16((m + k) * 2, y, true); v.setUint16((2 * m + k) * 2, nv, true); v.setUint16((3 * m + k) * 2, nt, true); });
  for (const [, , w] of box) for (let i = 0; i < nv; i++) b[o++] = Math.round((w * (i % (N + 1))) / N); for (const [, , , h] of box) for (let i = 0; i < nv; i++) { const r = Math.floor(i / (N + 1)); b[o++] = i && i % (N + 1) === 0 ? Math.round((h * r) / N) - Math.round((h * (r - 1)) / N) : 0; }
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const a = j * (N + 1) + i; t.push([a, a + 1, a + N + 2], [a, a + N + 2, a + N + 1]); }
  for (let k = 0; k < m; k++) t.forEach((q, i) => { b[o + k * nt + i] = q[0] - (i ? t[i - 1][0] : 0); b[o + (m + k) * nt + i] = q[1] - q[0]; b[o + (2 * m + k) * nt + i] = q[2] - q[1]; });
  return { head: { levels: [[64, 23, 529], [128, 12, 144], [240, 0, m - inner]], cells: m, verts: m * nv, tris: m * nt }, b };
}

/**
 * The ground beyond the detailed tiles, out to the edge of the scenery ring: triangles as large as the shape of the land allows (tools/ground/far.py).
 * Around the player the core is drawn in cells of 64 m that keep to 30 cm, then in cells of 128 m that keep to 80 cm.
 */
export class FarGround {
  readonly mesh: RunMesh; /** Metres around the player with the finer cells. */ reach = 260; private cells: Cell[] = []; private first: number[] = []; private at = new THREE.Vector3(1e9, 0, 0); private covered = new Uint8Array(23 * 23); private dirty = true; private lev = new Uint8Array(23 * 23);

  private constructor(material: THREE.Material, g: THREE.BufferGeometry, few: boolean) { this.mesh = new RunMesh(g, material, 'ground-far'); this.mesh.most = few ? 3 : 0; }
  /** few: every index range costs a call of its own on this device. The page can draw and listen in between. */
  static async make(ground: TerrainData, material: THREE.Material, file: ArrayBuffer | null, few: boolean): Promise<FarGround> {
    let head: Head, b: Uint8Array; if (file) { const n = new DataView(file).getUint32(0, true); head = JSON.parse(new TextDecoder().decode(new Uint8Array(file, 4, n))) as Head; b = new Uint8Array(file, 4 + n); } else ({ head, b } = plain());
    const m = head.cells, u16 = (k: number): number => b[k] | (b[k + 1] << 8), nv = head.verts, nt = head.tris, A = m * 8, B = A + nv, T = B + nv, pos = new List(new Float32Array(nv * 5)), nrm = new List(new Int8Array(nv * 7)), g = new THREE.BufferGeometry(), me = new FarGround(material, g, few), xs = new Uint8Array(256), ys = new Uint8Array(256), low = new Int32Array(256); let v0 = 0, t0 = 0, k = 0;
    for (const [level, [, , count]] of head.levels.entries()) {
      me.first.push(k); const e = [4, 8, 16][level], deep = [1.0, 3.0, 4.0][level];
      for (const end = k + count; k < end; k++) {
        if (k % 8 === 0) await pace(); const x0 = u16(k * 2) + ORIGIN[0], y0 = u16((m + k) * 2) + ORIGIN[1], n = u16((2 * m + k) * 2), t = u16((3 * m + k) * 2), first = pos.n / 3, tri = new Uint32Array(t * 3); let row = 0, lo = 1e9, hi = -1e9, w = 0, h = 0;
        for (let i = 0; i < n; i++) {
          row += b[B + v0 + i]; const a = b[A + v0 + i], x = x0 + a, z = -(y0 + row), y = ground.height(x, z), gx = ground.height(x - e, z) - ground.height(x + e, z), gz = ground.height(x, z - e) - ground.height(x, z + e), l = 127 / Math.hypot(gx, 2 * e, gz);
          pos.push(x, y, z); nrm.push(gx * l, 2 * e * l, gz * l, 0); xs[i] = a; ys[i] = row; low[i] = -1; if (y < lo) lo = y; if (y > hi) hi = y; if (a > w) w = a; if (row > h) h = row;
        }
        for (let i = 0, p = 0; i < t; i++) { p = (p + b[T + t0 + i]) & 255; const q = (p + b[T + nt + t0 + i]) & 255; tri[i * 3] = first + p; tri[i * 3 + 1] = first + q; tri[i * 3 + 2] = first + ((q + b[T + 2 * nt + t0 + i]) & 255); }
        const under = (i: number): number => { if (low[i] < 0) { low[i] = pos.n / 3; const p = (first + i) * 3, q = (first + i) * 4; pos.push(pos.a[p], pos.a[p + 1] - deep, pos.a[p + 2]); nrm.push(nrm.a[q], nrm.a[q + 1], nrm.a[q + 2], 0); } return low[i]; };
        const curtain = (across: Uint8Array, edge: number, along: Uint8Array, sign: number): Uint32Array => { const l: number[] = [], o: number[] = []; for (let i = 0; i < n; i++) if (across[i] === edge) l.push(i); l.sort((p, q) => (along[p] - along[q]) * sign); for (let i = 0; i + 1 < l.length; i++) { const p = l[i], q = l[i + 1]; o.push(under(p), under(q), first + q, under(p), first + q, first + p); } return new Uint32Array(o); };
        me.cells.push({ level, x0, y0, x1: x0 + w, y1: y0 + h, way: 0, run: { x: x0 + w / 2, y: (lo + hi) / 2, z: -(y0 + h / 2), r: Math.hypot(w, h, hi - lo) / 2 + deep, at: 0, count: 0 }, tri, side: [curtain(ys, 0, xs, 1), curtain(xs, w, ys, 1), curtain(ys, h, xs, -1), curtain(xs, 0, ys, -1)] }); v0 += n; t0 += t;
      }
    }
    const kind = pos.n / 3 < 65536 ? Uint16Array : Uint32Array; if (kind === Uint16Array) for (const c of me.cells) { c.tri = new kind(c.tri); c.side = c.side.map((q) => new kind(q)); }
    g.setAttribute('position', new THREE.BufferAttribute(pos.a.slice(0, pos.n), 3)); g.setAttribute('normal', new THREE.BufferAttribute(nrm.a.slice(0, nrm.n), 4, true)); slimGeometry(g); g.setIndex(me.index(new kind(60000))); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5); return me;
  }
  private index(a: Index): THREE.BufferAttribute { const i = new THREE.BufferAttribute(a, 1); i.setUsage(THREE.DynamicDrawUsage); return i; }
  /** Leave out the 64 m cells that the detailed tiles draw (23 x 23, row 0 = south). */
  hide(covered: Uint8Array): void { this.covered.set(covered); this.dirty = true; }
  /** Which cells are drawn from here, and in which order they lie in the index buffer. */
  update(eye: THREE.Vector3): void {
    if (!this.dirty && Math.hypot(eye.x - this.at.x, eye.z - this.at.z) < 24) return; this.dirty = false; this.at.copy(eye); const X = eye.x, Y = -eye.z, { cells, lev, first } = this, list: Cell[] = [], show = (c: Cell): void => { c.way = Math.atan2(c.run.z - eye.z, c.run.x - eye.x); list.push(c); };
    for (let j = 0; j < 12; j++) for (let i = 0; i < 12; i++) {
      const c = cells[first[1] + j * 12 + i]; let fine = Math.hypot(Math.max(c.x0 - X, 0, X - c.x1), Math.max(c.y0 - Y, 0, Y - c.y1)) < this.reach; for (let k = 0; k < 4 && !fine; k++) { const p = i * 2 + (k & 1), q = j * 2 + (k >> 1); if (p < 23 && q < 23) fine = this.covered[q * 23 + p] === 1; } if (!fine) show(c);
      for (let k = 0; k < 4; k++) { const p = i * 2 + (k & 1), q = j * 2 + (k >> 1); if (p > 22 || q > 22) continue; const hid = this.covered[q * 23 + p] === 1; lev[q * 23 + p] = hid ? 0 : fine ? 1 : 2; if (fine && !hid) show(cells[first[0] + q * 23 + p]); }
    }
    for (let k = first[2]; k < cells.length; k++) show(cells[k]);
    // a curtain where the neighbour is finer
    const at = (x: number, y: number): number => (x <= -620 || y <= -480 || x >= 820 || y >= 960 ? 3 : lev[Math.floor((y + 480) / 64) * 23 + Math.floor((x + 620) / 64)]), finer = (c: Cell, x: number, y: number, dx: number, dy: number): boolean => { const own = Math.min(c.level + 1, 2); for (let s = 16; s < (dx ? c.x1 - c.x0 : c.y1 - c.y0); s += 32) if (at(x + dx * s, y + dy * s) < own) return true; return false; };
    list.sort((a, b) => a.way - b.way); const parts: Index[] = [], items: Run[] = []; let n = 0;
    for (const c of list) { const o = c.run, add = (t: Index): void => { parts.push(t); n += t.length; }; o.at = n; add(c.tri); if (finer(c, c.x0, c.y0 - 1, 1, 0)) add(c.side[0]); if (finer(c, c.x1 + 1, c.y0, 0, 1)) add(c.side[1]); if (finer(c, c.x0, c.y1 + 1, 1, 0)) add(c.side[2]); if (finer(c, c.x0 - 1, c.y0, 0, 1)) add(c.side[3]); o.count = n - o.at; items.push(o); }
    const g = this.mesh.geometry; let i = g.index!; if (i.count < n) { const kind = i.array.constructor as new (n: number) => Index; i = this.index(new kind(Math.ceil(n * 1.25))); g.setIndex(i); } // not g.dispose(): the vertices are on the card alone by now
     n = 0; for (const p of parts) { i.array.set(p, n); n += p.length; } i.needsUpdate = true; this.mesh.items = items; this.mesh.version++;
  }
  dispose(): void { this.mesh.geometry.dispose(); }
}

/** Shadow of hills and banks: a coarse ground just below the real one that only the shadow cameras draw, and only where a slope is steeper than the sun stands. */
export class GroundCaster {
  readonly mesh: RunMesh; private runs: Run[] = []; private steep: number[] = []; private sun = -1;
  constructor(core: HeightGrid, layer: number) {
    const { cols, rows, x0, y1, offset, scale } = core.info, d = core.data, S = 8, T = 16, n = Math.floor((cols - 1) / S), w = n + 1, p = new Float32Array(w * w * 3), idx = new Uint16Array(n * n * 6), g = new THREE.BufferGeometry(); let k = 0;
    for (let r = 0, o = 0; r < w; r++) for (let c = 0; c < w; c++, o += 3) {
      let y = 65535; for (let j = -6; j < 7; j += 6) for (let i = -6; i < 7; i += 6) { const a = Math.min(Math.max(r * S + j, 0), rows - 1), b = Math.min(Math.max(c * S + i, 0), cols - 1), h = d[a * cols + b]; if (h < y) y = h; }
      p[o] = x0 + c * S; p[o + 1] = offset + scale * y - 0.35; p[o + 2] = r * S - y1;
    }
    for (let j = 0; j < n; j += T) for (let i = 0; i < n; i += T) {
      const at = k, i1 = Math.min(i + T, n), j1 = Math.min(j + T, n); let lo = 1e9, hi = -1e9, s = 0;
      for (let r = j; r <= j1; r++) for (let c = i; c <= i1; c++) { const a = r * w + c, y = p[a * 3 + 1]; if (y < lo) lo = y; if (y > hi) hi = y; if (c > i) s = Math.max(s, Math.abs(y - p[a * 3 - 2])); if (r > j) s = Math.max(s, Math.abs(y - p[(a - w) * 3 + 1])); if (c > i && r > j) { idx[k++] = a - w - 1; idx[k++] = a - 1; idx[k++] = a; idx[k++] = a - w - 1; idx[k++] = a; idx[k++] = a - w; } }
      this.steep.push((s * Math.SQRT2) / S); this.runs.push({ x: x0 + ((i + i1) * S) / 2, y: (lo + hi) / 2, z: ((j + j1) * S) / 2 - y1, r: Math.hypot((i1 - i) * S, (j1 - j) * S, hi - lo) / 2, at, count: k - at });
    }
    g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setIndex(new THREE.BufferAttribute(idx, 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5); slimGeometry(g);
    const depth = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide }); depth.name = 'ground-caster'; depth.onBeforeCompile = (q) => { q.vertexShader = '#undef USE_BATCHING // it is in world space\n' + q.vertexShader; }; depth.customProgramCacheKey = () => 'ground-caster';
    const m = (this.mesh = new RunMesh(g, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, colorWrite: false, depthWrite: false }), 'ground-caster', true)); m.customDepthMaterial = depth; m.receiveShadow = false; m.layers.enable(layer);
  }
  /** sun: height of the unit vector towards the light. */
  update(sun: number): void { if (Math.abs(sun - this.sun) < 0.01) return; this.sun = sun; const tan = (sun / Math.sqrt(Math.max(1 - sun * sun, 1e-6))) * 0.95, m = this.mesh; m.items = this.runs.filter((_, i) => this.steep[i] > tan); m.version++; m.castShadow = m.items.length > 0; }
  dispose(): void { this.mesh.geometry.dispose(); (this.mesh.material as THREE.Material).dispose(); this.mesh.customDepthMaterial!.dispose(); }
}
