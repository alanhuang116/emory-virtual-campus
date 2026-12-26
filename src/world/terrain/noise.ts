/** Pictures that are worked out on the spot, in the ground worker (worker.ts). */
export interface GroundMaps { noise: Uint8Array; crack: Uint8Array; pave: Uint8Array }
/** Tileable RGBA noise, 512 px: r broad clouds, g finer clouds, b and a the slope towards +u and +v of soft bumps 4 to 32 px long (value * 2 - 1, rms 0.3). */
export const NOISE = 512;
export function noiseTexture(): Uint8Array {
  const N = NOISE, M = N * N, out = new Uint8Array(M * 4); let s = 1234567; const rnd = (): number => { s = (Math.imul(s, 1103515245) + 12345) & 0x7fffffff; return s / 0x7fffffff; };
  const cloud = (cells: number[], weight: number[]): Float32Array => {
    const o = new Float32Array(M);
    cells.forEach((c, k) => {
      const g = new Float32Array(c * c); for (let i = 0; i < g.length; i++) g[i] = rnd() * 2 - 1; const t = N / c, ix = new Int32Array(N), fx = new Float32Array(N); for (let i = 0; i < N; i++) { const u = i / t; ix[i] = u | 0; const f = u - ix[i]; fx[i] = f * f * (3 - 2 * f); }
      for (let y = 0; y < N; y++) { const r = ix[y] * c, r2 = ((ix[y] + 1) % c) * c, fy = fx[y]; for (let x = 0; x < N; x++) { const a = ix[x], b = (a + 1) % c, f = fx[x], p = g[r + a] + (g[r + b] - g[r + a]) * f, q = g[r2 + a] + (g[r2 + b] - g[r2 + a]) * f; o[y * N + x] += (p + (q - p) * fy) * weight[k]; } }
    });
    let m = 0; for (const v of o) m += v * v; m = Math.sqrt(m / o.length); for (let i = 0; i < o.length; i++) o[i] = 0.5 + o[i] / m * 0.18; return o;
  };
  const a = cloud([4, 8, 16, 32, 64], [1, 0.7, 0.45, 0.28, 0.17]), b = cloud([16, 32, 64, 128, 256], [1, 0.8, 0.6, 0.45, 0.3]);
  // bumps: white noise blurred to four sizes, each with about the same slope
  const h = new Float32Array(M), t = new Float32Array(M); let w = new Float32Array(M);
  const blur = (v: Float32Array, o: Float32Array, r: number, step: number, line: number): void => { const k = 1 / (2 * r + 1); for (let l = 0; l < N; l++) { const at = l * line; let q = 0; for (let i = -r; i <= r; i++) q += v[at + ((i + N) % N) * step]; for (let i = 0; i < N; i++) { o[at + i * step] = q * k; q += v[at + ((i + r + 1) % N) * step] - v[at + ((i - r + N) % N) * step]; } } };
  for (const r of [1, 2, 4, 8]) { for (let i = 0; i < M; i++) w[i] = rnd() - 0.5; for (let p = 0; p < 3; p++) { blur(w, t, r, 1, N); blur(t, w, r, N, 1); } let m = 0; for (const v of w) m += v * v; m = (r + 0.7) / Math.sqrt(m / M); for (let i = 0; i < M; i++) h[i] += w[i] * m; }
  const dx = new Float32Array(M), dy = new Float32Array(M); let m = 0; for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const i = y * N + x; dx[i] = h[y * N + ((x + 1) % N)] - h[y * N + ((x + N - 1) % N)]; dy[i] = h[((y + 1) % N) * N + x] - h[((y + N - 1) % N) * N + x]; m += dx[i] * dx[i] + dy[i] * dy[i]; }
  m = 0.3 / Math.sqrt(m / (2 * M)); const byte = (v: number): number => Math.max(0, Math.min(255, Math.round(v)));
  for (let i = 0; i < M; i++) { out[i * 4] = byte(a[i] * 255); out[i * 4 + 1] = byte(b[i] * 255); out[i * 4 + 2] = byte(127.5 + dx[i] * m * 127.5); out[i * 4 + 3] = byte(127.5 + dy[i] * m * 127.5); }
  return out;
}

/** Cracks of old asphalt and concrete, one tile of 24 x 24 m: r how far the nearest one is (0.5 = here, +- CRACK_REACH), g how wide it is there (0 closed … 0.6 = 4.5 mm; above 0.7 a band of tar), b how far the rim of the nearest patch is (above 0.5 inside), a its tone. The side of a line gives the sign, so the lines stay sharp between the texels; that works because every line closes and as many run through the tile from side to side as an even number. */
export const CRACK = 512, CRACK_TILE = 24, CRACK_REACH = 0.16;
export function crackTexture(): Uint8Array {
  const N = CRACK, T = CRACK_TILE, S = T / N, R = CRACK_REACH, far = new Float32Array(N * N).fill(R * R), wide = new Float32Array(N * N), flip = new Uint8Array(N * N), left = new Uint8Array(N), rim = new Float32Array(N * N).fill(-1), tone = new Float32Array(N * N).fill(1);
  let s = 5551212; const rnd = (): number => { s = (Math.imul(s, 1103515245) + 12345) & 0x7fffffff; return s / 0x7fffffff; }, wrap = (i: number): number => i & (N - 1), ends = (x: number): number => Math.ceil(x / S - 0.5);
  /** One straight bit from a to b: x, y, width. */
  const bit = (a: number[], b: number[]): void => {
    const dx = b[0] - a[0], dy = b[1] - a[1], l = dx * dx + dy * dy || 1e-9;
    for (let j = ends(Math.min(a[1], b[1]) - R), j1 = ends(Math.max(a[1], b[1]) + R); j < j1; j++) for (let i = ends(Math.min(a[0], b[0]) - R), i1 = ends(Math.max(a[0], b[0]) + R); i < i1; i++) {
      const x = (i + 0.5) * S - a[0], y = (j + 0.5) * S - a[1], t = Math.max(0, Math.min(1, (x * dx + y * dy) / l)), u = x - t * dx, v = y - t * dy, d = u * u + v * v, k = wrap(j) * N + wrap(i); if (d < far[k]) { far[k] = d; wide[k] = a[2] + (b[2] - a[2]) * t; }
    }
    if (dy) for (let j = ends(Math.min(a[1], b[1])), j1 = ends(Math.max(a[1], b[1])); j < j1; j++) { const x = a[0] + (((j + 0.5) * S - a[1]) / dy) * dx, i = ends(x - Math.floor(x / T) * T); if (i < N) flip[wrap(j) * N + i] ^= 1; }
    if (dx) for (let m = Math.ceil(Math.min(a[0], b[0]) / T), m1 = Math.ceil(Math.max(a[0], b[0]) / T); m < m1; m++) { const y = a[1] + ((m * T - a[0]) / dx) * dy, j = ends(y - Math.floor(y / T) * T); if (j < N) left[j] ^= 1; }
  };
  const run = (p: number[][]): void => { for (let i = 1; i < p.length; i++) bit(p[i - 1], p[i]); };
  /** Shift of a line that wanders: corners every T / c metres, joined straight, the same at both ends. */
  const wander = (sizes: [number, number][]): ((t: number) => number) => { const g = sizes.map(([c, w]) => Array.from({ length: c }, () => (rnd() - 0.5) * w)); return (t) => g.reduce((v, r) => { const u = t * r.length, i = Math.floor(u), f = u - i, n = r.length; return v + r[i % n] + (r[(i + 1) % n] - r[i % n]) * f; }, 0); };
  const through = (across: boolean, at: number, width: (t: number) => number): void => { const z = wander([[10, 0.9], [40, 0.32], [160, 0.10]]), n = 170; run(Array.from({ length: n + 1 }, (_, i) => { const t = i / n, a = at + z(t), b = t * T; return across ? [a, b, width(t)] : [b, a, width(t)]; })); };
  const loop = (x: number, y: number, r: number, n: number, ragged: number, width: (a: number, x: number, y: number) => number): void => { const p = Array.from({ length: n }, (_, i) => { const a = ((i + (rnd() - 0.5) * 0.7) / n) * 6.28319, q = r * (1 + (rnd() - 0.5) * ragged), u = x + Math.cos(a) * q, v = y + Math.sin(a) * q; return [u, v, width(a, u, v)]; }); run([...p, p[0]]); };
  const on = (a: number, b: number, w: number) => (t: number): number => w * Math.max(0, Math.min(1, Math.min(t - a, b - t) * 12));
  through(true, 5.5, (t) => 0.30 + 0.22 * Math.sin(t * 25)); through(true, 17.2, () => 0.95); through(false, 8.3, on(0.08, 0.55, 0.42)); through(false, 19.0, (t) => (t > 0.45 && t < 0.98 ? 0.92 : on(0.02, 0.36, 0.3)(t)));
  for (const [x, y, r, a, b] of [[7.4, 3.2, 2.2, 2.6, 4.1], [3.2, 14.5, 2.6, -0.6, 0.9], [14.0, 9.8, 2.0, 0.5, 1.8], [20.5, 20.3, 2.4, 3.3, 4.6], [10.6, 21.4, 1.7, 1.2, 2.9], [21.6, 6.0, 1.8, -1.0, 0.5]]) loop(x, y, r, 26, 0.16, (t) => { const m = (a + b) / 2, d = Math.abs(((t - m + 9.42478) % 6.28319) - 3.14159); return 0.36 * Math.max(0, 1 - d / ((b - a) / 2)); }); // branches: a part of a ring is open
  for (const [x, y, r] of [[6.2, 9.6, 1.5], [18.6, 15.2, 1.2]]) for (let k = 0; k < 17; k++) { const a = rnd() * 6.28319, q = Math.sqrt(rnd()) * r * 0.8; loop(x + Math.cos(a) * q, y + Math.sin(a) * q, 0.20 + 0.32 * rnd(), 9, 0.5, (_, u, v) => 0.30 * Math.max(0, 1 - (Math.hypot(u - x, v - y) / r) ** 3)); } // worn out: a net of cracks
  for (const [x, y, w, h, c] of [[12.4, 14.6, 1.5, 0.95, 0.62], [1.6, 20.4, 0.75, 1.15, 0.80], [21.2, 11.4, 1.9, 0.60, 0.72]]) for (let j = ends(y - h - R), j1 = ends(y + h + R); j < j1; j++) for (let i = ends(x - w - R), i1 = ends(x + w + R); i < i1; i++) { const d = Math.min(w - Math.abs((i + 0.5) * S - x), h - Math.abs((j + 0.5) * S - y)), k = wrap(j) * N + wrap(i); rim[k] = d; tone[k] = c; }
  const out = new Uint8Array(N * N * 4), byte = (v: number): number => (v <= 0 ? 0 : v >= 1 ? 255 : (v * 255 + 0.5) | 0); let side = 0;
  for (let j = 0; j < N; j++) { side ^= left[j]; let p = side; for (let i = 0; i < N; i++) { const k = j * N + i; p ^= flip[k]; const d = Math.sqrt(far[k]) / (2 * R); out[k * 4] = byte(p ? 0.5 - d : 0.5 + d); out[k * 4 + 1] = byte(wide[k]); out[k * 4 + 2] = byte(0.5 + rim[k] / (2 * R)); out[k * 4 + 3] = byte(tone[k]); } }
  return out;
}

/**
 * Which stone covers a cell, 64 x 256 texels to be read one by one. Rows 0, 64, 128: running bond and herringbone (cells of 4 inches), large flags (cells of one foot): cells back to the corner of the stone, its size in cells.
 * From row 192 on: 64 colours a row, half of the colour in relation to the mean, one of them for every stone: slabs of concrete, clay bricks, concrete pavers, sandstone in three colours, dark slate, bluestone, flagstones in many colours, the pinkish bricks of the basket weave.
 * Rows 200 and 204: basket weave (two bricks side by side fill a square, the next square is turned) and bricks set on end along a line; both repeat after four cells. Row 208: the grey bricks of such a line.
 */
export const PAVE: [number, number] = [64, 256];
/** Mean colour of the pinkish bricks that lie in basket weave (the plaza round the skeleton sculpture; a photograph beside concrete). */
export const PINK: [number, number, number] = [0.195, 0.121, 0.114];
export function paveTexture(): Uint8Array {
  const [W, H] = PAVE, out = new Uint8Array(W * H * 4); let s = 90125; const rnd = (): number => { s = (Math.imul(s, 1103515245) + 12345) & 0x7fffffff; return s / 0x7fffffff; }, put = (x: number, y: number, v: number[]): void => { for (let c = 0; c < 4; c++) out[(y * W + (x % W)) * 4 + c] = v[c]; };
  for (let y = 0; y < 64; y++) for (let x = 0; x < 64; x++) { put(x, y, [(x - y) & 1, 0, 2, 1]); put(x, 64 + y, [[0, 0, 2, 1], [1, 0, 2, 1], [0, 1, 1, 2], [0, 0, 1, 2]][(x - y) & 3]); }
  const flag = (x0: number, x1: number, y0: number, y1: number): void => { for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) put(x, 128 + y, [x - x0, y - y0, x1 - x0, y1 - y0]); };
  for (let y = 0; y < 64; y += 4) for (let x = Math.floor(rnd() * 6), end = x + 64; x < end;) { const w = end - x === 4 ? 4 : 6, a = x + (w === 4 ? 2 : 2 + Math.floor(rnd() * 2.99)); for (const [l, r] of [[x, a], [a, x + w]]) { const m = y + 1 + Math.floor(rnd() * 2.99); for (const [t, b] of [[y, m], [m, y + 4]]) { const c = r - l > 2 && rnd() > 0.3 ? Math.floor((l + r) / 2 + rnd()) : r; flag(l, c, t, b); if (c < r) flag(c, r, t, b); } } x += w; }
  const mix = (a: number[], b: number[], t: number): number[] => a.map((v, i) => v + (b[i] - v) * t), rows: [number[], (a: number, b: number) => number[]][] = [
    [[1, 1, 1], (a, b) => (a > 0.965 ? [1.16, 1.19, 1.23] : mix([1.015, 0.995, 0.97], [0.99, 1, 1.015], (a * 7.3) % 1).map((v) => v * (0.93 + 0.13 * b)))],
    [[0.349, 0.153, 0.113], (a, b) => (a < 0.42 ? [0.372, 0.159, 0.115] : a < 0.68 ? [0.433, 0.195, 0.14] : a < 0.9 ? [0.291, 0.12, 0.091] : [0.182, 0.11, 0.093]).map((v) => v * (0.88 + 0.24 * b))], [[1, 1, 1], (a) => [1, 1, 1].map(() => 0.86 + 0.28 * a)],
    [[0.229, 0.219, 0.202], (a, b) => (a < 0.64 ? mix([0.135, 0.155, 0.163], [0.19, 0.205, 0.205], b) : a < 0.84 ? mix([0.4, 0.3, 0.195], [0.31, 0.235, 0.16], b) : mix([0.38, 0.345, 0.325], [0.3, 0.28, 0.28], b))],
    [[0.124, 0.131, 0.135], (a, b) => (a < 0.9 ? mix([0.085, 0.095, 0.104], [0.13, 0.14, 0.145], b) : [0.245, 0.227, 0.209])], [[0.161, 0.17, 0.174], (a, b) => (a < 0.85 ? mix([0.125, 0.145, 0.16], [0.18, 0.195, 0.2], b) : [0.21, 0.17, 0.14])],
    [[0.225, 0.185, 0.15], (a, b) => (a < 0.36 ? mix([0.2, 0.195, 0.15], [0.275, 0.255, 0.195], b) : a < 0.58 ? mix([0.3, 0.225, 0.145], [0.37, 0.285, 0.19], b) : a < 0.76 ? mix([0.19, 0.14, 0.112], [0.255, 0.195, 0.155], b) : a < 0.88 ? mix([0.255, 0.115, 0.068], [0.32, 0.165, 0.095], b) : mix([0.115, 0.092, 0.1], [0.17, 0.138, 0.142], b))],
    [PINK, (a, b) => (a < 0.38 ? [1.05, 1, 0.98] : a < 0.62 ? [1.13, 0.95, 0.85] : a < 0.83 ? [0.94, 1.04, 1.08] : [0.78, 1.04, 1.17]).map((v, i) => v * PINK[i] * (0.88 + 0.24 * b))],
  ];
  rows.forEach(([mean, make], r) => { for (let x = 0; x < W; x++) { const v = make((x + 0.5) / W, rnd()); put(x, 192 + r, [...v.map((c, i) => Math.max(0, Math.min(255, Math.round((c / mean[i]) * 127.5)))), 255]); } });
  for (let x = 0; x < W; x++) { for (let y = 0; y < 4; y++) { put(x, 200 + y, ((x >> 1) + (y >> 1)) & 1 ? [0, y & 1, 1, 2] : [x & 1, 0, 2, 1]); put(x, 204 + y, [0, (y + 1) & 1, 1, 2]); } const k = 0.88 + 0.24 * rnd(); put(x, 208, [...[0.83, 1.09, 1.21].map((v) => Math.round(v * k * 127.5)), 255]); }
  return out;
}
