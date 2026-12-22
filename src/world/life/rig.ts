import type { ModelMeta } from './data.ts';
import { cosOf, len3, sin } from './num.ts';

/**
 * Small matrix kit, what all skeletons share (`Rig`), and the pose solver of the squirrel. Own frame of an animal: X left, Y up, Z forward, metres; angles in radians,
 * pitch lifts the nose, yaw turns left, roll lifts the left side. No allocation after construction.
 */
export type Mat = Float64Array;

/** R = Ry(yaw) · Rx(−pitch) · Rz(roll), row major at o[i…i+8]. */
export function euler(o: Mat, i: number, pitch: number, yaw: number, roll: number): void {
  const sp = sin(pitch), cp = cosOf(pitch, sp), sy = sin(yaw), cy = cosOf(yaw, sy), sr = roll ? sin(roll) : 0, cr = roll ? cosOf(roll, sr) : 1, b = -sy * sp, d = cp, e = -cy * sp;
  o[i] = cy * cr + b * sr; o[i + 1] = -cy * sr + b * cr; o[i + 2] = sy * cp; o[i + 3] = d * sr; o[i + 4] = d * cr; o[i + 5] = sp; o[i + 6] = -sy * cr + e * sr; o[i + 7] = sy * sr + e * cr; o[i + 8] = cy * cp;
}
/** o = a · b; o may not be a or b at the same place. */
export function mul(o: Mat, oi: number, a: Mat, ai: number, b: Mat, bi: number): void {
  const b0 = b[bi], b1 = b[bi + 1], b2 = b[bi + 2], b3 = b[bi + 3], b4 = b[bi + 4], b5 = b[bi + 5], b6 = b[bi + 6], b7 = b[bi + 7], b8 = b[bi + 8];
  let x = a[ai], y = a[ai + 1], z = a[ai + 2]; o[oi] = x * b0 + y * b3 + z * b6; o[oi + 1] = x * b1 + y * b4 + z * b7; o[oi + 2] = x * b2 + y * b5 + z * b8;
  x = a[ai + 3]; y = a[ai + 4]; z = a[ai + 5]; o[oi + 3] = x * b0 + y * b3 + z * b6; o[oi + 4] = x * b1 + y * b4 + z * b7; o[oi + 5] = x * b2 + y * b5 + z * b8;
  x = a[ai + 6]; y = a[ai + 7]; z = a[ai + 8]; o[oi + 6] = x * b0 + y * b3 + z * b6; o[oi + 7] = x * b1 + y * b4 + z * b7; o[oi + 8] = x * b2 + y * b5 + z * b8;
}
/** Spherical blend is not needed for the small turns here: mix two rotations and square them up again. */
export function mix3(o: Mat, oi: number, a: Mat, ai: number, b: Mat, bi: number, k: number): void {
  let x0 = a[ai] + (b[bi] - a[ai]) * k, x1 = a[ai + 3] + (b[bi + 3] - a[ai + 3]) * k, x2 = a[ai + 6] + (b[bi + 6] - a[ai + 6]) * k, y0 = a[ai + 1] + (b[bi + 1] - a[ai + 1]) * k, y1 = a[ai + 4] + (b[bi + 4] - a[ai + 4]) * k, y2 = a[ai + 7] + (b[bi + 7] - a[ai + 7]) * k;
  let l = 1 / (len3(x0, x1, x2) || 1); x0 *= l; x1 *= l; x2 *= l; const d = x0 * y0 + x1 * y1 + x2 * y2; y0 -= x0 * d; y1 -= x1 * d; y2 -= x2 * d; l = 1 / (len3(y0, y1, y2) || 1); y0 *= l; y1 *= l; y2 *= l;
  o[oi] = x0; o[oi + 3] = x1; o[oi + 6] = x2; o[oi + 1] = y0; o[oi + 4] = y1; o[oi + 7] = y2; o[oi + 2] = x1 * y2 - x2 * y1; o[oi + 5] = x2 * y0 - x0 * y2; o[oi + 8] = x0 * y1 - x1 * y0;
}

/** Channels of a squirrel pose. Positions in metres in the frame of the animal, angles in radians. */
export const C = {
  PX: 0, PY: 1, PZ: 2, PP: 3, PW: 4, PR: 5, S1P: 6, S1W: 7, S1R: 8, S2P: 9, S2W: 10, S2R: 11, NP: 12, NW: 13, HP: 14, HW: 15, HR: 16, JAW: 17, EARP: 18, EARW: 19,
  /** wrists: place, pitch, yaw, curl of the fingers */ LH: 20, RH: 26, /** ankles: place, pitch, yaw, spare */ LF: 32, RF: 38, /** ground contact of LH, RH, LF, RF */ ON: 44,
  /** pitch then yaw of the seven tail links */ TP: 48, TW: 55, NUT: 62, BREATH: 63, BELLY: 64,
} as const;
export const CHANNELS = 65;
export type Pose = Float32Array;

const nz = (v: number): number => v || 1e-9;
export class Limb {
  a: number; b: number; r0: Mat = new Float64Array(9); r1: Mat = new Float64Array(9);
  /** Rest directions of upper and lower bone as bases [along, hinge, across]. */
  constructor(j: Float64Array, i: number, k: number, e: number) {
    const u = [0, 1, 2].map((c) => j[k * 3 + c] - j[i * 3 + c]), l = [0, 1, 2].map((c) => j[e * 3 + c] - j[k * 3 + c]); this.a = len3(u[0], u[1], u[2]); this.b = len3(l[0], l[1], l[2]); for (let c = 0; c < 3; c++) { u[c] /= this.a; l[c] /= this.b; }
    const n = [u[1] * l[2] - u[2] * l[1], u[2] * l[0] - u[0] * l[2], u[0] * l[1] - u[1] * l[0]], m = len3(n[0], n[1], n[2]); for (let c = 0; c < 3; c++) n[c] /= m; basis(this.r0, u[0], u[1], u[2], n[0], n[1], n[2]); basis(this.r1, l[0], l[1], l[2], n[0], n[1], n[2]);
  }
}
/** Columns: d, n, d × n. */
function basis(o: Mat, dx: number, dy: number, dz: number, nx: number, ny: number, nz_: number): void { o[0] = dx; o[3] = dy; o[6] = dz; o[1] = nx; o[4] = ny; o[7] = nz_; o[2] = dy * nz_ - dz * ny; o[5] = dz * nx - dx * nz_; o[8] = dx * ny - dy * nx; }
/** o = a · bᵀ */
function mulT(o: Mat, oi: number, a: Mat, b: Mat): void {
  const b0 = b[0], b1 = b[1], b2 = b[2], b3 = b[3], b4 = b[4], b5 = b[5], b6 = b[6], b7 = b[7], b8 = b[8];
  for (let r = 0; r < 9; r += 3) { const x = a[r], y = a[r + 1], z = a[r + 2]; o[oi + r] = x * b0 + y * b1 + z * b2; o[oi + r + 1] = x * b3 + y * b4 + z * b5; o[oi + r + 2] = x * b6 + y * b7 + z * b8; }
}

const E = new Float64Array(9), F = new Float64Array(9), X3 = new Float64Array(3);

export class Rig {
  readonly n: number; readonly bone: Record<string, number> = {}; readonly j: Float64Array; protected R: Mat; protected P: Float64Array; protected S: Float64Array;
  /** Longest stretch asked of a limb in the last solve, 1 = straight. For the tests and for tuning poses. */
  strain = 0;
  constructor(m: ModelMeta) { this.n = m.bones.length; m.bones.forEach((b, i) => { this.bone[b] = i; }); this.j = new Float64Array(m.joints.flat()); this.R = new Float64Array(this.n * 9); this.P = new Float64Array(this.n * 3); this.S = new Float64Array(this.n * 3).fill(1); }
  /** Place of a joint in the frame of the animal after `solve`. */
  joint(i: number, o: Float64Array): Float64Array { o[0] = this.P[i * 3]; o[1] = this.P[i * 3 + 1]; o[2] = this.P[i * 3 + 2]; return o; }
  /** Position of joint c that hangs on bone p. */
  protected hang(c: number, p: number): void { const { R, P, j } = this, x = j[c * 3] - j[p * 3], y = j[c * 3 + 1] - j[p * 3 + 1], z = j[c * 3 + 2] - j[p * 3 + 2], r = p * 9; P[c * 3] = P[p * 3] + R[r] * x + R[r + 1] * y + R[r + 2] * z; P[c * 3 + 1] = P[p * 3 + 1] + R[r + 3] * x + R[r + 4] * y + R[r + 5] * z; P[c * 3 + 2] = P[p * 3 + 2] + R[r + 6] * x + R[r + 7] * y + R[r + 8] * z; }
  /** Two-bone reach: joint u is in place, the end goes to (tx, ty, tz), the hinge bends toward the pole. slack = how far the root joint may slide after it. */
  protected reach(l: Limb, u: number, tx: number, ty: number, tz: number, px: number, py: number, pz: number, slack: number): void {
    const { P, R } = this, i = u * 3; let hx = P[i], hy = P[i + 1], hz = P[i + 2], dx = tx - hx, dy = ty - hy, dz = tz - hz, d = len3(dx, dy, dz) || 1e-6; const full = l.a + l.b, over = d - full * 0.94;
    if (over > 0) { const s = Math.min(over, slack) / d; hx += dx * s; hy += dy * s; hz += dz * s; P[i] = hx; P[i + 1] = hy; P[i + 2] = hz; dx = tx - hx; dy = ty - hy; dz = tz - hz; d = len3(dx, dy, dz) || 1e-6; }
    if (d / full > this.strain) this.strain = d / full; const e = Math.min(Math.max(d, Math.abs(l.a - l.b) + 0.002), full * 0.9995); dx /= d; dy /= d; dz /= d; const k = px * dx + py * dy + pz * dz; let vx = px - dx * k, vy = py - dy * k, vz = pz - dz * k; const vl = 1 / nz(len3(vx, vy, vz)); vx *= vl; vy *= vl; vz *= vl;
    const c = (l.a * l.a + e * e - l.b * l.b) / (2 * l.a * e), s = Math.sqrt(Math.max(0, 1 - c * c)), ux = dx * c + vx * s, uy = dy * c + vy * s, uz = dz * c + vz * s, kx = hx + ux * l.a, ky = hy + uy * l.a, kz = hz + uz * l.a, lx = (hx + dx * e - kx) / l.b, ly = (hy + dy * e - ky) / l.b, lz = (hz + dz * e - kz) / l.b;
    const nx = vy * dz - vz * dy, ny = vz * dx - vx * dz, nn = vx * dy - vy * dx; basis(E, ux, uy, uz, nx, ny, nn); mulT(R, u * 9, E, l.r0); basis(E, lx, ly, lz, nx, ny, nn); mulT(R, (u + 1) * 9, E, l.r1); const m = i + 3; P[m] = kx; P[m + 1] = ky; P[m + 2] = kz; P[m + 3] = hx + dx * e; P[m + 4] = hy + dy * e; P[m + 5] = hz + dz * e;
  }
  /** Writes world matrices: rows of [E·R·S | E·(P − R·S·J) + O]. e = columns left, up, forward as 9 numbers row major. */
  emit(out: Float32Array, at: number, e: Mat, ox: number, oy: number, oz: number, scale: number): void {
    const { R, P, S, j, n } = this, e0 = e[0] * scale, e1 = e[1] * scale, e2 = e[2] * scale, e3 = e[3] * scale, e4 = e[4] * scale, e5 = e[5] * scale, e6 = e[6] * scale, e7 = e[7] * scale, e8 = e[8] * scale; let o = at * 12;
    for (let i = 0, r = 0, p = 0; i < n; i++, r += 9, p += 3, o += 12) {
      const sx = S[p], sy = S[p + 1], sz = S[p + 2], jx = j[p], jy = j[p + 1], jz = j[p + 2], a0 = R[r] * sx, a1 = R[r + 1] * sy, a2 = R[r + 2] * sz, a3 = R[r + 3] * sx, a4 = R[r + 4] * sy, a5 = R[r + 5] * sz, a6 = R[r + 6] * sx, a7 = R[r + 7] * sy, a8 = R[r + 8] * sz, x = P[p] - a0 * jx - a1 * jy - a2 * jz, y = P[p + 1] - a3 * jx - a4 * jy - a5 * jz, z = P[p + 2] - a6 * jx - a7 * jy - a8 * jz;
      out[o] = e0 * a0 + e1 * a3 + e2 * a6; out[o + 1] = e0 * a1 + e1 * a4 + e2 * a7; out[o + 2] = e0 * a2 + e1 * a5 + e2 * a8; out[o + 3] = e0 * x + e1 * y + e2 * z + ox;
      out[o + 4] = e3 * a0 + e4 * a3 + e5 * a6; out[o + 5] = e3 * a1 + e4 * a4 + e5 * a7; out[o + 6] = e3 * a2 + e4 * a5 + e5 * a8; out[o + 7] = e3 * x + e4 * y + e5 * z + oy;
      out[o + 8] = e6 * a0 + e7 * a3 + e8 * a6; out[o + 9] = e6 * a1 + e7 * a4 + e8 * a7; out[o + 10] = e6 * a2 + e7 * a5 + e8 * a8; out[o + 11] = e6 * x + e7 * y + e8 * z + oz;
    }
  }
}

export class SquirrelRig extends Rig {
  private limbs: Limb[]; /** first bones of arms, legs, tail; acorn and fingers */ private arms: number[]; private legs: number[]; private tail: number; private nut: number; private fl: number; private fr: number;
  constructor(m: ModelMeta) { super(m); const b = this.bone; this.arms = [b.uarmL, b.uarmR]; this.legs = [b.thighL, b.thighR]; this.tail = b.tail1; this.nut = b.nut; this.fl = b.fingersL; this.fr = b.fingersR; this.limbs = [new Limb(this.j, b.uarmL, b.farmL, b.handL), new Limb(this.j, b.uarmR, b.farmR, b.handR), new Limb(this.j, b.thighL, b.shinL, b.footL), new Limb(this.j, b.thighR, b.shinR, b.footR)]; }
  /** A point in front of the teeth, in the frame of the animal; offset along the axes of the head. */
  mouth(o: Float64Array, x: number, y: number, z: number): Float64Array { const { R, P } = this; y -= 0.012; z += 0.049; for (let c = 0; c < 3; c++) o[c] = P[12 + c] + R[36 + c * 3] * x + R[37 + c * 3] * y + R[38 + c * 3] * z; return o; }
  /** Bones from channels. Look, breath and tail springs are already mixed into q by the caller. */
  solve(q: Pose): void {
    const { R, P, S } = this; this.strain = 0; P[0] = q[C.PX]; P[1] = q[C.PY]; P[2] = q[C.PZ]; euler(R, 0, q[C.PP], q[C.PW], q[C.PR]);
    this.hang(1, 0); euler(E, 0, q[C.S1P], q[C.S1W], q[C.S1R]); mul(R, 9, R, 0, E, 0); this.hang(2, 1); euler(E, 0, q[C.S2P], q[C.S2W], q[C.S2R]); mul(R, 18, R, 9, E, 0); this.hang(3, 2); euler(E, 0, q[C.NP], q[C.NW], 0); mul(F, 0, R, 18, E, 0);
    // the head is told where to face in the frame of the animal; the neck takes a third of the difference
    euler(R, 36, q[C.HP], q[C.HW], q[C.HR]); mix3(R, 27, F, 0, R, 36, 0.34); this.hang(4, 3); this.hang(5, 4); euler(E, 0, -q[C.JAW], 0, 0); mul(R, 45, R, 36, E, 0);
    for (let s = 0; s < 2; s++) { const e = 6 + s, m = s ? -1 : 1; this.hang(e, 4); euler(E, 0, q[C.EARP], q[C.EARW] * m, 0); mul(R, e * 9, R, 36, E, 0); }
    euler(F, 0, q[C.PP] * 0.3, q[C.PW], q[C.PR]); // knees point ahead whatever the pelvis does
    for (let s = 0; s < 2; s++) {
      const m = s ? -1 : 1, u = this.arms[s], h = s ? C.RH : C.LH; this.hang(u, 2); const r = 18; // elbow points back and a little out, in the frame of the chest
      const px = (0.45 + Math.max(0, Math.abs(q[h]) - 0.026) * 50) * m, py = -0.35, pz = -1; this.reach(this.limbs[s], u, q[h], q[h + 1], q[h + 2], R[r] * px + R[r + 1] * py + R[r + 2] * pz, R[r + 3] * px + R[r + 4] * py + R[r + 5] * pz, R[r + 6] * px + R[r + 7] * py + R[r + 8] * pz, 0.012);
      euler(R, (u + 2) * 9, q[h + 3], q[h + 4] * m, 0); this.hang(u + 3, u + 2); euler(E, 0, -q[h + 5], 0, 0); mul(R, (u + 3) * 9, R, (u + 2) * 9, E, 0);
      const t = this.legs[s], f = s ? C.RF : C.LF; this.hang(t, 0); const kx = (0.34 + Math.max(0, Math.abs(q[f]) - 0.030) * 60) * m, ky = 0.45, kz = 1; this.reach(this.limbs[2 + s], t, q[f], q[f + 1], q[f + 2], F[0] * kx + F[1] * ky + F[2] * kz, F[3] * kx + F[4] * ky + F[5] * kz, F[6] * kx + F[7] * ky + F[8] * kz, 0.006); euler(R, (t + 2) * 9, q[f + 3], q[f + 4] * m, 0);
    }
    for (let k = 0; k < 7; k++) { const t = this.tail + k, p = k ? t - 1 : 0; this.hang(t, p); euler(E, 0, -q[C.TP + k], q[C.TW + k], 0); mul(R, t * 9, R, p * 9, E, 0); }
    // the acorn sits between the hands
    const n = this.nut, gl = this.fl, gr = this.fr; for (let c = 0; c < 3; c++) P[n * 3 + c] = (P[gl * 3 + c] + P[gr * 3 + c]) / 2; const v = q[C.NUT] > 0.5 ? 1 : 0, bite = q[C.NUT] > 1.5; for (let c = 0; c < 9; c++) R[n * 9 + c] = R[4 * 9 + c]; S[n * 3] = S[n * 3 + 1] = S[n * 3 + 2] = v;
    if (bite) this.mouth(X3, 0, -0.002, 0.006); if (bite) for (let c = 0; c < 3; c++) P[n * 3 + c] = X3[c];
    const br = q[C.BREATH], be = q[C.BELLY]; S[3] = 1 + be + br * 0.6; S[4] = 1 + br * 0.35; S[6] = 1 + be * 0.4 + br; S[7] = 1 + br * 0.7; S[0] = 1 + be * 0.6;
  }
}
