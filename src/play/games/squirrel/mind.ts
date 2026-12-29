import type { Habitat } from '../../../world/life/habitat.ts';
import { clamp, cos, len2, sin, smooth, wrap } from '../../../world/life/num.ts';
import { BARK, GROUND, type Squirrel } from '../../../world/life/squirrels.ts';
import type { Ground } from './ground.ts';

/** Who comes after it: where he is, how fast he goes (m/s, east and south), how far he bends down (0 … 1), and seconds without a step. */
export interface Comer { x: number; z: number; vx: number; vz: number; low: number; still: number }
export type Doing = 'feeds' | 'stares' | 'runs' | 'looks' | 'climbs' | 'up';

const PI = Math.PI, /** Nearer than this it lets nobody come, metres. */ SHY = 2.5, /** Directions it weighs, and seconds from one thought to the next. */ WAYS = 16, THINK = 0.1;
/** What the visitor's legs can do, m/s and radians a second: it seems to know how long he needs to a tree. */
const HIS = 6.2, TURNS = 2.6;

/**
 * What goes on in the squirrel while the game has it. How a squirrel hops, runs, brakes, climbs and flicks its tail, the animal knows by itself (src/world/life/squirrels.ts); here it is decided where to and why.
 * It feeds and looks up. Whoever comes too quickly, or moves while it looks, or is too near at last, makes it bolt. On the lawn it keeps a few metres ahead, weaves, darts aside when somebody is at its heels and lets him run past.
 * And it wants up a tree: at first only when it would be there long before him, later at any price; whoever stays close or stands between it and the trunk has it on the ground for longer.
 */
export class Quarry {
  doing: Doing = 'feeds'; /** 0 … 1: how much of him it has had already. */ wary = 0; /** Metres to him. */ d = 99; /** Seconds since it bolted. */ t = 0; /** Nobody follows it any more. */ alone = false; /** On which side of the trunk it is seen best when it looks round it: −1, 1; 0: that does not matter. */ favours = 0; /** How much it slackens for every metre that he falls behind, 1/s; and how often it stops at most to look back at him. */ readonly back: number = 0.25; readonly halts: number = 2; /** Seconds until it draws towards the trees as hard as it ever will. */ readonly keen: number = 7; /** Seconds for which it has hardly moved from the spot while he comes: it sits in a corner. */ stuck = 0; /** Seconds for which he has made no step after it. */ private bored = 0;
  /** Where it has been of late, on average; for how long it has been running and got nowhere; and seconds for which it does everything to get out of there. */ private mx = 0; private mz = 0; private pent = 0; private halt = 0; private flight = 0; /** How often he made it jink of late: one more every time, and forgotten within some seconds. */ private press = 0; /** Directions in which something was in its way: place (x, z), direction, until when it remembers that. */ private bars = new Float32Array(32); private bar = 0; /** Seconds until it looks again for a way to jump out. */ private spring = 0; /** 0 … 1: there is hardly a tree about that it can climb. Then it is off to the first that will do, and goes farther for it. */ private bare = 0;
  private who!: Comer; private hx = 0; private hz = 0; private lookIn = 2.5; private stared = 0; private hvx = 0; private hvz = 0; private startled = 0;
  private side = 1; private swap = 0; private wide = 0.6; private dart = 0; private rest = 0; private think = 0; private way = 0; private rush = 5; private looks = 0; private lookT = 0; private tree = -1; private shun = -1; private shunT = 0; private stage = 0; private barks = 0; private barkIn = 0; private score = new Float32Array(WAYS); /** How near it would come to him, for every direction. */ private risk = new Float32Array(WAYS);
  constructor(readonly q: Squirrel, private hab: Habitat, private land: Ground) { this.hx = q.x; this.hz = q.z; this.side = hab.rnd() < 0.5 ? -1 : 1; }

  /** Once a frame, whatever it does. Returns true in the moment in which it bolts. */
  step(dt: number, who: Comer): boolean {
    const { q } = this; this.who = who; this.d = Math.max(0.01, len2(q.O[0] - who.x, q.O[2] - who.z)); if (this.doing === 'up') { this.perch(dt); return false; } if (this.doing !== 'feeds' && this.doing !== 'stares') { this.t += dt; this.flees(dt); return false; } this.land.learn(q.x, q.z); return this.feeds(dt);
  }
  /** The trunk that it is running to, −1: none. */
  get goal(): number { return this.doing === 'climbs' ? this.tree : -1; }
  /** Seconds that it must be at a tree before him to dare it. Never in the first seven seconds, or somebody who plays for the first time has hardly begun to run when it is over; then whenever he leaves it that much, and that is the game: with somebody close at its heels it cannot gather itself for the jump and has to go on jinking, and every jink that he forces on it (`press`) makes it more careful for some seconds. So whoever cuts its corners and keeps between it and the trunks has it on the lawn more than twice as long as somebody who only runs behind. It wants it a little more all the time, and after forty seconds at any price. (144 scripted chases on lawns, on a steep slope, along bushes and among people: half of them were over after 14 s for somebody who aims late and after 36 s for one who thinks ahead; none before 8 and none after 48.) */
  get need(): number { const { t, d } = this; return this.alone || this.bored > 1.1 ? -9 : t < 7 ? 9 : this.flight > 0 ? -2 : 0.58 + 0.25 * this.press + 0.35 * (1 - smooth((d - 2.8) / 1.6)) - 0.002 * (t - 4) - 0.1 * Math.max(0, t - 40) - 0.35 * this.bare * smooth((t - 4) / 8); }

  /** Metres that it goes farther for a tree when it has been chased for long: where only a few can be climbed the chase would never end otherwise. */
  private get tired(): number { return Math.min(15, Math.max(0, 0.5 * (this.t - 30)) + 9 * this.bare); }

  // ---- on the lawn, undisturbed ----------------------------------------------------------------------------------------------------
  private feeds(dt: number): boolean {
    const { q, hab: H, who: w, d } = this, speed = len2(w.vx, w.vz), dx = q.O[0] - w.x, dz = q.O[2] - w.z, to = (dx * w.vx + dz * w.vz) / d, near = smooth((17 - d) / 13), pace = Math.max(0, to) + 0.4 * Math.sqrt(Math.max(0, speed * speed - to * to)), jerk = len2(w.vx - this.hvx, w.vz - this.hvz); this.hvx += (w.vx - this.hvx) * Math.min(1, dt * 9); this.hvz += (w.vz - this.hvz) * Math.min(1, dt * 9);
    // What frightens it: how fast he comes, more so close by and while it looks at him; that he stands up; a sudden turn; somebody who runs past. Whoever stays on the walkway is only somebody who goes by.
    let fear = 0.12 * near * Math.pow(pace / 1.1, 1.5) * (1.5 - 0.55 * w.low) * (1 + 1.5 * smooth((5.2 - d) / 2.7)) * (H.paved(w.x, w.z) ? 0.5 : 1); if (this.doing === 'stares') fear *= this.stared > 0.55 ? 2.9 : 0.7;
    if (speed > 2.7) fear += 1.7 * smooth((12.5 - d) / 4.5) * smooth((speed - 2.4) / 1.6); if (this.startled > 0) { this.startled -= dt; fear += 0.9 * near; } else if (jerk > 0.9 && speed > 1.5 && d < 11) this.startled = 0.2; if (H.folks && H.passer(q.O[0], q.O[2], 3.4) >= 0) { const i = H.passer(q.O[0], q.O[2], 3.4); if (len2(H.folk[i + 2], H.folk[i + 3]) > 2.3) fear += 0.4; }
    if (w.still > 0.12) fear -= 0.045 + 0.05 * (1 - near) + (this.doing === 'stares' ? 0.02 : 0); else if (speed < 0.5) fear -= 0.012; this.wary = clamp(this.wary + fear * dt, 0, 1);
    if (q.place === GROUND && (this.wary >= 1 || d < SHY)) { this.bolt(); return true; }
    if (this.doing === 'stares') { this.stared += dt; if (w.still < 0.1 && pace > 0.15 && this.stared > 0.55) q.timer = Math.max(q.timer, 0.9); if (q.idle) { this.doing = 'feeds'; this.lookIn = H.between(2.4, 4.8) * (1.35 - 0.6 * near); q.flick(); q.minds(0.3); q.does('crouch', 0.3, 0.16); } return false; }
    if (d < 18 && (this.lookIn -= dt * (1 + 1.3 * smooth((pace - 0.7) / 1.2))) <= 0 && !q.running && q.place === GROUND) { this.doing = 'stares'; this.stared = 0; q.minds(1); q.does(H.rnd() < 0.72 ? 'alert' : 'stand', H.between(1.6, 3), 0.1); return false; }
    if (q.idle) this.next(near); return false;
  }
  /** Something to do. Whoever stands quite still for a while may see it come nearer by itself. */
  private next(near: number): void {
    const { q, hab: H, who: w, d } = this, r = H.rnd(); q.minds(near > 0.1 ? 0.3 : 0); if (q.place !== GROUND) return;
    if (r < 0.34 || len2(q.x - this.hx, q.z - this.hz) > 5) { const quiet = w.still > 7 && d > 4 && d < 13, a = quiet ? Math.atan2(w.x - q.x, w.z - q.z) + H.between(-0.7, 0.7) : len2(q.x - this.hx, q.z - this.hz) > 2.6 ? Math.atan2(this.hx - q.x, this.hz - q.z) + H.between(-0.6, 0.6) : q.a + H.between(-1.2, 1.2), s = quiet ? Math.min(d - 3.4, H.between(0.5, 1.5)) : H.between(0.3, 1.1); if (quiet) { this.hx = q.x; this.hz = q.z; } if (s > 0.2 && q.hops(q.x + sin(a) * s, q.z + cos(a) * s)) return; }
    if (r < 0.62) q.does('forage', H.between(1.2, 2.8)); else if (r < 0.8) q.does('eat', H.between(2.4, 4.4)); else if (r < 0.88) q.does('bury', 5.6, 0.12); else q.does('sit', H.between(0.9, 2));
  }

  // ---- off and away ----------------------------------------------------------------------------------------------------------------
  bolt(): void { const { q, hab: H, who: w } = this; this.doing = 'runs'; this.t = 0; this.wary = 1; q.minds(0.6); this.way = Math.atan2(q.x - w.x, q.z - w.z) + this.side * 0.4; this.swap = H.between(0.5, 0.8); this.think = this.pent = this.halt = this.flight = this.press = 0; this.mx = q.x + 9; this.mz = q.z; H.call('squirrel', 'rustle', q.O[0], q.O[1], q.O[2]); }
  private flees(dt: number): void {
    const { q, hab: H, who: w, d } = this, his = len2(w.vx, w.vz), dx = (q.O[0] - w.x) / d, dz = (q.O[2] - w.z) / d, closing = dx * w.vx + dz * w.vz; this.swap -= dt; this.dart -= dt; this.rest -= dt; this.shunT -= dt; this.think -= dt; this.bored = his < 0.8 && this.t > 1.5 ? this.bored + dt : 0; this.flight -= dt; this.spring -= dt; this.stuck = q.v < 1.2 && q.place === GROUND ? this.stuck + dt : 0; this.press *= 1 - Math.min(1, dt / 7); if (q.leaping && this.doing === 'runs') return;
    // Among chairs, between stones, in a corner, and he before the only gap: whoever runs there and gets nowhere for half a second goes for the longest open way, close past his feet if it must be.
    const k = Math.min(1, dt / 0.6); this.mx += (q.x - this.mx) * k; this.mz += (q.z - this.mz) * k; this.pent = this.doing === 'runs' && len2(q.x - this.mx, q.z - this.mz) < 0.7 ? this.pent + dt : Math.max(0, this.pent - 2 * dt); this.halt = this.doing === 'runs' && !this.alone && q.v < 1.2 && this.t > 0.4 ? this.halt + dt : 0; if (this.pent > 0.45 || (this.halt > 0.3 && d < 3.5)) { this.pent = this.halt = this.dart = this.think = 0; this.flight = 1.1; }
    if (this.doing === 'climbs') { this.watch(d); return; } this.land.learn(q.x + sin(this.way) * 5.5, q.z + cos(this.way) * 5.5);
    if (this.doing === 'looks') { this.lookT -= dt; if (d < 4.6 || (d < 6.4 && closing > 3) || this.lookT <= 0) { this.doing = 'runs'; this.think = 0; } else return; }
    if (this.think <= 0 || q.stopped) { this.think = d < 2.6 ? THINK / 2 : THINK; this.land.follow(q.x, q.z); this.bare = clamp((5 - this.land.woods(q.x, q.z, 24)) / 4, 0, 1); if (this.pick(d)) return; this.decide(d, dx, dz, closing, his); if (q.leaping) return; }
    // It keeps the distance that it thinks safe, no more: running costs it dear. The longer it lasts the safer it wants to be; after forty seconds it leaves him behind, tree or no tree.
    const long = smooth(this.t / 45), top = Math.min(6.3, 5.85 + 0.45 * long + (d < 2.6 ? 0.4 : 0)), gap = 3.3 + 1.4 * long + 0.3 * Math.max(0, this.t - 40); let want = clamp(his * 0.9 + (gap - d) * (d < gap ? 1.25 : this.back), 2.6, top); if (this.dart > 0 || this.flight > 0) want = Math.max(want, 5.6); if (this.alone) want = 5.2; this.rush = want;
    // Nobody comes any more and no tree is near: far enough away it sits up and looks back.
    if (this.alone && d > 16) { q.runs(this.way, 0.6); if (q.v < 1.3) { this.doing = 'looks'; this.lookT = 99; q.minds(1); q.does('stand', 99, 0.09); } return; }
    // Nobody near: it stops and looks back, as they do, and then he has a chance to come up.
    if (!this.alone && d > 6.3 && this.t > 1 && this.looks < this.halts && closing < 5.5 && this.t < 22) { q.runs(this.way, 0.6); if (q.v < 1.3) { this.looks++; this.doing = 'looks'; this.lookT = H.between(0.5, 1.1); q.minds(1); q.does(H.rnd() < 0.6 ? 'stand' : 'alert', 9, 0.09); } return; }
    q.runs(this.way, this.rush);
  }
  /** Weighs all directions against each other. */
  private decide(d: number, dx: number, dz: number, closing: number, his: number): void {
    const { q, hab: H, land: L, who: w, score } = this, away = Math.atan2(dx, dz), near = clamp((5.4 - d) / 3.4, 0, 1), between = L.narrow(q.x, q.z);
    if (this.swap <= 0) { this.side = -this.side; this.swap = H.between(0.5, 1.15) * (1.25 - 0.55 * near); this.wide = H.between(0.35, 0.8) * (0.55 + 0.75 * near); }
    const course = his > 1 ? Math.atan2(w.vx, w.vz) : away, him = wrap(away + PI - q.a); if (d < 2.5 && closing > 1.6 && this.rest <= 0) { const off = wrap(away - course); this.side = Math.abs(off) > 0.12 ? (off > 0 ? 1 : -1) : H.rnd() < 0.5 ? 1 : -1; this.press++; this.dart = H.between(0.3, 0.46); this.rest = H.between(0.9, 1.5); this.wide = H.between(1.75, 2.25); this.swap = this.dart; }
    const out = this.flight > 0, { bars } = this, aim = (this.dart > 0 ? course : away) + this.side * this.wide, goal = this.t > 3 && this.dart <= 0 && !out ? this.wishes(away) : -1, T = H.trunks, to = goal >= 0 ? Math.atan2(T.x[goal] - q.x, T.z[goal] - q.z) : 0, wish = goal >= 0 ? (this.alone ? 2.2 : 0.25 + 1.3 * smooth((this.t - 4) / this.keen) + 0.06 * this.tired) : 0; let best = -1;
    for (let i = 0; i < WAYS; i++) {
      const a = (i / WAYS) * 2 * PI + q.a, s = sin(a), c = cos(a), free = L.way(q.x, q.z, a, 4.1), people = this.folk(s, c); let bar = 0; for (let j = 0; j < 32; j += 4) if (bars[j + 3] > H.now && Math.abs(wrap(a - bars[j + 2])) < 0.24 && len2(q.x - bars[j], q.z - bars[j + 1]) < 0.6) bar = 7; this.ahead(a, his); this.risk[i] = this.least;
      if (out) { score[i] = 1.1 * free + 0.5 * cos(a - q.a) - (free < 0.4 ? 5 : 0) - (this.least < 0.8 ? (0.8 - this.least) * 14 : 0) - bar - 0.5 * people; continue; }
      let k = 1.6 * cos(a - aim) + 0.4 * cos(a - q.a) + (goal >= 0 ? wish * cos(a - to) : 0) - (4.1 - free) * 0.95 - (free < 0.9 ? 6 : 0) - bar - (3 - (free < 0.9 ? 0 : L.onward(q.x + s * free, q.z + c * free, a))) * 0.5; /* and not into a dead end */
      k += 0.4 * Math.min(this.end, 5) - (this.least < 1.8 ? (1.8 - this.least) * 6 : 0); const home = len2(q.x + s * 4 - this.hx, q.z + c * 4 - this.hz); if (home > 24 && !this.alone) k -= (home - 24) * 0.3; if (d < 4.5) { const b = wrap(a - q.a); if (b * him > 0 && Math.abs(b) > Math.abs(him)) k -= 1.8 * (1 - d / 4.5); } /* it does not turn through where he comes from */ if (!between && free > 0.9 && (L.narrow(q.x + s * free, q.z + c * free) || L.narrow(q.x + s * free * 0.6, q.z + c * free * 0.6))) k -= 2.2; /* nor into a gap where it would have to come out between his feet */ k -= people; if (!H.soft(q.x + s * 2.4, q.z + c * 2.4)) k -= 0.8; /* it stays on the lawns: between bins, steps and railings nobody could run after it */ score[i] = k;
    }
    // A bench, a fence, a wall that the squares do not know: then the next best, and it remembers for a second where the way was barred. Between his feet is no way either.
    let far = -1; for (let go = 0; go < 4; go++) { best = -1; for (let i = 0; i < WAYS; i++) if (best < 0 || score[i] > score[best]) best = i; const a = (best / WAYS) * 2 * PI + q.a, he = this.risk[best] < 0.45, hit = he ? 0.5 : this.barred(a); if (hit > far) { far = hit; this.way = a; } if (hit === Infinity) return; if (hit < 1.4 && !he) { const j = this.bar; bars[j] = q.x; bars[j + 1] = q.z; bars[j + 2] = a; bars[j + 3] = H.now + 1; this.bar = (j + 4) % 32; } score[best] -= 9; }
    if (out && far < 1.4 && this.spring <= 0) this.springs(away);
  }
  /** Metres to whatever is in the way in that direction, two at most, else Infinity. Some low walls are nothing but a top to stand on: no ray from the side meets them, and only close by does it matter. */
  private barred(a: number): number { const { q, hab: H } = this, s = sin(a), c = cos(a); if (!H.under(q.x, q.z)) for (let r = 0.2; r < 0.9; r += 0.2) if (H.under(q.x + s * r, q.z + c * r)) return r; return H.may() ? H.blocked(q.x, q.z, q.x + s * 2, q.z + c * 2, 0.12) : Infinity; }
  /** Shut in on all sides: over it, whatever it is, where that is low and near and leads away from him. */
  private springs(away: number): void {
    const { q, hab: H, land: L } = this; let low = 99, to = 0, rise = 0, reach = 0; this.spring = 0.6; for (let i = 0; i < WAYS; i++) { const a = (i / WAYS) * 2 * PI + q.a, up = L.over(q.x, q.z, a), k = up + 0.3 * L.reach + 0.35 * Math.abs(wrap(a - away)) + 0.15 * Math.abs(wrap(a - q.a)); if (up && k < low) { low = k; to = a; rise = up; reach = L.reach; } }
    if (!rise) return; this.way = to; this.think = 0; q.vaults(q.x + sin(to) * reach, q.z + cos(to) * reach, rise, () => H.call('squirrel', 'rustle', q.O[0], q.O[1], q.O[2]));
  }

  /** How near he would be at the nearest within half a second, and how near at the end of it, if it ran that way: it turns and gathers speed as its legs allow, and he comes after it as his allow. */ private least = 9; private end = 9;
  private ahead(a: number, his: number): void {
    const { q, who: w } = this; let x = q.x, z = q.z, h = q.a, v = q.v, X = w.x, Z = w.z, g = Math.atan2(w.vx, w.vz), m = 99, d = 99; for (let j = 0; j < 8; j++) {
      const e = wrap(a - h), b = Math.abs(e), r = (5.2 + 5.2 / (0.35 + v)) * 0.07; h += clamp(e, -r, r); v += clamp(6 * (1 - 0.55 * smooth((b - 0.5) / 1.3) - 0.36 * smooth((b - 1.75) / 0.6)) - v, -2.24, 1.47); x += sin(h) * v * 0.07; z += cos(h) * v * 0.07;
      if (his > 0.5) { g += clamp(wrap(Math.atan2(x - X, z - Z) - g), -0.17, 0.17); X += sin(g) * his * 0.07; Z += cos(g) * his * 0.07; } d = len2(x - X, z - Z); if (d < m) m = d;
    } this.least = m; this.end = d;
  }

  /** What it costs to run that way for the sake of the people there: past somebody who walks at more than a metre, round a group in a wide curve, never through it. */
  private folk(s: number, c: number): number {
    const { q, hab: H } = this, f = H.folk; let k = 0; for (let i = 0; i < H.folks * 4; i += 4) {
      const x = f[i] - q.x, z = f[i + 1] - q.z; if (x > 9 || x < -9 || z > 9 || z < -9) continue; const r = clamp(x * s + z * c, 0.3, 5), t = r / 5, u = x + f[i + 2] * t - s * r, v = z + f[i + 3] * t - c * r, d = u * u + v * v; if (d < 4) k += (2 - Math.sqrt(d)) * (r < 2.5 ? 2.1 : 1.2);
    } return Math.min(k, 9);
  }

  // ---- trees -----------------------------------------------------------------------------------------------------------------------
  /** Seconds that it would be at a tree before him; less than nothing: he would be there first. */
  private lead(t: number): number {
    const { q, who: w } = this, T = this.hab.trunks, ax = T.x[t] - q.x, az = T.z[t] - q.z, bx = T.x[t] - w.x, bz = T.z[t] - w.z, his = len2(w.vx, w.vz), a = Math.abs(wrap(Math.atan2(ax, az) - q.a)), b = his > 1 ? Math.abs(wrap(Math.atan2(bx, bz) - Math.atan2(w.vx, w.vz))) : 0.9; return (len2(bx, bz) - 0.6) / HIS + (b / TURNS) * 0.55 - (len2(ax, az) - 0.5) / 5.7 - a * 0.11;
  }
  /** The tree that draws it, if there is one: near, and not on his side. */
  private wishes(away: number): number { const { q, land: L } = this, T = this.hab.trunks; let best = -1, low = 1e9; for (const t of L.trees) { if (t === this.shun && this.shunT > 0) continue; const x = T.x[t] - q.x, z = T.z[t] - q.z, d = len2(x, z); if (d > (this.alone ? 46 : 24 + this.tired)) continue; const k = d * (1.5 - cos(Math.atan2(x, z) - away)); if (k < low) { const far = L.open(q.x, q.z, T.x[t], T.z[t], T.girth[t] * 1.6 + 0.75) ? 0 : 8; if (k + far < low) { low = k + far; best = t; } } } return best; } /* one behind a wall draws it much less */
  /** Is there one that it would reach in time? Then it is off to it. */
  private pick(d: number): boolean {
    const need = this.need; if (need > 5 || this.dart > 0) return false; const { q, hab: H, land: L, who: w } = this, T = H.trunks, him = Math.atan2(w.x - q.x, w.z - q.z); let best = -1, high = 0;
    for (const t of L.trees) { if (t === this.shun && this.shunT > 0) continue; const x = T.x[t] - q.x, z = T.z[t] - q.z, D = len2(x, z); if (D > (this.alone ? 30 : 15 + this.tired)) continue; const by = clamp(((w.x - q.x) * x + (w.z - q.z) * z) / (D * D), 0, 1); if (by > 0.02 && len2(q.x + x * by - w.x, q.z + z * by - w.z) < 1.4) continue; /* not across his feet, even when he sits there and does nothing */ const lead = this.lead(t); let k = lead - need - 0.015 * D; if (Math.abs(wrap(Math.atan2(x, z) - him)) < 1.13 && D > d * 0.5) k -= 0.5; if (H.busy(T.x[t], T.z[t], T.girth[t] + 1.7, 0.6)) k -= 0.8; /* somebody sits or stands at its foot */ if (k > high && L.open(q.x, q.z, T.x[t], T.z[t], T.girth[t] * 1.6 + 0.75)) { high = k; best = t; } }
    if (best < 0 || !H.may() || H.blocked(q.x, q.z, q.x + (T.x[best] - q.x) * 0.9, q.z + (T.z[best] - q.z) * 0.9, 0.12) < len2(T.x[best] - q.x, T.z[best] - q.z) * 0.9 - T.girth[best] * 1.6 - 0.1) return false; this.tree = best; this.doing = 'climbs'; q.minds(0.4); q.climbs(best, () => { this.doing = 'up'; this.stage = 0; this.on(); }, this.alone ? 5 : 6.1); return true;
  }
  /** On its way to the trunk. If he gets between them it thinks again. */
  private watch(d: number): void {
    const { q, hab: H } = this, T = H.trunks, t = this.tree, D = len2(T.x[t] - q.x, T.z[t] - q.z) - T.girth[t]; if (q.place === GROUND && !q.running) { this.shun = t; this.shunT = 4; this.doing = 'runs'; this.think = 0; return; } if (this.think > 0 || D < 1.6 || q.place !== GROUND) return; this.think = THINK; if (this.lead(t) < Math.min(this.need, 0.25) - 0.42 || (d < 1.3 && D > 2.5)) { this.shun = t; this.shunT = 2.5; this.doing = 'runs'; this.think = 0; }
  }

  // ---- up there --------------------------------------------------------------------------------------------------------------------
  /** Goes on with what it does on the trunk: round to the far side, for they always keep the wood between themselves and whoever hunts them; a look round the edge; then higher, head down, and it tells everybody. */
  private on = (): void => {
    const { q, hab: H } = this; if (!q.lent) { q.does('cling', 1.2); return; } /* the game was left while it climbed: from here on it does as it likes */ const top = q.bark.top - 0.12, b = Math.atan2(this.who.x - q.bark.x, this.who.z - q.bark.z), off = wrap(q.az - b); if (this.stage === 0) this.side = off > 0 ? 1 : -1; const n = this.stage++; if (n === 2 && this.favours) this.side = this.favours;
    if (n === 0) q.scales(Math.min(top, H.between(1.5, 1.85)), wrap(b + this.side * H.between(2.45, 2.9)), this.on, 1.3); else if (n === 1) { q.minds(0); q.does('cling', H.between(0.35, 0.6), 0.12); } else if (n === 2) q.scales(Math.min(top, q.h + H.between(0.15, 0.4)), wrap(b + this.side * 1.28), this.on, 0.8); else if (n === 3) { q.minds(1); q.does('cling', H.between(0.8, 1.2), 0.12); }
    else if (n === 4) q.scales(Math.min(top, H.between(3.3, 3.8)), wrap(b + this.side * 0.42), this.on, 1.3); else if (n === 5) q.scales(q.h - 0.34, wrap(b + this.side * 0.3), this.on, 0.8); else { q.does('hang', 60, 0.14); q.minds(1); this.barks = 11; this.barkIn = 0.5; }
  };
  private perch(dt: number): void {
    const { q, hab: H } = this; if (q.place !== BARK) return; if (q.idle && this.stage < 7) { this.on(); return; } if (this.stage < 7 || (this.barkIn -= dt) > 0) return; if (this.barks > 0) { this.barks--; q.flick('bark'); if (this.barks % 3 === 1) H.call('squirrel', 'chatter', q.O[0], q.O[1], q.O[2]); this.barkIn = H.between(0.42, 0.75); } else { q.flick(); this.barkIn = H.between(1.6, 4); if (H.rnd() < 0.3) this.barks = 5; }
  }
  /** He takes a picture and cannot run meanwhile: it stops and looks back at him until he is there again. */
  waits(dt: number, who: Comer): void { const { q } = this; this.who = who; this.d = Math.max(0.01, len2(q.O[0] - who.x, q.O[2] - who.z)); if (this.doing === 'climbs' || this.doing === 'looks' || q.place !== GROUND) return; if (this.d < 5.5) { this.flees(dt); return; } q.runs(this.way, 0.6); if (q.v < 1.3) { this.doing = 'looks'; this.lookT = 0.9; q.minds(1); q.does('alert', 99, 0.1); } }
  /** Its own life again. */
  free(): void { this.q.giveBack(); }
}
