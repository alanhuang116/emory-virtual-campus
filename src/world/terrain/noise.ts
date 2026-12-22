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

/** Courses of cracks, one per row: 64 random corners joined by straight lines, with smaller corners on top. 0.5 = no shift. */
export const ZIG: [number, number] = [512, 128];
export function zigTexture(): Uint8Array {
  const [W, H] = ZIG, out = new Uint8Array(W * H), row = new Float32Array(W); let s = 7654321; const rnd = (): number => { s = (Math.imul(s, 1103515245) + 12345) & 0x7fffffff; return s / 0x7fffffff; };
  for (let y = 0; y < H; y++) {
    row.fill(0.5); for (const [c, w] of [[64, 0.64], [192, 0.23], [512, 0.083]] as const) { const g = Array.from({ length: c }, () => (rnd() - 0.5) * w); for (let x = 0; x < W; x++) { const u = x * c / W, i = u | 0; row[x] += g[i] + (g[(i + 1) % c] - g[i]) * (u - i); } }
    for (let x = 0; x < W; x++) out[y * W + x] = Math.max(0, Math.min(255, Math.round(row[x] * 255)));
  }
  return out;
}
