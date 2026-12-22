import { BONE_COUNT, type AnimSet, type Clip, type Gender } from './data.ts';

/** CPU-side poses for the player: one relative quaternion per bone (model axes) plus the pelvis position. No allocations after construction. */
export class Pose {
  readonly q = new Float32Array(BONE_COUNT * 4); readonly root = new Float32Array(3);
  constructor() { for (let i = 0; i < BONE_COUNT; i++) this.q[i * 4 + 3] = 1; }
  copy(o: Pose): this { this.q.set(o.q); this.root.set(o.root); return this; }
}

/** Sample a clip at `phase` 0–1 (or seconds when `seconds` is set). Loops wrap, one-shots clamp. */
export function sample(a: AnimSet, c: Clip, t: number, out: Pose, seconds = false): Pose {
  const last = c.frames - 1; let f = seconds ? t * c.fps : t * last;
  if (c.kind === 'move' || c.kind === 'loop') f -= Math.floor(f / last) * last; else f = f < 0 ? 0 : f > last ? last : f;
  let i = Math.floor(f); if (i >= last) i = last - 1; const k = f - i, C = a.channels, o0 = (c.start + i) * C, o1 = o0 + C, F = a.frames, q = out.q;
  for (let b = 0, j = 0; b < BONE_COUNT; b++, j += 4) {
    const ax = F[o0 + j], ay = F[o0 + j + 1], az = F[o0 + j + 2], aw = F[o0 + j + 3]; let bx = F[o1 + j], by = F[o1 + j + 1], bz = F[o1 + j + 2], bw = F[o1 + j + 3];
    if (ax * bx + ay * by + az * bz + aw * bw < 0) { bx = -bx; by = -by; bz = -bz; bw = -bw; }
    const x = ax + (bx - ax) * k, y = ay + (by - ay) * k, z = az + (bz - az) * k, w = aw + (bw - aw) * k, n = 1 / Math.sqrt(x * x + y * y + z * z + w * w); q[j] = x * n; q[j + 1] = y * n; q[j + 2] = z * n; q[j + 3] = w * n;
  }
  const r0 = o0 + BONE_COUNT * 4, r1 = r0 + C, s = a.pScale; for (let d = 0; d < 3; d++) out.root[d] = (F[r0 + d] + (F[r1 + d] - F[r0 + d]) * k) * s;
  return out;
}

/** a ← blend(a, b, w), optionally with a weight per bone. */
export function blend(a: Pose, b: Pose, w: number, mask?: Float32Array): Pose {
  if (w <= 0) return a; const p = a.q, q = b.q;
  for (let i = 0, j = 0; i < BONE_COUNT; i++, j += 4) {
    const k = mask ? w * mask[i] : w; if (k <= 0) continue; const s = p[j] * q[j] + p[j + 1] * q[j + 1] + p[j + 2] * q[j + 2] + p[j + 3] * q[j + 3] < 0 ? -k : k, r = 1 - k;
    const x = p[j] * r + q[j] * s, y = p[j + 1] * r + q[j + 1] * s, z = p[j + 2] * r + q[j + 2] * s, v = p[j + 3] * r + q[j + 3] * s, n = 1 / Math.sqrt(x * x + y * y + z * z + v * v); p[j] = x * n; p[j + 1] = y * n; p[j + 2] = z * n; p[j + 3] = v * n;
  }
  const k = mask ? w * mask[0] : w; for (let d = 0; d < 3; d++) a.root[d] += (b.root[d] - a.root[d]) * k; return a;
}

/** Turn a bone by a small rotation given in model axes: pitch about X (forward = positive), yaw about Y (left = positive), roll about Z. */
export function turn(p: Pose, bone: number, pitch: number, yaw: number, roll = 0): void {
  const cx = Math.cos(pitch / 2), sx = Math.sin(pitch / 2), cy = Math.cos(yaw / 2), sy = Math.sin(yaw / 2), cz = Math.cos(roll / 2), sz = Math.sin(roll / 2);
  // yaw · pitch · roll
  const ax = cy * sx * cz + sy * cx * sz, ay = sy * cx * cz - cy * sx * sz, az = cy * cx * sz - sy * sx * cz, aw = cy * cx * cz + sy * sx * sz; mulLeft(p.q, bone * 4, ax, ay, az, aw);
}
export function mulLeft(q: Float32Array, o: number, ax: number, ay: number, az: number, aw: number): void {
  const x = q[o], y = q[o + 1], z = q[o + 2], w = q[o + 3]; q[o] = aw * x + ax * w + ay * z - az * y; q[o + 1] = aw * y - ax * z + ay * w + az * x; q[o + 2] = aw * z + ax * y - ay * x + az * w; q[o + 3] = aw * w - ax * x - ay * y - az * z;
}

/** Forward kinematics: model-space rotation and position of every joint. */
export class Skeleton {
  readonly D = new Float32Array(BONE_COUNT * 4); readonly P = new Float32Array(BONE_COUNT * 3); readonly J: Float32Array;
  constructor(private a: AnimSet, g: Gender) { this.J = a.joints[g]; }
  /** All bones, or only those from … to when everything they hang on is already solved. */
  solve(p: Pose, from = 0, to = BONE_COUNT - 1): void {
    const { D, P, J } = this, par = this.a.parent, q = p.q;
    for (let b = from; b <= to; b++) {
      const u = par[b], o = b * 4, i = b * 3; if (u < 0) { D[o] = q[o]; D[o + 1] = q[o + 1]; D[o + 2] = q[o + 2]; D[o + 3] = q[o + 3]; P[i] = p.root[0]; P[i + 1] = p.root[1]; P[i + 2] = p.root[2]; continue; }
      const v = u * 4, ax = D[v], ay = D[v + 1], az = D[v + 2], aw = D[v + 3], x = q[o], y = q[o + 1], z = q[o + 2], w = q[o + 3];
      D[o] = aw * x + ax * w + ay * z - az * y; D[o + 1] = aw * y - ax * z + ay * w + az * x; D[o + 2] = aw * z + ax * y - ay * x + az * w; D[o + 3] = aw * w - ax * x - ay * y - az * z;
      const j = u * 3, dx = J[i] - J[j], dy = J[i + 1] - J[j + 1], dz = J[i + 2] - J[j + 2], tx = 2 * (ay * dz - az * dy), ty = 2 * (az * dx - ax * dz), tz = 2 * (ax * dy - ay * dx);
      P[i] = P[j] + dx + aw * tx + ay * tz - az * ty; P[i + 1] = P[j + 1] + dy + aw * ty + az * tx - ax * tz; P[i + 2] = P[j + 2] + dz + aw * tz + ax * ty - ay * tx;
    }
  }
  /** Skinning matrices into a pose row: first rows of all bones, then second rows, then third rows. */
  write(r: Float32Array, offset = 0): void {
    const { D, P, J } = this, N = BONE_COUNT * 4; let o = offset;
    for (let b = 0; b < BONE_COUNT; b++, o += 4) {
      const x = D[b * 4], y = D[b * 4 + 1], z = D[b * 4 + 2], w = D[b * 4 + 3], jx = J[b * 3], jy = J[b * 3 + 1], jz = J[b * 3 + 2];
      const a = 1 - 2 * (y * y + z * z), c = 2 * (x * y - z * w), d = 2 * (x * z + y * w), e = 2 * (x * y + z * w), f = 1 - 2 * (x * x + z * z), g = 2 * (y * z - x * w), h = 2 * (x * z - y * w), i = 2 * (y * z + x * w), k = 1 - 2 * (x * x + y * y);
      const p = o + N, q = p + N; r[o] = a; r[o + 1] = c; r[o + 2] = d; r[o + 3] = P[b * 3] - a * jx - c * jy - d * jz; r[p] = e; r[p + 1] = f; r[p + 2] = g; r[p + 3] = P[b * 3 + 1] - e * jx - f * jy - g * jz; r[q] = h; r[q + 1] = i; r[q + 2] = k; r[q + 3] = P[b * 3 + 2] - h * jx - i * jy - k * jz;
    }
  }
}
