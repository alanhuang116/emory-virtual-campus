// Backs. Thin parts of a model (the edge of a canopy, a bracket, a coping) are often a single sheet of faces, and the game draws faces from the front only: from behind one looks through them.
// tools/buildings/peep.py finds the triangles whose backs a visitor meets and lists them in .cache/buildings/backs/<slug>.json:
//   { slug, size, mtimeMs, level: 0, tris }      size and date of the model it was made for; numbers of triangles in the order of idx0
// tools/buildings/above.py finds those that a drone meets, in all three levels: .cache/buildings/backs/air/<slug>.json
//   { slug, size, mtimeMs, levels: { 0: tris, 1: tris, 2: tris } }
// Each level gets a second copy of its marked faces, turned round. The shadow level and the collider stay as they are.
import { existsSync, readFileSync, statSync } from 'node:fs';

/** The list of a model (what statSync says about its file): { tris, key }, { old: true } when it was made for another version of the model, null when there is nothing to do. */
export function listOf(file, model) {
  if (!existsSync(file)) return null;
  try {
    const b = JSON.parse(readFileSync(file, 'utf8')), s = statSync(file); if (b.size !== model.size || Math.abs(b.mtimeMs - model.mtimeMs) > 2 || b.level !== 0 || !Array.isArray(b.tris)) return { old: true };
    return b.tris.length ? { tris: b.tris, key: `${s.mtimeMs}|${s.size}` } : null;
  } catch { return { old: true }; }
}

/** The marks of a model for the look from the air: { levels, key }, { old: true } when they were made for another version of the model, null when there are none. */
export function airOf(file, model) {
  if (!existsSync(file)) return null;
  try { const b = JSON.parse(readFileSync(file, 'utf8')), s = statSync(file); return b.size !== model.size || Math.abs(b.mtimeMs - model.mtimeMs) > 2 ? { old: true } : { levels: b.levels, key: `${s.mtimeMs}|${s.size}` }; } catch { return { old: true }; }
}

/** Both lists as one: { 0: numbers of triangles, 1: …, 2: … }, undefined when nothing is marked. */
export function together(list, air) { const o = { 0: [...new Set([...(list?.tris ?? []), ...(air?.levels?.[0] ?? [])])], 1: air?.levels?.[1] ?? [], 2: air?.levels?.[2] ?? [] }; return o[0].length + o[1].length + o[2].length ? o : undefined; }

// Nobody lays tiles on the under side of a roof: the back of a roof covering takes what the building has under its eaves at that place (a red patch in a white soffit would strike the eye more than the hole).
const M = JSON.parse(readFileSync(new URL('../materials.json', import.meta.url), 'utf8')), named = (r) => new Set(M.filter((m) => r.test(m.name)).map((m) => m.id)), ROOF = named(/^roof_(tile|shingle|slate|membrane|gravel|capsheet|epdm|tpo|walkpad|sedum)/), SOFFIT = named(/^(paint|stucco|concrete|cast_stone|plaster|wood|siding|metal_panel|limestone|marble)/);
const CELL = 2, FLAT = 0.004, BACK = 3 / 512; // metres: cells of the search, what counts as the same plane, how far a copy steps back (three steps of the vertex lattice)

/** Area that two triangles of one plane share; both as [x, y] corners, the second one runs anticlockwise. */
function shared(a, b) {
  let P = a; for (let k = 0; k < 3 && P.length > 2; k++) {
    const p = b[k], q = b[(k + 1) % 3], side = ([x, y]) => (q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0]), out = [];
    P.forEach((c, i) => { const d = P[(i + 1) % P.length], s = side(c), t = side(d); if (s >= 0) out.push(c); if ((s > 0 && t < 0) || (s < 0 && t > 0)) out.push([c[0] + ((d[0] - c[0]) * s) / (s - t), c[1] + ((d[1] - c[1]) * s) / (s - t)]); }); P = out;
  }
  let s = 0; for (let i = 0; i < P.length; i++) { const p = P[i], q = P[(i + 1) % P.length]; s += p[0] * q[1] - p[1] * q[0]; } return Math.abs(s) / 2;
}

/**
 * The arrays of a level ({ pos, nrm, uv, em, all }) with turned copies of the listed triangles behind everything else.
 * first = where the copies begin in `all`; from = the triangle each of them was made of. Same place, texture, material, tint and shade (roof coverings: those of the nearest soffit); normal and order of the corners turned round.
 * No two faces that look the same way may lie in one place, or they flicker: a copy that such faces cover already is left out (had), one that they cover in part steps back behind them (moved).
 */
export function double(r, tris) {
  const { pos, all } = r, n = all.length / 3, corner = (t, k) => { const v = all[t * 3 + k] * 3; return [pos[v], pos[v + 1], pos[v + 2]]; };
  const plane = (A) => { const e = [0, 1, 2].map((k) => A[1][k] - A[0][k]), f = [0, 1, 2].map((k) => A[2][k] - A[0][k]), c = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]], l = Math.hypot(...c); return { n: c.map((x) => x / (l || 1)), area: l / 2 }; };
  const want = [...new Set(tris)].filter((t) => Number.isInteger(t) && t >= 0 && t < n).sort((a, b) => a - b), mine = want.map((t) => { const A = [0, 1, 2].map((k) => corner(t, k)); return { t, A, ...plane(A) }; }).filter((q) => q.area > 1e-8);
  // only faces that look the way a copy will look can lie in its place
  const turn = (v, s) => v.map((x) => Math.round(x * s * 12)), ways = new Set(); for (const q of mine) { const [a, b, c] = turn(q.n, -1); for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (let k = -1; k < 2; k++) ways.add(`${a + i},${b + j},${c + k}`); }
  const cells = new Map(), each = (A, f) => { const lo = [0, 1, 2].map((k) => Math.floor((Math.min(A[0][k], A[1][k], A[2][k]) - 0.01) / CELL)), hi = [0, 1, 2].map((k) => Math.floor((Math.max(A[0][k], A[1][k], A[2][k]) + 0.01) / CELL)); for (let x = lo[0]; x <= hi[0]; x++) for (let y = lo[1]; y <= hi[1]; y++) for (let z = lo[2]; z <= hi[2]; z++) f(`${x},${y},${z}`); };
  const put = (q) => each(q.A, (c) => { const l = cells.get(c); l ? l.push(q) : cells.set(c, [q]); }); for (let t = 0; t < n; t++) { const A = [0, 1, 2].map((k) => corner(t, k)), p = plane(A); if (p.area > 1e-8 && ways.has(turn(p.n, 1).join())) put({ A, ...p }); }
  const below = [], roof = (t) => ROOF.has(r.em[all[t * 3] * 4]); if (mine.some((q) => roof(q.t))) for (let t = 0; t < n; t++) { const v = all[t * 3]; if (!SOFFIT.has(r.em[v * 4])) continue; const A = [0, 1, 2].map((k) => corner(t, k)), p = plane(A); if (p.area > 0.03 && p.n[1] < -0.9) below.push({ v, area: p.area, lo: [0, 1, 2].map((k) => Math.min(A[0][k], A[1][k], A[2][k])), hi: [0, 1, 2].map((k) => Math.max(A[0][k], A[1][k], A[2][k])) }); }
  const big = below.reduce((a, b) => (!a || b.area > a.area ? b : a), null), soffit = (q) => { const c = [0, 1, 2].map((k) => (q.A[0][k] + q.A[1][k] + q.A[2][k]) / 3); let best = big, least = 6; for (const b of below) { const d = Math.hypot(...[0, 1, 2].map((k) => Math.max(b.lo[k] - c[k], 0, c[k] - b.hi[k]))) - Math.min(b.area, 2) * 0.05; if (d < least) { least = d; best = b; } } return best ? best.v : -1; };
  const add = [], share = new Map(), from = [], idx = []; let had = 0, moved = 0;
  for (const q of mine) {
    const d = q.n[0] * q.A[0][0] + q.n[1] * q.A[0][1] + q.n[2] * q.A[0][2], near = new Set(); each(q.A, (c) => { for (const o of cells.get(c) ?? []) near.add(o); });
    const up = Math.abs(q.n[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0], u = [up[1] * q.n[2] - up[2] * q.n[1], up[2] * q.n[0] - up[0] * q.n[2], up[0] * q.n[1] - up[1] * q.n[0]], ul = Math.hypot(...u), U = u.map((x) => x / ul), V = [q.n[1] * U[2] - q.n[2] * U[1], q.n[2] * U[0] - q.n[0] * U[2], q.n[0] * U[1] - q.n[1] * U[0]], flat = (p) => [p[0] * U[0] + p[1] * U[1] + p[2] * U[2], p[0] * V[0] + p[1] * V[1] + p[2] * V[2]], T = q.A.map(flat); let cover = 0;
    for (const o of near) if (o.n[0] * q.n[0] + o.n[1] * q.n[1] + o.n[2] * q.n[2] < -0.98 && o.A.every((p) => Math.abs(p[0] * q.n[0] + p[1] * q.n[1] + p[2] * q.n[2] - d) < FLAT)) cover += shared(T, [o.A[0], o.A[2], o.A[1]].map(flat));   // it looks the other way: turned round it runs anticlockwise here
    if (cover > 0.98 * q.area) { had++; continue; } const step = cover > 0.01 * q.area, skin = roof(q.t) ? soffit(q) : -1; if (step) moved++;
    const v = [0, 2, 1].map((k) => { const old = all[q.t * 3 + k]; if (step) { add.push([old, q.n, skin]); return add.length - 1; } const key = `${old}|${skin}`; let w = share.get(key); if (w === undefined) { share.set(key, (w = add.length)); add.push([old, null, skin]); } return w; });   // neighbours stay joined, a pane of glass stays one pane
    idx.push(...v); from.push(q.t); if (!step) put({ A: [q.A[0], q.A[2], q.A[1]], n: q.n.map((x) => -x), area: q.area });
  }
  const m = pos.length / 3, grow = (a, c) => { const b = new a.constructor(a.length + add.length * c); b.set(a); add.forEach(([v], i) => b.set(a.subarray(v * c, v * c + c), a.length + i * c)); return b; };
  const o = { pos: grow(pos, 3), nrm: grow(r.nrm, 3), uv: grow(r.uv, 2), em: grow(r.em, 4), all: new Uint32Array(all.length + idx.length), first: all.length, from, had, moved };
  o.all.set(all); idx.forEach((v, i) => (o.all[all.length + i] = m + v)); add.forEach(([, s, skin], i) => { if (skin >= 0) o.em.set(r.em.subarray(skin * 4, skin * 4 + 4), (m + i) * 4); for (let k = 0; k < 3; k++) { const at = (m + i) * 3 + k; o.nrm[at] = -o.nrm[at]; if (s) o.pos[at] += s[k] * BACK; } }); return o;
}
