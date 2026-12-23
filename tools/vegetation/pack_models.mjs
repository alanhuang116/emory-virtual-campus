// Packs the shapes of all plants for the way over the line: models.bin.gz (what build.mjs writes) becomes public/assets/vegetation/shapes.bin.gz, a third of its size.
//   node tools/vegetation/pack_models.mjs [--test]      (--test: only say how large it would be and how well it comes back)
// The other half, with the layout, is src/world/vegetation/shapes.ts; this tool unpacks its own file with it and compares.
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gunzipSync, gzipSync } from 'node:zlib';
import { transform } from 'esbuild';

const root = process.env.HOME_ROOT || resolve(dirname(fileURLToPath(import.meta.url)), '../..'), code = resolve(dirname(fileURLToPath(import.meta.url)), '../../src/world/vegetation/shapes.ts'), V = resolve(root, 'public/assets/vegetation');
const { STEP, R0, RQ, WOOD, CARD, TRUNK, ON, LUCK, unoct, frame, unpackShapes } = await import('data:text/javascript;base64,' + Buffer.from((await transform(readFileSync(code, 'utf8'), { loader: 'ts', format: 'esm' })).code).toString('base64'));
const js = JSON.parse(readFileSync(resolve(V, 'models.json'), 'utf8')), raw = gunzipSync(readFileSync(resolve(V, 'models.bin.gz'))), A = new Uint32Array(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length)), M = js.models;
const zag = (v) => { const q = Math.round(v / STEP); return Math.min(65535, q >= 0 ? q * 2 : -q * 2 - 1); }, unzag = (q) => ((q >>> 1) ^ -(q & 1)) * STEP, two = (v) => [v & 255, v >> 8], rq = (r) => Math.min(255, Math.max(0, Math.round(Math.log2(Math.max(r, 1e-4) / R0) * RQ))), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
/** Fewer steps for bytes that nobody can tell apart: they pack better. */
const fine = (v, bits) => { const n = (1 << bits) - 1; return Math.round((Math.round((v / 255) * n) / n) * 255); };
/**
 * Luck of the branches of a tree. From afar a piece of wood thinner than a pixel is only drawn if its luck is below thickness / pixel (shaders.ts), so that the amount of wood stays right. Every branch has one luck for its whole length, and never less than
 * would let it stay without the piece that carries it: otherwise the thinned crown is full of loose sticks. The carrier is the piece whose line passes closest to the beginning of the branch.
 */
function lucks(list, starts, salt) {
  const m = list.map((s) => Math.max(s.ra, s.rb)), h = new Float64Array(list.length), of = new Int32Array(list.length).fill(-1), dice = (i) => { let x = Math.imul(i ^ salt, 0x9e3779b1); x = Math.imul(x ^ (x >>> 15), 0x85ebca6b); x ^= x >>> 13; return (Math.imul(x, 0xc2b2ae35) >>> 8) / 16777216; };
  const away = (p, s) => { const d = s.b.map((v, k) => v - s.a[k]), e = p.map((v, k) => v - s.a[k]), t = Math.min(1, Math.max(0, dot(d, e) / (dot(d, d) || 1))); return Math.hypot(...e.map((v, k) => v - d[k] * t)); };
  const order = [...list.keys()].sort((a, b) => m[b] - m[a] || a - b), done = [];
  for (const i of order) {
    if (starts[i] !== i) { h[i] = h[starts[i]]; done.push(i); continue; } // goes on in the line of another one
    let best = 1e9, j = -1; for (const k of done) if (starts[k] !== i) { const a = away(list[i].a, list[k]) - 0.3 * m[k]; if (a < best) { best = a; j = k; } }
    of[i] = best < 0.6 ? j : -1; h[i] = Math.ceil(Math.max(dice(i), of[i] < 0 ? 0 : h[j] * Math.min(1, m[i] / m[j]), 1e-3) * LUCK - 1e-9) / LUCK; done.push(i);
  }
  return h;
}
const wood = [], cards = [], shoots = [], free = [], loose = [], use = [];
for (const m of M) {
  const X = (v) => (v / 65535 - 0.5) * 2 * m.E, Y = (v) => (v / 65535) * m.Y - 1, list = [], n = (m.tubes + m.ribbons) * 16; let thick = 0;
  for (let i = 0; i < n; i++) { const o = (m.wood0 + i) * 8; if (!A[o + 3]) continue; if (i < m.tubes * 16) thick++; list.push({ a: [X(A[o] & 65535), Y(A[o] >>> 16), X(A[o + 1] & 65535)], b: [X(A[o + 1] >>> 16), Y(A[o + 2] & 65535), X(A[o + 2] >>> 16)], pa: `${A[o] & 65535},${A[o] >>> 16},${A[o + 1] & 65535}`, pb: `${A[o + 1] >>> 16},${A[o + 2] & 65535},${A[o + 2] >>> 16}`, ra: ((A[o + 3] & 65535) / 65535) * 2, rb: ((A[o + 3] >>> 16) / 65535) * 2, w4: A[o + 4], w5: A[o + 5], w6: A[o + 6], w7: A[o + 7] }); }
  if (list.length > 65535) throw new Error('too many segments'); const at = new Map(); list.forEach((s, i) => { const l = at.get(s.pb); if (l) l.push(i); else at.set(s.pb, [i]); });
  const end = [], first = []; // ends as they will come back, so that errors do not add up along a branch
  list.forEach((s, i) => { const l = (at.get(s.pa) ?? []).filter((j) => j < i), on = l.find((j) => list[j].w7 === s.w7 && list[j].w5 >>> 16 === (s.w5 & 65535) && Math.abs(list[j].rb - s.ra) < 1e-6 && !list[j].next); if (on !== undefined) list[on].next = true; first.push(on === undefined ? i : first[on]); });
  const luck = m.kind === 'tree' ? lucks(list, first, 0x5bd1e995) : null;
  list.forEach((s, i) => {
    const l = (at.get(s.pa) ?? []).filter((j) => j < i), on = l.find((j) => list[j].w7 === s.w7 && list[j].w5 >>> 16 === (s.w5 & 65535) && Math.abs(list[j].rb - s.ra) < 1e-6 && !list[j].taken), j = on ?? l[0] ?? -1; if (on !== undefined) list[on].taken = true;
    let from; if (j >= 0) from = end[j]; else { const q = s.a.map(zag); from = q.map(unzag); free.push([...q.flatMap(two), fine(s.w6 & 255, 5)]); }
    const d = s.b.map((v, k) => zag(v - from[k])); end.push(from.map((v, k) => v + unzag(d[k]))); wood.push([...two(j >= 0 ? i - j : 0), ((s.w6 >>> 24) & 1 ? TRUNK : 0) | (on !== undefined ? ON : luck ? Math.round(luck[i] * LUCK) << 2 : 0), ...d.flatMap(two), rq(s.rb), fine((s.w6 >>> 8) & 255, 5)]); if (on === undefined) shoots.push([rq(s.ra), (s.w6 >>> 16) & 255]);
  });
  const c1 = cards.length; for (let i = 0; i < m.cards; i++) {
    const o = (m.card0 + i) * 8, size8 = (A[o + 1] >>> 16) & 255, size = (size8 / 255) * 4, d8 = fineOct(A[o + 2] & 65535, 6), d = unoct(d8), p = [X(A[o] & 65535), Y(A[o] >>> 16), X(A[o + 1] & 65535)], d0 = unoct(A[o + 2]), tip = p.map((v, k) => v + d0[k] * size * 0.06); let ref = -1, best = 0.012; end.forEach((e, k) => { const t = Math.hypot(e[0] - tip[0], e[1] - tip[1], e[2] - tip[2]); if (t < best) { best = t; ref = k; } }); if (m.kind !== 'tree') ref = -1;
    if (ref < 0) loose.push(p.map(zag).flatMap(two)); const nn = unoct(A[o + 2] >>> 16), [u, v] = frame(d), turn = Math.round((Math.atan2(dot(nn, v), dot(nn, u)) / (2 * Math.PI)) * 64) * 4;
    cards.push([...two(ref < 0 ? 65535 : ref), size8, d8 & 255, d8 >> 8, turn & 255, ...two(fineOct(A[o + 3] & 65535, 5)), fine((A[o + 3] >>> 16) & 255, 5), fine(A[o + 3] >>> 24, 5), fine(A[o + 4] & 255, 5), fine((A[o + 4] >>> 8) & 255, 5), fine((A[o + 4] >>> 16) & 255, 5)]);
  }
  use.push(cards.length - c1, thick, list.length - thick);
}
function fineOct(v, bits) { return fine(v & 255, bits) | (fine((v >>> 8) & 255, bits) << 8); }
const planes = (rows, w) => { const o = new Uint8Array(rows.length * w); rows.forEach((r, i) => { if (r.length !== w) throw new Error('width'); for (let k = 0; k < w; k++) o[k * rows.length + i] = r[k]; }); return Buffer.from(o); }, head = Buffer.alloc(12 + ((M.length * 6 + 3) & ~3)); head.writeUInt32LE(shoots.length, 0); head.writeUInt32LE(free.length, 4); head.writeUInt32LE(loose.length, 8); use.forEach((v, i) => head.writeUInt16LE(v, 12 + i * 2));
const parts = [planes(wood, WOOD), planes(cards, CARD), planes(shoots, 2), planes(free, 7), planes(loose, 6)], file = Buffer.concat([head, ...parts]), gz = gzipSync(file, { level: 9 }); console.log(`${wood.length} segments (${shoots.length} shoots, ${free.length} from nowhere), ${cards.length} cards (${loose.length} loose): ${(gz.length / 1024).toFixed(0)} KB, was ${(gzipSync(raw, { level: 9 }).length / 1024).toFixed(0)} KB; packed parts ${parts.map((p) => (gzipSync(p, { level: 9 }).length / 1024).toFixed(0)).join(' ')} KB`);
for (const [n, p, w] of [['wood', parts[0], WOOD], ['cards', parts[1], CARD]]) { const k = p.length / w; console.log(n, Array.from({ length: w }, (_, i) => (gzipSync(p.subarray(i * k, (i + 1) * k), { level: 9 }).length / 1024).toFixed(1)).join(' ')); }
// the way back
const it = unpackShapes(file.buffer.slice(file.byteOffset, file.byteOffset + file.length), M), t0 = performance.now(); let r; do r = it.next(); while (!r.done); const B = r.value; console.log(`unpacked in ${(performance.now() - t0).toFixed(0)} ms, ${B.length === A.length ? 'same length' : `LENGTH ${B.length} instead of ${A.length}`}`);
const E = { 'end of wood, cm': [], 'direction of wood, degrees': [], 'thickness, share': [], 'length on the bark, share': [], 'place of cards, cm': [], 'direction of cards, degrees': [], 'plane of cards, degrees': [], 'light side, degrees': [], shade: [] }, ang = (a, b) => (Math.acos(Math.min(1, dot(unoct(a), unoct(b)))) * 180) / Math.PI;
for (const m of M) {
  const X = (v) => (v / 65535 - 0.5) * 2 * m.E, Y = (v) => (v / 65535) * m.Y - 1, D = (W, V, o) => 100 * Math.hypot(X(W[o] & 65535) - X(V[o] & 65535), Y(W[o] >>> 16) - Y(V[o] >>> 16), X(W[o + 1] & 65535) - X(V[o + 1] & 65535)), rad = (W, o, k) => (((k ? W[o + 3] >>> 16 : W[o + 3] & 65535) / 65535) * 2);
  for (let i = 0; i < (m.tubes + m.ribbons) * 16; i++) { const o = (m.wood0 + i) * 8; if (!A[o + 3] !== !B[o + 3]) throw new Error(`${m.id}: segment ${i} is ${A[o + 3] ? 'lost' : 'new'}`); if (!A[o + 3]) continue; E['end of wood, cm'].push(D(A, B, o), 100 * Math.hypot(X(A[o + 1] >>> 16) - X(B[o + 1] >>> 16), Y(A[o + 2] & 65535) - Y(B[o + 2] & 65535), X(A[o + 2] >>> 16) - X(B[o + 2] >>> 16))); E['direction of wood, degrees'].push(ang(A[o + 4] & 65535, B[o + 4] & 65535), ang(A[o + 4] >>> 16, B[o + 4] >>> 16)); for (const k of [0, 1]) E['thickness, share'].push(Math.abs(rad(A, o, k) / rad(B, o, k) - 1)); const l = (W) => (W[o + 5] >>> 16) - (W[o + 5] & 65535); E['length on the bark, share'].push(Math.abs(l(A) / l(B) - 1)); if (((A[o + 6] ^ B[o + 6]) >>> 16) !== 0) throw new Error(`${m.id}: flags of segment ${i}`); }
  for (let i = 0; i < m.cards; i++) { const o = (m.card0 + i) * 8; E['place of cards, cm'].push(D(A, B, o)); E['direction of cards, degrees'].push(ang(A[o + 2] & 65535, B[o + 2] & 65535)); E['plane of cards, degrees'].push(ang(A[o + 2] >>> 16, B[o + 2] >>> 16)); E['light side, degrees'].push(ang(A[o + 3] & 65535, B[o + 3] & 65535)); for (const s of [16, 24]) E.shade.push(Math.abs(((A[o + 3] >>> s) & 255) - ((B[o + 3] >>> s) & 255)) / 255); }
}
console.log('differences: median, 95 %, 99.5 %, largest'); for (const [k, l] of Object.entries(E)) { l.sort((a, b) => a - b); console.log('  ' + k.padEnd(30), [0.5, 0.95, 0.995, 1].map((q) => l[Math.min(l.length - 1, Math.floor(q * l.length))].toFixed(3)).join('  ')); }
if (!process.argv.includes('--test')) { writeFileSync(resolve(V, 'shapes.bin.gz'), gz); console.log('written'); }
