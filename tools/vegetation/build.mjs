// Grow every model of species.mjs and shrubs.mjs, quantise it and write public/assets/vegetation/models.{json,bin.gz}.
//   node tools/vegetation/build.mjs
// Needs .cache/vegetation/{tiles,bark}.json from pack_tiles.py and pack_bark.py.
//
// Order after a change of shapes or leaf pictures: tiles.py NAME… -> pack_tiles.py -> build.mjs -> pack_models.mjs -> pictures.mjs --above -> measure.mjs -> build.mjs -> pack_models.mjs
// -> pictures.mjs -> pack_pictures.py -> then the planting.
// The pictures for the eye that comes near hang on none of these: `pack_tiles.py --fine` after every pack_tiles.py (leaf_fine, leafn_fine), leaves_fine.py for the loose leaves of the lawn.
// Order of the planting, after a change of the measured trees or of the ground: echoes.py -> assign.py -> decks.py --write -> woods.py -> rings.py, the final build of the ground, and then
// shrubs.py and climbers.py (`node tools/refresh.mjs shrubs ivy`).  After a change of edits.json alone: woods.py, and shrubs.py when `bare` or a trunk in a bed has changed.
//
// models.bin: uint32 little endian. Cards 8 words, wood segments 8 words, both in groups of 16 that lie close together,
// so that the runtime can cull and choose detail per group. The layout is decoded in src/world/vegetation/shaders.ts.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';
import { LATER, MODELS } from './species.mjs';
import { SHRUBS } from './shrubs.mjs';
import { makeTree } from './treegen.mjs';
import { makeShrub } from './shrubgen.mjs';

const here = dirname(fileURLToPath(import.meta.url)), root = resolve(here, '../..'), out = resolve(root, 'public/assets/vegetation'), J = (f) => JSON.parse(readFileSync(resolve(root, '.cache/vegetation', f), 'utf8'));
const tiles = J('tiles.json'), bark = J('bark.json'), GROUP = 16;
// crown radii as seen from above, measured with the renderer (measure.mjs); new models start with their nominal radius
const crownFile = resolve(here, 'crowns.json'), CROWN = existsSync(crownFile) ? JSON.parse(readFileSync(crownFile, 'utf8')) : {};
const BARK_OF = { white_oak: 'white_oak', willow_oak: 'dark_oak', red_maple: 'maple', sugar_maple: 'dark_oak', tulip: 'tulip', sweetgum: 'dark_oak', beech: 'smooth', magnolia: 'smooth', dogwood: 'dogwood', crape: 'crape', cherry: 'cherry', holly: 'smooth', cedar: 'cedar', pine: 'pine' };
/** Kinds that wear the leaves of another one: they get their own names for the same pictures, and their own colours (src/world/vegetation/season.ts). */
const WEARS = { sugar_maple: 'red_maple' };
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), u8 = (x) => Math.round(clamp(x, 0, 1) * 255), u16 = (x) => Math.round(clamp(x, 0, 1) * 65535), pk = (a, b) => ((a & 65535) | (b << 16)) >>> 0, p4 = (a, b, c, d) => ((a & 255) | ((b & 255) << 8) | ((c & 255) << 16) | (d << 24)) >>> 0;
const oct = (v) => { const s = Math.abs(v[0]) + Math.abs(v[1]) + Math.abs(v[2]) || 1; let x = v[0] / s, y = v[2] / s; if (v[1] < 0) [x, y] = [(1 - Math.abs(y)) * (x < 0 ? -1 : 1), (1 - Math.abs(x)) * (y < 0 ? -1 : 1)]; return [u8(x * 0.5 + 0.5), u8(y * 0.5 + 0.5)]; };

/** Order points so that every run of 16 is a compact cluster. */
function cluster(items, pos) {
  if (items.length <= GROUP) return items; let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (const i of items) pos(i).forEach((v, k) => { lo[k] = Math.min(lo[k], v); hi[k] = Math.max(hi[k], v); });
  const e = hi.map((v, k) => v - lo[k]), ax = e.indexOf(Math.max(...e)), s = [...items].sort((a, b) => pos(a)[ax] - pos(b)[ax]), g = Math.ceil(items.length / GROUP), m = Math.ceil(g / 2) * GROUP; return [...cluster(s.slice(0, m), pos), ...cluster(s.slice(m), pos)];
}

const words = [], models = [], species = [];
function put(T, spec, kind) {
  const sp = T.sp, E = Math.max(...T.cards.map((c) => Math.max(Math.abs(c.p[0]), Math.abs(c.p[2])) + c.size), 0.5) * 1.02, Y = T.H * 1.08 + 1, X = (x) => u16(x / E / 2 + 0.5), YY = (y) => u16((y + 1) / Y);
  const mid = (c) => c.p.map((v, k) => v + c.d[k] * c.size * 0.5), cards = cluster(T.cards, mid), card0 = words.length / 8, groups = [];
  for (let g = 0; g < cards.length; g += GROUP) {
    const G = cards.slice(g, g + GROUP), c = [0, 1, 2].map((k) => G.reduce((a, q) => a + mid(q)[k], 0) / G.length), r = Math.max(...G.map((q) => Math.hypot(...mid(q).map((v, k) => v - c[k])) + q.size * 0.62)); groups.push(...[...c, r].map((v) => +v.toFixed(2)));
    for (let i = 0; i < GROUP; i++) {
      const q = G[i]; if (!q) { words.push(0, 0, 0, 0, 0, 0, 0, 0); continue; } const d = oct(q.d), n = oct(q.n), b = oct(q.bent);
      words.push(pk(X(q.p[0]), YY(q.p[1])), pk(X(q.p[2]), u8(q.size / 4) | (u8(q.rnd) << 8)), p4(...d, ...n), p4(...b, u8(q.ao0), u8(q.ao1)), p4(u8(q.t0 / 5), u8(q.t1 / 5), u8(q.amp / 3), q.v | (q.flip << 1)), 0, 0, 0);
    }
  }
  const segs = [...T.segs].sort((a, b) => Math.max(b.ra, b.rb) - Math.max(a.ra, a.rb)), nBig = segs.filter((s) => Math.max(s.ra, s.rb) > (kind === 'tree' ? 0.045 : 0.02)).length, wood0 = words.length / 8, bk = bark.find((b) => b.name === (spec.bark ?? 'dark_oak')), rs = [];
  const emit = (list) => { for (let g = 0; g < list.length; g += GROUP) { rs.push(+Math.max(list[g].ra, list[g].rb).toFixed(4)); for (let i = 0; i < GROUP; i++) { const s = list[g + i]; if (!s) { words.push(0, 0, 0, 0, 0, 0, 0, 0); continue; } const ta = oct(s.ta), tb = oct(s.tb), rep = Math.max(1, Math.round((6.283 * s.big) / bk.width)); words.push(pk(X(s.a[0]), YY(s.a[1])), pk(X(s.a[2]), X(s.b[0])), pk(YY(s.b[1]), X(s.b[2])), pk(u16(s.ra / 2), u16(s.rb / 2)), p4(...ta, ...tb), pk(u16(s.va / 64), u16(s.vb / 64)), p4(u8(s.aoa), u8(s.aob), rep, s.stem ?? s.lvl === 0 ? 1 : 0), Math.round(s.phase * 65535)); } } };
  emit(segs.slice(0, nBig)); const tubes = rs.length; emit(segs.slice(nBig));
  // what a picture of the whole plant has to show
  let rb = 0.1, hb = 0.1; for (const c of T.cards) { const s = [c.d[1] * c.n[2] - c.d[2] * c.n[1], c.d[2] * c.n[0] - c.d[0] * c.n[2], c.d[0] * c.n[1] - c.d[1] * c.n[0]]; for (const [u, v] of [[0.96, 0.32], [0.96, -0.32], [0.6, 0.46], [0.6, -0.46]]) { const q = c.p.map((x, k) => x + c.size * (c.d[k] * u + s[k] * v)); rb = Math.max(rb, Math.hypot(q[0], q[2])); hb = Math.max(hb, q[1]); } }
  // where the crown begins, measured like the lidar data: below b8 lies 8 % of the foliage; `low` is the lowest leaf. Both relative to H.
  const foliage = T.cards.map((c) => [c.p[1] + c.d[1] * c.size * 0.5, c.size * c.size]).sort((a, b) => a[0] - b[0]), all = foliage.reduce((a, q) => a + q[1], 0); let run = 0, b8 = 0, low = 1e9; for (const [y, w] of foliage) { run += w; if (run >= 0.08 * all) { b8 = y; break; } }
  for (const c of T.cards) { const sy = c.d[2] * c.n[0] - c.d[0] * c.n[2]; for (const [u, v] of [[0.9, 0.24], [0.9, -0.24], [0.6, 0.4], [0.6, -0.4]]) low = Math.min(low, c.p[1] + c.size * (c.d[1] * u + sy * v)); }
  const m = { id: sp.id, b8: +(b8 / T.H).toFixed(3), low: +(Math.max(low, 0.02) / T.H).toFixed(3), rb: +rb.toFixed(2), hb: +hb.toFixed(2), sp: spec.i, kind, H: T.H, R: sp.R, rc: CROWN[sp.id] ?? sp.R, base: +(T.base / T.H).toFixed(3), dbh: sp.dbh ?? 0, E: +E.toFixed(3), Y: +Y.toFixed(3), card0, cards: cards.length, groups, wood0, tubes, ribbons: rs.length - tubes, rad: rs }; models.push(m);
  const tri = cards.length * 2, st = segs.length; console.log(m.id.padEnd(17), 'cards', String(cards.length).padStart(4), 'segs', String(st).padStart(4), 'tubes', nBig, 'LOD1 tris ~', tri + nBig * 4 + Math.min(st - nBig, 200) * 2, 'LOD0 tris ~', cards.length * 12 + nBig * 10 + (st - nBig) * 2);
}
const spec = (name, b) => { let s = species.find((q) => q.name === name); if (!s) { s = { i: species.length, name, bark: b, layer: bark.find((q) => q.name === b).layer }; species.push(s); } return s; };
// the random shape hangs on the name, so adding a model leaves the others as they were
const seedOf = (m) => m.seed ?? [...m.id].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 100003, 7);
MODELS.forEach((m) => put(makeTree(m, seedOf(m)), spec(m.sp, BARK_OF[m.sp]), 'tree')); SHRUBS.forEach((m) => put(makeShrub(m, seedOf(m)), spec(m.sp, m.bark ?? 'dark_oak'), m.kind)); LATER.forEach((m) => put(makeTree(m, seedOf(m)), spec(m.sp, BARK_OF[m.sp]), 'tree'));
const worn = Object.entries(WEARS).flatMap(([n, of]) => tiles.tiles.filter((t) => new RegExp(`^(b_)?${of}_\\d+$`).test(t.name)).map((t) => ({ ...t, name: t.name.replace(of, n) })));
const bin = Buffer.from(new Uint32Array(words).buffer), gz = gzipSync(bin, { level: 9 }); writeFileSync(resolve(out, 'models.bin.gz'), gz);
const js = JSON.stringify({ group: GROUP, layers: tiles.layers, tiles: [...tiles.tiles, ...worn].map((t) => [t.name, t.layer, ...t.uv, t.size, t.cover, t.lum, ...t.rgb, t.fine ?? 0]), bark: bark.map((b) => [b.name, b.width, ...b.rgb, b.relief ?? 0]), species: species.map((s) => ({ name: s.name, bark: s.layer })), models }); writeFileSync(resolve(out, 'models.json'), js);
console.log(models.length, 'models', species.length, 'species', (bin.length / 1024) | 0, 'KB raw', (gz.length / 1024) | 0, 'KB gz', (js.length / 1024) | 0, 'KB json');
