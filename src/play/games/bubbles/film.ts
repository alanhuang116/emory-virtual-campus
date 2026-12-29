import * as THREE from 'three';
import type { EnvironmentState } from '../../../core/types.ts';
import type { Drift } from './drift.ts';
import { clamp, soft } from './moving.ts';
import { WAND } from './things.ts';

/**
 * The film in the ring, and what a breath makes of it. A film that is blown upon bulges; past half a ball it takes hardly any pressure any more and grows as long as there is breath. When the breath ends, a turn of the wrist closes its neck, and it is a bubble.
 * Blown hard, the film becomes a tube that falls apart into a string of small ones. A large bubble is a thin one: its colours turn pale, it trembles more and more, and whoever wants too much has nothing left but a few drops.
 */
const A = WAND.film, D = new THREE.Vector3(), U = new THREE.Vector3(), X = new THREE.Vector3(), Y = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
/** Breaths that one dip is good for, seconds that one breath lasts, seconds until the neck of a large one is closed. */
const BLOWS = 3, BREATH = 5.2, CLOSES = 0.13;

export type Stage = 'rests' | 'string' | 'big' | 'closes';
export class Film {
  /** There is a film in the ring; breaths left before the ring has to be dipped again. */ on = false; left = 0; stage: Stage = 'rests';
  /** How near a large one is to bursting, 0 … 1; its radius, m. */ strain = 0; radius = 0;
  private bulge = 0; private pushes = 0; private V = 0; private t = 0; private u = 0; private many = 0; private T = 0.09; private r = 0.012; private quick = 1; private tilt = 0; private round = 0; private age = 0; private seed = 1; private colour = 0.5; private limit = 1; private e2 = 0; private p2 = 0; private sx = 0; private vx = 0; private sy = 0; private vy = 0; private turn = 0; private stir = 0.5; private thick = 0.5; private torn = 2;
  private was = new THREE.Vector3(); private speed = new THREE.Vector3(); private fresh = true; /** Its own way to go on after the ring, as the wind has it. */ private way = new THREE.Vector3();
  /** One more has left the ring. */ freed: (r: number, string: boolean) => void = () => undefined; /** He wanted too much: this large it was. */ broke: (r: number) => void = () => undefined;
  constructor(private drift: Drift) {}

  /** The ring comes out of the liquid. */
  dip(): void { this.on = true; this.left = BLOWS; this.stage = 'rests'; this.age = 0; this.anew(); this.fresh = true; }
  /** No film, whatever was in the ring. */
  drop(): void { this.on = false; this.left = 0; this.stage = 'rests'; this.V = this.radius = this.strain = 0; this.drift.held.on = false; }
  private anew(): void { this.seed = Math.random() * 60; this.colour = 0.42 + 0.3 * Math.random(); this.stir = 0.42; this.thick = 0.3; this.V = this.radius = this.strain = 0; this.e2 = this.p2 = this.sx = this.sy = this.vx = this.vy = 0; }
  get busy(): boolean { return this.stage !== 'rests'; }

  /** Whatever he was doing with it ends; a large one that is on its way comes off, if it can. */ stop(): void { if (this.stage === 'string') { this.stage = 'rests'; this.anew(); } else if (this.stage === 'big') this.ends(); }
  /** A short breath: so many small ones, one after the other. */
  string(n: number): void { if (!this.on) return; this.stage = 'string'; this.many = n; this.t = 0; this.next(); }
  private next(): void { /* most of them about as wide as the ring, a few half that */ this.r = 0.0085 + 0.0165 * (0.4 * Math.random() + 0.6 * Math.sqrt(Math.random())); this.T = 0.052 + 1.9 * this.r + 0.02 * Math.random(); this.quick = 0.55 + 0.75 * Math.random(); this.tilt = 0.02 + 0.13 * Math.random(); this.round = 6.283 * Math.random(); this.u = 0; const s = this.stir; this.anew(); this.stir = Math.max(0.3, s); }
  /** A long one: it grows until `ends` is called. */
  grow(): void { if (!this.on) return; this.stage = 'big'; this.t = 0; this.V = 0; this.limit = 0.65 + 0.75 * Math.random(); this.torn = 1.5 + Math.random(); this.e2 = this.p2 = 0; }
  /** The breath ends. Seconds until the bubble is off; 0: there is none. */
  ends(): number { if (this.stage !== 'big') return 0; if (this.V < 5e-6) { this.stage = 'rests'; this.V = 0; return 0; } this.stage = 'closes'; this.u = 0; return CLOSES; }

  /** `push`: 0 … 1, how hard he blows; `d`: the way the ring looks; `calm`: how little he moves, 0 … 1. */
  update(dt: number, env: EnvironmentState, ring: THREE.Vector3, d: THREE.Vector3, push: number): void {
    const H = this.drift.held; if (this.fresh) { this.was.copy(ring); this.speed.set(0, 0, 0); this.fresh = false; } U.subVectors(ring, this.was).divideScalar(Math.max(dt, 1e-3)); this.speed.lerp(U, 1 - Math.exp(-18 * dt)); this.was.copy(ring); if (!this.on) { H.on = false; return; } H.on = true; this.age += dt; this.turn += 0.15 * dt;
    // the air against the film: the wind, and his own way through it
    const f = 0.31, wx = env.wind.x * f - this.speed.x, wy = -this.speed.y, wz = env.wind.z * f - this.speed.z, w = Math.hypot(wx, wy, wz), along = wx * d.x + wy * d.y + wz * d.z; D.copy(d); this.stir += (0.2 - this.stir) * (1 - Math.exp(-dt / 5)); this.thick += (0.45 + 0.03 * Math.min(20, this.age) - this.thick) * (1 - Math.exp(-dt / 1.2)); H.film = this.colour * (1 - 0.018 * Math.min(25, this.age)); H.thin = this.thick; H.stir = this.stir; H.seed = this.seed; H.turn = this.turn;
    switch (this.stage) {
      case 'rests': {
        const to = clamp(0.00075 * along * Math.abs(along), -0.011, 0.011), k = 9e3, c = 95; let n = Math.ceil(dt / 0.004); const h = dt / n; for (; n > 0; n--) { this.pushes += ((to - this.bulge) * k - this.pushes * c) * h; this.bulge += this.pushes * h; } let b = this.bulge; if (Math.abs(b) < 2.5e-4) b = b < 0 ? -2.5e-4 : 2.5e-4; if (b < 0) D.negate(); this.cap(H, ring, Math.abs(b), A, 0, 0, 0); this.radius = 0; if (this.age > 26 || (env.rain > 0.05 && Math.random() < dt * env.rain * 0.7)) this.drop(); break;
      }
      case 'string': {
        this.t += dt; this.u += dt / this.T; X.crossVectors(UP, d).normalize(); Y.crossVectors(d, X); D.addScaledVector(X, this.tilt * Math.cos(this.round)).addScaledVector(Y, this.tilt * Math.sin(this.round)).normalize();
        if (this.u >= 1) { this.off(0.42 + this.quick * 0.75, 0.28, -0.24, true); this.many--; if (this.many <= 0) { this.done(); this.cap(H, ring, 2.5e-4, A, 0, 0, 0); break; } this.next(); this.u = 1e-3; }
        const V = 4.18879 * this.r ** 3 * soft(0, 0.72, this.u), c = soft(0.45, 1, this.u); this.volume(H, ring, V, A * Math.sqrt(1 - 0.97 * c), 0.012 * c, 0.1 + 0.18 * c, -0.2 * c); break;
      }
      case 'big': {
        this.t += dt; const q = (600 + 130 * this.t) * 1e-6 * (0.4 + 0.8 * push) * soft(0, 0.4, this.t); this.V += q * dt; const r = (this.radius = Math.cbrt(this.V / 4.18879)); // strain: the larger, the sooner; wind and his own steps shake it
        const damp = clamp(0.6 * env.wetness + 0.5 * Math.min(1, env.fog * 40), 0, 1), over = Math.max(0, (r - 0.062) / 0.025); this.strain += (1.5 * Math.pow(over, 2.4) * (0.75 + 0.35 * push) * (1 + 0.45 * w) * (1 - 0.3 * damp) * dt) / this.limit; this.shake(dt, r, w, push); const pull = (0.5 * 1.2 * 0.47 * 3.1416 * r * r * w * w) / 0.005;
        H.film = this.colour * (1.05 - 0.5 * clamp(r / 0.095, 0, 1)) * (1 - 0.55 * clamp(this.strain, 0, 1)); H.thin = this.thick + 1.1 * clamp(this.strain, 0, 1) ** 2; this.bends(D, d, wx, wy, wz, w, pull); this.volume(H, ring, this.V, A, 0, this.e2 + 0.05 * push, 0);
        if (this.strain >= 1 || (pull > this.torn && along < -0.3)) { this.burst(H, r); break; } if (pull > this.torn || this.t > BREATH) this.ends(); break;
      }
      case 'closes': {
        this.t += dt; this.u += dt / CLOSES; this.shake(dt, this.radius, w, 0); this.bends(D, d, wx, wy, wz, w, (0.8 * this.radius ** 2 * w * w) / 0.005); if (this.u >= 1) { this.off(0.3 + 0.1 * Math.random(), 0.1 + this.e2, -0.16, false); this.done(); this.cap(H, ring, 2.5e-4, A, 0, 0, 0); break; }
        const c = soft(0, 1, this.u); this.volume(H, ring, this.V, A * Math.sqrt(1 - 0.985 * c), 0.016 * c, this.e2 + 0.1 * c, -0.16 * c); break;
      }
    }
  }
  /** It leaves: `v` m/s beyond what the hand gives it. */
  private off(v: number, drawn: number, pointed: number, small: boolean): void {
    const r = small ? this.r : this.radius, H = this.drift.held, s = this.speed; this.drift.add(this.env!, H.x, H.y, H.z, D.x * v + s.x * 0.4, D.y * v + s.y * 0.4, D.z * v + s.z * 0.4, r, drawn, D.x, D.y, D.z, pointed, H.film, small ? 0.4 : 0.34, this.seed, this.turn); this.freed(r, small);
  }
  env: EnvironmentState | null = null;
  /** One breath less on the wand. */
  private done(): void { this.stage = 'rests'; this.anew(); this.age = 0; this.bulge = this.pushes = 0; if (--this.left <= 0) { this.on = false; this.drift.held.on = false; } }
  private burst(H: Drift['held'], r: number): void { const i = this.drift.add(this.env!, H.x, H.y, H.z, 0, 0, 0, r, H.e2, D.x, D.y, D.z, 0, H.film, 0.3, this.seed, this.turn); if (i >= 0) this.drift.pop(i, 0.3 * (Math.random() - 0.5), 1, 0.3 * (Math.random() - 0.5), 'greed'); this.drop(); this.broke(r); }
  /** The trembling of a large one: it goes long and flat, and to and fro on its neck. */
  private shake(dt: number, r: number, w: number, push: number): void {
    const om = 0.47 / Math.pow(Math.max(r, 0.012), 1.5), a = Math.min(1, r / 0.06), n = (0.25 * push + 0.35 * w + 2.4 * clamp(this.strain, 0, 1) ** 1.5) * a * Math.sqrt(dt), g = Math.exp(-dt * om * 0.09), c = Math.cos(om * dt), s = Math.sin(om * dt), k = Math.min(om, 60) * 0.55, h = Math.min(dt, 0.02);
    const e = this.e2 * c + this.p2 * s; this.p2 = (this.p2 * c - this.e2 * s) * g + 0.26 * n * (Math.random() + Math.random() - 1); this.e2 = clamp(e * g, -0.16, 0.16); this.vx += (-k * k * this.sx - 2.2 * this.vx) * h + 1.1 * n * (Math.random() + Math.random() - 1); this.vy += (-k * k * this.sy - 2.2 * this.vy) * h + 1.1 * n * (Math.random() + Math.random() - 1); this.sx = clamp(this.sx + this.vx * h, -0.16, 0.16); this.sy = clamp(this.sy + this.vy * h, -0.16, 0.16);
  }
  /** Which way it hangs on the ring: the wind bends it aside, and it sways. */
  private bends(out: THREE.Vector3, d: THREE.Vector3, wx: number, wy: number, wz: number, w: number, pull: number): void { X.crossVectors(UP, d).normalize(); Y.crossVectors(d, X); out.copy(d).addScaledVector(X, this.sx).addScaledVector(Y, this.sy - 0.03 * clamp(this.radius / 0.08, 0, 1)); if (w > 0.05) { const k = (0.2 * clamp(pull, 0, 1.6)) / w; U.set(wx * k, wy * k, wz * k); U.addScaledVector(d, -U.dot(d)); this.way.lerp(U, 0.12); } else this.way.multiplyScalar(0.9); out.add(this.way).normalize(); }
  /** A part of a ball of this volume, over a ring of radius a that stands so far before the wand. */
  private volume(H: Drift['held'], ring: THREE.Vector3, V: number, a: number, ahead: number, e2: number, e3: number): void { const h = Math.max(2.5e-4, 2 * a * Math.sinh(Math.asinh((3 * V) / (Math.PI * a * a * a)) / 3)); this.cap(H, ring, h, a, ahead, e2, e3); }
  /** The same by its height. D is the way it looks. */
  private cap(H: Drift['held'], ring: THREE.Vector3, h: number, a: number, ahead: number, e2: number, e3: number): void {
    const R = (a * a + h * h) / (2 * h), c = clamp((h - R) / R, -0.99999, 0.99999), k = 1 + e2 * (1.5 * c * c - 0.5) - e3 * (2.5 * c * c - 1.5) * c, l = ahead + R * c * k; H.x = ring.x + D.x * l; H.y = ring.y + D.y * l; H.z = ring.z + D.z * l; H.r = R; H.dx = -D.x; H.dy = -D.y; H.dz = -D.z; H.open = c; H.e2 = e2; H.e3 = e3;
  }
}
