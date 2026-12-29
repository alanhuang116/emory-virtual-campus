import * as THREE from 'three';
import type { WorldQuery } from '../core/types.ts';
import type { Spot3 } from '../play/contracts.ts';
import { STEP } from '../world/query.ts';
import type { Crowns } from './crowns.ts';
import { clamp, damp, Glide, smooth, wrap } from './motor.ts';

/** How the camera stands to what it follows. Walking, riding, sitting and talking differ only in these numbers; the rig eases from one to the next. */
export interface Shot {
  /** Metres behind at the wheel's middle position. */ dist: number;
  /** Height over the ground of the point it turns about, and of the eyes. */ up: number; eye: number;
  /** Over the right shoulder. */ side: number; /** Metres the point runs ahead at a sprint. */ lead: number;
  /** Degrees added to the visitor's own angle of view. */ fov: number;
  /** Per second: how fast the view swings in behind the subject when the visitor leaves it alone, and how far it looks down then. 0: never. */ follow: number; down: number;
  /** Look about slowly when nobody touches anything: on a bench. */ drift?: boolean;
  /** No walls to mind: inside a vehicle. */ free?: boolean;
  /** A conversation: the lens comes over the shoulder to so many metres from the face it looks at, and the view narrows slowly. The face stands clear of what the page writes below (`cover`). */ face?: { near: number };
}
export const SHOTS = {
  walk: { dist: 3.6, up: 1.5, eye: 1.62, side: 0.38, lead: 0.45, fov: 0, follow: 0, down: -0.08 },
  sprint: { dist: 4, up: 1.46, eye: 1.6, side: 0.34, lead: 0.45, fov: 6, follow: 0, down: -0.08 },
  /** Heights over the top of the seat, not over the ground. */
  sit: { dist: 2.9, up: 0.8, eye: 0.78, side: 0.42, lead: 0, fov: 0, follow: 0, down: -0.06, drift: true },
  lawn: { dist: 2.7, up: 0.76, eye: 0.7, side: 0.42, lead: 0, fov: 0, follow: 0, down: -0.1, drift: true },
  talk: { dist: 1.9, up: 1.56, eye: 1.62, side: 0.47, lead: 0, fov: 0, follow: 0, down: -0.04, face: { near: 2.5 } },
  aim: { dist: 2.3, up: 1.6, eye: 1.62, side: 0.62, lead: 0, fov: -7, follow: 0, down: 0 },
} satisfies Record<string, Shot>;

/** An angle of view is meant for a screen that is wider than tall. Held upright a phone would show a keyhole with it (62° are 31° across), so the picture grows upwards and sideways: 86° up, 46° across on a long phone. Degrees. */
export function upright(fov: number, aspect: number): number { return aspect >= BROAD ? fov : (Math.atan(Math.tan((fov * Math.PI) / 360) * Math.pow(BROAD / Math.max(0.3, aspect), 0.44)) * 360) / Math.PI; }
const BROAD = 1.25, /** Degrees, face to face. */ CLOSE = 34;

/** What is followed, as it is drawn in this frame. */
export interface Subject {
  x: number; /** The ground under it. */ y: number; z: number; vx: number; vz: number; /** Upward speed in the air. */ vy: number; /** Metres per second it climbs a slope or a stair, smoothed. */ rise: number;
  /** Radians: where it is going. */ course: number; speed: number; grounded: boolean; /** Radians to the right. */ roll: number;
  /** How the thing he sits in stands against the horizon: the whole view leans with it. */ tilt?: THREE.Quaternion;
}

/** Metres kept between the lens and any surface: the near plane's corners are 0.19 away. */
const SKIN = 0.21;
/** And over the ground. */
const CLEAR = 0.24, WHISKERS = [0.24, -0.24, 0.52, -0.52];

/** Follows a value that jumps: it sets off softly and comes to rest softly, critically damped and solved exactly, so it is the same at every frame rate. */
class Soft {
  private v = 0;
  constructor(public x: number) {}
  set(x: number): void { this.x = x; this.v = 0; }
  to(t: number, om: number, dt: number): void { const e = this.x - t, k = Math.exp(-om * dt), a = (this.v + om * e) * dt; this.v = (this.v - om * a) * k; this.x = t + (e + a) * k; }
}

/**
 * The camera on its boom. It turns about a point over the shoulder; the boom shortens before a wall cuts it, at once when it must, and grows again without haste.
 * Heights are filtered against the expected climb, so stairs neither shake the view nor leave it behind.
 */
export class CameraRig {
  /** Radians: 0 looks north, positive turns right; pitch up positive. */ yaw = 0; pitch = -0.08;
  /** The visitor's angle of view, degrees. */ fov = 62;
  /** Reduced motion: nothing moves that the visitor did not move. */ calm = false; bobbing = true;
  /** The wheel: 1 is the usual distance, 0 is out of the eyes. */ reach = 1; /** A game wants him beside the middle of the picture: the lens goes so many metres to his right (below 0: to his left), as far as `k` says, 0 … 1. */ readonly shift = { to: 0, k: 0 }; /** Look closer. */ near = false;
  /** Shares of the picture's height that the panel of a conversation covers from below, and what is written at the top: the face stands clear between them. */ cover = 0.38; above = 0;
  /** Metres from the turning point now, and whether the subject is too close to be seen. */ dist = 3.6; hidden = false;
  /** Seconds since the visitor turned the view. */ idle = 0;
  private py = 0; private pv = 0; private foot = 0; private stood = true; private rise = new Glide(0.9); private sx = 0; private sz = 0; private qx = 0; private qz = 0; private up = new Soft(1.5); private side = new Soft(0.38); private len = 3.6; private open = 1; private pull = 0; private lift = 0; private liftV = 0; private lx = 0; private lz = 0; private top0 = 0; private top1 = 0; private tilt = 0; private clear = 0; private wood = 0; private roof = 0; private roofed = false; private n = 0; private whisk = [99, 99, 99, 99]; private wide = new Soft(0); private zoom = 1; private roll = 0; private px = 0; private pz = 0;
  private dip = 0; private dipV = 0; private phase = 0; private bob = 0; private drift = 0; private driftT = 0; private at: (() => Spot3 | null) | null = null; private tug = 0; private wy = 0; private wp = 0; /** Face to face: 0 as always, 1 close; over which shoulder; metres from him to what he looks at, and its height; how much finer the view turns now. */ private close = 0; private tall = 0; /** From behind his shoulder, or from beside it with him out of the picture: half of an arm at its edge would be neither. */ private behind = true; private near2 = new Glide(2); private hand = 1; private far = 99; private fine = 1;
  private o = new THREE.Vector3(); private d = new THREE.Vector3(); private v = new THREE.Vector3(); private e = new THREE.Euler(0, 0, 0, 'YXZ'); private f = new THREE.Vector3(0, 0, -1);
  readonly pivot = new THREE.Vector3(); /** A vehicle that is no part of the world: metres along a ray to its wall, 99 when it is not in the way. */ block: ((o: THREE.Vector3, d: THREE.Vector3, max: number) => number) | null = null; /** Leaves he would vanish behind: the lens stays under them, softly. */ crowns: Crowns | null = null;
  constructor(private camera: THREE.PerspectiveCamera, public world: WorldQuery) {}

  get first(): boolean { return this.reach < 0.2; }
  toggle(): void { this.reach = this.first ? 1 : 0; }
  /** Wheel clicks, positive goes back. */
  wheel(n: number): void { const r = this.reach + n * Math.max(0.12, this.reach * 0.15); this.reach = r < 0.4 ? (n < 0 ? 0 : 0.45) : Math.min(2.6, r); }
  /** The visitor's own hand on the view. It wins over everything else. */
  turn(x: number, y: number): void {
    if (!x && !y) return; const k = this.fine; this.yaw = wrap(this.yaw + x * k); this.pitch = clamp(this.pitch - y * k, -1.38, 1.3); this.idle = 0; if (this.at && (this.tug += Math.hypot(x, y)) > (this.close > 0 ? 0.3 : 0.16)) this.at = null;
  }
  attend(at: (() => Spot3 | null) | null): void { this.at = at; this.tug = 0; }
  get attending(): (() => Spot3 | null) | null { return this.at; }
  /** A step in the eyes: called at every footfall, the wave runs on between them. */
  footfall(left: boolean): void { const t = left ? 0 : 0.5, e = wrap((t - this.phase) * Math.PI * 2) / (Math.PI * 2); this.phase += e * 0.5; }
  land(impact: number): void { if (!this.calm && this.bobbing) this.dipV -= Math.min(2.4, Math.max(0, impact - 1.5) * 0.28); }
  /** After a cut: no easing from the old place. */
  snap(s: Subject, shot: Shot): void { this.py = this.foot = s.y; this.pv = 0; this.stood = s.grounded; this.rise.reset(s.y); this.sx = this.qx = s.vx; this.sz = this.qz = s.vz; const f = this.first; this.up.set(f ? shot.eye : shot.up); this.side.set(f ? 0 : shot.side); this.len = this.dist = f ? 0 : shot.dist * this.reach; this.open = 1; this.pull = this.lift = this.liftV = this.top0 = this.top1 = this.tilt = this.wood = this.roof = this.dip = this.dipV = this.px = this.pz = this.wy = this.wp = 0; this.whisk.fill(99); this.at = null; this.close = 0; this.near2.reset(0); this.hand = this.fine = 1; this.far = 99; }

  update(dt: number, s: Subject, shot: Shot): void {
    const w = this.world, cam = this.camera, first = this.first, calm = this.calm; this.idle += dt; this.n++;
    // ---- the height: exact while in the air when it is the eyes, about half of a jump otherwise; below the place where he left the ground it falls with him, or a wall he jumped from would hide him ----
    // Its speed does not jump when he leaves the ground or lands: the view starts a little after him and gives way a little when he comes down.
    if (s.grounded) this.foot = s.y; const climb = s.grounded ? s.rise : s.vy * (first ? 1 : 0.45 + 0.55 * smooth(0, 0.7, this.foot - s.y)), before = this.py; if (s.grounded !== this.stood) { this.stood = s.grounded; if (!calm && (this.bobbing || !s.grounded)) this.rise.carry(this.pv - climb); }
    if (first && shot.free) this.rise.reset((this.py = s.y)); else this.py = this.rise.move(s.y, climb, first ? 16 : 9, dt); // inside a cabin the eyes are fixed to it
    this.pv = (this.py - before) / dt;
    // ---- where it looks ----
    this.aim(dt, s, shot); this.tilt = damp(this.tilt, first || calm || s.speed < 0.5 ? 0 : clamp((0.5 * s.rise * Math.cos(s.course - this.yaw)) / Math.max(1.5, s.speed), -0.26, 0.16), 2.2, dt); // down the stairs the view tilts with them, and the lens stays over the steps behind
    const face = shot.face && this.at && this.far < 7 ? shot.face : null; if (face && this.close < 0.02 && !first) this.hand = this.elbow(s); // what is spoken of and stands far away is seen as always
    if (calm) this.near2.reset((this.close = face ? 1 : 0)); else this.close = this.near2.move(face ? 1 : 0, 0, face ? 2.2 : 3.4, dt);
    const fw = shot.fov * (calm ? 0 : 1), zoom = this.near ? 0.45 : 1; this.wide.to(fw, 6, dt); this.zoom = calm ? zoom : damp(this.zoom, zoom, 9, dt); const own = this.fov + this.wide.x, fov = upright((own + (Math.min(own, CLOSE) - own) * this.close) * this.zoom, cam.aspect); if (Math.abs(cam.fov - fov) > 0.01) { cam.fov = fov; cam.updateProjectionMatrix(); }
    this.fine = Math.min(1, Math.tan((fov * Math.PI) / 360) / Math.tan((upright(this.fov, cam.aspect) * Math.PI) / 360));
    this.roll = damp(this.roll, calm ? 0 : s.roll, 6, dt); this.look(dt, shot);
    const cp = Math.cos(this.e.x), sp = Math.sin(this.e.x), fx = Math.sin(-this.e.y), fz = -Math.cos(this.e.y), dir = this.f.set(fx * cp, sp, fz * cp);
    // ---- the turning point: from the neck to the shoulder, a little behind when he starts and ahead when he runs ----
    this.up.to(first ? shot.eye : face ? clamp(this.tall + 0.04 - this.py + Math.sin(this.pitch) * this.dist, 0.8, 1.72) : shot.up, face ? 6 : 12, dt); /* face to face the lens is as high as the eyes it looks into, sitting or standing: it never looks down on anybody */ this.side.to(first ? 0 : face ? shot.side * this.hand : THREE.MathUtils.lerp(shot.side * Math.min(1, this.reach * 1.6) * smooth(0.35, 1.4, cam.aspect), this.shift.to, this.shift.k), face ? 4.5 : 10, dt); this.sx = damp(this.sx, s.vx, 4.5, dt); this.sz = damp(this.sz, s.vz, 4.5, dt); this.qx = damp(this.qx, s.vx, 13, dt); this.qz = damp(this.qz, s.vz, 13, dt);
    const lead = first || calm ? 0 : shot.lead / 6.2, lag = first || calm ? 0 : 0.14, head = this.o.set(s.x, this.py + this.up.x, s.z); let ox = -fz * this.side.x + this.sx * lead - (this.qx - this.sx) * lag, oz = fx * this.side.x + this.sz * lead - (this.qz - this.sz) * lag; const l = Math.hypot(ox, oz);
    if (l > 0.02 && !shot.free) { const h = w.raycast(head, this.v.set(ox / l, 0, oz / l), l + SKIN), k = h ? Math.max(0, h.distance - SKIN) / l : 1; this.open = k < this.open ? k : damp(this.open, k, 4, dt); } else this.open = damp(this.open, 1, 4, dt);
    ox *= this.open; oz *= this.open; const p = this.pivot.set(head.x + ox, head.y, head.z + oz);
    // ---- the boom ----
    if (face) this.behind = face.near - this.far > (this.behind ? 0.4 : 0.65); const want = first ? 0 : face ? (this.behind ? clamp(face.near - this.far, 0.85, 1.5) : 0.14) : shot.dist * this.reach * (1 - 0.3 * smooth(0.1, 1.2, this.pitch)); this.len = damp(this.len, this.roofed && !first ? Math.min(want, Math.max(2.2, want * 0.62)) : want, first ? 12 : 6 - 3.4 * (face ? 1 : this.close), dt); if (first && this.len < 0.02) this.len = 0;
    if (this.len > 0.05 && !shot.free) this.boom(dt, p, dir); else { this.dist = damp(this.dist, this.len, 12, dt); if (this.dist < 0.02) this.dist = this.len; this.px = damp(this.px, 0, 12, dt); this.pz = damp(this.pz, 0, 12, dt); }
    const c = cam.position.copy(p).addScaledVector(dir, -this.dist); c.x += this.px; c.z += this.pz; if (!shot.free) this.over(dt, c);
    if (this.dist < 0.4) { const k = (1 - this.dist / 0.4) * 0.09; c.x += fx * k; c.z += fz * k; } // the eyes are in front of the neck
    this.shake(dt, s, fx, fz);
    cam.quaternion.setFromEuler(this.e); if (s.tilt) cam.quaternion.premultiply(s.tilt); cam.updateMatrixWorld(); this.hidden = !face && Math.hypot(c.x - s.x, c.z - s.z) < (this.hidden ? 0.66 : 0.6) && Math.abs(c.y - head.y) < 0.9;
  }

  /** Keeps the lens a hand's breadth over the ground, and lifts it over steps and low walls it passes. It looks where the lens will be in a moment, because a face it notices only when it is there throws it up. */
  private over(dt: number, c: THREE.Vector3): void {
    const w = this.world, g = w.groundHeight(c.x, c.z), vx = clamp((c.x - this.lx) / dt, -7, 7), vz = clamp((c.z - this.lz) / dt, -7, 7), soon = this.n & 1 ? 0.2 : 0, on = this.dist > 0.6; this.lx = c.x; this.lz = c.z; let t = 0;
    const h = on ? w.raycast(this.d.set(c.x + vx * soon, c.y + 0.6, c.z + vz * soon), DOWN, 0.6 + CLEAR) : null, y = h ? h.point.y + CLEAR - c.y : 0; if (soon) this.top1 = y; else this.top0 = y; // the two places by turns: one ray a frame
    if (on) { t = Math.max(0, this.top0, this.top1); for (let q = 0.1; q < 0.35; q += 0.1) t = Math.max(t, Math.min(g + 0.8, w.groundHeight(c.x + vx * q, c.z + vz * q)) + CLEAR - c.y); }
    const x = this.lift - t, om = x < 0 ? 13 : 6, k = Math.exp(-om * dt), e = (this.liftV + om * x) * dt; this.liftV = (this.liftV - om * e) * k; this.lift = t + (x + e) * k;
    const least = Math.max(0, g + 0.2 - c.y); if (this.lift < least) { this.lift = least; this.liftV = Math.max(0, this.liftV); } c.y += this.lift;
  }

  /** Turn to what the game points out, or in behind the subject. */
  private aim(dt: number, s: Subject, shot: Shot): void {
    this.tug = Math.max(0, this.tug - 0.08 * dt); const t = this.at?.();
    if (this.at && !t) this.at = null;
    if (t && !Number.isFinite(t.x + t.y + t.z)) return; // one bad number here would leave the picture black for the rest of the visit
    if (t) {
      this.far = Math.hypot(t.x - s.x, t.z - s.z); this.tall = t.y; const p = shot.face ? this.camera.position : this.pivot, dx = t.x - p.x, dz = t.z - p.z, l = Math.hypot(dx, dz); if (l < 0.4) return;
      // A little beside and over the middle; face to face as high as the panel below demands, and on a broad screen away from his own shoulder.
      const c = this.close, tan = Math.tan((this.camera.fov * Math.PI) / 360), up = 0.05 + (Math.atan((1 - 2 * this.above - 0.92 * Math.max(0.2, 1 - this.cover - this.above)) * tan) - 0.05) * c, aside = 0.05 + (Math.atan(0.14 * this.hand * smooth(0.9, 1.6, this.camera.aspect) * tan * this.camera.aspect) - 0.05) * c;
      const y = wrap(Math.atan2(dx, -dz) - aside - this.yaw), q = clamp(Math.atan2(t.y - p.y, l) - up, -0.8, 0.6) - this.pitch;
      if (this.calm) { this.yaw = wrap(this.yaw + y); this.pitch += q; return; }
      // a critically damped spring in closed form: the same at every frame rate
      const om = 4.6, k = Math.exp(-om * dt), ey = clamp(-y, -0.75, 0.75), ep = clamp(-q, -0.5, 0.5), a = (this.wy + om * ey) * dt, b = (this.wp + om * ep) * dt; this.yaw = wrap(this.yaw - ey + (ey + a) * k); this.pitch = clamp(this.pitch - ep + (ep + b) * k, -1.38, 1.3); this.wy = (this.wy - om * a) * k; this.wp = (this.wp - om * b) * k; return;
    }
    this.wy = this.wp = 0; this.far = 99; if (shot.follow <= 0 || s.speed < 0.6 || this.idle < 0.7) return; const d = wrap(s.course - this.yaw); if (Math.abs(d) > 2.3) return; // he comes toward the camera: let him
    const g = smooth(0.7, 2, this.idle) * smooth(0.6, 3, s.speed); this.yaw = wrap(this.yaw + d * (1 - Math.exp(-shot.follow * g * dt))); this.pitch = damp(this.pitch, shot.down + clamp(s.rise / Math.max(1, s.speed), -0.3, 0.3) * 0.5, 0.7 * g, dt);
  }

  /** Over the shoulder where there is room, the right one if it does not matter. */
  private elbow(s: Subject): number { const w = this.world, h = this.o.set(s.x, this.py + this.up.x, s.z), sx = Math.cos(this.yaw), sz = Math.sin(this.yaw), r = w.raycast(h, this.d.set(sx, 0, sz), 0.9)?.distance ?? 0.9, l = r > 0.7 ? 0 : w.raycast(h, this.d.set(-sx, 0, -sz), 0.9)?.distance ?? 0.9; return r < 0.7 && l > r + 0.15 ? -1 : 1; }

  /** Orientation of this frame with the small movements that are not the visitor's: they are added, never kept. */
  private look(dt: number, shot: Shot): void {
    const rest = !!shot.drift && !this.calm && this.idle > 4 && !this.at; this.drift = damp(this.drift, rest ? 1 : 0, rest ? 0.35 : 3, dt); if (this.drift > 0.001) this.driftT += dt; else this.driftT = 0; const t = this.driftT, k = this.drift;
    this.e.set(clamp(this.pitch + this.tilt, -1.45, 1.4) + k * 0.022 * Math.sin(t * 0.17), -(this.yaw + k * 0.13 * Math.sin(t * 0.11)), -this.roll);
  }

  private boom(dt: number, p: THREE.Vector3, dir: THREE.Vector3): void {
    const w = this.world, back = this.v.copy(dir).negate(), len = this.len; let hard = 99, soft = len, om = 7, h = w.raycast(p, back, len + 0.4, true), t0 = 0;
    if (h && h.surface === 'wood') { // a trunk passes: look round it for a moment, then come in front of it; a wall behind it still counts
      t0 = h.distance; this.wood += dt; if (this.wood > 0.3 || t0 > len - 0.35) { soft = Math.max(0.35, t0 - 0.28); om = 12; } t0 += 0.02; h = w.raycast(this.d.copy(p).addScaledVector(back, t0), back, len + 0.4 - t0, true); if (h?.surface === 'wood') h = null;
    } else this.wood = Math.max(0, this.wood - 2 * dt);
    if (h) { const up = this.upright(h.point, back), t = up ? Math.max(0.12, h.distance + t0 - 0.3) : this.stop(h.distance + t0, h.normal, back); if (h.normal.y > 0.5 && !up) { if (t < soft) { soft = t; om = 12; } } else hard = t; } // over ground and steps the lens rides up; only a wall stops it dead
    const q0 = this.block ? this.block(p, back, len + 0.4) : 99; if (q0 < 90) hard = Math.min(hard, Math.max(0.12, q0 - SKIN));
    if (this.crowns) soft = Math.min(soft, this.crowns.free(p, back, len));
    // Feelers beside the boom shorten it before a wall arrives. One per frame is enough.
    const i = this.n & 3, a = WHISKERS[i], c = Math.cos(a), s = Math.sin(a), q = w.raycast(p, this.d.set(back.x * c - back.z * s, back.y, back.x * s + back.z * c), len + 0.3), wide = Math.abs(a); this.whisk[i] = q && q.surface !== 'wood' && Math.abs(q.normal.y) < 0.7 ? Math.max(len * (wide > 0.3 ? 0.68 : 0.5), (q.distance - SKIN) * (1 + wide)) : 99;
    for (let j = 0; j < 4; j++) soft = Math.min(soft, this.whisk[j]);
    if (this.n % 3 === 0) { const r = w.raycast(this.d.set(p.x, p.y + 0.2, p.z), UP, 3.6); this.roof = damp(this.roof, r && r.surface !== 'wood' ? 1 : 0, 5, dt * 3); this.roofed = this.roof > (this.roofed ? 0.3 : 0.7); }
    const goal = Math.min(soft, hard, len); let x = this.dist - goal;
    if (x > 0) this.clear = 0; else { om = 4; if ((this.clear += dt) < 0.12) { x = 0; this.pull = Math.min(0, this.pull) * 0.8; } } // in quickly, out without haste
    if (x) { const k = Math.exp(-om * dt), b = (this.pull + om * x) * dt; this.pull = (this.pull - om * b) * k; this.dist = goal + (x + b) * k; } if (this.dist > hard) { this.dist = hard; this.pull = Math.min(0, this.pull); } if (this.dist < 0.12) { this.dist = 0.12; this.pull = 0; }
    // The lens itself keeps clear of what the boom only passes: a sphere pushed out of walls beside it.
    let tx = 0, tz = 0; if (this.dist > 0.6 && this.wood <= 0) { const m = this.d.copy(p).addScaledVector(back, this.dist); const y = m.y; m.y = y - STEP - 0.15; const x0 = m.x, z0 = m.z; if (w.resolveCapsule(m, SKIN, STEP + 0.36)) { tx = clamp(m.x - x0, -0.3, 0.3); tz = clamp(m.z - z0, -0.3, 0.3); } }
    this.px = damp(this.px, tx, 20, dt); this.pz = damp(this.pz, tz, 20, dt);
  }
  /** Whether the ground stands high over the boom a hand's breadth further on: the face of a wall or a terrace, which the lens cannot ride up. The ground's own normal is an average over a metre and does not tell. */
  private upright(q: THREE.Vector3, d: THREE.Vector3): boolean { return this.world.groundHeight(q.x + d.x * 0.25, q.z + d.z * 0.25) > q.y + d.y * 0.25 + 0.4; }
  /** Where the lens must stop before a surface, so that it keeps its distance also when the boom meets it at a flat angle. */
  private stop(t: number, n: THREE.Vector3, d: THREE.Vector3): number { return Math.max(0.12, t - clamp(SKIN / Math.max(0.05, Math.abs(n.dot(d))), SKIN, 0.8)); }

  /** Steps and landings in the eyes. Barely there: it should be missed when it is gone, not seen when it is there. */
  private shake(dt: number, s: Subject, fx: number, fz: number): void {
    const on = this.bobbing && !this.calm, amp = on && s.grounded && this.dist < 0.5 && s.speed > 0.3 ? clamp(0.2 + s.speed / 5, 0, 1.2) : 0; this.bob = damp(this.bob, amp, 6, dt); const c = this.camera.position;
    if (s.speed > 0.1) this.phase = (this.phase + (s.speed * dt) / (0.85 + 0.5 * s.speed)) % 1; // one stride of two steps: 1.8 m at a walk, 3 m at a run
    if (this.bob > 0.004) { const a = this.phase * Math.PI * 2, y = Math.sin(a * 2 - 0.6) * 0.011 * this.bob, x = Math.sin(a) * 0.009 * this.bob; c.y += y; c.x += -fz * x; c.z += fx * x; this.e.z += Math.sin(a) * 0.0022 * this.bob; this.e.x += Math.sin(a * 2 - 0.2) * 0.0016 * this.bob; }
    if (this.dip || this.dipV) { // the knees give
      const om = 13, k = Math.exp(-om * dt), b = (this.dipV + om * this.dip) * dt; this.dipV = (this.dipV - om * b) * k; this.dip = (this.dip + b) * k; if (Math.abs(this.dip) < 1e-4 && Math.abs(this.dipV) < 1e-3) this.dip = this.dipV = 0; c.y += this.dip * (this.dist < 0.5 ? 1 : 0.55);
    }
  }
}
const UP = new THREE.Vector3(0, 1, 0), DOWN = new THREE.Vector3(0, -1, 0);
