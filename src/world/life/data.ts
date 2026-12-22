import * as THREE from 'three';
import type { AssetLoader } from '../../core/types.ts';
import type { Pause } from './num.ts';

/** Materials inside the atlas; the numbers are written by tools/life/pack.py. */
export const MAT = { FUR: 0, CARD: 1, EYE: 2, HARD: 3, TAIL: 4, FEATHER: 5, WING: 6, NUT: 7, GLOSS: 8, LOCK: 9 } as const;

export interface ModelMeta { /** first cluster, clusters, triangles */ lods: [number, number, number][]; bones: string[]; parents: number[]; joints: [number, number, number][]; [k: string]: unknown }
interface Meta { vertices: number; triangles: number; cluster: number; range: number; atlas: [number, number]; models: Record<string, ModelMeta>; /** tile (px), its width in metres, place of the wing root */ insects: Record<string, [number, number, number, number, number, number]> }

/** Everything the animals share: geometry in integer textures (read with gl_VertexID, so that all animals are one draw) and one atlas. */
export interface LifeData { meta: Meta; vert: THREE.DataTexture; tri: THREE.DataTexture; atlas: THREE.Texture; normal: THREE.Texture }

/** Triangles per instance and half the size of the box that the coordinates fill (pack.py): the shaders are built before the data are there. */
export const CLUSTER = 64, RANGE = 0.75;
const TEX_W = 256;
function integerTexture(data: Uint32Array<ArrayBuffer> | Uint16Array<ArrayBuffer>, format: 'RGBA32UI' | 'RGBA16UI'): THREE.DataTexture {
  const t = new THREE.DataTexture(data, TEX_W, data.length / 4 / TEX_W, THREE.RGBAIntegerFormat, format === 'RGBA32UI' ? THREE.UnsignedIntType : THREE.UnsignedShortType);
  t.internalFormat = format; t.minFilter = t.magFilter = THREE.NearestFilter; t.generateMipmaps = false; t.unpackAlignment = 4; t.needsUpdate = true; return t;
}

/** Undo the column / difference / byte-plane layout of pack.py. */
function columns(b: Uint8Array, at: { o: number }, n: number, k: number, wide: boolean, diff: boolean): Uint16Array {
  const out = new Uint16Array(n * k); let o = at.o;
  if (wide) for (let c = 0, lo = o, hi = o + n * k; c < k; c++) { let v = 0; for (let i = 0; i < n; i++, lo++, hi++) { const d = b[lo] | (b[hi] << 8); v = diff ? (v + d) & 0xffff : d; out[i * k + c] = v; } }
  else for (let c = 0; c < k; c++) for (let i = 0; i < n; i++) out[i * k + c] = b[o++];
  at.o += n * k * (wide ? 2 : 1); return out;
}

/** Stand-ins that let the programs be built and used once behind the start page. */
export function blanks(): Omit<LifeData, 'meta'> { const dot = (): THREE.DataTexture => { const t = new THREE.DataTexture(new Uint8Array(4), 1, 1); t.needsUpdate = true; return t; }; return { vert: integerTexture(new Uint32Array(TEX_W * 4), 'RGBA32UI'), tri: integerTexture(new Uint16Array(TEX_W * 4), 'RGBA16UI'), atlas: dot(), normal: dot() }; }

export async function loadLife(assets: AssetLoader, half: boolean, pause?: Pause): Promise<LifeData> {
  const [meta, buf, atlas, normal] = await Promise.all([assets.json<Meta>('life/life.json'), assets.bytes('life/life.bin.gz'), assets.texture('life/atlas.ktx2', { srgb: true }), assets.texture('life/atlas_n.ktx2')]); if (meta.cluster !== CLUSTER || meta.range !== RANGE) throw new Error('life.json does not fit data.ts'); await pause?.(true);
  const b = new Uint8Array(buf), at = { o: 0 }, n = meta.vertices;
  const pos = columns(b, at, n, 3, true, true), nor = columns(b, at, n, 2, false, false), uv = columns(b, at, n, 2, true, true), col = columns(b, at, n, 4, false, false), bi = columns(b, at, n, 4, false, false), bw = columns(b, at, n, 4, false, false), mat = columns(b, at, n, 1, false, false), tri = columns(b, at, meta.triangles, 3, true, true);
  await pause?.(); const V = new Uint32Array(Math.ceil((n * 2) / TEX_W) * TEX_W * 4), T = new Uint16Array(Math.ceil(meta.triangles / TEX_W) * TEX_W * 4);
  for (let i = 0; i < n; i++) {
    const o = i * 8, a = i * 4; V[o] = pos[i * 3] | (pos[i * 3 + 1] << 16); V[o + 1] = pos[i * 3 + 2] | (uv[i * 2] << 16); V[o + 2] = uv[i * 2 + 1] | (nor[i * 2] << 16) | (nor[i * 2 + 1] << 24);
    V[o + 3] = col[a] | (col[a + 1] << 8) | (col[a + 2] << 16) | (col[a + 3] << 24); V[o + 4] = bi[a] | (bi[a + 1] << 8) | (bi[a + 2] << 16) | (bi[a + 3] << 24); V[o + 5] = bw[a] | (bw[a + 1] << 8) | (bw[a + 2] << 16) | (bw[a + 3] << 24); V[o + 6] = mat[i];
  }
  for (let i = 0; i < meta.triangles; i++) { T[i * 4] = tri[i * 3]; T[i * 4 + 1] = tri[i * 3 + 1]; T[i * 4 + 2] = tri[i * 3 + 2]; }
  for (const t of [atlas, normal]) { t.anisotropy = 4; if (half && (t as THREE.CompressedTexture).isCompressedTexture && (t.mipmaps?.length ?? 0) > 1) { t.mipmaps!.shift(); const m = t.mipmaps![0] as { width: number; height: number }; t.image = { width: m.width, height: m.height } as never; } t.needsUpdate = true; }
  return { meta, vert: integerTexture(V, 'RGBA32UI'), tri: integerTexture(T, 'RGBA16UI'), atlas, normal };
}
