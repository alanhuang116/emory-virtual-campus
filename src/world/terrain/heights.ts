import type { GridInfo } from '../terrainData.ts';

const TOP = 64, EDGES = [1, 4, 10, 24, 60];

/** Steps up or down from the guess, all streams of a grid in one list; `at` receives where each of them begins. */
function unpack(b: Uint8Array, head: Uint32Array, from: number, at: Int32Array): Int16Array {
  let total = 0; for (let i = 0; i < 30; i++) { at[i] = total; total += head[i * 3 + 1] * (8 / head[i * 3]); }
  const q = new Int16Array(total); let i = 0, p = from;
  for (let s = 0; s < 30; s++) {
    const bits = head[s * 3], per = 8 / bits, t = (1 << bits) - 1, end = p + head[s * 3 + 1]; let more = end, far = end + head[s * 3 + 2];
    for (; p < end; p++) {
      let v = b[p]; if (v === 0) { i += per; continue; }
      for (let k = 0; k < per; k++, v >>= bits, i++) {
        let z = v & t; if (z === 0) continue;
        if (z === t) { const x = b[more++]; z += x; if (x === 255) { z += b[far] | (b[far + 1] << 8); far += 2; } }
        q[i] = (z >> 1) ^ -(z & 1);
      }
    }
    p = far;
  }
  return q;
}

/** One row of samples: `i` first index, `n` how many, `dc` apart, guessed from the neighbours at ±d and ±3d. */
function row(out: Uint16Array, q: Int16Array, at: Int32Array, g: number, i: number, n: number, dc: number, d: number, step: number, e: number[]): void {
  const e0 = e[0], e1 = e[1], e2 = e[2], e3 = e[3], e4 = e[4], d3 = 3 * d;
  for (let k = 0; k < n; k++, i += dc) {
    const A = out[i - d3], B = out[i - d], C = out[i + d], D = out[i + d3]; let u = 2 * B - A - C, v = 2 * C - B - D, w = B - C; if (u < 0) u = -u; if (v < 0) v = -v; if (w < 0) w = -w;
    const a = (w >> 1) + (u >> 1) + (v >> 1), s = g + (a < e2 ? (a < e1 ? (a < e0 ? 0 : 1) : 2) : a < e3 ? 3 : a < e4 ? 4 : 5); out[i] = ((9 * (B + C) - A - D + 8) >> 4) + q[at[s]++] * step;
  }
}

/** The same at the edges of the grid, where only two of the neighbours or one exist. */
function edge(out: Uint16Array, q: Int16Array, at: Int32Array, g: number, i: number, n: number, dc: number, d: number, step: number, e: number[], one: boolean): void {
  for (let k = 0; k < n; k++, i += dc) { const B = out[i - d], C = one ? B : out[i + d], a = Math.abs(B - C) >> 1; let s = g; for (const v of e) if (a >= v) s++; out[i] = (one ? B : (B + C + 1) >> 1) + q[at[s]++] * step; }
}

/** One grid of tools/ground/heights_small.py: every level lies half way between the samples of the coarser one. */
function* pyramid(b: Uint8Array, cols: number, rows: number, step: number): Generator<void, Uint16Array> {
  const out = new Uint16Array(cols * rows), head = new Uint32Array(b.slice(0, 360).buffer), at = new Int32Array(30), e = EDGES.map((v) => Math.floor((v * step) / 8)); let p = 360;
  for (let r = 0; r < rows; r += TOP) for (let c = 0; c < cols; c += TOP, p += 2) out[r * cols + c] = b[p] | (b[p + 1] << 8);
  const q = unpack(b, head, p, at); yield;
  for (let s = TOP >> 1, work = 0; s; s >>= 1) {
    const g = (s > 2 ? 0 : s === 2 ? 1 : 3) * 6, m = Math.ceil((cols - s) / (2 * s)); let full = 0; for (let c = 3 * s; c + 3 * s < cols; c += 2 * s) full++;
    for (let r = 0; r < rows; r += 2 * s) {  // along the rows: the first, the ones with four neighbours, the last
      const i = r * cols + s; let k = Math.min(1, m); if (m) edge(out, q, at, g, i, 1, 2 * s, s, step, e, 2 * s >= cols); row(out, q, at, g, i + 2 * s, full, 2 * s, s, step, e); k += full;
      for (; k < m; k++) edge(out, q, at, g, i + 2 * s * k, 1, 2 * s, s, step, e, s * (2 * k + 2) >= cols); if ((work += m) > 60000) { work = 0; yield; }
    }
    const h = s > 2 ? g : g + 6, n = Math.ceil(cols / s);
    for (let r = s; r < rows; r += 2 * s) {
      if (r >= 3 * s && r + 3 * s < rows) row(out, q, at, h, r * cols, n, s, s * cols, step, e); else edge(out, q, at, h, r * cols, n, s, s * cols, step, e, r + s >= rows); if ((work += n) > 60000) { work = 0; yield; }
    }
  }
  return out;
}

/** The two height grids from one small file (world.json terrain.small); `pace` lets the page breathe between portions. */
export async function smallHeights(raw: ArrayBuffer, core: GridInfo, outer: GridInfo, steps: number[], pace: () => Promise<unknown> | void): Promise<[Uint16Array, Uint16Array]> {
  const b = new Uint8Array(raw), n = b[0] | (b[1] << 8) | (b[2] << 16) | (b[3] << 24), out: Uint16Array[] = [];
  for (const [part, info, step] of [[b.subarray(4, 4 + n), core, steps[0]], [b.subarray(4 + n), outer, steps[1]]] as const) {
    const run = pyramid(part, info.cols, info.rows, step); let s = run.next(); while (!s.done) { await pace(); s = run.next(); }
    out.push(s.value);
  }
  return out as [Uint16Array, Uint16Array];
}
