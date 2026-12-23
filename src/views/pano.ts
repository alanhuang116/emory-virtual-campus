/**
 * One place of "the campus in pictures": what one sees there in all directions, and how far away everything is. tools/views/render.mjs writes the files.
 * A file holds nine numbers (a sign, the bytes of the distances, of a small preview, of the six pictures) and then exactly these, the most needed picture first, so that it is used while it arrives.
 * Nothing in this folder may import three.js: these pictures are there for the time before it has loaded, and for browsers that cannot run it.
 */
export interface Place { x: number; y: number; z: number; /** Degrees, 0 north, 90 east: where the front picture looks. */ yaw: number }
/** Distances per side of a picture. A picture shows a little more than its quarter of the round, so that filtering finds pixels on both sides of an edge. */
export const GRID = 64, EDGE = 1 + 1 / 256;
/** Front, right, back, left, up, down; and the order in which they arrive. */
export const ORDER = [0, 1, 3, 4, 5, 2];
const SIGN = 0x32575645;
/** Metres for one byte of the distances: 256 steps from half a metre to two kilometres. */
export const metres = (b: number): number => 0.5 * 2 ** ((b * 12) / 255);

/** The distances as they are stored: how far each is from what its neighbours suggest, in as many bits as the last ones took. `squeeze` in tools/views/pack.mjs writes them, step for step the same. */
export function loosen(b: Uint8Array): Uint8Array {
  const G = GRID, o = new Uint8Array(6 * G * G), mean = [96, 96, 96, 96]; let n = 0; const bits = (k: number): number => { let v = 0; for (; k; k--, n++) v = v * 2 + ((b[n >> 3] >> (7 - (n & 7))) & 1); return v; };
  for (let i = 0; i < o.length; i++) {
    const x = i % G, y = ((i / G) | 0) % G, a = x ? o[i - 1] : y ? o[i - G] : 128, u = y ? o[i - G] : a, c = x && y ? o[i - G - 1] : u, p = c >= Math.max(a, u) ? Math.min(a, u) : c <= Math.min(a, u) ? Math.max(a, u) : a + u - c, q = Math.min(3, (Math.abs(a - c) + Math.abs(u - c)) >> 3), k = Math.min(7, 31 - Math.clz32(Math.max(1, (mean[q] * 11) >> 8)));
    let h = 0; while (h < 12 && bits(1)) h++; const z = h < 12 ? h * 2 ** k + bits(k) : bits(8); o[i] = p + (z & 1 ? -(z + 1) / 2 : z / 2); mean[q] += ((z << 4) - mean[q]) >> 3;
  }
  return o;
}

export interface Arrival { far(b: Uint8Array): void; /** Six small pictures in one: three over three. */ sheet(b: Blob): void; face(n: number, b: Blob): void }
/** `head`: so many bytes from the beginning are enough, the distances and the small preview. Breaking off a whole file instead would cost a slow line several times as much, because the rest is on its way already. */
export async function fetchPano(url: string, type: string, on: Arrival, stop?: AbortSignal, head = 0): Promise<void> {
  const ask = (): Promise<Response> => fetch(url, { signal: stop, priority: 'high', ...(head ? { headers: { Range: `bytes=0-${head - 1}` } } : {}) } as RequestInit), r = await ask().catch((e: unknown) => { if (stop?.aborted) throw e; return ask(); }); /* Chrome 98 now and then stumbles over the beginning of a file that was broken off, and gets it the second time */ if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
  let all = new Uint8Array(1 << 18), n = 0, part = 0, ends: number[] | null = null;
  const take = (b: Uint8Array): void => {
    if (n + b.length > all.length) { const m = new Uint8Array(Math.max(n + b.length, all.length * 2)); m.set(all.subarray(0, n)); all = m; } all.set(b, n); n += b.length;
    if (!ends && n >= 36) { const h = new DataView(all.buffer, 0, 36); if (h.getUint32(0, true) !== SIGN) throw new Error(`${url} is no picture of the campus`); let e = 36; ends = [36]; for (let i = 1; i < 9; i++) ends.push((e += h.getUint32(i * 4, true))); }
    while (ends && part < 8 && n >= ends[part + 1]) { const p = all.slice(ends[part], ends[part + 1]); if (p.length) if (part > 1) on.face(ORDER[part - 2], new Blob([p], { type })); else if (part) on.sheet(new Blob([p], { type: 'image/webp' })); else on.far(loosen(p)); part++; }
  };
  if (r.body) { const read = r.body.getReader(); for (;;) { const { done, value } = await read.read(); if (done) break; take(value); } } else take(new Uint8Array(await r.arrayBuffer()));
  if (part < (head ? 2 : 8)) throw new Error(`${url} is not complete`);
}
