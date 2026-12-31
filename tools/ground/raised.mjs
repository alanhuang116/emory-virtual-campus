#!/usr/bin/env node
// What of the drawn ground lies higher than the height grid: the shoes have to stand on what one sees. The last step of the ground after bake, for it reads the finished tiles.
//
//   node tools/ground/raised.mjs             reads public/assets and writes there
//   node tools/ground/raised.mjs --stage     the same for a build that waits in .cache/ground/stage (tools/ground/build_all.py)
//
//   ground/cushion.bin.gz    small and soft differences from 2.5 cm on, every half metre: the cushions of the beds, strips along walls, slabs that a model lays on the ground (src/world/cushion.ts)
//   ground/walk.bin.gz       triangles: the drawn ground wherever it is still higher, paving by 3 cm, lawn and beds by 4.5 cm, which is to say kerbs and the strips behind them, and the decks of tools/ground/walk.py (.cache/ground/decks.bin.gz)
import { build } from 'esbuild';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { constants, setPriority, tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { gunzipSync, gzipSync } from 'node:zlib';
import { ready, underfoot } from '../buildings/pack/underfoot.mjs';

process.chdir(resolve(dirname(fileURLToPath(import.meta.url)), '../..')); try { setPriority(constants.priority.PRIORITY_BELOW_NORMAL); } catch { /* not everywhere */ }
const STAGE = '.cache/ground/stage', PUBLIC = 'public/assets', stage = process.argv.includes('--stage'), out = join(stage ? STAGE : PUBLIC, 'ground'), t0 = Date.now(), say = (s) => console.log(`  ${((Date.now() - t0) / 1000).toFixed(0)} s: ${s}`), dir = mkdtempSync(join(tmpdir(), 'campus-raised-'));
/** Looks at the ground, metres apart; looks along a tile and along the campus; the points of the map, metres apart, along the campus, along a square. */
const C = 0.125, N = 256, ALL = 45 * N, L = 0.5, P = 2881, B = 16, W = 181, UNIT = 0.005;
/** Where a visitor may be. */
const within = (x, z) => x > -602 && x < 802 && z > -942 && z < 462;
try {
  const lib = join(dir, 'lib.mjs'); await build({ stdin: { contents: "export * from './tools/ground/drawn.ts'; export * from './src/world/cushion.ts'; export { addSteps, CutCells } from './src/world/terrain/cut.ts'; export { loadTerrain } from './src/world/terrainData.ts';", resolveDir: process.cwd(), loader: 'ts' }, bundle: true, format: 'esm', platform: 'node', outfile: lib, logLevel: 'error' });
  const m = await import(pathToFileURL(lib).href), read = (p) => { const f = stage && existsSync(join(STAGE, p)) ? join(STAGE, p) : join(PUBLIC, p), raw = readFileSync(f), b = raw[0] === 0x1f && raw[1] === 0x8b ? gunzipSync(raw) : raw; return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength); };
  const record = stage && existsSync(join(STAGE, 'record.json')) ? JSON.parse(readFileSync(join(STAGE, 'record.json'), 'utf8')) : {}, json = async (p) => { const o = JSON.parse(new TextDecoder().decode(read(p))); if (p === 'world/world.json') for (const [k, v] of Object.entries(record)) { const at = k.split('.'), last = at.pop(); at.reduce((q, n) => (q[n] ??= {}), o)[last] = v; } return o; }, files = { bytes: async (p) => read(p), json };
  const terrain = await m.loadTerrain(files), g = terrain.core.info, tile = await m.drawnGround(files, terrain); if (g.cut) m.addSteps(terrain.core, new m.CutCells({ data: await files.bytes(g.cut.file), offset: g.offset, scale: g.scale }));
  // ---- how high the drawn ground lies over the grid, every 12.5 cm: steps of 5 mm, 127 for more, -128 where nothing is drawn
  const over = new Int8Array(ALL * ALL).fill(-128), tiles = []; for (const [tx, tz] of m.inOrder()) {
    const t = await tile(tx, tz); if (!t) continue; tiles.push({ name: `${tx}_${tz}`, ...t, skip: (v) => t.kind(v) === m.POND, low: (v) => (t.kind(v) === 0 || t.kind(v) === m.BED ? 0.045 : 0.03) }); const { pos: p, idx: I } = t, X = m.WEST + tx * 32, Z = m.NORTH + tz * 32;
    for (let i = 0; i < I.length; i += 3) {
      const a = I[i] * 3, b = I[i + 1] * 3, c = I[i + 2] * 3, ax = (p[a] - X) / C - 0.5, az = (p[a + 2] - Z) / C - 0.5, bx = (p[b] - X) / C - 0.5, bz = (p[b + 2] - Z) / C - 0.5, cx = (p[c] - X) / C - 0.5, cz = (p[c + 2] - Z) / C - 0.5, d = (bx - ax) * (cz - az) - (cx - ax) * (bz - az); if (d > -1e-6) continue; // looks up: clockwise from above
      const u0 = Math.max(0, Math.ceil(Math.min(ax, bx, cx) - 1e-3)), u1 = Math.min(N - 1, Math.floor(Math.max(ax, bx, cx) + 1e-3)), v0 = Math.max(0, Math.ceil(Math.min(az, bz, cz) - 1e-3)), v1 = Math.min(N - 1, Math.floor(Math.max(az, bz, cz) + 1e-3));
      for (let v = v0; v <= v1; v++) for (let u = u0; u <= u1; u++) { const f = ((u - ax) * (cz - az) - (cx - ax) * (v - az)) / d, h = ((bx - ax) * (v - az) - (u - ax) * (bz - az)) / d; if (f < -1e-3 || h < -1e-3 || f + h > 1.001) continue; const e = Math.max(-127, Math.min(127, Math.round((p[a + 1] + (p[b + 1] - p[a + 1]) * f + (p[c + 1] - p[a + 1]) * h - terrain.height(X + (u + 0.5) * C, Z + (v + 0.5) * C)) / UNIT))), k = (tz * N + v) * ALL + tx * N + u; if (e > over[k]) over[k] = e; }
    }
  } say(`${tiles.length} tiles read`);
  // ---- slabs, landings and strips of the models lie 3 cm over the ground (tools/ground/under.ts takes it down so far below them), or in its place where it is cut away: there the shoes stand on them. What lies higher carries by itself, it is packed with the building
  const laid = [join(STAGE, 'flat/floors.gz'), '.cache/ground/flat/floors.gz'].find((f) => existsSync(f)); if (laid) {
    const b = gunzipSync(readFileSync(laid)), n = b.readUInt32LE(0), t = new Float32Array(b.buffer.slice(b.byteOffset + 4, b.byteOffset + 4 + n * 36)), bare = over.slice(), OVER = Math.round(0.045 / UNIT), HOLE = -Math.round(0.12 / UNIT); let cells = 0;
    for (let i = 0; i < n * 9; i += 9) {
      const ax = t[i] / C - 0.5, az = t[i + 1] / C - 0.5, bx = t[i + 3] / C - 0.5, bz = t[i + 4] / C - 0.5, cx = t[i + 6] / C - 0.5, cz = t[i + 7] / C - 0.5, d = (bx - ax) * (cz - az) - (cx - ax) * (bz - az); if (Math.abs(d) < 1e-6) continue;
      const u0 = Math.max(0, Math.ceil(Math.min(ax, bx, cx))), u1 = Math.min(ALL - 1, Math.floor(Math.max(ax, bx, cx))), v0 = Math.max(0, Math.ceil(Math.min(az, bz, cz))), v1 = Math.min(ALL - 1, Math.floor(Math.max(az, bz, cz)));
      for (let v = v0; v <= v1; v++) for (let u = u0; u <= u1; u++) {
        const f = ((u - ax) * (cz - az) - (cx - ax) * (v - az)) / d, h = ((bx - ax) * (v - az) - (u - ax) * (bz - az)) / d; if (f < 0 || h < 0 || f + h > 1) continue; const e = Math.round((t[i + 2] + (t[i + 5] - t[i + 2]) * f + (t[i + 8] - t[i + 2]) * h - terrain.height(m.WEST + (u + 0.5) * C, m.NORTH + (v + 0.5) * C)) / UNIT), k = v * ALL + u, g = bare[k];
        if (g === -128 ? e >= HOLE && e <= OVER : e > g && e <= g + OVER) { if (e > over[k]) { if (over[k] === g) cells++; over[k] = e; } }
      }
    } say(`${(cells * C * C).toFixed(0)} m² of floors that models have laid on the ground`);
  }
  // ---- the map. A point speaks for half a metre all round it, so it says no more than the lowest place there allows: nobody shall stand in the air beside a bed, and a kerb must not lift the street before it
  const map = new Int8Array(P * P), S = L / C, soft = Math.round(0.03 / UNIT), hard = Math.round(0.01 / UNIT), sharp = Math.round(0.08 / UNIT), least = Math.round(0.025 / UNIT); let raised = 0; for (let r = 0; r < P; r++) for (let c = 0; c < P; c++) {
    let lo = 127, hi = -127, sum = 0, n = 0; for (let v = Math.max(0, r * S - S), v1 = Math.min(ALL, r * S + S); v < v1; v++) for (let u = Math.max(0, c * S - S), u1 = Math.min(ALL, c * S + S), k = v * ALL + u; u < u1; u++, k++) { const e = over[k]; if (e === -128) continue; if (e < lo) lo = e; if (e > hi) hi = e; if (Math.abs(u + 0.5 - c * S) < S / 2 && Math.abs(v + 0.5 - r * S) < S / 2) { sum += e; n++; } }
    if (!n) continue; let e = Math.round(sum / n); if (hi - lo > sharp) e = lo > 0 ? Math.min(e, lo + hard) : Math.max(lo, Math.min(e, hard)); else e = Math.max(hi - soft, Math.min(e, lo + soft)); if (Math.abs(e) < least || Math.abs(e) > 24) continue; map[r * P + c] = 2 * Math.round(e / 2);
  }
  { const seen = new Uint8Array(P * P), l = []; for (let k = 0; k < P * P; k++) if (map[k] && !seen[k]) { l.length = 0; l.push(k); seen[k] = 1; for (let i = 0; i < l.length; i++) for (const q of [l[i] - 1, l[i] + 1, l[i] - P, l[i] + P]) if (q >= 0 && q < P * P && map[q] && !seen[q]) { seen[q] = 1; l.push(q); } if (l.length < 4) for (const q of l) map[q] = 0; else raised += l.length; } } // specks are left out
  const have = [], data = []; for (let r = 0; r < W; r++) for (let c = 0; c < W; c++) { const q = new Int8Array(B * B); let any = false; for (let y = 0; y < B; y++) for (let x = 0; x < B; x++) { const e = r * B + y < P && c * B + x < P ? map[(r * B + y) * P + c * B + x] : 0; if (e) any = true; q[y * B + x] = e; } if (any) { have.push(r * W + c); data.push(Buffer.from(q.buffer)); } }
  if (have.length & 1) { have.push(W * W - 1); data.push(Buffer.alloc(B * B)); } const head = Buffer.alloc(4 + have.length * 2); head.writeUInt32LE(have.length, 0); have.forEach((k, i) => head.writeUInt16LE(k, 4 + i * 2)); const file = Buffer.concat([head, ...data]), small = gzipSync(file, { level: 9 }), cushion = new m.Cushion(file.buffer.slice(file.byteOffset, file.byteOffset + file.length)); say(`${raised} points of the map, ${have.length} squares`);
  // ---- triangles for what is higher still
  await ready; const soup = (f) => { const b = gunzipSync(readFileSync(f)), a = b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), [n, k] = new Uint32Array(a, 0, 2); return { pos: new Float32Array(a, 8, n * 3), idx: new Uint32Array(a, 8 + n * 12, k) }; }, decks = existsSync('.cache/ground/decks.bin.gz') ? soup('.cache/ground/decks.bin.gz') : { pos: new Float32Array(0), idx: new Uint32Array(0) }, walls = soup(existsSync(join(out, 'solid.bin.gz')) ? join(out, 'solid.bin.gz') : join(PUBLIC, 'ground/solid.bin.gz')); let area = 0;
  const { more } = underfoot(tiles, { carries: [{ ...decks, kept: true }], walls: [walls], ground: (x, z) => terrain.height(x, z) + cushion.height(x, z), within, low: 0.03, close: 0.02, edge: 0.15, note: (q) => { area += q.area; } }), all = [decks, ...more].filter((q) => q.idx.length), nv = all.reduce((s, q) => s + q.pos.length / 3, 0), ni = all.reduce((s, q) => s + q.idx.length, 0);
  const o = Buffer.alloc(8 + nv * 12 + ni * 4); o.writeUInt32LE(nv, 0); o.writeUInt32LE(ni, 4); let a = 0, b = 0; for (const q of all) { for (let i = 0; i < q.pos.length; i++) o.writeFloatLE(Math.round(q.pos[i] * 64) / 64, 8 + (a * 3 + i) * 4); for (let i = 0; i < q.idx.length; i++) o.writeUInt32LE(q.idx[i] + a, 8 + nv * 12 + (b + i) * 4); a += q.pos.length / 3; b += q.idx.length; } const z = gzipSync(o, { level: 9 });
  writeFileSync(join(out, 'cushion.bin.gz'), small); writeFileSync(join(out, 'walk.bin.gz'), z); say(`cushion.bin.gz ${Math.round(small.length / 1000)} kB; walk.bin.gz ${ni / 3} triangles for ${area.toFixed(0)} m² of kerbs and what lies behind them, ${decks.idx.length / 3} of decks, ${Math.round(z.length / 1000)} kB`);
} finally { rmSync(dir, { recursive: true, force: true }); }
process.exit(0);
