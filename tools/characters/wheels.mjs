#!/usr/bin/env node
// The ways that somebody in a wheelchair can take by themselves, and where on them: no stairs, no kerb without a ramp, no steep slope, no post in the way, no lawn under the wheels.
// Measured on the real ground of the game (terrain, floors, walls, everything that is placed), then driven by the people of the game itself (src/characters/wheels.ts), who have to get along everywhere.
//   node tools/characters/wheels.mjs [--minutes 15] [--rounds 6] [--least 150] [--out file]        run from the project root; about four minutes, no graphics card
// Before that it looks for ways that lie on a floor high over the ground without heights on the map: the last metres from a bridge to a door, say. Whoever appears there has to know on which storey.
// Writes the keys "floors" and "wheels" of public/assets/characters/life.json; always after build_life.py, which writes the file without it, and again when the map, the ground or what is placed on it has changed:
// the game takes no notice of ways that belong to another map (walkGraph.ts, level), then nobody in a wheelchair is met.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'; import { dirname, join, resolve } from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url'; import { gunzipSync } from 'node:zlib'; import { build } from 'esbuild';
const arg = process.argv.slice(2), opt = (k, d) => { const i = arg.indexOf(k); return i < 0 ? d : arg.splice(i, 2)[1]; }, MINUTES = +opt('--minutes', 15), ROUNDS = +opt('--rounds', 6), LEAST = +opt('--least', 150), OUT = opt('--out', '');
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..').replaceAll('\\', '/'), read = (f) => readFileSync(join(root, f)), LIFE = 'public/assets/characters/life.json';

// ---- the campus and its people, in node ------------------------------------------------------------------------------------------------------------
globalThis.addEventListener ??= () => {}; globalThis.matchMedia = () => ({ matches: false, addEventListener() {} }); globalThis.document = { addEventListener() {}, createElement: () => ({ addEventListener() {} }), pointerLockElement: null }; globalThis.navigator ??= {};
const tmp = join(root, '.cache/work/characters/wheels/tmp'), file = join(tmp, `campus_${process.pid}.mjs`), C = `${root}/src/characters`; mkdirSync(tmp, { recursive: true });
await build({ stdin: { contents: [`export { campusWorld } from ${JSON.stringify(`${root}/dev/ride-campus.ts`)}; export { AnimSet } from ${JSON.stringify(`${C}/data.ts`)}; export { Vector3 } from 'three';`, ...['walkGraph', 'npc', 'chair', 'wheels', 'limbs', 'pose'].map((n) => `export * from ${JSON.stringify(`${C}/${n}.ts`)};`)].join('\n'), resolveDir: root, loader: 'ts' }, bundle: true, format: 'esm', platform: 'node', outfile: file, logLevel: 'error', define: { 'import.meta.env': '{}' } });
const G = await import(pathToFileURL(file).href), life = JSON.parse(read(LIFE)), g = new G.WalkGraph(JSON.parse(read('public/assets/world/nav.json')), life.quiet, life.doors, life.links), { world: w } = await G.campusWorld(true), E = g.count;
const ab = gunzipSync(read('public/assets/characters/anim.bin.gz')), anim = new G.AnimSet(ab.buffer.slice(ab.byteOffset, ab.byteOffset + ab.byteLength)), soft = new Set(['grass', 'turf', 'mulch', 'water', 'dirt', 'gravel']);

// ---- 0. on which storey a way lies --------------------------------------------------------------------------------------------------------------------
/** Along a way from one of its ends, as people walk (npc.ts, ground): heights every 35 cm, and how far somebody who appears there (npc.ts, put) would be from them. */
const METRES = Math.round(g.len.slice(0, E).reduce((a, b) => a + b, 0) * 10) / 10, OTHER = 0.9, stands = (x, z) => w.floorHeight(x, z, w.groundHeight(x, z) + 2.2), climb = (e, from, y) => { const dir = g.a[e] === from ? 1 : -1, n = Math.max(1, Math.ceil(g.len[e] / 0.35)), h = [y]; let off = 0; for (let i = 0; i <= n; i++) { const s = ((i / n) * g.len[e]) * dir, x = g.nx[from] + g.ux[e] * s, z = g.nz[from] + g.uz[e] * s, f = w.floorHeight(x, z, y + 0.8); if (i) h.push(f); y = f; off = Math.max(off, Math.abs(stands(x, z) - f)); } return { off, end: y, h: (dir > 0 ? h : h.reverse()).map((v) => +v.toFixed(2)) }; };
/** From the bridges on, whose heights are known, and along the ways to doors, which begin on a way of the map; then what is left, if both ends agree. */
function storeys() {
  const at = [], done = new Set(), known = new Map(), row = [], touch = Array.from({ length: g.nx.length }, () => []), take = (e, h) => { done.add(e); at.push([e, ...h]); }; for (let e = 0; e < E; e++) { touch[g.a[e]].push(e); touch[g.b[e]].push(e); } for (const [e, h] of g.decks) { known.set(g.a[e], h[0]); known.set(g.b[e], h[h.length - 1]); } row.push(...known.keys());
  const on = (n) => { for (const e of touch[n]) { if (g.decks.has(e) || done.has(e) || g.road[e]) continue; const m = g.a[e] === n ? g.b[e] : g.a[e], q = climb(e, n, known.get(n)); if (q.off <= OTHER) continue; take(e, q.h); if (!known.has(m) && Math.abs(q.end - stands(g.nx[m], g.nz[m])) > 0.35) { known.set(m, q.end); row.push(m); } } }; while (row.length) on(row.shift());
  const first = E - (life.links ?? []).reduce((s, l) => s + l.length / 2, 0); for (let e = 0; e < E; e++) { if (g.decks.has(e) || done.has(e) || g.road[e]) continue; const a = g.a[e], b = g.b[e], p = climb(e, a, known.get(a) ?? stands(g.nx[a], g.nz[a])); if (p.off <= OTHER) continue; const q = climb(e, b, known.get(b) ?? stands(g.nx[b], g.nz[b])); if (e < first && p.h.some((v, i) => Math.abs(v - q.h[i]) > 0.35)) { console.log('  not clear on which storey way', e, 'lies:', p.h.join(' '), '|', q.h.join(' ')); continue; } take(e, p.h); if (Math.abs(p.end - stands(g.nx[b], g.nz[b])) > 0.35 && !known.has(b)) { known.set(b, p.end); on(b); while (row.length) on(row.shift()); } }
  return at.sort((a, b) => a[0] - b[0]);
}
delete life.floors; const floors = { ways: E, metres: METRES, at: storeys() }; g.floors(floors); console.log('heights for', floors.at.length, 'ways the map gives none for:', floors.at.map(([e, ...h]) => `${e} (${g.nx[g.a[e]].toFixed(1)}, ${g.nz[g.a[e]].toFixed(1)}) ${h[0]} → ${h.at(-1)}`).join(', '));

// ---- 1. every way that is neither road nor stairs: heights every 10 cm, along and across -------------------------------------------------------------
/** Metres. A step within 10 cm and one within 30 cm; rise over 60 cm, over 3 m and from side to side. HALF: from the middle of the chair to a large wheel; RADIUS: room it needs. */
const D = 0.1, HALF = 0.281, REACH = 4.2, RADIUS = 0.43, LIMIT = { step: 0.017, lip: 0.038, climb: 0.1, steady: 0.088, cross: 0.062 }, v = new G.Vector3();
/** From … to, metres right of the middle of the way, where the middle of a chair may be; null: nowhere. */
function lane(e) {
  const x0 = g.nx[g.a[e]], z0 = g.nz[g.a[e]], ux = g.ux[e], uz = g.uz[e], L = g.len[e], J = Math.ceil(Math.min(REACH, g.width[e] / 2 + 0.15) / D), N = Math.max(1, Math.round(L / D)), nj = 2 * J + 1, H = new Float32Array((N + 1) * nj), at = (i, j) => H[i * nj + j + J], deck = g.decks.has(e), K = Math.round(HALF / D);
  for (let j = -J; j <= J; j++) { let last = NaN; for (let i = 0; i <= N; i++) { const s = (i / N) * L, x = x0 + ux * s - uz * j * D, z = z0 + uz * s + ux * j * D; last = w.floorHeight(x, z, deck ? g.deck(e, 1, s) + 0.5 : Number.isNaN(last) ? w.groundHeight(x, z) + 2.2 : last + 0.35); H[i * nj + j + J] = last; } }
  const six = Math.min(N, 6), thirty = Math.min(N, 30), l6 = (six / N) * L, l30 = (thirty / N) * L, short = L < 1.5 ? 0.12 : LIMIT.steady, fine = (j) => {
    for (let q = -K; q <= K; q++) for (let i = 0; i < N; i++) if (Math.abs(at(i + 1, j + q) - at(i, j + q)) > LIMIT.step || (i + 3 <= N && Math.abs(at(i + 3, j + q) - at(i, j + q)) > LIMIT.lip)) return false;
    for (let i = 0; i <= N; i++) if (Math.abs(at(i, j + K) - at(i, j - K)) / (2 * K * D) > LIMIT.cross || (i + six <= N && Math.abs(at(i + six, j) - at(i, j)) / l6 > (L < 0.5 ? 0.2 : LIMIT.climb)) || (i + thirty <= N && Math.abs(at(i + thirty, j) - at(i, j)) / l30 > short)) return false;
    for (let i = 0; i <= N; i += 3) { const s = (i / N) * L; v.set(x0 + ux * s - uz * j * D, at(i, j) + 0.02, z0 + uz * s + ux * j * D); const { x, z } = v; if (w.resolveCapsule(v, RADIUS, 1.35) && Math.hypot(v.x - x, v.z - z) > 0.02) return false; }
    for (let i = 0; i <= N; i += 2) for (const o of [-0.32, 0, 0.32]) { const s = (i / N) * L, u = j * D + o; if (soft.has(w.surfaceAt(x0 + ux * s - uz * u, z0 + uz * s + ux * u))) return false; } return true;
  };
  let best = null, from = NaN; for (let j = -J + K + 1; j <= J - K; j++) { const ok = j <= J - K - 1 && fine(j); if (ok) { if (from !== from) from = j; } else if (from === from) { if (!best || j - 1 - from > best[1] - best[0]) best = [from, j - 1]; from = NaN; } } return best && best.map((j) => +(j * D).toFixed(2));   // the widest strip
}
const all = Array.from({ length: E }, (_, e) => (g.road[e] || g.steps[e] ? null : lane(e))), struck = new Set(), metres = (f) => { let m = 0; for (let e = 0; e < E; e++) if (f(e)) m += g.len[e]; return Math.round(m); };
console.log('looked at', metres((e) => !g.road[e] && !g.steps[e]), 'm of ways, wheels could stand on', metres((e) => all[e]), 'm');

// ---- 2. what hangs together, corners included ----------------------------------------------------------------------------------------------------------
/** As walkGraph.ts reads them: two characters a way. */
const code = (u) => String.fromCharCode(80 + Math.round(10 * Math.max(-REACH, Math.min(REACH, u)))), pack = (on) => ({ ways: E, metres: Math.round(g.len.slice(0, E).reduce((a, b) => a + b, 0) * 10) / 10, lanes: all.map((l, e) => (on(e) ? code(l[0]) + code(l[1]) : '  ')).join('') });
const crew = (n, dress) => { const sim = new G.Sim(anim, n, { visible: () => true, dress, vanish: (a) => sim.remove(a) }); sim.agents.forEach((a, i) => { a.row = i; }); sim.graph = g; sim.world = w; sim.wheels = new G.Wheels(sim); return sim; };
const near = Array.from({ length: g.nx.length }, () => []); for (let e = 0; e < E; e++) { near[g.a[e]].push(e); near[g.b[e]].push(e); }
function together() {
  const on = all.map((l, e) => !!l && !struck.has(e)), sim = crew(4, () => true), a = sim.agents[0], go = new Map(); a.chair = new G.Chair(0.5); a.dist = 20; g.level(pack((e) => on[e]));
  for (let e = 0; e < E; e++) if (on[e]) for (const dir of [1, -1]) { const n = g.end(e, dir); go.set(dir * (e + 1), near[n].filter((q) => q !== e && on[q]).map((q) => (g.a[q] === n ? 1 : -1) * (q + 1)).filter((t) => [0.35, 0.6, 0.95].every((side) => { a.lane = side; a.edge = e; a.dir = dir; return sim.rounds(a, e, dir, t); }))); }
  for (let again = true; again; ) { again = false; for (let e = 0; e < E; e++) if (on[e] && g.len[e] < 8 && [1, -1].some((d) => (g.ends[g.end(e, d)] || 1) === 1 && !go.get(d * (e + 1)).some((t) => on[Math.abs(t) - 1]))) { on[e] = false; again = true; } }   // a blind end that short is no use to anybody
  const link = Array.from({ length: E }, () => new Set()); for (const [k, l] of go) for (const t of l) { const e = Math.abs(k) - 1, q = Math.abs(t) - 1; if (on[e] && on[q]) { link[e].add(q); link[q].add(e); } }
  const seen = new Set(), sizes = []; for (let e = 0; e < E; e++) if (on[e] && !seen.has(e)) { const part = [e]; seen.add(e); for (const q of part) for (const t of link[q]) if (!seen.has(t)) { seen.add(t); part.push(t); } const m = part.reduce((s, q) => s + g.len[q], 0); if (m < LEAST) for (const q of part) on[q] = false; else sizes.push(Math.round(m)); }
  console.log('ways', metres((e) => on[e]), 'm in', sizes.length, 'parts', sizes.sort((a, b) => b - a).slice(0, 8).join(' ')); return pack((e) => on[e]);
}

// ---- 3. out and about: 24 of them for a while; ways with a fault that their drivers would feel are struck out --------------------------------------------
function drive(minutes, chairs = 24, dt = 1 / 30) {
  const sim = crew(chairs * 2 + 20, (a, x, z, as) => { a.gender = sim.rnd() < 0.5 ? 'm' : 'f'; a.scale = as === 'chair' ? 1 : 0.94 + sim.rnd() * 0.12; a.runner = false; return (a.dressed = true); }), W = sim.wheels, body = Object.fromEntries(['m', 'f'].map((q) => { const sk = new G.Skeleton(anim, q); return [q, [new G.Limbs(anim, q, sk), new G.Pose()]]; }));
  W.fit = (a, c) => { const [l, p] = body[a.gender]; G.sample(anim, anim.clip(a.gender, 'sit'), 0.5, p); c.fit(l, p, a.scale); }; W.out.length = 0; for (let i = 0; i < chairs; i++) W.out.push(null); W.most = chairs;
  const player = { position: { x: 5000, y: 0, z: 0 }, velocity: { x: 0, y: 0, z: 0 }, heading: 0, mode: 'walk', grounded: true }, env = { rain: 0, night: 0, weather: 'clear', snowfall: 0, hour: 12, wetness: 0 }, ways = []; let sum = 0; for (let e = 0; e < E; e++) if (g.lane(e, 1) && g.len[e] > 4) ways.push([(sum += g.len[e]), e]); if (!ways.length) return { found: 0, line: 'no ways' };
  const F = new Map(), fault = (e, kind, bad) => { const k = `${kind} ${e}`, q = F.get(k) ?? { e, kind, n: 0, worst: 0 }; q.n++; q.worst = Math.max(q.worst, bad); F.set(k, q); }, mem = new Map(), WHEELS = [[HALF, 0], [-HALF, 0], [0.207, 0.3], [-0.207, 0.3]], T = { way: 0, up: 0, side: 0 };
  for (let i = 0, n = Math.round((minutes * 60) / dt); i < n; i++) {
    if (i % 15 === 0) { W.tidy(); let out = W.out.filter(Boolean).length; for (let k = 0; k < 6 && out < chairs; k++) { const x = sim.rnd() * sum, e = ways.find((l) => l[0] >= x)[1]; sim.newest.length = 0; if (sim.spawnWheels(e, sim.rnd() < 0.5 ? 1 : -1, 1.5 + sim.rnd() * (g.len[e] - 3), sim.rnd() < 0.4)) out++; for (const a of sim.newest) Object.defineProperty(a, 'dist', { configurable: true, get: () => 20, set() {} }); } } sim.step(dt, player, env);
    for (const a of W.out) {
      if (!a?.alive || !a.chair || a.gone) continue; const c = a.chair, s = Math.sin(a.yaw), k = Math.cos(a.yaw), H = WHEELS.map(([l, f]) => w.floorHeight(a.x + k * l + s * f, a.z - s * l + k * f, a.y + 0.45)); let m = mem.get(a); if (m?.stay !== a.stay) m = null; const d = m ? Math.hypot(a.x - m.x, a.z - m.z) : 0; T.way += d; T.up = Math.max(T.up, Math.abs(c.up)); T.side = Math.max(T.side, Math.abs(c.side));
      if (m) H.forEach((h, q) => { const j = Math.abs(h - m.H[q]); if (j > 0.012 + 0.11 * d + (c.doing === 'spin' ? 0.012 : 0)) fault(a.edge, 'step', j); }); if (Math.abs(c.up) > 0.105) fault(a.edge, 'climb', Math.abs(c.up)); if (Math.abs(c.side) > 0.08) fault(a.edge, 'cross', Math.abs(c.side));
      if (i % 5 === 0) { v.set(a.x + s * 0.06, a.y + 0.03, a.z + k * 0.06); const { x, z } = v; if (w.resolveCapsule(v, 0.38, 1.3)) fault(a.edge, 'wall', Math.hypot(v.x - x, v.z - z)); for (const [l, f] of WHEELS) { const on = (l) => soft.has(w.surfaceAt(a.x + k * l + s * f, a.z - s * l + k * f)); if (on(l) && on(l - Math.sign(l) * 0.09)) fault(a.edge, 'soft', 1); } }
      if (a.goal < 0) sim.remove(a); else mem.set(a, { stay: a.stay, x: a.x, z: a.z, H });
    }
  }
  const before = struck.size; for (const q of F.values()) if ((q.kind === 'climb' && q.n > 1) || (q.kind === 'cross' && q.n > 3) || (q.kind === 'step' && q.worst > 0.025) || (q.kind === 'wall' && q.worst > 0.035) || (q.kind === 'soft' && q.n > 30)) struck.add(q.e);
  return { found: struck.size - before, line: `${(T.way / 1000).toFixed(1)} km driven, steepest ${(T.up * 100).toFixed(1)} %, most to the side ${(T.side * 100).toFixed(1)} %, struck out ${struck.size - before} ways${struck.size > before ? ': ' + [...F.values()].filter((q) => struck.has(q.e)).map((q) => `${q.kind} ${q.e} ${q.n}× ${q.worst.toFixed(3)}`).slice(0, 6).join(', ') : ''}` };
}
let out = null; for (let i = 0; i < ROUNDS; i++) { out = together(); g.level(out); const r = drive(MINUTES); console.log(`round ${i + 1}:`, r.line); if (!r.found) break; if (i === ROUNDS - 1) out = together(); }
if (OUT) writeFileSync(OUT, JSON.stringify(out)); else { life.floors = floors; life.wheels = out; writeFileSync(join(root, LIFE), JSON.stringify(life)); } console.log('→', OUT || LIFE, JSON.stringify(out).length, 'characters'); process.exit(0);
