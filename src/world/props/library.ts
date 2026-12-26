import * as THREE from 'three';
import { drop, slim } from '../../core/slim.ts';
import type { AssetLoader } from '../../core/types.ts';

/** One kind of prop: levels of detail as piece ranges [opaque0, n, transparent0, n, vehicle0, n] and the distances (m) where the next level starts. */
export interface PropType {
  n: string; lod: number[][]; d: number[]; lo: [number, number, number]; hi: [number, number, number];
  /** 0 no shadow, 1 only in the first cascade, 2 both near cascades. */ near?: number; /** 1 = also in the far cascades. */ proxy?: number;
  lamp?: [number, number, number, string]; seat?: string; seats?: [number, number, number, number][]; /** Vehicles one can ride in: cushions x, y, z and heading. */ eyes?: [number, number, number, number][];
  post?: [number, number]; box?: [number, number, number]; solid?: [number, number, number, number, number, number][]; /** Half width and half length of the grass that lies flat under it. */ press?: [number, number];
  /** The same levels without the wheels, for moving vehicles. */ body?: number[][]; /** z of the axles, half track, wheel radius. */ axles?: number[]; slope?: number; car?: number;
}
export interface PropLibrary {
  types: PropType[]; index: Map<string, number>; rects: string[]; mats: string[]; piece: number; pieces: number;
  /** Corners of the pieces that can be drawn; another, larger texture when `rest` is through. Nothing of it stays in memory. */ vert: THREE.DataTexture; /** 256 x 4: material rows 0–2, text rectangles in row 3. */ mat: THREE.DataTexture;
  /** So many pieces can be drawn. The first file holds the coarse levels of everything and what stands where a visit begins. */ have: number;
  /** Fetch finer models and unpack them in small steps between the frames. 1: the second finest and all small ones, for every device; 2: the closest ones as well. */ rest(stage: 1 | 2): Promise<void>;
  /** Once a frame, before the first pass: hands what `rest` has unpacked to the graphics card, a little at a time. True when more can be drawn than at the last call. */ step(r: THREE.WebGLRenderer): boolean;
}
interface Head { build: number; piece: number; pieces: number; /** Pieces that can be drawn after each of the files. */ ends: [number, number, number]; corners: number; unique: number; mats: number[]; matNames: string[]; rects: [number, number, number, number][]; rectNames: string[]; types: PropType[] }
const WIDTH = 4096;

function nearest(t: THREE.DataTexture): THREE.DataTexture { t.minFilter = t.magFilter = THREE.NearestFilter; t.generateMipmaps = false; t.unpackAlignment = 1; t.needsUpdate = true; return t; }
export function dataTexture(data: Uint32Array<ArrayBuffer> | Float32Array<ArrayBuffer>, w: number, h: number): THREE.DataTexture {
  if (data instanceof Float32Array) return nearest(new THREE.DataTexture(data, w, h, THREE.RGBAFormat, THREE.FloatType));
  const t = new THREE.DataTexture(data, w, h, THREE.RGBAIntegerFormat, THREE.UnsignedIntType); t.internalFormat = 'RGBA32UI'; return nearest(t);
}

/** Work in slices of a few milliseconds, so that a slow telephone goes on drawing meanwhile. */
type Pause = () => Promise<void> | null;
function slices(ms: number): Pause { let t = performance.now(); return () => (performance.now() - t < ms ? null : new Promise((ok) => setTimeout(() => { t = performance.now(); ok(); }, 4))); }

/** Undo tools/props/build_lib.py `planes`: n corners, written to `out` from corner `to` on. */
async function corners(b: Uint8Array, at: number, unique: number, n: number, out: Uint32Array, to: number, pause: Pause): Promise<void> {
  const cols: Int32Array[] = []; let p = at;
  for (const w of [2, 2, 2, 1, 1, 2, 2, 2, 2, 1]) {
    const c = new Int32Array(unique), mask = w === 2 ? 65535 : 255; let v = 0;
    for (let i = 0; i < unique; ) { for (const end = Math.min(unique, i + 16384); i < end; i++) { const z = w === 2 ? b[p + i] | (b[p + unique + i] << 8) : b[p + i]; v = (v + ((z >>> 1) ^ -(z & 1))) & mask; c[i] = v; } const q = pause(); if (q) await q; }
    p += unique * w; cols.push(c);
  }
  const [x, y, z, m, a, u, v, nx, ny, e] = cols; let k = 0;
  for (let i = 0, o = to * 4; i < n; ) {
    for (const end = Math.min(n, i + 8192); i < end; i++, o += 4) {
      const q = b[p + i] | (b[p + n + i] << 8) | (b[p + 2 * n + i] << 16); k += q & 1 ? -((q + 1) >> 1) : q >> 1;
      out[o] = x[k] | (y[k] << 16); out[o + 1] = z[k] | (m[k] << 16) | (a[k] << 24); out[o + 2] = u[k] | (v[k] << 16); out[o + 3] = nx[k] | (ny[k] << 12) | (e[k] << 24);
    }
    const q = pause(); if (q) await q;
  }
}

const FILES = ['props/lib.bin.gz', 'props/lib_mid.bin.gz', 'props/lib_fine.bin.gz'];
/** `stage`: 0 the first file alone, as the game does; the rest it fetches when the visitor already walks. */
export async function loadLibrary(assets: Pick<AssetLoader, 'bytes'>, stage: 0 | 1 | 2 = 2): Promise<PropLibrary> {
  const read = async (): Promise<[Head, ArrayBuffer, number]> => { const b = await assets.bytes(FILES[0]), n = new DataView(b).getUint32(0, true); return [JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))) as Head, b, 4 + n]; };
  const [h, buf, at] = await read(), rows = (pieces: number) => Math.ceil((pieces * h.piece * 4) / WIDTH), room = (pieces: number) => new Uint32Array(WIDTH * rows(pieces) * 4), mat = new Float32Array(256 * 4 * 4); let early: Uint32Array<ArrayBuffer> | null = room(h.ends[0]); await corners(new Uint8Array(buf), at, h.unique, h.corners, early, 0, slices(6));
  h.rects.forEach((r, i) => mat.set(r, (768 + i) * 4)); for (let i = 0; i < h.matNames.length; i++) for (let k = 0; k < 3; k++) mat.set(h.mats.slice(i * 12 + k * 4, i * 12 + k * 4 + 4), (k * 256 + i) * 4);
  for (const t of h.types.slice()) if (t.body) h.types.push({ ...t, n: `${t.n}:body`, lod: t.body, body: undefined });
  const coming: { t: THREE.DataTexture | null; have: number } = { t: null, have: 0 }; let row = 0, told = h.ends[0];
  const more = async (to: 1 | 2) => {
    const pause = slices(3), full = room(h.ends[to]), check = (build: number) => { if (build !== h.build) throw new Error('the model files belong to different versions'); }; // one was put in place while this page was loading
    if (early) full.set(early); else { const [g, q, k] = await read(); check(g.build); await corners(new Uint8Array(q), k, g.unique, g.corners, full, 0, pause); }
    for (let i = 1; i <= to; i++) { const b = await assets.bytes(FILES[i]), d = new DataView(b); check(d.getUint32(8, true)); await corners(new Uint8Array(b), 12, d.getUint32(0, true), d.getUint32(4, true), full, h.ends[i - 1] * h.piece * 4, pause); }
    early = null; row = 0; coming.have = h.ends[to]; coming.t = dataTexture(full, WIDTH, rows(h.ends[to]));
  };
  const lib: PropLibrary = {
    types: h.types, index: new Map(h.types.map((t, i) => [t.n, i])), rects: h.rectNames, mats: h.matNames, piece: h.piece, pieces: h.pieces, have: h.ends[0], vert: dataTexture(early, WIDTH, rows(h.ends[0])), mat: dataTexture(mat, 256, 4),
    rest: async (to) => { if (h.ends[to] > Math.max(lib.have, coming.have)) await more(to); },
    step: (r) => {
      if (coming.t) { // the new texture is made empty and filled over some frames; until then the old one serves
        const t = coming.t, end = t.image.height; if (!row) { t.source.dataReady = false; t.needsUpdate = true; r.initTexture(t); t.source.dataReady = true; }
        for (let i = 0; i < 12 && row < end; i++, row++) t.addUpdateRange(row * WIDTH * 4, WIDTH * 4); t.needsUpdate = true; r.initTexture(t);
        if (row === end) { coming.t = null; drop(t); lib.vert.dispose(); lib.vert = t; lib.have = coming.have; }
      }
      const news = lib.have !== told; told = lib.have; return news;
    },
  };
  if (stage) { await lib.rest(stage); lib.vert = coming.t!; coming.t = null; lib.have = told = coming.have; } return lib;
}

/** A texture is two files: every level but the largest, which is all that the start needs, and the largest alone. This puts them together. */
export function stack(top: THREE.Texture, low: THREE.Texture): THREE.Texture {
  const a = top as THREE.CompressedArrayTexture, b = low as THREE.CompressedArrayTexture, levels = [a.mipmaps![0], ...b.mipmaps!] as THREE.CompressedTextureMipmap[], { width, height, depth } = a.image; if (a.format !== b.format || b.image.width * 2 !== width) throw new Error('the two parts of a texture do not fit');
  const t = a.isCompressedArrayTexture ? new THREE.CompressedArrayTexture(levels, width, height, depth, a.format, a.type) : new THREE.CompressedTexture(levels, width, height, a.format, a.type); t.colorSpace = b.colorSpace; t.wrapS = b.wrapS; t.wrapT = b.wrapT; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = b.anisotropy; t.needsUpdate = true; return slim(t);
}
