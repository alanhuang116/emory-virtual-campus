import * as THREE from 'three';
import type { GameContext, GameEvents, RayHit, SurfaceType } from '../../core/types.ts';
import { clamp, cos, len2, len3, sin, smooth } from './num.ts';
import { Spots } from './spots.ts';
import { Trunks } from './trunks.ts';

const SOFT: Partial<Record<SurfaceType, 1>> = { grass: 1, mulch: 1, dirt: 1 }, PAVED: Partial<Record<SurfaceType, 1>> = { concrete: 1, brick: 1, stone: 1, gravel: 1 };

/** Fills `out` with x, z and velocity (four numbers each) of the people within r metres of a point; returns how many. The crowd has it as `around`. */
export type People = (x: number, y: number, z: number, r: number, out: Float32Array) => number;
const FOLK = 96;
/** Seconds after a cut during which the picture is still black enough to put things into it. */
const CUT = 0.18;

/** What every animal knows of the world: the visitor, the light, the ground, and a purse of expensive questions that is filled up once a frame. */
export class Habitat {
  readonly trunks = new Trunks(); readonly spots = new Spots(); private o = new THREE.Vector3(); private d = new THREE.Vector3(); private frustum = new THREE.Frustum(); private m = new THREE.Matrix4(); private sphere = new THREE.Sphere(); private seed = 0x51f3a7c1;
  /** Visitor on foot: place, speed, seconds without a step. `here` is false while the camera flies elsewhere. */
  px = 0; py = 0; pz = 0; speed = 0; still = 0; sitting = false; here = true; /** direction of walking, unit */ vx = 0; vz = 0;
  /** Centre of the populated area, usually the visitor. */ fx = 0; fy = 0; fz = 0; /** the eye */ cx = 0; cy = 0; cz = 0; /** 1 at the normal field of view, smaller when zoomed in */ zoom = 1; gx = 0; gz = 1;
  now = 0; frame = 0; /** queries left in this frame, and all of them for the statistics */ purse = 6; asked = 0; calls = 0; private callT = -9;
  /** 0 … 1 */ day = 1; warm = 1; rain = 0; dusk = 0;
  /** The other people around, asked for five times a second. */ people: People | null = null; readonly folk = new Float32Array(FOLK * 4); folks = 0; private folkT = 0; /** metres to the one that `passer` found */ passerD = 0;
  /** How newcomers may appear. 2: anywhere, for the picture is black; 1: at once, but not where they can be seen; 0: from afar. */ fresh = 1; private since = CUT; /** false: the camera may jump without everybody starting anew (test pages) */ cuts = true;
  constructor(readonly ctx: GameContext) {}
  /** A new place, or animals that have only just been loaded: fill it. */
  renew(black: boolean): void { this.since = black ? 0 : CUT; this.fresh = black ? 2 : 1; }

  rnd = (): number => { let t = (this.seed = (this.seed + 0x6d2b79f5) | 0); t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  between(a: number, b: number): number { return a + (b - a) * this.rnd(); }

  /** Once a frame; true when the camera has jumped to another place. */
  step(dt: number): boolean {
    const { player: p, camera: c, env, world } = this.ctx; this.now += dt; this.frame++; this.purse = 6; this.px = p.position.x; this.py = p.position.y; this.pz = p.position.z; this.speed = len2(p.velocity.x, p.velocity.z); this.sitting = p.mode === 'sit' || p.mode === 'lawn'; if (this.speed < 0.15) this.still += dt; else { this.still = 0; this.vx = p.velocity.x / this.speed; this.vz = p.velocity.z / this.speed; }
    this.since += dt; this.fresh = this.since < CUT ? 2 : this.since < 5 ? 1 : 0; const cut = this.cuts && this.frame > 1 && len3(c.position.x - this.cx, c.position.y - this.cy, c.position.z - this.cz) > 25;
    this.cx = c.position.x; this.cy = c.position.y; this.cz = c.position.z; this.here = len2(this.cx - this.px, this.cz - this.pz) < 40; if (this.here) { this.fx = this.px; this.fy = this.py; this.fz = this.pz; } else { this.fx = this.cx; this.fz = this.cz; this.fy = world.groundHeight(this.cx, this.cz); }
    if (this.people && (this.folkT -= dt) < 0) { this.folkT = 0.2; this.folks = Math.min(FOLK, this.people(this.fx, this.fy, this.fz, 46, this.folk)); } else for (let i = 0, f = this.folk; i < this.folks * 4; i += 4) { f[i] += f[i + 2] * dt; f[i + 1] += f[i + 3] * dt; }
    this.zoom = Math.tan((c.fov * Math.PI) / 360) / 0.6009; this.m.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); this.frustum.setFromProjectionMatrix(this.m); c.getWorldDirection(this.d); const l = len2(this.d.x, this.d.z) || 1; this.gx = this.d.x / l; this.gz = this.d.z / l;
    this.rain = env.rain; this.day = smooth((env.sunElevation * 57.3 + 4) / 8); this.dusk = smooth((env.sunElevation * 57.3 + 14) / 8) * (1 - smooth((env.sunElevation * 57.3 + 2) / 6)); const s = env.season; this.warm = (s === 'summer' ? 1 : s === 'spring' ? 0.75 : s === 'autumn' ? 0.55 : 0) * (1 - clamp(env.rain * 3, 0, 1)) * (1 - 0.6 * smooth((env.cloudCover - 0.75) * 4)); return cut;
  }
  /** Nearest of the other people within r metres: where it stands in `folk`, or −1. */
  passer(x: number, z: number, r: number): number { const f = this.folk; let best = -1, d2 = r * r; for (let i = 0; i < this.folks * 4; i += 4) { const e = (f[i] - x) ** 2 + (f[i + 1] - z) ** 2; if (e < d2) { d2 = e; best = i; } } this.passerD = Math.sqrt(d2); return best; }
  /** Is somebody within r metres of a place, or will be in the next seconds if everybody walks on as now? */
  busy(x: number, z: number, r: number, soon: number): boolean { const f = this.folk; for (let i = 0; i < this.folks * 4; i += 4) { const u = f[i] - x, v = f[i + 1] - z, a = f[i + 2], b = f[i + 3], w = a * a + b * b, t = w > 0.01 ? clamp(-(u * a + v * b) / w, 0, soon) : 0; if ((u + a * t) ** 2 + (v + b * t) ** 2 < r * r) return true; } return false; }
  sees(x: number, y: number, z: number, r: number): boolean { this.sphere.center.set(x, y, z); this.sphere.radius = r; return this.frustum.intersectsSphere(this.sphere); }
  height(x: number, z: number): number { return this.ctx.world.groundHeight(x, z); }
  soft(x: number, z: number): boolean { return !!SOFT[this.ctx.world.surfaceAt(x, z)]; }
  /** Open soft ground: beds are full of shrubs, and nobody would see a bird in there. */
  turf(x: number, z: number): boolean { const s = this.ctx.world.surfaceAt(x, z); return s === 'grass' || s === 'dirt'; }
  paved(x: number, z: number): boolean { return !!PAVED[this.ctx.world.surfaceAt(x, z)]; }
  /** One question to the collision tree is free: false when the purse of this frame is empty, then ask again in the next. What can wait leaves `spare` questions to those in the air. */
  may(spare = 0): boolean { if (this.purse <= spare) return false; this.purse--; this.asked++; return true; }
  /** Height of the highest surface to stand on below `from`. Costs one. */
  floor(x: number, z: number, from: number): number { return this.ctx.world.floorHeight(x, z, from); }
  /** Does something to stand on lie over the ground there, no higher than a table: the top of a low wall, a step, a kerb? */
  under(x: number, z: number): boolean { const y = this.height(x, z); return this.ctx.world.floorHeight(x, z, y + 0.8) > y + 0.07; }
  /** Metres to a wall, trunk or bench between two points on the ground (at the height of a small animal), Infinity when the way is free. Costs one, over a hump or a hollow two. */
  blocked(x0: number, z0: number, x1: number, z1: number, up = 0.1): number {
    const y0 = this.height(x0, z0) + up, y1 = this.height(x1, z1) + up, xm = (x0 + x1) / 2, zm = (z0 + z1) / 2, ym = this.height(xm, zm) + up; if (Math.abs(ym - (y0 + y1) / 2) < 0.08 || !this.may()) return this.line(x0, y0, z0, x1, y1, z1);
    const a = this.line(x0, y0, z0, xm, ym, zm); return a < Infinity ? a : len3(xm - x0, ym - y0, zm - z0) + this.line(xm, ym, zm, x1, y1, z1);
  }
  private line(x0: number, y0: number, z0: number, x1: number, y1: number, z1: number): number { const l = len3(x1 - x0, y1 - y0, z1 - z0); if (l < 0.05) return Infinity; this.o.set(x0, y0, z0); this.d.set((x1 - x0) / l, (y1 - y0) / l, (z1 - z0) / l); const h = this.ctx.world.raycast(this.o, this.d, l); return h ? h.distance : Infinity; }
  /** Metres along the ground to the first step too high for a small animal (a retaining wall, the edge of a stairwell), Infinity when there is none. Free of charge. */
  cliff(x0: number, z0: number, x1: number, z1: number): number { const l = len2(x1 - x0, z1 - z0), n = Math.ceil(l / 0.2); let y = this.height(x0, z0); for (let i = 1; i <= n; i++) { const k = i / n, h = this.height(x0 + (x1 - x0) * k, z0 + (z1 - z0) * k); if (h - y > 0.26 || y - h > 0.26) return k * l; y = h; } return Infinity; }
  /** Does a line through the air run into the ground, a bank or a retaining wall? The rays know nothing of the terrain. Free of charge. */
  earth(x0: number, y0: number, z0: number, x1: number, y1: number, z1: number): boolean { const n = Math.ceil(len2(x1 - x0, z1 - z0) / 0.5); for (let i = 1; i <= n; i++) { const k = i / n; if (this.height(x0 + (x1 - x0) * k, z0 + (z1 - z0) * k) > y0 + (y1 - y0) * k) return true; } return false; }
  /** Even enough to stand on, no edge within a hand's breadth? Free of charge. */
  level(x: number, z: number, r = 0.22): boolean { const y = this.height(x, z) - 0.15, e = 0.3, a = this.height(x + r, z) - y, b = this.height(x - r, z) - y, c = this.height(x, z + r) - y, d = this.height(x, z - r) - y; return a > 0 && a < e && b > 0 && b < e && c > 0 && c < e && d > 0 && d < e; }
  /** First thing on a line through the air, direction of length one, or null. Costs one. */
  ray(x: number, y: number, z: number, dx: number, dy: number, dz: number, max: number): RayHit | null { return this.ctx.world.raycast(this.o.set(x, y, z), this.d.set(dx, dy, dz), max); }
  /** First thing that stands in a level direction (yaw a) from a point, trunks not counted, or null. Costs one. */
  wall(x: number, y: number, z: number, a: number, max: number): RayHit | null { const h = this.ctx.world.raycast(this.o.set(x, y, z), this.d.set(sin(a), 0, cos(a)), max); return h && h.surface !== 'wood' && Math.abs(h.normal.y) < 0.5 ? h : null; }
  /** Height of the first level thing below a point, whatever it is, or NaN. Costs one. */
  top(x: number, z: number, from: number, down: number): number { const h = this.ctx.world.raycast(this.o.set(x, from, z), this.d.set(0, -1, 0), down); return h && Math.abs(h.normal.y) > 0.94 ? h.point.y : NaN; }
  /** Same for a line through the air. */
  hits(x0: number, y0: number, z0: number, x1: number, y1: number, z1: number): boolean { const l = len3(x1 - x0, y1 - y0, z1 - z0) || 1; this.o.set(x0, y0, z0); this.d.set((x1 - x0) / l, (y1 - y0) / l, (z1 - z0) / l); return !!this.ctx.world.raycast(this.o, this.d, l); }
  private shadow: number[] = [];
  /** Does the crown of a tree stand between this place and the sun? Free of charge. */
  shade(x: number, y: number, z: number): boolean {
    const l = this.ctx.env.lightDir, T = this.trunks, n = l.y < 0.12 ? 0 : T.near(x + (l.x / l.y) * 7, z + (l.z / l.y) * 7, 24, this.shadow); for (let i = 0; i < n; i++) { const t = this.shadow[i], r = T.r[t] * 0.9, dx = T.x[t] - x, dy = T.y[t] + T.h[t] * 0.62 - y, dz = T.z[t] - z, k = dx * l.x + dy * l.y + dz * l.z; if (k > 0 && dx * dx + dy * dy + dz * dz - k * k < r * r) return true; } return false;
  }
  /** Lets the sound module know; at most three a second. */
  call(kind: GameEvents['life:call']['kind'], what: GameEvents['life:call']['what'], x: number, y: number, z: number): boolean { if (this.now - this.callT < 0.34) return false; this.callT = this.now; this.calls++; this.ctx.events.emit('life:call', { kind, what, position: new THREE.Vector3(x, y, z) }); return true; }
}
