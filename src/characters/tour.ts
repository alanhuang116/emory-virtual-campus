import type { EnvironmentState, WorldQuery } from '../core/types.ts';
import type { Spot3 } from '../play/contracts.ts';
import { Group, type Agent, type Leader, type Sim } from './npc.ts';
import { Mask } from './poses.ts';
import { headingOf, Way, type Part } from './stage.ts';

/**
 * A campus tour: a student in blue goes from stop to stop and explains, and some visitors follow and listen.  It belongs to the life of the campus: nobody is asked to join.
 * Where nobody can see it, only a point moves along the way; the people are there as soon as the visitor comes near enough to meet them.
 */
export interface TourHost {
  sim: Sim; world(): WorldQuery; route(x0: number, z0: number, x1: number, z1: number): Float32Array;
  /** May somebody appear at x, z now: 0 no, 1 yes, 2 yes, but fading in. */ may(x: number, z: number): 0 | 1 | 2;
  /** The student who guides, dressed for it. */ guide(x: number, z: number, heading: number): Part | null;
  release(a: Agent): void;
}

/** Metres from the visitor within which the tour has bodies, and beyond which they go again; metres per second; metres between two of the guide's footprints, and how many are kept. */
const NEAR = 130, FAR = 210, PACE = 1.18, MARK = 0.25, KEEP = 160, HEAD = 1.58;
/** Where they listen: distance from the guide and angle (radians) away from the middle of the group. */
const PLACES: [number, number][] = [[2.1, -0.3], [2.1, 0.3], [2.25, -0.9], [2.25, 0.9], [3.1, 0], [3.15, -0.42], [3.15, 0.42], [3.3, -0.84], [3.3, 0.84], [4, -0.2], [4, 0.2], [4.05, -0.62], [4.05, 0.62]];

/** One of the visitors: how far behind the guide they walk and how far to the right of the way, where they stand at a stop, how far along the guide's way they are, and seconds until they do something else. */
interface Guest { a: Agent; behind: number; right: number; x: number; z: number; there: boolean; s: number; stuck: number; next: number; /** Seconds by which they are slower than others to look where the guide points. */ slow: number }

export class Tour implements Leader {
  private i: number; private phase: 'walk' | 'stop' | 'over' = 'stop'; private left: number; private way: Way | null = null; private s = 0; private look = 0;
  private guide: Part | null = null; private party: Guest[] = []; /** The guide's footprints and how many there have been. */ private trail = new Float32Array(KEEP * 2); private marks = 0; private begun = false; private wait = 0; private say = 0; private show = 0; private eyes = 0; private joke = 0;
  private spot: Spot3 = { x: 0, y: 0, z: 0 }; private mid: Spot3 = { x: 0, y: 0, z: 0 }; private head: Spot3 = { x: 0, y: 0, z: 0 }; private thing: Spot3 = { x: 0, y: 0, z: 0 }; private mate: Spot3 = { x: 0, y: 0, z: 0 }; private px = 0; private pz = 0; private dx = 0; private dz = 1;
  /** `stops`: x, z of the guide and of what is talked about. */
  constructor(private host: TourHost, private stops: readonly (readonly number[])[]) { this.i = Math.floor(host.sim.rnd() * Math.min(4, stops.length)); this.left = 20 + host.sim.rnd() * 30; }
  get middle(): Spot3 | null { return this.phase === 'stop' && this.begun ? this.mid : null; }
  /** Is it there in the flesh? */
  get people(): number { return this.guide ? this.party.length + 1 : 0; }

  // ---- the plan -------------------------------------------------------------------------------------------------------------------------------
  /** `x`, `z`: where the visitor is; `size`: people in the tour with the guide, 0: none now. `fresh`: everybody else is being placed anew as well. */
  update(dt: number, env: EnvironmentState, x: number, z: number, size: number, fresh: boolean): void {
    const on = size >= 4 && env.hour > 9.2 && env.hour < 16.8 && env.rain < 0.3 && env.snowfall < 0.3 && env.weather !== 'storm';
    if (!on) { if (this.guide) { if (fresh || size < 4) this.vanish(); else this.disband(); } this.phase = 'over'; this.left = 40; return; }
    if (this.guide) { const g = this.guide.a; if (!this.guide.alive || !g.alive) { this.disband(); return; } this.perform(dt); if (this.guide && Math.hypot(g.x - x, g.z - z) > FAR) this.vanish(); return; }
    this.drift(dt); if (this.phase === 'over' || ((this.look -= dt) > 0 && !fresh)) return; this.look = 0.4; this.at(this.s); if (Math.hypot(this.px - x, this.pz - z) < NEAR) this.appear(size);
  }
  /** Nobody is near: only time passes. */
  private drift(dt: number): void {
    if (this.phase === 'walk') { if ((this.s += PACE * dt) >= this.way!.total) this.halt(); return; } if ((this.left -= dt) > 0) return;
    if (this.phase === 'over') { this.i = 0; this.halt(); } else this.next();
  }
  private halt(): void { this.phase = 'stop'; this.left = 38 + this.host.sim.rnd() * 26; this.s = 0; }
  /** On to the next stop. */
  private next(): void { if (this.i + 1 >= this.stops.length) { this.phase = 'over'; this.left = 60; return; } const a = this.stops[this.i], b = this.stops[++this.i]; this.phase = 'walk'; this.s = 0; this.way = new Way(this.host.route(a[0], a[1], b[0], b[1])); }
  /** Place and direction `s` metres along the way, or at the stop; also before the beginning of the way. */
  private at(s: number): void {
    if (this.phase !== 'walk') { const q = this.stops[this.i], l = Math.hypot(q[2] - q[0], q[3] - q[1]) || 1; this.px = q[0]; this.pz = q[1]; this.dx = (q[2] - q[0]) / l; this.dz = (q[3] - q[1]) / l; return; }
    const w = this.way!, a = Math.max(0, Math.min(s, w.total - 0.5)), p = w.point(a), x = p.x, z = p.z; w.point(a + 0.5); const l = Math.hypot(w.x - x, w.z - z) || 1; this.dx = (w.x - x) / l; this.dz = (w.z - z) / l; const o = Math.min(0, s); this.px = x + this.dx * o; this.pz = z + this.dz * o;
  }

  // ---- coming and going -----------------------------------------------------------------------------------------------------------------------
  private appear(size: number): void {
    const { sim } = this.host, walk = this.phase === 'walk', n = size - 1, W: number[][] = []; this.at(this.s); const gx = this.px, gz = this.pz, dx = this.dx, dz = this.dz; let fade = false; const can = (x: number, z: number): boolean => { const m = this.host.may(x, z); if (m === 2) fade = true; return m > 0; }; if (!can(gx, gz)) return;
    if (walk) for (let k = 0; k < n; k++) { const [b, r] = this.line(k); this.at(this.s - b); W.push([this.px - this.dz * r, this.pz + this.dx * r, Math.atan2(this.dx, this.dz), b, r]); } else for (const [x, z] of this.arc(n)) W.push([x, z, Math.atan2(gx - x, gz - z), 0, 0]);
    if (W.length < 3 || !W.every((w) => can(w[0], w[1]))) return; const guide = this.host.guide(gx, gz, headingOf(walk ? Math.atan2(dx, dz) : Math.atan2(-dx, -dz))); if (!guide) return;
    this.guide = guide; guide.a.tour = this; this.party = []; const c = sim.clips; if (fade) guide.a.shade = 0;
    W.forEach(([x, z, yaw, b, r], k) => {
      const a = sim.enlist(this, x, z); if (!a) return; const L = c[a.gender], g: Guest = { a, behind: b, right: r, x, z, there: !walk, s: 0, stuck: 0, next: sim.rnd() * 6, slow: sim.rnd() * 0.9 }; if (!walk) { const [bb, rr] = this.line(k); g.behind = bb; g.right = rr; }
      a.yaw = yaw + (walk ? 0 : (sim.rnd() - 0.5) * 0.4); a.gait = [L.walk, L.walk2, L.walk3][Math.floor(sim.rnd() * 3)]; a.pace = 1.3; if (walk) { a.mode = 'walk'; a.speed = PACE; sim.snap(a, a.gait); } else sim.snap(a, sim.rnd() < 0.5 ? L.listen : L.listen2); if (fade) a.shade = 0; this.party.push(g);
    });
    if (this.party.length < 3) { this.vanish(); return; }
    this.marks = KEEP; for (let k = 0; k < KEEP; k++) { this.at(this.s - k * MARK); const o = ((KEEP - 1 - k) % KEEP) * 2; this.trail[o] = walk ? this.px : gx - dx * k * 0.01; this.trail[o + 1] = walk ? this.pz : gz - dz * k * 0.01; } for (const g of this.party) g.s = this.length - g.behind;
    this.aim(); this.gather(); if (walk) { guide.a.mode = 'walk'; guide.a.speed = PACE; sim.snap(guide.a, guide.a.gait); this.lead(); } else { this.begun = true; this.say = 0.3; guide.face(this.spot); }
  }
  /** Rows of two, not too straight. */
  private line(k: number): [number, number] { const r = this.host.sim.rnd; return [1.55 + (k >> 1) * 1.08 + r() * 0.3, ((k & 1 ? 0.44 : -0.44) + (r() - 0.5) * 0.16)]; }
  /** Everybody is gone at once: nobody sees it. */
  private vanish(): void { const g = this.guide, l = this.party; this.guide = null; this.party = []; for (const q of l) { q.a.tour = null; this.host.release(q.a); } if (g) { g.a.tour = null; g.rode = true; g.release(); } if (this.phase === 'walk' && g) this.s = this.way!.project(g.a.x, g.a.z); }
  /** Another season, as from one moment to the next: the same tour with other people, dressed for it. */
  renew(): void { if (this.guide) this.vanish(); this.look = 0; }
  /** That was the tour: they go their ways, those who came together stay together. */
  private disband(): void {
    const { sim } = this.host, g = this.guide, l = this.party.filter((q) => q.a.alive).map((q) => q.a); this.guide = null; this.party = []; this.phase = 'over'; this.left = 90; for (const a of l) { a.tour = null; a.goal = 0; a.overOn = false; }
    for (let k = 0; k < l.length; ) { const n = Math.min(l.length - k, sim.rnd() < 0.7 ? 2 : 3), m = l.slice(k, k + n); k += n; if (n > 1) { const grp = new Group(); grp.t = 2 + sim.rnd() * 3; for (const a of m) { grp.members.push(a); a.group = grp; } } for (const a of m) sim.setOff(a, m[0]); }
    if (g) { g.a.tour = null; g.face(null); g.release(); }
  }

  // ---- while somebody can see it ---------------------------------------------------------------------------------------------------------------
  private get length(): number { return (this.marks - 1) * MARK; }
  /** The point of the guide's way at `s` metres, and the direction there, in px, pz, dx, dz. */
  private step(s: number): void {
    const t = this.trail, m = Math.max(this.marks - KEEP + 1, Math.min(s / MARK, this.marks - 1.001)), k = Math.floor(m), f = m - k, p = (k % KEEP) * 2, q = ((k + 1) % KEEP) * 2, b = (Math.max(this.marks - KEEP, k - 2) % KEEP) * 2, x = t[q] - t[b], z = t[q + 1] - t[b + 1], l = Math.hypot(x, z); this.px = t[p] + (t[q] - t[p]) * f; this.pz = t[p + 1] + (t[q + 1] - t[p + 1]) * f; if (l > 0.05) { this.dx = x / l; this.dz = z / l; }
  }
  /** Still on the way when the others have stopped: along the way first, not straight across. */
  private late(q: Guest): boolean { return this.length - q.s > 5 && Math.hypot(q.x - q.a.x, q.z - q.a.z) > 5; }
  /** How far somebody is from that point (squared). */
  private off(a: Agent, s: number): number { this.step(s); return (a.x - this.px) ** 2 + (a.z - this.pz) ** 2; }
  /** What the guide talks about here. */
  private aim(): void { const q = this.stops[this.i], w = this.host.world(); this.thing.x = q[2]; this.thing.z = q[3]; this.thing.y = w.groundHeight(q[2], q[3]) + 6; }
  private lead(): void {
    const g = this.guide!, q = this.stops[this.i], n = this.i, face = headingOf(Math.atan2(q[0] - q[2], q[1] - q[3])); this.aim(); g.face(null); this.say = 4 + this.host.sim.rnd() * 5;
    void g.goTo(q[0], q[1], { speed: PACE, heading: face }).then((ok) => { if (this.guide !== g || this.i !== n || this.phase !== 'walk') return; if (!ok && Math.hypot(g.a.x - q[0], g.a.z - q[1]) > 1.5) { if (this.wait++ < 2) this.lead(); else if (g.a.unseen > 0.3 && this.party.every((p) => p.a.unseen > 0.3)) this.vanish(); else this.disband(); return; } this.arrive(); });
  }
  /** The guide has come to the stop: a place for everybody, the nearest one that is left. */
  private arrive(): void {
    const g = this.guide!, L = this.arc(this.party.length), all: [number, number, number][] = []; this.phase = 'stop'; this.begun = false; this.wait = 0; this.show = 0; this.party.forEach((q, i) => { q.there = false; q.stuck = 0; q.x = NaN; L.forEach((p, j) => all.push([Math.hypot(p[0] - q.a.x, p[1] - q.a.z), i, j])); }); all.sort((a, b) => a[0] - b[0]);
    const used = new Set<number>(); for (const [, i, j] of all) { const q = this.party[i]; if (used.has(j) || !Number.isNaN(q.x)) continue; used.add(j); [q.x, q.z] = L[j]; } for (const q of this.party) if (Number.isNaN(q.x)) { q.x = q.a.x; q.z = q.a.z; } this.gather(); g.face(this.spot);
  }
  /** Places round the guide of the present stop, on the side away from what is shown; those that are free, up to `n`. */
  private arc(n: number): number[][] {
    const w = this.host.world(), rnd = this.host.sim.rnd, q = this.stops[this.i], yaw = Math.atan2(q[0] - q[2], q[1] - q[3]), y = w.floorHeight(q[0], q[1], w.groundHeight(q[0], q[1]) + 2.2), out: number[][] = [];
    for (const [r, an] of PLACES) { if (out.length >= n) break; const t = yaw + an + (rnd() - 0.5) * 0.12, d = r + (rnd() - 0.5) * 0.24, x = q[0] + Math.sin(t) * d, z = q[1] + Math.cos(t) * d, h = w.floorHeight(x, z, y + 1), s = w.surfaceAt(x, z); if (Math.abs(h - y) > 0.6 || s === 'water' || s === 'mulch' || !this.host.sim.room(x, z, 0.32)) continue; out.push([x, z]); } return out;
  }
  /** The middle of the group, at the height of their eyes. */
  private gather(): void { let x = 0, y = 0, z = 0; for (const q of this.party) { x += q.x; z += q.z; y += q.a.y; } const n = this.party.length || 1; this.spot.x = x / n; this.spot.y = y / n + HEAD; this.spot.z = z / n; const q = this.stops[this.i]; this.mid.x = (q[0] + this.spot.x * 2) / 3; this.mid.y = this.spot.y; this.mid.z = (q[1] + this.spot.z * 2) / 3; }

  private perform(dt: number): void {
    const g = this.guide!, a = g.a, { sim } = this.host, rnd = sim.rnd; for (let i = this.party.length - 1; i >= 0; i--) if (!this.party[i].a.alive || this.party[i].a.tour !== this) this.party.splice(i, 1); if (this.party.length < 2) { this.disband(); return; }
    this.head.x = a.x; this.head.y = a.y + HEAD * a.scale; this.head.z = a.z; const k = ((this.marks - 1) % KEEP) * 2, fx = a.x - this.trail[k], fz = a.z - this.trail[k + 1], d = Math.hypot(fx, fz); if (d > 6) { this.vanish(); return; } for (let i = 1, m = Math.floor(d / MARK); i <= m; i++) { const o = (this.marks++ % KEEP) * 2, f = (i * MARK) / d; this.trail[o] = this.trail[k] + fx * f; this.trail[o + 1] = this.trail[k + 1] + fz * f; }
    if (this.show > -2) this.show -= dt; if (this.joke > 0) this.joke -= dt; if ((this.eyes -= dt) < 0 && this.party.length) { this.eyes = 1.4 + rnd() * 2.2; const q = this.party[Math.floor(rnd() * this.party.length)].a; this.spot.x = q.x; this.spot.y = q.y + HEAD * q.scale; this.spot.z = q.z; }   // the guide looks from one to the next
    if (this.phase === 'walk') { if ((this.say -= dt) < 0) { const talk = a.talking <= 0 && rnd() < 0.6; this.say = talk ? 3 + rnd() * 3 : 4 + rnd() * 7; if (talk) { g.face(this.spot); g.speak(this.say); } else g.face(null); } return; }
    if (this.phase !== 'stop') return; if (!this.begun) { this.wait += dt; if (this.party.every((q) => q.there) || this.wait > 9) { this.begun = true; this.left = 38 + rnd() * 26; this.say = 0.5; } return; }
    this.left -= dt; if ((this.say -= dt) > 0) return; if (this.left < 0) { this.goOn(); return; }
    const t = 4.5 + rnd() * 4.5, r = rnd(); this.say = t + 0.7 + rnd() * 1.3; g.speak(t); if (r < 0.42) { void g.move('point', this.thing); this.show = 3 + rnd() * 1.6; } else if (r > 0.85) this.joke = t + 1.5;
  }
  /** Everybody follows, those first who stand nearest to the way on. */
  private goOn(): void {
    if (this.i + 1 >= this.stops.length) { this.disband(); return; } const g = this.guide!; this.wait = 0; this.next(); const w = this.way!, p = w.point(Math.min(4, w.total)), x = p.x, z = p.z, l = Math.hypot(x - g.a.x, z - g.a.z) || 1, dx = (x - g.a.x) / l, dz = (z - g.a.z) / l, s = this.length;
    const L = [...this.party].sort((a, b) => Math.hypot(a.a.x - x, a.a.z - z) - Math.hypot(b.a.x - x, b.a.z - z)); for (let k = 0; k < L.length; k += 2) { const pair = L.slice(k, k + 2), side = (q: Guest): number => (q.a.x - g.a.x) * -dz + (q.a.z - g.a.z) * dx; if (pair.length > 1 && side(pair[0]) > side(pair[1])) pair.reverse(); pair.forEach((q, j) => { [q.behind, q.right] = this.line(k + j); if (q.there || !this.late(q)) q.s = s; q.there = false; q.stuck = 0; }); } this.lead();
  }

  // ---- what each of them does: called by the simulation -------------------------------------------------------------------------------------------
  move(a: Agent, dt: number): void {
    const s = this.host.sim, q = this.party.find((p) => p.a === a), g = this.guide?.a; if (!q || !g) { a.tour = null; s.setOff(a); return; } const c = s.clips[a.gender]; q.next -= dt;
    if (this.phase === 'stop' && !q.there && !this.late(q)) {   // to one's place in the half circle
      const d = Math.hypot(q.x - a.x, q.z - a.z); q.stuck = a.speed < 0.12 ? q.stuck + dt : 0; a.mode = 'walk'; if (d < 0.2 || (d < 1.1 && q.stuck > 0.9) || q.stuck > 5) q.there = true; else { s.steer(a, q.x + this.clearOf(a) * a.dodge, q.z + this.sideways * a.dodge, Math.min(1.35, Math.sqrt(2.2 * d) * 0.75 + 0.1), dt); return; }
    }
    if (this.phase === 'walk' || !q.there) {   // in the guide's footsteps, a little to one side
      for (let near = this.off(a, q.s), n = 0; n < 6; n++) { let k = 0; for (let i = 1; i < 5 && q.s + i * MARK <= this.length; i++) { const d = this.off(a, q.s + i * MARK); if (d < near) { near = d; k = i; } } if (!k) break; q.s += k * MARK; }
      const err = this.length - (this.phase === 'walk' ? q.behind : 0) - q.s, want = Math.max(0, Math.min(g.speed + err * 0.9, err > 4 ? 2.1 : 1.8)); if (want > 0.25 || a.speed > 0.05) { a.mode = 'walk'; this.step(q.s + 0.95 + a.speed * 0.55); const o = q.right + a.dodge; s.steer(a, this.px - this.dz * o, this.pz + this.dx * o, want > 0.25 ? want : 0, dt); this.stroll(q, c); return; }
    }
    if (a.speed > 0) { s.steer(a, a.x + Math.sin(a.yaw), a.z + Math.cos(a.yaw), 0, dt); return; } a.mode = 'stand'; s.level(a, dt); if (a.over && a.over !== c.umbrella && a.over !== c.text) a.overOn = false;
    const t = this.show > 0.6 && this.phase === 'stop' ? this.thing : this.head; if (s.turnTo(a, Math.atan2(t.x - a.x, t.z - a.z), dt, t === this.thing ? 1.1 : 0.55)) return;
    if (this.joke > 0 && this.joke < 1.3 + q.slow * 0.4 && a.b !== c.laugh && s.rnd() < dt * 3) { s.play(a, c.laugh, 0.35); q.next = 3; return; }
    if (q.next < 0 || (a.b.kind === 'once' && a.bt > 0.998 && a.b !== c.listen && a.b !== c.listen2 && a.b !== c.folded)) { q.next = 5 + s.rnd() * 9; const r = s.rnd(); s.play(a, r < 0.3 ? c.listen : r < 0.58 ? c.listen2 : r < 0.72 ? c.folded : r < 0.8 ? c.nod : r < 0.9 ? c.idle : c.wait, 0.6); }
  }
  /** Towards which side somebody steps aside on their way to a place. */
  private sideways = 0; private clearOf(a: Agent): number { this.sideways = Math.sin(a.yaw); return -Math.cos(a.yaw); }
  /** Two who walk side by side have something to say now and then. */
  private stroll(q: Guest, c: Sim['clips']['m']): void { const s = this.host.sim, a = q.a; if (q.next > 0 || a.over === c.umbrella) return; q.next = 5 + s.rnd() * 8; if (a.overOn) { a.overOn = false; return; } if (s.rnd() < 0.45) { a.talking = 2 + s.rnd() * 3; if (s.rnd() < 0.5) s.overlay(a, s.rnd() < 0.5 ? c.talk : c.talk2, Mask.Arms); } }
  /** Their eyes: at the guide, at what is shown, or at the one beside them. */
  watching(a: Agent): Spot3 | null {
    const i = this.party.findIndex((p) => p.a === a), q = this.party[i]; if (!q || !this.guide) return null; if (this.phase === 'stop') return this.begun && this.show > 0 && this.show < 3 + 1.6 - q.slow ? this.thing : this.head; if (this.guide.a.talking > 0 && a.talking <= 0) return this.head;
    const n = this.party[i ^ 1]?.a; if (!n || (a.talking <= 0 && n.talking <= 0) || Math.sin(a.act * 1.1 + a.mood * 9) < -0.2) return null; this.mate.x = n.x; this.mate.y = n.y + HEAD * n.scale; this.mate.z = n.z; return this.mate;
  }
}
