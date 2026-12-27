import * as THREE from 'three';
import type { WorldQuery } from '../core/types.ts';
import { SHOTS } from '../player/camera.ts';
import type { Crowns } from '../player/crowns.ts';
import { HEIGHT, inside, RADIUS, type Bounds } from '../player/motor.ts';
import type { Landed, Landing } from '../ui/host.ts';
import { Flood } from './wayout.ts';

const UP = new THREE.Vector3(0, 1, 0), DOWN = new THREE.Vector3(0, -1, 0);
/** Metres free on all sides of him, and so much farther from where he pointed may a place be that has the next better one. */
const ROOMS = [[1, 0], [0.62, 3.5], [RADIUS + 0.05, 8]] as const;
/** Metres: from one try to the next; how uneven the ground under his feet may be; how high everything above him has to be. */
const RING = 0.9, STEP = 0.55, UNEVEN = 0.3, TILT = 0.5, HEAD = 2.7;
/** Cells of the search for a way from there: after that many the place is open enough. How often it is made, and how many places are looked at. */
const OPEN = 2600, FLOODS = 6, TRIES = 18;
/** So good a place is taken at once; and what a metre farther from where he pointed costs. */
const GOOD = 0.8, METRE = 0.035;
/** Where it is certain what he looks at he may turn aside from it that far, for the sake of the lens behind him. Radians. */
const ASIDE = [0, 0.2, -0.2, 0.38, -0.38] as const;
/** The same before a small thing: he turns so far that it is seen beside him, on his right if possible. */
const BESIDE = [-0.3, -0.42, 0.44, -0.2, 0] as const;
/** Radians to both sides of the middle of the picture where nothing should stand close before the lens: near enough to each other that no young tree fits in between. How far one sees is asked only of the inner ones. */
const ACROSS = [0, 0.15, -0.15, 0.3, -0.3, 0.45, -0.45, 0.6, -0.6] as const, INNER = 0.4;

interface Try { x: number; y: number; z: number; v: number }

/**
 * Finds a good place for somebody who is set down on the campus: level ground with room around him and nothing over his head, not among shrubs or low boughs, not on a wall, on steps or
 * in the water, not among people who stand together, not in a gap between two houses, and one from which he gets on: a closed court or the far side of a fence is none. There he looks where something is to be seen, and the
 * lens behind him has room as well, with no leaves, hedge, post or wall between the two.
 */
export class Lander {
  private flood: Flood; private p = new THREE.Vector3(); private o = new THREE.Vector3(); private d = new THREE.Vector3(); /** Shrubs round there: x, y, z, height, radius. */ private low: number[] = [];
  constructor(private world: WorldQuery, private bounds: () => Bounds, private crowns: () => Crowns | null, private bushes: (x: number, z: number, r: number) => number[], /** Whether somebody stands or sits there. */ private folk: (x: number, z: number, r: number) => boolean = () => false) { this.flood = new Flood(world); }

  /** Null: there is no such place within reach. */
  find(w: Landing): Landed | null {
    const open: Try[] = [], seen: Try[] = [], goals = this.goals(w), f = this.flood; let floods = 0, shut = false, high = -Infinity, best: Landed | null = null; this.low = this.bushes(w.x, w.z, w.reach + 6);
    for (let r = 0; r <= w.reach + ROOMS[2][1]; r += RING) {
      if (r <= w.reach) this.ring(w, r, open); open.sort((a, b) => a.v - b.v);
      while (open.length && open[0].v <= r) { // nothing farther out can be better than these
        const q = open.shift()!; if (seen.some((s) => Math.hypot(s.x - q.x, s.z - q.z) < 1.4) || (shut && f.has(q.x, q.y, q.z))) continue;
        const [heading, good] = this.look(q, w), v = good - METRE * q.v; if (v > high) { if (floods++ >= FLOODS) return best; f.start(q.x, q.y, q.z, goals, goals.length / 3); f.work(OPEN); shut = f.state === 'shut'; if (shut) continue; high = v; best = { x: q.x, y: q.y, z: q.z, heading, good }; if (good > GOOD) return best; }
        if (seen.push(q) >= TRIES) return best;
      }
    }
    return best;
  }
  /** The places at so many metres where one stands well. */
  private ring(w: Landing, r: number, to: Try[]): void {
    for (let i = 0, n = Math.max(1, Math.round(r * 5)); i < n; i++) {
      const a = (i / n) * Math.PI * 2 + r, x = w.x + Math.sin(a) * r, z = w.z + Math.cos(a) * r; if (!inside(x, z, this.bounds()) || (w.fits && !w.fits(x, z))) continue; const y = this.level(x, z, w.y); if (y === null || this.shrub(x, y, z) || this.folk(x, z, 1.7)) continue; const k = this.room(x, y, z); if (k >= 0) to.push({ x, y, z, v: r + ROOMS[k][1] });
    }
  }
  /** The points of the walkways round there, each at its height. */
  private goals(w: Landing): number[] { const o: number[] = [], q = this.world; for (let i = 0; i + 1 < w.ways.length; i += 2) { const x = w.ways[i], z = w.ways[i + 1], g = q.groundHeight(x, z); o.push(x, Math.max(g, q.floorHeight(x, z, g + 3)), z); } return o; }

  /** The height of the ground, if one stands well on it. `from`: there are several floors, and the one at about this height is meant. */
  private level(x: number, z: number, from?: number): number | null {
    const w = this.world, g = w.groundHeight(x, z), y = from === undefined ? Math.max(g, w.floorHeight(x, z, g + 3)) : w.floorHeight(x, z, from + 0.6); if (y - g < 0.3 && /water|mulch/.test(w.surfaceAt(x, z))) return null;
    let a = 0, b = 0; for (let i = 0; i < 4; i++) { const u = Math.sin((i * Math.PI) / 4) * STEP, v = Math.cos((i * Math.PI) / 4) * STEP, p = w.floorHeight(x + u, z + v, y + 0.7) - y, q = w.floorHeight(x - u, z - v, y + 0.7) - y; a = Math.max(a, Math.abs(p), Math.abs(q)); b = Math.max(b, Math.abs(p - q)); }
    return a > UNEVEN || b > TILT ? null : y;
  }
  /** Whether he would stand in a shrub. */
  private shrub(x: number, y: number, z: number): boolean { const l = this.low; for (let i = 0; i < l.length; i += 5) if (Math.hypot(l[i] - x, l[i + 2] - z) < l[i + 4] + 0.25 && Math.abs(l[i + 1] - y) < 2) return true; return false; }
  /** How much room he has: a number of ROOMS, or −1. */
  private room(x: number, y: number, z: number): number {
    const w = this.world, { p, o } = this; if (w.raycast(o.set(x, y + 1, z), UP, HEAD - 1) || w.raycast(o, DOWN, 0.94)) return -1; // a stair over his head, a bench under his feet
    for (let k = 0; k < ROOMS.length; k++) { p.set(x, y, z); w.resolveCapsule(p, ROOMS[k][0], HEIGHT); if (Math.hypot(p.x - x, p.z - z) < 0.02) return k; } return -1;
  }
  /** Metres one sees from there in a direction, at the height of the eyes. */
  private free(q: Try, a: number, far: number, up = 1.55): number { return this.world.raycast(this.o.set(q.x, q.y + up, q.z), this.d.set(Math.sin(a), 0, -Math.cos(a)), far, far > 6)?.distance ?? far; }
  /** How well the lens sees somebody who looks that way, 0 to 1: it is as far back as it wants to be, with no leaves round it, no shrub before his legs, and no trunk or post close before it. */
  private lens(q: Try, a: number): number {
    const { dist, up, down, side } = SHOTS.walk, { o, d, p, world: w, low } = this, s = Math.sin(a), c = Math.cos(a), rise = Math.tan(-down), x = q.x + c * side, z = q.z + s * side; o.set(x, q.y + up, z); d.set(-s, rise, c).normalize();
    let k = Math.min((w.raycast(o, d, dist + 0.3, true)?.distance ?? 99) - 0.3, dist); k = Math.min(k, this.crowns()?.free(o, d, dist) ?? dist) / dist; if (k <= 0.1) return 0; const tree = this.crowns();
    const far = k * dist; p.copy(o).addScaledVector(d, far); const ly = p.y, lx = p.x, lz = p.z; // from his knees to the lens
    let hid = w.raycast(o.set(q.x, q.y + 0.45, q.z), d.set(lx - q.x, ly - q.y - 0.45, lz - q.z).normalize(), far - 0.2, true) ? 0.4 : 0; for (let i = 0; i < low.length; i += 5) { const t = (low[i] - q.x) * -s + (low[i + 2] - q.z) * c, e = Math.abs((low[i] - q.x) * c + (low[i + 2] - q.z) * s), r = low[i + 4]; if (t < 0.2 || t > far + r + 0.2 || e > r + 0.3) continue; const over = low[i + 1] + low[i + 3] - (q.y + 0.45 + ((ly - q.y - 0.45) * Math.min(t, far)) / far); if (over > 0) hid = Math.max(hid, t > far - r - 0.5 ? 0.85 : Math.min(0.7, 0.25 + over)); }
    let see = 0, near = 7; for (const u of ACROSS) { const mid = Math.abs(u) < INNER, far = mid ? 7 : 2, e = w.raycast(o.set(lx, ly, lz), d.set(Math.sin(a + u), -rise * 0.4, -Math.cos(a + u)).normalize(), far, mid)?.distance ?? far; if (mid) see += e / 7 / 5; near = Math.min(near, mid ? e : e * 1.6); } return k * (1 - hid) * (0.25 + 0.75 * see) * Math.min(1, 0.6 + near / 7.5) /* a trunk close before the lens takes a third of the picture */ * (tree?.among(lx, ly, lz) ? 0.35 : 1) * (this.folk(lx, lz, 0.9) || this.folk((q.x + lx) / 2, (q.z + lz) / 2, 0.8) ? 0.3 : 1) * (w.raycast(o.set(lx, ly, lz), UP, 9) ? 0.5 : 1) /* a deck over it, which it would have to pass on its way down */;
  }
  /** Whether it is open round there, 0 to 1: a gap between two houses is not. */
  private open(q: Try): number { let n = 0; for (let i = 0; i < 12; i++) if (this.free(q, (i / 6) * Math.PI, 5, 1.1) >= 5) n++; return Math.min(1, n / 7); }

  /** Where he looks from there, degrees (0 north and 90 east): toward the best that can be seen, or where the view is free the farthest. And how good a place that makes it, 0 to 1. */
  private look(q: Try, w: Landing): [number, number] {
    let best = 0, high = 0, lens = 0; const deg = (a: number): number => ((a * 180) / Math.PI + 360) % 360, tree = this.crowns(), open = (0.35 + 0.65 * this.open(q)) * (tree?.among(q.x, q.y + 1.75, q.z) ? 0.5 : tree?.among(q.x, q.y + 2.5, q.z) ? 0.78 : 1);
    if (w.at) { const dx = w.at[0] - q.x, dz = w.at[1] - q.z, a = Math.atan2(dx, -dz), far = Math.min(12, Math.max(0.5, Math.hypot(dx, dz) - 2)); best = a; for (const s of w.beside ? BESIDE : ASIDE) { const l = this.lens(q, a + s), v = l * (0.4 + (0.6 * this.free(q, a, far)) / far) - (w.beside ? 0.02 : 0.4) * Math.abs(s); if (v > high) { high = v; best = a + s; } if (v > GOOD) break; } return [deg(best), high * open]; }
    for (const [a, worth] of w.sights) { const v0 = worth * (0.2 + 0.8 * (this.free(q, a, 16) / 16)); if (v0 <= high) continue; const l = this.lens(q, a), v = v0 * (0.15 + 0.85 * l * l); if (v > high) { high = v; best = a; lens = l; } }
    if (high < 0.7) for (let i = 0; i < 24; i++) { const a = (i / 12) * Math.PI, v0 = this.free(q, a, 70) / 70; if (v0 <= high) continue; const l = this.lens(q, a), v = v0 * (0.2 + 0.8 * l * l); if (v > high) { high = v; best = a; lens = l; } }
    return [deg(best), lens * open];
  }
}
