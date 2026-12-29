import * as THREE from 'three';
import type { Spot3 } from '../play/contracts.ts';
import type { Clip, Gender } from './data.ts';
import { Doing, mod, TAU, clamp, way, wrap, type Act, type DoingsHost, type Place, type Plan } from './doings.ts';
import type { Agent, Wear } from './npc.ts';
import { heightOn, planeAt, type Plane } from './things.ts';

/** What there is to do out of doors, and where.  Seen from the middle of a place: x to the left, z ahead. */

const RAD = Math.PI / 180, LOOKERS = ['idle', 'folded', 'listen', 'listen2', 'nod', 'wait', 'laugh'] as const, WORDS = ['talk', 'talk2'] as const, OUT = [0, 0, 0], T7 = new Float32Array(7);

/** Two throw a football to and fro, and friends look on.  Both throws were recorded together, and the way of the ball follows from their hands. */
class Toss extends Doing {
  readonly file = 'ball'; readonly few = 2; readonly many = 5; readonly room = 4.4; override readonly hardy = true; override readonly wear = 'sport'; override get clad(): number { return 2; } private ball: THREE.Object3D | null = null; private at3: Spot3 = { x: 0, y: 0, z: 0 }; private axis = new THREE.Vector3(); private spin = 0; private q = new THREE.Quaternion(); private flew = false;
  protected cast(n: number): Place[] {
    const l: Place[] = ['a', 'b'].map((s, i) => { const r = this.h.anim.clip('m', `ball_${s}`).room!; return { x: r[0], z: r[1], yaw: r[2] * RAD, g: 'm', must: true, role: i }; }); for (let i = 0; i < n - 2; i++) l.push({ x: 3.5 + (i % 2) * 0.35, z: (i - (n - 3) / 2) * 0.85 + 0.2, yaw: -Math.PI / 2, role: 2, as: 'visitor' }); return l;
  }
  protected override furnish(): void { this.ball = this.put('football', 0xffffff, 0, 0, 0); this.put('gymbag', 0x27496d, 4.3, 1.7, 2.1); this.put('gymbag', 0x3c3c42, 4.5, -1.2, 0.7); }
  protected override start(): void { this.t0 = this.h.sim.time - this.rnd() * 20; }
  protected override enter(q: Act): void { q.look = this.at3; if (q.role > 1) return; q.a.scale = 1; this.amid(q, this.throws(q), this.now, q.x, q.z, q.yaw); }
  private throws(q: Act): Clip { return this.h.anim.clip('m', q.role ? 'ball_b' : 'ball_a'); }
  protected act(q: Act, dt: number): void { if (q.role > 1) { const s = this.says; q.look = s && s !== q && s.a.talking > 0 && (q.stay + Math.floor(this.now / 9)) % 3 === 0 ? q.own : this.at3; this.stand(q, dt, q.look, LOOKERS); } else this.tape(q, this.throws(q), this.now, q.x, q.z, q.yaw); }
  override whole(): boolean { return super.whole() && this.acts.filter((q) => q.role < 2).length === 2; }
  override frame(dt: number): void {
    const a = this.acts.find((q) => q.role === 0), b = this.acts.find((q) => q.role === 1); if (!a || !b) return; const c = this.throws(a), t = c.track!, n = t.length / 7, f = (mod(this.now, c.duration) / c.duration) * (n - 1), i = Math.min(n - 2, Math.floor(f)), k = f - i; for (let j = 0; j < 7; j++) T7[j] = t[i * 7 + j] * (1 - k) + t[i * 7 + 7 + j] * k;
    const [x, z] = this.at(T7[0], T7[2]), p = this.at3, yaw = this.plan.yaw, flies = T7[6] > 0.02 && T7[6] < 0.98; p.x = x; p.z = z; p.y = a.a.y + (b.a.y - a.a.y) * T7[6] + T7[1]; this.chat(dt, this.acts.filter((q) => q.role > 1), WORDS, LOOKERS); if (this.flew && !flies) this.h.sound('catch', p, 0.7); this.flew = flies; const o = this.ball; if (!o) return;
    this.axis.set(T7[3], T7[4], T7[5]).normalize().applyAxisAngle(UP, yaw); o.position.set(x, p.y, z); if (flies) this.spin += dt * 38; o.quaternion.setFromUnitVectors(AHEAD, this.axis).multiply(this.q.setFromAxisAngle(AHEAD, this.spin));
  }
}
const UP = new THREE.Vector3(0, 1, 0), AHEAD = new THREE.Vector3(0, 0, 1);

/** Grass: how fast a rolling ball slows down (m/s²), how much of its speed a bounce leaves it upwards and along; its radius; how long one step of its way is (s). */
const ROLL = 1.9, HOP = 0.5, SKID = 0.76, R = 0.112, H = 1 / 120;
class Ball {
  x = 0; y = 0; z = 0; /** Direction, speed along the ground and upwards. */ dx = 0; dz = 1; v = 0; up = 0; private rest = 0;
  /** How fast it has just come down, m/s. */ fell = 0;
  /** One step. */
  step(): void { if (this.y > 0 || this.up > 0) { this.y += this.up * H; this.up -= 9.81 * H; if (this.y <= 0) { this.fell = Math.max(this.fell, -this.up); this.y = 0; this.up = this.up < -0.9 ? -this.up * HOP : 0; this.v *= SKID; } } else this.v = Math.max(0, this.v - ROLL * H); this.x += this.dx * this.v * H; this.z += this.dz * this.v * H; }
  run(dt: number): void { this.rest += Math.min(dt, 0.25); while (this.rest > H) { this.rest -= H; if (this.v > 0 || this.y > 0) this.step(); } }
  /** How far it goes from here. */
  far(): number { const { x, y, z, v, up } = this; let n = 0; while ((this.v > 0 || this.y > 0 || this.up > 0) && n++ < 2400) this.step(); const d = Math.hypot(this.x - x, this.z - z); this.x = x; this.y = y; this.z = z; this.v = v; this.up = up; this.fell = 0; return d; }
  /** Off to x, z, where it comes to lie; `lift`: how much it rises. */
  kick(x: number, z: number, lift: number): void { const d = Math.hypot(x - this.x, z - this.z) || 0.01; this.dx = (x - this.x) / d; this.dz = (z - this.z) / d; let a = 0.5, b = 26; for (let i = 0; i < 18; i++) { this.v = (a + b) / 2; this.up = this.v * lift; if (this.far() < d) a = this.v; else b = this.v; } }
}
/** How one of them goes on: where the ball will lie, where the kick begins, and since when they kick. */
interface Turn { ex: number; ez: number; phi: number; ox: number; oz: number; sx: number; sz: number; yaw: number; clip: Clip; t: number; hit: boolean; since: number }

/** Some stand in a ring and kick a ball from one to the next: over the grass, or in a bow.  Whoever stands with them for a while gets it too, and whoever runs into it sends it off. */
class Kickabout extends Doing {
  readonly file = 'ball'; readonly few = 3; readonly many = 6; override readonly wear = 'soccer'; override readonly hardy = true; get room(): number { return this.ring + 1.6; } /** Fewer of them stand closer together. */ private get ring(): number { return (this.plan.most ?? 6) < 6 ? 4.9 : 6.2; }
  private orb: THREE.Object3D | null = null; private ball = new Ball(); private eye: Spot3 = { x: 0, y: 0, z: 0 }; private who: Act | null = null; private next: Act | null = null; private turns = new Map<Act, Turn>(); private q = new THREE.Quaternion(); private axis = new THREE.Vector3(); private ground = 0; private still = 0; private had = 0; private guest = 0; private touched = 0; private fly = 0;
  protected cast(n: number): Place[] { const l: Place[] = []; for (let i = 0; i < n; i++) { const t = ((i + 0.12 * Math.sin(i * 7)) / n) * TAU, r = this.ring - 0.5 * (i % 2); l.push({ x: Math.sin(t) * r, z: Math.cos(t) * r, yaw: t + Math.PI }); } return l; }
  protected override furnish(): void { this.orb = this.put('soccerball', 0xffffff, 0, 0, 0); for (const s of [-1, 1]) this.put('trainingcone', 0xe8742a, s * 1.1, this.ring + 2.2, 0); this.put('gymbag', 0x3c3c42, -this.ring - 1.4, 1.2, 0.4); this.put('gymbag', 0x8a1f24, -this.ring - 1.6, 0.3, 1.9); this.lay(0, 0); }
  protected override start(): void { this.turns.clear(); this.next = null; const q = (this.who = this.pick(this.acts)), [x, z] = this.spot(q); this.lay(x, z); this.plan2(q, x, z); }
  protected override enter(q: Act): void { q.look = this.eye; }
  private lay(x: number, z: number): void { const b = this.ball; b.x = x; b.z = z; b.y = b.v = b.up = 0; this.show(0); }
  /** Where the ball should come to somebody: a step and a half in front of their place, not always exactly. */
  private spot(q: Act): [number, number] { const { x, z } = this.plan, d = Math.hypot(q.x - x, q.z - z) || 1, r = 1 - (1.4 + (this.rnd() - 0.5) * 0.9) / d, s = (this.rnd() - 0.5) * 1.1; return [x + (q.x - x) * r - ((q.z - z) / d) * s, z + (q.z - z) * r + ((q.x - x) / d) * s]; }
  /** Somebody will have the ball at x, z: to whom next, and how. */
  private plan2(q: Act, x: number, z: number): void {
    const s = this.h.sim, l = this.acts.filter((p) => p !== q && !this.busy(p)), far = l.filter((p) => Math.hypot(p.x - x, p.z - z) > this.ring * 0.9), to = l.length ? this.pick(far.length ? far : l) : null, him = this.guest > 5 && s.time - this.had > 25; this.next = him ? null : to; if (him) this.had = s.time;
    const [tx, tz] = this.next ? this.spot(this.next) : him ? this.near(x, z) : [this.plan.x, this.plan.z], c = this.clip(q.a, this.pick(['kick', 'kick2', 'kick3', 'kick4'])), k = c.kick!, phi = Math.atan2(tx - x, tz - z) - k[3], cs = Math.cos(phi) * q.a.scale, sn = Math.sin(phi) * q.a.scale, ox = x - (k[1] * cs + k[2] * sn), oz = z - (k[2] * cs - k[1] * sn); way(c, 0, OUT);
    this.turns.set(q, { ex: tx, ez: tz, phi, ox, oz, sx: ox + OUT[0] * cs + OUT[1] * sn, sz: oz + OUT[1] * cs - OUT[0] * sn, yaw: phi + OUT[2], clip: c, t: -1, hit: false, since: s.time });
  }
  /** A step in front of the visitor. */
  private near(x: number, z: number): [number, number] { const s = this.h.sim, d = Math.hypot(s.px - x, s.pz - z) || 1; return [s.px - ((s.px - x) / d) * 1.1, s.pz - ((s.pz - z) / d) * 1.1]; }
  private busy(q: Act): boolean { const t = this.turns.get(q); return !!t && t.t >= 0; }
  protected act(q: Act, dt: number): void {
    const s = this.h.sim, t = this.turns.get(q); if (t && t.t >= 0) { const u = s.time - t.t; if (u < t.clip.duration) { this.tape(q, t.clip, u, t.ox, t.oz, t.phi, 0.3); return; } this.turns.delete(q); q.step = 1; q.next = 0.5 + this.rnd(); }
    if (t && q === this.who) {   // to where the kick begins, and there wait for the ball
      const pace = this.ball.v > 0 || Math.hypot(t.sx - q.a.x, t.sz - q.a.z) < 2.5 ? 1.5 : 3.1; if (!this.go(q, dt, t.sx, t.sz, pace, 0.09)) return; if (s.turnTo(q.a, t.yaw, dt, 0.14, 1.6)) return; s.level(q.a, dt); if (this.ball.v === 0 && this.ball.y <= 0) { t.t = s.time; t.hit = false; } return;
    }
    if (q.step === 1) { if (q.next > 0 || !this.go(q, dt, q.x, q.z, 1.5, 0.25)) return; q.step = 0; q.next = 1; } this.stand(q, dt, this.eye, ['idle', 'wait', 'limber', 'idle', 'fidget'], 7);
  }
  override whole(): boolean { const ok = super.whole(); if (this.who && !this.acts.includes(this.who)) this.who = null; for (const q of this.turns.keys()) if (!this.acts.includes(q)) this.turns.delete(q); return ok; }
  override frame(dt: number): void {
    const s = this.h.sim, b = this.ball, t = this.who ? this.turns.get(this.who) : null; if (t && t.t >= 0 && !t.hit && s.time - t.t >= t.clip.kick![0]) {   // now the foot meets it
      t.hit = true; const long = Math.hypot(t.ex - b.x, t.ez - b.z), bow = long > 5 && this.rnd() < 0.4; b.kick(t.ex, t.ez, bow ? 0.3 + this.rnd() * 0.3 : 0.04 + this.rnd() * 0.05); this.h.sound('kick', this.eye, b.v / 12); this.who = this.next; if (this.who) this.plan2(this.who, t.ex, t.ez); else this.still = 0;
    }
    const px = s.px - this.plan.x, pz = s.pz - this.plan.z, v = Math.hypot(s.pvx, s.pvz); this.guest = Math.hypot(px, pz) < this.ring + 1.5 && v < 0.3 ? this.guest + dt : 0; if (this.touched > 0) this.touched -= dt; else this.touch(v); b.fell = 0; b.run(dt); if (b.fell > 1.2) this.h.sound('bounce', this.eye, b.fell / 7); this.show(dt);
    if (!this.who && b.v === 0 && (this.still += dt) > 8) this.fetch(); else if (t && t.t < 0 && s.time - t.since > 22) this.fetch();
  }
  /** The nearest one who has nothing else to do goes for it. */
  private fetch(): void { const b = this.ball, d = b.far(), x = b.x + b.dx * d, z = b.z + b.dz * d; let best: Act | null = null, r = 1e9; for (const q of this.acts) { const e = Math.hypot(q.a.x - x, q.a.z - z); if (!this.busy(q) && e < r) { r = e; best = q; } } if (this.who && !this.busy(this.who)) this.turns.delete(this.who); this.who = best; if (best) this.plan2(best, x, z); }
  /** The visitor runs into it, or it into them. */
  private touch(v: number): void {
    const s = this.h.sim, b = this.ball, dx = b.x - s.px, dz = b.z - s.pz, d = Math.hypot(dx, dz); if (d > 0.42 || b.y > 0.7 || Math.abs(this.ground - s.py) > 1 || (v < 0.3 && b.v < 0.4) || this.fly > 40) return; this.touched = 0.35;
    if (v < 0.3) { b.dx = dx / (d || 1); b.dz = dz / (d || 1); b.v *= 0.22; b.up = 0; } else { const x = (s.pvx / v) * 0.8 + (dx / (d || 1)) * 0.5, z = (s.pvz / v) * 0.8 + (dz / (d || 1)) * 0.5, l = Math.hypot(x, z) || 1; b.dx = x / l; b.dz = z / l; b.v = Math.min(11, 1.6 + v * 1.45); b.up = v > 3 ? 1.2 + v * 0.25 : 0.2; this.h.sound('kick', this.eye, b.v / 12); } if (!this.who || !this.busy(this.who) || this.turns.get(this.who)?.hit) this.fetch();
  }
  private show(dt: number): void {
    const b = this.ball, w = this.h.world(), y = w.groundHeight(b.x, b.z); this.ground = y; this.fly = Math.hypot(b.x - this.plan.x, b.z - this.plan.z); this.eye.x = b.x; this.eye.y = y + b.y + R; this.eye.z = b.z; const o = this.orb; if (!o) return; o.position.set(b.x, y + b.y + R + 0.012, b.z);
    if (b.v > 0 && dt > 0) o.quaternion.premultiply(this.q.setFromAxisAngle(this.axis.set(b.dz, 0, -b.dx), (b.v * dt) / R));
  }
}

/** One movement of a programme: how long they rest before it, how it lies on the mat (the turn of whoever does it against the length of the mat, and the middle of their movement seen from themselves), degrees and metres. */
interface Step { clip: string; rest: number; turn?: number; mid?: [number, number] }
interface Course { file: string; wear: Wear; steps: Step[]; few: number; many: number; room: number; /** Metres between two of them, sideways and one behind the other. */ gap: [number, number]; /** Seconds they are behind the first one. */ late: number; mats?: boolean; /** Somebody in front who looks at them. */ lead?: boolean; /** All of one kind, since the same dance was only recorded for both apart. */ alike?: boolean; music?: boolean; hardy?: boolean; /** So many of them only look on. */ crowd?: number }
const YOGA: Course = { file: 'yoga', wear: 'yoga', steps: [{ clip: 'yoga', rest: 5, turn: 90, mid: [0.13, 0.02] }, { clip: 'yoga2', rest: 6, turn: -34, mid: [0.06, -0.066] }], few: 4, many: 10, room: 5.4, gap: [1.75, 2.5], late: 0.9, mats: true, lead: true };
const FITNESS: Course = { file: 'fit', wear: 'sport', steps: [{ clip: 'fit2', rest: 6 }, { clip: 'fit3', rest: 8 }], few: 4, many: 9, room: 5.6, gap: [2.1, 2.2], late: 0.45, lead: true, hardy: true };
const CREW: Course = { file: 'dance', wear: 'dance', steps: [{ clip: 'dance2', rest: 7 }, { clip: 'dance', rest: 9 }, { clip: 'dance3', rest: 8 }], few: 3, many: 9, room: 4.8, gap: [1.45, 1.35], late: 0.1, alike: true, music: true, crowd: 4 };
const MATS = [0x3f5f7d, 0x6b4a72, 0x3d6b57, 0x8a4a4a, 0x4a4f57, 0x7a6a3f, 0x2f5a63];

/** Several do the same, somebody in front of them: yoga on mats, fitness, a dance that is being rehearsed. */
class Drill extends Doing {
  readonly file: string; readonly few: number; readonly many: number; readonly room: number; override readonly wear: Wear; override readonly hardy: boolean; private whole2 = 0; private long: number[] = []; private planes = new Map<Act, Plane>(); private mats: (THREE.Object3D | null)[] = [];
  constructor(h: DoingsHost, p: Plan, private c: Course) { super(h, p); this.file = c.file; this.few = c.few; this.many = c.many; this.room = c.room; this.wear = c.wear; this.hardy = !!c.hardy; }
  /** Places in rows, the front one full, everybody at a gap of the row before them; on mats always the first of the same places. */
  private rows(k: number): [number, number][] { const c = this.c, n = c.mats ? this.size(Math.min(this.plan.most ?? this.many, this.many))[0] : k, w = c.alike ? (n < 4 ? n : Math.ceil(n / 2)) : Math.max(2, Math.ceil(Math.sqrt(n * 1.7))), l: [number, number][] = []; for (let k = 0, r = 0; k < n; r++) { const m = Math.min(n - k, c.alike && r === 0 ? Math.max(1, n - w) : w); for (let i = 0; i < m; i++, k++) l.push([(i - (m - 1) / 2) * c.gap[0], 0.9 - r * c.gap[1]]); } return l.slice(0, k); }
  private size(n: number): [number, number] { const c = this.c, look = c.crowd ? Math.min(c.crowd, Math.max(0, n - 5)) : 0; return [n - look - (c.lead ? 1 : 0), look]; }
  protected cast(n: number): Place[] {
    const c = this.c, [k, look] = this.size(n), g: Gender | undefined = c.alike ? (this.rnd() < 0.5 ? 'f' : 'm') : undefined, l: Place[] = this.rows(k).map(([x, z]) => ({ x, z, yaw: 0, g })); if (c.lead) l.unshift({ x: 0, z: 0.9 + c.gap[1] * 1.15, yaw: Math.PI, must: true, role: 1 }); for (let i = 0; i < look; i++) { const t = (i - (look - 1) / 2) * 0.27; l.push({ x: Math.sin(t) * 4.2, z: Math.cos(t) * 4.2 - 0.3, yaw: t + Math.PI, role: 2, as: 'visitor' }); } return l;
  }
  protected override furnish(): void {
    const c = this.c; if (c.mats) { const n = Math.min(this.plan.most ?? this.many, this.many), l = this.rows(this.size(n)[0]); if (c.lead) l.unshift([0, 0.9 + c.gap[1] * 1.15]); this.mats = l.map(([x, z], i) => this.put('yogamat', MATS[(i * 3 + (this.plan.colour ?? 0)) % MATS.length], x, z, (c.lead && i === 0 ? Math.PI : 0) + Math.sin(i * 5.1) * 0.05, [0.29, 0.85])); }
    if (c.music) { this.put('speaker', 0xffffff, -2.6, 2.3, Math.PI + 0.7); this.put('gymbag', 0x5c4a7d, -3.2, 1.6, 0.6); this.put('gymbag', 0x3c3c42, -3.3, 0.9, 1.9); }
  }
  private steps(q: Act): { s: Step; c: Clip; u: number; i: number } {   // where they are in the programme: u < 0, they rest before the next one
    let t = mod(this.now - q.late - 0.25 * Math.sin(this.now * 0.043 + q.x * 3), this.whole2), i = 0; for (const s of this.c.steps) { const c = this.clip(q.a, s.clip); if (t < s.rest + this.long[i]) return { s, c, u: t - s.rest, i }; t -= s.rest + this.long[i++]; } const s = this.c.steps[0]; return { s, c: this.clip(q.a, s.clip), u: -s.rest, i: 0 };
  }
  /** Where the axes of a movement lie for somebody: x, z, turn. */
  private lies(q: Act, s: Step): [number, number, number] { const t = q.yaw + (s.turn ?? 0) * RAD, [mx, mz] = s.mid ?? [0, 0], k = q.a.scale, c = Math.cos(t) * k, n = Math.sin(t) * k; return [q.x - mx * c - mz * n, q.z - mz * c + mx * n, t]; }
  protected override start(): void {
    const g = this.acts[0].a, c = this.c; this.long = c.steps.map((s) => this.clip(g, s.clip).duration); this.whole2 = c.steps.reduce((n, s, i) => n + s.rest + this.long[i], 0); this.t0 = this.h.sim.time - this.rnd() * this.whole2; this.planes.clear(); for (const o of this.mats) if (o) o.visible = false;
  }
  protected override enter(q: Act): void {
    if (q.role === 2) return; const c = this.c; q.late = q.role === 1 ? 0 : (0.15 + 0.85 * this.rnd()) * c.late; if (c.mats) { const p = planeAt(this.h.world(), q.x, q.z, 0.85); this.planes.set(q, p); q.a.tiltX = p.nx; q.a.tiltZ = p.nz; q.a.slant = 1; q.a.ahead = 0; for (const o of this.mats) if (o && (q.x - o.position.x) ** 2 + (q.z - o.position.z) ** 2 < 0.1) o.visible = true; }   // no mat without somebody on it
    const { s, c: k, u } = this.steps(q), [x, z, t] = this.lies(q, s); if (u >= 0) this.amid(q, k, u, x, z, t); else { q.a.x = x; q.a.z = z; q.a.yaw = wrap(t); } this.down(q);
  }
  /** On the mat, however it slopes. */
  private down(q: Act): void { const p = this.planes.get(q); if (p) q.a.floor = q.a.y = heightOn(p, q.a.x, q.a.z) + Math.max(0, p.up - 0.004) + 0.017; }
  protected act(q: Act, dt: number): void {
    if (q.role === 2) { const l = this.acts, m = l[Math.floor(mod(this.now / 7 + q.x, l.length))]; this.stand(q, dt, (q.look = this.eyes(m.role === 2 ? l[0].a : m.a, q.own)), ['clap2', 'cheer2', 'clap2', 'idle', 'folded', 'laugh'], 11); return; }
    const { s, c, u } = this.steps(q), [x, z, t] = this.lies(q, s); if (u >= 0) { this.tape(q, c, u, x, z, t, 0.6); this.down(q); return; } const a = q.a, sim = this.h.sim; if (a.timed) { a.timed = false; sim.play(a, sim.clips[a.gender].idle, 0.6); q.next = 2.5 + this.rnd() * 2; }
    if (sim.turnTo(a, t, dt, 0.12)) return; if (q.next < 0 && u < -3.5) { q.next = 9; sim.play(a, sim.clips[a.gender][this.rnd() < 0.5 ? 'stretch' : 'fidget'], 0.6); }
  }
}

/** Couples dance salsa to the music of a loudspeaker; each recording is of two who held each other. */
class Salsa extends Doing {
  readonly file = 'salsa'; readonly few = 2; readonly many = 9; readonly room = 4.5; override readonly wear = 'dance'; 
  protected cast(n: number): Place[] {
    const k = Math.min(3, Math.floor(n / 2)), l: Place[] = []; for (let i = 0; i < k; i++) { const t = (i / k) * TAU + 0.5, r = k === 1 ? 0 : 1.75, w = t * 2.3, X = Math.sin(t) * r, Z = Math.cos(t) * r; (['m', 'f'] as const).forEach((g, j) => { const o = this.h.anim.clip(g, this.of(i, j)).room!, c = Math.cos(w), s = Math.sin(w); l.push({ x: X + o[0] * c + o[1] * s, z: Z + o[1] * c - o[0] * s, yaw: w + o[2] * RAD, g, role: i * 2 + j }); }); }
    for (let i = 0; i < n - k * 2 && i < 3; i++) { const t = 0.35 * (i - 1) + 0.2; l.push({ x: Math.sin(t) * 3.9, z: Math.cos(t) * 3.9, yaw: t + Math.PI, role: 9, as: 'visitor' }); } return l;
  }
  private of(i: number, j: number): string { return `${['salsa', 'salsa3', 'salsa2'][i]}_${j ? 'b' : 'a'}`; }
  protected override furnish(): void { this.put('speaker', 0xffffff, -2.7, -2.5, 0.8 + Math.PI); this.put('gymbag', 0x7a2c2c, -3.3, -1.7, 0.4); }
  protected override start(): void { this.t0 = this.h.sim.time - this.rnd() * 40; }
  protected override enter(q: Act): void { if (q.role > 8) return; q.a.scale = 1; if (this.acts.some((p) => p.role === (q.role ^ 1))) this.amid(q, this.clip(q.a, this.of(q.role >> 1, q.role & 1)), this.now + (q.role >> 1) * 3.3, q.x, q.z, q.yaw); }
  protected act(q: Act, dt: number): void {
    const two = q.role < 9 && this.acts.some((p) => p.role === (q.role ^ 1)); if (two) { this.tape(q, this.clip(q.a, this.of(q.role >> 1, q.role & 1)), this.now + (q.role >> 1) * 3.3, q.x, q.z, q.yaw); return; }
    const l = this.acts.filter((p) => p.role < 9 && p !== q), m = l[Math.floor(mod(this.now / 9 + q.x, l.length || 1))]; this.stand(q, dt, m ? (q.look = this.eyes(m.a, q.own)) : null, ['idle', 'folded', 'laugh', 'listen', 'fidget'], 9);
  }
}

/** A class out of doors: somebody explains beside a flip chart, the others sit on the grass and write along. */
class Lesson extends Doing {
  readonly file = 'talk'; readonly few = 4; readonly many = 11; readonly room = 4.6; private head: Spot3 = { x: 0, y: 0, z: 0 }; private one: Spot3 = { x: 0, y: 0, z: 0 }; private ask: Act | null = null; private t = 0;
  protected cast(n: number): Place[] {
    const l: Place[] = [{ x: 0.35, z: 2.7, yaw: Math.PI, role: 1, must: true, as: 'teacher' }]; for (let k = 0, r = 0; k < n - 1; r++) { const m = Math.min(n - 1 - k, r ? 6 : 4), d = 2.7 + r * 1.15; for (let i = 0; i < m; i++, k++) { const t = (i - (m - 1) / 2) * (r ? 0.31 : 0.42) + (r ? 0.05 : 0); l.push({ x: Math.sin(t) * d, z: 2.5 - Math.cos(t) * d, yaw: -t + Math.sin(k * 9.1) * 0.12, as: 'lawn' }); } } return l;
  }
  protected override furnish(): void { this.put('flipchart', 0xffffff, -0.85, 2.95, Math.PI - 0.25); }
  protected override enter(q: Act): void { const s = this.h.sim, a = q.a, c = s.clips[a.gender], r = this.rnd(); if (q.role) { s.snap(a, this.clip(a, 'present')); q.next = 12; this.eyes(a, this.head); return; } a.mode = 'lawn'; s.settle(a, 0.4); s.snap(a, r < 0.52 ? c.crossread : r < 0.8 ? c.cross : c.crosstype); s.furnish(a); q.look = this.head; }
  protected act(q: Act, dt: number): void { if (!q.role) return; this.eyes(q.a, this.head); this.stand(q, dt, null, ['present', 'present2', 'host', 'present'], 17); }
  override frame(dt: number): void {   // the teacher speaks; now and then somebody asks, and everybody looks there
    if ((this.t -= dt) > 0) return; const l = this.acts.filter((q) => !q.role), m = this.acts.find((q) => q.role); if (!m || !l.length) return; const ask = !this.ask && this.rnd() < 0.24, q = this.pick(l); this.t = ask ? 3 + this.rnd() * 3 : 5 + this.rnd() * 9; this.ask = ask ? q : null; (ask ? q : m).a.talking = this.t - 0.6; m.look = this.eyes(q.a, this.one); for (const p of l) p.look = ask && p !== q && this.rnd() < 0.7 ? this.one : this.head;
  }
}

/** A student group at its table: they explain what they do, and passers-by stop, listen, and go on. */
class Stall extends Doing {
  readonly file = 'talk'; readonly few = 2; readonly many = 6; readonly room = 2.7; private wait = 6; private near: Agent[] = [];
  private readonly front: [number, number][] = [[0.15, 0.98], [-0.72, 1.08], [0.95, 1.12], [0.35, 1.85]];
  protected cast(n: number): Place[] { const l: Place[] = [{ x: 0.4, z: -0.78, yaw: 0, role: 1, must: true }]; if (n > 3) l.push({ x: -0.45, z: -0.84, yaw: 0, role: 1 }); for (let i = 0; l.length < n && i < 3; i++) l.push({ x: this.front[i][0], z: this.front[i][1], yaw: Math.PI + (this.rnd() - 0.5) * 0.3 }); return l; }
  protected override furnish(): void { this.put('clubtable', this.plan.colour ?? 0x14377d, 0, 0, 0); if (this.plan.most !== 3) this.put('popup', this.plan.colour ?? 0x14377d, 0, -0.35, 0); }
  protected override enter(q: Act): void { q.late = 25 + this.rnd() * 70; if (q.role) q.a.bag = ''; }   // that long they stay
  protected act(q: Act, dt: number): void { if (q.step === 1) { if (!this.go(q, dt, q.x, q.z, 1.25, 0.2)) return; q.step = 0; q.next = 0.5; } if (!q.role) { q.late -= dt; if (q.late < 0 && this.acts.length > this.few) { this.off(q); return; } } this.stand(q, dt, q.look ?? this.middle3, q.role ? ['host', 'talk3', 'idle', 'folded'] : ['listen', 'listen2', 'idle', 'folded', 'nod', 'talk3'], 10); }
  private get middle3(): Spot3 { const [x, z] = this.at(0, 0); this.mid.x = x; this.mid.z = z; this.mid.y = this.acts[0].a.y + 1.5; return this.mid; } private mid: Spot3 = { x: 0, y: 0, z: 0 };
  /** That was interesting; on they go. */
  override get lack(): boolean { return false; }
  private off(q: Act): void { this.acts.splice(this.acts.indexOf(q), 1); q.a.tour = null; q.a.goal = 0; this.h.sim.setOff(q.a); this.wait = 8 + this.rnd() * 14; }
  override frame(dt: number): void {
    this.chat(dt, this.acts.filter((q) => !q.step), ['talk', 'talk2', 'host', 'talk3'], ['listen', 'listen2', 'nod', 'laugh', 'folded', 'laugh2']); if ((this.wait -= dt) > 0) return; this.wait = 1.5; if (this.acts.length >= Math.min(this.many, this.plan.most ?? 9)) return;   // does somebody come by who has time?
    const s = this.h.sim, l = this.near; l.length = 0; s.within(this.plan.x, this.plan.z, 15, (a) => { if (a.mode === 'walk' && !a.group && !a.runner && !a.late && !a.hurry && !a.chair && !a.part && !a.tour && !a.held && !a.gone && a.shade === 1 && a.over === null) l.push(a); }); const free = this.front.filter(([x, z]) => { const [X, Z] = this.at(x, z); return !this.acts.some((q) => Math.hypot(q.x - X, q.z - Z) < 0.6); }); if (!l.length || !free.length) return;
    const a = this.pick(l), [x, z] = this.at(...free[0]), q = this.join(a, x, z, 0); q.step = 1; q.late = 25 + this.rnd() * 60; a.goal = 1e6; this.wait = 12 + this.rnd() * 16;
  }
}

/**
 * A coffee cart that stands there on dry days (tools/props/everyday.py, `carts`; the middle of the place is 1.3 m before it): somebody sells behind the counter, the others wait in line, and passers-by join them.
 * Whoever has had their turn goes on with a cup in the hand, or first stands aside with others and drinks.
 */
class Cafe extends Doing {
  readonly file = 'talk'; readonly few = 1; readonly many = 7; readonly room = 3; override readonly hardy = true; private wait = 3; private near: Agent[] = []; private mid: Spot3 = { x: 0, y: 0, z: 0 };
  /** The line, from the counter on. */ private readonly line: [number, number][] = [[0.1, -0.3], [0.32, 0.55], [0.05, 1.36], [0.36, 2.16]]; /** Where they drink. */ private readonly aside: [number, number][] = [[-1.65, 0], [-2.35, 0.9], [-1.25, 1.1]];
  protected cast(n: number): Place[] {
    const l: Place[] = [{ x: 0.05, z: -2.08, yaw: 0, role: 1, must: true }], w = Math.min(n - 1, 1 + Math.floor(this.rnd() * 3)), d = Math.min(n - 1 - w, Math.floor(this.rnd() * 4)); for (let i = 0; i < w; i++) l.push({ x: this.line[i][0], z: this.line[i][1], yaw: Math.PI + (this.rnd() - 0.5) * 0.3 });
    for (let i = 0; i < d; i++) { const [x, z] = this.aside[i]; l.push({ x, z, yaw: Math.atan2(-1.75 - x, 0.65 - z), role: 2 }); } return l;
  }
  protected override enter(q: Act): void { if (q.role === 2) { this.h.cups?.give(q.a); this.h.sim.snap(q.a, this.clip(q.a, 'drink')); q.late = 10 + this.rnd() * 55; q.next = 3 + this.rnd() * 8; } else q.late = 6 + this.rnd() * 12; if (q.role === 1) q.a.bag = ''; }
  /** They come and go: nobody is missing but whoever sells. */
  override get lack(): boolean { return false; }
  override whole(): boolean { return super.whole() && this.acts.some((q) => q.role === 1); }
  private row(): Act[] { return this.acts.filter((q) => !q.role); }
  protected act(q: Act, dt: number): void {
    if (q.role === 1) { const g = this.row()[0], busy = g !== undefined && !g.step; this.stand(q, dt, busy ? this.eyes(g.a, this.mid) : null, busy ? ['talk3', 'nod', 'idle', 'listen', 'talk'] : ['idle', 'wait', 'look', 'folded'], busy ? 5 : 9); return; }
    if (q.role === 3) { if (Math.hypot(q.x - q.a.x, q.z - q.a.z) < 0.9 || (q.late -= dt) < 0) this.on(q); else this.go(q, dt, q.x, q.z, 1.3); return; }
    if (q.step === 1) { if (!this.go(q, dt, q.x, q.z, 1.2, 0.14)) return; q.step = 0; q.next = 0.3; }
    if (q.role === 2) { q.late -= dt; if (q.late < 0) { this.off(q); return; } this.stand(q, dt, this.friend(q), q.a.b.name === 'drink' ? ['drink', 'sip'] : ['drink'], 9); return; }
    const l = this.row(), i = l.indexOf(q), [x, z] = this.at(...this.line[Math.min(i, 3)]); if (Math.hypot(x - q.x, z - q.z) > 0.2 && (q.own.y -= dt) < 0) { q.x = x; q.z = z; q.step = 1; return; }   // the line moves up, one after the other
    if (i > 0) { q.own.y = 0.4 + this.rnd() * 0.7; const [cx, cz] = this.at(0, -1.3); q.own.x = cx; q.own.z = cz; this.stand(q, dt, { x: cx, y: q.a.y + 1.4, z: cz }, ['idle', 'wait', 'text', 'idle', 'folded', 'look'], 10); return; }
    const s = this.acts.find((p) => p.role === 1); this.stand(q, dt, s ? this.eyes(s.a, q.own) : null, ['talk', 'idle', 'nod', 'listen'], 5); if ((q.late -= dt) > 0) return; this.h.cups?.give(q.a);
    let best = 0.45; if (this.rnd() > 0.4) for (const [ax, az] of this.aside) { const [X, Z] = this.at(ax, az), g = this.gap(q.a, X, Z); if (g > best) { best = g; q.x = X; q.z = Z; } } if (best === 0.45) { this.off(q); return; } q.role = 2; q.step = 1; q.late = 20 + this.rnd() * 55; q.look = null;
  }
  /** With whom they drink. */
  private friend(q: Act): Spot3 | null { const p = this.acts.filter((o) => o.role === 2 && o !== q && !o.step)[0]; return p ? this.eyes(p.a, q.own) : null; }
  /** On they go, but first out of here, where most room is left between the others: whoever turned round at the counter would walk into those who wait. */
  private off(q: Act): void {
    let best = 0.4; for (let i = 0; i < 15; i++) { const w = (i / 7 - 1) * 2.2, [X, Z] = this.at(Math.sin(w) * 3.9, Math.cos(w) * 3.9), g = Math.min(1, this.gap(q.a, X, Z)); if (g > best) { best = g; q.x = X; q.z = Z; } } if (best === 0.4) { this.on(q); return; } q.role = 3; q.step = 2; q.late = 6; q.look = null;
  }
  private on(q: Act): void { this.acts.splice(this.acts.indexOf(q), 1); q.a.tour = null; q.a.goal = 0; this.h.sim.setOff(q.a); }
  /** Metres left between the others, or the cart, and somebody who walks straight to X, Z; 0: something stands there. */
  private gap(a: Agent, X: number, Z: number): number {
    if (!this.way(a, X, Z)) return 0; const dx = X - a.x, dz = Z - a.z, l2 = dx * dx + dz * dz || 1; let m = 9; const by = (x: number, z: number, more: number): void => { const t = clamp(((x - a.x) * dx + (z - a.z) * dz) / l2, 0, 1); m = Math.min(m, Math.hypot(a.x + dx * t - x, a.z + dz * t - z) - more); };
    for (const p of this.acts) if (p.a !== a && p.role !== 3) { by(p.x, p.z, 0); by(p.a.x, p.a.z, 0); } for (const x of [-0.6, 0, 0.6]) by(...this.at(x, -1.35), 0.35); return m;
  }
  override frame(dt: number): void {
    const w = this.row(), first = w.length && !w[0].step ? w[0] : null; for (const q of this.acts) q.look = q.step ? null : q.role === 2 ? (q.a.b.name === 'sip' ? null : this.friend(q)) : q.role === 1 ? first && this.mid : q === first ? q.own : null;   // whoever sells and whoever buys look at each other
    const two = this.acts.filter((q) => q === first || (first && q.role === 1)), drink = this.acts.filter((q) => q.role === 2 && !q.step && q.a.b.name === 'drink'); for (const l of [two, drink]) if (l.length > 1 && l.every((q) => q.a.talking <= 0) && this.rnd() < dt * 0.8) this.pick(l).a.talking = 1 + this.rnd() * 2.5;   // a few words
    if ((this.wait -= dt) > 0) return; this.wait = 1.5; if (w.length >= this.line.length || this.acts.length >= Math.min(this.many, this.plan.most ?? 9)) return;   // does somebody come by who would like a coffee?
    const s = this.h.sim, l = this.near, [X, Z] = this.at(...this.line[w.length]), { plan: p } = this, fx = Math.sin(p.yaw), fz = Math.cos(p.yaw); l.length = 0;
    s.within(p.x, p.z, 15, (a) => { if (a.mode === 'walk' && !a.group && !a.runner && !a.late && !a.hurry && !a.chair && !a.part && !a.tour && !a.held && !a.gone && a.shade === 1 && a.over === null && (a.x - p.x) * fx + (a.z - p.z) * fz > -0.4 && !this.h.cups?.has(a) && this.gap(a, X, Z) > 0.5) l.push(a); });
    if (!l.length) return; const q = this.join(this.pick(l), X, Z, 0); q.step = 1; q.late = 7 + this.rnd() * 9; q.a.goal = 1e6; this.wait = 7 + this.rnd() * 14;
  }
  /** Can they walk straight there? */
  private way(a: Agent, X: number, Z: number): boolean { const n = Math.ceil(Math.hypot(X - a.x, Z - a.z) / 0.5); for (let i = 1; i <= n; i++) if (!this.h.sim.room(a.x + ((X - a.x) * i) / n, a.z + ((Z - a.z) * i) / n, 0.3)) return false; return true; }
}

/** Friends take a picture: they stand together and laugh, and one of them holds the phone. */
class Picture extends Doing {
  readonly file = 'talk'; readonly few = 3; readonly many = 6; readonly room = 3.3; override readonly hardy = true; private lens: Spot3 = { x: 0, y: 0, z: 0 };
  protected cast(n: number): Place[] { const l: Place[] = [{ x: 0.1, z: 2.9, yaw: Math.PI, role: 1, must: true }], m = n - 1; for (let i = 0; i < m; i++) { const x = (i - (m - 1) / 2) * 0.56; l.push({ x, z: Math.abs(x) * 0.22 + (i % 2) * -0.1, yaw: -x * 0.32 }); } return l; }
  private pose(t: number): boolean { return mod(t, 34) < 19; }
  protected override start(): void { this.t0 = this.h.sim.time - this.rnd() * 30; }
  protected override enter(q: Act): void { q.look = this.lens; }
  protected act(q: Act, dt: number): void {
    const on = this.pose(this.now), g = this.acts.find((p) => p.role); if (g) this.eyes(g.a, this.lens); if (q.role) { q.look = on ? null : q.look; const [x, z] = this.at(0, 0); if (on) { if (q.a.b.name !== 'photo') q.next = -1; this.stand(q, dt, { x, y: q.a.y + 1.5, z }, ['photo'], 60); } else { if (q.a.b.name === 'photo') q.next = -1; this.stand(q, dt, { x, y: q.a.y + 1.5, z }, ['laugh', 'talk', 'idle', 'nod'], 5); } return; }
    if (on && q.step !== 1) { q.step = 1; q.next = this.rnd() * 1.5; q.look = this.lens; } else if (!on) q.step = 0; if (this.h.sim.turnTo(q.a, q.yaw, dt, 0.35)) return; this.stand(q, dt, null, on ? ['idle', 'folded', 'wave', 'laugh', 'idle', 'cheer'] : ['laugh2', 'talk3', 'laugh', 'idle', 'talk'], on ? 6 : 8);
  }
  override frame(dt: number): void { if (!this.pose(this.now)) this.chat(dt, this.acts, ['talk', 'talk2', 'talk3'], ['laugh', 'laugh2', 'nod', 'listen']); }
}

/** Where.  Each place is level, lies off the ways and has been looked at; which hours, from what such places are used for on campus (docs/GAMEPLAY.md). */
export const PLANS: Plan[] = [
  // the Quadrangle, the terrace north of it, the lawn of the library
  { kind: 'toss', x: -50, z: 11, yaw: 1.09, from: 9.5, to: 18 },
  { kind: 'yoga', x: -47.2, z: -0.6, yaw: 2.1, from: 7.5, to: 11.4, colour: 0 },
  { kind: 'kick', x: -24, z: 1, yaw: 0, from: 9.8, to: 18.5, most: 5 },
  { kind: 'class', x: -4, z: -12, yaw: 1.9, from: 9, to: 16 },
  { kind: 'photo', x: -76, z: 50, yaw: 1.2, from: 9, to: 18.5 },
  { kind: 'toss', x: 36, z: -31, yaw: 0.6, from: 10, to: 18.5, most: 4 },
  { kind: 'salsa', x: -46, z: -71.5, yaw: 0, from: 10, to: 19 },
  { kind: 'photo', x: 117, z: -57, yaw: 2.6, from: 9.5, to: 18.5, most: 5 },
  // Asbury Circle, the walk before the Student Center, McDonough Field
  { kind: 'crew', x: 18, z: -200.5, yaw: Math.PI, from: 10, to: 19 },
  { kind: 'stall', x: 0, z: -279.5, yaw: -Math.PI / 2, from: 10, to: 15, colour: 0x14377d },
  { kind: 'stall', x: 0, z: -284.2, yaw: -Math.PI / 2, from: 10, to: 15, colour: 0x8a1f24, most: 5 },
  { kind: 'stall', x: 0, z: -288.8, yaw: -Math.PI / 2, from: 10, to: 15, colour: 0x3b6b57 },
  { kind: 'toss', x: 69, z: -338, yaw: 0.4, from: 10, to: 18.5, most: 4 },
  { kind: 'kick', x: -85, z: -365, yaw: 0, from: 9.5, to: 19 },
  { kind: 'toss', x: -68, z: -345, yaw: 1.1, from: 11, to: 18.5, most: 4 },
  { kind: 'yoga', x: -46, z: -332, yaw: -1.2, from: 15.5, to: 18.6, colour: 3, most: 8 },
  // the two coffee carts: Asbury Circle, McDonough Plaza
  { kind: 'cafe', x: 37.57, z: -182.85, yaw: Math.PI - 52 * RAD, from: 7.5, to: 17 },
  { kind: 'cafe', x: -6.7, z: -314.4, yaw: -Math.PI / 2, from: 7.5, to: 17 },
  // the soccer field, the Math & Science Center, the health sciences
  { kind: 'fit', x: -198, z: -200, yaw: 0, from: 7, to: 19 },
  { kind: 'kick', x: -198, z: -175, yaw: 0, from: 9.5, to: 19 },
  { kind: 'class', x: -264, z: 78, yaw: 2.6, from: 9, to: 16.5, most: 9 },
  { kind: 'yoga', x: 222, z: -309, yaw: 0.9, from: 9.5, to: 13.4, colour: 2, most: 8 },
  { kind: 'kick', x: 222, z: -308, yaw: 0, from: 14.1, to: 18.5, most: 5 },
  { kind: 'photo', x: 31.8, z: -771, yaw: -0.53, from: 9.5, to: 18, most: 5 },   // the round lawn of the School of Nursing, the school behind them
];
const MAKE: Record<string, (h: DoingsHost, p: Plan) => Doing> = { toss: (h, p) => new Toss(h, p), kick: (h, p) => new Kickabout(h, p), yoga: (h, p) => new Drill(h, p, YOGA), fit: (h, p) => new Drill(h, p, FITNESS), crew: (h, p) => new Drill(h, p, CREW), salsa: (h, p) => new Salsa(h, p), class: (h, p) => new Lesson(h, p), stall: (h, p) => new Stall(h, p), cafe: (h, p) => new Cafe(h, p), photo: (h, p) => new Picture(h, p) };
export const pastimes = (h: DoingsHost, l: readonly Plan[] = PLANS): Doing[] => l.map((p) => MAKE[p.kind](h, p));
