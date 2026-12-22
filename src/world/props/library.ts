import * as THREE from 'three';
import type { AssetLoader } from '../../core/types.ts';

/** One kind of prop: levels of detail as piece ranges [opaque0, n, transparent0, n, vehicle0, n] and the distances (m) where the next level starts. */
export interface PropType {
  n: string; lod: number[][]; d: number[]; lo: [number, number, number]; hi: [number, number, number];
  /** 0 no shadow, 1 only in the first cascade, 2 both near cascades. */ near?: number; /** 1 = also in the far cascades. */ proxy?: number;
  lamp?: [number, number, number, string]; seat?: string; seats?: [number, number, number, number][]; /** Vehicles one can ride in: cushions x, y, z and heading. */ eyes?: [number, number, number, number][];
  post?: [number, number]; box?: [number, number, number]; solid?: [number, number, number, number, number, number][];
  /** The same levels without the wheels, for moving vehicles. */ body?: number[][]; /** z of the axles, half track, wheel radius. */ axles?: number[]; slope?: number; car?: number;
}
export interface PropLibrary {
  types: PropType[]; index: Map<string, number>; rects: string[]; mats: string[]; piece: number; pieces: number;
  vert: THREE.DataTexture; /** 256 x 4: material rows 0–2, text rectangles in row 3. */ mat: THREE.DataTexture;
  /** So many pieces can be drawn. The first file holds the coarse levels of everything and what stands where a visit begins. */ have: number;
  /** Fetch the other pieces and unpack them in small steps between the frames. */ rest(): Promise<void>;
  /** Once a frame: hands what `rest` has unpacked to the graphics card, a little at a time. True when more can be drawn than at the last call. */ step(): boolean;
}
interface Head { build: number; piece: number; pieces: number; early: number; corners: number; unique: number; mats: number[]; matNames: string[]; rects: [number, number, number, number][]; rectNames: string[]; types: PropType[] }
const WIDTH = 4096;

function nearest(t: THREE.DataTexture): THREE.DataTexture { t.minFilter = t.magFilter = THREE.NearestFilter; t.generateMipmaps = false; t.unpackAlignment = 1; t.needsUpdate = true; return t; }
export function dataTexture(data: Uint32Array<ArrayBuffer> | Float32Array<ArrayBuffer>, w: number, h: number): THREE.DataTexture {
  if (data instanceof Float32Array) return nearest(new THREE.DataTexture(data, w, h, THREE.RGBAFormat, THREE.FloatType));
  const t = new THREE.DataTexture(data, w, h, THREE.RGBAIntegerFormat, THREE.UnsignedIntType); t.internalFormat = 'RGBA32UI'; return nearest(t);
}

/** Undo tools/props/build_lib.py `planes`: n corners, written to `out` from corner `to` on. `pause` lets the game draw a frame now and then. */
async function corners(b: Uint8Array, at: number, unique: number, n: number, out: Uint32Array, to: number, pause?: () => Promise<void>): Promise<void> {
  const cols: Int32Array[] = []; let p = at;
  for (const w of [2, 2, 2, 1, 1, 2, 2, 2, 2, 1]) {
    const c = new Int32Array(unique), mask = w === 2 ? 65535 : 255; let v = 0;
    for (let i = 0; i < unique; i++) { const z = w === 2 ? b[p + i] | (b[p + unique + i] << 8) : b[p + i]; v = (v + ((z >>> 1) ^ -(z & 1))) & mask; c[i] = v; }
    p += unique * w; cols.push(c); if (pause) await pause();
  }
  const [x, y, z, m, a, u, v, nx, ny, e] = cols; let k = 0;
  for (let i = 0, o = to * 4; i < n; ) {
    for (const end = Math.min(n, i + 40000); i < end; i++, o += 4) {
      const q = b[p + i] | (b[p + n + i] << 8) | (b[p + 2 * n + i] << 16); k += q & 1 ? -((q + 1) >> 1) : q >> 1;
      out[o] = x[k] | (y[k] << 16); out[o + 1] = z[k] | (m[k] << 16) | (a[k] << 24); out[o + 2] = u[k] | (v[k] << 16); out[o + 3] = nx[k] | (ny[k] << 12) | (e[k] << 24);
    }
    if (pause) await pause();
  }
}

/** `all` = with the pieces of the second file; the game fetches those when the visitor already walks. */
export async function loadLibrary(assets: Pick<AssetLoader, 'bytes'>, all = true): Promise<PropLibrary> {
  const buf = await assets.bytes('props/lib.bin.gz'), len = new DataView(buf).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, len))) as Head;
  const rows = Math.ceil((h.pieces * h.piece * 4) / WIDTH), v = new Uint32Array(WIDTH * rows * 4), mat = new Float32Array(256 * 4 * 4); await corners(new Uint8Array(buf), 4 + len, h.unique, h.corners, v, 0);
  h.rects.forEach((r, i) => mat.set(r, (768 + i) * 4)); for (let i = 0; i < h.matNames.length; i++) for (let k = 0; k < 3; k++) mat.set(h.mats.slice(i * 12 + k * 4, i * 12 + k * 4 + 4), (k * 256 + i) * 4);
  for (const t of h.types.slice()) if (t.body) h.types.push({ ...t, n: `${t.n}:body`, lod: t.body, body: undefined });
  const vert = dataTexture(v, WIDTH, rows); let sent = false, row = 0, end = 0, told = h.early, busy: Promise<void> | null = null; vert.onUpdate = () => { sent = true; };
  const more = async () => {
    const b = await assets.bytes('props/lib_late.bin.gz'), d = new DataView(b); if (d.getUint32(8, true) !== h.build) throw new Error('lib_late.bin.gz belongs to another version'); // put in place while this page was loading
    await corners(new Uint8Array(b), 12, d.getUint32(0, true), d.getUint32(4, true), v, h.corners, () => new Promise((r) => setTimeout(r, 4)));
    if (sent) { row = Math.floor(h.corners / WIDTH); end = rows; } else lib.have = h.pieces; // not on the card yet: then all of it goes there with the first picture
  };
  const lib: PropLibrary = {
    types: h.types, index: new Map(h.types.map((t, i) => [t.n, i])), rects: h.rectNames, mats: h.matNames, piece: h.piece, pieces: h.pieces, have: h.early, vert, mat: dataTexture(mat, 256, 4),
    rest: () => (busy ??= h.early < h.pieces ? more().catch((e) => { busy = null; throw e; }) : Promise.resolve()),
    step: () => {
      if (row < end) { for (let i = 0; i < 12 && row < end; i++, row++) vert.addUpdateRange(row * WIDTH * 4, WIDTH * 4); vert.needsUpdate = true; if (row === end) lib.have = h.pieces; }
      const news = lib.have !== told; told = lib.have; return news;
    },
  };
  if (all) await lib.rest(); return lib;
}

/** A texture is two files: every level but the largest, which is all that the start needs, and the largest alone. This puts them together. */
export function stack(top: THREE.Texture, low: THREE.Texture): THREE.Texture {
  const a = top as THREE.CompressedArrayTexture, b = low as THREE.CompressedArrayTexture, levels = [a.mipmaps![0], ...b.mipmaps!] as THREE.CompressedTextureMipmap[], { width, height, depth } = a.image; if (a.format !== b.format || b.image.width * 2 !== width) throw new Error('the two parts of a texture do not fit');
  const t = a.isCompressedArrayTexture ? new THREE.CompressedArrayTexture(levels, width, height, depth, a.format, a.type) : new THREE.CompressedTexture(levels, width, height, a.format, a.type); t.colorSpace = b.colorSpace; t.wrapS = b.wrapS; t.wrapT = b.wrapT; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = b.anisotropy; t.needsUpdate = true;
  t.onUpdate = () => { for (const l of t.mipmaps!) (l as { data: unknown }).data = null; }; return t; // the card has it: no need to keep it twice
}
