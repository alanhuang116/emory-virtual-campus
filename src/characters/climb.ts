import type { AnimSet, Gender } from './data.ts';
import type { WorldQuery } from '../core/types.ts';
import { Feet, type Ground, type Moved, type Stand } from './feet.ts';
import { Gait } from './gait.ts';
import type { Limbs } from './limbs.ts';
import type { Agent } from './npc.ts';
import { blend, Pose } from './pose.ts';
import type { Climber } from './poses.ts';

const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x), wrap = (a: number) => a - Math.PI * 2 * Math.round(a / (Math.PI * 2)), damp = (a: number, b: number, k: number, dt: number) => a + (b - a) * (1 - Math.exp(-k * dt));
/** m/s² with which people of the crowd take their speed off: on steps gently. */
export const brake = (a: Agent): number => (a.speed > 2.2 ? 6 : a.climb && a.tread > 0 ? 1.6 : 3);
/**
 * The floor at x, z for somebody whose own is at height `y`. Where two floors meet there can be a crack no wider than a hair, through which one would look down to the ground below and sink for a moment: what falls away has to do so a hand's breadth beside it too.
 * And ground that lies higher than their chest is a bank behind a wall that they have come too near to: they are not lifted onto it.
 */
export function floorAt(w: WorldQuery, x: number, z: number, y: number): number {
  let h = w.floorHeight(x, z, y + 0.8); if (h > y - 0.12) return h > y + 1.4 ? y : h; for (let i = 0; i < 4; i++) { const q = w.floorHeight(x + (i < 2 ? 0.05 - 0.1 * i : 0), z + (i < 2 ? 0 : 0.25 - 0.1 * i), y + 0.12); if (q > h) h = q; } return h;
}
/** Seconds in which their stride takes over from that of the crowd, and gives back. */
const IN = 0.18, OUT = 0.3, UPRIGHT = [0, 0, 0, 1];

/** The speed left on steps of this depth to somebody who would go at `want` on the flat: whoever walks takes one after the other, whoever runs two at once. */
export const onSteps = (want: number, deep: number, grade: number): number => (want > 1.9 ? clamp(5.3 * deep, 1.25, want) : clamp((1.45 + 0.36 * want) * Math.max(deep, 0.27) * (grade < 0 ? 1.1 : 1), 0.4, want));

/**
 * Somebody of the crowd on stairs, near enough for their feet to be seen.  The movements of the crowd were made for even ground, and there they are as good as any; on steps this takes over:
 * the stride and the feet are those of the visitor's own figure, so each shoe stands on a step.
 */
export class Climb implements Climber {
  a!: Agent; readonly gait: Gait; readonly feet = new Feet(); /** There are steps under them or in front of them. */ near = true; /** It is time to give back. */ over = false; /** How much of the stride is this one, 0 … 1. */ w = 0; /** How far the back bends forward, radians. */ bend = 0;
  private g = new Pose(); private stand: Stand = { x: 0, y: 0, z: 0, yaw: 0, scale: 1 }; private moved: Moved = { yaw: 0, x: 0, z: 0 }; private hill = 0; private yaw = 0; private turn = 0; private dt = 0; /** Seconds since the ground fell away under them. */ private off = 0;
  constructor(anim: AnimSet, readonly gender: Gender, private ground: Ground, private world: WorldQuery) { this.gait = new Gait(anim, gender); }
  begin(a: Agent): void {
    this.a = a; a.climb = this; this.near = true; this.over = false; this.w = this.hill = this.bend = this.turn = this.dt = this.off = 0; this.yaw = a.yaw; const s = this.stand; s.x = a.x; s.y = a.y; s.z = a.z; s.yaw = a.yaw; const moves = a.b.kind === 'move' && a.speed > 0.12; this.gait.join(a.bt, a.b.speed > 2, moves); this.feet.reset();
  }
  /** The body has gone on for `dt`. */
  advance(dt: number): void {
    const { a, gait, feet } = this, v = Math.abs(a.speed), k = a.scale; if (dt <= 0) return; if (!this.over && !this.near && !feet.climbing) this.over = true; this.w = clamp(this.w + (this.over ? -dt / OUT : dt / IN), 0, 1); this.turn = wrap(a.yaw - this.yaw) / dt; this.yaw = a.yaw;
    const h = floorAt(this.world, a.x, a.z, a.floor); this.off = h > a.y - 0.9 ? 0 : this.off + dt; if (this.off < 0.001 || this.off > 0.4) a.floor = h; a.y = damp(a.y, a.floor, 14, dt);   // where they really are: somebody may have pushed them aside
    this.hill = damp(this.hill, v > 0.1 ? clamp(a.grade, -0.7, 0.7) : 0, 5, dt); this.bend = this.hill * (this.hill > 0 ? 0.26 : 0.1) * this.w;
    gait.advance(dt, v / k, v > 0 ? Math.abs(a.wish) : 0, this.stop / k, (1 - 0.3 * Math.abs(this.hill)) * (1 - clamp((feet.lag - 0.05) * 1.7, 0, 0.3)), a.speed < 0, feet.behind, Math.abs(this.turn), feet.span, a.ease); this.dt += dt;
  }
  /** Metres until they stand, if they stop from now on. */
  private get stop(): number { const v = this.a.speed; return (v * v) / (2 * brake(this.a)); }
  /** Metres they will go in the next t seconds. */
  private later = (t: number): number => { const v = Math.abs(this.a.speed), w = Math.abs(this.a.wish), q = w < v ? -brake(this.a) : 1.7, s = Math.min(t, (w - v) / q); return v * s + (q * s * s) / 2 + w * (t - s); };
  /** The ground within reach of a leg. What lies much higher or lower than stairs could belongs to a wall or a pit beside the way: there it counts as even. */
  private under: Ground = (x, z, y, step) => { const s = this.stand, h = this.ground(x, z, y, step); if (Math.abs(h - s.y) < 0.32 + 0.95 * Math.hypot(x - s.x, z - s.z)) return h; if (step) step.y = NaN; return s.y; };
  stride(p: Pose): void { const w = this.w * this.gait.w; if (w > 0.002) blend(p, this.gait.pose(this.g, this.dt), w); }
  step(p: Pose, l: Limbs): void {
    const { a, stand: s, moved: m, dt } = this, k = a.scale, dx = s.x - a.x, dz = s.z - a.z, c = Math.cos(a.yaw), n = Math.sin(a.yaw); m.x = (dx * c - dz * n) / k; m.z = (dx * n + dz * c) / k; m.yaw = wrap(s.yaw - a.yaw); s.x = a.x; s.y = a.y; s.z = a.z; s.yaw = a.yaw; s.scale = k; if (dx * dx + dz * dz > 4) this.feet.reset(); this.dt = 0;
    this.feet.apply(p, l, s, this.under, !this.over, this.gait, m, dt > 0 ? -m.yaw / dt : 0, Math.abs(a.speed), this.stop, UPRIGHT, dt, this.later);
  }
}

/** Those of the crowd whose feet stand on steps at the moment: only a few, and only near the visitor, for each costs as much as twenty others. */
export class Climbs {
  /** So many at once, and as far away as this, metres. */ most = 2; reach = 14; readonly busy: Climb[] = []; private spare: Climb[] = [];
  constructor(private anim: AnimSet, private ground: Ground, private world: WorldQuery) {}
  /** They are on steps, or almost. */
  begin(a: Agent): void {
    if (a.far > this.reach || a.unseen > 0.5 || a.gone || a.chair || a.part?.exact) return;
    if (this.busy.length >= this.most) { let w: Climb | null = null; for (const c of this.busy) if (!w || c.a.far > w.a.far) w = c; if (w && w.a.far > a.far + 3) w.over = true; return; }   // whoever is much further away gives up their place
    const i = this.spare.findIndex((c) => c.gender === a.gender), c = i >= 0 ? this.spare.splice(i, 1)[0] : new Climb(this.anim, a.gender, this.ground, this.world); this.busy.push(c); c.begin(a);
  }
  /** They become somebody else, sit down or are gone. */
  end(a: Agent): void { const c = a.climb; if (!c) return; a.climb = null; a.ahead = 0; this.busy.splice(this.busy.indexOf(c), 1); this.spare.push(c); }
  /** Once in every frame. */
  tidy(): void { for (let i = this.busy.length - 1; i >= 0; i--) { const c = this.busy[i], a = c.a; if ((a.mode !== 'walk' && a.mode !== 'stand') || a.gone) c.over = true; if ((c.over && c.w <= 0) || a.unseen > 1 || a.far > this.reach * 1.5) this.end(a); } }
}
