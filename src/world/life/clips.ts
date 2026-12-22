import type { Pause } from './num.ts';
import { C, CHANNELS, type Pose, type SquirrelRig } from './rig.ts';

/**
 * Hand-keyed movements of the squirrel. Poses are written in millimetres and degrees, clips are small functions of time that mix and
 * bend them; `compile` samples every clip once into a table, so that playing one costs a single linear blend.
 * Timing follows videos of the living animal: it moves in jerks of a tenth of a second and then freezes.
 */
const D = Math.PI / 180, mm = 0.001;
export interface Clip { name: string; dur: number; loop: boolean; frames: number; data: Float32Array; /** metres the body travels in one cycle (gaits) */ stride: number }

type V3 = [number, number, number];
interface Key {
  /** pelvis place; pitch, yaw, roll of pelvis, lumbar and chest; neck pitch, yaw; head pitch, yaw, roll (absolute) */ p?: V3; pp?: V3; s1?: V3; s2?: V3; n?: [number, number]; h?: V3;
  /** wrists and ankles: place, then pitch, yaw, curl */ lh?: V3; rh?: V3; lhr?: V3; rhr?: V3; lf?: V3; rf?: V3; lfr?: V3; rfr?: V3;
  /** tail: pitch and yaw per link */ t?: number[]; tw?: number[]; jaw?: number; ear?: [number, number]; on?: [number, number, number, number]; nut?: number; belly?: number;
}
const put = (q: Pose, at: number, v: number[] | undefined, k: number): void => { if (v) for (let i = 0; i < v.length; i++) q[at + i] = v[i] * k; };
function pose(from: Pose | null, k: Key): Pose {
  const q = from ? from.slice() : new Float32Array(CHANNELS); put(q, C.PX, k.p, mm); put(q, C.PP, k.pp, D); put(q, C.S1P, k.s1, D); put(q, C.S2P, k.s2, D); put(q, C.NP, k.n, D); put(q, C.HP, k.h, D); put(q, C.LH, k.lh, mm); put(q, C.RH, k.rh, mm); put(q, C.LH + 3, k.lhr, D); put(q, C.RH + 3, k.rhr, D); put(q, C.LF, k.lf, mm); put(q, C.RF, k.rf, mm); put(q, C.LF + 3, k.lfr, D); put(q, C.RF + 3, k.rfr, D);
  put(q, C.TP, k.t, D); put(q, C.TW, k.tw, D); put(q, C.EARP, k.ear, D); put(q, C.ON, k.on, 1); if (k.jaw !== undefined) q[C.JAW] = k.jaw * D; if (k.nut !== undefined) q[C.NUT] = k.nut; if (k.belly !== undefined) q[C.BELLY] = k.belly; return q;
}
export const lerpPose = (q: Pose, a: Pose, b: Pose, k: number): void => { for (let i = 0; i < CHANNELS; i++) q[i] = a[i] + (b[i] - a[i]) * k; };
const ease = (t: number, a: number, b: number): number => { const x = Math.min(1, Math.max(0, (t - a) / (b - a))); return x * x * (3 - 2 * x); };
const bump = (t: number, a: number, b: number): number => (t <= a || t >= b ? 0 : Math.sin(((t - a) / (b - a)) * Math.PI) ** 2);
const sin = (t: number, hz: number, ph = 0): number => Math.sin((t * hz + ph) * 2 * Math.PI);
/** Little irregular wander, repeats after `loop` seconds. */
const wander = (t: number, loop: number, seed: number): number => (Math.sin((t / loop) * 2 * Math.PI * 1 + seed) + Math.sin((t / loop) * 2 * Math.PI * 3 + seed * 2.7) * 0.6 + Math.sin((t / loop) * 2 * Math.PI * 5 + seed * 1.3) * 0.35) / 1.95;

// ---- poses -------------------------------------------------------------------------------------------------------------
/** Tail shapes: S over the back, trailing, hanging. */
const T_OVER = [78, 46, 30, 6, -34, -52, -36], T_LOW = [26, 20, 2, -14, -20, -16, -10];
export const STAND = pose(null, { p: [0, 58, -48], pp: [34, 0, 0], s1: [-22, 0, 0], s2: [-24, 0, 0], n: [38, 0], h: [-4, 0, 0], lh: [19, 10, 52], rh: [-19, 10, 42], lhr: [0, 6, 4], rhr: [0, 6, 4], lf: [27, 13, -52], rf: [-27, 13, -60], lfr: [0, 12, 0], rfr: [0, 12, 0], t: T_LOW, on: [1, 1, 1, 1] });
export const CROUCH = pose(STAND, { p: [0, 50, -46], pp: [50, 0, 0], s1: [-32, 0, 0], s2: [-34, 0, 0], n: [46, 0], h: [-2, 0, 0], lh: [18, 10, 40], rh: [-18, 10, 34], t: T_OVER });
export const FORAGE = pose(CROUCH, { p: [0, 60, -48], pp: [24, 0, 0], s1: [-30, 0, 0], s2: [-34, 0, 0], n: [4, 0], h: [-50, 0, 0], lh: [21, 10, 40], rh: [-21, 10, 30], t: [80, 44, 24, 0, -34, -50, -36] });
/** Upright on the haunches, hands folded in front of the breast. */
export const SIT = pose(null, { p: [0, 50, -44], pp: [62, 0, 0], s1: [-2, 0, 0], s2: [-14, 0, 0], n: [-10, 0], h: [4, 0, 0], lh: [10, 92, 38], rh: [-10, 90, 39], lhr: [-38, -28, 30], rhr: [-38, -28, 30], lf: [27, 13, -52], rf: [-27, 13, -52], lfr: [0, 14, 0], rfr: [0, 14, 0], t: [74, 58, 26, -4, -30, -52, -50], on: [0, 0, 1, 1], belly: 0.1 });
export const ALERT = pose(SIT, { p: [0, 62, -40], pp: [78, 0, 0], s1: [4, 0, 0], s2: [-4, 0, 0], n: [-6, 0], h: [6, 0, 0], lh: [11, 112, 26], rh: [-11, 110, 27], lhr: [-70, -20, 40], rhr: [-70, -20, 40], t: [52, 62, 30, 0, -30, -50, -44], belly: 0.05 });
export const EAT = pose(SIT, { p: [0, 48, -46], pp: [74, 0, 0], s1: [-4, 0, 0], s2: [-20, 0, 0], n: [-24, 0], h: [-20, 0, 0], lh: [9, 88, 50], rh: [-9, 88, 50], lhr: [10, -40, 34], rhr: [10, -40, 34], t: [70, 60, 28, -4, -32, -54, -50], nut: 1, belly: 0.14 });

/** Flat against bark, head up: hands wide and high, hind feet spread below. Own frame: Z along the trunk, Y away from it. */
export const CLING = pose(null, { p: [0, 36, -44], pp: [5, 0, 0], s1: [-3, 0, 0], s2: [3, 0, 0], n: [20, 0], h: [16, 0, 0], lh: [44, 8, 90], rh: [-41, 8, 74], lhr: [4, 22, 14], rhr: [4, 22, 14], lf: [50, 11, -40], rf: [-52, 11, -62], lfr: [0, 40, 0], rfr: [0, 40, 0], t: [6, 0, -4, -3, 0, 2, 3], on: [1, 1, 1, 1] });
/** Head down on the trunk: hind feet turned round and hooked in above, head lifted off the bark. */
export const HANG = pose(CLING, { p: [0, 36, -30], pp: [6, 0, 0], s1: [4, 0, 0], s2: [10, 0, 0], n: [34, 0], h: [50, 0, 0], lh: [43, 8, 66], rh: [-45, 8, 80], lf: [53, 10, -112], rf: [-50, 10, -98], lfr: [0, 152, 0], rfr: [0, 152, 0], t: [2, 2, 0, -2, -2, 0, 2] });

const all: Clip[] = []; let owed: (() => void)[] | null = null;
/** Samples f at `fps`; loops are closed by construction of f. */
function clip(name: string, dur: number, loop: boolean, f: (t: number, q: Pose) => void, stride = 0, fps = 30): void {
  const frames = Math.max(2, Math.round(dur * fps) + 1), data = new Float32Array(frames * CHANNELS), fill = (): void => { for (let i = 0; i < frames; i++) f((i / (frames - 1)) * dur, data.subarray(i * CHANNELS, (i + 1) * CHANNELS)); }; if (owed) owed.push(fill); else fill(); all.push({ name, dur, loop, frames, data, stride });
}
const add = (q: Pose, c: number, v: number): void => { q[c] += v; };
/** Bends the tail as a travelling wave, amplitude in degrees. */
const tailWave = (q: Pose, phase: number, amp: number, side = 0): void => { for (let i = 0; i < 7; i++) { q[C.TP + i] += Math.sin(2 * Math.PI * (phase - i * 0.12)) * amp * D * (0.35 + i * 0.11); if (side) q[C.TW + i] += Math.sin(2 * Math.PI * (phase * 0.5 - i * 0.10)) * side * D * (0.3 + i * 0.12); } };
/** Smooth closed curve through (phase, value) pairs, phase 0…1 ascending. */
function ring(p: number, k: number[][]): number {
  const n = k.length; p -= Math.floor(p); let i = n - 1; for (let j = 0; j < n; j++) if (k[j][0] <= p) i = j; const at = (j: number): [number, number] => { const w = Math.floor(j / n), e = k[((j % n) + n) % n]; return [e[0] + w, e[1]]; };
  if (p < k[0][0]) i = -1; const [x0, y0] = at(i - 1), [x1, y1] = at(i), [x2, y2] = at(i + 1), [x3, y3] = at(i + 2), h = x2 - x1, t = (p - x1) / h, m1 = ((y2 - y0) / (x2 - x0)) * h, m2 = ((y3 - y1) / (x3 - x1)) * h, a = t * t, b = a * t; return y1 * (2 * b - 3 * a + 1) + m1 * (b - 2 * a + t) + y2 * (3 * a - 2 * b) + m2 * (b - a);
}

/** One foot of a gait: on the ground from phase `on` to `off`, moving back under the body exactly as fast as the body moves forward. */
interface Step { on: number; off: number; /** middle of the footfall in front of (+) or behind the origin, mm */ mid: number; x: number; lift: number }
/** Ball of the foot for phase p: writes [y, z, contact, share of the stance 0…1 or −1 in the air]. */
function tread(p: number, s: Step, stride: number, o: number[]): void {
  const d = s.off - s.on, half = (stride * d) / 2; let u = p - s.on; u -= Math.floor(u);
  if (u < d) { o[0] = 0; o[1] = s.mid + half - stride * u; o[2] = 1; o[3] = u / d; return; }
  const w = 1 - d, t = (u - d) / w, a = t * t, b = a * t, z0 = s.mid - half, z1 = s.mid + half, m = -stride * w * 0.6; o[1] = z0 * (2 * b - 3 * a + 1) + m * (b - 2 * a + t) + z1 * (3 * a - 2 * b) + m * (b - a); o[0] = s.lift * Math.sin(Math.PI * Math.pow(t, 0.85)) ** 1.2; o[2] = 0; o[3] = -t;
}
interface Gait { stride: number; dur: number; hind: [Step, Step]; fore: [Step, Step]; /** pelvis height, forward shift, pitch; lumbar, chest, neck pitch; head pitch; tail elevation, all as closed curves in mm and degrees */ py: number[][]; pz: number[][]; pp: number[][]; s1: number[][]; s2: number[][]; np: number[][]; hp: number[][]; tail: number[][]; wave: number; toe: number; curl?: number[]; reverse?: boolean }
const V = [0, 0, 0, 0];
function gait(name: string, g: Gait): void {
  clip(name, g.dur, true, (t, q) => {
    const p = t / g.dur; q.fill(0); q[C.PY] = ring(p, g.py) * mm; q[C.PZ] = (-48 + ring(p, g.pz)) * mm; q[C.PP] = ring(p, g.pp) * D; q[C.S1P] = ring(p, g.s1) * D; q[C.S2P] = ring(p, g.s2) * D; q[C.NP] = ring(p, g.np) * D; q[C.HP] = ring(p, g.hp) * D;
    g.fore.forEach((s, i) => { // hands: place of the palm; the wrist rolls over the fingers before it leaves
      tread(p, s, g.stride * 1000, V); const h = i ? C.RH : C.LH, m = i ? -1 : 1, roll = V[3] >= 0 ? ease(V[3], 0.55, 1) * -55 : -55 * (1 - ease(-V[3], 0, 0.45)) - 30 * bump(-V[3], 0.1, 0.8) + 18 * bump(-V[3], 0.6, 1.0), r = roll * D; q[h] = s.x * m * mm; q[h + 1] = (3 + V[0] - 15 * Math.sin(r) + 7 * Math.cos(r)) * mm; q[h + 2] = (V[1] - 15 * Math.cos(r)) * mm; q[h + 3] = r; q[h + 4] = 6 * D; q[h + 5] = (V[3] < 0 ? 26 * bump(-V[3], 0, 0.9) : 4) * D; q[C.ON + i] = V[2];
    });
    g.hind.forEach((s, i) => {
      tread(p, s, g.stride * 1000, V); const h = i ? C.RF : C.LF, m = i ? -1 : 1, roll = V[3] >= 0 ? ease(V[3], 0.35, 1) * -g.toe : -g.toe * (1 - ease(-V[3], 0, 0.6)) + 16 * bump(-V[3], 0.5, 1.0), r = roll * D; q[h] = s.x * m * mm; q[h + 1] = (4 + V[0] - 36 * Math.sin(r) + 9 * Math.cos(r)) * mm; q[h + 2] = (V[1] - 36 * Math.cos(r)) * mm; q[h + 3] = r; q[h + 4] = 9 * D; q[C.ON + 2 + i] = V[2];
      if (g.reverse) { q[h + 1] = (10 + V[0]) * mm; q[h + 2] = (V[1] + 34) * mm; q[h + 3] = 0; q[h + 4] = 166 * D; }
    });
    // the tail keeps its own height while the pelvis rocks, and trails in a wave that runs to the tip
    q[C.TP] = q[C.PP] + ring(p, g.tail) * D; const c = g.curl ?? [0, 0, 0, 0, 0, 0]; for (let i = 1; i < 7; i++) q[C.TP + i] = c[i - 1] * D; tailWave(q, p, g.wave);
  }, g.stride, Math.max(30, 26 / g.dur));
}
const pair = (on: number, off: number, mid: number, x: number, lift: number, lag: number): [Step, Step] => [{ on, off, mid, x, lift }, { on: on + lag, off: off + lag, mid: mid + lag * 40, x, lift }];

/** The same while the campus is running: a few clips per picture. */
export async function compileSlowly(rig: SquirrelRig, pause: Pause): Promise<Record<string, Clip>> { const jobs: (() => void)[] = (owed = []), out = compile(rig); owed = null; for (const j of jobs) { await pause(); j(); } return out; }
export function compile(rig: SquirrelRig): Record<string, Clip> {
  all.length = 0; const M = new Float64Array(3);
  /** Hands up to the mouth: where the wrists go so that the acorn sits `out` mm in front of the teeth. */
  const toMouth = (q: Pose, out: number, drop: number, spread = 9.5): void => {
    rig.solve(q); rig.mouth(M, 0, -drop * mm, out * mm); const p = q[C.HP], fy = Math.sin(p), fz = Math.cos(p);
    for (const [h, m] of [[C.LH, 1], [C.RH, -1]] as const) { q[h] = M[0] + spread * m * mm; q[h + 1] = M[1] - (15 * fz + 4 * fy) * mm; q[h + 2] = M[2] + (15 * fy - 4 * fz) * mm; q[h + 3] = p + 72 * D; q[h + 4] = -30 * D; q[h + 5] = 50 * D; }
  };
  clip('stand', 4, true, (t, q) => { q.set(STAND); add(q, C.PX, wander(t, 4, 1) * 0.0012); add(q, C.HP, wander(t, 4, 2) * 2 * D); tailWave(q, t / 4, 2); });
  clip('crouch', 4, true, (t, q) => { q.set(CROUCH); add(q, C.HP, wander(t, 4, 3) * 1.5 * D); tailWave(q, t / 4, 2); });
  clip('sit', 5, true, (t, q) => { q.set(SIT); add(q, C.HP, wander(t, 5, 3) * 2 * D); for (const h of [C.LH, C.RH]) { add(q, h + 1, wander(t, 5, 4 + h) * 0.002); add(q, h + 3, wander(t, 5, 5 + h) * 5 * D); } tailWave(q, t / 5, 2.5); });
  clip('alert', 4, true, (t, q) => { q.set(ALERT); add(q, C.HP, wander(t, 4, 6) * 1.2 * D); tailWave(q, t / 4, 2); });
  // gnawing: jaw at five strokes a second, hands turn the acorn between the bites, a pause to chew
  clip('eat', 3.2, true, (t, q) => {
    q.set(EAT); const rest = ease(t, 2.0, 2.2) * (1 - ease(t, 2.9, 3.15)), gnaw = 1 - rest; add(q, C.HP, (rest * 13 + gnaw * sin(t, 5, 0.1) * 1.3) * D); add(q, C.S2P, rest * 4 * D); q[C.JAW] = (gnaw * (5 + 5 * sin(t, 5)) + rest * (2 + 2.5 * sin(t, 4.06))) * D; toMouth(q, 3 + gnaw * 1.5 * sin(t, 5, 0.25), 1 + rest * 14);
    const turn = Math.sin(t * 2 * Math.PI * 2.5) * bump(t, 0.6, 1.2) + Math.sin(t * 2 * Math.PI * 2.5) * bump(t, 1.4, 2.0); add(q, C.LH + 1, turn * 0.004); add(q, C.RH + 1, -turn * 0.004); add(q, C.LH + 3, turn * 14 * D); add(q, C.RH + 3, -turn * 14 * D); tailWave(q, t / 3.2, 2);
  });
  // nose along the ground, quick sniffs, one hand scrapes
  clip('forage', 4.4, true, (t, q) => {
    q.set(FORAGE); const sweep = wander(t, 4.4, 1.7), nod = wander(t, 4.4, 4.1); q[C.HW] = sweep * 17 * D; q[C.S2W] = sweep * 7 * D; add(q, C.HP, nod * 7 * D + sin(t, 7.5) * 1.2 * D * bump(t % 1.47, 0.1, 1.3)); add(q, C.NP, -nod * 4 * D); add(q, C.PY, wander(t, 4.4, 2.2) * 0.003);
    for (const [h, a, b] of [[C.LH, 1.0, 1.7], [C.RH, 2.9, 3.5]] as const) { const k = bump(t, a, b), w = Math.sin(((t - a) / (b - a)) * Math.PI * 6); add(q, h + 1, k * (0.006 + 0.004 * w)); add(q, h + 2, k * (0.012 - 0.013 * w)); add(q, h + 3, -k * 25 * D); q[C.ON + (h === C.LH ? 0 : 1)] = k > 0.02 ? 0 : 1; } tailWave(q, t / 2.2, 2.2);
  });
  // hiding an acorn: dig with alternating hands, press it in with the teeth, rake soil over it, pat, look up
  clip('bury', 5.6, false, (t, q) => {
    const down = ease(t, 0, 0.3) * (1 - ease(t, 5.1, 5.5)); lerpPose(q, STAND, FORAGE, down); add(q, C.HP, down * 6 * D); const dig = ease(t, 0.35, 0.5) * (1 - ease(t, 1.7, 1.85)), rake = ease(t, 2.85, 3.0) * (1 - ease(t, 4.2, 4.3)), pat = ease(t, 4.3, 4.4) * (1 - ease(t, 5.0, 5.1)), hz = dig ? 6.2 : 4.6;
    const push = Math.max(0, sin(t, 2.9, -0.75)) ** 1.5 * ease(t, 1.85, 1.95) * (1 - ease(t, 2.75, 2.85)); add(q, C.PZ, push * 0.012); add(q, C.HP, (-push * 14 - dig * 4) * D); add(q, C.NP, -push * 10 * D); add(q, C.PY, -0.004 * down - push * 0.004); q[C.NUT] = t > 0.05 && t < 2.45 ? 2 : 0; q[C.JAW] = (t < 2.45 ? 16 : 0) * D;
    for (const [h, m, ph] of [[C.LH, 1, 0], [C.RH, -1, 0.5]] as const) {
      const c = sin(t, hz, ph), s = sin(t, hz, ph + 0.25), k = dig + rake; if (k > 0) { add(q, h + 2, dig * (0.020 + 0.018 * c) + rake * (0.022 - 0.020 * c)); add(q, h + 1, k * Math.max(0, dig ? -s : s) * 0.013); add(q, h, m * rake * (0.004 - 0.008 * c)); add(q, h + 3, (dig * (-22 + 18 * c) + rake * -10) * D); add(q, h + 5, dig * 24 * D); }
      if (pat) { add(q, h + 1, pat * 0.016 * Math.max(0, sin(t, 5.5)) ** 1.4); add(q, h + 2, pat * 0.012); } q[C.ON + (m > 0 ? 0 : 1)] = k + pat > 0.05 ? 0 : 1;
    } add(q, C.S2W, (dig + rake) * sin(t, hz) * 3 * D); tailWave(q, t * 1.4, 3 * down);
  });
  // washing the face: both hands over the ears to the nose, quick strokes
  clip('wash', 2.8, false, (t, q) => {
    const on = ease(t, 0.05, 0.3) * (1 - ease(t, 2.4, 2.7)); q.set(SIT); add(q, C.HP, on * -26 * D); add(q, C.S2P, on * -9 * D); const L = q.slice(C.LH, C.LH + 12), hz = 3.6, w = 0.5 + 0.5 * sin(t, hz, -0.25); rig.solve(q); const p = q[C.HP];
    for (const [h, m, i] of [[C.LH, 1, 0], [C.RH, -1, 6]] as const) { rig.mouth(M, (0.017 + 0.007 * w) * m, 0.004 + 0.016 * w, -0.012 - 0.036 * w); const T = [M[0] + 0.004 * m, M[1] - 0.012, M[2] - 0.004, p + 40 * D, -50 * D, 20 * D]; for (let c = 0; c < 6; c++) q[h + c] = L[i + c] + (T[c] - L[i + c]) * on; } add(q, C.HP, on * (w - 0.5) * -9 * D);
  });
  // a hind foot scratches the shoulder
  clip('scratch', 1.7, false, (t, q) => {
    const on = ease(t, 0.05, 0.28) * (1 - ease(t, 1.4, 1.65)), c = sin(t, 8.5); lerpPose(q, STAND, CROUCH, on); add(q, C.PR, on * -14 * D); add(q, C.PW, on * -10 * D); add(q, C.S1W, on * 20 * D); add(q, C.S2W, on * 20 * D); q[C.HR] = on * 16 * D; q[C.HW] = on * 34 * D; const g = [0.050, 0.050 + 0.007 * c, 0.012 + 0.012 * c, -34 * D + c * 12 * D, 4 * D]; for (let i = 0; i < 5; i++) q[C.LF + i] += (g[i] - q[C.LF + i]) * on; q[C.ON + 2] = on > 0.03 ? 0 : 1;
  });
  // on the trunk
  clip('cling', 4, true, (t, q) => { q.set(CLING); add(q, C.HP, wander(t, 4, 2) * 2 * D); tailWave(q, t / 4, 2, 3); });
  clip('hang', 4, true, (t, q) => { q.set(HANG); add(q, C.HP, wander(t, 4, 5) * 2 * D); tailWave(q, t / 4, 1.5, 2); });

  gait('walk', { stride: 0.115, dur: 0.46, toe: 42, wave: 2.5, curl: T_LOW.slice(1), hind: [{ on: 0, off: 0.66, mid: -28, x: 25, lift: 12 }, { on: 0.5, off: 1.16, mid: -28, x: 25, lift: 12 }], fore: [{ on: 0.28, off: 0.92, mid: 60, x: 17, lift: 10 }, { on: 0.78, off: 1.42, mid: 60, x: 17, lift: 10 }],
    py: [[0, 58], [0.25, 60], [0.5, 58], [0.75, 60]], pz: [[0, 0], [0.5, 0]], pp: [[0, 32], [0.5, 32]], s1: [[0, -20], [0.5, -20]], s2: [[0, -24], [0.5, -24]], np: [[0, 34], [0.5, 34]], hp: [[0, -8], [0.5, -8]], tail: [[0, -8], [0.5, -8]] });
  gait('hop', { stride: 0.26, dur: 0.40, toe: 58, wave: 7, curl: [14, 2, -12, -18, -16, -10], hind: pair(0, 0.44, -34, 26, 24, 0.02), fore: pair(0.47, 0.83, 62, 17, 24, 0.045),
    py: [[0.0, 58], [0.2, 52], [0.42, 70], [0.55, 78], [0.75, 70], [0.9, 62]], pz: [[0, 4], [0.2, -6], [0.45, 2], [0.7, 6]], pp: [[0.0, 46], [0.2, 40], [0.42, 14], [0.58, 2], [0.75, 10], [0.9, 34]], s1: [[0, -32], [0.2, -26], [0.45, -6], [0.6, -8], [0.8, -24]], s2: [[0, -30], [0.2, -24], [0.45, -6], [0.6, -12], [0.8, -26]], np: [[0, 34], [0.4, 18], [0.6, 26], [0.8, 36]], hp: [[0, -2], [0.4, 4], [0.62, -8], [0.85, -6]], tail: [[0.05, 4], [0.45, 22], [0.75, 8]] });
  gait('bound', { stride: 0.74, dur: 0.25, toe: 66, wave: 9, curl: [4, -2, -8, -8, -4, 0], hind: pair(0, 0.23, -44, 27, 40, 0.02), fore: pair(0.47, 0.65, 58, 16, 34, 0.055),
    py: [[0.0, 62], [0.1, 54], [0.22, 76], [0.36, 98], [0.5, 92], [0.66, 78], [0.84, 72]], pz: [[0, 6], [0.12, -2], [0.3, 4], [0.6, 2]], pp: [[0.0, 50], [0.1, 40], [0.22, 12], [0.36, -4], [0.5, -16], [0.66, -4], [0.82, 32]], s1: [[0, -36], [0.1, -28], [0.23, 4], [0.38, 8], [0.52, -2], [0.68, -22], [0.84, -38]], s2: [[0, -34], [0.1, -24], [0.23, 4], [0.38, 6], [0.52, -4], [0.68, -22], [0.84, -34]], np: [[0, 34], [0.2, 10], [0.4, 8], [0.55, 24], [0.75, 38]], hp: [[0, -2], [0.25, 6], [0.5, -6], [0.75, -8]], tail: [[0.06, 0], [0.4, 16], [0.75, 6]] });
  gait('sprint', { stride: 1.06, dur: 0.21, toe: 72, wave: 7, curl: [0, -2, -4, -2, 0, 2], hind: pair(0, 0.165, -44, 26, 46, 0.03), fore: pair(0.48, 0.60, 58, 15, 40, 0.06),
    py: [[0.0, 60], [0.08, 54], [0.17, 74], [0.33, 102], [0.5, 94], [0.64, 78], [0.84, 72]], pz: [[0, 10], [0.12, -2], [0.3, 6], [0.6, 2]], pp: [[0.0, 58], [0.08, 46], [0.18, 10], [0.34, -8], [0.5, -20], [0.64, -6], [0.82, 38]], s1: [[0, -42], [0.08, -30], [0.19, 6], [0.36, 12], [0.52, 0], [0.66, -24], [0.84, -44]], s2: [[0, -38], [0.08, -26], [0.19, 6], [0.36, 8], [0.52, -4], [0.66, -24], [0.84, -38]], np: [[0, 36], [0.2, 8], [0.4, 6], [0.55, 24], [0.75, 40]], hp: [[0, -2], [0.25, 6], [0.5, -6], [0.75, -8]], tail: [[0.06, -4], [0.4, 10], [0.75, 2]] });
  gait('climb', { stride: 0.30, dur: 0.20, toe: 40, wave: 4, curl: [0, 0, 0, 0, 0, 0], hind: pair(0, 0.46, -44, 46, 14, 0.05), fore: pair(0.44, 0.88, 74, 40, 14, 0.07),
    py: [[0, 42], [0.25, 40], [0.5, 46], [0.75, 44]], pz: [[0, 4], [0.25, -6], [0.55, 4], [0.8, 4]], pp: [[0, 26], [0.25, 14], [0.5, 0], [0.75, 14]], s1: [[0, -20], [0.25, -8], [0.5, 2], [0.75, -14]], s2: [[0, -14], [0.25, -6], [0.5, 4], [0.75, -8]], np: [[0, 22], [0.5, 10]], hp: [[0, 8], [0.5, 14]], tail: [[0, 0], [0.5, 4]] });
  gait('descend', { stride: 0.20, dur: 0.30, toe: 0, wave: 4, reverse: true, curl: [0, 0, 0, 0, 0, 0], hind: pair(0, 0.55, -112, 48, 12, 0.10), fore: pair(0.5, 1.02, 76, 40, 12, 0.10),
    py: [[0, 42], [0.5, 40]], pz: [[0, 12], [0.5, 18]], pp: [[0, 10], [0.5, 4]], s1: [[0, 0], [0.5, 2]], s2: [[0, 2], [0.5, 4]], np: [[0, 24], [0.5, 20]], hp: [[0, 30], [0.5, 26]], tail: [[0, 2], [0.5, 4]] });
  // overlays: added to whatever plays
  clip('flick', 0.55, false, (t, q) => { q.fill(0); const a = bump(t, 0, 0.55); for (let i = 0; i < 7; i++) { const u = t / 0.55 - i * 0.055; q[C.TP + i] = Math.sin(u * 2 * Math.PI * 1.9) * a * (15 + i * 3.5) * D; } });
  clip('bark', 0.5, false, (t, q) => { q.fill(0); const k = bump(t, 0, 0.17), a = bump(t, 0.02, 0.45); q[C.JAW] = k * 17 * D; q[C.HP] = k * 7 * D; q[C.S2P] = -k * 6 * D; q[C.BELLY] = -k * 0.05; for (let i = 0; i < 7; i++) q[C.TP + i] = Math.sin((t / 0.45 - i * 0.06) * 2 * Math.PI * 1.4) * a * (14 + i * 3) * D; });
  for (const [n, p] of [['STAND', STAND], ['CROUCH', CROUCH], ['FORAGE', FORAGE], ['SIT', SIT], ['ALERT', ALERT], ['CLING', CLING], ['HANG', HANG]] as const) clip(n, 1, true, (_t, q) => q.set(p));
  const o: Record<string, Clip> = {}; for (const c of all) o[c.name] = c; return o;
}

/** Reads a clip at time t (seconds, wrapped when it loops) into q. */
export function sample(c: Clip, t: number, q: Pose): void {
  let x = c.loop ? (((t / c.dur) % 1) + 1) % 1 : Math.min(1, Math.max(0, t / c.dur)); x *= c.frames - 1; const i = Math.min(c.frames - 2, x | 0), k = x - i, a = i * CHANNELS, b = a + CHANNELS, d = c.data; for (let j = 0; j < CHANNELS; j++) q[j] = d[a + j] + (d[b + j] - d[a + j]) * k;
}
