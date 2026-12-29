import { Vector3 } from 'three';
import { pace } from '../../../core/pace.ts';
import type { RayHit, WorldQuery } from '../../../core/types.ts';
import type { Stand, Top, Tree } from './stand.ts';
import type { Cause } from './words.ts';

type V3 = { x: number; y: number; z: number };
/** Why there is no number: what the light has met instead, or why nothing can come of this. */
export type Why = 'sky' | 'wall' | 'ground' | 'leaves' | 'veiled' | 'post' | 'person' | 'far' | 'fog' | 'near' | 'outside' | 'small' | 'young' | 'again' | 'beside' | 'above' | 'over' | 'under' | 'aside' | 'hidden';
/** One tree on its way to a height: which one, from where, and what has been read so far. Angles in radians over the horizon, as the instrument shows them (to a tenth of a degree), distances in metres (to a tenth). */
export interface Job { tree: Tree; eye: V3; /** Level metres to the bark. */ far: number; foot: number | null; top: number | null; /** Which way he looked for the top, radians from north. */ way: number; /** The highest twig as one sees it from here. */ seen: Top; /** Radians: where the foot is, and how low one can see down the trunk. */ base: number; low: number; /** What an eye that never errs would read from here, metres. */ best: number }

const DEG = Math.PI / 180, tenth = (x: number): number => Math.round(x * 10) / 10, angle = (r: number): number => tenth(r / DEG) * DEG, wrap = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));
/** Nearer than so many metres the light is back too soon; a tree lower than so many needs no such instrument; and so far off a foresters' laser finds a trunk on a clear day. */
const NEAREST = 5, SMALL = 6, REACH = 120;
/** A hand is never quite still: so many radians beside a trunk still count. */ const SLACK = 0.0055, FROM = new Vector3(), WAY = new Vector3(), AT = new Vector3(), TO = new Vector3(), TO2 = new Vector3();

/** So many metres to both sides of its trunk count for the trunk itself, where its own leaves hide it. */ const skirt = (t: Tree): number => (t.bare < 2 ? t.r * 0.35 : 0);
/** Whether a bush stands in the way of a ray within `max` metres: they are round on top. */
const bush = (l: readonly number[], o: V3, d: V3, max: number): boolean => { const flat = Math.hypot(d.x, d.z) || 1, ux = d.x / flat, uz = d.z / flat; for (let k = 0; k < l.length; k += 5) { const x = l[k] - o.x, z = l[k + 2] - o.z, a = x * ux + z * uz, side = Math.abs(x * uz - z * ux) / (l[k + 4] || 1); if (a > 0.5 && a < max * flat && side < 0.8 && o.y + (d.y / flat) * a < l[k + 1] + l[k + 3] * 0.9 * Math.sqrt(1 - side * side)) return true; } return false; };

/** The tall fences of the campus: what their pieces are called in the library, and from where to where one reaches (`PANEL` in src/world/props.ts). */ const WIRE: Readonly<Record<string, readonly [number, number]>> = { fence_tennis: [0, 3.05], fence_sub: [0, 3.05], fence_tgate: [0, 1.17], fence_tgateb: [1.16, 2.33] };
/** Whether one of them stands at a place. All things of the campus are gone through for every name, so there is a pause after each. */
export async function wires(props: unknown): Promise<(x: number, z: number) => boolean> {
  const p = props as { placed?(type: string): readonly { x: number; z: number; heading: number }[] } | undefined, l: number[] = []; for (const [name, [a, b]] of Object.entries(WIRE)) { for (const o of p?.placed?.(name) ?? []) { const h = o.heading * DEG, c = Math.cos(h), s = Math.sin(h), m = (a + b) / 2; l.push(o.x + c * m, o.z + s * m, c, s, (b - a) / 2 + 0.2); } await pace(); }
  return (x, z) => { for (let k = 0; k < l.length; k += 5) { const dx = x - l[k], dz = z - l[k + 1]; if (Math.abs(dx * l[k + 2] + dz * l[k + 3]) < l[k + 4] && Math.abs(dz * l[k + 2] - dx * l[k + 3]) < 0.1) return true; } return false; };
}

/** What the instrument answers when he presses the key: it looks into the same wood that is drawn, and it never knows more than one who looks through it. */
export class Survey {
  /** Trees that he has measured already. */ readonly done = new Set<number>(); /** How thick the air is (1/m), and whether it rains or snows: 0 … 1. */ haze = 0; wet = 0; /** Metres along a ray to the first of the people about; Infinity when nobody stands there. */ folk: ((o: V3, d: V3, max: number) => number) | null = null; /** The bushes round a place: x, y, z, height and radius of each. */ shrubs: ((x: number, z: number, r: number) => readonly number[]) | null = null; /** Whether one of the tall fences of wire stands here. */ wire: ((x: number, z: number) => boolean) | null = null;
  /** `young`: the survey of 2018 did not see the tree that stands there. */
  constructor(readonly stand: Stand, private world: WorldQuery, private young: (x: number, z: number) => boolean) {}
  /** Metres that the light comes back from: there and back it loses the same share with every metre of fog. */
  get reach(): number { const k = this.haze; return Math.min(REACH - 60 * this.wet, k > 1e-4 ? 1.15 / k : REACH); }

  /** First: how far is this trunk? */
  distance(o: V3, d: V3): Job | Why {
    const { stand } = this, max = this.reach; let hit = stand.trunk(o, d, 150, SLACK), veiled = !!hit && stand.veiled(o, d, hit.far - 0.5, hit.tree.i); if (!hit || veiled) { const q = this.within(o, d, max); if (q) { hit = q; veiled = false; } } const wall = this.cast(o, d, Math.min(150, hit ? hit.far + 0.5 : 150), true), far = hit ? hit.far : Infinity, who = this.folk?.(o, d, Math.min(max, far, wall ? wall.distance : max)) ?? Infinity; if (who < Infinity) return 'person';
    if (!hit && d.y > -0.2 && !(wall && wall.normal.y > 0.55) && stand.leaves(o, d, Math.min(max, 90, wall ? wall.distance : 90))) return 'leaves'; if (wall && wall.distance < far - 0.6) { if (wall.distance > max) return this.haze > 0.004 ? 'fog' : 'far'; if (wall.surface === 'wood') return 'post'; return wall.normal.y > 0.55 ? 'ground' : 'wall'; }
    if (!hit) return 'sky'; if (hit.far > max) return this.haze > 0.004 ? 'fog' : 'far'; const t = hit.tree, green = this.shrubs?.((o.x + t.x) / 2, (o.z + t.z) / 2, Math.hypot(o.x - t.x, o.z - t.z) / 2 + 1) ?? []; if (veiled || bush(green, o, d, hit.far)) return 'veiled'; // a trunk that he cannot see is not the one he means
    const flat = tenth(hit.far * Math.hypot(d.x, d.z)); if (flat < NEAREST) return 'near'; if (!stand.own(t.i)) return 'outside'; if (this.done.has(t.i)) return 'again'; if (t.h < SMALL) return 'small'; if (this.young(t.x, t.z)) return 'young';
    const seen = stand.top(t, o), base = Math.atan2(t.y - o.y, flat); return { tree: t, eye: { x: o.x, y: o.y, z: o.z }, far: flat, foot: null, top: null, way: 0, seen, base, low: this.lowest(t, o, flat, green), best: flat * (Math.tan(seen.up) - Math.tan(base)) };
  }
  /** A tree with leaves down to the ground, a magnolia or a holly, hides its own trunk. Whoever aims at the middle of it means that. */
  private within(o: V3, d: V3, max: number): { tree: Tree; far: number } | null {
    const l = d.y > -0.35 ? this.stand.leaves(o, d, Math.min(max, 90)) : null; if (!l) return null; const t = l.tree, flat = Math.hypot(d.x, d.z) || 1, x = t.x - o.x, z = t.z - o.z, a = (x * d.x + z * d.z) / flat; return Math.abs(x * d.z - z * d.x) / flat < skirt(t) && o.y + (d.y / flat) * a - t.y < t.h * 0.6 ? { tree: t, far: (a - t.girth) / flat } : null;
  }
  /** Metres of its trunk that a bank, a low wall or a bush hides from here. */ lost(j: Job): number { return j.far * (Math.tan(j.low) - Math.tan(j.base)); }
  /** Whether one can see from here what has to be aimed at: a building may hide the top, or the crown of another tree goes on where it ends, or the foot lies behind something. */
  hides(j: Job): 'wall' | 'wood' | 'foot' | null {
    const { eye: o, seen } = j, a = seen.way, c = Math.cos(seen.up), h = this.cast(o, { x: Math.sin(a) * c, y: Math.sin(seen.up), z: -Math.cos(a) * c }, Math.max(1, seen.far - 1), false); if (h && h.surface !== 'wood') return 'wall'; return this.stand.higher(o, a, Math.atan(Math.tan(seen.up) + (0.02 * j.tree.h) / j.far), 0.05, j.far + 45, j.tree.i) ? 'wood' : this.lost(j) > 0.02 * j.tree.h ? 'foot' : null; // two percent of its height: less than that does no harm
  }
  /** How far down the trunk one sees from there: a bank, a low wall or a bush may stand before its foot. Radians. */
  private lowest(t: Tree, o: V3, flat: number, green: readonly number[]): number {
    const seen = (y: number): boolean => { const dx = t.x - o.x, dy = t.y + y - o.y, dz = t.z - o.z, l = Math.hypot(dx, dy, dz), h = this.cast(o, TO.set(dx / l, dy / l, dz / l), l - t.girth - 0.25, true); return (!h || h.surface === 'wood') && !bush(green, o, TO, l - t.girth); }, up = (y: number): number => Math.atan2(t.y + y - o.y, flat); if (seen(0.12)) return up(0);
    for (let a = 0.12; a < 12; ) { let b = a + Math.max(0.4, a * 0.25); if (!seen(b)) { a = b; continue; } while (b - a > 0.03) { const m = (a + b) / 2; if (seen(m)) b = m; else a = m; } return up(b); } return up(0);
  }
  /** The way to the trunk, radians from north. */
  toward(j: Job): number { const { tree: t, eye: o } = j; return Math.atan2(t.x + t.stem[0] - o.x, -(t.z + t.stem[2] - o.z)); }
  /** Radians beside it, to the right. */
  private beside(j: Job, d: V3): number { return wrap(Math.atan2(d.x, -d.z) - this.toward(j)); }
  /** Second: how steeply does one look down (or up) to its foot? */
  foot(j: Job, d: V3): number | Why {
    const up = Math.asin(d.y), side = Math.abs(this.beside(j, d)), wide = Math.atan2(Math.max(j.tree.girth * 1.6 + 0.12, skirt(j.tree) * 0.7), j.far) + SLACK; if (side > wide * 2.2) return 'beside'; const y = j.far * (Math.tan(up) - Math.tan(j.low)); // metres over the lowest point that one sees; whoever aims where the foot must be behind it does even better
    if (y > 0.75) return side > wide ? 'beside' : 'above'; if (y + this.lost(j) < -Math.max(0.6, j.far * 0.02)) return 'ground'; return side > wide * 1.5 ? 'beside' : angle(up);
  }
  /** Third: how steeply does one look up to its highest twig? */
  top(j: Job, d: V3): number | Why {
    const { tree: t, eye: o, seen } = j, up = Math.asin(d.y), over = up - seen.up; j.way = Math.atan2(d.x, -d.z); const y = j.far * (Math.tan(up) - Math.tan(j.foot ?? j.base)), all = j.far * (Math.tan(seen.up) - Math.tan(j.foot ?? j.base)), broad = Math.atan2(t.r * 1.15 + 0.5, Math.max(2, j.far - t.r)); if (Math.abs(this.beside(j, d)) > broad) return this.stand.leaves(o, d, 90, t.i) ? 'aside' : 'sky';
    if (over > Math.max(1.2 * DEG, Math.atan((all * 0.05) / j.far))) return this.stand.leaves(o, d, 90, t.i) || this.stand.higher(o, j.way, up - 0.009, 0.026, j.far + 45, t.i) ? 'aside' : 'over'; if (y > all * 0.88) return angle(up);
    const h = this.cast(o, d, j.far, false); if (h && h.surface !== 'wood') return 'hidden'; const l = this.stand.leaves(o, d, Math.max(6, j.far - t.r), t.i); return l && y > all * 0.4 ? 'aside' : 'under';
  }
  /** What comes of the three. */ height(j: Job): number { return j.foot === null || j.top === null ? NaN : tenth(j.far * (Math.tan(j.top) - Math.tan(j.foot))); }

  /** From so near one sees the twigs that hang toward oneself and takes them for the top. How far away he should stand so that this makes no more than so much of the height; as far as he is, when it is fine from here. */
  better(j: Job, share = 0.03): number {
    const { tree: t, eye: o } = j, rise = o.y - this.ground(o.x, o.z), dx = o.x - t.x, dz = o.z - t.z, l = Math.hypot(dx, dz); if (j.best / t.h - 1 <= share + 0.012) return j.far;
    const fine = (r: number): boolean => { const x = t.x + (dx / l) * r, z = t.z + (dz / l) * r, e = { x, y: this.ground(x, z) + rise, z }, far = r - t.girth; return (far * Math.tan(this.stand.top(t, e).up) - (t.y - e.y)) / t.h - 1 <= share; };
    if (l > 54 || !fine(60)) return Math.max(60, j.far * 1.2); let a = l, b = 60; for (let q = 0; q < 5; q++) { const m = Math.sqrt(a * b); if (fine(m)) b = m; else a = m; } return b;
  }
  /** Why his number is not that of the aircraft: which of the three looks has the largest share in it. */
  cause(j: Job): Cause {
    const { tree: t, far } = j, off = this.height(j) / t.h - 1; if (!(Math.abs(off) > 0.03)) return 'fine'; const s = Math.sign(off), all = (far * (Math.tan(j.base) - Math.tan(j.foot!)) * s) / t.h, /* a hidden foot makes a tree lower, never higher */ bank = s < 0 ? Math.min(all, this.lost(j) / t.h) : 0, foot = all - bank, top = (far * (Math.tan(j.top!) - Math.tan(j.seen.up)) * s) / t.h, crown = (j.best / t.h - 1) * s, most = Math.max(foot, top, crown, bank);
    return most === bank ? 'bank' : most === crown ? (s < 0 ? 'fine' : far > t.h * 2.1 || this.better(j) >= 60 ? 'flat' : 'near') : most === top ? (s < 0 ? 'short' : this.stand.higher(j.eye, j.way, j.top! - 0.009, 0.026, far + 45, t.i) ? 'beside' : 'high') : 'foot';
  }
  private ground(x: number, z: number): number { return this.world.groundHeight(x, z); }
  /** What stands in the way of a ray, houses and posts, and the ground as well when that counts. Whatever is a fence lets it through. */
  private cast(o: V3, d: V3, max: number, ground: boolean): RayHit | null {
    WAY.copy(d); for (let gone = 0, n = 0; n < 6 && gone < max; n++) { const h = this.world.raycast(FROM.copy(o).addScaledVector(WAY, gone), WAY, max - gone, ground); if (!h) return null; const far = gone + h.distance; if (!this.fence(h)) { h.distance = far; return h; } gone = far + 0.02; } return null;
  }
  /** Between the bars of a fence or a railing one sees what stands behind, and so does the light. For whoever bumps into them they are sheets: upright, breast-high over the floor on the one side or the other, without a back and without a lid, and the ground goes on behind. The walls of a house are sheets as well, but higher; a low wall has a back or holds a bank, a car has a roof. */
  private fence(h: RayHit): boolean {
    if (h.surface !== 'stone' || Math.abs(h.normal.y) > 0.25) return false; const { world: w } = this, { x, y, z } = h.point, l = Math.hypot(WAY.x, WAY.z) || 1, ux = WAY.x / l, uz = WAY.z / l, solid = (q: RayHit | null): boolean => !!q && q.surface === 'stone'; if (w.groundHeight(x + ux * 0.35, z + uz * 0.35) > y - 0.03) return false; if (this.wire?.(x, z)) return true;
    const floor = Math.max(w.floorHeight(x + ux * 0.5, z + uz * 0.5, y + 0.1), w.floorHeight(x - ux * 0.5, z - uz * 0.5, y + 0.1)); if (solid(w.raycast(AT.set(x - ux * 0.3, floor + 1.45, z - uz * 0.3), TO2.set(ux, 0, uz), 0.6))) return false;
    return !solid(w.raycast(AT.copy(h.point).addScaledVector(WAY, 0.02), WAY, 1.2)) && !solid(w.raycast(AT.set(x + ux * 0.3, y, z + uz * 0.3), TO2.set(0, 1, 0), 9));
  }
}
