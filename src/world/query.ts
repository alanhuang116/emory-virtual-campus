import * as THREE from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import type { RayHit, SurfaceType, WorldQuery } from '../core/types.ts';
import type { Cushion } from './cushion.ts';
import type { TerrainData } from './terrainData.ts';

/** Ledges up to this height are walked over, higher ones stop the player. */
export const STEP = 0.45;
const CELL = 8;

interface Soup { pos: Float32Array[]; idx: Uint32Array[]; count: number }

/** Edge of a square with a search tree of its own, in metres. */
const TILE = 32;
/** A triangle as three-mesh-bvh hands it over. */
export interface Corners { a: THREE.Vector3; b: THREE.Vector3; c: THREE.Vector3; closestPointToSegment(s: THREE.Line3, on: THREE.Vector3, at: THREE.Vector3): number; getNormal(out: THREE.Vector3): THREE.Vector3 }
/**
 * Triangles to stand on or to bump into, sorted into squares of the ground. The search tree of a square is made when somebody first comes near it, which takes some hundredths of a millisecond; one tree for the whole
 * campus kept a slow phone busy for more than a second before anybody could take a step.
 */
class Patches {
  private pos: THREE.BufferAttribute; private x0 = 0; private z0 = 0; private w = 0; private h = 0; private start: Uint32Array; private idx: Uint32Array; private trees = new Map<number, MeshBVH | null>();
  constructor(s: Soup) {
    const p = new Float32Array(s.count * 3); let o = 0, n = 0; for (const a of s.pos) { p.set(a, o); o += a.length; } for (const a of s.idx) n += a.length / 3; this.pos = new THREE.BufferAttribute(p, 3);
    let x0 = Infinity, x1 = -Infinity, z0 = Infinity, z1 = -Infinity; for (let i = 0; i < p.length; i += 3) { const x = p[i], z = p[i + 2]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (z < z0) z0 = z; if (z > z1) z1 = z; }
    this.x0 = Math.floor(x0 / TILE); this.z0 = Math.floor(z0 / TILE); this.w = Math.floor(x1 / TILE) - this.x0 + 1; this.h = Math.floor(z1 / TILE) - this.z0 + 1;
    const at = new Int32Array(n * 4), start = (this.start = new Uint32Array(this.w * this.h + 1)); let k = 0; // the squares every triangle touches, then how many every square has
    for (const a of s.idx) for (let i = 0; i < a.length; i += 3, k += 4) {
      const u = a[i] * 3, v = a[i + 1] * 3, q = a[i + 2] * 3; at[k] = Math.floor(Math.min(p[u], p[v], p[q]) / TILE) - this.x0; at[k + 1] = Math.floor(Math.max(p[u], p[v], p[q]) / TILE) - this.x0; at[k + 2] = Math.floor(Math.min(p[u + 2], p[v + 2], p[q + 2]) / TILE) - this.z0; at[k + 3] = Math.floor(Math.max(p[u + 2], p[v + 2], p[q + 2]) / TILE) - this.z0;
      for (let z = at[k + 2]; z <= at[k + 3]; z++) for (let x = at[k]; x <= at[k + 1]; x++) start[z * this.w + x + 1]++;
    }
    for (let i = 1; i < start.length; i++) start[i] += start[i - 1]; const idx = (this.idx = new Uint32Array(start[start.length - 1] * 3)), next = start.slice(); k = 0;
    for (const a of s.idx) for (let i = 0; i < a.length; i += 3, k += 4) for (let z = at[k + 2]; z <= at[k + 3]; z++) for (let x = at[k]; x <= at[k + 1]; x++) { const j = next[z * this.w + x]++ * 3; idx[j] = a[i]; idx[j + 1] = a[i + 1]; idx[j + 2] = a[i + 2]; }
  }
  /** The tree of the square with these numbers (metres divided by TILE), or null where there is nothing. */
  at(ix: number, iz: number): MeshBVH | null {
    const x = ix - this.x0, z = iz - this.z0; if (x < 0 || z < 0 || x >= this.w || z >= this.h) return null; const k = z * this.w + x, have = this.trees.get(k); if (have !== undefined) return have;
    const a = this.start[k], b = this.start[k + 1]; let t: MeshBVH | null = null;
    if (b > a) { const g = new THREE.BufferGeometry(); g.setAttribute('position', this.pos); g.setIndex(new THREE.BufferAttribute(this.idx.subarray(a * 3, b * 3), 1)); t = new MeshBVH(g, { maxLeafSize: 6 } as object); } this.trees.set(k, t); return t;
  }
  /** Hands over every triangle near this box, each once; `true` from `take` ends it. Near means that it may still lie a little outside. */
  near(box: THREE.Box3, take: (t: Corners) => boolean | void): void {
    const x0 = Math.floor(box.min.x / TILE), x1 = Math.floor(box.max.x / TILE), z0 = Math.floor(box.min.z / TILE), z1 = Math.floor(box.max.z / TILE), touches = (b: THREE.Box3): boolean => b.intersectsBox(box); let end = false;
    for (let z = z0; z <= z1 && !end; z++) for (let x = x0; x <= x1 && !end; x++) this.at(x, z)?.shapecast({
      intersectsBounds: touches,
      intersectsTriangle: (t) => { const { a, b, c } = t; if (Math.max(x0, Math.floor(Math.min(a.x, b.x, c.x) / TILE)) !== x || Math.max(z0, Math.floor(Math.min(a.z, b.z, c.z) / TILE)) !== z) return false; return (end = take(t) === true); }, // one that lies in several squares counts in the first
    });
  }
  /** First hit of a ray, square by square along its way. */
  first(ray: THREE.Ray, max: number): THREE.Intersection | null {
    const o = ray.origin, d = ray.direction, sx = d.x > 0 ? 1 : -1, sz = d.z > 0 ? 1 : -1, dx = Math.abs(TILE / d.x), dz = Math.abs(TILE / d.z); let ix = Math.floor(o.x / TILE), iz = Math.floor(o.z / TILE), best: THREE.Intersection | null = null;
    let tx = d.x ? ((ix + (sx > 0 ? 1 : 0)) * TILE - o.x) / d.x : Infinity, tz = d.z ? ((iz + (sz > 0 ? 1 : 0)) * TILE - o.z) / d.z : Infinity;
    for (let t = 0; t <= max; ) {
      const b = this.at(ix, iz), h = b ? (b.raycastFirst(ray, THREE.DoubleSide, 0, max) as THREE.Intersection | null) : null; if (h && h.distance < max) { best = h; max = h.distance; }
      if (tx < tz) { t = tx; tx += dx; ix += sx; } else { t = tz; tz += dz; iz += sz; } if (t === Infinity) break;
    }
    return best;
  }
}

/** All static collision: terrain, walkable decks and stairs, solid walls, and round posts (trunks, lamps). */
export class World implements WorldQuery {
  private walk: Patches | null = null; private solid: Patches | null = null;
  private walkSoup: Soup = { pos: [], idx: [], count: 0 }; private solidSoup: Soup = { pos: [], idx: [], count: 0 };
  private posts = new Map<number, number[]>(); private post: number[] = []; private cushion: Cushion | null = null;
  private surface: { data: Uint8Array; cols: number; rows: number; x0: number; y1: number; res: number; names: SurfaceType[] } | null = null;
  private ray = new THREE.Ray(); private box = new THREE.Box3(); private seg = new THREE.Line3(); private tp = new THREE.Vector3(); private cp = new THREE.Vector3(); private d = new THREE.Vector3();

  constructor(readonly terrain: TerrainData) {}

  setSurface(s: NonNullable<World['surface']>): void { this.surface = s; }
  /** Where the drawn ground lies some centimetres over the height grid, or under it: the shoes stand on what one sees. */
  setCushion(c: Cushion): void { this.cushion = c; }
  private put(s: Soup, pos: Float32Array, idx: Uint32Array): void {
    const o = new Uint32Array(idx.length); for (let i = 0; i < idx.length; i++) o[i] = idx[i] + s.count; s.pos.push(pos); s.idx.push(o); s.count += pos.length / 3;
  }
  /** Surfaces the player can stand on: stairs, bridge decks, terraces. World units, any winding. */
  addWalkable(pos: Float32Array, idx: Uint32Array): void { this.put(this.walkSoup, pos, idx); }
  /** Things that block: walls, railings, parked cars. */
  addSolid(pos: Float32Array, idx: Uint32Array): void { this.put(this.solidSoup, pos, idx); }
  /** Vertical cylinders [x, z, radius, yBottom, yTop, …]. */
  addPosts(a: ArrayLike<number>): void {
    for (let i = 0; i + 4 < a.length; i += 5) {
      const n = this.post.length; this.post.push(a[i], a[i + 1], a[i + 2], a[i + 3], a[i + 4]);
      const r = a[i + 2] + 0.6, x0 = Math.floor((a[i] - r) / CELL), x1 = Math.floor((a[i] + r) / CELL), z0 = Math.floor((a[i + 1] - r) / CELL), z1 = Math.floor((a[i + 1] + r) / CELL);
      for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) { const k = this.key(x, z), l = this.posts.get(k); if (l) l.push(n); else this.posts.set(k, [n]); }
    }
  }
  private key(x: number, z: number): number { return (x + 4096) * 8192 + (z + 4096); }
  build(): void {
    this.walk = this.walkSoup.count ? new Patches(this.walkSoup) : null; this.solid = this.solidSoup.count ? new Patches(this.solidSoup) : null; this.walkSoup = { pos: [], idx: [], count: 0 }; this.solidSoup = { pos: [], idx: [], count: 0 };
  }

  groundHeight(x: number, z: number): number { const h = this.terrain.height(x, z); return this.cushion ? h + this.cushion.height(x, z) : h; }
  groundNormal(x: number, z: number, out: THREE.Vector3): THREE.Vector3 { return this.terrain.normal(x, z, out); }
  /** The highest floor below `fromY`. */
  floorHeight(x: number, z: number, fromY: number): number {
    let y = this.groundHeight(x, z); this.ray.origin.set(x, fromY, z); this.ray.direction.set(0, -1, 0);
    if (this.walk) { const h = this.walk.first(this.ray, 60); if (h && (h.point.y > y || y > fromY)) y = h.point.y; }
    return y;
  }
  surfaceAt(x: number, z: number): SurfaceType {
    const s = this.surface; if (!s) return 'grass';
    const c = Math.floor((x - s.x0) / s.res), r = Math.floor((s.y1 + z) / s.res); if (c < 0 || r < 0 || c >= s.cols || r >= s.rows) return 'grass';
    return s.names[s.data[r * s.cols + c]] ?? 'grass';
  }
  private hitPost = 0;
  /** Metres along a ray to the nearest trunk or post, or Infinity. A camera ray looks at one or two of the 8 m cells. */
  private rayPosts(o: THREE.Vector3, d: THREE.Vector3, max: number): number {
    const p = this.post, a = d.x * d.x + d.z * d.z; let best = Infinity; if (!p.length || a < 1e-8) return best;
    let cx = Math.floor(o.x / CELL), cz = Math.floor(o.z / CELL); const sx = d.x > 0 ? 1 : -1, sz = d.z > 0 ? 1 : -1, ix = Math.abs(CELL / d.x), iz = Math.abs(CELL / d.z);
    let tx = d.x ? ((cx + (sx > 0 ? 1 : 0)) * CELL - o.x) / d.x : Infinity, tz = d.z ? ((cz + (sz > 0 ? 1 : 0)) * CELL - o.z) / d.z : Infinity;
    for (let t = 0; t < Math.min(max, best); ) {
      const l = this.posts.get(this.key(cx, cz));
      if (l) for (const i of l) {
        const fx = o.x - p[i], fz = o.z - p[i + 1], b = fx * d.x + fz * d.z, c = fx * fx + fz * fz - p[i + 2] * p[i + 2]; if (c <= 0 || b >= 0) continue; const q = b * b - a * c; if (q < 0) continue;
        const s = (-b - Math.sqrt(q)) / a, y = o.y + d.y * s; if (s < Math.min(max, best) && y >= p[i + 3] && y <= p[i + 4]) { best = s; this.hitPost = i; }
      }
      if (tx < tz) { t = tx; tx += ix; cx += sx; } else { t = tz; tz += iz; cz += sz; }
    }
    return best;
  }
  raycast(origin: THREE.Vector3, dir: THREE.Vector3, max: number, terrain = false): RayHit | null {
    let best: RayHit | null = null; this.ray.origin.copy(origin); this.ray.direction.copy(dir);
    for (const b of [this.solid, this.walk]) {
      const lim: number = best ? (best as RayHit).distance : max, h: THREE.Intersection | null = b ? b.first(this.ray, lim) : null;
      if (h && h.distance < lim) best = { distance: h.distance, point: h.point.clone(), normal: h.face ? h.face.normal.clone() : new THREE.Vector3(0, 1, 0), surface: 'stone' };
    }
    const lp: number = best ? (best as RayHit).distance : max, sp = this.rayPosts(origin, dir, lp); // 'wood': the camera slides round a trunk but pulls in before a wall
    if (sp < lp) { const i = this.hitPost, q = origin.clone().addScaledVector(dir, sp); best = { distance: sp, point: q, normal: new THREE.Vector3(q.x - this.post[i], 0, q.z - this.post[i + 1]).normalize(), surface: 'wood' }; }
    if (terrain) {
      const lim = best?.distance ?? max; let prev = 0, dy = origin.y - this.groundHeight(origin.x, origin.z);
      for (let t = Math.min(0.5, lim); dy > 0; t = Math.min(lim, t + Math.max(0.5, t * 0.03))) {
        const y = origin.y + dir.y * t - this.groundHeight(origin.x + dir.x * t, origin.z + dir.z * t);
        if (y <= 0) { const s = prev + ((t - prev) * dy) / (dy - y), p = origin.clone().addScaledVector(dir, s); best = { distance: s, point: p, normal: this.terrain.normal(p.x, p.z, new THREE.Vector3()), surface: this.surfaceAt(p.x, p.z) }; break; }
        prev = t; dy = y; if (t >= lim) break;
      }
    }
    return best;
  }
  resolveCapsule(pos: THREE.Vector3, radius: number, height: number): boolean {
    let touched = false; const lo = pos.y + STEP, hi = pos.y + height;
    const cell = this.posts.get(this.key(Math.floor(pos.x / CELL), Math.floor(pos.z / CELL)));
    if (cell) for (const i of cell) {
      const p = this.post; if (p[i + 4] < lo || p[i + 3] > hi) continue;
      const dx = pos.x - p[i], dz = pos.z - p[i + 1], r = p[i + 2] + radius, d2 = dx * dx + dz * dz;
      if (d2 < r * r) { const d = Math.sqrt(d2) || 1e-4; pos.x += (dx / d) * (r - d); pos.z += (dz / d) * (r - d); touched = true; }
    }
    if (this.solid) for (let it = 0; it < 3; it++) {
      const s = this.seg; s.start.set(pos.x, lo + radius * 0.5, pos.z); s.end.set(pos.x, hi - radius, pos.z); const sx = s.start.x, sz = s.start.z;
      this.box.min.set(pos.x - radius, lo, pos.z - radius); this.box.max.set(pos.x + radius, hi, pos.z + radius); let any = false;
      this.solid.near(this.box, (tri) => {
        if ((tri.a.y < lo && tri.b.y < lo && tri.c.y < lo) || (tri.a.y > hi && tri.b.y > hi && tri.c.y > hi)) return false; // a ledge that is walked over must not push aside
        const d = tri.closestPointToSegment(s, this.tp, this.cp); if (d >= radius) return false;
        this.d.subVectors(this.cp, this.tp); this.d.y = 0; if (this.d.lengthSq() < 1e-10) { tri.getNormal(this.d); this.d.y = 0; if (this.d.lengthSq() < 1e-6) return false; }
        this.d.normalize().multiplyScalar(radius - d + 1e-4); s.start.add(this.d); s.end.add(this.d); any = true; return false;
      });
      if (!any) break; pos.x += s.start.x - sx; pos.z += s.start.z - sz; touched = true;
    }
    return touched;
  }
}
