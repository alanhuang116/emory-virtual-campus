// Measurements for dev/ride.html and for node: every line of the result is a number somebody can disagree with.
import * as THREE from 'three';
import { RADIUS } from '../src/player/motor.ts';
import { Disc, Flight, pace, throwing, wing, type Throw } from '../src/player/disc.ts';
import { BOXES, Lab, LANE, LEDGES, POSTS, RACK, labHeight, labWorld, type Line } from './ride-lab.ts';

export type Results = Record<string, unknown>;
const f = (v: number, n = 3): number => +v.toFixed(n), D = Math.PI / 180;
const W = 'KeyW', S = 'KeyS', A = 'KeyA', R = 'KeyD', SH = 'ShiftLeft';

/** How deep the body is in a wall, and how far its feet are from what carries them. Must stay near zero. */
class Honest {
  worst = ''; wall = 0; float = 0; sink = 0; cam = 9; seen = 0; frames = 0; private q = new THREE.Vector3(); private d = new THREE.Vector3(); private o = new THREE.Vector3();
  constructor(private l: Lab) {}
  look(): void {
    const { l, q } = this, p = l.ctx.player, w = l.world; this.frames++; q.copy(p.position); w.resolveCapsule(q, RADIUS, 1.75); if (!l.player.motor.climb) this.wall = Math.max(this.wall, Math.hypot(q.x - p.position.x, q.z - p.position.z));
    const h = w.raycast(this.o.set(p.position.x, p.position.y + 0.45, p.position.z), this.d.set(0, -1, 0), 3), g = Math.max(labHeight(p.position.x, p.position.z), h ? h.point.y : -99); if (p.grounded && l.player.motor.pos.distanceTo(p.position) < 1e-3) { this.float = Math.max(this.float, p.position.y - g); this.sink = Math.max(this.sink, g - p.position.y); }
    // the lens: metres of free space round it, and whether something solid stands between it and the head
    const c = l.ctx.camera.position; let near = c.y - labHeight(c.x, c.z); for (let i = 0; i < 12; i++) { const a = (i / 12) * Math.PI * 2, r = w.raycast(c, this.d.set(Math.sin(a), i % 3 === 0 ? -0.5 : i % 3 === 1 ? 0 : 0.5, Math.cos(a)).normalize(), 1); if (r) near = Math.min(near, r.distance); } if (near < this.cam) { this.cam = near; this.worst = `he ${p.position.toArray().map((v) => v.toFixed(2))} lens ${c.toArray().map((v) => v.toFixed(2))} boom ${l.player.rig.dist.toFixed(2)}`; }
    this.o.set(p.position.x, p.position.y + 1.5, p.position.z); this.d.copy(c).sub(this.o); const len = this.d.length(); if (len > 0.05) { const r = w.raycast(this.o, this.d.divideScalar(len), len - 0.02); if (r && r.surface !== 'wood') this.seen++; }
  }
  get report(): Results { return { inWall: f(this.wall, 4), feetOver: f(this.float, 4), feetUnder: f(this.sink, 4), lensToSurface: f(this.cam, 3), closest: this.worst, framesBehindWall: this.seen, frames: this.frames }; }
}

/** The same keys at different frame rates must lead to the same place. */
function rates(l: Lab): Results {
  const out: Results = {}, course: [string, number, number, number, number, Line[]][] = [
    ['run, turn, sprint, stop', LANE.open + 20, 0, 0, 8, [{ at: 0, keys: W }, { at: 1.5, keys: `${W} ${R}` }, { at: 2.5, keys: `${W} ${SH}` }, { at: 4.5, keys: `${A} ${SH}` }, { at: 5.5, keys: S }, { at: 6.5, keys: '' }]],
    ['jumps', LANE.open + 20, -20, 0, 6, [{ at: 0, keys: W }, { at: 1, act: 'jump', keys: `${W} Space` }, { at: 2.5, keys: W, act: 'jump' }, { at: 4, keys: `${W} ${SH} Space`, act: 'jump' }]],
    ['stairs over', LANE.stairs, -3, 0, 7, [{ at: 0, keys: W }]], ['stairs sprint', LANE.stairs, -3, 0, 5, [{ at: 0, keys: `${W} ${SH}` }]],
    ['wall and corner', LANE.flat, -10, 0, 7, [{ at: 0, keys: `${W} ${SH}` }, { at: 2.5, keys: `${W} ${R}` }]], ['between trees', LANE.trees - 1.1, 0, 0, 8, [{ at: 0, keys: `${W}` }]], ['ledge 0.9', LANE.ledges + 10, -8, 0, 4, [{ at: 0, keys: W }, { at: 0.5, act: 'jump', keys: W }]],
  ];
  for (const [name, x, z, h, sec, script] of course) {
    const ends: THREE.Vector3[] = [], rows: string[] = []; for (const fps of [20, 30, 60, 120, 144]) { l.start(x, z, h); l.play(sec, fps, script); ends.push(l.player.motor.pos.clone()); rows.push(`${fps}: ${l.player.motor.pos.toArray().map((v) => v.toFixed(3)).join(' ')}`); }
    out[name] = { spread: f(Math.max(...ends.map((e) => e.distanceTo(ends[2]))), 5), end: rows[2] };
  }
  return out;
}

function movement(l: Lab): Results {
  const out: Results = {}, m = l.player.motor, h = new Honest(l), see = (): void => h.look();
  // start and stop
  const curve = (keys: string): Results => { l.start(LANE.open + 60, 40, 90); const v: number[] = []; let t90 = 0, x0 = 0, xs = 0, ts = 0; const run = keys.includes(SH) ? 6.2 : 3.6; l.play(5, 60, [{ at: 0, keys }, { at: 3, keys: '' }], ({ t }) => { const s = m.speed; v.push(s); if (!t90 && s > run * 0.9 * 0.97) t90 = t; if (Math.abs(t - 3) < 1e-6) x0 = m.pos.x; if (t > 3 && s === 0 && !ts) { ts = t - 3; xs = m.pos.x - x0; } }); return { top: f(Math.max(...v), 2), secondsTo90: f(t90, 2), stopSeconds: f(ts, 2), stopMetres: f(xs, 2) }; };
  out.run = curve(W); out.sprint = curve(`${W} ${SH}`);
  // turning about: seconds to run the other way, and the widest excursion
  l.start(LANE.open + 60, 40, 0); let back = 0, over = 0; const z0 = { v: 0 }; l.play(4, 60, [{ at: 0, keys: `${W} ${SH}` }, { at: 2, keys: `${S} ${SH}` }], ({ t }) => { if (Math.abs(t - 2) < 1e-6) z0.v = m.pos.z; if (t > 2) { over = Math.max(over, z0.v - m.pos.z); if (!back && m.vel.z > 5) back = t - 2; } }); out.turnBack = { seconds: f(back, 2), overshoot: f(over, 2) };
  // a circle at a sprint: the radius the feet need
  l.start(LANE.open + 60, 60, 0); const yaw0 = l.player.yaw; let minR = 99, last = NaN; l.play(4, 60, [{ at: 0, keys: `${W} ${SH}` }], ({ t, dt }) => { if (t > 1.5) l.player.yaw = yaw0 + (t - 1.5) * 1.6; const a = Math.atan2(m.vel.x, -m.vel.z), r = m.speed / Math.max(1e-6, Math.abs(Math.atan2(Math.sin(a - last), Math.cos(a - last))) / dt); if (t > 2.5) minR = Math.min(minR, r); last = a; }); out.sprintTurn = { radius: f(minR, 2), speed: f(m.speed, 2) };
  // slopes
  for (const [k, g] of [['s10', 0.1], ['s20', 0.2], ['s35', 0.35]] as const) { l.start(LANE[k], -6, 0); let up = 0; l.play(7, 60, [{ at: 0, keys: W }], ({ t }) => { if (t > 4 && t < 4.02) up = m.speed; see(); }); l.start(LANE[k], -49, 180); let down = 0; l.play(5, 60, [{ at: 0, keys: W }], ({ t }) => { if (t > 4 && t < 4.02) down = m.speed; see(); }); out[`slope ${g * 100} %`] = { up: f(up, 2), down: f(down, 2) }; }
  l.start(LANE.bank, -6, 0); l.play(5, 60, [{ at: 0, keys: `${W} ${SH}` }], see); out['bank 125 %'] = { z: f(m.pos.z, 2), y: f(m.pos.y, 2), refused: m.pos.y < 1 };
  // stairs: speed, evenness of the drawn body and of the lens
  const flow = (heading: number, z: number, keys: string): Results => { l.start(LANE.stairs, z, heading); const y: number[] = [], c: number[] = [], b: number[] = []; let v = 0, n = 0; l.play(keys.includes(SH) ? 1.55 : 2.6, 60, [{ at: 0, keys }], ({ t }) => { see(); if (t > 0.9 && Math.abs(m.grade) > 0.35) { v += m.speed; n++; y.push(m.pos.y); c.push(l.ctx.camera.position.y); b.push(l.player.figure!.object3D.position.y); } }); const acc = (q: number[]): number => { let s = 0; for (let i = 2; i < q.length; i++) s += ((q[i] - 2 * q[i - 1] + q[i - 2]) * 3600) ** 2; return Math.sqrt(s / Math.max(1, q.length - 2)); }; return { speed: f(v / Math.max(1, n), 2), frames: n, rmsVertical: { feet: f(acc(y), 1), body: f(acc(b), 1), lens: f(acc(c), 1) }, end: f(m.pos.y, 2) }; };
  out.stairsUp = flow(0, -4, W); out.stairsDown = flow(180, -13, W); out.stairsUpSprint = flow(0, -4, `${W} ${SH}`);
  // jump: tapped and held, late and early keys
  const jump = (keys: string): Results => { l.start(LANE.flat, -8, 0); let top = 0; l.play(1.5, 120, [{ at: 0.2, keys, act: 'jump' }, { at: 0.26, keys }], () => { top = Math.max(top, m.pos.y); }); const a = l.log.find((e) => e.what === 'jump')?.t ?? NaN, b = l.log.find((e) => e.what === 'land'); return { height: f(top, 2), air: f((b?.t ?? NaN) - a, 2), impact: b?.v }; };
  out.jumpHeld = jump('Space'); out.jumpTapped = jump(''); l.start(LANE.flat, -8, 0); l.play(2.4, 60, [{ at: 0.1, act: 'jump', keys: 'Space' }, { at: 0.72, act: 'jump', keys: 'Space' }]); out.jumpAgainBeforeLanding = l.log.filter((e) => e.what === 'jump').length === 2;
  // off the kerb and off the landing: coyote time
  out.ledges = LEDGES.map((hh, i) => { l.start(LANE.ledges + i * 5, -8.6, 0); l.play(2.2, 60, [{ at: 0, keys: W }, { at: 0.18, act: 'jump', keys: W }, { at: 1.1, keys: '' }], see); const c = l.log.find((e) => e.what === 'climb'); return { height: hh, top: Math.abs(m.pos.y - hh) < 0.01, climbed: c ? c.v : null, y: f(m.pos.y, 2) }; });
  l.start(LANE.ledges + 5, -8.6, 0); l.play(3, 60, [{ at: 0, keys: W }], see); out.walkIntoLedgeHalfMetre = { blocked: m.pos.y < 0.05, z: f(m.pos.z, 2) }; l.start(LANE.ledges, -8.6, 0); let low = 0; l.play(3, 60, [{ at: 0, keys: W }], () => { see(); low = Math.max(low, m.pos.y); }); out.walkOver30cm = f(low, 2);
  l.start(LANE.kerb, -20, 0); l.play(2.5, 60, [{ at: 0, keys: W }], see); out.benchStopsHim = { y: f(m.pos.y, 2), z: f(m.pos.z, 2) }; l.start(LANE.kerb, -5, 0); let lift = 0; l.play(3, 60, [{ at: 0, keys: W }], () => { see(); lift = Math.max(lift, m.pos.y); }); out.kerb = { up: f(lift, 2), events: l.log.length };
  l.start(LANE.trees, -28, 0); l.play(3, 60, [{ at: 0, keys: W }, { at: 0.1, act: 'jump', keys: W }], see); out.thinWall = { beyond: m.pos.z < -30.4, z: f(m.pos.z, 2), log: l.log.map((e) => e.what).join(' ') };
  l.start(LANE.ledges + 20, -12, 0); m.place(LANE.ledges + 20, 1.5, -12, 0); l.play(2, 60, [{ at: 0, keys: W }], see); out.dropOneAndAHalf = l.log.map((e) => `${e.what} ${e.v}`).join(', ');
  // every obstacle at a sprint, for the honesty of walls, feet and lens
  for (const [x, z, a] of [[LANE.flat, -8, 20], [LANE.hall, -2, 0], [LANE.hall, -34, 175], [LANE.trees, 0, 4], [LANE.kerb + 3, -4, -10], [LANE.stairs + 1, -26, 185]]) for (const keys of [`${W} ${SH}`, `${W} ${R}`, `${W} ${A} ${SH}`]) { l.start(x, z, a); l.play(5, 60, [{ at: 0, keys }], () => { l.player.yaw += 0.004; see(); }); }
  out.honest = h.report; return out;
}

/** The view while walking past things: how fast the boom moves, and how long a trunk hides him. */
function camera(l: Lab): Results {
  const out: Results = {}, r = l.player.rig, c = l.ctx.camera.position; const pass = (name: string, x: number, z: number, a: number, sec: number, turn = 0): void => {
    l.start(x, z, a); let fast = 0, lo = 9, last = r.dist, jerk = 0; const p = new THREE.Vector3(), q = new THREE.Vector3(), v = new THREE.Vector3(); let n = 0; l.play(sec, 60, [{ at: 0, keys: W }], ({ dt }) => { if (turn) l.player.yaw += turn * dt; n++; if (n > 20) { fast = Math.max(fast, Math.abs(r.dist - last) / dt); v.copy(c).sub(p).divideScalar(dt); if (n > 22) jerk = Math.max(jerk, v.distanceTo(q) / dt); q.copy(v); } p.copy(c); lo = Math.min(lo, r.dist); last = r.dist; }); out[name] = { boomSpeed: f(fast, 1), shortest: f(lo, 2), peakAcceleration: f(jerk, 0) };
  };
  pass('open lawn', LANE.open + 40, 0, 0, 4); pass('row of trees', LANE.trees, 2, 0, 8); pass('row of trees, view turning', LANE.trees, 2, 0, 8, 0.5); pass('into the arcade', LANE.hall, -2, 0, 5); pass('along a wall', LANE.flat + 3.8, 4, 0, 5); pass('stairs', LANE.stairs, -3, 0, 6);
  l.start(LANE.flat, -18.5, 180); l.play(1, 60, []); out.backToWall = { dist: f(r.dist, 2), toWall: f(c.z - -19.8, 2) }; l.start(LANE.open + 40, 0, 0); l.player.rig.reach = 0; l.play(3, 60, [{ at: 0, keys: W }]); out.firstPerson = { eye: f(c.y - l.ctx.player.position.y, 2), hidden: r.hidden };
  l.start(LANE.open + 40, 0, 0); const at = { x: LANE.open + 60, y: labHeight(LANE.open + 60, -5) + 1.6, z: -5 }; let settled = 0; l.player.attend(() => at); l.play(3, 60, [], ({ t }) => { const e = Math.abs(Math.atan2(at.x - r.pivot.x, -(at.z - r.pivot.z)) - 0.05 - r.yaw); if (!settled && e < 1 * D) settled = t; }); out.attend = { secondsToOneDegree: f(settled, 2) }; l.player.attend(null); return out;
}

/** Sitting down, getting up, holding still in a talk, walking by itself. */
function manners(l: Lab): Results {
  const out: Results = {}, P = l.ctx.player, m = l.player.motor, seat = { x: LANE.kerb, y: 0, z: -23.95, heading: 180 }, sitFrom = (x: number, z: number, a: number): Results => { l.start(x, z, a); l.player.sit(seat); let t0 = 0; l.play(8, 60, [], ({ t }) => { if (!t0 && P.mode === 'sit') t0 = t; }); const r = { seconds: f(t0, 2), on: f(Math.hypot(P.position.x - seat.x, P.position.z - seat.z), 3), heading: f(P.heading, 1) }; l.play(1.2, 60, [{ at: 0, keys: S }]); return { ...r, upAgain: P.mode !== 'sit', metresAway: f(Math.hypot(P.position.x - seat.x, P.position.z - seat.z), 2) }; };
  out.sitFromFront = sitFrom(LANE.kerb + 0.5, -21, 0); out.sitFromBehind = sitFrom(LANE.kerb + 0.3, -26, 180); out.sitFromSide = sitFrom(LANE.kerb - 2, -24, 90);
  l.start(LANE.open + 20, 0, 0); l.player.sit('lawn'); l.play(1, 60, []); out.lawn = P.mode; l.play(1, 60, [{ at: 0, keys: W }]); out.lawnUp = P.mode;
  l.start(LANE.open + 20, 0, 0); let left = 0; l.play(5, 60, [{ at: 0, keys: W }, { at: 0.5, run: () => l.player.hold(true, () => { left = l.t; l.player.hold(false); }) }, { at: 0.8, keys: '' }, { at: 2, keys: W }, { at: 2.1, keys: '' }, { at: 3, keys: W }]); out.hold = { leftAfterPushAt3: f(left, 2) };
  l.start(LANE.open + 20, 0, 0); const way = [[0, -8], [8, -8], [8, -20], [-4, -26]].map(([x, z]) => new THREE.Vector3(LANE.open + 20 + x, 0, z)); l.player.autopilot = way.slice(); let done = 0, off = 0; l.play(40, 60, [], ({ t }) => { if (!done && !l.player.autopilot) done = t; let b = 99; const pts = [new THREE.Vector3(LANE.open + 20, 0, 0), ...way]; for (let i = 0; i + 1 < pts.length; i++) { const a = pts[i], e = pts[i + 1], k = Math.min(1, Math.max(0, ((m.pos.x - a.x) * (e.x - a.x) + (m.pos.z - a.z) * (e.z - a.z)) / ((e.x - a.x) ** 2 + (e.z - a.z) ** 2))); b = Math.min(b, Math.hypot(m.pos.x - a.x - (e.x - a.x) * k, m.pos.z - a.z - (e.z - a.z) * k)); } off = Math.max(off, b); }); out.autopilot = { seconds: f(done, 1), metresOffPath: f(off, 2), toEnd: f(Math.hypot(m.pos.x - way[3].x, m.pos.z - way[3].z), 2) }; return out;
}

export async function player(): Promise<Results> { const l = await Lab.make(); void POSTS; return { rates: rates(l), movement: movement(l), camera: camera(l), manners: manners(l) }; }

// ---- the bicycle ------------------------------------------------------------------------------------------------------------------------
/** How far a point is inside anything solid. */
function buried(x: number, y: number, z: number): number { let d = labHeight(x, z) - y; for (const b of BOXES) { const e = Math.min(b.w / 2 - Math.abs(x - b.x), b.d / 2 - Math.abs(z - b.z), b.y + b.h - y, y - b.y); if (e > d) d = e; } for (let i = 0; i < POSTS.length; i += 5) d = Math.max(d, POSTS[i + 2] - Math.hypot(x - POSTS[i], z - POSTS[i + 1])); return d; }
/** Wheels, bars and shoulders against the exact course. */
class Wheels {
  rim = 0; body = 0; float = 0; where = ''; high = ''; hurt = ''; frames = 0; minGap = 9; constructor(private l: Lab) {}
  look(): void {
    const a = this.l.bike, c = a.cycle; if (!c) return; this.frames++; const p = this.l.ctx.player, yaw = (p.heading * Math.PI) / 180, s = Math.sin(yaw), k = -Math.cos(yaw), at = (a as unknown as { cur: { at: { x: number; y: number; z: number; pitch: number; lean: number } } }).cur.at, r = c.radius, h = c.base / 2;
    for (const e of [1, -1]) { const x = at.x + s * h * e * Math.cos(at.pitch), z = at.z + k * h * e * Math.cos(at.pitch), y = at.y + h * e * Math.sin(at.pitch); let touch = -9; for (let i = 0; i < 48; i++) { const w = (i / 48) * Math.PI * 2, d = buried(x + s * r * Math.sin(w), y + r - r * Math.cos(w), z + k * r * Math.sin(w)); if (d > touch) touch = d; if (d > this.rim) { this.rim = d; this.where = `x ${x.toFixed(2)} y ${y.toFixed(2)} z ${z.toFixed(2)} at ${((w * 180) / Math.PI).toFixed(0)} deg, v ${c.v.toFixed(1)}`; } } if (c.onF && c.onR && -touch > this.float) { this.float = -touch; this.high = `x ${x.toFixed(2)} y ${y.toFixed(2)} z ${z.toFixed(2)} v ${c.v.toFixed(1)}`; } }
    for (const [ahead, side, up] of [[0.17, 0.3, 1.03], [0.17, -0.3, 1.03], [-0.05, 0.24, 1.4], [-0.05, -0.24, 1.4], [0.05, 0, 1.65]]) { const o = side + at.lean * up; const d = buried(at.x + s * ahead - k * o, at.y + up, at.z + k * ahead + s * o); if (d > this.body) { this.body = d; this.hurt = `x ${at.x.toFixed(2)} z ${at.z.toFixed(2)} yaw ${p.heading.toFixed(0)} v ${c.v.toFixed(1)} part ${ahead} ${side} ${up}`; } }
    for (const q of this.l.folk.l) for (const e of [0.5, 0, -0.5]) this.minGap = Math.min(this.minGap, Math.hypot(q[0] - at.x - s * e, q[1] - at.z - k * e));
  }
  get report(): Results { return { rimInside: f(this.rim, 3), bodyInside: f(this.body, 3), wheelsOver: f(this.float, 3), where: this.where, high: this.high, hurt: this.hurt, frames: this.frames }; }
}

export async function bike(): Promise<Results> {
  const l = await (await Lab.make()).withBike(), out: Results = {}, B = l.bike, c = () => B.cycle!, h = new Wheels(l), see = (): void => h.look(), O = LANE.open + 20;
  // the same keys at every frame rate
  const course: [string, number, number, number, number, Line[]][] = [
    ['grass, slalom, brake', O, 40, 0, 12, [{ at: 0, keys: W }, { at: 2, keys: `${W} ${R}` }, { at: 3, keys: `${W} ${A} ${SH}` }, { at: 5, keys: `${W} ${SH}` }, { at: 7, keys: `${R}` }, { at: 9, keys: S }, { at: 11, keys: '' }]],
    ['kerb and hop', LANE.kerb + 3, 2, 0, 7, [{ at: 0, keys: W }, { at: 5.2, act: 'jump' }]], ['slope', LANE.s10, 0, 0, 9, [{ at: 0, keys: `${W} ${SH}` }, { at: 6, keys: '' }]],
    ['wall at an angle', 0.6, -8, 32, 6, [{ at: 0, keys: W }]], ['trees', LANE.trees - 1.1, 6, 0, 8, [{ at: 0, keys: `${W} ${SH}` }]], ['stairs', LANE.stairs, 4, 0, 6, [{ at: 0, keys: `${W} ${SH}` }]],
  ];
  const rate: Results = {}; for (const [name, x, z, a, sec, script] of course) {
    const ends: number[][] = [], spots: string[] = []; for (const fps of [20, 30, 60, 120, 144]) { l.mount(x, z, a); l.play(sec, fps, script, see); ends.push([c().rx, c().yR, c().rz, c().yaw]); spots.push([c().rx, c().yR, c().rz].map((v) => v.toFixed(3)).join(' ')); }
    rate[name] = { spread: f(Math.max(...ends.map((e) => Math.hypot(...e.map((v, i) => v - ends[2][i])))), 5), end: spots[2] };
  } out.rates = rate;
  // speeds, effort, brakes
  const cruise = (keys: string, x: number, z: number, a: number, sec: number): Results => { l.mount(x, z, a); let t80 = 0, top = 0; l.play(sec, 60, [{ at: 0, keys }], ({ t }) => { see(); if (!t80 && c().v > (keys.includes(SH) ? 8.5 : 4) * 0.8) t80 = t; top = Math.max(top, c().v); }); return { top: f(top, 2), secondsTo80: f(t80, 1) }; };
  out.easy = cruise(W, 7, 90, 0, 14); out.hard = cruise(`${W} ${SH}`, 7, 90, 0, 18); out.hardOnGrass = cruise(`${W} ${SH}`, O, 60, 90, 18);
  const from = (v: number, x: number, z: number, keys: string): Results => { l.mount(x, z, 0); c().v = v; const g = c().gone; let t = 0; for (; t < 120 && c().v > 0.01; t += 0.5) l.play(0.5, 60, [{ at: 0, keys }]); return { metres: f(c().gone - g, 1), seconds: f(t, 1) }; };
  out.coasting = { asphalt: from(5, 7, 90, ''), grass: from(5, O, 60, '') }; out.braking = { 'from 4 m/s': from(4, 7, 90, S), 'from 8 m/s': from(8, 7, 90, S) };
  for (const [k, g] of [['s10', 0.1], ['s20', 0.2]] as const) { const up: number[] = []; for (const keys of [W, `${W} ${SH}`]) { l.mount(LANE[k], 0, 0); let v = 9; l.play(9, 60, [{ at: 0, keys }], () => { see(); if (c().yR > 0.4 && c().yF < g * 39) v = c().v; }); up.push(f(v, 1)); } l.mount(LANE[k], -48, 180); let dn = 0; l.play(8, 60, [{ at: 0, keys: W }, { at: 1, keys: '' }], () => { see(); dn = Math.max(dn, c().v); }); out[`slope ${g * 100} %`] = { upEasyAndHard: up, downCoasting: f(dn, 1) }; }
  // bends
  for (const [name, keys, sec] of [['easy', W, 6], ['hard', `${W} ${SH}`, 12]] as const) { l.mount(O, 60, 0); let lean = 0, yaw0 = 0, t90 = 0; const at = (): { lean: number } => (B as unknown as { cur: { at: { lean: number } } }).cur.at; l.play(sec + 6, 60, [{ at: 0, keys }, { at: sec, keys: `${keys} ${R}` }], ({ t }) => { see(); if (t < sec) yaw0 = c().yaw; else { lean = Math.max(lean, at().lean); if (!t90 && Math.abs(Math.atan2(Math.sin(c().yaw - yaw0), Math.cos(c().yaw - yaw0))) > Math.PI / 2) t90 = t - sec; } }); out[`turn ${name}`] = { speed: f(c().v, 1), radius: f(1 / c().bend, 1), leanDegrees: f(lean / D, 1), secondsFor90: f(t90, 1), sideways: f(c().v ** 2 * c().bend, 1) }; }
  // steps, stairs, walls, trunks
  const run = (name: string, x: number, z: number, a: number, sec: number, keys: string, y?: number): void => { l.mount(x, z, a, y); let low = 99; l.play(sec, 60, [{ at: 0, keys }], ({ t }) => { see(); if (t > 1.6) low = Math.min(low, c().v); }); out[name] = { front: [c().rx + Math.sin(c().yaw) * 1.06, c().yF, c().rz - Math.cos(c().yaw) * 1.06].map((v) => f(v, 2)), speed: f(c().v, 1), slowest: f(low, 1), bumps: l.log.filter((e) => e.what === 'bump').map((e) => e.v) }; };
  run('kerb', LANE.kerb + 3, 2, 0, 7, W); run('kerb, hard', LANE.kerb + 3, 12, 0, 6, `${W} ${SH}`); run('stairs up', LANE.stairs, 6, 0, 8, `${W} ${SH}`); run('stairs down', LANE.stairs, -12, 0, 5, W, 1.6); run('bank', LANE.bank, 4, 0, 8, `${W} ${SH}`); run('bench', LANE.kerb, -14, 0, 6, W, 0.13);
  run('wall head on', 0, 10, 0, 8, `${W} ${SH}`); run('wall at 32 degrees', 0.6, -8, 32, 4, `${W} ${SH}`); run('wall, steering into it', 1.5, -8, 20, 5, `${W} ${R}`); for (const o of [0, 0.2, -0.3, 0.5]) run(`trunk ${o} m off the middle`, LANE.trees - 1.1 + o, 10, 0, 9, `${W} ${SH}`); run('arcade', LANE.hall, 6, 0, 9, `${W} ${SH}`);
  l.mount(LANE.kerb - 3, -23.8, 90); l.play(8, 60, [{ at: 0, keys: `${W} ${R}` }, { at: 3, keys: `${W} ${A}` }, { at: 6, keys: S }], see); l.mount(7, 60, 0); let top = 0, air = 0; l.play(6, 60, [{ at: 0, keys: W }, { at: 4, act: 'jump' }], ({ dt }) => { see(); top = Math.max(top, Math.min(c().yF, c().yR)); if (c().air) air += dt; }); out.hop = { height: f(top, 2), air: f(air, 2), landing: l.log.filter((e) => e.what === 'bump').map((e) => e.v) };
  out.honest = h.report;
  // people: standing, abreast, crossing, coming, walking ahead
  const folk = (name: string, list: number[][], keys = W, script: Line[] = []): void => { l.folk.l = []; l.mount(O, 40, 0); l.folk.l = list.map((q) => q.slice()); const w = new Wheels(l); let low = 9, aside = 0; l.play(9, 60, [{ at: 0, keys }, ...script], ({ t }) => { w.look(); if (t > 1.5) low = Math.min(low, c().v); aside = Math.max(aside, Math.abs(c().rx - O)); }); out[`people: ${name}`] = { nearest: f(w.minGap, 2), slowest: f(low, 1), aside: f(aside, 1), past: f(40 - c().rz, 0) }; l.folk.l = []; };
  folk('one stands in the way', [[O, 25, 0, 0]]); folk('one stands, at full speed', [[O + 0.2, 10, 0, 0]], `${W} ${SH}`); folk('three abreast', [[O - 0.7, 22, 0, 0], [O, 22, 0, 0], [O + 0.7, 22, 0, 0]]); folk('one crosses', [[O - 5, 24, 1.3, 0]]); folk('two come toward him', [[O - 0.4, 10, 0, 1.4], [O + 0.4, 10, 0, 1.4]]); folk('a wall of people', Array.from({ length: 12 }, (_, i) => [O - 5 + i * 0.9, 22, 0, 0])); folk('two walk ahead', [[O - 0.4, 34, 0, -1.3], [O + 0.4, 34, 0, -1.3]]); folk('a ring of people', Array.from({ length: 36 }, (_, i) => [O + 6 * Math.sin((i / 18) * Math.PI), 40 + 6 * Math.cos((i / 18) * Math.PI), 0, 0]).filter((_, i) => i < 24), `${W} ${SH}`, [{ at: 4, keys: `${W} ${R}` }, { at: 6, keys: `${W} ${A}` }]);
  // out of the rack and back
  const rack = (i: number, x: number, z: number, yaw: number): Results => { const [bx, bz, ba] = RACK[i], ahead = Math.sin(ba * D); l.start(x, z, yaw); l.play(0.4, 60, []); const label = l.interact.interactable()?.label?.en ?? 'nothing'; l.input.fire('use'); let t0 = 0; l.play(3.2, 60, [], ({ t }) => { if (!t0 && B.riding && !(B as unknown as { roll: { dir: number } }).roll.dir) t0 = t; }); if (!B.riding) return { label, riding: false }; const moved = (c().rx + Math.sin(c().yaw) * 0.53 - bx) * ahead, sec = t0; l.play(3, 60, [{ at: 0, keys: W }]); const v = c().v; let off = 0; l.play(4, 60, [{ at: 0, act: 'use' }], ({ t }) => { if (!off && !B.riding) off = t; }); const p = l.ctx.player; const left = B.markers().slice().sort((a, b) => Math.hypot(a.at.x - p.position.x, a.at.z - p.position.z) - Math.hypot(b.at.x - p.position.x, b.at.z - p.position.z))[0]; return { label, rolled: f(moved, 2), seconds: f(sec, 1), speed: f(v, 1), offAfter: f(off, 1), mode: p.mode, beside: left ? f(Math.hypot(p.position.x - left.at.x, p.position.z - left.at.z), 2) : null, bz }; };
  out['rack, from behind'] = rack(1, LANE.flat - 8.6, 20.6, 90); out['rack, last one, from its front'] = rack(3, LANE.flat - 8.6, 21.8, 90); const n0 = l.props.taken.size; l.start(LANE.open + 40, 0, 0); l.play(1.5, 60, []); out.home = { takenBefore: n0, takenAfter: l.props.taken.size, markers: B.markers().length };
  l.mount(O, 40, 0); l.play(3, 60, [{ at: 0, keys: W }, { at: 1, act: 'bell' }]); l.player.teleport(LANE.flat, 0, 0); l.play(0.5, 60, []); out.teleportWhileRiding = { riding: B.riding, bells: l.folk.rang, mode: l.ctx.player.mode, x: f(l.ctx.player.position.x, 1) };
  l.start(LANE.flat - 9.5, 20.9, 90); l.play(4, 60, [{ at: 0, keys: W }]); out.walkIntoTheRack = { x: f(l.ctx.player.position.x + 7, 2) };
  return out;
}

// ---- the disc -------------------------------------------------------------------------------------------------------------------
/** The same air on a complete rigid body, wobble and all, in steps of a quarter of a millisecond: what the quick reckoning of the game has to agree with. */
function whole(t: Throw, w: { x: number; z: number }): { x: number; y: number; z: number; t: number; top: number } {
  const IA = 0.002352, ID = 0.001219, M = 0.175, A = 0.057, WD = 0.269, cy = Math.cos(t.yaw), sy = Math.sin(t.yaw), e = t.climb + t.nose, v = new THREE.Vector3(sy * Math.cos(t.climb), Math.sin(t.climb), -cy * Math.cos(t.climb)).multiplyScalar(t.speed), right = new THREE.Vector3(cy, 0, sy), ahead = new THREE.Vector3(sy * Math.cos(e), Math.sin(e), -cy * Math.cos(e)), n = right.clone().cross(ahead).applyAxisAngle(ahead, -t.bank).normalize(), p = new THREE.Vector3(t.x, t.y, t.z), om = n.clone().multiplyScalar(-t.spin);
  type St = THREE.Vector3[]; const rate = ([, vv, nn, ww]: St, y: number): St => {
    const k = Math.pow(Math.min(10, Math.max(0.2, y)) / 10, 0.22), u = vv.clone().sub(new THREE.Vector3(w.x * k, 0, w.z * k)), V = u.length(), q = 0.5 * 1.18 * V * V * A, uh = u.clone().divideScalar(V), un = uh.dot(nn), a = Math.asin(-un), flat = uh.clone().addScaledVector(nn, -un).normalize(), r = flat.clone().cross(nn), lift = nn.clone().addScaledVector(uh, -un).normalize();
    const [cl, cd, cm] = wing(a), acc = lift.multiplyScalar((cl * q) / M).addScaledVector(uh, (-cd * q) / M); acc.y -= 9.795; const al = ww.dot(nn), wt = ww.clone().addScaledVector(nn, -al), T = r.multiplyScalar(cm * q * WD).addScaledVector(wt, -0.0052 * q * WD).addScaledVector(nn, -3.4e-5 * al * q * WD), I = ww.clone().multiplyScalar(ID).addScaledVector(nn, (IA - ID) * al); T.sub(ww.clone().cross(I)); const ta = T.dot(nn);
    return [vv.clone(), acc, ww.clone().cross(nn), T.clone().divideScalar(ID).addScaledVector(nn, ta * (1 / IA - 1 / ID))]; };
  let s: St = [p, v, n, om], time = 0, top = p.y; const h = 1 / 4000, plus = (a: St, b: St, k: number): St => a.map((q, i) => q.clone().addScaledVector(b[i], k));
  // the turning of the body frame matters only for the axis; its moment of momentum is written with the axis itself, so no body frame is needed
  while (s[0].y > 0 && time < 12) { const a = rate(s, s[0].y), b = rate(plus(s, a, h / 2), s[0].y), c = rate(plus(s, b, h / 2), s[0].y), d = rate(plus(s, c, h), s[0].y); s = s.map((q, i) => q.clone().addScaledVector(a[i], h / 6).addScaledVector(b[i], h / 3).addScaledVector(c[i], h / 3).addScaledVector(d[i], h / 6)); s[2].normalize(); time += h; top = Math.max(top, s[0].y); }
  return { x: s[0].x, y: s[0].y, z: s[0].z, t: time, top };
}
export function disc(): Results {
  const out: Results = {}, F1 = new Flight(1100), none = { x: 0, z: 0 }, sea = (): number => -0.036; const go = (o: Partial<Throw>, w = none): { far: number; right: number; time: number; top: number; end: number } => { const t = { ...throwing(), y: 1.2, yaw: 0, ...o }; F1.fly(t, w, sea); const k = (F1.count - 1) * 3; let top = 0; for (let i = 0; i < F1.count; i++) top = Math.max(top, F1.p[i * 3 + 1]); return { far: f(-F1.p[k + 2], 1), right: f(F1.p[k], 1), time: f((F1.count - 1) / 90, 2), top: f(top, 1), end: f(F1.speedAt(F1.count - 1), 1) }; };
  // against the whole body
  const list: [string, Partial<Throw>, { x: number; z: number }][] = [['flat, 14 m/s', { speed: 14, climb: 0.1, nose: 0.1, bank: 0.1 }, none], ['soft, 9 m/s', { speed: 9, climb: 0.2, nose: 0.15, bank: 0.05 }, none], ['hard, 22 m/s', { speed: 22, climb: 0.12, nose: 0.06, bank: 0.15 }, none], ['left side high', { speed: 16, climb: 0.15, nose: 0.08, bank: -0.45 }, none], ['against 5 m/s of wind', { speed: 15, climb: 0.12, nose: 0.05, bank: 0.1 }, { x: 0, z: 5 }], ['wind from the left', { speed: 15, climb: 0.12, nose: 0.05, bank: 0.1 }, { x: 5, z: 0 }], ['little spin', { speed: 14, climb: 0.1, nose: 0.1, bank: 0.1, spin: 25 }, none]];
  out.wholeBody = Object.fromEntries(list.map(([k, o, w]) => { const t = { ...throwing(), y: 1.2, ...o }, a = whole(t, w), b = go(o, w); return [k, { game: [b.far, b.right, b.time, b.top], whole: [f(-a.z, 1), f(a.x, 1), f(a.t, 2), f(a.top, 1)], apart: f(Math.hypot(b.far + a.z, b.right - a.x), 2) }]; }));
  // the best angles
  const scan = (speed: number): Results => { let far = 0, fa = 0, long = 0, la = 0; for (let c = 0; c <= 60; c += 1) { let b: ReturnType<typeof go> | null = null; for (let bank = -0.1; bank <= 0.5; bank += 0.05) { const r = go({ speed, climb: c * D, nose: 0.02, bank }); if (!b || r.far > b.far) b = r; } if (b!.far > far) { far = b!.far; fa = c; } const q = go({ speed, climb: c * D, nose: 0.02, bank: 0.1 }); if (q.time > long) { long = q.time; la = c; } } return { farthest: far, atDegrees: fa, longest: long, atDegreesToo: la }; };
  out.best = { '14 m/s': scan(14), '20 m/s': scan(20), '25 m/s': scan(25) };
  out.bankAt20 = [-30, -20, -10, -6, 0, 6, 10, 20, 30].map((b) => { const r = go({ speed: 20, climb: 10 * D, nose: 0, bank: b * D }); return [b, r.far, r.right, r.time]; });
  out.wind = Object.fromEntries(([['calm', 0, 0], ['5 m/s against', 0, 5], ['5 m/s behind', 0, -5], ['5 m/s from the left', 5, 0]] as [string, number, number][]).map(([k, x, z]) => { const r = go({ speed: 16, climb: 0.14, nose: 0.05, bank: 0.12 }, { x, z }); return [k, [r.far, r.right, r.time, r.top]]; }));
  // thrown to somebody: does it get there, how does it arrive, what does the reckoning cost
  const aims: Results = {}; for (const d of [6, 10, 15, 20, 28, 38]) { let worst = 0, bad = '', hard = 0; for (const bank of [0.1, 0.5, -0.4]) for (const w of [none, { x: 4, z: 0 }, { x: 0, z: 5 }, { x: -2, z: -4 }]) { const t = { ...throwing(), speed: pace(d), bank, yaw: 0 }, m = F1.aim(t, d * 0.6, 1.25, -d * 0.8, w); if (m > worst) { worst = m; bad = `bank ${bank} wind ${w.x} ${w.z}`; } hard = Math.max(hard, t.speed); } const t = { ...throwing(), speed: pace(d) }; F1.aim(t, 0, 1.25, -d, none); const r = go(t); let i = 0; while (i < F1.count - 1 && -F1.p[i * 3 + 2] < d) i++; aims[`${d} m`] = { missed: f(worst, 2), bad: worst > 0.1 ? bad : undefined, speed: f(t.speed, 1), hardest: f(hard, 1), climb: f(t.climb / D, 0), seconds: f(i / 90, 2), arrivesAt: f(F1.speedAt(i), 1), sinking: f(((F1.p[i * 3 + 1] - F1.p[i * 3 - 2]) * 90), 1), top: r.top, axis: [F1.n[i * 3], F1.n[i * 3 + 1], F1.n[i * 3 + 2]].map((v) => f(v, 2)) }; }
  out.aim = aims; { const t0 = performance.now(); for (let i = 0; i < 400; i++) { const t = { ...throwing(), speed: pace(20) }; F1.aim(t, i % 7, 1.25, -20, none); } const a = (performance.now() - t0) / 400, t1 = performance.now(); for (let i = 0; i < 400; i++) go({ speed: 14 }); out.cost = { aimMs: f(a, 3), flightMs: f((performance.now() - t1) / 400, 3) }; }
  // the ground: how far it skips, slides or rolls, and whether it comes to rest as a disc does
  const w = labWorld(), O2 = LANE.open + 40, lie = (name: string, o: Partial<Throw>, x = O2, z = 60): void => { const d = new Disc(w), t = { ...throwing(), x, z, y: labHeight(x, z) + 1.2, ...o }; let lands = 0, hits = 0; d.onLand = () => { lands++; }; d.onHit = () => { hits++; }; d.launch(t, none); let i = 0, deep = 0, first: THREE.Vector3 | null = null, hop = 0; for (; i < 90 * 20 && d.state !== 'rest'; i++) { d.step(); if (d.state !== 'air') { first ??= d.pos.clone(); const g = Math.max(labHeight(d.pos.x, d.pos.z), w.floorHeight(d.pos.x, d.pos.z, d.pos.y + 0.4)), low = d.pos.y - 0.135 * Math.sqrt(Math.max(0, 1 - d.axis.y ** 2)) - g; deep = Math.max(deep, -low); hop = Math.max(hop, low); } } out[`lands: ${name}`] = { air: f(-(first!.z - z), 1), then: f(Math.hypot(d.pos.x - first!.x, d.pos.z - first!.z), 1), seconds: f(i / 90, 1), touches: lands, hits, hop: f(hop, 2), deep: f(deep, 3), lies: f(d.axis.y, 2), rest: d.state === 'rest' }; };
  lie('flat and fast', { speed: 13, climb: 0.02, nose: 0.05 }); lie('soft', { speed: 8, climb: 0.15 }); lie('left side low', { speed: 13, climb: 0.05, bank: 0.7 }); lie('right side low, a roller', { speed: 14, climb: 0.02, bank: -1.25, nose: 0 }); lie('steep', { speed: 10, climb: 0.9, nose: 0.3 }); lie('on asphalt', { speed: 13, climb: 0.02, nose: 0.05 }, 7, 60); lie('against a wall', { speed: 13, climb: 0.1 }, 0, -8); { const t = { ...throwing(), x: LANE.trees - 1.12, y: 1.2, z: 4, speed: 14 }; F1.aim(t, LANE.trees - 1.14, 1.2, -5, none); lie('against a trunk', { speed: t.speed, climb: t.climb, yaw: t.yaw, bank: t.bank }, t.x, t.z); }
  return out;
}

/** Numbers about a game of frisbee, from its events and from how the disc moves in the picture. */
class Watch {
  throws = 0; caught = 0; mine = 0; lands = 0; rows: number[] = []; jumps = 0; fast = 0; far = 0; ms = 0; frames = 0; worst = 0; private was = new THREE.Vector3(); private t0 = 0; gaps: number[] = []; private low = false; loose = 0; private seen = false;
  constructor(private l: Lab) {
    const { events } = l.ctx; events.on('disc:throw', () => { this.throws++; this.gaps.push(l.ctx.time.now - this.t0); this.t0 = l.ctx.time.now; }); events.on('disc:catch', (e) => { if (e.by === 'player') this.mine++; if (!this.low) this.caught++; this.low = false; this.rows.push(e.row); }); events.on('disc:land', () => { if (!this.low) { this.lands++; this.low = true; } });
  }
  look(dt: number): void {
    const g = this.l.disc, o = (g as unknown as { object: THREE.Object3D | null }).object, w = g.lawn!; if (!o || !g.mates.length) { this.seen = false; return; } this.frames++; if (g.phase === 'loose') this.loose += dt; if (this.seen) { const v = o.position.distanceTo(this.was) / dt; this.fast = Math.max(this.fast, v); if (v > 34) { this.jumps++; if (this.jumps < 4) console.log('jump', this.l.ctx.time.now.toFixed(2), g.phase, v.toFixed(0), this.was.toArray().map((q) => q.toFixed(2)).join(), o.position.toArray().map((q) => q.toFixed(2)).join()); } } this.seen = true; this.was.copy(o.position); this.far = Math.max(this.far, Math.hypot(o.position.x - w.x, o.position.z - w.z));
  }
  get report(): Results { const n = this.gaps.length, s = this.gaps.slice(1); return { throws: this.throws, caughtInTheAir: f(this.caught / Math.max(1, this.throws), 3), secondsBetweenThrows: f(s.reduce((a, b) => a + b, 0) / Math.max(1, n - 1), 2), longestWait: f(Math.max(0, ...s), 1), inTheGrass: `${f((100 * this.loose) / Math.max(1e-3, this.frames / 60), 1)} %`, bestRow: Math.max(0, ...this.rows), jumpsInThePicture: this.jumps, fastestInThePicture: f(this.fast, 1), farthestFromTheMiddle: f(this.far, 1) }; }
}
/** Somebody who plays along: looks to whoever has the disc, presses E so many seconds before it arrives, and throws by a tap or by aiming. */
function partner(l: Lab, w: Watch, early: number, how: 'tap' | 'aim' | 'bend', o: { walk?: boolean } = {}): (f: { t: number; dt: number }) => void {
  let down = 0, since = 0, turn = 0; const g = l.disc, own = g as unknown as { has: unknown; to: unknown; mine: unknown }, key = (s: number): void => { l.input.press('KeyE', true); l.input.fire('use'); down = s; };
  return ({ dt }) => {
    w.look(dt); const p = l.ctx.player.position, d = g.disc; if (down > 0 && (down -= dt) <= 0) l.input.press('KeyE', false); l.input.press(R, how === 'bend' && down > 0); l.input.press(W, !!o.walk && own.has !== 'me' && Math.floor(l.t / 3) % 2 === 0); const see = own.has === 'me' ? g.mates[turn % 3] : own.has && own.has !== 'me' ? (own.has as { x: number; z: number }) : d.pos; if (see) l.player.yaw = Math.atan2(see.x - p.x, p.z - see.z) + (own.has === 'me' ? 0.08 : 0); l.player.pitch = 0;
    if (own.has === 'me' && g.phase === 'hold') { since += dt; if (since > 0.7 && down <= 0) { since = -9; turn++; key(how === 'tap' ? 0.08 : 0.9); } } else { if (g.phase === 'air') since = 0; if (own.to === 'me' && g.phase === 'air' && !own.mine && down <= 0) { const q = d.flight; let best = 1e9, at = 0; for (let i = d.tick; i < q.count; i++) { const e = Math.hypot(q.p[i * 3] - p.x, q.p[i * 3 + 2] - p.z); if (e < best) { best = e; at = i; } } if ((at - d.tick) / 90 <= early && at > d.tick - 30) key(0.08); } }
  };
}
/** Ten minutes of the students alone, then the visitor plays along, early and late, tapping and aiming, standing and running about, in wind; then he walks away with the disc. */
export async function frisbee(): Promise<Results> {
  const out: Results = {}, enter = (l: Lab): void => { for (let i = 0; i < 6 && !l.disc.joined; i++) { const m = l.disc.mates[0]; l.player.teleport(m.x - 1.5, m.z + 1.5, 45); l.play(0.4, 60, []); l.input.fire('use'); } l.player.teleport; }, make = async (wind = [0, 0]): Promise<Lab> => { const l = await (await Lab.make()).withDisc(); l.ctx.env.wind.set(wind[0], 0, wind[1]); const w = l.disc.lawn!; l.start(w.x - 11, w.z + 8, 55); return l; };
  { const l = await make(), w = new Watch(l), a = performance.now(); l.start(l.disc.lawn!.x - 40, l.disc.lawn!.z, 90); l.play(600, 60, [], ({ dt }) => w.look(dt)); out.lawn = { ...l.disc.lawn, freeOf: 20 }; out['alone, 10 min'] = { ...w.report, fastestRunner: f(Math.max(...l.puppets.map((p) => p.fastest)), 1), msPerFrame: f((performance.now() - a) / 36000, 4) }; }
  { const l = await make([5, -4]), w = new Watch(l); l.play(300, 60, [], ({ dt }) => w.look(dt)); out['alone, wind 6.4 m/s'] = w.report; }
  for (const [name, early, how, o, wind, fps = 60] of [['30 fps', 0.5, 'aim', {}, [0, 0], 30], ['144 fps', 0.5, 'aim', {}, [0, 0], 144], ['E 0.9 s early, tap', 0.9, 'tap', {}, [0, 0]], ['E 0.5 s early, aimed', 0.5, 'aim', {}, [0, 0]], ['E 0.25 s early, bent', 0.25, 'bend', {}, [0, 0]], ['E just in time', 0.08, 'tap', {}, [0, 0]], ['E 1.3 s early', 1.3, 'tap', {}, [0, 0]], ['walks about', 0.5, 'aim', { walk: true }, [0, 0]], ['in wind', 0.4, 'aim', {}, [4, 3]]] as [string, number, 'tap' | 'aim' | 'bend', { walk?: boolean }, number[], number?][]) {
    const l = await make(wind), w = new Watch(l), n = { toMe: 0, mine: 0, gotMine: 0 }; let last = '' as unknown, mine = false; const own = l.disc as unknown as { by: unknown; to: unknown }; l.play(1, 60, []); enter(l);
    const bot = partner(l, w, early, how, o); let phase = ''; l.play(180, fps, [], (q) => { bot(q); const g = l.disc; if (g.phase === 'air' && phase !== 'air') { mine = own.by === 'me'; last = own.to; if (last === 'me') n.toMe++; if (mine) n.mine++; } if (g.phase === 'hold' && phase === 'air' && mine) n.gotMine++; phase = g.phase; });
    out[name] = { joined: l.disc.joined, thrownToHim: n.toMe, heCaught: w.mine, share: f(w.mine / Math.max(1, n.toMe), 2), heThrew: n.mine, caughtFromHim: n.gotMine, passesPerMinute: f(w.throws / 3, 1), bestRow: Math.max(0, ...w.rows), jumps: w.jumps, inTheGrass: w.report.inTheGrass };
  }
  // ---- manners: how he gets out of it, and what becomes of the disc ----
  const has = (l: Lab): unknown => (l.disc as unknown as { has: unknown }).has, own = async (): Promise<Lab> => { const l = await make(), w = new Watch(l), bot = partner(l, w, 0.5, 'tap'); l.play(1, 60, []); enter(l); for (let i = 0; i < 1200 && has(l) !== 'me'; i++) l.play(0.05, 60, [], bot); l.input.press('KeyE', false); return l; }, state = (l: Lab): Results => ({ joined: l.disc.joined, disc: has(l) === 'me' ? 'with him' : has(l) ? 'with a student' : l.disc.phase, inHisHand: !!l.player.carried, prompt: l.interact.only ? 'only the disc' : 'free' });
  { const l = await own(), q0 = state(l), hud = [l.disc.activity()?.id, l.interact.interactable()?.label?.en, l.disc.markers().length]; l.disc.quit(); l.play(2, 60, []); const a = state(l); l.play(6, 60, []); out['G with the disc'] = { before: q0, hud, after2s: a, after8s: state(l) }; }
  { const l = await own(), x = l.ctx.player.position.x - l.disc.lawn!.x, z = l.ctx.player.position.z - l.disc.lawn!.z; l.player.yaw = Math.atan2(x, -z); l.play(9, 60, [{ at: 0, keys: `${W} ${SH}` }]); const a = state(l), d = Math.hypot(l.ctx.player.position.x - l.disc.lawn!.x, l.ctx.player.position.z - l.disc.lawn!.z); l.play(30, 60, []); out['runs away with it'] = { metres: f(d, 0), then: a, after30s: state(l) }; }
  { const l = await own(); l.player.teleport(0, 0, 0); const a = state(l); l.play(1, 60, []); out['through the map'] = { at: a, people: l.disc.mates.length }; }
  { const l = await own(); l.player.sit('lawn'); l.play(0.2, 60, []); const a = state(l); l.play(20, 60, []); out['sits down'] = { at: a, after20s: state(l) }; }
  { const l = await make(); l.play(5, 60, []); l.ctx.env.rain = 0.8; l.play(12, 60, []); const a = [l.disc.mates.length, l.disc.markers().length]; l.ctx.env.rain = 0; l.start(l.disc.lawn!.x - 90, 0, 0); l.play(2, 60, []); out.rain = { peopleAndMarks: a, backWhenItStops: l.disc.mates.length }; }
  { const l = await make(), w = new Watch(l); l.play(1, 60, []); enter(l); let hits = 0, was = ''; l.play(120, 60, [], ({ dt }) => { w.look(dt); const p = l.ctx.player.position, see = has(l), at = see && see !== 'me' ? (see as { x: number; z: number }) : l.disc.disc.pos; l.player.yaw = Math.atan2(at.x - p.x, p.z - at.z); if (was === 'air' && l.disc.phase === 'loose' && Math.hypot(l.disc.disc.pos.x - p.x, l.disc.disc.pos.z - p.z) < 0.6) hits++; was = l.disc.phase; }); out['never presses a key'] = { throws: w.throws, hitHim: hits, inTheGrass: w.report.inTheGrass, jumps: w.jumps }; }
  return out;
}
