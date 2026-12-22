// Walks every walkway of the campus with the player's own collision capsule and lists where a visitor would be stopped,
// drop, or be pushed aside.   node tools/shot.mjs --page dev/audit.html --eval "window.__audit" --timeout 120
import * as THREE from 'three';
import { createCampus, loadCollision, loadModules } from '../src/play/boot.ts';
import { STEP } from '../src/world/query.ts';
interface Nav { kinds: string[]; nodes: [number, number][]; edges: [number, number, number, number][] }
export interface Finding { x: number; z: number; y: number; why: 'blocked' | 'ledge' | 'pushed'; amount: number; kind: string; edge: number }
const q = new URLSearchParams(location.search), c = await createCampus(document.getElementById('app')!, 'low'); await loadModules(c, new Set(['sky', 'crowd', ...(q.get('skip') ?? '').split(',')])); await loadCollision(c);
const nav = await c.engine.assets.json<Nav>('world/nav.json'), w = c.world, out: Finding[] = [], p = new THREE.Vector3(), a = new THREE.Vector3(), R = 0.32, H = 1.75; let metres = 0;
for (let e = 0; e < nav.edges.length; e++) {
  const [i, j, , k] = nav.edges[e], kind = nav.kinds[k]; if (kind === 'road' || kind === 'indoor') continue; const [x0, z0] = nav.nodes[i], [x1, z1] = nav.nodes[j], l = Math.hypot(x1 - x0, z1 - z0), n = Math.max(1, Math.ceil(l / 0.4)); if (Math.max(Math.abs(x0 - 100), Math.abs(x1 - 100)) > 715 || Math.max(Math.abs(z0 + 240), Math.abs(z1 + 240)) > 715) continue; metres += l;
  // Both directions: stairs and kerbs are not symmetric.
  for (const dir of [1, -1]) {
    let y = NaN; for (let s = 0; s <= n; s++) {
      const t = dir > 0 ? s / n : 1 - s / n, x = x0 + (x1 - x0) * t, z = z0 + (z1 - z0) * t, g = w.groundHeight(x, z); const from = Number.isNaN(y) ? g + 2.2 : y + STEP, f = w.floorHeight(x, z, from);
      if (!Number.isNaN(y) && y - f > 0.55) out.push({ x, z, y: f, why: 'ledge', amount: y - f, kind, edge: e }); else if (!Number.isNaN(y) && f > y + STEP) out.push({ x, z, y: f, why: 'blocked', amount: f - y, kind, edge: e }); y = f; if (dir < 0) continue;
      p.set(x, f, z); a.copy(p); w.resolveCapsule(p, R, H); const d = Math.hypot(p.x - x, p.z - z); if (d > 0.45) { a.copy(p); w.resolveCapsule(a, R, H); const still = Math.hypot(a.x - p.x, a.z - p.z) > 0.05; out.push({ x, z, y: f, why: still || d > 1.2 ? 'blocked' : 'pushed', amount: d, kind, edge: e }); }
    }
  }
}
// One entry per spot: findings within 3 m of each other are the same problem.
const spots: (Finding & { n: number })[] = []; for (const f of out.sort((u, v) => v.amount - u.amount)) { const s = spots.find((o) => o.why === f.why && Math.hypot(o.x - f.x, o.z - f.z) < 3); if (s) s.n++; else spots.push({ ...f, n: 1 }); }
const round = (v: number) => Math.round(v * 100) / 100, count: Record<string, number> = {}; for (const s of spots) count[s.why] = (count[s.why] ?? 0) + 1;
const audit = { km: round(metres / 1000), failed: c.failed, spots: spots.length, count, worst: spots.filter((s) => s.why !== 'pushed').slice(0, 400).map((s) => [s.why, round(s.x), round(s.z), round(s.y), round(s.amount), s.kind, s.n]), pushed: spots.filter((s) => s.why === 'pushed').slice(0, 200).map((s) => [round(s.x), round(s.z), round(s.amount), s.kind, s.n]) };
Object.assign(window, { __audit: audit, __campus: c, __ready: true });
