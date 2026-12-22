import * as THREE from 'three';
import type { AssetLoader } from '../../core/types.ts';
import { GEO_W } from './shaders.ts';

export interface Model {
  id: string; sp: number; kind: 'tree' | 'shrub' | 'cover'; H: number; R: number; /** crown radius as it looks from above */ rc: number; rb: number; hb: number; base: number; /** height of the crown base and of the lowest leaf, relative to H */ b8: number; low: number; dbh: number; E: number; Y: number;
  card0: number; cards: number; /** x, y, z, radius per group of 16 cards, model space */ groups: number[]; wood0: number; tubes: number; ribbons: number; /** thickest segment of each wood group */ rad: number[];
  /** Filled in here: first record of the `nt` twig groups that replace each bough group near the player, and of the twig wood. */
  twig0: number; stick0: number; index: number; nt: number;
}
interface File { group: number; layers: number; tiles: (string | number)[][]; bark: (string | number)[][]; species: { name: string; bark: number }[]; models: Omit<Model, 'twig0' | 'stick0' | 'index' | 'nt'>[] }
export interface Tile { name: string; layer: number; u: number; v: number; s: number; size: number; cover: number; lum: number; rgb: [number, number, number]; /** thinner than a texel, drawn as a veil */ fine: number }
export interface Kit { models: Model[]; tiles: Tile[]; species: { name: string; bark: number }[]; bark: { name: string; width: number; rgb: [number, number, number] }[]; geo: THREE.DataTexture; model: THREE.DataTexture; tile: THREE.DataTexture; leaf: THREE.Texture; leafN: THREE.Texture; barkTex: THREE.Texture; barkN: THREE.Texture; tileIndex(name: string): number; modelIndex(id: string): number }

/** Twigs that take the place of one bough when the player is near: position along the bough, angle from it, angle around it. The end twig first, then side twigs left and right, every third one upward. */
const twigAt = (q: number, n: number): [number, number, number] => { if (!q) return [0.40, 0.08, 0.3]; const u = (q - 0.5) / (n - 1); return [0.06 + 0.40 * u, 1.0 - 0.42 * u, q % 3 === 0 ? 1.5 : q % 2 ? 0.3 : 3.45]; };

type V3 = [number, number, number];
const dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const norm = (v: V3): V3 => { const l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l]; }, add = (a: V3, b: V3, s: number): V3 => [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s];
function unoct(v: number): V3 { let x = (v & 255) / 127.5 - 1, z = ((v >>> 8) & 255) / 127.5 - 1; const y = 1 - Math.abs(x) - Math.abs(z), t = Math.max(-y, 0); x += x >= 0 ? -t : t; z += z >= 0 ? -t : t; return norm([x, y, z]); }
function oct(v: V3): number { const s = Math.abs(v[0]) + Math.abs(v[1]) + Math.abs(v[2]); let x = v[0] / s, y = v[2] / s; if (v[1] < 0) [x, y] = [(1 - Math.abs(y)) * (x < 0 ? -1 : 1), (1 - Math.abs(x)) * (y < 0 ? -1 : 1)]; return Math.round((x * 0.5 + 0.5) * 255) | (Math.round((y * 0.5 + 0.5) * 255) << 8); }

export const dataTexture = (data: Float32Array | Uint32Array, w: number, h: number): THREE.DataTexture => {
  const int = data instanceof Uint32Array, t = new THREE.DataTexture(data as Float32Array<ArrayBuffer>, w, h, int ? THREE.RGBAIntegerFormat : THREE.RGBAFormat, int ? THREE.UnsignedIntType : THREE.FloatType);
  if (int) t.internalFormat = 'RGBA32UI'; t.minFilter = t.magFilter = THREE.NearestFilter; t.generateMipmaps = false; t.needsUpdate = true; return t;
};

function grow(raw: Uint32Array, models: Model[], twig: (m: Model) => { size: number; share: number }): Uint32Array {
  const G = 16; let n = raw.length / 8; for (const m of models) if (m.kind === 'tree') { const g = Math.ceil(m.cards / G); let area = 0; for (let i = 0; i < g * G; i++) area += (((raw[(m.card0 + i) * 8 + 1] >>> 16) & 255) / 255 * 4) ** 2; m.nt = Math.min(8, Math.max(3, Math.round((area / m.cards) * twig(m).share))); m.twig0 = n; n += g * G * m.nt; m.stick0 = n; n += g * G; }
  const rows = Math.ceil((n * 2) / GEO_W), out = new Uint32Array(rows * GEO_W * 4); out.set(raw); const c8 = (x: number) => Math.round(Math.min(1, Math.max(0, x)) * 255), c16 = (x: number) => Math.round(Math.min(1, Math.max(0, x)) * 65535);
  for (const m of models) {
    if (m.kind !== 'tree') continue; const tw = twig(m).size, K = m.nt, E = m.E, Y = m.Y, X = (x: number) => c16(x / E / 2 + 0.5), YY = (y: number) => c16((y + 1) / Y), groups = Math.ceil(m.cards / G);
    for (let i = 0; i < groups * G; i++) {
      const o = (m.card0 + i) * 8, size = (((raw[o + 1] >>> 16) & 255) / 255) * 4; if (!size) continue; const g = Math.floor(i / G), j = i % G;
      const p: V3 = [((raw[o] & 65535) / 65535 - 0.5) * 2 * E, ((raw[o] >>> 16) / 65535) * Y - 1, ((raw[o + 1] & 65535) / 65535 - 0.5) * 2 * E], d = unoct(raw[o + 2]), n0 = unoct(raw[o + 2] >>> 16), side = norm(cross(d, n0)), rnd = (raw[o + 1] >>> 24) / 255, bent = unoct(raw[o + 3]);
      const ao0 = ((raw[o + 3] >>> 16) & 255) / 255, ao1 = (raw[o + 3] >>> 24) / 255, t0 = ((raw[o + 4] & 255) / 255) * 5, t1 = (((raw[o + 4] >>> 8) & 255) / 255) * 5, amp = (((raw[o + 4] >>> 16) & 255) / 255) * 3, mid = add(p, d, size * 0.5), f = (raw[o + 4] >>> 24) & 3, h = (q: number) => { const s = Math.sin((i + 1) * 12.9898 + q * 78.233 + m.index * 37.7) * 43758.5453; return s - Math.floor(s); };
      for (let q = 0; q < K; q++) {
        const [t, a, ph] = twigAt(q, K), s = tw * (0.86 + 0.28 * h(q)), A = a * (0.85 + 0.3 * h(q + 9)), F = ph + (f & 2 ? Math.PI : 0) + (h(q + 17) - 0.5) * 0.8, r = add([side[0] * Math.cos(F), side[1] * Math.cos(F), side[2] * Math.cos(F)], n0, Math.sin(F) * 0.85), at = add(p, d, t * size), dir = norm(add([d[0] * Math.cos(A), d[1] * Math.cos(A), d[2] * Math.cos(A)], norm(r), Math.sin(A)));
        let nn = add(n0, dir, -dot(n0, dir)); nn = norm(Math.hypot(...nn) > 0.15 ? nn : cross(dir, side)); const roll = (h(q + 31) - 0.5) * 1.3, b = cross(dir, nn); nn = norm(add([nn[0] * Math.cos(roll), nn[1] * Math.cos(roll), nn[2] * Math.cos(roll)], b, Math.sin(roll)));
        const c = add(at, dir, s * 0.5), out1 = dot(add(c, mid, -1), bent) / size, w = Math.min(1, Math.max(0, t + 0.25)), ao = ao0 + (ao1 - ao0) * w, tau = t0 + (t1 - t0) * w, e = (m.twig0 + g * G * K + q * G + j) * 8;
        out[e] = (X(at[0]) | (YY(at[1]) << 16)) >>> 0; out[e + 1] = (X(at[2]) | (c8(s / 4) << 16) | (c8(h(q + 41)) << 24)) >>> 0; out[e + 2] = (oct(dir) | (oct(nn) << 16)) >>> 0; out[e + 3] = ((raw[o + 3] & 65535) | (c8(ao + out1 * 0.22) << 16) | (c8(ao + out1 * 0.32 + 0.03) << 24)) >>> 0;
        out[e + 4] = (c8((tau - out1 * 0.9) / 5) | (c8((tau - out1 * 1.2) / 5) << 8) | (c8(amp / 3) << 16) | (((h(q + 53) < 0.5 ? 0 : 1) | (h(q + 61) < 0.5 ? 0 : 2) | 4) << 24)) >>> 0; out[e + 5] = raw[o]; out[e + 6] = raw[o + 1] & 65535; out[e + 7] = Math.round(rnd * 255);
      }
      // the wood that carries those twigs
      const e = (m.stick0 + i) * 8, tip = add(p, d, size * 0.5), T = oct(d), r0 = 0.0062 * size + 0.003; out[e] = raw[o]; out[e + 1] = ((raw[o + 1] & 65535) | (X(tip[0]) << 16)) >>> 0; out[e + 2] = (YY(tip[1]) | (X(tip[2]) << 16)) >>> 0; out[e + 3] = (c16(r0 / 2) | (c16((r0 * 0.5) / 2) << 16)) >>> 0; out[e + 4] = (T | (T << 16)) >>> 0; out[e + 5] = (0 | (c16((size * 0.5) / 64) << 16)) >>> 0; out[e + 6] = (c8(ao0) | (c8(ao1) << 8) | (1 << 16) | (2 << 24)) >>> 0;
    }
  }
  return out;
}

/** Species table: which tiles a species wears. Boughs carry the prefix b_, bare ones are for winter. */
export const BARE: Record<string, [string, string]> = { white_oak: ['bare_oak_0', 'b_bare_oak'], willow_oak: ['bare_fine_0', 'b_bare_fine'], red_maple: ['bare_fine_0', 'b_bare_fine'], tulip: ['bare_oak_0', 'b_bare_oak'], sweetgum: ['bare_oak_0', 'b_bare_oak'], beech: ['bare_fine_0', 'b_bare_fine'], dogwood: ['bare_small_0', 'b_bare_small'], cherry: ['bare_small_0', 'b_bare_small'], crape: ['bare_crape_0', 'b_bare_crape'] };

export async function loadKit(assets: AssetLoader): Promise<Kit> {
  const D = 'vegetation/', [js, bin, leaf, leafN, barkTex, barkN] = await Promise.all([assets.json<File>(D + 'models.json'), assets.bytes(D + 'models.bin.gz'), assets.texture(D + 'leaf.ktx2', { srgb: true }), assets.texture(D + 'leafn.ktx2'), assets.texture(D + 'bark.ktx2', { srgb: true, repeat: true }), assets.texture(D + 'barkn.ktx2', { repeat: true })]);
  const tiles: Tile[] = js.tiles.map((t) => ({ name: t[0] as string, layer: t[1] as number, u: t[2] as number, v: t[3] as number, s: t[4] as number, size: t[5] as number, cover: t[6] as number, lum: t[7] as number, rgb: [t[8], t[9], t[10]] as [number, number, number], fine: (t[11] as number) ?? 0 })), at = new Map(tiles.map((t, i) => [t.name, i])), tileIndex = (n: string) => at.get(n) ?? -1;
  const models = js.models.map((m, index) => ({ ...m, twig0: -1, stick0: -1, index, nt: 0 }));
  // as much leaf in the twigs as in the bough they replace, and leaves of the same size on every tree
  const tile = (n: string) => tiles[tileIndex(n)], twig = (m: Model) => { const s = js.species[m.sp].name, a = tile(`${s}_0`), b = tile(`b_${s}_0`); return { size: a.size, share: (0.95 * b.cover) / (a.cover * a.size * a.size) }; };
  const geo = grow(new Uint32Array(bin), models, twig), md = new Float32Array(4 * 4 * models.length), KIND = { tree: 0, shrub: 1, cover: 2 };
  models.forEach((m, i) => { md.set([m.E, m.Y, m.H, m.R, m.sp, KIND[m.kind], m.b8 * m.H, m.dbh, 0, 0, m.rb, m.hb], i * 16); });
  const td = new Float32Array(3 * 4 * tiles.length); tiles.forEach((t, i) => td.set([t.u, t.v, t.s, t.layer, t.size, t.lum, t.cover, t.fine, ...t.rgb, 0], i * 12));
  for (const t of [leaf, leafN]) { t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; } for (const t of [leaf, leafN, barkTex, barkN]) { t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.needsUpdate = true; }
  const ids = new Map(models.map((m, i) => [m.id, i]));
  return { models, tiles, species: js.species, bark: js.bark.map((b) => ({ name: b[0] as string, width: b[1] as number, rgb: [b[2], b[3], b[4]] as [number, number, number] })), geo: dataTexture(geo, GEO_W, geo.length / 4 / GEO_W), model: dataTexture(md, 4, models.length), tile: dataTexture(td, 3, tiles.length), leaf, leafN, barkTex, barkN, tileIndex, modelIndex: (id) => ids.get(id) ?? -1 };
}
