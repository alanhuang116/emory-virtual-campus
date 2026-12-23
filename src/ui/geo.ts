import type { AssetLoader } from '../core/types.ts';
import { forest } from '../world/vegetation/woods.ts';
import type { Content, Place } from './content.ts';
import type { WalkGraph } from './graph.ts';
import type { Text } from './host.ts';

export type P2 = [number, number];
/** All coordinates here are campus metres: x east, y north. World z is −y. */
export interface Building { id: string; name: string | null; ring: P2[]; holes: P2[][]; h: number; cx: number; cy: number; box: [number, number, number, number]; area: number; place: Place | null }
export interface Area { id: string; kind: string; name: string | null; ring: P2[]; holes: P2[][] }
export interface PathLine { kind: 'road' | 'service' | 'foot' | 'rail' | 'stream' | 'steps' | string; w: number; pts: P2[]; name?: string; bridge?: boolean; tunnel?: boolean; crossing?: boolean }
/** Views on the one list of trees that the whole game shares: only ever read. `z` is the world's, so north is negative. */
export interface Trees { n: number; x: Float32Array; z: Float32Array; r: Float32Array; h: Float32Array; evergreen: Uint8Array }

/** Somewhere to walk to: a described place, or any named building. Campus metres. */
export interface Spot { id: string; name: Text; /** Goal, usually the entrance. */ x: number; y: number; building: Building | null }

export interface Street { name: string; anchors: { x: number; y: number; len: number; /** Screen angle, always readable. */ ang: number }[] }
export interface Green { name: string; cx: number; cy: number; width: number; water: boolean }

export class Atlas {
  buildings: Building[] = []; areas: Area[] = []; paths: PathLine[] = []; trees: Trees | null = null;
  /** For labels: named buildings, largest first; streets with straight stretches; named lawns, woods and water. */
  named: Building[] = []; streets: Street[] = []; greens: Green[] = []; /** Places, most important first. */ ranked: readonly Place[] = [];
  /** The building a place stands for; places inside another one's building, or made of several, keep to their own point (see `middle`). */
  readonly outline = new Map<string, Building>();
  /** All buildings that belong to a place. */
  readonly parts = new Map<string, readonly Building[]>();
  /** The lawn, field or pond an outdoor place stands on. */
  readonly zone = new Map<string, Area>();

  static async load(assets: Pick<AssetLoader, 'json'>, content: Content): Promise<Atlas> {
    const a = new Atlas(); const quiet = <T>(p: Promise<T>, what: string) => p.catch((e: unknown) => { console.warn(`map: ${what}`, e); return null; });
    const m = await quiet(assets.json<{ buildings: Building[]; areas: Area[]; paths: PathLine[] }>('world/map.json'), 'map.json');
    if (m) {
      a.areas = m.areas; a.paths = m.paths;
      a.buildings = m.buildings.map((b) => { let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const [x, y] of b.ring) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; } const [cx, cy, area] = centroid(b.ring); if (signedArea(b.ring) < 0) b.ring.reverse(); return { ...b, holes: b.holes ?? [], h: b.h || 5, cx, cy, box: [x0, y0, x1, y1], area, place: null } as Building; });
      a.buildings.sort((p, q) => q.box[3] - p.box[3]); // far (north) first, so that nearer walls cover what is behind them
    }
    a.ranked = [...content.places].sort((p, q) => q.weight - p.weight); a.assign(content.places); a.names(); return a;
  }
  placesByRank(): Place[] { return this.ranked.slice(); }
  private names(): void {
    const once = new Set<string>(); this.named = this.buildings.filter((b) => b.name).sort((p, q) => q.area - p.area).filter((b) => !once.has(b.name!) && !!once.add(b.name!));
    this.greens = this.areas.filter((g) => g.name && /grass|wood|water|pitch/.test(g.kind)).map((g) => { const [cx, cy] = centroid(g.ring), xs = g.ring.map((p) => p[0]); return { name: g.name!, cx, cy, width: Math.max(...xs) - Math.min(...xs), water: g.kind === 'water' }; }).filter((g) => !this.ranked.some((p) => Math.hypot(p.x - g.cx, p.y - g.cy) < 40)).sort((p, q) => q.width - p.width);
    const by = new Map<string, Street>();
    for (const l of this.paths) {
      if (!l.name || l.tunnel || !/road|service|foot/.test(l.kind)) continue; const name = l.name.split(';')[0].replace(/ (Northeast|NE)$/, ''); let st = by.get(name); if (!st) by.set(name, (st = { name, anchors: [] }));
      for (let i = 0; i < l.pts.length - 1; ) { let j = i + 1; const a0 = Math.atan2(l.pts[j][1] - l.pts[i][1], l.pts[j][0] - l.pts[i][0]); while (j + 1 < l.pts.length && Math.abs(Math.atan2(Math.sin(Math.atan2(l.pts[j + 1][1] - l.pts[j][1], l.pts[j + 1][0] - l.pts[j][0]) - a0), Math.cos(Math.atan2(l.pts[j + 1][1] - l.pts[j][1], l.pts[j + 1][0] - l.pts[j][0]) - a0))) < 0.16) j++;
        const p = l.pts[i], q = l.pts[j], len = Math.hypot(q[0] - p[0], q[1] - p[1]); let ang = -Math.atan2(q[1] - p[1], q[0] - p[0]); if (ang > Math.PI / 2) ang -= Math.PI; if (ang < -Math.PI / 2) ang += Math.PI; if (len > 24) st.anchors.push({ x: (p[0] + q[0]) / 2, y: (p[1] + q[1]) / 2, len, ang }); i = j; }
    }
    this.streets = [...by.values()].filter((q) => q.anchors.length).map((q) => { q.anchors.sort((u, v) => u.x - v.x); return q; }).sort((p, q) => Math.max(...q.anchors.map((k) => k.len)) - Math.max(...p.anchors.map((k) => k.len)));
  }
  /** Tie each place to its outlines: by OpenStreetMap id where the content names one, else the lawn, field or pond it stands on. The better known place comes first when two share a building. */
  private assign(places: Place[]): void {
    const byId = new Map(this.buildings.map((b) => [b.id, b])), ground = new Map(this.areas.map((g) => [g.id, g]));
    for (const p of [...places].sort((u, v) => v.weight - u.weight)) {
      const own = p.osm.map((id) => byId.get(id)).filter((b): b is Building => !!b);
      if (own.length) { this.parts.set(p.id, own); const main = own.find((b) => !b.place) ?? null; for (const b of own) b.place ??= p; if (main) this.outline.set(p.id, main); else this.outline.set(p.id, own[0]); continue; }
      let zone: Area | null = p.osm.map((id) => ground.get(id)).find((g) => !!g) ?? null, za = 60000; if (!zone) for (const g of this.areas) if (/grass|pitch|track|water|wood|plaza/.test(g.kind)) { const a = Math.abs(signedArea(g.ring)); if (a < za && distanceTo(g.ring, p.x, p.y) < 3) { za = a; zone = g; } } if (zone) this.zone.set(p.id, zone);
    }
  }
  /** `now`: do not wait for the first picture of the campus. */
  async loadTrees(assets: AssetLoader, now = false): Promise<void> {
    try {
      const { n, x, z, h, r, green } = await forest(assets, now); this.trees = { n, x, z, h, r, evergreen: green };
    } catch (e) { console.warn('map: trees', e); }
  }
  spot(p: Place): Spot { return { id: p.id, name: p.name, x: p.x, y: p.y, building: this.outline.get(p.id) ?? null }; }
  spotOf(b: Building): Spot { return b.place ? this.spot(b.place) : { id: b.id, name: { en: b.name ?? '', zh: b.name ?? '' }, x: b.cx, y: b.cy, building: b }; }
  /** Where to set somebody down to see a place: on a walkway, outside every wall, far enough back to take the front in, with nothing in between. */
  vantage(s: Spot, graph: WalkGraph): { x: number; y: number; heading: number } | null {
    const own = s.building, box = own?.box, reach = box ? Math.hypot(box[2] - box[0], box[3] - box[1]) / 2 + 45 : 45, cx = own ? own.cx : s.x, cy = own ? own.cy : s.y; let best: { x: number; y: number } | null = null, low = Infinity;
    const near = this.buildings.filter((b) => b.box[2] > cx - reach - 30 && b.box[0] < cx + reach + 30 && b.box[3] > cy - reach - 30 && b.box[1] < cy + reach + 30);
    const blocked = (x0: number, y0: number, x1: number, y1: number) => near.some((b) => b !== own && crosses(b.ring, x0, y0, x1, y1));
    graph.near(cx, -cy, reach, (x, z) => {
      const y = -z, wall = own ? distanceTo(own.ring, x, y) : Math.hypot(x - s.x, y - s.y); let score = Math.abs(wall - (own ? 16 : 7)) + 0.45 * Math.hypot(x - s.x, y - s.y); if ((own && wall < 3) || score > low) return;
      for (const b of near) if (b !== own && distanceTo(b.ring, x, y) < 2) return; if (blocked(x, y, s.x, s.y)) score += 25; if (score < low) { low = score; best = { x, y }; }
    });
    const home = best ? null : own ?? near.find((b) => inside(b.ring, s.x, s.y)); if (home) { // no walkway anywhere near: before the wall that looks to the nearest street, never inside the house
      const way = graph.snap(s.x, -s.y); for (let i = 0; i < 48; i++) { const a = (i / 24) * Math.PI, dx = Math.sin(a), dy = Math.cos(a); let d = 0; while (d < 160 && distanceTo(home.ring, home.cx + dx * d, home.cy + dy * d) < 12) d += 2; const x = home.cx + dx * d, y = home.cy + dy * d, score = way ? Math.hypot(x - way.x, y + way.z) : d; if (score < low && !near.some((b) => b !== home && distanceTo(b.ring, x, y) < 3)) { low = score; best = { x, y }; } }
    }
    if (!best) return null; const b = best as { x: number; y: number }, far = own && inside(own.ring, s.x, s.y) ? [cx, cy] : [s.x, s.y]; return { ...b, heading: (Math.atan2(far[0] - b.x, far[1] - b.y) * 180) / Math.PI };
  }
  /** Metres from a point to the walls of a place's building (0 inside), or to its point. */
  distance(p: Place, x: number, y: number): number {
    const own = this.parts.get(p.id); if (own) { let d = 1e9; for (const b of own) d = Math.min(d, distanceTo(b.ring, x, y)); return d; }
    const z = this.zone.get(p.id), d = Math.max(0, Math.hypot(p.x - x, p.y - y) - 12); return z ? Math.min(d, distanceTo(z.ring, x, y)) : d;
  }
  /** Where the place is on paper: middle of its building, or its own point. */
  middle(p: Place): [number, number] { const l = this.parts.get(p.id); return l?.length === 1 && l[0].place === p ? [l[0].cx, l[0].cy] : [p.x, p.y]; }
}

export function signedArea(r: P2[]): number { let a = 0; for (let i = 0, j = r.length - 1; i < r.length; j = i++) a += r[j][0] * r[i][1] - r[i][0] * r[j][1]; return a / 2; }
export function centroid(r: P2[]): [number, number, number] {
  let a = 0, x = 0, y = 0; const [ox, oy] = r[0]; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const ax = r[j][0] - ox, ay = r[j][1] - oy, bx = r[i][0] - ox, by = r[i][1] - oy, f = ax * by - bx * ay; a += f; x += (ax + bx) * f; y += (ay + by) * f; }
  if (Math.abs(a) < 1e-6) return [ox, oy, 0]; return [ox + x / (3 * a), oy + y / (3 * a), Math.abs(a / 2)];
}
export function inside(r: P2[], x: number, y: number): boolean { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j]; if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c; } return c; }
/** Does the straight line between two points pass through the outline? */
export function crosses(r: P2[], x0: number, y0: number, x1: number, y1: number): boolean {
  const side = (ax: number, ay: number, bx: number, by: number, px: number, py: number) => (bx - ax) * (py - ay) - (by - ay) * (px - ax);
  for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [ax, ay] = r[j], [bx, by] = r[i]; if (side(x0, y0, x1, y1, ax, ay) > 0 !== side(x0, y0, x1, y1, bx, by) > 0 && side(ax, ay, bx, by, x0, y0) > 0 !== side(ax, ay, bx, by, x1, y1) > 0) return true; } return false;
}
export function distanceTo(r: P2[], x: number, y: number): number {
  if (inside(r, x, y)) return 0; let d = 1e9; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const ax = r[j][0], ay = r[j][1], dx = r[i][0] - ax, dy = r[i][1] - ay, l = dx * dx + dy * dy, k = l ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / l)) : 0, e = Math.hypot(ax + dx * k - x, ay + dy * k - y); if (e < d) d = e; } return d;
}
