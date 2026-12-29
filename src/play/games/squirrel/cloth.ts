import { fetchMesh } from '../../../characters/avatars.ts';
import type { Gender, MeshData } from '../../../characters/data.ts';
import { HANDS } from '../../../characters/fingers.ts';
import type { AssetLoader } from '../../../core/types.ts';

/**
 * How somebody's hands lie on what they wear. Between bare knees, wide trousers and a gown there are nine centimetres, and no two hips slope alike: one hand for everybody would hover over the first, sink into the second and lose its little finger in the third.
 * So the cloth beside the hips and over the thighs is read from the mesh of whoever plays, as a small relief seen from outside, and a hand with its five fingers is laid down on it, once for everything they wear.
 */
/** A hand at rest takes ten numbers: how far the skin of its palm is from the bone, metres; where its fingers point; where the palm looks; how far the thumb, the index finger and the others are bent. The directions are those of the place: along it, across it, out of it. */
export const LAY = 10;
/** Eight hands: on the left thigh, RESTS metres above the knee (towards the hip, inwards, away from the bone); on the right thigh; on the left and on the right hip (up, forward, to the side), RIM metres over the middle of the hips and before it. Then how far his clothes stand out on the left and on the right of him between hips and elbows, metres. */
export type Cloth = Float32Array;
export const RESTS = [0.1, 0.17, 0.24] as const, RIM = [0.085, 0.02] as const, HIPS = 6 * LAY, GIRTH = HIPS + 2 * LAY;
/** The mean of all who can be played: what everybody has until it is known better. */
export const PLAIN: Cloth = new Float32Array([0.088, 0.091, 0.092, 0.088, 0.091, 0.092].flatMap((out) => [out, -0.99, -0.055, 0.04, 0.11, -0.04, -1, 0, 0.085, 0.033]).concat([0.185, 0.185].flatMap((out) => [out, -0.54, 0.79, 0.165, -0.52, -0.39, -1, -0.365, 0.3, 0.22]), [0.18, 0.18]));

type V = readonly [number, number, number];
const dot = (a: V, b: V): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a: V, b: V): V => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = (a: V): V => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, less = (a: V, b: V): V => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
/** The bone that a corner mostly hangs on. */
const bone = (m: MeshData, v: number): number => { let b = v * 4; for (let k = b + 1; k < v * 4 + 4; k++) if (m.weights[k] > m.weights[b]) b = k; return m.joints[b] & 63; };
const corner = (m: MeshData, v: number): V => [(m.position[v * 4] / 65535) * 2.2 - 1.1, (m.position[v * 4 + 1] / 65535) * 2.2 - 0.05, (m.position[v * 4 + 2] / 65535) * 2.2 - 1.1];

/** The outermost cloth over a plane: its height at every knot of a net, GAP apart; 0 where there is none. */
interface Relief { u: number; v: number; nu: number; nv: number; h: Float32Array }
const GAP = 0.02;
/** Seen along `c` from the point `o`, over `a` from u and over `b` from v; nothing farther out than `most`, for there are the arms. `where`: each corner of the mesh, as he stands or otherwise; `mine`: whether it belongs to this at all. */
function relief(m: MeshData, where: (v: number) => V, mine: (v: number) => boolean, o: V, a: V, b: V, c: V, u: number, v: number, nu: number, nv: number, most: number): Relief {
  const F = new Float32Array(m.vertices * 3), done = new Uint8Array(m.vertices), h = new Float32Array(nu * nv), I = m.index, [from, count] = m.lods[0].opaque, place = (i: number): number => { if (!done[i]) { done[i] = 1; const p = less(where(i), o); F[i * 3] = (dot(p, a) - u) / GAP; F[i * 3 + 1] = (dot(p, b) - v) / GAP; F[i * 3 + 2] = dot(p, c); } return i * 3; };
  for (let i = from; i < from + count; i += 3) {
    if (!mine(I[i]) && !mine(I[i + 1]) && !mine(I[i + 2])) continue; const A = place(I[i]), B = place(I[i + 1]), C = place(I[i + 2]), x0 = Math.max(0, Math.ceil(Math.min(F[A], F[B], F[C]))), x1 = Math.min(nu - 1, Math.floor(Math.max(F[A], F[B], F[C]))), y0 = Math.max(0, Math.ceil(Math.min(F[A + 1], F[B + 1], F[C + 1]))), y1 = Math.min(nv - 1, Math.floor(Math.max(F[A + 1], F[B + 1], F[C + 1])));
    for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) {
      const p = F[A] - x, q = F[A + 1] - y, r = F[B] - x, s = F[B + 1] - y, t = F[C] - x, w = F[C + 1] - y, e = r * w - t * s, f = t * q - p * w, g = p * s - r * q, n = e + f + g; if (!n || ((e < 0 || f < 0 || g < 0) && (e > 0 || f > 0 || g > 0))) continue; const d = (e * F[A + 2] + f * F[B + 2] + g * F[C + 2]) / n; if (d < most && d > h[x * nv + y]) h[x * nv + y] = d;
    }
  } return { u, v, nu, nv, h };
}

/** The skin of the left hand, open: x to the side of the little finger, y along the hand, z out of the palm, counted from the palm; only what can touch something under it, the lowest corner in every 7 millimetres. `part`: 1 … 5 the ends of thumb, index, middle, ring and little finger, 6 the palm, 7 … 11 what the fingers have before their last joint. `at`: the two joints of each finger. */
interface Hand { p: Float32Array; part: Uint8Array; at: (readonly [V, V])[] }
function skin(m: MeshData, bones: readonly string[], J: ArrayLike<number>, g: Gender): Hand {
  const n = (b: string): number => bones.indexOf(`L ${b}`), at = (b: string): V => { const i = n(b) * 3; return [J[i], J[i + 1], J[i + 2]]; }, H = at('Hand'), M = at('Mid1'), y = unit(less(M, H)), z = unit(cross(y, less(at('Index1'), M))), x = cross(y, z), o: V = [0, 1, 2].map((k) => H[k] + (M[k] - H[k]) * 0.85 + z[k] * 0.028) as unknown as V, own = (p: V): V => { const d = less(p, o); return [dot(d, x), dot(d, y), dot(d, z)]; };
  const F = HANDS[g].fingers, joint = (f: string, n = 0): [V, V] => [0, 1].map((k) => own(less(at(`${f}${k + 1}`), [0, 1, 2].map((i) => (F[0][k][i] - F[n][k][i]) / 1000) as unknown as V))) as [V, V], mid = joint('Mid'), slant = (mid[1][0] - mid[0][0]) / (mid[1][1] - mid[0][1]), kinds = new Map<number, [number, number]>([[n('Hand'), [0, 0]], [n('Thumb1'), [1, 1]], [n('Thumb2'), [1, 2]], [n('Index1'), [2, 1]], [n('Index2'), [2, 2]], [n('Mid1'), [3, 1]], [n('Mid2'), [3, 2]]]), low = new Map<number, [number, V]>(), [from, count] = m.lods[0].opaque;
  for (let i = from; i < from + count; i++) {
    const v = m.index[i], kind = kinds.get(bone(m, v)); if (!kind) continue; const q = own(corner(m, v)); if (!kind[0] && q[1] < -0.075) continue; /* the wrist */
    const aside = q[0] - mid[0][0] - (q[1] - mid[0][1]) * slant, finger = kind[0] === 3 ? (aside > 0.034 ? 5 : aside > 0.0115 ? 4 : 3) : kind[0], part = kind[1] === 2 ? finger : 6 + finger, cell = (part * 64 + Math.floor(q[0] / 0.007) + 32) * 64 + Math.floor(q[1] / 0.007) + 32, was = low.get(cell); if (!was || was[1][2] < q[2]) low.set(cell, [part, q]); // the bones of the middle finger carry its two neighbours as well, which turn about knuckles of their own (fingers.ts)
  } const l = [...low.values()]; return { p: new Float32Array(l.flatMap((c) => c[1] as unknown as number[])), part: new Uint8Array(l.map((c) => c[0])), at: [mid, joint('Thumb'), joint('Index'), mid, joint('Mid', 1), joint('Mid', 2)] };
}

/** The whole takes some hundredths of a second, on a phone more than a tenth: it is done a millisecond at a time, for he will not need his knees before the squirrel is up its tree. */
let since = 0; const pause = async (): Promise<void> => { if (performance.now() - since > 1) { await new Promise((r) => setTimeout(r, 10)); since = performance.now(); } };
const clamp = (x: number, m: number): number => (x < -m ? -m : x > m ? m : x);
/** What the hand can do on its way down: how far out it is; the tilt of the palm, two ways; the rise of the fingers; the bend of the thumb, the index finger and the others; the turn on the spot; and the fingers arching. */
const WAYS = [[0.01, 0, 0, 0, 0, 0, 0, 0], [0, 0.15, 0, 0, 0, 0, 0, 0], [0, 0, 0.15, 0, 0, 0, 0, 0], [0, 0, 0, 0.1, 0, 0, 0, 0], [0, 0, 0, 0, 0.15, 0, 0, 0], [0, 0, 0, 0, 0, 0.1, 0, 0], [0, 0, 0, 0, 0, 0, 0.1, 0], [0, 0, 0, 0, 0, 0, 0, 0.12], [0, 0, 0, 0.1, 0, 0.12, 0.12, 0]];
/** Millimetres that the tip of a finger may stay above the cloth: three of them bend together, and where the middle one hovers a little the smallest need not sink in. */
const SLACK = [0, 1, 1, 3, 2, 0];
/** The lowest point of each part of the hand; and where each part is: three rows of four, along the cloth and across it in knots of its net, and out of it. The axis that a thumb bends about (limbs.ts). */
const deep = new Float64Array(12), put = new Float64Array(144), W = Math.hypot(0.75, 0.65), AX = 0.75 / W, AY = -0.65 / W;
type Rows = readonly [V, V, V];
/** Turned by `t` about the axis (x, y, 0). */
const turned = (x: number, y: number, t: number): Rows => { const c = Math.cos(t), s = Math.sin(t), d = 1 - c; return [[c + x * x * d, x * y * d, y * s], [x * y * d, c + y * y * d, -x * s], [-y * s, x * s, c]]; }, of = (R: Rows, v: V): V => [dot(R[0], v), dot(R[1], v), dot(R[2], v)];
/** Lays the hand down at (u, v) with its fingers along (du, dv), and turns and bends it until palm and fingers touch the cloth, none of them more than a little way in, the palm by `press` millimetres: it has a weight on it. */
async function lay(r: Relief, k: Hand, u: number, v: number, du: number, dv: number, press: number, arch: number): Promise<number[]> {
  const { p, part } = k, frame = (s: readonly number[]): [V, V, V] => { const c = Math.cos(s[7]), d = Math.sin(s[7]), y = unit([du * c - dv * d, du * d + dv * c, s[3]]), q: V = [s[1], s[2], -1], e = dot(q, y), z = unit([q[0] - y[0] * e, q[1] - y[1] * e, q[2] - y[2] * e]); return [cross(y, z), y, z]; };
  const cost = (s: readonly number[]): number => {
    const [X, Y, Z] = frame(s), at = [(u - r.u) / GAP, (v - r.v) / GAP, s[0]]; deep.fill(1);
    const place = (n: number, R: Rows | null, o: V): void => { for (let i = 0; i < 3; i++) { const k = i < 2 ? 1 / GAP : 1, a = X[i] * k, b = Y[i] * k, c = Z[i] * k, q = n * 12 + i * 4; for (let j = 0; j < 3; j++) put[q + j] = R ? a * R[0][j] + b * R[1][j] + c * R[2][j] : j ? (j > 1 ? c : b) : a; put[q + 3] = at[i] + a * o[0] + b * o[1] + c * o[2]; } }; place(6, null, [0, 0, 0]);
    for (let g = 1; g < 6; g++) { const [K, L] = k.at[g], t = g === 1 ? s[4] : g === 2 ? s[5] : s[6], x = g === 1 ? AX : 1, y = g === 1 ? AY : 0, A = turned(x, y, t * (g === 1 ? 0.7 : g === 2 ? 1.25 : 1.3)), B = turned(x, y, t * (g === 1 ? 1.5 : g === 2 ? 2.7 : 2.8)), a = of(A, K), b = of(A, L), c = of(B, L); place(6 + g, A, less(K, a)); place(g, B, [K[0] + b[0] - a[0] - c[0], K[1] + b[1] - a[1] - c[1], K[2] + b[2] - a[2] - c[2]]); }
    for (let i = 0; i < part.length; i++) {
      const x = p[i * 3], y = p[i * 3 + 1], z = p[i * 3 + 2], n = part[i], q = n * 12, a = put[q] * x + put[q + 1] * y + put[q + 2] * z + put[q + 3], b = put[q + 4] * x + put[q + 5] * y + put[q + 6] * z + put[q + 7], c = put[q + 8] * x + put[q + 9] * y + put[q + 10] * z + put[q + 11];
      const a0 = Math.min(r.nu - 2, Math.max(0, Math.floor(a))), b0 = Math.min(r.nv - 2, Math.max(0, Math.floor(b))), e = Math.min(1, Math.max(0, a - a0)), f = Math.min(1, Math.max(0, b - b0)), o = a0 * r.nv + b0, h0 = r.h[o], h1 = r.h[o + 1], h2 = r.h[o + r.nv], h3 = r.h[o + r.nv + 1], low = h0 + (h1 - h0) * f, high = h2 + (h3 - h2) * f, sa = (high - low) / GAP, sb = ((h1 - h0) * (1 - e) + (h3 - h2) * e) / GAP, d = (c - low - (high - low) * e) / Math.sqrt(1 + sa * sa + sb * sb); if (d < deep[n]) deep[n] = d;
    }
    const palm = deep[6] * 1000 + press; let bad = Math.max(0, palm, -6 - palm) ** 2 + 60 * s[7] ** 2 + 40 * s[3] ** 2 + 12 * (s[4] ** 2 + s[5] ** 2 + s[6] ** 2); for (let g = 1; g < 6; g++) { const tip = deep[g] * 1000; bad += Math.max(0, tip - SLACK[g], (-6 - tip) * 1.3) ** 2 + Math.max(0, -7 - deep[g + 6] * 1000) ** 2; } return bad;
  };
  // It begins as flat as the cloth is there on the whole, the fingers a little arched, and feels its way down from that: a step in each way it can move, and once more in the direction that helped.
  const h = (x: number, y: number): number => r.h[Math.round((u + x - r.u) / GAP) * r.nv + Math.round((v + y - r.v) / GAP)], slope = [(h(0.04, 0) - h(-0.04, 0)) / 0.08, (h(0, 0.04) - h(0, -0.04)) / 0.08].map((x) => clamp(x, 0.6)), tidy = (q: number[]): number[] => { for (let i = 4; i < 8; i++) q[i] = clamp(q[i], 0.5); return q; };
  let s = [h(0, 0) || 0.1, slope[0], slope[1], (slope[0] * du + slope[1] * dv) / Math.hypot(du, dv) + arch, -0.2, 0.1 + arch, 0.05 + arch, 0], best = cost(s), step = 1;
  for (let t = 0; t < 24; t++) {
    await pause(); const was = s; for (const w of WAYS) for (const d of [step, -step]) { const q = tidy(s.map((x, i) => x + w[i] * d)), c = cost(q); if (c < best) { best = c; s = q; break; } }
    if (s !== was) { const q = tidy(s.map((x, i) => 2 * x - was[i])), c = cost(q); if (c < best) { best = c; s = q; } } if (s === was || t > 4) step *= 0.8;
  }
  const [, y] = frame(s); return [s[0], y[0], y[1], y[2], s[1], s[2], -1, s[4], s[5], s[6]];
}

/** How far he is bent over his knees (body.ts), degrees: the hips, the knees. The hem of a coat comes up from the thighs then, and the knees fill their trousers. */
const BENT = { m: [52, 43], f: [61, 58] } as const;
/** The corners of the mesh as they are then, for whoever sits on this thigh: trunk and shins turned about their joints. */
function bent(m: MeshData, bones: readonly string[], hip: V, knee: V, g: Gender): (v: number) => V {
  const part = bones.map((b) => (/ (Calf|Foot|Toe)/.test(b) ? 1 : / Thigh/.test(b) ? 2 : 0)), ways = ([[hip, BENT[g][0]], [knee, BENT[g][1]]] as const).map(([j, a]) => ({ j, c: Math.cos((a * Math.PI) / 180), s: Math.sin((a * Math.PI) / 180) }));
  return (v) => { const p = corner(m, v), out = [p[0], 0, 0]; let all = 0; for (let k = v * 4; k < v * 4 + 4; k++) { const w = m.weights[k], q = w ? ways[part[m.joints[k] & 63] ?? 0] : undefined; all += w; if (!q) { out[1] += w * p[1]; out[2] += w * p[2]; continue; } const y = p[1] - q.j[1], z = p[2] - q.j[2]; out[1] += w * (q.j[1] + y * q.c - z * q.s); out[2] += w * (q.j[2] + y * q.s + z * q.c); } return [out[0], out[1] / all, out[2] / all]; };
}

async function measure(m: MeshData, bones: readonly string[], J: ArrayLike<number>, g: Gender): Promise<Cloth> {
  const at = (n: string): V => { const i = bones.indexOf(n) * 3; return [J[i], J[i + 1], J[i + 2]]; }, hand = skin(m, bones, J, g), o = at('Pelvis'), legs = bones.map((b) => / (Thigh|Calf)$/.test(b)); /* a shirt hangs down before the thighs when he bends over them: his hands go under it */
  const all: number[] = [], broad: number[] = []; for (const [s, e] of [['L', 1], ['R', -1]] as const) {
    const k = at(`${s} Calf`), t = unit(less(at(`${s} Thigh`), k)), n = unit([-t[0] * t[2], -t[1] * t[2], 1 - t[2] * t[2]]), i = cross(n, t); await pause(); const r = relief(m, bent(m, bones, at(`${s} Thigh`), k, g), (v) => legs[bone(m, v)], k, t, [i[0] * e, i[1] * e, i[2] * e], n, -0.1, -0.12, 24, 13, 0.24); for (const x of RESTS) all.push(...(await lay(r, hand, x, 0, -1, -0.08, 6, 0)));
  }
  for (const e of [1, -1]) { await pause(); const r = relief(m, (v) => corner(m, v), () => true, o, [0, 1, 0], [0, 0, 1], [e, 0, 0], -0.12, -0.1, 16, 17, 0.3); all.push(...(await lay(r, hand, RIM[0], RIM[1], -0.45, 0.85, 10, 0.1))); broad.push(r.h.subarray(9 * r.nv).reduce((a, x) => Math.max(a, x), 0)); } return new Float32Array([...all, ...broad]);
}
const known = new Map<string, Promise<Cloth>>();
/** Of this person in these clothes, on the mesh that is on the screen, `fine` or light: over a gown the two are centimetres apart. The browser has it already. */
export function clothOf(assets: AssetLoader, id: string, fine: boolean, g: Gender, bones: readonly string[], J: ArrayLike<number>): Promise<Cloth> { const k = fine ? `${id}.mesh` : id; let c = known.get(k); if (!c) { known.set(k, (c = fetchMesh(assets, k, '').then((m) => measure(m, bones, J, g)))); c.catch(() => known.delete(k)); } return c; }
