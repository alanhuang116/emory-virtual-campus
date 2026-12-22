import * as THREE from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import type { RayHit, SurfaceType, WorldQuery } from '../core/types.ts';
import type { TerrainData } from './terrainData.ts';

/** Ledges up to this height are walked over, higher ones stop the player. */
export const STEP = 0.45;
const CELL = 8;

interface Soup { pos: Float32Array[]; idx: Uint32Array[]; count: number }

/** All static collision: terrain, walkable decks and stairs, solid walls, and round posts (trunks, lamps). */
export class World implements WorldQuery {
  private walk: MeshBVH | null = null; private solid: MeshBVH | null = null;
  private walkSoup: Soup = { pos: [], idx: [], count: 0 }; private solidSoup: Soup = { pos: [], idx: [], count: 0 };
  private posts = new Map<number, number[]>(); private post: number[] = [];
  private surface: { data: Uint8Array; cols: number; rows: number; x0: number; y1: number; res: number; names: SurfaceType[] } | null = null;
  private ray = new THREE.Ray(); private box = new THREE.Box3(); private seg = new THREE.Line3(); private tp = new THREE.Vector3(); private cp = new THREE.Vector3(); private d = new THREE.Vector3();

  constructor(readonly terrain: TerrainData) {}

  setSurface(s: NonNullable<World['surface']>): void { this.surface = s; }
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
    const make = (s: Soup): MeshBVH | null => {
      if (!s.count) return null;
      const g = new THREE.BufferGeometry(), p = new Float32Array(s.count * 3), n = s.idx.reduce((a, b) => a + b.length, 0), ix = new Uint32Array(n);
      let o = 0; for (const a of s.pos) { p.set(a, o); o += a.length; } o = 0; for (const a of s.idx) { ix.set(a, o); o += a.length; }
      g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setIndex(new THREE.BufferAttribute(ix, 1)); return new MeshBVH(g, { maxLeafSize: 6 } as object);
    };
    this.walk = make(this.walkSoup); this.solid = make(this.solidSoup); this.walkSoup = { pos: [], idx: [], count: 0 }; this.solidSoup = { pos: [], idx: [], count: 0 };
  }

  groundHeight(x: number, z: number): number { return this.terrain.height(x, z); }
  groundNormal(x: number, z: number, out: THREE.Vector3): THREE.Vector3 { return this.terrain.normal(x, z, out); }
  floorHeight(x: number, z: number, fromY: number): number {
    const g = this.terrain.height(x, z); if (!this.walk) return g;
    this.ray.origin.set(x, fromY, z); this.ray.direction.set(0, -1, 0); const h = this.walk.raycastFirst(this.ray, THREE.DoubleSide, 0, 60); if (!h) return g;
    const y = h.point.y; return y > g || g > fromY ? y : g;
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
      const lim: number = best ? (best as RayHit).distance : max, h: THREE.Intersection | null = b ? b.raycastFirst(this.ray, THREE.DoubleSide, 0, lim) : null;
      if (h && h.distance < lim) best = { distance: h.distance, point: h.point.clone(), normal: h.face ? h.face.normal.clone() : new THREE.Vector3(0, 1, 0), surface: 'stone' };
    }
    const lp: number = best ? (best as RayHit).distance : max, sp = this.rayPosts(origin, dir, lp); // 'wood': the camera slides round a trunk but pulls in before a wall
    if (sp < lp) { const i = this.hitPost, q = origin.clone().addScaledVector(dir, sp); best = { distance: sp, point: q, normal: new THREE.Vector3(q.x - this.post[i], 0, q.z - this.post[i + 1]).normalize(), surface: 'wood' }; }
    if (terrain) {
      const lim = best?.distance ?? max; let prev = 0, dy = origin.y - this.terrain.height(origin.x, origin.z);
      for (let t = Math.min(0.5, lim); dy > 0; t = Math.min(lim, t + Math.max(0.5, t * 0.03))) {
        const y = origin.y + dir.y * t - this.terrain.height(origin.x + dir.x * t, origin.z + dir.z * t);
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
      this.solid.shapecast({
        intersectsBounds: (b) => b.intersectsBox(this.box),
        intersectsTriangle: (tri) => {
          const d = tri.closestPointToSegment(s, this.tp, this.cp); if (d >= radius) return false;
          this.d.subVectors(this.cp, this.tp); this.d.y = 0; if (this.d.lengthSq() < 1e-10) { tri.getNormal(this.d); this.d.y = 0; if (this.d.lengthSq() < 1e-6) return false; }
          this.d.normalize().multiplyScalar(radius - d + 1e-4); s.start.add(this.d); s.end.add(this.d); any = true; return false;
        },
      });
      if (!any) break; pos.x += s.start.x - sx; pos.z += s.start.z - sz; touched = true;
    }
    return touched;
  }
}
