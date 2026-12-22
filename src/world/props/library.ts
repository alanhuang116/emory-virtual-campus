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
}
interface Head { piece: number; pieces: number; corners: number; unique: number; mats: number[]; matNames: string[]; rects: [number, number, number, number][]; rectNames: string[]; types: PropType[] }
const WIDTH = 4096;

function nearest(t: THREE.DataTexture): THREE.DataTexture { t.minFilter = t.magFilter = THREE.NearestFilter; t.generateMipmaps = false; t.unpackAlignment = 1; t.needsUpdate = true; return t; }
export function dataTexture(data: Uint32Array<ArrayBuffer> | Float32Array<ArrayBuffer>, w: number, h: number): THREE.DataTexture {
  if (data instanceof Float32Array) return nearest(new THREE.DataTexture(data, w, h, THREE.RGBAFormat, THREE.FloatType));
  const t = new THREE.DataTexture(data, w, h, THREE.RGBAIntegerFormat, THREE.UnsignedIntType); t.internalFormat = 'RGBA32UI'; return nearest(t);
}

/** Undo tools/props/build_lib.py `planes`. */
function corners(b: Uint8Array, at: number, unique: number, n: number): Uint32Array<ArrayBuffer> {
  const cols: Int32Array[] = []; let p = at;
  for (const w of [2, 2, 2, 1, 1, 2, 2, 2, 2, 1]) {
    const c = new Int32Array(unique), mask = w === 2 ? 65535 : 255; let v = 0;
    for (let i = 0; i < unique; i++) { const z = w === 2 ? b[p + i] | (b[p + unique + i] << 8) : b[p + i]; v = (v + ((z >>> 1) ^ -(z & 1))) & mask; c[i] = v; }
    p += unique * w; cols.push(c);
  }
  const out = new Uint32Array(WIDTH * Math.ceil(n / WIDTH) * 4), [x, y, z, m, a, u, v, nx, ny, e] = cols; let k = 0;
  for (let i = 0, o = 0; i < n; i++, o += 4) {
    const q = b[p + i] | (b[p + n + i] << 8) | (b[p + 2 * n + i] << 16); k += q & 1 ? -((q + 1) >> 1) : q >> 1;
    out[o] = x[k] | (y[k] << 16); out[o + 1] = z[k] | (m[k] << 16) | (a[k] << 24); out[o + 2] = u[k] | (v[k] << 16); out[o + 3] = nx[k] | (ny[k] << 12) | (e[k] << 24);
  }
  return out;
}

export async function loadLibrary(assets: Pick<AssetLoader, 'bytes'>, path = 'props/lib.bin.gz'): Promise<PropLibrary> {
  const buf = await assets.bytes(path), len = new DataView(buf).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, len))) as Head;
  const v = corners(new Uint8Array(buf), 4 + len, h.unique, h.corners), mat = new Float32Array(256 * 4 * 4); h.rects.forEach((r, i) => mat.set(r, (768 + i) * 4)); for (let i = 0; i < h.matNames.length; i++) for (let k = 0; k < 3; k++) mat.set(h.mats.slice(i * 12 + k * 4, i * 12 + k * 4 + 4), (k * 256 + i) * 4);
  for (const t of h.types.slice()) if (t.body) h.types.push({ ...t, n: `${t.n}:body`, lod: t.body, body: undefined });
  return {
    types: h.types, index: new Map(h.types.map((t, i) => [t.n, i])), rects: h.rectNames, mats: h.matNames, piece: h.piece, pieces: h.pieces,
    vert: dataTexture(v, WIDTH, v.length / 4 / WIDTH), mat: dataTexture(mat, 256, 4),
  };
}
