import * as THREE from 'three';
import type { Attitude } from './cycle.ts';
import { clamp, smooth, wrap } from './motor.ts';

/** A shoe beside the bicycle, in its frame (left +x, ahead +z, metres): the ball of the foot, where the toes point (left positive), how far the heel is up, radians. */
export interface Shoe {
  /** 0: on its pedal, 1: here. */ on: number; x: number; y: number; z: number; yaw: number; tip: number; /** 0 on the ground … 1 in the middle of a step. */ air: number;
  /** It has just come down (1) or left the ground (−1), and where that is in the world; `wyaw`: 0 = +Z, left positive. */ news: number; wx: number; wy: number; wz: number; wyaw: number;
}
/** Where the balls of his feet stand beside the frame, clear of the pedals, and how far his toes point outward. */
const ASIDE = 0.31, AHEAD = 0.02, OUT = 0.15;
/** Seconds from the pedal to the ground, and back. */
const DOWN = 0.32, UP = 0.32;

class Step implements Shoe {
  on = 0; x = 0; y = 0; z = 0; yaw = 0; tip = 0.05; air = 0; news = 0; wx = 0; wy = 0; wz = 0; wyaw = 0; /** It is wanted on the ground; so far from its new place it was when that changed on the way up, and how far down. */ down = false; ex = 0; ez = 0; ea = 0; e0 = 0;
  /** How much of a step is done, 1: it stands; seconds it takes, and since it has come down. */ t = 1; dur = 0.3; since = 9; /** Where it was lifted. */ lx = 0; ly = 0; lz = 0; la = 0; /** How the ground goes by under its place, metres per second in the bicycle's frame; how far from that place it stands, and how far behind it. */ ux = 0; uz = 0; off = 0; late = 0; /** The bicycle comes round towards it, the pedal first: this one steps before the other. */ flees = false;
}

/**
 * The feet of somebody who stands over a bicycle and walks it: forward, back, round. Each stays where it was put down while the bicycle moves on between them, and steps after it as soon as the other one stands.
 * When it has come to rest the right one goes back to its pedal; when he rides off, both do.
 */
export class Astride {
  readonly shoes: [Shoe, Shoe]; private f: [Step, Step] = [new Step(), new Step()]; private fresh = true; private x = 0; private z = 0; private yaw = 0; private vx = 0; private vz = 0; private w = 0; private idle = 9; private inv = new THREE.Matrix4(); private p = new THREE.Vector3(); private to = { x: 0, z: 0, a: 0 };
  constructor() { this.shoes = this.f; }
  /** He has got on. */
  begin(): void { this.fresh = true; }

  /** Where a foot will be wanted in `left` seconds, in the world: ahead of its place by half of what goes by while it stands there; but never nearer to the frame, there is the pedal. */
  private aim(f: Step, i: number, a: Attitude, lead: number, left: number): void {
    const sg = i ? -1 : 1, by = clamp(f.ux * lead, -0.08, 0.08), X = sg * (ASIDE + Math.abs(by)) + by + f.ux * left, Z = AHEAD + clamp(f.uz * lead, -0.24, 0.24) + f.uz * left, s = Math.sin(a.yaw), c = Math.cos(a.yaw), o = this.to;
    o.x = a.x - c * X + s * Z; o.z = a.z - s * X - c * Z; o.a = Math.PI - a.yaw + sg * OUT + clamp(this.w * (lead + left), -0.5, 0.5);
  }
  /** `a`: the bicycle as it is drawn, `m` its place in the world; `how`: 0 he rides, 1 he stands, 2 he walks it; `floor`: the height of what carries him, looked for from a little above y. */
  update(dt: number, a: Attitude, m: THREE.Matrix4, how: 0 | 1 | 2, floor: (x: number, z: number, y: number) => number): void {
    const F = this.f, s = Math.sin(a.yaw), c = Math.cos(a.yaw), dx = a.x - this.x, dz = a.z - this.z, turned = -wrap(a.yaw - this.yaw), o = this.to; this.x = a.x; this.z = a.z; this.yaw = a.yaw; for (const f of F) f.news = 0;
    if (this.fresh || Math.hypot(dx, dz) > 1.5) { this.fresh = false; this.vx = this.vz = this.w = 0; this.idle = 9; for (let i = 0; i < 2; i++) { const f = F[i]; f.ux = f.uz = 0; f.on = how && !i ? 1 : 0; f.down = f.on > 0; f.ex = f.ez = f.ea = f.e0 = 0; f.t = 1; f.since = 9; this.aim(f, i, a, 0, 0); f.wx = o.x; f.wz = o.z; f.wyaw = o.a; f.wy = floor(o.x, o.z, a.y); f.news = f.on; } }
    else if (dt > 0) { const k = (1 - Math.exp(-dt / 0.06)) / dt, q = Math.exp(-dt / 0.06); this.vx = this.vx * q + (-c * dx - s * dz) * k; this.vz = this.vz * q + (s * dx - c * dz) * k; this.w = this.w * q + turned * k; }
    if (!how && F[0].on + F[1].on === 0) return;

    let go = 0; for (let i = 0; i < 2; i++) { const f = F[i]; f.ux = this.vx + this.w * AHEAD; f.uz = this.vz - this.w * (i ? -ASIDE : ASIDE); go = Math.max(go, Math.hypot(f.ux, f.uz)); const X = f.wx - a.x, Z = f.wz - a.z, ox = -c * X - s * Z - (i ? -ASIDE : ASIDE), oz = s * X - c * Z - AHEAD, u = Math.hypot(f.ux, f.uz); f.off = Math.hypot(ox, oz); f.flees = (i ? -f.ux : f.ux) > 0.04 && ASIDE + (i ? -ox : ox) < 0.35; f.late = u > 0.05 ? -(ox * f.ux + oz * f.uz) / u : 0; }
    const moves = go > 0.07, walks = how === 2 || (how === 1 && moves), sw = 0.36 - 0.09 * smooth(0.3, 1.2, go), gap = 0.03 + 0.2 * (1 - smooth(0.1, 0.6, go)), lead = sw / 2 + gap; this.idle = walks && moves ? 0 : this.idle + dt; this.inv.copy(m).invert();
    for (let i = 0; i < 2; i++) {
      const f = F[i], b = F[1 - i], want = how === 0 ? false : how === 2 || i === 0 ? true : f.down && (walks || this.idle < 0.55 || F[0].t < 1 || F[0].on < 1 || F[0].off > 0.06), back = want && !f.down && f.on > 0; f.down = want; f.since += dt; let up = 0; f.air = 0; f.tip = 0.05;
      if (want && f.on < 1) { // from the pedal to the ground
        this.aim(f, i, a, lead, (1 - f.on) * DOWN); if (back || f.on === 0) { f.e0 = f.on; f.ex = back ? f.wx - o.x : 0; f.ez = back ? f.wz - o.z : 0; f.ea = back ? wrap(f.wyaw - o.a) : 0; }
        const e = (1 - f.on) / (1 - f.e0); f.wx = o.x + f.ex * e; f.wz = o.z + f.ez * e; f.wyaw = o.a + f.ea * e; f.wy = floor(f.wx, f.wz, a.y); f.t = 1; f.on = Math.min(1, f.on + dt / DOWN); if (f.on === 1) { f.since = 0; f.news = 1; }
      } else if (!want && f.on > 0) { if (f.on === 1) f.news = -1; f.on = Math.max(0, f.on - dt / UP); f.t = 1; }
      else if (want) {
        const other = b.on === 1 && b.t >= 1; if (f.t >= 1 && other) {
          const late = moves ? !b.flees && f.late > b.late && f.late > 0.2 * go * lead && Math.min(b.since, f.since) > gap * (1 - 0.8 * smooth(0.04, 0.16, f.late)) : f.off > 0.055 && b.since > 0.12 && this.idle > 0.06; if (late || ((f.off > 0.36 || f.flees) && b.since > 0.02)) { f.t = 0; f.dur = moves ? sw : 0.32; f.lx = f.wx; f.ly = f.wy; f.lz = f.wz; f.la = f.wyaw; f.news = -1; }
        }
        if (f.t < 1) { // it goes to where it will be wanted, and that place comes to meet it
          f.t = Math.min(1, f.t + dt / f.dur); this.aim(f, i, a, moves ? lead : 0, (1 - f.t) * f.dur); const e = smooth(0, 1, f.t), y = floor(o.x, o.z, a.y); f.wx = f.lx + (o.x - f.lx) * e; f.wz = f.lz + (o.z - f.lz) * e; f.wyaw = f.la + wrap(o.a - f.la) * e; f.wy = f.ly + (y - f.ly) * smooth(y > f.ly ? 0 : 0.5, y > f.ly ? 0.5 : 1, f.t);
          f.air = Math.sin(Math.PI * f.t); up = 0.055 * f.air; f.tip = 0.5 * Math.sin(Math.PI * Math.min(1, f.t * 1.3)) * (1 - f.t) - 0.12 * f.air * f.t + 0.05 * (1 - f.air); if (f.t === 1) { f.wy = y; f.since = 0; f.news = 1; }
        }
      }
      if (f.on < 1) up = 0.04 * Math.sin(Math.PI * f.on);
      const q = this.p.set(f.wx, f.wy + up, f.wz).applyMatrix4(this.inv); f.x = q.x; f.y = q.y; f.z = q.z; f.yaw = wrap(f.wyaw - Math.PI + a.yaw);
    }
  }
}
