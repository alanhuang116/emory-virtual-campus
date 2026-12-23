import type { AssetLoader } from '../../core/types.ts';

/** Trees as tools/vegetation/woods.py packed them (layout there): the campus first, then the ring round it; cell by cell, and in every cell in the order in which they are left out in the distance. */
export interface Woods { n: number; /** so many of them, the first ones, stand on the campus */ core: number; /** in both files together */ all: number; x: Float32Array; z: Float32Array; h: Float32Array; r: Float32Array; model: Uint8Array; crowd: Uint8Array; base: Uint8Array; /** trees on decks: so many metres above the ground */ lift: Map<number, number>; /** where the trees of every block of 160 m begin, and the end */ blocks: number[] }
/** The trees of the campus and as many of the ring as one sees from afar; the others of the ring. */
export const WOODS = 'vegetation/woods.bin.gz', RING = 'vegetation/woods_ring.bin.gz';

export function readWoods(b: ArrayBuffer): Woods {
  const [all, n, core, nc, up] = new Uint32Array(b, 0, 5), key = new Uint16Array(b, 20, nc), who = new Uint16Array(b, 20 + 2 * nc, up); let at = 20 + 2 * (nc + up); const part = (k: number): Uint8Array => { const a = new Uint8Array(b, at, k); at += k; return a; };
  const count = part(nc), [u, v, H, R, model, crowd, base] = Array.from({ length: 7 }, () => part(n)), hi = part(core), lifts = part(up), x = new Float32Array(n), z = new Float32Array(n), h = new Float32Array(n), r = new Float32Array(n), blocks: number[] = []; let last = -1;
  for (let c = 0, i = 0; c < nc; c++) {
    const cx = (key[c] >> 7) - 64, cz = (key[c] & 127) - 64, x0 = cx * 40, z0 = cz * 40, k = ((cx >> 2) + 16) * 64 + (cz >> 2) + 16 + (i < core ? 0 : 4096); if (k !== last) { blocks.push(i); last = k; }
    for (const e = i + count[c]; i < e; i++) { if (i < core) { x[i] = x0 + (u[i] | ((hi[i] & 3) << 8)) / 20; z[i] = z0 + (v[i] | ((hi[i] >> 2) << 8)) / 20; } else { x[i] = x0 + u[i] / 4; z[i] = z0 + v[i] / 4; } h[i] = H[i] / 4; r[i] = R[i] * 0.07; }
  }
  blocks.push(n); return { n, core, all, x, z, h, r, model, crowd, base, lift: new Map(Array.from(who, (i, k) => [i, lifts[k] / 20])), blocks };
}

/** All trees for modules that need no more than their places: world metres, height, radius of the crown, how far up it begins (0 … 255 of the height), 255 for an evergreen one; those of the campus come first. They stand on the ground, a few on decks higher by `lift`. */
export interface Forest { n: number; core: number; x: Float32Array; z: Float32Array; h: Float32Array; r: Float32Array; model: Uint8Array; base: Uint8Array; green: Uint8Array; lift: Map<number, number> }
type Weak<T> = { deref(): T | undefined }; const weak = <T extends object>(o: T): Weak<T> => (typeof WeakRef === 'function' ? new WeakRef(o) : { deref: () => o });
let kept: Promise<Weak<Forest>> | null = null, begin: () => void; const EVERGREEN = /pine|magnolia|holly|cedar/, begun = new Promise<void>((ok) => { begin = ok; });
/** The first picture of the campus is out: the line is free for the trees round it. */
export const walking = (): void => begin();
async function gather(assets: AssetLoader): Promise<Forest> {
  const [js, ...W] = await Promise.all([assets.json<{ species: { name: string }[]; models: { sp: number }[] }>('vegetation/models.json'), assets.bytes(WOODS).then(readWoods), assets.bytes(RING).then(readWoods)]), n = W[0].n + W[1].n, two = <T extends Float32Array | Uint8Array>(k: 'x' | 'z' | 'h' | 'r' | 'model' | 'base', o: T): T => { o.set(W[0][k]); o.set(W[1][k], W[0].n); return o; };
  const model = two('model', new Uint8Array(n)), leaf = js.models.map((m) => (EVERGREEN.test(js.species[m.sp].name) ? 255 : 0)); return { n, core: W[0].core, x: two('x', new Float32Array(n)), z: two('z', new Float32Array(n)), h: two('h', new Float32Array(n)), r: two('r', new Float32Array(n)), model, base: two('base', new Uint8Array(n)), green: model.map((m) => leaf[m]), lift: W[0].lift };
}
/** Shared by everybody who asks, and let go of when nobody holds it any longer. It waits until the visitor sees the campus (or half a minute, where there is none to see); `now` does not. */
export async function forest(assets: AssetLoader, now = false): Promise<Forest> {
  if (!now) await Promise.race([begun, new Promise((ok) => setTimeout(ok, 3e4))]); const had = (await kept?.catch(() => null))?.deref(); if (had) return had; const job = gather(assets); kept = job.then(weak); kept.catch(() => { kept = null; }); return job;
}
