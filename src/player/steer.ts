import { clamp, smooth, wrap } from './motor.ts';

/** How quickly he takes up another direction, 1/s: as a rule, and at the least, when it goes to and fro. */
const KEEN = 15, CALM = 4.2;
/** Radians the direction has to come back before that counts as to and fro; seconds without a key after which he has forgotten where he was going. */
const BACK = 0.21, FORGETS = 0.3;

/**
 * Between the keys and the legs. A key changes at once from left to right, and a hand can shake the mouse ten times faster than anybody can turn round: a person makes one movement of it.
 * The direction asked for is an arrow, and the arrow he goes by follows it like a spring that does not swing. One change of direction goes through almost at once. The other way round the arrow
 * passes through nothing, so he comes to a stand first, turns, and goes. And the more often it goes to and fro, the calmer he gets: he goes where it points on the whole, straight on or nowhere.
 */
export class Steer {
  /** Where he goes, radians, and how sure he is of it: the share of his speed. */ dir = 0; sure = 1;
  private x = 0; private z = 0; private vx = 0; private vz = 0; private om = KEEN; private still = 9; /** The last direction asked for, counted on over full turns; how far it had gone when it turned back, and to which side. */ private last = 0; private at = 0; private far = 0; private sense = 0; private since = 9;

  /** What counts at once: a path he is led along, or his own eyes, which look where he goes. */
  follow(dir: number): void { this.dir = dir; this.sure = 1; this.x = Math.sin(dir); this.z = -Math.cos(dir); this.vx = this.vz = this.still = this.sense = 0; this.last = dir; this.om = KEEN; this.since = 9; }
  /** He has been put somewhere else. */
  forget(): void { this.still = 9; }
  /** No key: he stops. For a moment he still knows where he was going. */
  rest(dt: number): void { this.still += dt; this.since += dt; }
  /** The direction the visitor asks for now. */
  take(dir: number, dt: number): void {
    if (this.still > FORGETS) { this.follow(dir); this.at = this.far = 0; return; } this.still = 0; this.since += dt;
    const a = wrap(dir - this.last); this.last = dir; this.at += a; const { at, sense } = this;
    if (Math.abs(a) > 1.75 || (sense !== 0 && (this.far - at) * sense > BACK)) { this.om = Math.max(CALM, this.om * (0.62 + 0.38 * smooth(0.28, 0.8, this.since))); this.since = 0; this.sense = a < 0 ? -1 : 1; this.far = at; }
    else if (sense === 0) { if (Math.abs(at - this.far) > BACK) { this.sense = at > this.far ? 1 : -1; this.far = at; } } else if ((at - this.far) * sense > 0) this.far = at;
    if (this.since > 0.3) this.om += (KEEN - this.om) * (1 - Math.exp(-dt / 0.3));
    const om = this.om, k = Math.exp(-om * dt), X = Math.sin(dir), Z = -Math.cos(dir), ax = this.x - X, az = this.z - Z, bx = (this.vx + om * ax) * dt, bz = (this.vz + om * az) * dt; this.vx = (this.vx - om * bx) * k; this.vz = (this.vz - om * bz) * k; this.x = X + (ax + bx) * k; this.z = Z + (az + bz) * k;
    const l = Math.hypot(this.x, this.z); this.sure = smooth(0.3, 0.8, clamp(l, 0, 1)); if (l > 0.05) this.dir = Math.atan2(this.x, -this.z);
  }
}
