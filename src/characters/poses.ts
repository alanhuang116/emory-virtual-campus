import * as THREE from 'three';
import { BONE_COUNT, RowTexture, type AnimSet, type Gender } from './data.ts';
import { Limbs, mul, rotate } from './limbs.ts';
import { blend, Pose, sampleAt, Skeleton, turn } from './pose.ts';
import type { Chair } from './chair.ts';

/**
 * Where everybody's bones are.  A pose takes two or three microseconds to solve on the processor, and only the people one can see need one; those far away
 * get a new one when it would move them by more than about a pixel.  So nothing is ever drawn into a texture of numbers, which some phones cannot do.
 *
 * The table has one row for each person, every texel four 32-bit numbers: a texel for each bone (its turn and shift, eight signed 16-bit numbers),
 * then the place (x, y, z as they are; heading and size packed into the last one), the colours of the clothes, and what the face does.
 * Rows below those of the people belong to things that lie about: three texels each, a turn, a place and a colour.
 */
export const TINT_SLOTS = 7, BAG_SLOT = 6, FACE_TEXELS = 2;   // place, top, bottom, shoes, hair, accent, bag
export const POSE_WIDTH = BONE_COUNT + TINT_SLOTS + FACE_TEXELS, THING_ROWS = 17, THING_TEXELS = 3;
/** Numbers in a row: as floats, and where the colours and the face begin. */
export const ROW_FLOATS = POSE_WIDTH * 4, FACE_OFFSET = (BONE_COUNT + TINT_SLOTS) * 4;
/** Steps of a shift in a metre: eight thousand, so nothing may be more than four metres from its place. Steps of the size. */
export const SHIFT = 8191, SIZE = 16384;

/**
 * What the simulation says about somebody's pose.  FA and FB are frame numbers in the store of movements, MIX fades from A to B; OVER is a third frame
 * laid over the bones of MASK; the rest are small turns in radians.
 */
export const S = {
  FA: 0, FB: 1, MIX: 2, ROOT_A: 3, ROOT_B: 4, OVER: 5, OVERW: 6, MASK: 7, FEMALE: 8, LOOK_YAW: 9, LOOK_PITCH: 10, EYE_YAW: 11, EYE_PITCH: 12, BLINK: 13, JAW: 14, LEAN: 15, TWIST: 16, ROLL: 17,
  /** Normal of the ground, seen from the person (left and ahead), for somebody who sits or lies on it; 0, 0 for everybody who stands upright. */ TILT_X: 18, TILT_Z: 19, /** For somebody on a seat: how far the ground under the soles is above the plane of this body, in metres of the body. */ SOLE: 20,
} as const;
export const STATE = 21;
/** Bones an overlay may move: 1 right arm (phone), 2 left arm (umbrella), 3 both arms and a little of the chest (gestures), 4 everything above the hips. */
export const enum Mask { None, RightArm, LeftArm, Arms, Upper }

/** Somebody whose hands have to be in an exact place. */
export interface Exact { /** Changes the pose before it is solved. */ body(p: Pose): void; /** Moves the hands and feet of the solved one. */ arms(p: Pose, l: Limbs): void; /** Yaw, pitch and roll added to the head. */ readonly nod: ArrayLike<number>; /** 0 … 1: take back what the body does to the direction of the head. */ readonly keen: number }

/** Somebody on steps: the stride they take there, in place of the one in `p`, and then, when that has been solved, where their feet go. */
export interface Climber { stride(p: Pose): void; step(p: Pose, l: Limbs): void }

const maskOf = (bone: number, id: number): number => {
  const left = bone >= 10 && bone < 20, right = bone >= 20 && bone < 30;
  if (id === 1) return right ? (bone === 20 ? 0.6 : 1) : 0; if (id === 2) return left ? (bone === 10 ? 0.6 : 1) : 0; if (id === 3) return left || right ? 1 : bone === 2 || bone === 3 ? 0.35 : bone === 4 || bone === 5 ? 0.6 : 0; return id === 4 && bone > 0 && bone < 30 ? 1 : 0;
};

/** A solved skeleton as the shader reads it: for every bone the turn and the shift that carry points of the rest pose to where they are now. */
export function pack(k: Skeleton, out: Int16Array, at = 0): void {
  const { D, P, J } = k;
  for (let b = 0, q = 0, j = 0, o = at; b < BONE_COUNT; b++, q += 4, j += 3, o += 8) {
    const x = D[q], y = D[q + 1], z = D[q + 2], w = D[q + 3], a = J[j], c = J[j + 1], d = J[j + 2], tx = 2 * (y * d - z * c), ty = 2 * (z * a - x * d), tz = 2 * (x * c - y * a);
    out[o] = x * 32767; out[o + 1] = y * 32767; out[o + 2] = z * 32767; out[o + 3] = w * 32767;
    out[o + 4] = (P[j] - a - w * tx - y * tz + z * ty) * SHIFT; out[o + 5] = (P[j + 1] - c - w * ty - z * tx + x * tz) * SHIFT; out[o + 6] = (P[j + 2] - d - w * tz - x * ty + y * tx) * SHIFT;
  }
}

/** The rows of people or of a single figure, in main memory and on the graphics card. */
export class PoseTable {
  readonly rows: RowTexture; readonly bits: Uint32Array; /** The same numbers as floats and as pairs of small ones. */ readonly nums: Float32Array; readonly shorts: Int16Array;
  constructor(renderer: THREE.WebGLRenderer, readonly count: number) {
    this.rows = new RowTexture(renderer, POSE_WIDTH, count); this.bits = new Uint32Array(ROW_FLOATS * count); this.nums = new Float32Array(this.bits.buffer); this.shorts = new Int16Array(this.bits.buffer); for (let r = 0; r < count; r++) this.place(r, 0, 0, 0, 0, 1);
  }
  get texture(): THREE.Texture { return this.rows.texture; }
  /** `roofed`: in a vehicle, where no snow settles on anybody. */
  place(row: number, x: number, y: number, z: number, yaw: number, size: number, roofed = false): void { const o = row * ROW_FLOATS + BONE_COUNT * 4, d = this.nums, t = yaw / (2 * Math.PI); d[o] = x; d[o + 1] = y; d[o + 2] = z; this.bits[o + 3] = (((t - Math.floor(t)) * 65536) & 65535) | ((size * SIZE) << 16) | (roofed ? 0x80000000 : 0); }
  /** Sends rows to the graphics card. */
  send(from: number, count: number): void { if (count > 0) this.rows.write(from, count, from ? this.bits.subarray(from * ROW_FLOATS) : this.bits); }
  dispose(): void { this.rows.dispose(); }
}

/** The poses of a crowd. */
export class Poses extends PoseTable {
  /** STATE numbers for each person. */ readonly state: Float32Array;
  private tools: { a: Pose; b: Pose; m: Skeleton; f: Skeleton; lm: Limbs; lf: Limbs; masks: Float32Array[] }; private frames: Record<string, THREE.Matrix4> = {}; private m = new THREE.Matrix4(); private n = new THREE.Matrix4(); private q = new THREE.Quaternion(); private v = new THREE.Vector3(); private one = new THREE.Vector3(1, 1, 1);
  constructor(renderer: THREE.WebGLRenderer, private anim: AnimSet, readonly people: number) {
    super(renderer, people + THING_ROWS); this.state = new Float32Array(STATE * people); const m = new Skeleton(anim, 'm'), f = new Skeleton(anim, 'f');
    this.tools = { a: new Pose(), b: new Pose(), m, f, lm: new Limbs(anim, 'm', m), lf: new Limbs(anim, 'f', f), masks: [0, 1, 2, 3, 4].map((id) => Float32Array.from({ length: BONE_COUNT }, (_, b) => maskOf(b, id))) };
  }
  /** One person's bones. */
  solve(row: number, exact: Exact | null = null, climber: Climber | null = null): void {
    const A = this.anim, c = this.tools, s = this.state, o = row * STATE, female = s[o + S.FEMALE] > 0.5, sk = female ? c.f : c.m, p = sampleAt(A, s[o + S.FA], c.a); p.root[2] += s[o + S.ROOT_A];
    if (s[o + S.MIX] > 0.002) { const q = sampleAt(A, s[o + S.FB], c.b); q.root[2] += s[o + S.ROOT_B]; blend(p, q, s[o + S.MIX]); } if (climber) climber.stride(p); if (s[o + S.OVERW] > 0.002) blend(p, sampleAt(A, s[o + S.OVER], c.b), s[o + S.OVERW], c.masks[s[o + S.MASK]]);
    let ly = s[o + S.LOOK_YAW], lp = s[o + S.LOOK_PITCH];
    if (exact) {
      exact.body(p); const h = exact.nod; if (exact.keen > 0) { sk.solve(p); const D = sk.D, x = D[20], y = D[21], z = D[22], v = D[23], fx = 2 * (x * z + y * v), fy = 2 * (y * z - x * v), fz = 1 - 2 * (x * x + y * y); ly -= Math.max(-1.6, Math.min(1.6, Math.atan2(fx, fz))) * exact.keen; lp -= Math.max(-0.9, Math.min(0.9, Math.atan2(-fy, Math.hypot(fx, fz)))) * exact.keen; }
      ly += h[0]; lp += h[1]; turn(p, 5, 0, 0, h[2]);
    }
    const L = s[o + S.LEAN] / 3, T = s[o + S.TWIST] / 3, R = s[o + S.ROLL] / 3, ep = s[o + S.EYE_PITCH], ey = s[o + S.EYE_YAW]; turn(p, 1, L, T, R); turn(p, 2, L, T, R); turn(p, 3, L + lp * 0.1, T + ly * 0.12, R); turn(p, 4, lp * 0.35, ly * 0.36); turn(p, 5, lp * 0.5, ly * 0.44);
    turn(p, 6, s[o + S.JAW], 0); turn(p, 7, s[o + S.BLINK] * A.blink + ep * 0.5 + 0.03, 0); turn(p, 8, ep, ey); turn(p, 9, ep, ey); sk.solve(p); const up = s[o + S.SOLE], l = female ? c.lf : c.lm; if (up !== 0) l.plant(p, up); if (climber) climber.step(p, l); if (exact) exact.arms(p, l);
    const nx = s[o + S.TILT_X], nz = s[o + S.TILT_Z]; if (nx !== 0 || nz !== 0) { const ny = Math.sqrt(1 - nx * nx - nz * nz), l = 1 / Math.sqrt(2 + 2 * ny), D = sk.D, P = sk.P; Q[0] = nz * l; Q[1] = 0; Q[2] = -nx * l; Q[3] = (1 + ny) * l; for (let b = 0; b < BONE_COUNT; b++) { mul(Q, 0, D, b * 4, D, b * 4); const k = b * 3; V[0] = P[k]; V[1] = P[k + 1]; V[2] = P[k + 2]; rotate(Q, 0, V, V); P[k] = V[0]; P[k + 1] = V[1]; P[k + 2] = V[2]; } }   // the shortest turn from upright to the slope
    pack(sk, this.shorts, row * ROW_FLOATS * 2);
  }
  /** Somebody of this size takes a wheelchair: it learns how far their arms reach on its rims. */
  fit(c: Chair, g: Gender, size: number): void { const t = this.tools, k = this.anim.clip(g, 'sit'); c.fit(g === 'f' ? t.lf : t.lm, sampleAt(this.anim, k.start + 0.5 * (k.frames - 1), t.a), size); }
  /** The matrix that carries one bone's rest-pose points into the world, from the pose that was solved last. */
  private bone(row: number, bone: number): THREE.Matrix4 {
    const o = row * ROW_FLOATS, s = this.shorts, i = (o + bone * 4) * 2, k = o + BONE_COUNT * 4, d = this.nums, w = this.bits[k + 3], size = ((w >>> 16) & 32767) / SIZE; this.m.compose(this.v.set(s[i + 4] / SHIFT, s[i + 5] / SHIFT, s[i + 6] / SHIFT), this.q.set(s[i], s[i + 1], s[i + 2], s[i + 3]).normalize(), this.one);
    return this.m.premultiply(this.n.makeRotationY(((w & 65535) / 65536) * 2 * Math.PI).scale(this.v.set(size, size, size)).setPosition(d[k], d[k + 1], d[k + 2]));
  }
  hand(row: number, g: Gender, side: 'left' | 'right', out: THREE.Matrix4): THREE.Matrix4 { return out.multiplyMatrices(this.bone(row, this.anim.bone(side === 'left' ? 'L Hand' : 'R Hand')), (this.frames[g + side] ??= palm(this.anim, g, side))); }
  eyes(row: number, g: Gender, out: THREE.Vector3): THREE.Vector3 { const J = this.anim.joints[g], l = this.anim.bone('LEye') * 3, r = this.anim.bone('REye') * 3; return out.set((J[l] + J[r]) / 2, (J[l + 1] + J[r + 1]) / 2, (J[l + 2] + J[r + 2]) / 2).applyMatrix4(this.bone(row, this.anim.bone('Head'))); }
}
const Q = new Float32Array(4), V = new Float32Array(3);

/** Where a thing is held, in rest-pose coordinates: origin in the palm, +Y along the fingers, +Z out of the palm. */
export function palm(a: AnimSet, g: Gender, side: 'left' | 'right'): THREE.Matrix4 {
  const J = a.joints[g], at = (n: string): THREE.Vector3 => new THREE.Vector3().fromArray(J, a.bone(`${side === 'left' ? 'L' : 'R'} ${n}`) * 3), hand = at('Hand'), mid = at('Mid1'), index = at('Index1'), y = mid.clone().sub(hand).normalize(), across = index.clone().sub(mid), z = y.clone().cross(across).multiplyScalar(side === 'left' ? 1 : -1).normalize(), x = y.clone().cross(z);
  return new THREE.Matrix4().makeBasis(x, y, z).setPosition(hand.lerp(mid, 0.85).addScaledVector(z, 0.028));
}
