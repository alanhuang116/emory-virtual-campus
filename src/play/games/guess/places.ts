import * as THREE from 'three';
import type { WorldQuery } from '../../../core/types.ts';
import type { Crowns } from '../../../player/crowns.ts';
import type { Place } from '../../../ui/content.ts';
import { crosses, distanceTo, inside, type Atlas, type Building, type P2, type PathLine } from '../../../ui/geo.ts';
import type { Landed, Landing } from '../../../ui/host.ts';

/** What sort of place it is: near something well known but seen from another side than usual; on one of the main walks; or somewhere at the back, where hardly anything known is in sight. */
export type Kind = 'near' | 'walk' | 'wild';
/** Somewhere to be set down. x east and y north in campus metres, `up` the height of the floor, `heading` in degrees. */
export interface Nook { kind: Kind; x: number; y: number; up: number; heading: number; /** How much of what a visitor may know is in sight: 0 nothing, 3 a good deal. */ clue: number; /** How good a place it is to stand and to look from, 0 to 1. */ worth: number; /** Chosen for the night: something is to be seen from there after dark, too. */ night: boolean }
type Finder = { find(w: Landing): Landed | null };
type Rnd = () => number; type Light = (x: number, z: number) => number | null;

/** The five rounds, from easy to hard: how much of what one knows should be in sight. */
const ROUNDS: readonly (readonly [Kind, number])[] = [['near', 3.4], ['near', 2.4], ['walk', 1.8], ['walk', 0.8], ['wild', 0.2]];
/** Metres: between two places of one game; from where he comes; between this game and the last ones, first as we would like it and then as it has to be. */
const APART = 150, AWAY = 120, FRESH = [130, 90, 60] as const;
/** So many places of earlier games are remembered: three games. */
const MEMORY = 15;
/** Tries for one place: so many good ones to choose from, and so many altogether. */
const CHOICE = 4, TRIES = 70;
/** Nobody is set down so near to asphalt, nor to a planted bed if he does not stand on a path (metres). Where the ground rises or falls by so much within ten centimetres, there is a step. And a floor so high over the ground is that of a parking deck, or the lid of a pit with machines and a wall round it. */
const KERB = 1.25, TREAD = 0.08, BUILT = 0.4;
/** A house without a name of about this size (square metres) is somebody's home; nobody is set down so near to one (metres). */
const HOME = [70, 450] as const, GARDEN = 38;
/** After dark he has to see something that he may know again: so many of the seven looks into the first picture, ten degrees apart, meet a house with light on it, and one of the three in the middle does, for an upright telephone shows no more than those; and this is the least light that counts (lampLight in bakedLight.ts). */
const LIT = 2, GLOW = 0.02;
/** So high over his feet the leaves have to begin (metres) between the lens behind him and three steps before him. Single twigs hang a good deal lower than `Crowns` believes, and one right before the lens is all there is to be seen of the first picture. */
const LEAVES = 3;

/** The part of the campus that is drawn with care and that a visitor can walk: without the fenced grounds of the CDC, the gardens round it and the school beyond the hospital. */
const FIELD: P2[] = [
  [-330, -20], [-326, 105], [-376, 108], [-378, 265], [-402, 330], [-455, 400], [-488, 470], [-490, 640], [-462, 700], [-335, 655], [-200, 602], [-120, 566], [-88, 596], [-88, 690], [-40, 768], [-4, 850], [62, 880], [150, 900], [232, 830], [264, 768], [352, 700],
  [356, 606], [470, 596], [585, 628], [610, 690], [700, 690], [738, 590], [690, 520], [708, 440], [682, 330], [636, 300], [604, 256], [640, 226], [770, 218], [770, 82], [668, -2], [556, -90], [444, -154], [252, -242], [62, -284], [22, -336], [-116, -350], [-316, -316], [-310, -230], [-236, -184],
];
/** Whether its edge runs through a box. Most ways lie altogether within the field or altogether outside, and then one look at them is enough. */
const cuts = (x0: number, y0: number, x1: number, y1: number): boolean => FIELD.some((p, i) => {
  const q = FIELD[(i + 1) % FIELD.length]; if (Math.max(p[0], q[0]) < x0 || Math.min(p[0], q[0]) > x1 || Math.max(p[1], q[1]) < y0 || Math.min(p[1], q[1]) > y1) return false; const dx = q[0] - p[0], dy = q[1] - p[1], left = (x: number, y: number): boolean => dx * (y - p[1]) > dy * (x - p[0]), k = left(x0, y0); return left(x1, y0) !== k || left(x0, y1) !== k || left(x1, y1) !== k;
});
/** Whoever stands there knows at once where he is; so nobody is set down there. */
const PLAIN: readonly (readonly [x: number, y: number, r: number])[] = [[-62, -52, 40], [-20, -20, 50], [18, 12, 40], [-93, -236, 26], [18, 185, 16]];
/** The side from which everybody knows a place, where it is another than that of its door: degrees, seen from the place. */
const USUAL: Readonly<Record<string, number>> = { 'woodruff-library': 330, 'haygood-hopkins-gate': 40, 'woodruff-pe-center': 90, 'math-and-science-center': 10, 'glenn-memorial': 180, 'cox-hall': 230, 'schwartz-center': 330, depot: 180 };

const D = Math.PI / 180;
const about = (b: Building, x: number, y: number, r: number): boolean => b.box[0] < x + r && b.box[2] > x - r && b.box[1] < y + r && b.box[3] > y - r;
const within = (b: Building, x: number, y: number): boolean => about(b, x, y, 0) && inside(b.ring, x, y) && !b.holes.some((r) => inside(r, x, y));
const turn = (a: number, b: number): number => Math.abs(((a - b + 540) % 360) - 180);
function toLine(p: readonly P2[], x: number, y: number): number { let d = 1e9; for (let i = 1; i < p.length; i++) { const [ax, ay] = p[i - 1], dx = p[i][0] - ax, dy = p[i][1] - ay, l = dx * dx + dy * dy, k = l ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / l)) : 0; d = Math.min(d, Math.hypot(ax + dx * k - x, ay + dy * k - y)); } return d; }

/**
 * Chooses where he is set down. A place has to be one that can be found out: something is to be seen from it, one stands well and gets away from it on foot, and it lies neither on a street nor in a garden. And it must not be too plain:
 * famous houses are shown from the side that is on no postcard. The first ones are easier than the last. Nothing of it is written down beforehand, so no two games are alike; the last three are remembered.
 */
export class Nooks {
  /** Every three metres of all footpaths in the field: x and y. */ private walks: Float32Array; private lines: { p: PathLine; box: [number, number, number, number] }[] = []; private homes: Building[]; private lots: { ring: P2[]; box: [number, number, number, number] }[]; private known: Place[]; private backs: Building[]; private last: P2[] = [];
  private o = new THREE.Vector3(); private d = new THREE.Vector3();
  /** `light`: how much of it lies on the ground somewhere (x east, z south); null by day. */
  constructor(private atlas: Atlas, private finder: Finder, private world: WorldQuery, private crowns: () => Crowns | null, private light: () => Light | null) {
    const w: number[] = []; for (const p of atlas.paths) {
      let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const [x, y] of p.pts) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; } if (!p.tunnel && /road|service|rail/.test(p.kind)) this.lines.push({ p, box: [x0, y0, x1, y1] });
      if (p.kind !== 'foot' || p.crossing || p.bridge || p.tunnel) continue; const cut = cuts(x0, y0, x1, y1); if (!cut && !inside(FIELD, x0, y0)) continue; let rest = 1.5; for (let i = 1; i < p.pts.length; i++) { const [ax, ay] = p.pts[i - 1], dx = p.pts[i][0] - ax, dy = p.pts[i][1] - ay, l = Math.hypot(dx, dy); for (; rest < l; rest += 3) { const x = ax + (dx * rest) / l, y = ay + (dy * rest) / l; if (!cut || inside(FIELD, x, y)) w.push(x, y); } rest -= l; }
    }
    this.lots = atlas.areas.filter((a) => a.kind === 'parking').map((a) => { const u = a.ring.map((p) => p[0]), v = a.ring.map((p) => p[1]); return { ring: a.ring, box: [Math.min(...u), Math.min(...v), Math.max(...u), Math.max(...v)] }; });
    this.walks = Float32Array.from(w); this.homes = atlas.buildings.filter((b) => !b.name && !b.place && b.area > HOME[0] && b.area < HOME[1]); this.known = atlas.ranked.filter((p) => inside(FIELD, p.x, p.y));
    this.backs = atlas.buildings.filter((b) => b.name && b.area > 300 && inside(FIELD, b.cx, b.cy));
  }

  /** Night has fallen, and what is still to come has been chosen by day. */
  stale(out: readonly Nook[], n: number): boolean { return !!this.light() && out.slice(n).some((q) => !q.night); }
  /** Five places from easy to hard, each at least so far from the others and from where he is. They come into `out` one by one, after those that are in it already; it yields after every try (about a millisecond on a desk), so that whoever waits can spread the work. */
  *five(from: P2, out: Nook[], rnd: Rnd = Math.random): Generator<undefined, void> {
    const had = out.length; for (const [kind, plain] of ROUNDS.slice(had)) {
      let best: Nook | null = null, high = -Infinity;
      for (const [sort, fresh] of [...FRESH.map((m) => [kind, m] as const), ...FRESH.map((m) => ['walk', m] as const)]) { // at night the campus has few corners at the back with light: then it is another walk
        for (let i = 0, n = 0; i < TRIES && n < CHOICE; i++) {
          const q = this.guess(sort, rnd); if (!q) continue; const far = (x: number, y: number): boolean => Math.hypot(x - from[0], y - from[1]) >= AWAY && out.every((o) => Math.hypot(x - o.x, y - o.y) >= APART) && this.last.every((o) => Math.hypot(x - o[0], y - o[1]) >= fresh); if (!far(q.x, q.y)) continue;
          const a = this.nook(sort, q); yield; if (!a || !far(a.x, a.y)) continue; n++; const v = a.worth - 0.1 * Math.abs(a.clue - plain); if (v > high) { high = v; best = a; }
        }
        if (best) break;
      }
      if (best) out.push(best);
    }
    for (const q of out.slice(had)) this.last.push([q.x, q.y]); if (this.last.length > MEMORY) this.last.splice(0, this.last.length - MEMORY);
  }

  /** Somewhere to look for a place of that kind; `at`: what is to be seen there. */
  private guess(kind: Kind, rnd: Rnd): { x: number; y: number; at?: Place } | null {
    if (kind === 'near') {
      let sum = 0; for (const p of this.known) sum += p.weight ** 1.5; let k = rnd() * sum; const p = this.known.find((q) => (k -= q.weight ** 1.5) < 0) ?? this.known[0], [cx, cy] = this.atlas.middle(p), a = rnd() * 360, usual = USUAL[p.id] ?? (Math.hypot(p.x - cx, p.y - cy) > 5 ? Math.atan2(p.x - cx, p.y - cy) / D : null); if (usual !== null && turn(a, usual) < 55) return null;
      const far = 16 + rnd() * 36, u = Math.sin(a * D), v = Math.cos(a * D); let r = 0; while (r < 190 && this.atlas.distance(p, cx + u * r, cy + v * r) < far) r += 3; const x = cx + u * r, y = cy + v * r; if (!inside(FIELD, x, y)) return null; const w = this.walk(x, y, 14); return { x: w ? w[0] : x, y: w ? w[1] : y, at: p };
    }
    if (kind === 'walk' || rnd() < 0.4) { for (let i = 0; i < 12; i++) { const x = -500 + rnd() * 1270, y = -350 + rnd() * 1250, w = inside(FIELD, x, y) ? this.walk(x, y, 26) : null; if (w && (kind === 'walk' || this.shade(w[0], w[1]) > 0.55)) return { x: w[0], y: w[1] }; } return null; }
    const b = this.backs[Math.floor(rnd() * this.backs.length)], a = rnd() * 360, far = 9 + rnd() * 17, u = Math.sin(a * D), v = Math.cos(a * D); let r = 0; while (r < 190 && distanceTo(b.ring, b.cx + u * r, b.cy + v * r) < far) r += 3; return { x: b.cx + u * r, y: b.cy + v * r };
  }
  /** The nearest point of a footpath. */
  private walk(x: number, y: number, r: number): P2 | null { const w = this.walks; let d = r * r, k = -1; for (let i = 0; i < w.length; i += 2) { const dx = w[i] - x, dy = w[i + 1] - y, e = dx * dx + dy * dy; if (e < d) { d = e; k = i; } } return k < 0 ? null : [w[k], w[k + 1]]; }
  /** How much of the sky round there is covered by high trees, 0 to 1. */
  private shade(x: number, y: number): number { const c = this.crowns(); if (!c) return 0; let n = 0; for (let i = 0; i < 16; i++) { const u = x + ((i % 4) - 1.5) * 9, v = y + ((i >> 2) - 1.5) * 9; if (c.top(u, -v) > this.world.groundHeight(u, -v) + 7) n++; } return n / 16; }

  /** A good place at or near that point, or null. */
  private nook(kind: Kind, q: { x: number; y: number; at?: Place }): Nook | null {
    const { atlas, world, walks } = this, { x, y } = q; if (!inside(FIELD, x, y) || PLAIN.some((p) => Math.hypot(p[0] - x, p[1] - y) < p[2]) || this.homes.some((b) => about(b, x, y, GARDEN) && distanceTo(b.ring, x, y) < GARDEN)) return null;
    const near = atlas.buildings.filter((b) => about(b, x, y, 180)), [sights, clue] = this.sights(x, y, near, q.at), dull = Math.max(0, ...this.known.filter((p) => p.weight > 1).map((p) => 1 - atlas.distance(p, x, y) / 45)); if (kind === 'near' ? !sights.some((s) => s[2] === q.at) : kind === 'walk' ? dull > 0.55 || !sights.length : dull > 0 || clue > 1.5) return null;
    const ways: number[] = []; for (let i = 0; i < walks.length && ways.length < 320; i += 2) if (Math.abs(walks[i] - x) < 40 && Math.abs(walks[i + 1] - y) < 40) ways.push(walks[i], -walks[i + 1]); if (!ways.length) return null;
    const lines = this.lines.filter((l) => l.box[0] < x + 40 && l.box[2] > x - 40 && l.box[1] < y + 40 && l.box[3] > y - 40), wood = this.shade(x, y) > 0.6;
    const fits = (u: number, z: number): boolean => { const v = -z, soil = this.soil(u, z); if (soil > 1 || lines.some((l) => toLine(l.p.pts, u, v) < (l.p.kind === 'rail' ? 6 : l.p.w / 2 + 1)) || near.some((b) => within(b, u, v))) return false; if (!wood && !soil) return true; /* in a wood, and beside a bed of bark, leaves, ferns or ivy, he stands on the path */ for (let i = 0; i < ways.length; i += 2) if ((ways[i] - u) ** 2 + (ways[i + 1] - z) ** 2 < 4) return true; return false; };
    const w: Landing = { x, z: -y, reach: 7, fits, ways, sights: sights.map((s) => [s[0], s[1]] as const) }; let a = this.finder.find(w); if (!a || a.good < 0.5) return null;
    const light = this.light(); this.scan(a, near, light); if (this.deepest < 40) return null; const own = q.at ? atlas.parts.get(q.at.id) ?? null : null, seen = own && this.walls.some((b, i) => b && this.shine[i] && own.includes(b)); if (kind === 'near' && own && !seen) return null; // behind trees, or in the dark
    let v = this.view(a.heading, sights, own), h = -1, top = v + 0.05; for (let s = 0; s < 360; s += 10) { const e = this.view(s, sights, own); if (e > top) { top = e; h = s; } }
    if (h >= 0) { const b = this.finder.find({ ...w, x: a.x, z: a.z, y: a.y, reach: 1, at: [a.x + Math.sin(h * D) * 30, a.z - Math.cos(h * D) * 30] }), e = b && b.good >= 0.55 ? this.view(b.heading, sights, own) : 0; if (b && e > v) { a = b; v = e; } }
    const worth = v * 0.65 + a.good * 0.35; return v < 0.55 || worth < 0.62 || this.steps(a) || this.veiled(a) ? null : { kind, x: a.x, y: -a.z, up: a.y, heading: a.heading, clue, worth, night: !!light };
  }
  /** What is under his feet and a step round them. 2: cars drive or stand there; that is asphalt, whether the map knows a street or not, the gutter beside it, and bare concrete where the map has a parking lot (on the roof of the deck on Oxford Road there is a square laid with bricks). 1: a planted bed. 0: neither. */
  private soil(u: number, z: number): 0 | 1 | 2 {
    const w = this.world, on = w.surfaceAt(u, z); if (on === 'asphalt' || (on === 'concrete' && this.lots.some((l) => u > l.box[0] && u < l.box[2] && -z > l.box[1] && -z < l.box[3] && inside(l.ring, u, -z)))) return 2; let bed = on === 'dirt' || on === 'mulch'; for (let i = 0; i < 6; i++) { const s = w.surfaceAt(u + Math.sin(i * 60 * D) * KERB, z + Math.cos(i * 60 * D) * KERB); if (s === 'asphalt') return 2; bed ||= s === 'dirt' || s === 'mulch'; } return bed ? 1 : 0;
  }
  /** He would stand on a flight of steps, with one foot on a kerb, or on something that has been built over the ground. */
  private steps(a: Landed): boolean {
    const w = this.world; if (a.y - w.groundHeight(a.x, a.z) > BUILT) return true; for (let i = 0; i < 4; i++) { const u = Math.sin(i * 45 * D) * 0.1, v = Math.cos(i * 45 * D) * 0.1; let y = 1e9; for (let k = -6; k <= 6; k++) { const q = w.floorHeight(a.x + u * k, a.z + v * k, a.y + 0.7); if (y < 1e8 && Math.abs(q - y) > TREAD) return true; y = q; } } return false;
  }
  /** The places in sight from there: which way, how much each is worth looking at, which one; and all of them together. */
  private sights(x: number, y: number, near: readonly Building[], first?: Place): [[number, number, Place][], number] {
    const out: [number, number, Place][] = []; let clue = 0; for (const p of this.atlas.ranked) {
      const own = this.atlas.parts.get(p.id), [u, v] = this.atlas.middle(p), d = Math.hypot(u - x, v - y); if (d < 12 || d > 190 || own?.some((b) => distanceTo(b.ring, x, y) < 8) || near.some((b) => !own?.includes(b) && crosses(b.ring, x, y, u, v))) continue;
      const k = p.weight * (1 - Math.abs(d - 50) / 200); clue += k * 0.5; out.push([Math.atan2(u - x, v - y), (1 + k) * (p === first ? 2.5 : 1), p]);
    } return [out, clue];
  }

  /** All round from his eyes: how far one sees, near the ground and a little higher, the house there, and whether there is light on it (by day there always is). */ private low = new Float32Array(36); private high = new Float32Array(36); private walls: (Building | null)[] = []; private shine = new Uint8Array(36); private dark = false; private deepest = 0;
  private scan(a: Landed, near: readonly Building[], light: Light | null): void {
    const { o, low, high, walls, shine } = this; this.deepest = 0; this.dark = !!light; for (let i = 0; i < 36; i++) { low[i] = this.free(a, near, i * 10, 0.01); this.deepest = Math.max(this.deepest, low[i]); high[i] = this.free(a, near, i * 10, 0.11); const k = high[i], u = a.x + Math.sin(i * 10 * D) * k, v = -a.z + Math.cos(i * 10 * D) * k; o.set(u, 0, v); walls[i] = k > 8 && k < 125 ? near.find((b) => about(b, u, v, 2.5) && distanceTo(b.ring, u, v) < 2.5) ?? null : null; const s = Math.sin(i * 10 * D), c = Math.cos(i * 10 * D); shine[i] = !light || (walls[i] && Math.max(light(u - s * 2, c * 2 - v) ?? 1, light(u - s * 6, c * 6 - v) ?? 1) > GLOW) ? 1 : 0; }
  }
  /** Metres one sees from there that way: up to a wall, a trunk, rising ground or low leaves. A look ends at the outline of a house in any case. For somebody on foot the houses are empty shells, and glass porches and the storeys of a parking deck stand open: it would run on into the dark, and from inside such a porch right through the whole house, as if that were a wide place. */
  private free(a: Landed, near: readonly Building[], deg: number, tilt: number, far = 130): number {
    const { o, d, world } = this, c = this.crowns(), u = Math.sin(deg * D), v = -Math.cos(deg * D); /* the heights on the list are good for large houses, and for sheds far too great */ let k = world.raycast(o.set(a.x, a.y + 1.6, a.z), d.set(u, tilt, v).normalize(), far, true)?.distance ?? far;
    for (const { box, ring, h, area } of near) {
      if (box[0] > a.x + Math.max(0, u * k) || box[2] < a.x + Math.min(0, u * k) || -box[3] > a.z + Math.max(0, v * k) || -box[1] < a.z + Math.min(0, v * k)) continue;
      for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) { const p = ring[j][0] - a.x, q = -ring[j][1] - a.z, e = ring[i][0] - ring[j][0], g = ring[j][1] - ring[i][1], t = u * g - v * e, s = (p * g - q * e) / t, m = (p * v - q * u) / t; if (m >= 0 && m <= 1 && s > 0 && s < k && a.y + 1.6 + tilt * s < world.groundHeight(a.x + u * s, a.z + v * s) + Math.min(h, area > 600 ? 9 : 4)) k = s; }
    }
    if (c) for (let s = 3; s < Math.min(k, 60); s += s < 15 ? 3 : 6) if (c.among(a.x + u * s, a.y + 1.6 + tilt * s, a.z + v * s)) { k = s; break; } return k;
  }
  /** Leaves hang into the first picture right before the lens or before his face. */
  private veiled(a: Landed): boolean {
    const c = this.crowns(); if (!c) return false; const u = Math.sin(a.heading * D), v = -Math.cos(a.heading * D), y = a.y + LEAVES; for (let f = -3; f <= 3; f++) for (let w = -0.5; w <= 0.5; w += 0.5) if (c.among(a.x + u * f - v * w, y, a.z + v * f + u * w)) return true; return false;
  }
  /** What the first picture is like, 0 to 1: open enough, with some depth, with houses in it, and best of all with something that is known, or with the one (`own`) he has been brought here for. */
  private view(heading: number, sights: readonly (readonly [number, number, Place])[], own: readonly Building[] | null): number {
    const m = Math.round(heading / 10); let open = 0, deep = 0, built = 0, mid = 0, mine = 0; for (let j = -3; j <= 3; j++) { const i = (m + j + 36) % 36, b = this.walls[i]; open += Math.min(1, this.low[i] / 24); if (this.low[i] > 42) deep++; if (b && this.shine[i]) { built++; if (j > -2 && j < 2) mid++; if (own?.includes(b)) mine++; } } if (this.dark && (built < LIT || !mid || (own && !mine))) return 0;
    const known = sights.some((s) => turn(s[0] / D, heading) < 24); return (open / 7) * 0.4 + Math.min(1, deep / 2) * 0.15 + Math.min(1, built / 3) * 0.25 + (own ? Math.min(1, mine / 2) : known ? 1 : 0.4) * 0.2;
  }
}
