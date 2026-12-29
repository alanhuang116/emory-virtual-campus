/** Writes where everything should be now. */
export type Lead = (out: Float64Array) => void;

/**
 * Numbers that follow somebody and may be given another leader in the middle of a movement. What they had of place and speed under the old one fades out of the new one, so nothing ever jumps, and nothing stops
 * only to begin again. With a leader that stands still this is how a hand reaches for a thing: slowly at both ends and fastest half way.
 */
export class Flow {
  readonly v: Float64Array; /** Per second. */ readonly speed: Float64Array; /** Where the leader is. */ readonly goal: Float64Array; private rest: Float64Array; private run: Float64Array; private from: Float64Array; private t = 1; private span = 1; private fresh = false;
  constructor(readonly n: number, private lead: Lead) { this.v = new Float64Array(n); this.speed = new Float64Array(n); this.goal = new Float64Array(n); this.rest = new Float64Array(n); this.run = new Float64Array(n); this.from = new Float64Array(n); this.snap(lead); }
  /** At once, as if it had always been so. */
  snap(lead: Lead): void { this.lead = lead; lead(this.goal); this.v.set(this.goal); this.speed.fill(0); this.rest.fill(0); this.run.fill(0); this.t = this.span = 1; this.fresh = false; }
  /** From now on this one leads; after so many seconds nothing is left of the one before. */
  follow(lead: Lead, seconds: number): void { const { v, goal, rest, from } = this; this.lead = lead; lead(goal); for (let i = 0; i < this.n; i++) { rest[i] = v[i] - goal[i]; from[i] = goal[i]; } this.run.set(this.speed); this.t = 0; this.span = Math.max(0.02, seconds); this.fresh = true; }
  /** How much of the change is still to come, 1 … 0. */ get left(): number { return Math.max(0, 1 - this.t / this.span); }
  step(dt: number): Float64Array {
    const { v, speed, goal, rest, run, from, n } = this; if (dt <= 0) return v; this.lead(goal); if (this.fresh) { this.fresh = false; for (let i = 0; i < n; i++) run[i] -= (goal[i] - from[i]) / dt; /* only what the new leader does not do himself */ }
    this.t += dt; const u = Math.min(1, this.t / this.span), q = u * u, a = 1 - q * u * (10 - 15 * u + 6 * q), b = this.span * u * (1 - q * (6 - 8 * u + 3 * q)); for (let i = 0; i < n; i++) { const x = goal[i] + rest[i] * a + run[i] * b; speed[i] = (x - v[i]) / dt; v[i] = x; } return v;
  }
}
/** 0 before a, 1 after b, without a corner and without a jolt. */
export const ease = (a: number, b: number, x: number): number => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * t * (10 - 15 * t + 6 * t * t); };
/** Up from 0 at a, down to 0 at b, 1 half way. */
export const hump = (a: number, b: number, x: number): number => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return 16 * t * t * (1 - t) * (1 - t); };
