import * as THREE from 'three';
import type { AssetLoader } from '../../core/types.ts';
import { pace } from '../../core/pace.ts';
import { drop, slim } from '../../core/slim.ts';
import { FarPictures } from './far.ts';
import { GEO_W } from './shaders.ts';
import { c16, c8, oct, unoct, unpackShapes } from './shapes.ts';

export interface Model {
  id: string; sp: number; kind: 'tree' | 'shrub' | 'cover'; H: number; R: number; /** crown radius as it looks from above */ rc: number; rb: number; hb: number; base: number; /** height of the crown base and of the lowest leaf, relative to H */ b8: number; low: number; dbh: number; E: number; Y: number;
  card0: number; cards: number; /** x, y, z, radius per group of 16 cards, model space */ groups: number[]; wood0: number; tubes: number; ribbons: number; /** thickest segment of each wood group */ rad: number[];
  /** Filled in here: first record of the `nt` twig groups that replace each bough group near the player, and of the twig wood. */
  twig0: number; stick0: number; index: number; nt: number;
  /** Shrubs only: fewer and larger cards for the distance and for the shadows, first record and x, y, z, radius per group. */
  few0: number; few: number[];
  /** Trees only: records of the trunk near the ground, which have a closer model. */ feet: number[];
}
interface File { group: number; layers: number; tiles: (string | number)[][]; bark: (string | number)[][]; species: { name: string; bark: number }[]; models: Omit<Model, 'twig0' | 'stick0' | 'index' | 'nt' | 'few0' | 'few' | 'feet'>[] }
export interface Tile { name: string; layer: number; u: number; v: number; s: number; size: number; cover: number; lum: number; rgb: [number, number, number]; /** thinner than a texel, drawn as a veil */ fine: number }
type Picture = 'tLeaf' | 'tBark' | 'tLeafN' | 'tBarkN';
/** Uniform, name of the files, sRGB, repeated, needed at every quality. `<name>_half.ktx2` has every level but the largest and is there from the start, `<name>_top.ktx2` has the largest alone (tools/vegetation/encode.py). For leaves there is one more above that, `<name>_fine.ktx2`: a texel is a millimetre. */
const PICTURES: [Picture, string, boolean, boolean, boolean][] = [['tLeaf', 'leaf', true, false, true], ['tBark', 'bark', true, true, true], ['tLeafN', 'leafn', false, false, true], ['tBarkN', 'barkn', false, true, false]];
export interface Kit { models: Model[]; tiles: Tile[]; species: { name: string; bark: number }[]; bark: { name: string; width: number; rgb: [number, number, number]; /** depth of the furrows in metres */ relief: number }[]; geo: THREE.DataTexture; model: THREE.DataTexture; tile: THREE.DataTexture; /** leaves and bark, uniforms that every material shares */ pictures: Record<Picture, { value: THREE.Texture }>; /** distant plants */ far: FarPictures; tileIndex(name: string): number; modelIndex(id: string): number }

/** Twigs that take the place of one bough when the player is near: position along the bough, angle from it, angle around it. The end twig first, then side twigs left and right, every third one upward. */
const twigAt = (q: number, n: number): [number, number, number] => { if (!q) return [0.40, 0.08, 0.3]; const u = (q - 0.5) / (n - 1); return [0.06 + 0.40 * u, 1.0 - 0.42 * u, q % 3 === 0 ? 1.5 : q % 2 ? 0.3 : 3.45]; };

type V3 = [number, number, number];
const dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const norm = (v: V3): V3 => { const l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l]; }, add = (a: V3, b: V3, s: number): V3 => [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s];

export const dataTexture = (data: Float32Array | Uint32Array, w: number, h: number): THREE.DataTexture => {
  const int = data instanceof Uint32Array, t = new THREE.DataTexture(data as Float32Array<ArrayBuffer>, w, h, int ? THREE.RGBAIntegerFormat : THREE.RGBAFormat, int ? THREE.UnsignedIntType : THREE.FloatType);
  if (int) t.internalFormat = 'RGBA32UI'; t.minFilter = t.magFilter = THREE.NearestFilter; t.generateMipmaps = false; t.needsUpdate = true; return t;
};

/**
 * Everything that follows from the shapes: twigs that take the place of a bough near the player with the wood that carries them, larger cards of the shrubs for the distance, marks on the feet of the trunks. 60,000 records; the work rests after every model.
 */
function* grow(raw: Uint32Array, models: Model[], twig: (m: Model) => { size: number; share: number }): Generator<void, Uint32Array> {
  const G = 16; let n = raw.length / 8; for (const m of models) if (m.kind === 'tree') { const g = Math.ceil(m.cards / G); let area = 0; for (let i = 0; i < g * G; i++) area += (((raw[(m.card0 + i) * 8 + 1] >>> 16) & 255) / 255 * 4) ** 2; m.nt = Math.min(8, Math.max(3, Math.round((area / m.cards) * twig(m).share))); m.twig0 = n; n += g * G * m.nt; m.stick0 = n; n += g * G; } else { m.few0 = n; n += Math.ceil(m.cards / FEW / G) * G; }
  const rows = Math.ceil((n * 2) / GEO_W), out = new Uint32Array(rows * GEO_W * 4), D: V3 = [0, 0, 0], N: V3 = [0, 0, 0], B: V3 = [0, 0, 0]; out.set(raw); let seed = 1; const luck = (): number => { seed ^= seed << 13; seed ^= seed >>> 17; seed ^= seed << 5; return (seed >>> 0) / 4294967296; };
  for (const m of models) {
    yield; if (m.kind !== 'tree') { thin(raw, out, m); continue; } for (let i = m.wood0, z = i + (m.tubes + m.ribbons) * G; i < z; i++) if (raw[i * 8 + 3] && (raw[i * 8 + 6] >>> 24) & 1 && ((raw[i * 8] >>> 16) / 65535) * m.Y - 1 < 1.6) { m.feet.push(i); out[i * 8 + 6] = (out[i * 8 + 6] | (4 << 24)) >>> 0; }
    const tw = twig(m).size, K = m.nt, E = m.E, H = m.Y, X = (x: number): number => c16(x / E / 2 + 0.5), Y = (y: number): number => c16((y + 1) / H), groups = Math.ceil(m.cards / G), places = Array.from({ length: K }, (_, q) => twigAt(q, K));
    for (let i = 0, o = m.card0 * 8; i < groups * G; i++, o += 8) {
      const w0 = raw[o], w1 = raw[o + 1], w3 = raw[o + 3], w4 = raw[o + 4], size = (((w1 >>> 16) & 255) / 255) * 4; if (!size) continue; unoct(raw[o + 2], D); unoct(raw[o + 2] >>> 16, N); unoct(w3, B); seed = Math.imul(m.index * 4096 + i + 1, 0x9e3779b1) | 1; luck();
      const px = ((w0 & 65535) / 65535 - 0.5) * 2 * E, py = ((w0 >>> 16) / 65535) * H - 1, pz = ((w1 & 65535) / 65535 - 0.5) * 2 * E, [dx, dy, dz] = D, [nx, ny, nz] = N, sx = dy * nz - dz * ny, sy = dz * nx - dx * nz, sz = dx * ny - dy * nx, half = size * 0.5, mx = px + dx * half, my = py + dy * half, mz = pz + dz * half;
      const ao0 = ((w3 >>> 16) & 255) / 255, ao1 = (w3 >>> 24) / 255, t0 = (w4 & 255) / 255, t1 = ((w4 >>> 8) & 255) / 255, sway = w4 & 0xff0000, turned = (w4 >>> 24) & 2 ? Math.PI : 0, rnd = w1 >>> 24, g = Math.floor(i / G), j = i % G;
      for (let q = 0, e = (m.twig0 + g * G * K + j) * 8; q < K; q++, e += G * 8) {
        const [t, a, ph] = places[q], s = tw * (0.86 + 0.28 * luck()), A = a * (0.85 + 0.3 * luck()), F = ph + turned + (luck() - 0.5) * 0.8, cf = Math.cos(F), sf = Math.sin(F) * 0.85, l = Math.sin(A) / Math.sqrt(cf * cf + sf * sf), ca = Math.cos(A), at = t * size, ax = px + dx * at, ay = py + dy * at, az = pz + dz * at, ux = sx * cf + nx * sf, uy = sy * cf + ny * sf, uz = sz * cf + nz * sf;
        const ex = dx * ca + ux * l, ey = dy * ca + uy * l, ez = dz * ca + uz * l, k = nx * ex + ny * ey + nz * ez; let vx = nx - ex * k, vy = ny - ey * k, vz = nz - ez * k, v = Math.sqrt(vx * vx + vy * vy + vz * vz); if (v < 0.15) { vx = ey * sz - ez * sy; vy = ez * sx - ex * sz; vz = ex * sy - ey * sx; v = Math.sqrt(vx * vx + vy * vy + vz * vz) || 1; } vx /= v; vy /= v; vz /= v;
        const roll = (luck() - 0.5) * 1.3, cr = Math.cos(roll), sr = Math.sin(roll), h = s * 0.5, away = ((ax + ex * h - mx) * B[0] + (ay + ey * h - my) * B[1] + (az + ez * h - mz) * B[2]) / size, w = Math.min(1, Math.max(0, t + 0.25)), ao = ao0 + (ao1 - ao0) * w, tau = t0 + (t1 - t0) * w;
        out[e] = (X(ax) | (Y(ay) << 16)) >>> 0; out[e + 1] = (X(az) | (c8(s / 4) << 16) | (c8(luck()) << 24)) >>> 0; out[e + 2] = (oct(ex, ey, ez) | (oct(vx * cr + (ey * vz - ez * vy) * sr, vy * cr + (ez * vx - ex * vz) * sr, vz * cr + (ex * vy - ey * vx) * sr) << 16)) >>> 0; out[e + 3] = ((w3 & 65535) | (c8(ao + away * 0.22) << 16) | (c8(ao + away * 0.32 + 0.03) << 24)) >>> 0;
        const r = luck(); out[e + 4] = (c8(tau - away * 0.18) | (c8(tau - away * 0.24) << 8) | sway | ((4 | (r * 4)) << 24)) >>> 0; out[e + 5] = w0; out[e + 6] = w1 & 65535; out[e + 7] = rnd | (q ? 0 : 256);
      }
      // the wood that carries those twigs
      const e = (m.stick0 + i) * 8, T = raw[o + 2] & 65535, r0 = Math.min(0.0145, 0.0062 * size + 0.003); /* not thicker than the end of the branch that carries it */ out[e] = w0; out[e + 1] = ((w1 & 65535) | (X(mx) << 16)) >>> 0; out[e + 2] = (Y(my) | (X(mz) << 16)) >>> 0; out[e + 3] = (c16(r0 / 2) | (c16(r0 / 4) << 16)) >>> 0; out[e + 4] = (T | (T << 16)) >>> 0; out[e + 5] = (c16(half / 64) << 16) >>> 0; out[e + 6] = ((w3 >>> 16) | (1 << 16) | (2 << 24)) >>> 0; out[e + 7] = raw[o + 7];
    }
  }
  return out;
}

/** One card in three of a shrub stays, larger, round the same middle. The cards lie in the order of their places, so the new groups are compact as well. */
const FEW = 3, FEW_SIZE = 1.62;
function thin(raw: Uint32Array, out: Uint32Array, m: Model): void {
  const G = 16, E = m.E, Y = m.Y; let k = 0, B: number[][] = [];
  const close = (): void => { if (!B.length) return; const c = [0, 1, 2].map((a) => B.reduce((s, b) => s + b[a], 0) / B.length); m.few.push(...c, Math.max(...B.map((b) => Math.hypot(b[0] - c[0], b[1] - c[1], b[2] - c[2]) + b[3] * 0.62))); B = []; };
  for (let i = 0; i < m.cards; i += FEW) {
    const o = (m.card0 + Math.min(m.cards - 1, i + ((i / FEW) | 0) % FEW)) * 8, size = (((raw[o + 1] >>> 16) & 255) / 255) * 4; if (!size) continue; const s = size * FEW_SIZE, d = unoct(raw[o + 2]), p = add([((raw[o] & 65535) / 65535 - 0.5) * 2 * E, ((raw[o] >>> 16) / 65535) * Y - 1, ((raw[o + 1] & 65535) / 65535 - 0.5) * 2 * E], d, (size - s) * 0.5), e = (m.few0 + k) * 8;
    out[e] = (c16(p[0] / E / 2 + 0.5) | (c16((p[1] + 1) / Y) << 16)) >>> 0; out[e + 1] = (c16(p[2] / E / 2 + 0.5) | (Math.round((s / 4) * 255) << 16) | (raw[o + 1] & 0xff000000)) >>> 0; out[e + 2] = raw[o + 2]; out[e + 3] = raw[o + 3]; out[e + 4] = (raw[o + 4] | (8 << 24)) >>> 0; B.push([...add(p, d, s * 0.5), s]); if (++k % G === 0) close();
  } close();
}

/** Species table: which tiles a species wears. Boughs carry the prefix b_, bare ones are for winter. */
export const BARE: Record<string, [string, string]> = { white_oak: ['bare_oak_0', 'b_bare_oak'], willow_oak: ['bare_fine_0', 'b_bare_fine'], red_maple: ['bare_fine_0', 'b_bare_fine'], sugar_maple: ['bare_fine_0', 'b_bare_fine'], tulip: ['bare_oak_0', 'b_bare_oak'], sweetgum: ['bare_oak_0', 'b_bare_oak'], beech: ['bare_fine_0', 'b_bare_fine'], dogwood: ['bare_small_0', 'b_bare_small'], cherry: ['bare_small_0', 'b_bare_small'], crape: ['bare_crape_0', 'b_bare_crape'] };

/** Stands for the relief of the bark until that is there: flat. */
const flat = (): THREE.Texture => { const t = new THREE.DataArrayTexture(new Uint8Array(4).fill(128), 1, 1, 1); t.needsUpdate = true; return t; };
const smooth = (t: THREE.Texture): void => { t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.needsUpdate = true; };
/**
 * Fetch the largest level of the pictures while the game runs, or with `fine` the one above it that only the leaves have. It goes to the graphics card together with the smaller ones, a few layers per frame;
 * when all are there the complete picture takes the place of the one before.
 */
export async function refine(kit: Kit, assets: AssetLoader, r: THREE.WebGLRenderer, fine = false): Promise<void> {
  for (const [u, name, srgb, repeat] of PICTURES) if (!fine || name.startsWith('leaf')) try {
    const slot = kit.pictures[u], old = slot.value, get = (part: string) => assets.texture(`vegetation/${name}_${part}.ktx2`, { srgb, repeat }), first = !fine && (old as Partial<THREE.CompressedArrayTexture>).isCompressedArrayTexture;
    const [low, ...more] = (await Promise.all([first ? assets.whole(old) : get('half'), get('top'), ...(fine ? [get('fine')] : [])])) as THREE.CompressedArrayTexture[], top = more[more.length - 1], { width, height, depth } = top.image; let w = low.image.width; for (const t of more) if (t.format !== low.format || (w *= 2) !== t.image.width || t.image.depth !== depth) throw new Error('does not fit the smaller ones');
    const t = new THREE.CompressedArrayTexture([...more.reverse().map((m) => m.mipmaps![0]), ...low.mipmaps!.map((m) => ({ ...m }))] as THREE.CompressedTextureMipmap[], width, height, depth, top.format as THREE.CompressedPixelFormat, top.type); t.colorSpace = low.colorSpace; t.wrapS = t.wrapT = low.wrapS; t.anisotropy = old.anisotropy; smooth(t);
    for (let l = 0; l < depth; ) { for (const z = Math.min(depth, l + (fine ? 2 : 4)); l < z; l++) t.addLayerUpdate(l); t.needsUpdate = true; r.initTexture(t); await new Promise((f) => requestAnimationFrame(f)); }
    slot.value = t; old.dispose(); drop(t); // the card has it now
  } catch (e) { console.warn(`vegetation: ${name} stays as it is`, e); }
}

/** `rich`: with the relief of the bark. */
export async function loadKit(assets: AssetLoader, rich = true): Promise<Kit> {
  const D = 'vegetation/', [js, bin, half, far] = await Promise.all([assets.json<File>(D + 'models.json'), assets.bytes(D + 'shapes.bin.gz'), Promise.all(PICTURES.map(([, name, srgb, repeat, always]) => (rich || always ? assets.texture(`${D}${name}_half.ktx2`, { srgb, repeat }) : flat()))), FarPictures.fetch(assets)]);
  const tiles: Tile[] = js.tiles.map((t) => ({ name: t[0] as string, layer: t[1] as number, u: t[2] as number, v: t[3] as number, s: t[4] as number, size: t[5] as number, cover: t[6] as number, lum: t[7] as number, rgb: [t[8], t[9], t[10]] as [number, number, number], fine: (t[11] as number) ?? 0 })), at = new Map(tiles.map((t, i) => [t.name, i])), tileIndex = (n: string) => at.get(n) ?? -1;
  const models = js.models.map((m, index) => ({ ...m, twig0: -1, stick0: -1, index, nt: 0, few0: -1, few: [] as number[], feet: [] as number[] }));
  // as much leaf in the twigs as in the bough they replace, and leaves of the same size on every tree
  const tile = (n: string) => tiles[tileIndex(n)], twig = (m: Model) => { const s = js.species[m.sp].name, a = tile(`${s}_0`), b = tile(`b_${s}_0`); return { size: a.size, share: (0.95 * b.cover) / (a.cover * a.size * a.size) }; };
  const slowly = async <T>(g: Generator<unknown, T>): Promise<T> => { for (;;) { const r = g.next(); if (r.done) return r.value; await pace(); } }, geo = await slowly(grow(await slowly(unpackShapes(bin, models)), models, twig)), md = new Float32Array(4 * 4 * models.length), KIND = { tree: 0, shrub: 1, cover: 2 };
  models.forEach((m, i) => { md.set([m.E, m.Y, m.H, m.R, m.sp, KIND[m.kind], m.b8 * m.H, m.dbh, 0, 0, m.rb, m.hb], i * 16); });
  const td = new Float32Array(3 * 4 * tiles.length); tiles.forEach((t, i) => td.set([t.u, t.v, t.s, t.layer, t.size, t.lum, t.cover, t.fine, ...t.rgb, 0], i * 12));
  for (const t of half) if ((t as Partial<THREE.CompressedArrayTexture>).isCompressedArrayTexture) { smooth(t); slim(t); } const pictures = Object.fromEntries(PICTURES.map(([u], i) => [u, { value: half[i] }])) as Kit['pictures'];
  const ids = new Map(models.map((m, i) => [m.id, i])), pics = new FarPictures(assets, far, models, md);
  return { models, tiles, species: js.species, bark: js.bark.map((b) => ({ name: b[0] as string, width: b[1] as number, rgb: [b[2], b[3], b[4]] as [number, number, number], relief: (b[5] as number) ?? 0 })), geo: slim(dataTexture(geo, GEO_W, geo.length / 4 / GEO_W)), far: pics, model: dataTexture(md, 4, models.length), tile: dataTexture(td, 3, tiles.length), pictures, tileIndex, modelIndex: (id) => ids.get(id) ?? -1 };
}
