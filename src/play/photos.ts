import * as THREE from 'three';
import type { Text } from '../ui/host.ts';
import type { Core } from './play.ts';

type P2 = readonly [number, number];
/** Something that can be in a picture: a building as its outline drawn up to the eaves, a work of art as a post of its size, a lawn as its ground. */
export interface Subject { id: string; name: Text; ring: readonly P2[] | null; x: number; y: number; r: number; base: number; h: number; kind: 'building' | 'thing' | 'open' }
export interface Seen { s: Subject; /** Part of the picture it fills. */ share: number; /** Part of that which lies around the middle and not along the edge. */ mid: number; /** Part of it that something stands in front of. */ hidden: number }

/** As it reads in the middle of a sentence. */
const brief = (t: Text): Text => ({ en: t.en.replace(/\s*\([^)]*\)|:.*$/g, '').replace(/^The /, 'the '), zh: t.zh.replace(/\s*[(（][^)）]*[)）]/g, '') });

// ---- polygons on the picture ----
function hull(p: P2[]): P2[] { const s = [...p].sort((a, b) => a[0] - b[0] || a[1] - b[1]), half = (l: P2[]): P2[] => { const o: P2[] = []; for (const q of l) { while (o.length > 1 && (o[o.length - 1][0] - o[o.length - 2][0]) * (q[1] - o[o.length - 2][1]) - (o[o.length - 1][1] - o[o.length - 2][1]) * (q[0] - o[o.length - 2][0]) <= 0) o.pop(); o.push(q); } o.pop(); return o; }; return s.length < 3 ? s : [...half(s), ...half(s.reverse())]; }
const area = (p: readonly P2[]): number => { let a = 0; for (let i = 0, j = p.length - 1; i < p.length; j = i++) a += p[j][0] * p[i][1] - p[i][0] * p[j][1]; return Math.abs(a) / 2; };
function clip(p: P2[], w: number, h: number): P2[] {
  let o = p; for (const [ax, lim, sg] of [[0, w, 1], [0, -w, -1], [1, h, 1], [1, -h, -1]] as const) { const q: P2[] = []; for (let i = 0; i < o.length; i++) { const a = o[i], b = o[(i + 1) % o.length], ia = a[ax] * sg <= lim * sg, ib = b[ax] * sg <= lim * sg; if (ia) q.push(a); if (ia !== ib) { const t = (lim - a[ax]) / (b[ax] - a[ax]); q.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]); } } o = q; } return o;
}
const within = (r: readonly P2[], x: number, y: number): boolean => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) if (r[i][1] > y !== r[j][1] > y && x < ((r[j][0] - r[i][0]) * (y - r[i][1])) / (r[j][1] - r[i][1]) + r[i][0]) c = !c; return c; };
/** Metres along a ray in plan until it meets an outline. */
function meets(r: readonly P2[], x: number, y: number, dx: number, dy: number): number { let best = Infinity; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const ax = r[j][0] - x, ay = r[j][1] - y, bx = r[i][0] - r[j][0], by = r[i][1] - r[j][1], q = dx * by - dy * bx; if (Math.abs(q) < 1e-12) continue; const t = (ax * by - ay * bx) / q, u = (ax * dy - ay * dx) / q; if (t > 0 && u >= 0 && u <= 1 && t < best) best = t; } return best; }
const gap = (r: readonly P2[], x: number, y: number): number => { let d = 1e9; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const ax = r[j][0], ay = r[j][1], dx = r[i][0] - ax, dy = r[i][1] - ay, l = dx * dx + dy * dy, k = l ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / l)) : 0; d = Math.min(d, Math.hypot(ax + dx * k - x, ay + dy * k - y)); } return d; };

/** Looks at a picture as the camera sees it and says what is in it, for the caption: how large each thing is, whether it is in the middle, and what stands in front. */
export class PhotoEye {
  subjects: Subject[] = []; private trees: { n: number; f: Float32Array; green: Uint8Array; base: Uint8Array } | null = null; private asked = false; private wood = new Uint32Array(0); private v = new THREE.Vector3(); private o = new THREE.Vector3(); private inv = new THREE.Matrix4();
  constructor(private core: Core) {}
  /** Outlines and heights from the map, sizes of the works from the props. */
  prepare(): void {
    const c = this.core, tall = new Map((c.deps.atlas?.buildings ?? []).map((b) => [b.ring as readonly P2[], b.h])), size = new Map((c.deps.props?.sights?.() ?? []).map((s) => [s.id, s])); this.subjects = [];
    for (const m of c.marks) { if (m.kind === 'thing' && [...c.arts.values()].some((a) => a.id === m.id || Math.hypot(a.x - m.x, a.y - m.y) < 3)) continue; /* the work itself is in the list */ const w = m.box, r = Math.hypot(w[2] - w[0], w[3] - w[1]) / 2; this.subjects.push({ id: m.id, name: brief(c.places.get(m.id)?.name ?? m.name), ring: m.ring, x: m.ring ? (w[0] + w[2]) / 2 : m.x, y: m.ring ? (w[1] + w[3]) / 2 : m.y, r: Math.max(1.5, r), base: 0, h: m.kind === 'open' ? 0.3 : m.ring ? tall.get(m.ring) ?? 12 : m.id.includes('gate') ? 6 : 3, kind: m.kind }); }
    for (const a of c.arts.values()) { const s = size.get(a.id); if (s) this.subjects.push({ id: a.id, name: a.title, ring: null, x: s.x, y: -s.z, r: Math.max(0.8, Math.min(3, s.height * 0.45)), base: 0, h: s.height, kind: 'thing' }); } for (const s of this.subjects) s.base = c.floor(s.x, -s.y);
  }
  /** The crowns, once somebody takes the camera out. */
  async forest(): Promise<void> { if (this.asked) return; this.asked = true; try { const a = this.core.ctx.assets, w = await a.json<{ trees: { count: number; file: string } }>('world/world.json'), b = await a.bytes(w.trees.file), n = w.trees.count; this.trees = { n, f: new Float32Array(b, 0, n * 5), green: new Uint8Array(b, n * 20, n), base: new Uint8Array(b, n * 22, n) }; } catch (e) { console.warn('photos: no trees', e); } }

  /** What somebody would say this is a picture of, the most prominent first. A wall along the edge counts less than what stands in the middle, and nobody names a sliver between two trees. `frame`: width and height of the picture as parts of the view. */
  look(frame: { w: number; h: number } = { w: 1, h: 1 }): Seen[] {
    this.gather(); const out: { q: Seen; v: number }[] = []; for (const s of this.subjects) { const q = this.measure(s, frame), seen = q ? q.share * (1 - q.hidden) : 0; if (q && seen > (s.kind === 'thing' ? 0.003 : 0.015)) out.push({ q, v: seen * (0.3 + 0.7 * q.mid) * (s.kind === 'thing' ? 5 : s.kind === 'open' ? 0.35 : 1) }); }
    out.sort((a, b) => b.v - a.v); return out.filter((o) => o.v >= out[0].v * 0.12).map((o) => o.q);
  }
  /** The trees in front of the camera: a few thousand of a hundred thousand. */
  private gather(): void { const t = this.trees; if (!t) return; const cam = this.core.ctx.camera; cam.updateMatrixWorld(); const p = this.o.setFromMatrixPosition(cam.matrixWorld), d = cam.getWorldDirection(this.v), l: number[] = [], { n, f } = t; for (let i = 0; i < n; i++) { const x = f[i] - p.x, z = f[n + i] - p.z, q = x * x + z * z; if (q < 170000 && x * d.x + z * d.z > -8) l.push(i); } this.wood = Uint32Array.from(l); }
  private measure(s: Subject, frame: { w: number; h: number }): Seen | null {
    const cam = this.core.ctx.camera; cam.updateMatrixWorld(); const m = this.inv.copy(cam.matrixWorld).invert(), at = this.o.setFromMatrixPosition(cam.matrixWorld), dist = Math.max(0.1, s.ring ? (within(s.ring, at.x, -at.z) ? 0 : gap(s.ring, at.x, -at.z)) : Math.hypot(s.x - at.x, -s.y - at.z)), ty = Math.tan((cam.getEffectiveFOV() * Math.PI) / 360), tx = ty * cam.aspect; if (dist > (s.kind === 'thing' ? 130 : 420)) return null;
    // The body in the camera's own frame; what lies behind the lens is cut away.
    const pts: P2[] = [], n = s.ring ? s.ring.length : 6, low = new Float32Array(n * 3), top = new Float32Array(n * 3), put = (x: number, y: number, z: number) => { pts.push([x / -z / tx, y / -z / ty]); }, edge = (a: Float32Array, i: number, b: Float32Array, j: number) => { const za = a[i * 3 + 2], zb = b[j * 3 + 2], N = -0.5; if (za < N) put(a[i * 3], a[i * 3 + 1], za); if (za < N !== zb < N) { const t = (N - za) / (zb - za); put(a[i * 3] + (b[j * 3] - a[i * 3]) * t, a[i * 3 + 1] + (b[j * 3 + 1] - a[i * 3 + 1]) * t, N - 1e-6); } };
    for (let i = 0; i < n; i++) { const x = s.ring ? s.ring[i][0] : s.x + Math.cos((i / 6) * 6.283) * s.r, z = s.ring ? -s.ring[i][1] : -s.y + Math.sin((i / 6) * 6.283) * s.r; this.v.set(x, s.base, z).applyMatrix4(m).toArray(low, i * 3); this.v.set(x, s.base + s.h, z).applyMatrix4(m).toArray(top, i * 3); }
    for (let i = 0; i < n; i++) { const j = (i + 1) % n; edge(low, i, low, j); edge(top, i, top, j); edge(low, i, top, i); } if (pts.length < 3) return null;
    const seen = clip(hull(pts), frame.w, frame.h), a = seen.length > 2 ? area(seen) : 0, share = a / (4 * frame.w * frame.h); if (share < 0.003) return null; const core = clip(seen, frame.w * 0.6, frame.h * 0.8), out: Seen = { s, share, mid: core.length > 2 ? area(core) / a : 0, hidden: 0 }; this.front(out, seen, cam, tx, ty); return out;
  }
  /** A handful of rays through the picture: how many reach it? */
  private front(o: Seen, seen: P2[], cam: THREE.PerspectiveCamera, tx: number, ty: number): void {
    const s = o.s, open = s.kind === 'open'; let x0 = 9, x1 = -9, y0 = 9, y1 = -9; for (const [x, y] of seen) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } const from = new THREE.Vector3().setFromMatrixPosition(cam.matrixWorld), d = new THREE.Vector3(), w = this.core.ctx.world; let n = 0, hidden = 0;
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) {
      const u = x0 + ((x1 - x0) * (i + 0.5)) / 3, v = y0 + ((y1 - y0) * (j + 0.6)) / 3.2; if (!within(seen, u, v)) continue; d.set(u * tx, v * ty, -1).transformDirection(cam.matrixWorld); const flat = Math.hypot(d.x, d.z); if (flat < 0.05) continue;
      if (open) { const t = d.y < -0.004 ? (s.base - from.y) / d.y : 0; if (t <= 0 || !within(s.ring!, from.x + d.x * t, -from.z - d.z * t)) continue; n++; if (w.raycast(from, d, Math.max(0.5, t * 0.92 - 1), false) || this.leaves(from, d, t - 2) > 0.62) hidden++; continue; } // where the ray meets the ground
      let t = Infinity; if (s.ring) t = within(s.ring, from.x, -from.z) ? 0 : meets(s.ring, from.x, -from.z, d.x, -d.z); else { const along = ((s.x - from.x) * d.x + (-s.y - from.z) * d.z) / (flat * flat), px = from.x + d.x * along - s.x, pz = from.z + d.z * along + s.y; if (along > 0 && Math.hypot(px, pz) < s.r * 1.4) t = along; } if (!Number.isFinite(t)) continue; const y = from.y + d.y * t; if (y < s.base - 1.5 || y > s.base + s.h + 2) continue; n++;
      const far = t - Math.max(1.5, s.ring ? 0 : s.r), h = far > 0.5 ? w.raycast(from, d, far, true) : null; if ((h && !(s.ring && gap(s.ring, h.point.x, -h.point.z) < 3)) || this.leaves(from, d, t - 2) > 0.62) hidden++;
    } o.hidden = n ? hidden / n : 0.5;
  }
  /** How much a ray is dimmed by the crowns it passes: thick in summer, twigs in winter. */
  private leaves(p: THREE.Vector3, d: THREE.Vector3, far: number): number {
    const t = this.trees; if (!t || far < 2) return 0; const { n, f } = t, bare = { spring: 0.3, summer: 0.5, autumn: 0.34, winter: 0.05 }[this.core.ctx.env.season], l2 = d.x * d.x + d.z * d.z; let thick = 0;
    for (let j = 0; j < this.wood.length && thick < 3; j++) { const i = this.wood[j], x = f[i] - p.x, z = f[n + i] - p.z, r = f[4 * n + i], a = (x * d.x + z * d.z) / l2; if (a < 0.5 || a > far + r) continue; const ex = x - d.x * a, ez = z - d.z * a; if (ex * ex + ez * ez > r * r) continue; const h = f[3 * n + i], b = t.base[i] / 255, c = f[2 * n + i] + (h * (1 + b)) / 2 - p.y, q = Math.max(0.5, (h * (1 - b)) / 2); // the crown as an egg: scale it to a ball
      const dx = d.x / r, dy = d.y / q, dz = d.z / r, ox = -x / r, oy = -c / q, oz = -z / r, A = dx * dx + dy * dy + dz * dz, B = ox * dx + oy * dy + oz * dz, C = ox * ox + oy * oy + oz * oz - 1, D = B * B - A * C; if (D <= 0) continue; const s = Math.sqrt(D), t0 = Math.max(0, (-B - s) / A), t1 = Math.min(far, (-B + s) / A); if (t1 > t0) thick += (t1 - t0) * (t.green[i] ? 0.55 : bare); }
    return 1 - Math.exp(-thick);
  }
}
