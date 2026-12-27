import * as THREE from 'three';
import type { RayHit, SurfaceType, WorldQuery } from '../core/types.ts';
import { STEP } from '../world/query.ts';

/**
 * One tick of the body in seconds. Everything in this file moves in ticks, whatever the frame rate, so a jump is as high and a turn as wide at 20 as at 144
 * frames a second; the picture is drawn between the last two ticks.
 */
export const TICK = 1 / 90;
/** Metres per second on the flat: C, W, Shift, and Shift after a while. */
export const SPEED = { stroll: 1.3, walk: 1.95, run: 4.2, sprint: 6.2 };
/** What legs can do, m/s²: pushing off at v m/s, coming to a stand (softer in the last short steps), falling back from a run into a walk through a jog, and to the side in a curve. */
const PUSH = 7.4, TIRES = 0.62, BRAKE = 7, MORE = 0.22, SOFT = 1.6, FIRM = 11, EASE = 3.1, CURVE = 12.5;
/** m/s² by which he slows down before a flight of stairs. */
const calm = (v: number): number => 0.8 + 0.8 * v;
/** Seconds until he has the speed he wants; so much earlier he begins with it. */
const LATE = 0.2;
const push = (v: number): number => PUSH - TIRES * v, brake = (v: number): number => Math.min(BRAKE + MORE * v, SOFT + FIRM * v), KNEE = (BRAKE - SOFT) / (FIRM - MORE);
/** Metres from v m/s to a stand: the way under brake(v), in closed form. */
export const stopping = (v: number): number => { const u = Math.min(v, KNEE), d = u / FIRM - (SOFT / (FIRM * FIRM)) * Math.log(1 + (FIRM * u) / SOFT); return v <= KNEE ? d : d + (v - KNEE) / MORE - (BRAKE / (MORE * MORE)) * Math.log((BRAKE + MORE * v) / (BRAKE + MORE * KNEE)); };
export const RADIUS = 0.32, HEIGHT = 1.75;
/** Half a metre high: a good jump of somebody who is fit, and six tenths of a second in the air. */
export const GRAVITY = 11, JUMP = 3.45;
/** Metres he can draw his legs up in the air: so much higher than his stretched feet come may be what he jumps over or onto. */
export const LEGS = 0.33;
/** Seconds from the key until he leaves the ground out of a stand: down into the knees, and up. At a run the stride itself pushes off, at once. */
const LOAD = 0.16;
/** A drop up to this is walked down like a stair, a deeper one is a fall. */
const DROP = 0.42;
/** A crack narrower than this is stepped over, metres. */
const STRIDE = 0.62;
/** The top of a bench or a low wall higher than this stops the feet, although a stair or a slope may rise by STEP: nobody walks up on a bench by mistake. */
const SHIN = 0.3;
/** Ledges somebody pulls himself up on. */
const LEDGE_MIN = 0.42, LEDGE_MAX = 1.32;
/** Over the edge of a height he could not climb again nobody walks or runs by mistake: he stops this far from it or goes along it, and only a jump takes him over. */
const BRINK = 1.35, KEEP = 0.22, /** and he brakes for it, m/s². */ HALT = 8;
/** Seconds before he would run along a wall or an edge that he begins to turn aside for it, and how far ahead of him he looks for walls. */
const EARLY = 0.3, AHEAD = 0.45;
/** Ground steeper than this (cosine) cannot be climbed and carries nobody. */
const STEEP = 0.66;
const DOWN = new THREE.Vector3(0, -1, 0), UP = new THREE.Vector3(0, 1, 0);
export const damp = (a: number, b: number, k: number, dt: number): number => a + (b - a) * (1 - Math.exp(-k * dt));
export const wrap = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));
export const clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x);
export const smooth = (a: number, b: number, x: number): number => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

/**
 * Takes the corners off a height that moves in steps. What it shows runs with the expected climb and returns to the truth like a critically damped spring, solved
 * exactly, so it is the same at every frame rate and neither its place nor its speed ever jumps.
 */
export class Glide {
  /** What is shown lies this far over the truth. */ e = 0; private v = 0; private last = 0;
  constructor(private limit = 0.45) {}
  reset(y: number): void { this.e = this.v = 0; this.last = y; }
  /** The expected climb changes at once: what is shown keeps this much of its own speed over it and eases in. */ carry(v: number): void { this.v = v; }
  /** `climb`: metres per second it is expected to rise. */
  move(y: number, climb: number, om: number, dt: number): number {
    const l = this.limit; this.e = clamp(this.e - (y - this.last - climb * dt), -l, l); this.last = y; const k = Math.exp(-om * dt), a = (this.v + om * this.e) * dt; this.v = (this.v - om * a) * k; this.e = (this.e + a) * k; return y + this.e;
  }
}
/** The campus ends at `bounds` (x0, z0, x1, z1), but two bridges lie across its edge and are crossed to their far end: the third of the paths by the lake in the south (from x, to x, to z), and Starvine Way in the east, where one stays on the road (points of its middle; it falls to the ground of the other side at 842). */
export type Bounds = readonly [number, number, number, number]; const SPAN = [-291, -269, 470] as const, ROAD = [795.7, -498.5, 812, -497.8, 820, -496.9, 829, -495.4, 835.9, -494, 841.7, -492.6, 853.2, -489.1] as const, WIDE = 4.5, END = 853;
const south = (x: number, b: Bounds): number => (x >= SPAN[0] && x <= SPAN[1] ? Math.max(b[3], SPAN[2]) : b[3]);
const middle = (x: number): number => { let i = 2; while (i < ROAD.length - 2 && x > ROAD[i]) i += 2; return ROAD[i - 1] + ((ROAD[i + 1] - ROAD[i - 1]) * (x - ROAD[i - 2])) / (ROAD[i] - ROAD[i - 2]); };
const onRoad = (x: number, z: number, b: Bounds, more = 0): boolean => x > b[2] && x > ROAD[0] && x <= END + more && Math.abs(z - middle(x)) <= WIDE + more;
export const inside = (x: number, z: number, b: Bounds): boolean => (x >= b[0] && x <= b[2] && z >= b[1] && z <= south(x, b)) || onRoad(x, z, b);
/** Holds a point inside that came from (ox, oz): true when it had to. */
export function fence(p: { x: number; z: number }, ox: number, oz: number, b: Bounds): boolean {
  const { x, z } = p; if (x > b[2] && (onRoad(x, z, b) || onRoad(ox, oz, b, 2))) { p.x = Math.min(x, END); const m = middle(p.x), o = Math.max(WIDE, Math.abs(oz - middle(ox))); p.z = clamp(z, m - o, m + o); return p.x !== x || p.z !== z; } // whoever has climbed onto the parapet stays on it, but gets no further out
  p.x = oz > b[3] && ox >= SPAN[0] && ox <= SPAN[1] ? clamp(x, SPAN[0], SPAN[1]) : clamp(x, b[0], b[2]); p.z = clamp(z, b[1], south(p.x, b)); return p.x !== x || p.z !== z;
}
/** What the body is asked to do in this tick. */
export interface Wish { /** Unit direction. */ x: number; z: number; /** 0 stands still. */ speed: number; /** The body faces this way whatever the feet do (first person, a gesture, a seat); null: the way it goes. */ face: number | null; /** The jump key is still down. */ high: boolean; /** Nobody sees him go into his knees: he jumps at once. */ quick?: boolean; /** Where the lens looks, radians. */ view?: number; /** How sure he is of the way, 0 … 1. */ sure?: number }
/** An edge near him: a point on it, the direction in which the ground falls away, ticks since it was felt (−1: none), whether the direction is measured or only the way he came, and where he stood. */
interface Rim { x: number; z: number; nx: number; nz: number; age: number; sure: number; px: number; pz: number }
/** A wall that he will graze, or goes along: its normal, where it stands along that, how high over his feet it was felt, ticks since then (−1: none). */
interface Bar { nx: number; nz: number; at: number; h: number; age: number }
export interface Climb { t: number; time: number; from: THREE.Vector3; to: THREE.Vector3; /** Height of the edge. */ edge: number; /** Unit direction over it. */ x: number; z: number; /** Metres from the body's middle to the edge at the start. */ ahead: number; /** Speed he keeps. */ keep: number }

/** A walking, running, jumping body between the walls of the world. Knows nothing of cameras, keys or avatars. */
export class Motor {
  readonly pos = new THREE.Vector3(); /** x, z along the ground, y up while in the air. */ readonly vel = new THREE.Vector3(); yaw = 0; grounded = true;
  /** Where it was one tick ago. */ readonly was = new THREE.Vector3(); yawWas = 0;
  /** Smoothed rise per metre in the direction of travel: about 0.5 on stairs. */ grade = 0;
  climb: Climb | null = null; airTime = 0; /** Seconds until he leaves the ground, and how long that takes in all; metres his legs may be drawn up now. */ load = 0; loads = 0; legs = 0; private grade0 = 0; private round = 0; private roundT = 0; private base = 0; private rate = 0; private jumpWish = 0; private coyote = 0; /** What the hill and the stairs leave of his speed, 0 … 1. */ effort = 1; private recover = 0; private onTerrain = true; private tick = 0; private stuck = 0; private turned = 0;
  bounds: [number, number, number, number] = [-600, -940, 800, 460];
  /** What the figure's legs and trunk have to know: m/s he is asked for here (0: he comes to a stand); m/s² along his way and to the right of it, smoothed. */
  wish = 0; gain = 0; aside = 0; /** Radians per second his way bends to the right. */ private bend = 0;
  /** Moves a point out of the people standing there. */
  people: ((p: THREE.Vector3, radius: number) => boolean) | null = null;
  onJump: () => void = () => undefined; onLand: (impact: number) => void = () => undefined; onClimb: (height: number) => void = () => undefined; onEdge: () => void = () => undefined; /** He stands lower than he can climb: where he stood before he came down, and where he stands now. */ onDown: (from: THREE.Vector3, to: THREE.Vector3) => void = () => undefined;
  private safe = new THREE.Vector3(); private safeT = 0; private o = new THREE.Vector3(); private d = new THREE.Vector3(); private n = new THREE.Vector3(); private q = new THREE.Vector3(); private cl: Climb = { t: 0, time: 1, from: new THREE.Vector3(), to: new THREE.Vector3(), edge: 0, x: 0, z: 0, ahead: 0, keep: 0 };
  /** The last firm ground under his feet and that of a third of a second before; since then he has been in the air or slipping. */ private firm = new THREE.Vector3(); private firm0 = new THREE.Vector3(); private firmT = 0; private slipped = false; private steep = false;
  constructor(public world: WorldQuery) {}

  get speed(): number { return Math.hypot(this.vel.x, this.vel.z); }
  /** Metres he still goes until he stands, if he stops from now on. */
  get stop(): number { return stopping(this.speed) / this.halt; }
  /** Metres he will go in the next t seconds, as far as he knows by now: he gains speed, or he takes it off for the steps in front of him. */
  later(t: number): number {
    const v = this.speed, to = this.wish, a = this.gain, q = a < -0.5 ? Math.min(t, Math.max(0, v - to) / -a) : a > 0.5 ? Math.min(t, Math.max(0, to - v) / a) : 0, on = v * t + a * q * (t - q / 2), low = this.next && to > 0 ? Motor.at(this.asked, Motor.pace(this.next)) : v; if (v <= low) return on;
    const c = calm(this.asked), r = Math.max(0, t - Math.max(0, this.way - (v * v - low * low) / (2 * c)) / v), b = Math.min(r, (v - low) / c); return Math.min(on, v * t - c * b * (r - b / 2));
  }
  /** The share of his usual braking with which he comes to a stand here: on stairs he ends the step he is on. */
  private get halt(): number { return 1 - 0.5 * smooth(0.2, 0.4, Math.abs(this.grade)); }
  /** Radians per second the body turns. */
  get turning(): number { return this.turned; }
  place(x: number, y: number, z: number, yaw = this.yaw): void { this.pos.set(x, y, z); this.was.copy(this.pos); this.safe.copy(this.pos); this.firm0.copy(this.firm.copy(this.pos)); this.firmT = 0; this.slipped = this.steep = false; this.base = y; this.yaw = this.yawWas = yaw; this.vel.set(0, 0, 0); this.grounded = true; this.climb = null; this.held = false; this.wall = 0; this.forget(); this.grade = this.grade0 = this.roundT = this.rate = this.wish = this.gain = this.aside = this.bend = this.airTime = this.jumpWish = this.recover = this.turned = this.load = this.legs = 0; this.effort = 1; }
  /** He is in the air over the place where he stood and comes down so fast, m/s. This is said anew in every frame; from the next step on he falls by himself. */
  hover(y: number, falls: number): void { this.pos.y = this.base = y; this.was.copy(this.pos); this.vel.set(0, -falls, 0); this.grounded = false; this.airTime = 0.2; }
  /** Remembered for a moment, so that a key pressed just before the landing still counts. */
  jump(): void { this.jumpWish = 0.18; }
  /** A step or two aside while going on, −1 left, 1 right: round somebody who stands in the way. */
  sidestep(side: number): void { this.round = side; this.roundT = 0.5; }

  step(w: Wish): void {
    this.was.copy(this.pos); this.yawWas = this.yaw; this.tick++; this.face(w); if (this.climb) { this.slipped = true; this.pull(this.climb, w); return; }
    const vx = this.vel.x, vz = this.vel.z; if (this.grounded) this.sense(); this.drive(w); const { vel: v, pos: p } = this;
    this.jumpWish -= TICK; this.coyote = this.grounded ? 0.1 : this.coyote - TICK;
    if (this.load > 0) { if ((this.load -= TICK) <= 1e-6 || !this.grounded) this.leap(); }
    else if (this.jumpWish > 0) { if (this.reach(w, LEDGE_MIN)) return; if (this.coyote > 0) this.gather(w); }
    else if (!this.grounded && w.speed > 0 && v.y < 1.4 && this.tick % 3 === 0 && this.reach(w, 0.12 + this.legs)) return; // caught the edge in mid-air
    if (this.grounded && (w.speed > 0 || this.speed > 0.3)) this.brink(w); this.travel(w);
    { const l = Math.hypot(v.x + vx, v.z + vz), ux = l > 0.05 ? (v.x + vx) / l : Math.sin(this.yaw), uz = l > 0.05 ? (v.z + vz) / l : -Math.cos(this.yaw), ax = clamp((v.x - vx) / TICK, -14, 14), az = clamp((v.z - vz) / TICK, -14, 14); this.gain += (ax * ux + az * uz - this.gain) * 0.15; this.aside += (az * ux - ax * uz - this.aside) * 0.15; }
    if (p.y < this.world.groundHeight(p.x, p.z) - 25 || !Number.isFinite(p.x + p.y + p.z)) { p.copy(this.safe); v.set(0, 0, 0); this.grounded = true; } else if (this.grounded && (this.safeT += TICK) > 0.5) { this.safeT = 0; this.safe.copy(p); }
    if (!this.grounded || this.steep) this.slipped = true; else if (this.slipped) { this.slipped = false; if (this.firm.y - p.y > LEDGE_MAX) this.onDown(Math.abs(this.firm0.y - this.firm.y) < 0.4 ? this.firm0 : this.firm, p); this.firm0.copy(this.firm.copy(p)); this.firmT = 0; } else if ((this.firmT += TICK) > 0.33) { this.firmT = 0; this.firm0.copy(this.firm); this.firm.copy(p); }
  }

  // ---- along the ground ------------------------------------------------------------------------------------------------
  /** The share of his speed that a slope leaves him: g metres of rise per metre, below 0 it goes down. On stairs he takes one step after the other when he walks, two at once when he runs. */
  private static pace(g: number): number {
    const a = Math.abs(g); return g > 0 ? 1 - 1.05 * Math.min(a, 0.2) - 1.12 * clamp(a - 0.2, 0, 0.11) - 1.4 * clamp(a - 0.31, 0, 0.08) - 0.72 * clamp(a - 0.39, 0, 0.25) : 1 + 0.4 * Math.min(a, 0.08) - 3 * clamp(a - 0.2, 0, 0.11) - 1.7 * clamp(a - 0.31, 0, 0.08) - 0.7 * clamp(a - 0.39, 0, 0.25);
  }
  /** The speed that is left of the wanted one when hill or stairs leave this share: nobody sprints on stairs. */
  private static at(want: number, share: number): number { return (want > SPEED.run ? SPEED.run + (want - SPEED.run) * smooth(0.45, 0.75, share) : want) * share; }
  /** … and the share with which that speed is v. */
  private static share(want: number, v: number): number { if (want <= SPEED.run) return v / want; let a = 0, b = 1; for (let i = 0; i < 8; i++) { const m = (a + b) / 2; if (Motor.at(want, m) < v) a = m; else b = m; } return a; }
  /** What the hill, the stairs and a hard landing leave of the wanted speed. */
  private slow(want: number): number {
    this.asked = want; if (this.tick % 5 === 0) this.foresee(want); let k = Motor.pace(this.grade); if (this.next) { this.way -= this.speed * TICK; if (this.way < -0.5) this.next = 0; else if (want > 0.1) { const v = Motor.at(want, Motor.pace(this.next)), to = Math.sqrt(v * v + 2 * calm(want) * Math.max(0, this.way - LATE * this.speed)); if (to < want) k = Math.min(k, Motor.share(want, to)); } }
    this.effort = damp(this.effort, k, k < this.effort ? 14 : 5, TICK); if (this.recover > 0) this.recover -= TICK; const s = this.onTerrain ? this.world.surfaceAt(this.pos.x, this.pos.z) : 'stone';
    return this.effort * (this.recover > 0 ? 0.45 : 1) * (s === 'mulch' ? 0.86 : s === 'gravel' || s === 'dirt' ? 0.95 : 1);
  }
  /** Is there a slope or a flight of stairs ahead, longer than one step? He takes the speed off before he is on it, as late as he comfortably can. By turns he looks close by and as far as that takes him. */
  private foresee(want: number): void {
    const p = this.pos, v = this.vel, s = this.speed; if (s < 0.6) { this.next = 0; return; } const x = v.x / s, z = v.z / s, floor = (d: number, from: number): number => this.world.floorHeight(p.x + x * d, p.z + z * d, from + STEP), near = this.tick % 10 === 0, far = near ? 0.4 : 0.45 + 1.5 * LATE * s + (0.45 * s * s) / calm(want); let y = p.y, a = 0, y0 = 0;
    for (let i = 0; i < 3; i++) { const d = far + 0.3 * i, h = floor(d, y + (i ? 0 : 0.5 * far)), q = (h - y) / 0.3; if (i === 2 && a * q > 0 && Math.max(Math.abs(a), Math.abs(q)) < 1) { const b = Math.abs(a) < Math.abs(q) ? a : q; if (Math.abs(b) > 0.2 && (!this.next || far < this.way || Motor.pace(b) < Motor.pace(this.next))) { this.next = b; let w = far; while (w > 0.25) { const e = floor(w - 0.15, y0); if (Math.abs(y0 - e) < 0.03) break; y0 = e; w -= 0.15; } this.way = w; /* from there back to its foot */ } } if (i === 0) y0 = h; a = q; y = h; }
  }
  /** The slope ahead, and metres to go until he is there; the speed he wants, whatever the ground leaves of it. */ private next = 0; private way = 0; private asked = 0;
  /** A body has weight: it pushes off and comes to a stand within a few steps, and at speed its way bends in an arc instead of breaking. Only when he wants to go back where he comes from he stops and starts again. */
  private drive(w: Wish): void {
    const v = this.vel, now = Math.hypot(v.x, v.z);
    if (!this.grounded) { // some say over the direction, little over the speed
      this.bend = 0; if (w.speed <= 0) return; const s = Math.max(w.speed, now * 0.9); let ax = (w.x * s - v.x) * 2, az = (w.z * s - v.z) * 2; const l = Math.hypot(ax, az); if (l > 5.5) { ax *= 5.5 / l; az *= 5.5 / l; } v.x += ax * TICK; v.z += az * TICK; return;
    }
    const ease = this.slow(w.speed); let s = Motor.at(w.speed, ease); if (s > 0) this.dodge(w, now); let wx = w.x, wz = w.z, free = 1; if (this.roundT > 0) { this.roundT -= TICK; const c = 0.62, q = 0.78 * this.round; wx = w.x * c - w.z * q; wz = w.z * c + w.x * q; }
    if (s > 0 && this.wall > 0) { this.wall--; const o = -(wx * this.wx + wz * this.wz); if (o > 0) { const ax = wx + o * this.wx, az = wz + o * this.wz, a = Math.hypot(ax, az), k = Motor.aside(a); free = a * k; wx = ax * k - 0.1 * o * this.wx; wz = az * k - 0.1 * o * this.wz; const l = Math.hypot(wx, wz); s *= l; wx /= l; wz /= l; free /= l; } } // along a wall he goes as fast as that part of his wish allows, instead of rubbing against it; right before it he stands (and leans on it so little that he feels it is still there)
    if (s > 0) for (const r of this.rims) if (r.age >= 0 && r.sure > 1 && wx * r.nx + wz * r.nz > 0) { const o = Math.min(wx * r.nx + wz * r.nz, Math.max((wx * r.nx + wz * r.nz) * clamp((KEEP + 0.3 - this.off(r)) / 0.2, 0, 1), this.early(wx * r.nx + wz * r.nz, s, this.off(r) - KEEP))); if (o <= 0) continue; wx -= o * r.nx; wz -= o * r.nz; const l = Math.hypot(wx, wz); s *= l * Motor.aside(l); if (l > 1e-4) { wx /= l; wz /= l; } } // at an edge the wish leads along it
    if (s > 0) for (const b of this.bars) if (b.age >= 0) { const o = this.early(-(wx * b.nx + wz * b.nz), s, this.pos.x * b.nx + this.pos.z * b.nz - b.at - RADIUS); if (o <= 0) continue; wx += o * b.nx; wz += o * b.nz; const l = Math.hypot(wx, wz); s *= l; if (l > 1e-4) { wx /= l; wz /= l; } } // he does not run into a wall to be thrown aside by it: his way bends beside it
    { const c = wx * w.x + wz * w.z, k = c > 0.97 ? 0 : smooth(0.24, 0.5, c * free) * smooth(0.1, 0.5, now), e = 1 - Math.exp(-TICK / 0.07); this.turnsX += ((wx - w.x) * k - this.turnsX) * e; this.turnsZ += ((wz - w.z) * k - this.turnsZ) * e; }
    this.wish = s * free; this.bend = 0; if (s <= 0) { if (now > 0) { const k = Math.max(0, 1 - this.halt * brake(now) * TICK / now); v.x *= k; v.z *= k; } return; }
    const steep = smooth(0.25, 0.4, Math.abs(this.grade)); if (w.face === null && now < 1.6) s *= 1 - smooth(0.9 - 0.5 * steep, 1.9 - 0.9 * steep, Math.abs(wrap(Math.atan2(wx, -wz) - this.yaw))) * (1 - smooth(0.8, 1.6, now)); // turn round first, then go; on stairs all the more, and there nobody starts with a jerk
    const c = now > 0.01 ? (v.x * wx + v.z * wz) / now : 1, arc = smooth(0.4, 1, now) * smooth(-0.75, -0.2, c), ax = wx * s - v.x, az = wz * s - v.z, al = ax * wx + az * wz, lx = ax - al * wx, lz = az - al * wz, ll = Math.hypot(lx, lz);
    const go = al > 0 ? Math.min(10 * al, c < 0 ? brake(now) : push(now) * (1 - 0.6 * steep)) : Math.max((ease < 0.8 ? 9 : 4.5) * al, -Math.max(EASE, ease < 0.95 ? 1.3 * calm(now) : 0)), side = ll > 1e-6 ? Math.min(12 * ll, 15) / ll : 0; let x = v.x + (wx * go + lx * side) * TICK, z = v.z + (wz * go + lz * side) * TICK;
    if (arc > 0) { // the way he has turns toward the way he wants, as fast as the ground lets him, and in a sharp curve he takes some speed off
      const off = Math.atan2((v.x * wz - v.z * wx) / now, c), most = Math.min(4.6, CURVE / now), om = clamp(off * 11, -most, most), t = s * (1 - 0.3 * smooth(0.35, 1.6, Math.abs(off))), g = t > now ? Math.min(10 * (t - now), push(now) * (1 - 0.6 * steep)) : -Math.min((ease < 0.8 ? 9 : 4.5) * (now - t), Math.max(EASE, ease < 0.95 ? 1.3 * calm(now) : 0)), n = 1 + (g * TICK) / now, ca = Math.cos(om * TICK) * n, sa = Math.sin(om * TICK) * n;
      x += (v.x * ca - v.z * sa - x) * arc; z += (v.z * ca + v.x * sa - z) * arc; this.bend = om * arc;
    }
    v.x = x; v.z = z;
  }
  /** So much of the share `into` of his wish that leads at a wall or over an edge, `left` metres from him, he gives up already, at the speed s: the more the nearer he is. Only of one that leads past it: who goes straight for a wall wants to go there. */
  private early(into: number, s: number, left: number): number { return into <= 0 ? 0 : Math.max(0, into - (0.15 + Math.max(0, left) / EARLY) / s) * smooth(0.25, 0.5, Math.sqrt(Math.max(0, 1 - into * into))); }
  /** The walls near him. */ private bars: [Bar, Bar] = [{ nx: 0, nz: 0, at: 0, h: 0, age: -1 }, { nx: 0, nz: 0, at: 0, h: 0, age: -1 }];
  /** Metres to an upright in a direction from a point beside him, −1: there is none within `far`. */
  private probe(x: number, z: number, y: number, dx: number, dz: number, far: number): number { const h = this.world.raycast(this.o.set(x, y, z), this.d.set(dx, 0, dz), far); return h && Math.abs(h.normal.y) < 0.6 ? h.distance : -1; }
  /** What is he going to run into? By turns he feels for it at the height of his knees and of his chest, with two rays side by side: how it runs is where they meet it, so the posts of a railing are a railing. Then, is it still beside him? */
  private sense(): void {
    const p = this.pos, v = this.vel, now = Math.hypot(v.x, v.z), k = this.tick & 7, B = this.bars; if (k === 0 || k === 4) {
      if (now < 0.7) return; const x = v.x / now, z = v.z / now, h = k ? 1 : STEP + 0.08, far = RADIUS + 0.15 + AHEAD * now, a = this.probe(p.x + z * 0.14, p.z - x * 0.14, p.y + h, x, z, far); if (a < 0) return; const b = this.probe(p.x - z * 0.14, p.z + x * 0.14, p.y + h, x, z, far); if (b < 0) return;
      const m = Math.min(a, b), qx = p.x + x * (m - 0.12), qz = p.z + z * (m - 0.12), y = this.world.floorHeight(qx, qz, p.y + h); if (this.probe(qx, qz, y + STEP + 0.05, x, z, 0.3 + Math.abs(a - b)) < 0) return; /* only the next steps of a flight */
      const c = (a - b) / 0.28, l = Math.hypot(1, c), nx = (-x + z * c) / l, nz = (-z - x * c) / l, o = B[0].age >= 0 && B[0].nx * nx + B[0].nz * nz > 0.9 ? B[0] : B[1].age >= 0 && B[1].nx * nx + B[1].nz * nz > 0.9 ? B[1] : B[0].age < 0 ? B[0] : B[1].age < 0 ? B[1] : B[0].age > B[1].age ? B[0] : B[1];
      o.nx = nx; o.nz = nz; o.at = (p.x + z * 0.14 + x * a) * nx + (p.z - x * 0.14 + z * a) * nz; o.h = h; o.age = 0; return;
    }
    const b = B[k & 1]; if (b.age < 0 || (k !== 2 && k !== 7)) return; b.age += 8; const d = p.x * b.nx + p.z * b.nz - b.at, q = d > 0 && d < 2.5 ? this.probe(p.x, p.z, p.y + b.h, -b.nx, -b.nz, d + 0.2) : -1; if (q < 0) { if (b.age > 12 || d > 2.5) b.age = -1; } else { b.at += d - q; b.age = 0; }
  }
  /** The share of a way along a wall or an edge that he takes when this much of his wish leads along it: who has it right before him stands there, and does not creep along it sideways. */
  private static aside(share: number): number { return smooth(0.2, 0.42, share); }
  /** So much the way he takes differs from the one he wants, where a wall or an edge leads him: his body turns with it. */ private turnsX = 0; private turnsZ = 0;
  /** Nobody runs head-on into a tree and stays there: when a trunk or a lamp post stops him, he goes round it on the nearer side. */
  private dodge(w: Wish, now: number): void {
    if (this.roundT > 0 || now > 0.6 || this.tick % 8) return; const p = this.pos, h = this.world.raycast(this.o.set(p.x, p.y + 1, p.z), this.d.set(w.x, 0, w.z), RADIUS + 0.35); if (!h || h.surface !== 'wood') return;
    const side = h.normal.x * -w.z + h.normal.z * w.x; this.round = side < 0 ? -1 : 1; this.roundT = 0.35; // which side of the trunk's middle he looks at
  }
  /** The body turns to where it is going: with the way in a curve, a little ahead of it, and round on the spot only when it is slow enough for that. It takes a moment to begin with it. Right round there are two ways: it goes on to the side to which it turns already, or else with its back to the lens. */
  private face(w: Wish): void {
    const v = this.vel, s = Math.hypot(v.x, v.z); let to = this.yaw, with0 = 0;
    if (this.climb) to = Math.atan2(this.climb.x, -this.climb.z); else if (w.face !== null) to = w.face; else if (w.speed > 0) { const k = s > 0.01 ? (3 * smooth(0.8, 2.6, s)) / s : 0, wx = w.x + this.turnsX, wz = w.z + this.turnsZ; to = (v.x * wx + v.z * wz) < -0.5 * s && s > 1.6 ? Math.atan2(v.x, -v.z) : Math.atan2(wx + v.x * k, -(wz + v.z * k)); with0 = this.bend * smooth(0.8, 1.8, s); } else if (s > 0.6) to = Math.atan2(v.x, -v.z);
    const free = w.face === null && !this.climb, om = (free ? 10 : 13) - (free ? 1 : 3) * Math.min(1, s / SPEED.sprint), most = free ? (6.2 - 1.4 * smooth(0.5, 4, s)) * (1 - 0.35 * smooth(0.25, 0.4, Math.abs(this.grade))) /* on stairs it takes a step more */ : 8, gain = free ? 62 : 1e4; let e = wrap(to - this.yaw);
    if (free && Math.abs(e) > 2) { const f = e < 0 ? e + 2 * Math.PI : e - 2 * Math.PI, past = (a: number): number => { if (w.view === undefined) return 0; const s = Math.sign(a), c = s * (w.view + Math.PI - this.yaw), k = c - 2 * Math.PI * Math.floor(c / (2 * Math.PI)); return k > 0.3 && k < Math.abs(a) - 0.3 ? 0.9 : 0; }; if (Math.abs(f) - 0.35 * this.rate * Math.sign(f) + past(f) < Math.abs(e) - 0.35 * this.rate * Math.sign(e) + past(e)) e = f; }
    if (free) e *= w.sure ?? 1;
    this.rate = clamp(this.rate + clamp(om * om * e + 2 * om * (with0 - this.rate), -gain, gain) * TICK, -most, most); if (!this.grounded) this.rate *= 0.93; this.yaw = wrap(this.yaw + this.rate * TICK); this.turned = this.rate;
  }

  /** Height of what carries the feet at a point, looking down from `from`: ground, stairs and decks, and also the top of a low wall. */
  private floor(x: number, z: number, from: number): number {
    const w = this.world, g = w.groundHeight(x, z), h = w.raycast(this.o.set(x, from, z), DOWN, this.grounded ? 1.2 : 2.6); let y = g; this.onTerrain = true;
    if (h) { if (g > from || h.point.y > g) { y = h.point.y; this.onTerrain = false; } } else if (g > from) { y = w.floorHeight(x, z, from); this.onTerrain = y === g; }
    return y;
  }
  /** The normal of the map is smooth over a metre, also where an upright face runs through it. This is the one of the piece of ground a point lies on: of the two sides the flatter one counts. */
  private lean(x: number, z: number, n: THREE.Vector3): THREE.Vector3 {
    const w = this.world, d = 0.15, h = w.groundHeight(x, z), a = w.groundHeight(x + d, z) - h, b = h - w.groundHeight(x - d, z), c = w.groundHeight(x, z + d) - h, e = h - w.groundHeight(x, z - d);
    return n.set(a * b <= 0 ? 0 : -(Math.abs(a) < Math.abs(b) ? a : b) / d, 1, c * e <= 0 ? 0 : -(Math.abs(c) < Math.abs(e) ? c : e) / d).normalize();
  }
  /** May the feet go there? Not into water, not up a wall of ground, not onto a bench by mistake. */
  private open(x: number, z: number, y: number): boolean {
    if (this.onTerrain && y - this.world.groundHeight(x, z) < 0.3 && this.world.surfaceAt(x, z) === 'water' && this.world.surfaceAt(this.was.x, this.was.z) !== 'water') return false;
    const f = this.floor(x, z, y + this.legs + STEP); this.f = f; if (f > y + STEP + 0.02) return false; return f - y <= (this.grounded ? SHIN : 0.12 + this.legs) || this.world.floorHeight(x, z, y + STEP) > f - 0.05;
  }
  /** Around this place there is nothing for a good step, up to a hand's breadth over his head. */ private bare = new THREE.Vector3(0, 1e9, 0); private ask = 0;
  /** Out of the walls. On a lawn there are none: a look round with a wider body says so, and holds until he has gone a foot's length from there or has risen or sunk by as much. (Posts are listed 60 cm round themselves, src/world/query.ts, so it must not hold any longer.) */
  private push(p: THREE.Vector3): boolean {
    const c = this.bare, x = p.x - c.x, z = p.z - c.z; if (x * x + z * z < 0.078 && Math.abs(p.y - c.y) < 0.3) return false;
    if (this.tick >= this.ask) { if (!this.world.resolveCapsule(this.q.set(p.x, p.y - 0.3, p.z), 1.1, 2.6)) { c.copy(p); return false; } this.ask = this.tick + 12; } const l = this.legs; p.y += l; const hit = this.world.resolveCapsule(p, RADIUS, HEIGHT - l); p.y -= l; return hit;
  }
  private f = 0; /** The wall he touched last, its normal, and for how many ticks that still counts. */ private wall = 0; private wx = 0; private wz = 0; /** The last place where he had ground under him, and whether there was one since he was put down. */ private hx = 0; private hz = 0; private held = false;
  private level(k: number): void { this.grade0 *= 1 - k * TICK; this.grade *= 1 - k * TICK; }

  private travel(w: Wish): void {
    const { pos: p, vel: v, world, bounds: b } = this, ox = p.x, oy = p.y, oz = p.z;
    if (this.grounded && v.x === 0 && v.z === 0) { this.level(4); if (!this.people?.(p, 0.28)) return; const px = p.x, pz = p.z; this.push(p); if (Math.hypot(p.x - px, p.z - pz) > 0.02 || !this.open(p.x, p.z, p.y) || p.y - this.f > DROP) { p.x = ox; p.z = oz; } else p.y = this.f; return; } // stands: nothing to find out
    this.steep = false; if (this.grounded && this.onTerrain) { // too steep to climb: along the contour, and slowly down
      const n = world.groundNormal(ox + v.x * TICK, oz + v.z * TICK, this.n); if (n.y < STEEP && this.lean(ox + v.x * TICK, oz + v.z * TICK, n).y < STEEP) { this.steep = true; const l = n.x * n.x + n.z * n.z, up = n.x * v.x + n.z * v.z; if (up < 0) { v.x -= (up * n.x) / l; v.z -= (up * n.z) / l; } if (this.speed < 2.5) { v.x += n.x * 9 * TICK; v.z += n.z * 9 * TICK; } }
    }
    this.legs = this.grounded ? 0 : this.drawn(0); const nx = ox + v.x * TICK, nz = oz + v.z * TICK; p.x = nx; p.z = nz; if (fence(p, ox, oz, b) && w.speed > 0) this.onEdge();
    if (!this.grounded && this.barred(ox, oz)) this.beside(ox, oz);
    const bx = p.x, bz = p.z; this.push(p); let sx = p.x - bx, sz = p.z - bz, l = Math.hypot(sx, sz);
    if (l > 1e-6 && !this.grounded) { const most = 0.03 + this.speed * TICK; if (l > most) { p.x = bx + (sx * most) / l; p.z = bz + (sz * most) / l; } if (this.between(ox, oz, this.legs + STEP)) { p.x = ox; p.z = oz; } } // a wall that begins to count as he comes down moves him out of its way, it does not throw him, and never to its other side
    if (l > 1e-6) { sx /= l; sz /= l; const into = v.x * sx + v.z * sz; if (into < 0) { v.x -= into * sx; v.z -= into * sz; } this.wall = 9; this.wx = sx; this.wz = sz; } // the speed into the wall is gone, the rest slides on
    if (this.people) { const px = p.x, pz = p.z; if (this.people(p, 0.28)) { sx = p.x - px; sz = p.z - pz; l = Math.hypot(sx, sz); if (l > 1e-6) { sx /= l; sz /= l; const into = v.x * sx + v.z * sz; if (into < 0) { v.x -= into * sx * 0.6; v.z -= into * sz * 0.6; } const ax = p.x, az = p.z; this.push(p); if (Math.hypot(p.x - ax, p.z - az) > 0.05) { p.x = ox; p.z = oz; } } } }
    if (!this.open(p.x, p.z, p.y)) { // a ledge in the way: go along it if one of the axes is free
      const tx = p.x, tz = p.z; if (this.open(tx, oz, p.y)) { p.z = oz; v.z = 0; } else if (this.open(ox, tz, p.y)) { p.x = ox; v.x = 0; } else { p.x = ox; p.z = oz; v.x = v.z = 0; this.f = this.floor(ox, oz, p.y + STEP); }
    }
    let f = this.f; const ds = Math.hypot(p.x - ox, p.z - oz);
    if (this.grounded) {
      if (p.y - f <= DROP) { this.held = true; this.hx = p.x; this.hz = p.z; } else f = this.span(w, f, ds);
      if (p.y - f > DROP && this.held && (this.gone(p.x, p.z) || this.gone(p.x + w.x * 0.12, p.z + w.z * 0.12))) { // not over this edge: he stays, or draws his foot back from over a crack
        this.along(v); p.x = ox + v.x * TICK; p.z = oz + v.z * TICK; f = this.floor(p.x, p.z, oy + STEP); if (p.y - f > DROP) { p.x = ox; p.z = oz; v.x = v.z = 0; f = this.floor(ox, oz, oy + STEP); }
        if (p.y - f > DROP) { const x = this.hx - ox, z = this.hz - oz, l = Math.hypot(x, z); if (l > 0.04) { p.x += (x * 0.04) / l; p.z += (z * 0.04) / l; f = p.y; } else { p.x = this.hx; p.z = this.hz; f = this.floor(p.x, p.z, oy + STEP); } }
      }
      if (p.y - f > DROP) { this.grounded = false; v.y = 0; this.airTime = 0; this.base = p.y; } else { p.y = f; if (ds > 1e-5) { const k = 1 - Math.exp(-ds / 0.36); this.grade0 += ((f - oy) / ds - this.grade0) * k; this.grade += (this.grade0 - this.grade) * k; } else this.level(4); }
    } else {
      v.y -= GRAVITY * TICK * (v.y > 0 && !w.high ? 1.25 : 1); p.y += v.y * TICK; this.airTime += TICK; this.level(3);
      if (p.y <= f && v.y <= 0) { const hit = -v.y; p.y = f; v.y = this.legs = 0; this.grounded = true; this.forget(); const hard = clamp((hit - 5.6) / 6, 0, 1); if (hard > 0) { v.x *= 1 - 0.6 * hard; v.z *= 1 - 0.6 * hard; this.recover = 0.15 + 0.35 * hard; } if (this.airTime > 0.12) this.onLand(hit); this.airTime = 0; }
    }
    // Wedged somewhere no rule foresaw: after two seconds of pushing in vain, back to the last good place.
    this.stuck = w.speed > 0 && this.grounded && l > 0.02 && ds < 0.002 ? this.stuck + TICK : 0; if (this.stuck > 2 && this.safe.distanceToSquared(p) > 0.04) { this.stuck = 0; p.copy(this.safe); }
  }

  /** The upright between a place and where he is now, at a height over his feet. */
  private between(x: number, z: number, high: number): RayHit | null { const p = this.pos, dx = p.x - x, dz = p.z - z, l = Math.hypot(dx, dz); return l > 1e-6 ? this.world.raycast(this.o.set(x, p.y + high, z), this.d.set(dx / l, 0, dz / l), l) : null; }
  /** Metres his legs may be drawn up after so many seconds: that takes them a tenth of a second when he has left the ground, and before he stands they have to be down again. Only something under him that reaches higher than his stretched feet keeps them up. */
  private drawn(after: number): number {
    const v = this.vel.y, h = this.pos.y - this.f, up = LEGS * Math.min(1, (this.airTime + after) / 0.1); if (h <= 0) return up; const t = (v + Math.sqrt(v * v + 2 * GRAVITY * h)) / GRAVITY - after; return up * smooth(0, 0.1, t);
  }
  /** In the air: does an upright bar the way of this tick? Its normal is left in `n`. What reaches only to his knees does not push him (a step does not either), so a jump may lead over it. But he does not go through what has grown higher while he sank, and a low wall with two faces and nothing on top to land on he crosses only if he gets out on its other side before it counts. */
  private barred(ox: number, oz: number): boolean {
    const p = this.pos, v = this.vel, n = this.n, w = this.world, l = this.legs, feet = p.y + l, high = this.between(ox, oz, l + STEP), h = high ?? this.between(ox, oz, l + 0.13); if (!h || (!high && h.surface === 'wood')) return false; if (n.copy(h.normal).setY(0).lengthSq() < 0.3) { if (!high) return false; n.set(ox - p.x, 0, oz - p.z); } n.normalize(); if (n.dot(this.d) > 0) n.negate();
    if (high) return true; if (this.floor(p.x, p.z, feet + STEP) > feet) return false; const x = h.point.x - 0.012 * n.x, z = h.point.z - 0.012 * n.z, back = w.raycast(this.o.set(x, feet + 0.13, z), this.d.copy(n).negate(), 0.6); if (!back || back.distance < 0.09) return false;
    const t = (back.distance + 0.03) / Math.max(0.3, -(v.x * n.x + v.z * n.z)), y = Math.min(feet, p.y + (v.y - 0.5 * GRAVITY * t) * t + this.drawn(t)); return w.raycast(this.o.set(x + 0.03 * n.x, y + STEP, z + 0.03 * n.z), this.d, back.distance + 0.05) !== null;
  }
  /** Then along it, with what is left of his speed. */
  private beside(ox: number, oz: number): void {
    const p = this.pos, v = this.vel, n = this.n, into = v.x * n.x + v.z * n.z, m = (p.x - ox) * n.x + (p.z - oz) * n.z; v.x -= into * n.x; v.z -= into * n.z; p.x -= m * n.x; p.z -= m * n.z; if (this.between(ox, oz, this.legs + STEP) || this.between(ox, oz, this.legs + 0.13)) { p.x = ox; p.z = oz; }
  }

  /** There is nothing under him. Is it only a crack in his way, with a floor before and behind him at about this height? Then he goes on as if it were not there. */
  private span(w: Wish, below: number, ds: number): number {
    const p = this.pos, x = w.speed > 0 ? w.x : Math.sin(this.yaw), z = w.speed > 0 ? w.z : -Math.cos(this.yaw), a = this.side(x, z, STRIDE); if (a >= STRIDE) return below;
    const y = this.f; if (this.side(-x, -z, STRIDE - a) >= STRIDE) return below; this.onTerrain = false; return p.y + (y - p.y) * Math.min(1, ds / 0.3);
  }
  /** Metres to the next floor at his height in a direction, STRIDE when there is none within `far`. Its height is left in `f`. */
  private side(x: number, z: number, far: number): number { const p = this.pos; for (let d = 0.1; d <= far; d += 0.1) { this.f = this.floor(p.x + x * d, p.z + z * d, p.y + STEP); if (Math.abs(this.f - p.y) < DROP) return Math.min(d, STRIDE - 0.01); } return STRIDE; }

  private rims: [Rim, Rim] = [{ x: 0, z: 0, nx: 0, nz: 0, age: -1, sure: 0, px: 0, pz: 0 }, { x: 0, z: 0, nx: 0, nz: 0, age: -1, sure: 0, px: 0, pz: 0 }]; private calm = 0;
  private forget(): void { this.rims[0].age = this.rims[1].age = this.bars[0].age = this.bars[1].age = -1; }
  /** Metres from him to the line of an edge. */
  private off(r: Rim): number { return (r.x - this.pos.x) * r.nx + (r.z - this.pos.z) * r.nz; }
  /** Takes the part of a speed that leads over the edges he knows. */
  private along(v: THREE.Vector3): void { let any = false; for (const r of this.rims) if (r.age >= 0) { const o = v.x * r.nx + v.z * r.nz; any = true; if (o > 0) { v.x -= o * r.nx; v.z -= o * r.nz; } } if (!any) v.x = v.z = 0; }
  /** Lies the floor at a point that much deeper than his feet? On open ground this costs no ray. */
  private gone(x: number, z: number, depth = BRINK): boolean { const y = this.pos.y; return this.world.groundHeight(x, z) < y - depth && !this.world.raycast(this.o.set(x, y + STEP, z), DOWN, STEP + depth); }
  /** Where between two distances in a direction (firm, deep) does the ground break off? NaN when it only slopes away, as a bank or a stair does, or is there again after a crack. */
  private edge(x: number, z: number, dx: number, dz: number, a: number, b: number): number {
    for (let i = 0; i < 5; i++) { const m = (a + b) / 2; if (this.gone(x + dx * m, z + dz * m, BRINK - 0.3)) b = m; else a = m; }
    const p = this.pos.y, ax = x + dx * (a - 0.12), az = z + dz * (a - 0.12), g = this.world.groundHeight(ax, az), h = Math.abs(g - p) < 0.3 ? null : this.world.raycast(this.o.set(ax, p + STEP, az), DOWN, STEP + BRINK), low = p - (h ? h.point.y : g), c = b + 0.12, e = b + STRIDE; // `low`: so much lower than his feet is the ground right before the edge
    return this.gone(x + dx * c, z + dz * c, low + BRINK - 0.02) && this.gone(x + dx * e, z + dz * e, low + DROP) ? b : NaN;
  }
  /** Before such an edge he slows down in time; what is left of his speed takes him along it. */
  private brink(w: Wish): void {
    const p = this.pos, v = this.vel, s = this.speed, k = this.tick & 3, own = w.speed <= 0 || (s > 0.5 && k < 3), dx = own ? v.x / s : w.x, dz = own ? v.z / s : w.z, far = KEEP + 0.3 + (s * s) / (2 * HALT);
    let d = k === 0 ? far : k === 1 ? 0.55 * far : 0.5; // the far end of the way he needs to stop, half of it, right before his feet, and where he wants to go, by turns
    for (const r of this.rims) if (r.age >= 0) { r.age++; const c = dx * r.nx + dz * r.nz; if (c > 0.05) d = Math.min(d, this.off(r) / c - 0.15); } // only what is nearer than the edges he knows
    if (d > 0.05 && this.tick > this.calm && this.gone(p.x + dx * d, p.z + dz * d, BRINK - 0.3)) {
      const e = this.edge(p.x, p.z, dx, dz, 0, d); if (e !== e) this.calm = this.tick + 6; else { const [a, b] = this.rims, r = a.age < 0 ? a : b.age < 0 ? b : this.off(a) > this.off(b) ? a : b; r.x = p.x + dx * e; r.z = p.z + dz * e; r.nx = dx; r.nz = dz; r.px = p.x; r.pz = p.z; r.age = r.sure = 0; }
    } else this.feel();
    for (let i = 0; i < 2; i++) for (const r of this.rims) if (r.age >= 0) { const o = this.off(r), over = v.x * r.nx + v.z * r.nz - Math.sqrt(2 * HALT * Math.max(0, o - KEEP)); if (o > far + 1.5) r.age = -1; else if (over > 0) { const c = o > 0.1 ? Math.min(over, 11 * TICK) : over; v.x -= c * r.nx; v.z -= c * r.nz; } }
  }
  /** One look at one of the edges he knows: how does it run (a second point of it, a step to the side), and is it still there after he has gone on? */
  private feel(): void {
    const p = this.pos; for (const r of this.rims) {
      if (r.age < 0) continue; if (r.sure < 2) {
        const c = (r.sure ? 1 : -1) * ((this.tick >> 2) & 1 ? 0.4 : -0.4), x = r.x - r.nz * c, z = r.z + r.nx * c; r.sure++; if (!this.gone(x + r.nx * 0.7, z + r.nz * 0.7, BRINK - 0.3)) return;
        const e = this.gone(x - r.nx * 0.7, z - r.nz * 0.7, BRINK - 0.3) ? -0.7 : this.edge(x, z, r.nx, r.nz, -0.7, 0.7); if (e !== e) return;
        const tx = -r.nz * c + r.nx * e, tz = r.nx * c + r.nz * e, l = Math.hypot(tx, tz) * Math.sign(c), nx = tz / l, nz = -tx / l; r.nx = nx; r.nz = nz; r.sure = 2; return;
      }
      if (r.age > 60 || (r.age > 6 && Math.hypot(p.x - r.px, p.z - r.pz) > 0.2 + 0.06 * this.speed) || (r.age > 25 && this.speed < 0.3)) {
        const o = Math.max(0.1, this.off(r)) + 0.4; if (!this.gone(p.x + r.nx * o, p.z + r.nz * o, BRINK - 0.3)) { r.age = -1; return; } const e = this.edge(p.x, p.z, r.nx, r.nz, 0, o); if (e !== e) { r.age = -1; return; } r.x = p.x + r.nx * e; r.z = p.z + r.nz * e; r.px = p.x; r.pz = p.z; r.age = r.sure = 0; return;
      }
    }
  }

  // ---- up and down -------------------------------------------------------------------------------------------------------
  /** Down into the knees first, if there is time for it: the slower he goes the more. */
  private gather(w: Wish): void { const t = w.quick || !this.grounded ? 0 : LOAD * (1 - smooth(0.9, 2.9, this.speed)); this.jumpWish = 0; this.loads = t; if (t < 2 * TICK) this.leap(); else this.load = t; }
  private leap(): void {
    let v = JUMP; const p = this.pos, h = this.world.raycast(this.o.set(p.x, p.y + 1.5, p.z), UP, 1.4); if (h) v = Math.min(JUMP, Math.sqrt(2 * GRAVITY * Math.max(0.05, h.distance - 0.36))); // not through the ceiling
    this.vel.y = v; this.grounded = false; this.base = p.y; this.coyote = this.jumpWish = this.airTime = this.load = 0; this.f = p.y; this.onJump();
  }
  /** Is there an edge in front that the hands can hold, with room to stand on it? Then start pulling. */
  private reach(w: Wish, low: number): boolean {
    const p = this.pos, world = this.world, d = this.d; if (w.speed > 0) d.set(w.x, 0, w.z); else d.set(Math.sin(this.yaw), 0, -Math.cos(this.yaw)); const far = RADIUS + (this.grounded ? 0.3 + 0.07 * this.speed : 0.2);
    const l = this.legs; let h = world.raycast(this.o.set(p.x, p.y + (this.grounded ? 0.4 : 0.14 + l), p.z), d, far) ?? (this.grounded ? world.raycast(this.o.set(p.x, p.y + 0.95, p.z), d, far) : null); if (!h || h.surface === 'wood') return false;
    const n = this.n.copy(h.normal).setY(0); if (n.lengthSq() < 0.3) return false; n.normalize(); if (n.dot(d) > 0) n.negate(); if (n.dot(d) > -0.55) return false; // only when facing it
    const ax = h.point.x, az = h.point.z, ahead = h.distance; let x = 0, z = 0, y = -1e9;
    for (let deep = 0.24; deep > 0.05 && y - p.y < low; deep -= 0.13) { // a wall may be thin: feel nearer to its face too
      x = ax - n.x * deep; z = az - n.z * deep; const g = world.groundHeight(x, z); h = world.raycast(this.o.set(x, p.y + l + LEDGE_MAX + 0.04, z), DOWN, LEDGE_MAX); y = h && Math.abs(h.normal.y) > 0.8 ? h.point.y : -1e9; if (g < p.y + l + LEDGE_MAX && g > y) y = g;
    }
    const rise = y - p.y; if (rise < low || rise > (this.grounded ? LEDGE_MAX : 1.12 + l) || y - this.base > 1.6 && !this.grounded) return false;
    // over the edge the way has to be free as well: behind a wall that goes on above it, or behind a railing, there may be ground at the right height, but nobody gets there
    const away = Math.hypot(x - p.x, z - p.z); if (away > 0.02) { d.set((x - p.x) / away, 0, (z - p.z) / away); if (world.raycast(this.o.set(p.x, y + 0.35, p.z), d, away) || world.raycast(this.o.set(p.x, y + 1, p.z), d, away)) return false; }
    const q = this.q.set(x, y, z); world.resolveCapsule(q, 0.24, HEIGHT); if (Math.hypot(q.x - x, q.z - z) > 0.1) return false; if (world.raycast(this.o.set(x, y + 0.2, z), UP, HEIGHT - 0.2)) return false;
    const c = this.cl; c.t = 0; c.time = rise < 0.4 ? 0.14 + 0.6 * rise : 0.26 + 0.4 * rise; c.from.copy(p); c.to.copy(q); c.edge = y; c.x = -n.x; c.z = -n.z; c.ahead = ahead; c.keep = this.speed * (1 - 0.6 * rise); this.climb = c; this.jumpWish = this.legs = this.load = 0; this.vel.set(0, 0, 0); this.grounded = false; this.airTime = 0; this.onClimb(rise); return true;
  }
  /** Up along the wall first, then over the edge; at the top the feet walk on if the key is still held. */
  private pull(c: Climb, w: Wish): void {
    c.t = Math.min(1, c.t + TICK / c.time); const p = this.pos, u = c.t, up = smooth(0, 0.74, u), over = smooth(0.5, 1, u), near = (c.ahead - 0.3) * smooth(0, 0.3, u); // step up to the wall while the arms reach
    p.y = c.from.y + (c.edge - c.from.y) * up; const bx = c.from.x + c.x * near, bz = c.from.z + c.z * near; p.x = bx + (c.to.x - bx) * over; p.z = bz + (c.to.z - bz) * over;
    if (u >= 1) { this.climb = null; this.grounded = true; this.held = false; this.forget(); this.onTerrain = false; p.copy(c.to); this.grade = 0; const s = w.speed > 0 ? Math.min(w.speed, Math.max(1.2, c.keep)) : 0; this.vel.set(w.x * s, 0, w.z * s); this.airTime = 0; }
  }
  /** For the avatar: height of the edge over the feet now, and metres to it. */
  get ledge(): number { return this.climb ? Math.max(0, this.climb.edge - this.pos.y) : 0; }
  get ahead(): number { const c = this.climb, p = this.pos; return c ? c.ahead - (p.x - c.from.x) * c.x - (p.z - c.from.z) * c.z : 0; }
  surface(): SurfaceType { return this.onTerrain ? this.world.surfaceAt(this.pos.x, this.pos.z) : solidName(this.world.surfaceAt(this.pos.x, this.pos.z)); }
}
/** On stairs and decks the map below may show a lawn or a street; feet hear stone. */
const solidName = (s: SurfaceType): SurfaceType => (s === 'brick' || s === 'concrete' || s === 'wood' || s === 'metal' || s === 'stone' ? s : 'concrete');
