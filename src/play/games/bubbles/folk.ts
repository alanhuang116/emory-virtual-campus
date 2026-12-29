import * as THREE from 'three';
import type { Actor, Grasp, Handling, Spot3, Stage } from '../../contracts.ts';
import { grasp } from '../../hands.ts';
import type { Drift } from './drift.ts';
import { clamp, DEG, jerk } from './moving.ts';

/** What of the crowd this needs. */
export type Crowd = Partial<Stage> & { around?(x: number, y: number, z: number, r: number, out: Float32Array): number; /** Somebody who has no part yet, is not on a tour and does not run. */ nearest?(at: THREE.Vector3, radius: number): { id: number } | null };

/** And of the birds on the lawn: `place` 0 is on the ground; `start` lets one fly up after a moment, to another spot of its flock. */
export interface Life { birds?: { flocks?: readonly { birds: readonly { place: number; x: number; y: number; z: number; start(delay: number, scared?: boolean): void }[] }[] } }

const MANY = 28, F = new THREE.Vector3(), S = new THREE.Vector3(), P = new THREE.Vector3(), V = new THREE.Vector3(), D = new THREE.Vector3(), HEAD = new THREE.Vector3();
/** From the middle of the palm to the tip of the index finger, m. */ const FINGER = 0.105;
/** How long a finger needs to get there, and to come back. */ const OUT = 0.62, BACK = 0.6;

/** Somebody who has seen one of them and looks after it for a while. */
class Watcher {
  on = false; leaves = false; readonly spot: Spot3 & { x: number; y: number; z: number } = { x: 0, y: 0, z: 0 }; private vx = 0; private vy = 0; private vz = 0; private name = -1; private t = 0; private T = 6; private next = 1; private rest = 0; private sits = false; private lies = false; private free = true; private acts = false; private laughs = 0;
  /** Reaching out: 0 not at all, 1 on the way, 2 back again. */ private reach = 0; private r = 0; private from = new THREE.Vector3(); private tip = new THREE.Vector3(); private readonly right: Grasp = grasp('world'); private readonly plan: Handling = { right: this.right, w: 1, lean: 0, twist: 0, gaze: this.spot, face: [0.3, 0.3, 0] };
  actor!: Actor; /** So long nobody puts out a hand again: one at a time, and not all the time. */ private static quiet = 0; private again = 0;
  constructor(private drift: Drift) {} static passes(dt: number): void { Watcher.quiet -= dt; }

  /** They have seen this one. */
  begin(a: Actor, doing: string, i: number, seconds: number): void {
    this.actor = a; this.on = true; this.leaves = false; this.t = 0; this.T = seconds; this.next = 0.9 + Math.random() * 1.6; this.rest = 0.6; this.sits = doing === 'sit'; this.lies = doing === 'lawn'; this.free = doing !== 'lawn'; this.reach = 0; this.acts = false; this.laughs = 0; this.again = 0.8; this.name = this.drift.name(i);
    // the eyes begin where they were, and go there as eyes do
    a.head(HEAD); const h = a.heading * DEG; this.spot.x = HEAD.x + Math.sin(h) * 2.5; this.spot.y = HEAD.y - 0.1; this.spot.z = HEAD.z - Math.cos(h) * 2.5; this.vx = this.vy = this.vz = 0; a.face(this.spot);
  }
  /** Nothing more to look at, or the game is over. */
  ends(): void { if (this.on && !this.leaves) { this.leaves = true; this.T = this.t + 0.35 + 0.5 * Math.random(); } }
  /** Something burst close to them. */
  startles(x: number, y: number, z: number): void { if (!this.on) return; this.actor.head(HEAD); if ((HEAD.x - x) ** 2 + (HEAD.y - y) ** 2 + (HEAD.z - z) ** 2 < 0.5) this.laughs = this.t + 0.16; }
  private does(m: 'point' | 'laugh'): void { this.acts = true; const a = this.actor; void a.move(m, m === 'point' ? this.spot : undefined).then(() => { if (this.actor === a) this.acts = false; }); }

  update(dt: number): void {
    const { actor: a, drift, spot } = this; this.t += dt; if (!a.alive) { this.on = false; return; } a.head(HEAD); let i = drift.find(this.name);
    if (i < 0 && (this.rest -= dt) <= 0) { const n = drift.fairest(HEAD, 9, a.heading, this.lies || this.sits ? 1.5 : 2.6); if (n >= 0) { this.name = drift.name(n); i = n; } this.rest = 0.45 + 0.5 * Math.random(); if (n < 0 && this.t > 2) this.ends(); }
    if (i >= 0) { drift.where(i, V); const k = 7, h = Math.min(dt, 0.05), g = 1 / (1 + 2 * k * h); this.vx = (this.vx + (V.x - spot.x) * k * k * h) * g; this.vy = (this.vy + (V.y - spot.y) * k * k * h) * g; this.vz = (this.vz + (V.z - spot.z) * k * k * h) * g; if ((V.x - HEAD.x) ** 2 + (V.z - HEAD.z) ** 2 > 196) this.name = -1; } else { const g = Math.exp(-5 * dt); this.vx *= g; this.vy *= g; this.vz *= g; }
    spot.x += this.vx * dt; spot.y += this.vy * dt; spot.z += this.vz * dt; if (this.reach) { this.reaches(dt); return; }
    if (this.laughs && this.t > this.laughs) { this.laughs = 0; if (!this.acts) this.does('laugh'); } if (this.acts) return;
    if (this.t > this.T) { this.quits(); return; } if (this.leaves || i < 0) return; if (this.free && Watcher.quiet <= 0 && this.t > this.again && this.tries()) return;
    if (this.t > this.next) { this.next = this.t + 3 + 4 * Math.random(); const far = Math.hypot(V.x - HEAD.x, V.y - HEAD.y, V.z - HEAD.z), c = Math.random(); if (c < 0.42 && far > 1.6 && far < 9 && !this.lies && (this.stands(), this.room(spot.x, spot.z, 0.85))) this.does('point'); else if (c < 0.62) this.does('laugh'); }
  }
  /** Let go: they carry on where they were. */
  quits(): void { if (!this.on) return; this.on = false; const a = this.actor; if (!a.alive) return; if (this.reach) a.use?.(null); this.reach = 0; a.face(null); a.release(); }

  /** Where the shoulder is, and which way they stand. */
  private stands(): number { const a = this.actor, h = a.heading * DEG, s = clamp((HEAD.y - a.position.y) / 1.62, 0.6, 1.1); F.set(Math.sin(h), 0, -Math.cos(h)); S.set(HEAD.x - F.z * 0.17 * s, HEAD.y - 0.22 * s, HEAD.z + F.x * 0.17 * s); return s; }
  /** Nobody else stands where the arm would go: so far from the shoulder, towards x, z. */
  private room(x: number, z: number, far: number): boolean {
    const { drift } = this, p = this.actor.position, dx = x - S.x, dz = z - S.z, l = Math.hypot(dx, dz) || 1, m = Math.min(far, l); for (let i = 0; i < drift.people; i++) { const b = drift.bodies[i]; if ((b.x - p.x) ** 2 + (b.z - p.z) ** 2 < 0.05) continue; const k = clamp(((b.x - S.x) * dx + (b.z - S.z) * dz) / l, 0, m) / l; if ((b.x - S.x - dx * k) ** 2 + (b.z - S.z - dz * k) ** 2 < 0.14) return false; } return true;
  }
  /** Is there one that will be within reach of the right hand when the finger gets there? */
  private tries(): boolean {
    if (!this.actor.use) return false; const { drift } = this; this.stands(); V.copy(S).addScaledVector(F, 0.45); const i = drift.nearest(V.x, V.y, V.z, 0.85, 0.007); if (i < 0) return false; drift.where(i, P); drift.goes(i, D); P.addScaledVector(D, OUT * 0.9); D.subVectors(P, S); const far = D.length(); if (far > 0.68 || far < 0.3 || D.dot(F) < 0.3 * far || P.y < S.y - 0.45 || !this.room(P.x, P.z, 0.8)) return false;
    this.name = drift.name(i); this.reach = 1; this.r = 0; this.from.set(S.x + F.x * 0.05, S.y - 0.52, S.z + F.z * 0.05); this.tip.copy(P); const g = this.right; g.w = 0; g.at[0] = this.from.x; g.at[1] = this.from.y; g.at[2] = this.from.z; this.actor.use(this.plan); Watcher.quiet = 3.2; this.again = this.t + 5.5; return true;
  }
  /** One finger goes out to it, touches it, and it is gone. */
  private reaches(dt: number): void {
    const { drift, right: g, plan } = this, a = this.actor; this.r += dt; this.stands(); const i = this.reach === 1 ? drift.find(this.name) : -1; if (i >= 0) { drift.where(i, P); this.tip.lerp(P, 1 - Math.exp(-14 * dt)); }
    D.subVectors(this.tip, S); const far = D.length() || 1; D.multiplyScalar(1 / far); const most = Math.min(far, 0.74), k = this.reach === 1 ? jerk(this.r / OUT) : 1 - jerk((this.r - 0.12) / BACK); V.copy(S).addScaledVector(D, most - FINGER);
    const at = g.at, to = g.fingers, down = g.palm, bow = 0.06 * Math.sin(Math.PI * k); at[0] = this.from.x + (V.x - this.from.x) * k; at[1] = this.from.y + (V.y - this.from.y) * k - bow; at[2] = this.from.z + (V.z - this.from.z) * k; to[0] = D.x * k; to[1] = -1 + (D.y + 1) * k; to[2] = D.z * k; if (Math.abs(to[1]) < 0.05 && k < 0.6) to[1] = -0.05; /* the palm looks down, and a little to the other hand */ const inn = 0.45 + 0.55 * (1 - k); down[0] = F.z * inn; down[1] = -k; down[2] = -F.x * inn;
    const c = g.curl!; c[0] = 0.25 + 0.35 * k; c[1] = 0.3 - 0.27 * k; c[2] = 0.3 + 0.55 * k; const e = (g.elbow ??= [0, 0, 0]); e[0] = -F.z * 0.55 - F.x * 0.2; e[1] = -0.8; e[2] = F.x * 0.55 - F.z * 0.2; g.w = clamp(k * 6, 0, 1); plan.lean = 0.05 * k; plan.twist = 0.12 * k; const f = plan.face!; f[0] = 0.35 + 0.4 * k; f[1] = 0.55 * k; f[2] = 0.12 * k;
    if (this.reach === 1) {
      if (i < 0 || this.r > OUT + 0.7) { this.reach = 2; this.r = 0; } else { V.copy(D).multiplyScalar(most).add(S); const R = drift.size(i); if (this.r > OUT * 0.75 && V.distanceTo(P) < R + 0.018) { drift.pop(i, V.x - P.x, V.y - P.y + 1e-3, V.z - P.z, 'finger'); this.reach = 2; this.r = 0; this.laughs = Math.random() < 0.6 ? this.t + 0.75 : 0; } }
    } else if (this.r > 0.12 + BACK) { this.reach = 0; a.use?.(null); this.name = -1; this.rest = 0.3; this.T = Math.max(this.T, this.t + 1.6); }
  }
}

/**
 * Those who are near and see them. They look up and after one, point it out, laugh, and when one comes by within reach somebody puts out a finger. Whoever sits stays seated; whoever walks alone now and then stops for a moment; nobody else does.
 * Every one of them is borrowed from the crowd for a few seconds and goes on afterwards with what he was doing.
 */
export class Folk {
  private all: Watcher[]; private at = new Float32Array(MANY * 4); private t = 1.5; private seen = new Map<number, number>(); private clock = 0; private stir = 0; private birdT = 0;
  constructor(private drift: Drift, private crowd: Crowd | undefined, private life: Life | undefined) { this.all = Array.from({ length: 4 }, () => new Watcher(drift)); }
  /** How many of them at the same time. */ most = 3;
  get now(): number { let n = 0; for (const w of this.all) if (w.on) n++; return n; }

  /** `at`: the visitor; `view`: the way the lens looks. `on`: he is still at it. */
  update(dt: number, at: THREE.Vector3, eye: THREE.Vector3, view: THREE.Vector3, on: boolean): void {
    this.clock += dt; this.stir -= dt; Watcher.passes(dt); if ((this.birdT -= dt) <= 0) { this.birdT = 0.22; this.flits(at); } for (const w of this.all) if (w.on) { if (!on) w.ends(); w.update(dt); } if (!on || (this.t -= dt) > 0) return; this.t = 0.45 + 0.4 * Math.random(); if (this.now < this.most && this.drift.n) this.finds(at, eye, view);
  }
  /** A bird in the grass does not wait until such a thing comes down on it: it flits a few metres aside. */
  private flits(at: THREE.Vector3): void { const F = this.life?.birds?.flocks, { drift } = this; if (!F || !drift.n) return; for (let i = 0; i < F.length; i++) { const l = F[i].birds; for (let k = 0; k < l.length; k++) { const b = l[k]; if (b.place !== 0 || Math.abs(b.x - at.x) > 16 || Math.abs(b.z - at.z) > 16) continue; if (drift.nearest(b.x, b.y + 0.12, b.z, 0.6) >= 0) b.start(0.04 + 0.1 * Math.random()); } } }
  private finds(at: THREE.Vector3, eye: THREE.Vector3, view: THREE.Vector3): void {
    const { crowd: c, drift } = this; if (!c?.around || !c.nearest || !c.hire || !c.about) return; const n = c.around(at.x, at.y, at.z, 12, this.at); let best = -1, top = 0.12, which = -1;
    for (let i = 0; i < n; i++) {
      const x = this.at[i * 4], z = this.at[i * 4 + 1], v = Math.hypot(this.at[i * 4 + 2], this.at[i * 4 + 3]); if (Math.hypot(x - at.x, z - at.z) < 0.3 || v > 2) continue; const X = x - eye.x, Z = z - eye.z, d = Math.hypot(X, Z) || 1, seen = (X * view.x + Z * view.z) / d; if (seen < 0.25 && Math.random() < 0.85) continue; // rather somebody whom one sees
      HEAD.set(x, at.y + 1.6, z); const b = drift.nearest(HEAD.x, HEAD.y, HEAD.z, v > 0.2 ? 3.2 : 7); if (b < 0) continue; drift.where(b, V); const near = V.distanceTo(HEAD), worth = ((1 / (0.7 + near)) * (0.6 + 0.4 * seen) * (v > 0.2 ? 0.3 : 1) * (0.7 + 0.6 * Math.random()) * 8) / (4 + d); if (worth > top) { top = worth; best = i; which = b; }
    }
    if (best < 0) return; const x = this.at[best * 4], z = this.at[best * 4 + 1]; drift.where(which, V); const l = Math.hypot(V.x - x, V.z - z) || 1; P.set(x + ((V.x - x) / l) * 0.06, at.y, z + ((V.z - z) / l) * 0.06); /* whoever sits must have it before him */ const who = c.nearest(P, 0.3); if (!who || this.clock < (this.seen.get(who.id) ?? 0)) return;
    const a = c.about(who.id); if (!a || a.phone || a.doing === 'run' || a.with.length > 4 || (a.doing === 'walk' && a.with.length > 1)) { this.seen.set(who.id, this.clock + 8); return; } this.asks(who.id, a.doing, which, 5 + 5 * Math.random()); if (a.doing !== 'walk' && a.with.length > 1) for (const m of a.with) if (m !== who.id && this.now < this.most && Math.random() < 0.6 && this.clock > (this.seen.get(m) ?? 0)) { this.asks(m, a.doing, which, 4 + 4 * Math.random()); break; }
  }
  private asks(id: number, doing: string, bubble: number, seconds: number): void { const w = this.all.find((q) => !q.on), a = w && this.crowd!.hire!(id); if (!w || !a) return; if (this.seen.size > 40) this.seen.clear(); this.seen.set(id, this.clock + seconds + 14); w.begin(a, doing, bubble, doing === 'walk' ? 2.5 + 1.5 * Math.random() : seconds); }
  /** One has burst; and something large has just gone up. */
  burst(x: number, y: number, z: number): void { for (const w of this.all) w.startles(x, y, z); }
  lifts(x: number, y: number, z: number): void { if (this.stir > 0) return; this.stir = 9; this.crowd?.noticed?.('frisbee', { x, y, z }); }
  /** Everybody back to what he was doing, at once. */
  clear(): void { for (const w of this.all) w.quits(); }
}
