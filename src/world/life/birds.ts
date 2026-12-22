import type { GameEvents } from '../../core/types.ts';
import { G } from '../../render/globals.ts';
import { B, beat, BIRD_CHANNELS, BirdRig, type BirdMeta } from './birdrig.ts';
import type { LifeData, ModelMeta } from './data.ts';
import type { Herd } from './gpu.ts';
import { clamp, smooth, wrap, type Habitat } from './habitat.ts';
import { euler } from './rig.ts';

/** On the ground, on a bough or wall, in the air, or out of the picture. */
const GROUND = 0, PERCH = 1, AIR = 2, AWAY = 3, PI = Math.PI, TAU = PI * 2;
export type BirdName = 'robin' | 'cardinal' | 'jay' | 'crow' | 'pigeon' | 'hawk';
type Where = 'lawn' | 'paved' | 'tree';
type Act = 'stand' | 'go' | 'peck' | 'pull' | 'gulp' | 'preen' | 'shake' | 'call' | 'crouch' | 'settle';

/**
 * What sets the kinds apart. Lengths in metres, times in seconds. Runs and pauses of the robin after F. H. Heppner, The Condor 67 (1965);
 * wingbeats, speeds and distances are the usual figures of field guides, rounded, and tuned against films.
 */
interface Kind {
  gait: 'run' | 'walk' | 'hop'; /** speed on foot, one step */ pace: number; step: number; /** pitch and neck while going */ lean: number; crane: number;
  /** speed in the air, beats a second, half stroke, fold on the way up, sweep */ v: number; hz: number; amp: number; flex: number; sweep: number; /** beating for …, then resting for …; closed wings or open */ on: [number, number]; off: [number, number]; bound: boolean; climb: number; /** sideways pull in a turn, m/s² */ lat: number;
  /** distance that a walking, a running and a motionless visitor may come to */ fear: [number, number, number]; range: number; /** nearest and farthest place from the visitor */ ring: [number, number]; /** size of the group's ground */ spread: number; room: number; /** boughs it likes, height */ bough: [number, number]; likes: Record<Where, number>; /** height of longer flights */ high: number; /** shares of what it does on foot */ go: number; peck: number; leg: [number, number];
}
export const KINDS: Record<BirdName, Kind> = {
  robin: { gait: 'run', pace: 1.05, step: 0.085, lean: 0.36, crane: 0.12, v: 9.5, hz: 9.5, amp: 0.92, flex: 0.85, sweep: 0.10, on: [0.6, 1.3], off: [0.10, 0.2], bound: true, climb: 4, lat: 26, fear: [5.2, 8.5, 2.6], range: 55, ring: [7, 27], spread: 7, room: 1.3, bough: [2.5, 9], likes: { lawn: 0.86, paved: 0, tree: 0.14 }, high: 3.2, go: 0.5, peck: 0.24, leg: [0.4, 2.6] },
  cardinal: { gait: 'hop', pace: 1, step: 0.12, lean: 0.5, crane: 0.1, v: 7.5, hz: 13, amp: 0.95, flex: 0.95, sweep: 0.08, on: [0.35, 0.7], off: [0.12, 0.22], bound: true, climb: 3, lat: 24, fear: [6, 9, 3], range: 48, ring: [8, 24], spread: 5, room: 1, bough: [1.6, 6], likes: { lawn: 0.25, paved: 0, tree: 0.75 }, high: 3, go: 0.45, peck: 0.4, leg: [0.12, 0.6] },
  jay: { gait: 'hop', pace: 1, step: 0.21, lean: 0.45, crane: 0.12, v: 9, hz: 6.4, amp: 0.85, flex: 0.7, sweep: 0.10, on: [0.9, 1.8], off: [0.3, 0.7], bound: false, climb: 3.2, lat: 20, fear: [7, 11, 3.6], range: 65, ring: [9, 30], spread: 6, room: 1.4, bough: [2.5, 10], likes: { lawn: 0.3, paved: 0, tree: 0.7 }, high: 5, go: 0.45, peck: 0.35, leg: [0.2, 1.2] },
  crow: { gait: 'walk', pace: 0.5, step: 0.165, lean: 0.33, crane: 0.36, v: 10.5, hz: 4.3, amp: 0.80, flex: 0.62, sweep: 0.10, on: [4, 9], off: [0.6, 1.5], bound: false, climb: 2.8, lat: 14, fear: [9.5, 15, 5.5], range: 130, ring: [14, 42], spread: 9, room: 2, bough: [6, 16], likes: { lawn: 0.6, paved: 0.12, tree: 0.28 }, high: 13, go: 0.48, peck: 0.24, leg: [0.8, 4] },
  pigeon: { gait: 'walk', pace: 0.46, step: 0.092, lean: 0.27, crane: 0.80, v: 12.5, hz: 6.6, amp: 0.95, flex: 0.7, sweep: 0.14, on: [2.2, 4.5], off: [0.4, 1.1], bound: false, climb: 4.5, lat: 17, fear: [1.7, 4.6, 0.75], range: 90, ring: [7, 34], spread: 3.6, room: 0.45, bough: [4, 9], likes: { lawn: 0.08, paved: 0.92, tree: 0 }, high: 8, go: 0.5, peck: 0.36, leg: [0.25, 1.5] },
  hawk: { gait: 'walk', pace: 0.4, step: 0.2, lean: 0.8, crane: 0, v: 10.5, hz: 2.7, amp: 0.62, flex: 0.5, sweep: 0.05, on: [1.0, 1.5], off: [14, 34], bound: false, climb: 1.5, lat: 5, fear: [20, 30, 15], range: 330, ring: [35, 75], spread: 0, room: 1, bough: [9, 20], likes: { lawn: 0, paved: 0, tree: 1 }, high: 48, go: 0, peck: 0, leg: [1, 1] },
};
const NAMES = Object.keys(KINDS) as BirdName[];
const E = new Float64Array(9), O5 = new Float64Array(7), SW = new Float64Array(3), LIST: number[] = [], ease = (u: number): number => u * u * (3 - 2 * u), bump = (u: number): number => (u <= 0 || u >= 1 ? 0 : Math.sin(u * PI)), frac = (x: number): number => x - Math.floor(x);

/** The same movement of the boughs as in vegetation/sway.ts, per metre of amplitude. */
function sway(x: number, y: number, z: number): Float64Array {
  const w = G.uEmWind.value, t = G.uEmTime.value, u = x * w.x + z * w.y, v = -x * w.y + z * w.x, g = 0.5 + 0.5 * Math.sin(u * 0.045 - t * 0.8 + 1.7 * Math.sin(v * 0.031 + t * 0.19)), f = w.z * (0.45 + w.w * 1.7 * g * g), qx = x * 0.9, qy = y * 0.7, qz = z * 0.9, a = 0.85 + 0.85 * Math.sin(t * 1.5 + u * 0.06);
  SW[0] = f * (w.x * a + Math.sin(t * 2.1 + qx + qy * 0.5)); SW[1] = f * (-0.1 * a + 0.8 * Math.sin(t * 1.7 + qz + qx * 0.6)); SW[2] = f * (w.y * a + Math.sin(t * 2.5 + qz - qy * 0.4)); return SW;
}

/** Birds of one kind that keep together: where they are, and where they would go next. */
class Flock {
  readonly birds: Bird[] = []; x = 0; y = 0; z = 0; where: Where = 'lawn'; tree = -1; /** seconds until they move on by themselves */ timer = 0; here = false; private wait = 0;
  /** a place that was checked beforehand, so that a frightened flock leaves at once */ nx = 0; ny = 0; nz = 0; nwhere: Where = 'lawn'; ntree = -1; ready = false; /** height the way there needs */ high = 3; private stage = 0; private cx = 0; private cz = 0; private cw: Where = 'lawn'; private ct = -1; private cy = 0;
  constructor(readonly s: Birds, readonly name: BirdName, readonly k: Kind) {}

  /** Looks for the next place, one cheap question a frame. */
  seek(): void {
    const H = this.s.hab, k = this.k; if (this.ready) return;
    if (this.stage === 0) {
      const env = H.ctx.env, r = H.rnd() * (k.likes.lawn + k.likes.paved + k.likes.tree), snow = env.snowCover > 0.25; let w: Where = r < k.likes.tree ? 'tree' : r < k.likes.tree + k.likes.paved ? 'paved' : 'lawn'; if (w === 'lawn' && snow && this.name !== 'crow') w = 'tree';
      const ahead = H.speed > 0.3 ? Math.atan2(H.vx, H.vz) : Math.atan2(H.gx, H.gz), a = H.rnd() < 0.72 ? ahead + (H.rnd() + H.rnd() - 1) * 1.3 : H.rnd() * TAU, d = H.between(k.ring[0] + (H.speed > 0.3 ? 5 : 0), k.ring[1]), x = H.fx + Math.sin(a) * d, z = H.fz + Math.cos(a) * d; if (this.here && Math.hypot(x - this.x, z - this.z) < 9) return;
      this.cx = x; this.cz = z; this.cw = w; this.ct = -1; this.cy = H.height(x, z);
      if (w === 'tree') { const n = H.trunks.near(x, z, 9, LIST); if (!n) return; for (let i = 0; i < 4; i++) { const t = LIST[Math.floor(H.rnd() * n)]; if (H.trunks.h[t] > 5 && H.trunks.kind(t)?.perches) { this.ct = t; break; } } if (this.ct < 0) return; this.cx = H.trunks.x[this.ct]; this.cz = H.trunks.z[this.ct]; this.cy = H.trunks.y[this.ct]; }
      else { const good = (u: number, v: number): boolean => (w === 'lawn' ? H.soft(u, v) : H.paved(u, v)) && Math.abs(H.height(u, v) - this.cy) < 0.5; let n = 0; const q = w === 'lawn' ? 2.6 : 1.9; for (let i = 0; i < 4; i++) if (good(x + (i < 2 ? (i ? q : -q) : 0), z + (i > 1 ? (i > 2 ? q : -q) : 0))) n++; if (n < (w === 'lawn' ? 4 : 3) || !good(x, z)) return; if (w === 'paved' && H.trunks.near(x, z, 0.8, LIST)) return; }
      this.stage = 1; return;
    }
    if (this.stage === 1) { if (this.cw !== 'paved') { this.stage = 2; return; } if (!H.may()) return; const y = H.floor(this.cx, this.cz, this.cy + 2.2); if (Math.abs(y - this.cy) > 0.6) { this.stage = 0; return; } this.cy = y; this.stage = 2; return; }
    // the way there: low if nothing stands in between, otherwise over the roofs
    if (!this.here) { this.take(this.k.high); return; } if (!H.may()) return; const h = this.stage === 2 ? 2.4 : 15; if (!H.hits(this.x, this.y + h, this.z, this.cx, this.cy + h, this.cz)) { this.take(this.stage === 2 ? this.k.high : 17); return; } if (++this.stage > 3) this.stage = 0;
  }
  private take(high: number): void { this.nx = this.cx; this.ny = this.cy; this.nz = this.cz; this.nwhere = this.cw; this.ntree = this.ct; this.high = high; this.ready = true; this.stage = 0; }
  /** The checked place becomes the present one. */
  move(): boolean { if (!this.ready) return false; this.x = this.nx; this.y = this.ny; this.z = this.nz; this.where = this.nwhere; this.tree = this.ntree; this.ready = false; this.stage = 0; const H = this.s.hab; this.timer = this.where === 'tree' ? H.between(18, 60) : H.between(45, 150); return true; }

  update(dt: number, wanted: boolean): void {
    const H = this.s.hab, far = Math.hypot(this.x - H.fx, this.z - H.fz); if (this.name === 'hawk') { this.soar(dt, wanted); return; }
    if (wanted) this.seek();
    if (!this.here) { if (!wanted) { this.wait = H.between(2, 14); return; } if (!this.s.fresh && (this.wait -= dt) > 0) return; if (!this.ready || !this.move()) return; this.here = true; for (const b of this.birds) this.s.fresh ? b.place4test() : b.arrive(); return; }
    if (!wanted) { this.here = false; this.wait = H.between(5, 30); for (const b of this.birds) b.leave(); return; }
    this.timer -= dt; if ((this.timer < 0 || far > this.k.ring[1] + 22) && this.ready && (far > this.k.ring[1] + 22 || H.rnd() < dt)) { this.move(); this.scatter(1.6); }
  }
  /** Everybody goes to the present place of the flock, one after the other. */
  scatter(within: number): void { for (const b of this.birds) if (b.place !== AWAY) b.start(this.s.hab.rnd() * within + 0.05); }
  /** One was frightened: the others follow, the nearer the sooner. */
  alarm(x: number, z: number): void {
    const H = this.s.hab; if (!this.ready) { const a = Math.atan2(this.x - H.px, this.z - H.pz) + H.between(-0.5, 0.5); this.nx = this.x + Math.sin(a) * 30; this.nz = this.z + Math.cos(a) * 30; this.ny = H.height(this.nx, this.nz) + 9; this.nwhere = 'tree'; this.ntree = -1; this.high = 12; this.ready = true; }
    this.move(); const loose = this.k.spread > 6 ? 0.55 : 1; for (const b of this.birds) if (b.place === GROUND || b.place === PERCH) { const d = Math.hypot(b.x - x, b.z - z); if (H.rnd() < loose || d < 2.5) b.start(0.03 + d * 0.05 + H.rnd() * 0.13, true); }
  }
  private a = 0; private drift = 0;
  /** The hawk turns in rising air on fair days. */
  private soar(dt: number, wanted: boolean): void {
    const H = this.s.hab, b = this.birds[0]; if (!b) return; if (!this.here) { if (!wanted || (this.wait -= dt) > 0) return; this.here = true; const a = Math.atan2(H.gx, H.gz) + H.between(-0.8, 0.8), d = H.between(55, 90); this.x = H.fx + Math.sin(a) * d; this.z = H.fz + Math.cos(a) * d; this.y = H.fy + H.between(36, 58); this.a = H.rnd() * TAU; b.glide(this.x + Math.sin(this.a) * 32, this.y, this.z + Math.cos(this.a) * 32); this.timer = H.between(70, 160); }
    this.drift += dt * 0.05; const far = Math.hypot(this.x - H.fx, this.z - H.fz), pull = far > 95 ? 0.02 : 0; this.x += (Math.sin(this.drift) * 1.1 + (H.fx - this.x) * pull) * dt; this.z += (Math.cos(this.drift * 1.3) * 1.1 + (H.fz - this.z) * pull) * dt; if ((this.timer -= dt) < 0) { this.timer = H.between(35, 80); if (far < 120) H.call('hawk', 'chatter', b.x, b.y, b.z); }
    const r = 30 + 6 * Math.sin(this.drift * 2.1), w = this.k.v / r; this.a += w * dt; const y = this.y + 5 * Math.sin(this.drift * 1.7); b.circle(dt, this.x + Math.sin(this.a) * r, y, this.z + Math.cos(this.a) * r, this.a + PI / 2, Math.atan((this.k.v * w) / 9.8));
    if (!wanted) { b.away(); this.here = false; this.wait = 40; }
  }
}

export class Bird {
  place = AWAY; act: Act = 'stand'; private t = 0; private dur = 1; x = 0; y = 0; z = 0; /** yaw */ a = 0; readonly O = new Float64Array(3); readonly scale: number; readonly tone: number; private bold: number; readonly q = new Float32Array(BIRD_CHANNELS); readonly rig: BirdRig;
  // on foot
  private sx = 0; private sz = 0; private dx = 0; private dz = 1; private len = 0; private s = 0; private v = 0; private hopT = 0; private hop0 = 0; private hop1 = 0; private dy0 = 0; private dy1 = 0; private rise = 0; private ph = 0; private quick = 1;
  /** per foot: place, start of the step, progress (−1 = planted), yaw */ private F = new Float64Array(16); private known = false; slip = 0;
  // posture: springs for pitch, height, neck, tail pitch, tail width, roll
  private p = new Float64Array(6); private pv = new Float64Array(6); private erect = 0; private side = 1; private pecks = 1; private puff = 0; private worm = 0;
  // the head keeps still in the world and jumps from one view to the next
  private hy = 0; private hp = 0; private hr = 0; private ty = 0; private tp = 0; private tr = 0; private gazeT = 0; private bob = 0;
  // in the air
  vx = 0; vy = 0; vz = 0; private gx = 0; private gy = 0; private gz = 0; private onto = GROUND; private sw = 0; private gsw = 0; private air = 0; private beatT = 0; private flapOn = true; private flapT = 1; private amp = 0; private fold = 1; private bank = 0; private pitch = 0; private d0 = 0; private y0 = 0; private high = 3; private landT = -1; private landD = 1; private L = new Float64Array(6); private ga = NaN; private leaving = false; private delay = -1; private scared = false; private shove = 0; private along = 0; private fa = 0;
  /** seconds without any change, for the test */ rigid = 0; private seen = false;

  constructor(readonly f: Flock, readonly id: number, readonly slot: number) { const r = f.s.hab.rnd; this.rig = f.s.rigs[f.name]; this.scale = 0.95 + 0.1 * r(); this.tone = 0.9 + 0.18 * r(); this.bold = 0.8 + 0.4 * r(); this.beatT = r(); this.side = r() < 0.5 ? -1 : 1; }
  state4test(): string { return `${this.f.name} ${this.act} place ${this.place} t ${this.t.toFixed(1)} of ${this.dur.toFixed(1)}`; }
  distance(): number { const H = this.f.s.hab; return Math.hypot(this.x - H.px, (this.y - H.py) * 0.6, this.z - H.pz); }

  // ---- choosing what to do ---------------------------------------------------------------------------------------------
  private begin(act: Act, dur: number): void { this.act = act; this.t = 0; this.dur = dur; this.rigid = 0; }
  private next(): void {
    const H = this.f.s.hab, k = this.f.k, n = this.f.name, r = H.rnd(), calm = this.distance() > k.fear[0] * 1.7;
    if (this.act === 'go' || this.act === 'settle') { this.erect = n === 'robin' ? 1 : 0.4; this.begin('stand', n === 'robin' ? H.between(1.2, 5.5) : n === 'pigeon' ? H.between(0.1, 0.7) : H.between(0.4, 2.2)); if (n === 'pigeon' && r < 0.6) this.peck(1 + Math.floor(H.rnd() * 4)); return; }
    if (this.act === 'pull') { this.begin('gulp', 0.9); return; }
    this.erect = Math.max(0, this.erect - 0.5);
    if (this.place === PERCH) {
      if (r < 0.16) { this.side = H.rnd() < 0.5 ? -1 : 1; this.begin('preen', H.between(1.5, 4)); } else if (r < 0.32 && calm && H.day > 0.3 && H.rain < 0.3) { const song = n === 'robin' || n === 'cardinal'; this.sing(song ? 'song' : 'chatter'); }
      else if (r < 0.40) this.begin('shake', 0.55); else if (r < 0.52) { this.ga = this.a + PI + H.between(-0.3, 0.3); this.begin('stand', 0.6); } else if (r < 0.60 && this.f.where === 'tree' && this.spot()) this.start(0.1); else this.begin('stand', H.between(0.8, 4)); return;
    }
    if (r < k.go && this.stroll()) return; if (r < k.go + k.peck) { this.peck(n === 'pigeon' ? 1 + Math.floor(H.rnd() * 4) : H.rnd() < 0.3 ? 2 : 1); return; }
    if (r > 0.97) { this.begin('shake', 0.55); return; } if (r > 0.92) { this.side = H.rnd() < 0.5 ? -1 : 1; this.begin('preen', H.between(1.2, 3.2)); return; } if (r > 0.88 && n === 'crow' && calm) { this.sing('chatter'); return; }
    this.erect = H.rnd() < 0.4 ? 1 : this.erect; this.begin('stand', n === 'robin' ? H.between(1, 5) : H.between(0.5, 2.6));
  }
  private peck(n: number): void { this.pecks = n; this.begin('peck', n * (this.f.name === 'crow' ? 0.42 : 0.3) + 0.08); }
  private sing(what: GameEvents['life:call']['what']): void { const n = this.f.name, H = this.f.s.hab; this.pecks = n === 'crow' ? 2 + Math.floor(H.rnd() * 3) : 1; if (n === 'pigeon' || !H.call(n, what, this.x, this.y + 0.1, this.z)) { this.begin('stand', 1); return; } this.begin('call', n === 'crow' ? this.pecks * 0.62 : H.between(1.8, 3.2)); }
  /** Picks a point nearby on the same kind of ground and sets off. */
  private stroll(away = 0): boolean {
    const H = this.f.s.hab, k = this.f.k, f = this.f; if (!H.may()) return false; const lawn = f.where === 'lawn', d = away || H.between(k.leg[0], k.leg[1]); let a = away ? Math.atan2(this.x - H.px, this.z - H.pz) + H.between(-0.9, 0.9) : this.a + (H.rnd() + H.rnd() - 1) * 2.2; if (!away && Math.hypot(this.x - f.x, this.z - f.z) > k.spread) a = Math.atan2(f.x - this.x, f.z - this.z) + H.between(-0.5, 0.5);
    const x = this.x + Math.sin(a) * d, z = this.z + Math.cos(a) * d; if (!(lawn ? H.soft(x, z) : H.paved(x, z)) || Math.abs(H.height(x, z) - H.height(this.x, this.z)) > 0.35 * d + 0.05 || H.trunks.near(x, z, 1.1, LIST) || !this.clear(x, z, k.room * 0.6) || (!away && Math.hypot(x - H.px, z - H.pz) < k.fear[0] + 0.3)) return false;
    if (d > 0.35 && H.blocked(this.x, this.z, x, z, 0.1) < Infinity) return false; let dy = this.dy1; if (!lawn) { if (!H.may()) return false; const y = H.floor(x, z, this.y + 0.35); if (Math.abs(y - this.y) > 0.12 + 0.12 * d) return false; dy = y - H.height(x, z); }
    this.sx = this.x; this.sz = this.z; this.dx = Math.sin(a); this.dz = Math.cos(a); this.len = d; this.s = 0; this.v = 0; this.ph = 0; this.hopT = 0; this.hop0 = this.hop1 = 0; this.dy0 = this.dy1; this.dy1 = dy; this.quick = away ? 1.7 : 1; this.begin('go', 9); return true;
  }
  private clear(x: number, z: number, r: number): boolean { for (const b of this.f.birds) if (b !== this && b.place !== AWAY) { const u = b.place === AIR ? b.gx : b.act === 'go' ? b.sx + b.dx * b.len : b.x, w = b.place === AIR ? b.gz : b.act === 'go' ? b.sz + b.dz * b.len : b.z; if ((u - x) ** 2 + (w - z) ** 2 < r * r) return false; } return true; }

  // ---- on foot ---------------------------------------------------------------------------------------------------------
  private walk(dt: number): void {
    const H = this.f.s.hab, k = this.f.k, want = Math.atan2(this.dx, this.dz), err = wrap(want - this.a); this.a = wrap(this.a + clamp(err, -15 * dt, 15 * dt)); if (Math.abs(err) > 0.7) return; const left = this.len - this.s;
    if (k.gait === 'hop') {
      const T = 0.17 + k.step * 0.35; this.hopT += dt; if (this.hopT >= T) { if (left < 0.01) { this.stop(); return; } if (this.hopT >= T) { this.hopT = this.hopT < T + 0.4 ? 0 : 0; this.hop0 = this.s; const n = Math.max(1, Math.round(left / (k.step * this.quick))); this.hop1 = this.s + left / n; } }
      if (this.hop1 === 0) { this.hop1 = this.len / Math.max(1, Math.round(this.len / (k.step * this.quick))); this.hop0 = 0; } const u = clamp((this.hopT / T - 0.12) / 0.62, 0, 1); this.s = this.hop0 + (this.hop1 - this.hop0) * u; this.rise = 4 * u * (1 - u) * k.step * 0.30; this.ph = u;
    } else { const top = k.pace * this.quick, acc = top / 0.13; this.v = Math.min(this.v + acc * dt, top, Math.sqrt(2 * acc * Math.max(0, left)) + 0.05); this.s = Math.min(this.len, this.s + this.v * dt); this.ph = this.s / (2 * k.step * (1 + 0.35 * (this.quick - 1))); if (this.s >= this.len - 1e-4) { this.stop(); } }
    this.x = this.sx + this.dx * this.s; this.z = this.sz + this.dz * this.s; this.y = H.height(this.x, this.z) + this.dy0 + (this.dy1 - this.dy0) * (this.s / this.len);
  }
  private stop(): void { this.v = 0; this.rise = 0; this.next(); }

  // ---- in the air ------------------------------------------------------------------------------------------------------
  /** Sets off after a moment; the place of the flock tells where to. */
  start(delay: number, scared = false): void { if (this.place === AIR || this.place === AWAY) { if (this.place === AIR && this.landT < 0) this.spot(); return; } if (this.delay < 0 || scared) { this.delay = delay; this.scared = scared; } }
  /** A place of its own at the place of the flock. */
  private spot(): boolean {
    const H = this.f.s.hab, f = this.f, k = f.k;
    if (f.where === 'tree') {
      if (f.tree < 0) { this.goal(f.x + H.between(-3, 3), f.y, f.z + H.between(-3, 3), GROUND, 0, NaN); this.leaving = false; return true; }
      for (let i = 0; i < 14; i++) if (H.trunks.bough(f.tree, Math.floor(H.rnd() * 60), O5) && O5[6] > k.bough[0] && O5[6] < k.bough[1] + i * 0.4 && this.clear(O5[0], O5[2], 0.35)) { const side = H.rnd() < 0.5 ? 1 : -1, amp = O5[5]; this.goal(O5[0], O5[1], O5[2], PERCH, amp, Math.atan2(-O5[4] * side, O5[3] * side)); return true; }
    }
    for (let i = 0; i < 12; i++) { const a = H.rnd() * TAU, r = Math.sqrt(H.rnd()) * k.spread * 0.8 + i * 0.1, x = f.x + Math.sin(a) * r, z = f.z + Math.cos(a) * r; if (i < 11 && (!(f.where === 'paved' ? H.paved(x, z) : H.soft(x, z)) || H.trunks.near(x, z, 1.2, LIST) || !this.clear(x, z, k.room) || Math.abs(H.height(x, z) - f.y) > 1.2)) continue; this.goal(x, H.height(x, z) + (f.where === 'paved' ? f.y - H.height(f.x, f.z) : 0), z, GROUND, 0, NaN); return true; }
    return false;
  }
  private goal(x: number, y: number, z: number, onto: number, amp: number, yaw: number): void { this.gx = x; this.gy = y; this.gz = z; this.onto = onto; this.gsw = amp; this.ga = yaw; this.d0 = Math.hypot(x - this.x, z - this.z); this.y0 = this.y; this.high = Math.min(this.f.high, 1.2 + this.d0 * 0.3); this.leaving = false; }
  private jump(): void {
    const H = this.f.s.hab, k = this.f.k, n = this.f.name; if (!this.spot()) { this.delay = 0.5; return; } this.place = AIR; this.air = 0; this.landT = -1; this.fold = 1; this.flapOn = true; this.flapT = H.between(0.7, 1.4) + 0.4; this.beatT = 0.96; this.amp = 0; this.d0 = Math.hypot(this.gx - this.x, this.gz - this.z);
    let a = Math.atan2(this.gx - this.x, this.gz - this.z); if (this.scared) { const b = Math.atan2(this.x - H.px, this.z - H.pz), e = wrap(a - b); a = b + clamp(e, -1.1, 1.1); } const turn = wrap(a - this.a); a = this.a + clamp(turn, -1.9, 1.9); const h = this.scared ? 2.5 : 1.9; this.vx = Math.sin(a) * h; this.vz = Math.cos(a) * h; this.vy = this.scared ? 2.7 : 2.0; this.v = 0; this.rise = 0;
    if (this.scared && H.rnd() < 0.5) H.call(n, n === 'pigeon' ? 'flutter' : 'chatter', this.x, this.y + 0.3, this.z); void k;
  }
  private steer(dt: number): void {
    const H = this.f.s.hab, k = this.f.k; this.air += dt; let dx = this.gx - this.x, dz = this.gz - this.z, d = Math.hypot(dx, dz); const sp = Math.hypot(this.vx, this.vz) || 0.01, dir = Math.atan2(this.vx, this.vz), full = k.v * (this.scared && this.air < 3 ? 1.12 : 1);
    if (this.leaving && (d < 6 || Math.hypot(this.x - H.fx, this.z - H.fz) > k.range + 8)) { this.away(); return; }
    let err = wrap(Math.atan2(dx, dz) - dir); if (d < 5 && Math.abs(err) > 1.4) err = 0; // passed it: fly on a little, then come round
    const w = (k.lat * Math.min(1, 0.35 + this.air)) / Math.max(sp, 2.5), rate = clamp(err * 3.2 + this.shove, -w, w), nd = dir + rate * dt, tight = Math.abs(err) > 0.9 && d < 14 ? 0.62 : 1; let ns = sp + clamp(full * tight - sp, -9 * dt, 10 * dt);
    this.bank += (-Math.atan((rate * sp) / 9.8) * 0.85 - this.bank) * (1 - Math.exp(-dt * 9));
    // height: up from the start, along at a height that fits the distance, down to the goal
    const ground = H.height(this.x, this.z), top = Math.max(this.gy, ground) + this.high, gone = Math.max(0, this.d0 - d), yd = Math.max(Math.min(top, this.gy + 0.5 + d * 0.42, this.y0 + 1 + Math.max(gone, this.air * 5) * 0.75), ground + 0.9), vyd = clamp((yd - this.y) * 1.7, -4.5, k.climb);
    // rests between beats: small birds close their wings and drop a little, larger ones glide
    if ((this.flapT -= dt) < 0) { this.flapOn = !this.flapOn || vyd > 1.4; const r = this.flapOn ? k.on : k.off; this.flapT = H.between(r[0], r[1]); } const rest = !this.flapOn && this.air > 0.8; if (rest && k.bound) this.vy -= 6.5 * dt; else this.vy += clamp(vyd - this.vy, -16 * dt, 13 * dt);
    this.vx = Math.sin(nd) * ns; this.vz = Math.cos(nd) * ns; this.x += this.vx * dt; this.y += this.vy * dt; this.z += this.vz * dt; if (this.y < ground + 0.05) { this.y = ground + 0.05; this.vy = Math.max(0.5, this.vy); }
    this.a = wrap(this.a + clamp(wrap(nd - this.a), -13 * dt, 13 * dt)); if ((this.id + H.frame) % 6 === 0) this.avoid(sp);
    // the last metres
    dx = this.gx - this.x; dz = this.gz - this.z; d = Math.hypot(dx, dz, this.gy - this.y); ns = Math.hypot(this.vx, this.vz); if (!this.leaving && this.air > 0.35 && d < (ns * ns) / 17 + 0.9 && Math.abs(wrap(Math.atan2(dx, dz) - nd)) < 0.8) { this.landT = 0; this.landD = clamp((2.05 * d) / (ns + 0.9), 0.28, 1.5); const L = this.L; L[0] = this.x; L[1] = this.y; L[2] = this.z; L[3] = this.vx; L[4] = this.vy; L[5] = this.vz; if (this.onto === GROUND && this.f.where === 'paved' && H.may()) { const y = H.floor(this.gx, this.gz, this.gy + 0.8); if (Math.abs(y - this.gy) < 0.7) this.gy = y; } }
  }
  /** Turns away from trunks that stand in the way of a low flight. */
  private avoid(sp: number): void {
    const H = this.f.s.hab, T = H.trunks, ux = this.vx / sp, uz = this.vz / sp; this.shove = 0; T.near(this.x + ux * 3.2, this.z + uz * 3.2, 3.2, LIST); for (const i of LIST) { if (this.y > T.y[i] + Math.max(3, T.bare[i])) continue; const ox = T.x[i] - this.x, oz = T.z[i] - this.z, f = ox * ux + oz * uz, l = ox * uz - oz * ux, r = T.girth[i] + 0.35 + this.rig.m.semi; if (f > 0 && Math.abs(l) < r) this.shove = l > 0 ? -4 : 4; }
  }
  private land(dt: number): void {
    const L = this.L, T = this.landD, H = this.f.s.hab; this.landT += dt; this.air += dt; const u = Math.min(1, this.landT / T), u2 = u * u, u3 = u2 * u, h00 = 2 * u3 - 3 * u2 + 1, h10 = (u3 - 2 * u2 + u) * T, h01 = 3 * u2 - 2 * u3, h11 = (u3 - u2) * T, l = Math.hypot(this.gx - L[0], this.gz - L[2]) || 1, ex = ((this.gx - L[0]) / l) * 0.8, ez = ((this.gz - L[2]) / l) * 0.8, ey = this.onto === PERCH ? 0.7 : -0.5, x = this.x, y = this.y, z = this.z;
    this.x = h00 * L[0] + h10 * L[3] + h01 * this.gx + h11 * ex; this.y = h00 * L[1] + h10 * L[4] + h01 * this.gy + h11 * ey; this.z = h00 * L[2] + h10 * L[5] + h01 * this.gz + h11 * ez; if (dt > 0) { this.vx = (this.x - x) / dt; this.vy = (this.y - y) / dt; this.vz = (this.z - z) / dt; } if (this.onto === GROUND) this.y = Math.max(this.y, H.height(this.x, this.z) + (u < 1 ? 0.004 : 0));
    const dir = Number.isNaN(this.ga) ? Math.atan2(ex, ez) : u > 0.45 ? this.ga : Math.atan2(ex, ez); this.a = wrap(this.a + clamp(wrap(dir - this.a), -11 * dt, 11 * dt)); this.bank *= Math.exp(-dt * 7);
    if (u >= 1) { this.x = this.gx; this.y = this.gy; this.z = this.gz; this.place = this.onto; this.sw = this.gsw; this.landT = -1; this.dy1 = this.onto === GROUND ? this.gy - H.height(this.x, this.z) : 0; this.dy0 = this.dy1; this.scared = false; this.pv[1] = -0.3; this.plant(); this.begin('settle', 0.36); if (this.onto === GROUND && this.f.where === 'tree') { this.f.timer = Math.min(this.f.timer, 6); } }
  }
  /** Both feet stand where they belong. */
  private plant(): void { const tr = this.rig.track * this.scale, ca = Math.cos(this.a), sa = Math.sin(this.a), F = this.F; for (let i = 0; i < 2; i++) { const o = i * 8, m = i ? -1 : 1; F[o] = this.x + ca * tr * m + sa * 0.004; F[o + 1] = this.y; F[o + 2] = this.z - sa * tr * m + ca * 0.004; F[o + 6] = -1; F[o + 7] = this.a; this.wasOn[i] = 0; } }
  // the manager moves whole birds
  /** Puts it on its place without a flight: when a visit begins. */
  place4test(): void { this.x = this.f.x; this.z = this.f.z; if (!this.spot()) return; this.x = this.gx; this.y = this.gy; this.z = this.gz; this.place = this.onto; this.sw = this.gsw; this.a = Number.isNaN(this.ga) ? this.f.s.hab.rnd() * TAU : this.ga; this.dy0 = this.dy1 = this.onto === GROUND ? this.gy - this.f.s.hab.height(this.x, this.z) : 0; this.fold = 1; this.delay = -1; this.known = false; this.begin('stand', this.f.s.hab.rnd() * 2); if (this.distance() < this.f.k.fear[0]) this.place = AWAY; }
  /** Comes in from afar. */
  arrive(): void { const H = this.f.s.hab, k = this.f.k; this.place = AIR; const a = Math.atan2(this.f.x - H.fx, this.f.z - H.fz) + H.between(-1, 1), d = Math.min(k.range, 75) + H.rnd() * 14; this.x = H.fx + Math.sin(a) * d; this.z = H.fz + Math.cos(a) * d; this.y = H.height(this.x, this.z) + 14 + H.rnd() * 5; if (!this.spot()) { this.place = AWAY; return; } this.high = 12; this.y0 = this.y + 20; const g = Math.atan2(this.gx - this.x, this.gz - this.z); this.vx = Math.sin(g) * k.v; this.vz = Math.cos(g) * k.v; this.vy = 0; this.a = g; this.fold = 0; this.amp = k.amp * 0.8; this.air = 2; this.landT = -1; this.scared = false; }
  leave(): void { if (this.place === AWAY) return; const H = this.f.s.hab, go = (): void => { const a = H.rnd() * TAU; this.goal(this.x + Math.sin(a) * 170, this.y + 16, this.z + Math.cos(a) * 170, GROUND, 0, NaN); this.high = 17; this.leaving = true; }; if (this.place === AIR) { this.landT = -1; go(); } else { const s = this.spot; this.delay = H.rnd() * 2.5; this.scared = false; void s; this.out = true; } }
  private out = false;
  away(): void { this.place = AWAY; this.leaving = false; this.out = false; this.known = false; }
  /** The hawk: its course is given, only wings and tail are its own. */
  glide(x: number, y: number, z: number): void { this.place = AIR; this.x = x; this.y = y; this.z = z; this.fold = 0; this.flapOn = false; this.flapT = this.f.s.hab.between(6, 20); this.landT = -1; this.air = 5; }
  circle(dt: number, x: number, y: number, z: number, yaw: number, bank: number): void { if (dt > 0) { this.vx = (x - this.x) / dt; this.vz = (z - this.z) / dt; } this.vy = 0; this.x = x; this.y = y; this.z = z; this.a = wrap(yaw); this.bank = -bank; this.air += dt; const k = this.f.k; if ((this.flapT -= dt) < 0) { this.flapOn = !this.flapOn; const r = this.flapOn ? k.on : k.off; this.flapT = this.f.s.hab.between(r[0], r[1]); } this.wings(dt); }
  private wings(dt: number): void {
    const k = this.f.k, landing = this.landT >= 0, on = this.flapOn || landing || this.air < 0.7, hard = landing ? 1.12 : this.air < 0.9 ? 1.28 : clamp(0.86 + this.vy * 0.07, 0.8, 1.2); const want = on ? k.amp * (landing ? 1.05 : hard) : 0; this.amp += (want - this.amp) * (1 - Math.exp(-dt * (this.air < 0.3 ? 60 : on ? 16 : 9)));
    this.beatT += dt * k.hz * (this.air < 0.9 || landing ? 1.22 : 1) * (this.amp > 0.04 || on ? 1 : 0); const shut = !on && k.bound ? 1 : 0; this.fold += (shut - this.fold) * (1 - Math.exp(-dt * (this.fold > 0.5 && !shut ? 45 : 26)));
  }

  // ---- each frame ------------------------------------------------------------------------------------------------------
  update(dt: number): void {
    const H = this.f.s.hab, k = this.f.k; if (this.place === AWAY || this.f.name === 'hawk') return; this.t += dt; this.rigid += dt;
    if (this.place === AIR) { this.rigid = 0; if (this.landT >= 0) this.land(dt); else this.steer(dt); if ((this.place as number) === AIR) this.wings(dt); return; }
    // fear: how near may the visitor come?
    const d = this.distance(), run = H.speed > 2.6, tame = clamp((H.still - 2) / 9, 0, 1), limit = (run ? k.fear[1] : k.fear[0] + (k.fear[2] - k.fear[0]) * tame) * this.bold * (H.sitting ? 0.8 : 1) * (this.place === PERCH ? 0.75 : 1);
    if (this.delay < 0 && d < limit && this.act !== 'crouch') { const f = this.f; if (f.name === 'pigeon' && !run && d > limit * 0.62 && this.place === GROUND) { if (this.act !== 'go' || this.quick < 1.5) { if (!this.stroll(H.between(0.7, 1.4))) this.erect = 1; } } else { f.alarm(this.x, this.z); this.start(0.02, true); } }
    else if (d < limit * 1.55 && this.act === 'stand') { this.erect = 1; if (H.still < 2 && f0(this.f.name)) this.dur = Math.max(this.dur, this.t + 0.3); }
    if (this.delay >= 0 && (this.delay -= dt) < 0) { this.delay = -1; if (this.act !== 'crouch') { if (this.act === 'go') { this.v = 0; this.rise = 0; } this.begin('crouch', this.scared ? 0.06 : 0.17); } }
    if (this.act === 'crouch') { if (this.t >= this.dur) { if (this.out) { this.out = false; this.jump(); this.leave(); } else this.jump(); } return; }
    if (this.act === 'settle') { this.fold += (1 - this.fold) * (1 - Math.exp(-dt * 17)); this.amp *= Math.exp(-dt * 14); this.beatT += dt * k.hz; }
    if (this.act === 'go') this.walk(dt); else if (this.t >= this.dur) this.next();
    if (this.place === PERCH && !Number.isNaN(this.ga)) this.a = wrap(this.a + clamp(wrap(this.ga - this.a), -12 * dt, 12 * dt));
  }

  /** Second-order spring: quick, with a touch of overshoot. */
  private spring(i: number, to: number, w: number, z: number, dt: number): number { const n = dt > 0.02 ? 2 : 1, h = Math.min(dt, 0.06) / n; for (let k = 0; k < n; k++) { this.pv[i] += ((to - this.p[i]) * w * w - 2 * z * w * this.pv[i]) * h; this.p[i] += this.pv[i] * h; } return this.p[i]; }
  private gaze(dt: number): void {
    const H = this.f.s.hab, n = this.f.name; if ((this.gazeT -= dt) < 0) {
      this.gazeT = n === 'pigeon' ? H.between(0.3, 0.9) : H.between(0.28, 1.5); this.rigid = 0; const r = H.rnd(), watch = this.distance() < this.f.k.fear[0] * 2.2 && r < 0.6; if (watch) { const b = Math.atan2(H.px - this.x, H.pz - this.z), e = wrap(b - this.a); this.ty = this.a + clamp(Math.abs(e) > 1.1 ? e - Math.sign(e) * 0.9 : e + 0.9 * this.side, -1.7, 1.7); this.tp = 0.05; this.tr = 0; }
      else { this.ty = this.a + (H.rnd() + H.rnd() - 1) * 1.35; this.tp = H.between(-0.12, 0.18); const cock = n === 'robin' && this.act === 'stand' && r > 0.72; this.tr = cock ? this.side * 0.5 : 0; if (cock) { this.tp = -0.32; this.ty = this.a + this.side * 0.9; this.side = -this.side; } }
    }
    const k = 1 - Math.exp(-dt * 38); this.hy += wrap(this.ty - this.hy) * k; this.hp += (this.tp - this.hp) * k; this.hr += (this.tr - this.hr) * k;
  }

  /** Pose of this frame; feet on the ground stay where they are in the world. */
  pose(dt: number): void {
    const { q, rig: g, f, scale: sc } = this, H = f.s.hab, m = g.m, k = f.k, O = this.O, act = this.act, ca = Math.cos(this.a), sa = Math.sin(this.a), t = this.t; O[0] = this.x; O[1] = this.y; O[2] = this.z; let P = g.pitch, N = g.pitch + g.neck, Y = g.tall, T = 0.03, W = m.folded, R = 0, dip = 0, NZ = 0, NY = 0, HP = this.hp, HW = clamp(wrap(this.hy - this.a), -2.3, 2.3), HR = this.hr, prop = 0, pf = 0, droop = 0; const air = this.place === AIR;
    if (this.place === PERCH && this.sw > 0) { const s = sway(this.gx, this.gy, this.gz); O[0] += s[0] * this.sw; O[1] += s[1] * this.sw; O[2] += s[2] * this.sw; }
    if (!this.known) { this.p[0] = air ? 0.15 : P; this.p[1] = Y; this.p[2] = N; this.p[3] = T; this.p[4] = W; this.p[5] = 0; this.pv.fill(0); this.hy = this.ty = this.a; }
    this.gaze(dt); q.fill(0); q[B.LEGS] = 1; q[B.SPAN] = 1;
    if (air) {
      const land = this.landT >= 0 ? smooth(this.landT / this.landD) : 0, sp = Math.hypot(this.vx, this.vz), climb = Math.atan2(this.vy, Math.max(sp, 2)), slow = smooth(1 - sp / (k.v * 0.7)); P = 0.09 + climb * 0.45 * (1 - land) + slow * 0.36 + land * (this.landT / this.landD < 0.93 ? 0.62 : 0.3); N = P * 0.55 + 0.02; T = 0.02 + land * 0.5 + slow * 0.12; W = land > 0.05 ? 0.45 + land * 0.9 : f.name === 'hawk' ? 1.12 : 0.42 + slow * 0.4 + Math.abs(this.bank) * 0.25; R = this.bank; HP = climb * 0.3 - land * 0.25; HW = clamp(-this.bank * 0.35, -0.5, 0.5); HR = this.bank * 0.25;
      const legs = this.air < 0.42 ? 1 - smooth((this.air - 0.2) / 0.2) : 0; q[B.LEGS] = Math.max(legs, smooth(land * 3 - 0.6));
    } else if (act === 'go') { P = k.lean; N = k.lean + k.crane; if (k.gait === 'hop') { P += 0.10 * Math.cos(this.ph * PI) * (this.rise > 0 ? 1 : 0); Y += this.rise; } else if (f.name === 'crow') { const c = Math.sin(this.ph * TAU); R = c * 0.085; q[B.W] = c * 0.05; Y -= Math.abs(Math.cos(this.ph * TAU)) * 0.004; } if (k.gait !== 'hop' && this.v > 0.05) this.hy = this.ty = this.a + (this.hy - this.a) * Math.exp(-dt * 4); T -= k.gait === 'run' ? 0.08 : 0; }
    else { const e = this.erect; P += e * 0.13; N += e * 0.16; Y += e * g.leg * 0.05; }
    // pigeons and crows hold the head still while the body goes on, then throw it forward
    if (f.name === 'pigeon' || f.name === 'crow') { const go = act === 'go' && this.v > 0.12 ? 1 : 0; this.bob += (go - this.bob) * (1 - Math.exp(-dt * 12)); if (this.bob > 0.01) { const u = frac(this.ph * 2 + 0.15), a = k.step * (f.name === 'pigeon' ? 0.36 : 0.16); NZ += this.bob * a * (u < 0.34 ? -1 + 2 * ease(u / 0.34) : 1 - (2 * (u - 0.34)) / 0.66); } }
    if (act === 'peck' && !air) { const T1 = f.name === 'crow' ? 0.42 : 0.3, u = t / T1, i = Math.floor(u), x = u - i; dip = i < this.pecks ? clamp(x < 0.36 ? ease(x / 0.36) : x < 0.56 ? 1 : 1 - ease((x - 0.56) / 0.44), i > 0 ? 0.35 : 0, 1) : 0; if (i >= this.pecks - 1 && x > 0.5 && f.name === 'robin' && this.pecks === 1 && this.f.where === 'lawn' && this.id % 3 !== Math.floor(H.now / 7) % 3) { this.begin('pull', H.between(0.9, 1.9)); dip = 1; } }
    if (act === 'pull') { const u = t / this.dur, tug = Math.sin(t * 13) * 0.09 * bump(u); dip = 1 - 0.45 * ease(clamp(u * 1.15, 0, 1)) - tug; prop = 0.35 + 0.75 * ease(clamp(u * 1.15, 0, 1)) + tug * 1.5; if (u > 0.94) dip *= 1 - (u - 0.94) / 0.06; this.erect = 0; }
    if (act === 'gulp') { const u = t / this.dur; prop = Math.max(0, 0.8 * (1 - u * 1.4)); HP = 0.25 + 0.3 * bump(frac(u * 3)); HR = 0; P += 0.08; }
    if (act === 'preen') { const u = bump(t / this.dur) ** 0.25, nib = Math.sin(t * 21) * 0.07; HW = this.side * 2.25 * u + HW * (1 - u); HP = (-0.45 + nib) * u + HP * (1 - u); HR = this.side * 0.35 * u; N += 0.25 * u; pf = 0.05 * u; droop = 0.16 * u; NY = -0.004 * u; }
    if (act === 'shake') { const u = bump(t / this.dur); pf = 0.17 * u; R += Math.sin(t * 62) * 0.10 * u; q[B.TW] = Math.sin(t * 62 + 0.6) * 0.14 * u; W += 0.25 * u; }
    if (act === 'call') { if (f.name === 'crow') { const u = frac(t / 0.62), c = bump(u / 0.55); P -= 0.30 * c; N -= 0.38 * c; NZ += 0.02 * c; HP = 0.12 * c; HR = 0; pf = 0.06 * c; W += 0.25 * c; } else { HP = 0.42; HR = 0; HW *= 0.4; P += 0.08; NY = Math.sin(t * 31) * 0.0012; pf = 0.035; T += 0.14; } }
    if (act === 'crouch' && !air) { Y -= g.leg * 0.26; P -= 0.10; N -= 0.08; }
    if (act === 'settle') { Y -= g.leg * 0.10 * bump(t / 0.3); T += 0.25 * bump(t / 0.35); droop = 0.12 * bump(t / 0.35); }
    if (H.rain > 0.2 && !air) { pf += 0.05; N -= 0.10; }
    if (dip > 0) { const pp = g.peckP; P += (pp - P) * dip; N += (pp - 0.55 - N) * dip; HP += (Math.max(-1.45, pp - 0.95) - HP) * dip; HW *= 1 - dip; HR *= 1 - dip; Y += (g.peckY - Y) * dip; T += 0.06 * dip; }
    const soft = act === 'peck' || act === 'pull' ? 46 : air ? 16 : 22, z = air ? 0.9 : 0.72; q[B.P] = this.spring(0, P, soft, z, dt); q[B.Y] = this.spring(1, Y, act === 'crouch' ? 40 : act === 'go' && k.gait === 'hop' ? 90 : soft * 1.1, 0.8, dt); q[B.NP] = this.spring(2, N, soft * 1.1, z, dt); q[B.TP] = this.spring(3, T, 26, 0.5, dt); q[B.TS] = this.spring(4, W, 24, 0.8, dt); q[B.R] = this.spring(5, R, 40, 0.8, dt);
    q[B.HP] = HP; q[B.HW] = HW; q[B.HR] = HR; q[B.NW] = HW * 0.32; q[B.NZ] = NZ; q[B.NY] = NY; q[B.PROP] = prop; this.puff += (pf - this.puff) * (1 - Math.exp(-dt * 14)); q[B.PUFF] = this.puff; if (droop) { q[B.WL] = q[B.WR] = -droop * 0.6; q[B.WL + 1] = q[B.WR + 1] = -droop; }
    if (air || (act === 'settle' && this.fold < 0.93)) { const glide = this.amp < 0.12 ? 1 - this.amp / 0.12 : 0, land = this.landT >= 0 ? 1 : 0; beat(q, this.beatT, this.amp, f.name === 'hawk' ? 0.12 : 0.10 + glide * (f.name === 'pigeon' ? 0.42 : 0.14) + land * 0.12, k.flex, this.fold, k.sweep - land * 0.12, this.bank * 0.06); }
    this.legs(dt, ca, sa, air); g.solve(q); euler(E, 0, 0, this.a, 0); g.emit(f.s.herd.bones, this.slot, E, O[0], O[1], O[2], sc); this.known = true;
  }
  private legs(dt: number, ca: number, sa: number, air: boolean): void {
    const { q, F, rig: g, scale: sc } = this, k = this.f.k, H = this.f.s.hab, tr = g.track * sc, hop = k.gait === 'hop', going = this.act === 'go' && !air && this.s > 0, sw = hop ? 0.98 : k.gait === 'run' ? 0.56 : 0.42, stride = 2 * k.step * (1 + 0.35 * (this.quick - 1)), O = this.O, perch = this.place === PERCH;
    for (let i = 0; i < 2; i++) {
      const o = i * 8, m = i ? -1 : 1, c = i ? B.RF : B.LF, rx = this.x + ca * tr * m + sa * 0.004, rz = this.z - sa * tr * m + ca * 0.004; let lift = 0;
      if (!this.known) { F[o] = rx; F[o + 2] = rz; F[o + 6] = -1; F[o + 7] = this.a; }
      if (air) { // stretched after the jump, forward for the landing, otherwise in the feathers
        const land = this.landT >= 0 ? this.landT / this.landD : 0, L = g.leg, off = clamp((this.air - 0.05) / 0.12, 0, 1); let X = tr * m, Yl = this.p[1] * sc - L * 0.72, Z = -L * 0.45; if (land > 0) { const u = smooth(land * 1.6 - 0.2); Z += (L * 0.42 - Z) * u; Yl += (this.p[1] * sc - L * 0.86 - Yl) * u; const w = smooth((land - 0.72) / 0.28); Z += (0.004 - Z) * w; Yl -= Yl * w; }
        if (off < 1 && land === 0) { const wx = F[o] - O[0], wz = F[o + 2] - O[2], lx = wx * ca - wz * sa, lz = wx * sa + wz * ca, ly = F[o + 1] - O[1]; X = lx + (X - lx) * off; Z = lz + (Z - lz) * off; Yl = ly + (Yl - ly) * off; }
        q[c] = X / sc; q[c + 1] = Yl / sc; q[c + 2] = Z / sc; q[c + 3] = land > 0 ? 0.5 * (1 - smooth((land - 0.7) / 0.3)) : -0.9 * off; q[c + 4] = 0.12; F[o + 6] = -1; F[o + 7] = this.a; continue;
      }
      if (going && !perch) {
        const p = hop ? this.ph : frac(this.ph + i * 0.5);
        if (p < sw && (!hop || this.rise > 0)) { if (F[o + 6] < 0) { F[o + 3] = F[o]; F[o + 4] = F[o + 2]; F[o + 6] = 0; } const to = hop ? this.hop1 : Math.min(this.len, this.s + ((1 + sw) / 2 - p) * stride), u = p / sw, e = ease(u), tx = this.sx + this.dx * to + ca * tr * m, tz = this.sz + this.dz * to - sa * tr * m; F[o] = F[o + 3] + (tx - F[o + 3]) * e; F[o + 2] = F[o + 4] + (tz - F[o + 4]) * e; F[o + 6] = Math.min(u, 0.99); F[o + 7] = this.a; lift = bump(u) * (hop ? 0 : k.step * 0.30); if (hop) lift = this.rise * 1.0 + bump(u) * 0.006; }
        else if (F[o + 6] >= 0) F[o + 6] = -1;
      } else { // standing: a foot that is out of place takes a quick step
        const ex = rx - F[o], ez = rz - F[o + 2], other = F[(1 - i) * 8 + 6]; if (F[o + 6] < 0 && ex * ex + ez * ez > (0.10 * g.leg) ** 2 && (other < 0 || hop || perch)) { F[o + 3] = F[o]; F[o + 4] = F[o + 2]; F[o + 6] = 0; }
        if (F[o + 6] >= 0) { const u0 = F[o + 6], u = Math.min(1, u0 + dt / (perch ? 0.12 : 0.085)), r = u0 >= 1 ? 1 : (ease(u) - ease(u0)) / (1 - ease(u0) || 1); F[o] += (rx - F[o]) * r; F[o + 2] += (rz - F[o + 2]) * r; F[o + 6] = u >= 1 ? -1 : u; F[o + 7] = this.a; lift = bump(u) * g.leg * 0.12; }
      }
      F[o + 1] = perch ? this.y : H.height(F[o], F[o + 2]) + this.dy1 + (this.dy0 - this.dy1) * (this.act === 'go' && this.len > 0 ? 1 - this.s / this.len : 0); if (perch) { F[o + 1] = this.y; }
      const wx = F[o] - this.x, wz = F[o + 2] - this.z; q[c] = (wx * ca - wz * sa) / sc; q[c + 1] = (F[o + 1] - this.y + lift) / sc; q[c + 2] = (wx * sa + wz * ca) / sc; q[c + 3] = lift > 0 ? -Math.min(0.9, lift * 40) : 0; q[c + 4] = 0.12 + wrap(F[o + 7] - this.a) * m;
      if (this.f.s.probe && F[o + 6] < 0 && this.wasOn[i]) this.slip = Math.max(this.slip, Math.hypot(F[o] - this.was[i * 2], F[o + 2] - this.was[i * 2 + 1])); this.was[i * 2] = F[o]; this.was[i * 2 + 1] = F[o + 2]; this.wasOn[i] = F[o + 6] < 0 ? 1 : 0;
    }
  }
  private was = new Float64Array(4); private wasOn = new Uint8Array(2);

  draw(dt: number, frame: number): void {
    if (this.place === AWAY) { this.seen = false; return; } const S = this.f.s, H = S.hab, k = this.f.k, O = this.O; O[0] = this.x; O[1] = this.y; O[2] = this.z; const d = Math.hypot(this.x - H.cx, this.y - H.cy, this.z - H.cz), big = this.rig.m.semi / 0.166, z = (d * H.zoom) / Math.sqrt(big), vis = d < k.range && H.sees(this.x, this.y + 0.1, this.z, 0.6); if (!vis && !S.probe) { this.seen = false; this.known = false; return; }
    void frame; this.pose(this.seen || S.probe ? dt : 0); this.seen = true; if (!vis) return;
    const air = this.place === AIR, open = (air || this.act === 'settle') && this.fold < 0.93, M = S.models[this.f.name][open ? 1 : 0], lod = z < S.near && S.closeups < 3 ? 0 : z < S.mid ? 1 : 2; if (!lod) S.closeups++; const edge = smooth((k.range - d) / (k.range * 0.12)); S.herd.add(M.lods, lod, this.slot, air || this.v > 0.2 ? 0.93 : 0.965, H.ctx.env.wetness * 0.5, this.tone, edge >= 1 ? 0 : Math.max(0.001, 1 - edge)); if (d < 28) S.herd.add(M.lods, Math.max(1, lod), this.slot, 1, 0, 1, 0, true);
  }
}
const f0 = (n: BirdName): boolean => n !== 'pigeon';

/** How many of each kind live around the visitor. */
export type Census = Record<BirdName, number>;
export class Birds {
  readonly rigs = {} as Record<BirdName, BirdRig>; readonly models = {} as Record<BirdName, [ModelMeta, ModelMeta]>; readonly flocks: Flock[] = []; readonly all: Bird[] = [];
  near = 3.4; mid = 11; closeups = 0; fresh = true; probe = false; private age = 0; limit: Census = { robin: 5, cardinal: 2, jay: 2, crow: 3, pigeon: 7, hawk: 1 };
  constructor(readonly hab: Habitat, readonly herd: Herd, data: LifeData, max: Census) {
    let id = 0; for (const n of NAMES) { const a = data.meta.models[n], b = data.meta.models[`${n}_fly`]; if (!a || !b) continue; this.rigs[n] = new BirdRig(a as BirdMeta); this.models[n] = [a, b]; const f = new Flock(this, n, KINDS[n]); for (let i = 0; i < max[n]; i++) { const o = new Bird(f, id++, herd.reserve(a.bones.length)); f.birds.push(o); this.all.push(o); } this.flocks.push(f); }
  }
  /** The visitor was put somewhere else: start over around the new place. */
  renew(): void { this.age = 0; this.fresh = true; for (const f of this.flocks) { f.here = false; f.ready = false; for (const b of f.birds) b.away(); } }
  /** Is this kind about now? Season, light and weather decide. */
  private about(n: BirdName): boolean {
    const H = this.hab, e = H.ctx.env, day = H.day > 0.35, dry = H.rain < 0.55; if (n === 'hawk') return H.day > 0.8 && H.rain < 0.05 && e.cloudCover < 0.75 && e.fog < 0.25; if (!day || !dry) return false; if (n === 'pigeon') return H.rain < 0.35; if (n === 'cardinal' || n === 'jay') return H.rain < 0.4; return true;
  }
  update(dt: number): void {
    this.age += dt; const H = this.hab, winter = H.ctx.env.season === 'winter'; for (const f of this.flocks) {
      const n = Math.round(this.limit[f.name] * (f.name === 'robin' && winter ? 0.5 : 1)); while (f.birds.length > n) { const b = f.birds.pop()!; b.away(); } if (f.birds.length < n) for (const b of this.all) if (b.f === f && f.birds.length < n && !f.birds.includes(b)) { f.birds.push(b); if (f.here) b.arrive(); }
      f.update(dt, n > 0 && this.about(f.name)); for (const b of f.birds) b.update(dt);
    }
    if (this.fresh && this.age > 2.5) this.fresh = false;
  }
  draw(dt: number, frame: number): void { this.closeups = 0; for (const f of this.flocks) for (const b of f.birds) b.draw(dt, frame); }
}
export { AIR as B_AIR, AWAY as B_AWAY, GROUND as B_GROUND, PERCH as B_PERCH };
