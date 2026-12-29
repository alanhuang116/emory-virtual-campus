/** How steady a hand is and how much of an aim arrives, metres on the board and seconds. */
export interface Nerves {
  /** Breath and body sway: root mean square, cycles a second. */ sway: number; swing: number; /** The tremor of the hand. */ tremor: number; shake: number;
  /** So many times as much when the dart has just come up, and the seconds until it is calm. */ rise: number; calm: number; /** Seconds until the arm tires, and how much more it is with every second after that. */ tires: number; grows: number;
  /** Seconds for which the movement at the moment of the throw still counts, and the scatter of the throw itself. */ carry: number; scatter: number;
}
/**
 * Tried out with simulated players who see late and correct badly (a mouse, a finger, a thumb stick; 300 darts each): a beginner makes 13 to 14 points a dart, somebody with ten minutes of practice 20 to 23, a sure hand 22 to 25,
 * and none of the three devices is better than another one by more than an eighth.
 */
export const NERVES: Nerves = { sway: 0.0125, swing: 0.32, tremor: 0.0018, shake: 4.4, rise: 2.3, calm: 0.6, tires: 3, grows: 0.3, carry: 0.05, scatter: 0.0083 };
const STEP = 1 / 120, TAU = Math.PI * 2;

/** Something heavy on a spring that the air pushes about: it swings in its own time, never twice the same way. 1 is what it does on the average. */
class Drift {
  x = 0; private v = 0; private w: number; private push: number;
  constructor(hz: number, private damping: number, private noise: () => number) { const w = (this.w = TAU * hz); this.push = Math.sqrt(4 * damping * w * w * w * STEP); }
  step(): void { const w = this.w; this.v += (-w * w * this.x - 2 * this.damping * w * this.v) * STEP + this.noise() * this.push; this.x += this.v * STEP; }
}

/** The point he aims at and what his hand makes of it. No screen and no body: the same hand throws in the game and in the trials with simulated players. */
export class Aim {
  /** Where he means it, from the middle of the board: x to his left, y up. */ x = 0; y = 0; /** How far beside it the dart points: the unrest of the hand. */ dx = 0; dy = 0; /** What nobody can foresee of the throw itself, metres: the circle on the board. */ spread = 0.02;
  /** Seconds he has been holding it; −1: the arm is down. */ held = -1; private acc = 0; private slow: [Drift, Drift]; private fast: [Drift, Drift]; private vx = 0; private vy = 0; /** How far it has been moved within the last few hundredths of a second. */ private lx = 0; private ly = 0;
  constructor(readonly nerves: Nerves = NERVES, private noise: () => number = gauss, /** The farthest he can mean it from the middle. */ private far = 0.36) {
    const n = nerves; this.slow = [new Drift(n.swing, 0.45, noise), new Drift(n.swing * 0.83, 0.45, noise)]; this.fast = [new Drift(n.shake, 0.12, noise), new Drift(n.shake * 1.13, 0.12, noise)]; for (let i = 0; i < 480; i++) this.tick();
  }
  /** How restless the hand is, 1 at its best. */
  get much(): number { const n = this.nerves, t = this.held; if (t < 0) return n.rise; const u = Math.min(1, t / n.calm); return 1 + (n.rise - 1) * (1 - u * u * (3 - 2 * u)) + Math.max(0, t - n.tires) * n.grows; }
  /** Moves the aim, metres on the board. */
  move(x: number, y: number): void { this.lx += x; this.ly += y; this.x += x; this.y += y; const r = Math.hypot(this.x, this.y); if (r > this.far) { this.x *= this.far / r; this.y *= this.far / r; } }
  private tick(): void { this.slow[0].step(); this.slow[1].step(); this.fast[0].step(); this.fast[1].step(); }
  update(dt: number): void {
    if (dt <= 0) return; const old = Math.exp(-dt / 0.045); this.lx *= old; this.ly *= old; if (this.held >= 0) this.held += dt; for (this.acc += dt; this.acc >= STEP; this.acc -= STEP) this.tick(); const n = this.nerves, k = this.much, x = k * (n.sway * this.slow[0].x + n.tremor * this.fast[0].x), y = k * (n.sway * 1.1 * this.slow[1].x + n.tremor * this.fast[1].x);
    this.vx += ((x - this.dx) / dt - this.vx) * Math.min(1, dt / 0.03); this.vy += ((y - this.dy) / dt - this.vy) * Math.min(1, dt / 0.03); this.dx = x; this.dy = y; this.spread = n.scatter * (0.9 + 0.7 * k);
  }
  /** He lets go: where the dart will strike. `finger`: it has slid on the glass, and slips a little as it leaves it; what it did in that last moment was not meant. */
  release(finger = false): { x: number; y: number } { const n = this.nerves, s = n.scatter * (0.7 + 0.3 * this.much); this.held = -1; if (finger) { this.x -= this.lx; this.y -= this.ly; } return { x: this.x + this.dx + this.vx * n.carry + this.noise() * s, y: this.y + this.dy + this.vy * n.carry + this.noise() * s }; }
}
let spare = NaN;
/** Chance as nature has it: mostly near 0, two times out of three within 1. */
export function gauss(): number { if (spare === spare) { const s = spare; spare = NaN; return s; } let u = 0, v = 0, r = 2; while (r >= 1 || r < 1e-9) { u = Math.random() * 2 - 1; v = Math.random() * 2 - 1; r = u * u + v * v; } const k = Math.sqrt((-2 * Math.log(r)) / r); spare = v * k; return u * k; }
