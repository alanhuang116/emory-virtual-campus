/** A number that goes to where it is sent as a hand goes: it starts and ends at rest, and when it is sent back on its way it turns round without a jerk. */
export class Ease {
  v = 0; private a = 0; private va = 0; to = 0; private t = 0; private T = 1; constructor(public x = 0) { this.a = this.to = x; }
  /** In so many seconds. The same goal again changes nothing. */
  go(to: number, T: number): void { if (to === this.to) return; this.a = this.x; this.va = this.v; this.to = to; this.t = 0; this.T = T; }
  set(x: number): void { this.x = this.a = this.to = x; this.v = this.va = 0; this.t = this.T = 1; }
  get rests(): boolean { return this.t >= this.T || this.x === this.to; }
  /** The way with the least jerk that begins with the speed it has. */
  step(dt: number): number { if (this.t >= this.T) { this.x = this.to; this.v = 0; return this.x; } const { T, a } = this, was = this.x; this.t = Math.min(T, this.t + dt); const s = this.t / T, d = this.to - a, w = this.va * T, s3 = s * s * s; this.x = a + w * s + s3 * (10 * d - 6 * w + s * (8 * w - 15 * d + s * (6 * d - 3 * w))); this.v = dt > 0 ? (this.x - was) / dt : 0; return this.x; }
}
