import type { Grasp, Trio } from '../../contracts.ts';

/**
 * A right hand on the trunk of a tree. For trunks of every thickness (metres from the middle to the bark): how far the palm is from the bark, how the hand is tipped, rolled and turned round the trunk (radians), how far thumb, index finger and the others are closed,
 * and where the tip of the thumb lies as seen from the hand. On a thick trunk it lies flat with the fingers up, round a thin one it reaches aslant.
 * Found by a search over the real skin of both bodies (all men have the same hands, and all women): finger tips, palm and heel lie on the bark within three millimetres, on every trunk between these as well.
 */
const LAID: Readonly<Record<'m' | 'f', readonly (readonly number[])[]>> = {
  m: [
    [0.8, 0.008, 0.008, 0.259, -0.298, 0, 0.014, 0, 0.071, 0.011, -0.014], [0.3, 0.007, 0.013, 0.245, -0.201, 0, 0.027, 0, 0.073, 0.01, -0.011],
    [0.17, 0.005, 0.037, 0.191, -0.008, 0, 0.035, 0, 0.074, 0.007, -0.005], [0.12, 0.004, 0.037, 0.108, 0.235, 0, 0.026, 0, 0.075, 0.005, 0.001],
    [0.09, 0.003, 0.029, 0.031, 0.479, 0, 0.036, 0.033, 0.074, 0.003, 0.006], [0.07, 0.003, 0.021, 0.029, 0.692, 0.003, 0.074, 0.098, 0.077, 0.001, 0.006],
    [0.055, 0.001, 0.059, -0.021, 0.686, 0.008, 0.101, 0.13, 0.075, 0.001, 0.01], [0.043, 0.003, 0.087, -0.054, 0.758, 0.007, 0.159, 0.205, 0.071, 0.001, 0.014],
    [0.034, 0.004, 0.104, -0.057, 0.841, 0.007, 0.211, 0.287, 0.069, 0.001, 0.016],
  ],
  f: [
    [0.8, 0.014, 0.13, 0.3, -0.306, 0.4, 0.188, 0.149, 0.091, 0.04, -0.016], [0.3, 0.012, 0.119, 0.3, -0.207, 0.4, 0.18, 0.135, 0.094, 0.037, -0.011],
    [0.17, 0.007, 0.102, 0.287, -0.012, 0.389, 0.137, 0.094, 0.097, 0.034, -0.008], [0.12, 0.004, 0.05, 0.214, 0.235, 0.385, 0.085, 0.057, 0.099, 0.03, 0],
    [0.09, 0.002, 0.004, 0.139, 0.474, 0.386, 0.064, 0.067, 0.099, 0.027, 0.005], [0.07, 0.001, -0.036, 0.114, 0.679, 0.387, 0.095, 0.132, 0.102, 0.024, 0.006],
    [0.055, -0.001, -0.015, 0.023, 0.633, 0.394, 0.107, 0.147, 0.093, 0.025, 0.016], [0.043, 0, -0.007, -0.03, 0.719, 0.391, 0.174, 0.245, 0.088, 0.026, 0.021],
    [0.034, 0.001, 0.008, -0.039, 0.818, 0.391, 0.256, 0.365, 0.086, 0.027, 0.023],
  ],
};
/** Fingers of a hand on its way. */ const LOOSE: Trio = [0.25, 0.26, 0.32];
const N = 11, Q = new Float64Array(N), A: Trio = [0, 0, 0], Z: Trio = [0, 0, 0], K: Trio = [0, 0, 0], U: Trio = [0, 1, 0], O: Trio = [0, 0, 1], B: Trio = [1, 0, 0], cross = (a: Trio, b: Trio, o: Trio): void => { o[0] = a[1] * b[2] - a[2] * b[1]; o[1] = a[2] * b[0] - a[0] * b[2]; o[2] = a[0] * b[1] - a[1] * b[0]; }, unit = (a: Trio): void => { const l = 1 / (Math.hypot(a[0], a[1], a[2]) || 1); a[0] *= l; a[1] *= l; a[2] *= l; };
/** From the frame of the hand to the world. */ const turned = (x: number, y: number, z: number, o: Trio): void => { const a = A[0] * x + A[1] * y + A[2] * z, b = Z[0] * x + Z[1] * y + Z[2] * z, c = K[0] * x + K[1] * y + K[2] * z; for (let i = 0; i < 3; i++) o[i] = U[i] * a + O[i] * b + B[i] * c; };

/**
 * Writes the grasp, which counts from the world. `x`, `y`, `z`: the middle of the trunk as high as the palm; `r`: from there to the bark on the side (`east`, `south`) where the hand comes to lie; `lx`, `lz`: how far the trunk leans with every metre of its height;
 * `off`: metres that the hand is still away from the bark; `shut`: 0 a hand on its way … 1 one that lies there.
 */
export function lay(g: Grasp, who: 'm' | 'f', x: number, y: number, z: number, r: number, east: number, south: number, lx: number, lz: number, off: number, shut: number): void {
  const t = LAID[who], n = t.length; let i = 0; while (i < n - 2 && t[i + 1][0] > r) i++; const a = t[i], b = t[i + 1], u = Math.min(1, Math.max(0, Math.log(r / a[0]) / Math.log(b[0] / a[0]))); for (let k = 0; k < N; k++) Q[k] = a[k] + (b[k] - a[k]) * u;
  // The trunk as the hand sees it: which way it goes, and which way its middle is.
  const st = Math.sin(Q[2]), ct = Math.cos(Q[2]), c = Math.cos(Q[3]), s = Math.sin(Q[3]), ax = Math.sin(Q[4]) * ct, ay = Math.cos(Q[4]) * ct, zz = 1 - st * st; A[0] = ax * c + st * s; A[1] = ay; A[2] = st * c - ax * s; Z[0] = zz * s - st * ax * c; Z[1] = -st * ay; Z[2] = st * ax * s + zz * c; unit(Z); cross(A, Z, K);
  // And as it stands in the world.
  U[0] = lx; U[1] = 1; U[2] = lz; unit(U); const d = east * U[0] + south * U[2]; O[0] = -(east - d * U[0]); O[1] = d * U[1]; O[2] = -(south - d * U[2]); unit(O); cross(U, O, B);
  const far = r + Q[1] + off, { at } = g; at[0] = x - O[0] * far; at[1] = y - O[1] * far; at[2] = z - O[2] * far; turned(0, 1, 0, g.fingers); turned(0, 0, 1, g.palm); const h = (g.thumb ??= [0, 0, 0]); turned(Q[8], Q[9], Q[10], h); for (let k = 0; k < 3; k++) h[k] += at[k]; const f = (g.curl ??= [0, 0, 0]); for (let k = 0; k < 3; k++) f[k] = LOOSE[k] + (Q[5 + k] - LOOSE[k]) * shut;
}
