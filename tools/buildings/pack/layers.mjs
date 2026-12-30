// Faces of different materials that lie in one plane (a landing on the brick base of a porch, a lit ceiling under a slab) flicker: the card draws now the one, now the other, in stripes that move as one walks.
// Of each such pair the upper part steps forward by 4 to 6 mm; what it lies on then closes the gap below its border. Where that would open a gap, the covered part goes back instead; where both would, everything stays as it is.
// Whatever of the same material hangs on a part goes with it. A step never lands on a third face and never passes one, and rays past every border make sure that one does not look into the hollow house.
// From afar the card tells depths apart less well (24 bits: half a centimetre at 100 m, two at 200 m): the steps of the middle level are four times as wide, those of the far one eight times, and there a slit at a border is thinner than a pixel.
// No triangle is added or left out: lists of triangles (backs.mjs) stay valid. Collision and shadows have arrays of their own and do not change.
import { readFileSync } from 'node:fs';

const M = JSON.parse(readFileSync(new URL('../materials.json', import.meta.url), 'utf8')), named = (r) => new Set(M.filter((m) => r.test(m.name)).map((m) => m.id));
const FLOOR = named(/^(step_|paver|walk_|flag|slate_paving|wood_deck)/), WALL = named(/^(brick|stucco|siding|paint|precast|metal_|marble_|limestone_|granite_ashlar|concrete_|cast_stone|wood_)/), LIT = named(/_lit$/);
const CELL = 1.5, FLAT = 0.0022, STEP = 1 / 512, SAME = 24, LEAST = 5e-4, BACK = [3, 2, 4, 5], AHEAD = [3, 2]; // metres; SAME: difference of tint or shade that nobody sees; BACK, AHEAD: steps to try, in units

/** @param r arrays of one level ({ pos, em, all }), changed in place; skip = materials that are drawn elsewhere (see-through glass, water). look_only = count, change nothing. wide = 1 for the near level, 4 and 8 for the others.
 *  @returns { pairs, area (m2 in one plane before), faces (that stepped), left (parts that stayed), slit (metres of border that came open) } */
export function apart(r, skip, look_only, wide = 1) {
  const UNIT = STEP * wide, NEAR = 0.02 * wide, FREE = 0.0018 * wide;
  const { pos, em, all } = r, n = all.length / 3, N = new Float64Array(n * 3), D = new Float64Array(n), A = new Float64Array(n), P = (t, k, c) => pos[all[t * 3 + k] * 3 + c], cells = new Map(), look = new Uint32Array(n);
  for (let t = 0; t < n; t++) {
    const v = all[t * 3] * 4; look[t] = em[v] << 16 | em[v + 1] << 8 | em[v + 2]; if (skip.has(em[v])) continue;
    const e = [0, 1, 2].map((c) => P(t, 1, c) - P(t, 0, c)), f = [0, 1, 2].map((c) => P(t, 2, c) - P(t, 0, c)), x = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]], l = Math.hypot(...x); if (l < 1e-6) continue; A[t] = l / 2; for (let c = 0; c < 3; c++) N[t * 3 + c] = x[c] / l; D[t] = N[t * 3] * P(t, 0, 0) + N[t * 3 + 1] * P(t, 0, 1) + N[t * 3 + 2] * P(t, 0, 2);
    if (A[t] < LEAST) continue; const lo = [0, 1, 2].map((c) => Math.floor((Math.min(P(t, 0, c), P(t, 1, c), P(t, 2, c)) - NEAR) / CELL)), hi = [0, 1, 2].map((c) => Math.floor((Math.max(P(t, 0, c), P(t, 1, c), P(t, 2, c)) + NEAR) / CELL)), reach = CELL * 0.5 * (Math.abs(N[t * 3]) + Math.abs(N[t * 3 + 1]) + Math.abs(N[t * 3 + 2])) + NEAR;
    for (let i = lo[0]; i <= hi[0]; i++) for (let j = lo[1]; j <= hi[1]; j++) for (let k = lo[2]; k <= hi[2]; k++) { if (Math.abs((i + 0.5) * CELL * N[t * 3] + (j + 0.5) * CELL * N[t * 3 + 1] + (k + 0.5) * CELL * N[t * 3 + 2] - D[t]) > reach) continue; const key = ((i + 8192) * 16384 + k + 8192) * 2048 + j + 1024, c = cells.get(key); c ? c.push(t) : cells.set(key, [t]); }
  }
  const differ = (a, b) => { const p = look[a], q = look[b]; return p >> 16 !== q >> 16 || Math.abs((p >> 8 & 255) - (q >> 8 & 255)) >= SAME || Math.abs((p & 255) - (q & 255)) >= SAME; }, along = (a, b) => N[a * 3] * N[b * 3] + N[a * 3 + 1] * N[b * 3 + 1] + N[a * 3 + 2] * N[b * 3 + 2];
  const behind = (a, b, k) => D[a] - (P(b, k, 0) * N[a * 3] + P(b, k, 1) * N[a * 3 + 1] + P(b, k, 2) * N[a * 3 + 2]), level = (a, b) => Math.abs(behind(a, b, 0)) <= FLAT && Math.abs(behind(a, b, 1)) <= FLAT && Math.abs(behind(a, b, 2)) <= FLAT;
  const pairs = [], close = [], done = new Set(); let area = 0;
  for (const l of cells.values()) for (let x = 0; x < l.length; x++) for (let y = x + 1; y < l.length; y++) { const a = l[x], b = l[y]; if (!differ(a, b) || along(a, b) < 0.9995) continue; const s = behind(a, b, 0); if (Math.abs(s) > NEAR) continue; const key = a * n + b; if (done.has(key)) continue; done.add(key); const m = shared(a, b); if (m <= LEAST) continue; if (level(a, b)) { pairs.push([a, b, m]); area += m; } else close.push([a, b, s]); }
  if (!pairs.length || look_only) return { pairs: pairs.length, area, faces: 0, left: 0, slit: 0 };
  function shared(a, b) {
    const g = [N[a * 3], N[a * 3 + 1], N[a * 3 + 2]], up = Math.abs(g[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0], u = [up[1] * g[2] - up[2] * g[1], up[2] * g[0] - up[0] * g[2], up[0] * g[1] - up[1] * g[0]], ul = Math.hypot(...u), U = u.map((v) => v / ul), V = [g[1] * U[2] - g[2] * U[1], g[2] * U[0] - g[0] * U[2], g[0] * U[1] - g[1] * U[0]], flat = (t) => [0, 1, 2].map((k) => [P(t, k, 0) * U[0] + P(t, k, 1) * U[1] + P(t, k, 2) * U[2], P(t, k, 0) * V[0] + P(t, k, 1) * V[1] + P(t, k, 2) * V[2]]);
    let q = flat(a); const c = flat(b); for (let k = 0; k < 3 && q.length > 2; k++) { const p = c[k], w = c[(k + 1) % 3], side = ([x, y]) => (w[0] - p[0]) * (y - p[1]) - (w[1] - p[1]) * (x - p[0]), o = []; for (let i = 0; i < q.length; i++) { const d = q[i], e = q[(i + 1) % q.length], s = side(d), t = side(e); if (s >= 0) o.push(d); if ((s > 0 && t < 0) || (s < 0 && t > 0)) o.push([d[0] + ((e[0] - d[0]) * s) / (s - t), d[1] + ((e[1] - d[1]) * s) / (s - t)]); } q = o; }
    let s = 0; for (let i = 0; i < q.length; i++) { const p = q[i], w = q[(i + 1) % q.length]; s += p[0] * w[1] - p[1] * w[0]; } return Math.abs(s) / 2;
  }
  // patches: faces of one look in one plane that hang together
  const spot = (t, k) => `${Math.round(P(t, k, 0) * 1024)},${Math.round(P(t, k, 1) * 1024)},${Math.round(P(t, k, 2) * 1024)}`, at = new Map(), up = Int32Array.from({ length: n }, (_, i) => i), find = (t) => { while (up[t] !== t) t = up[t] = up[up[t]]; return t; }, looks = new Set(pairs.flatMap(([a, b]) => [look[a], look[b]])), name = new Map();
  for (let t = 0; t < n; t++) if (A[t] > 0 && looks.has(look[t])) name.set(t, [spot(t, 0), spot(t, 1), spot(t, 2)]);
  for (let t = 0; t < n; t++) if (name.has(t)) for (let k = 0; k < 3; k++) { const key = `${name.get(t)[k]}|${look[t]}`, l = at.get(key); if (!l) { at.set(key, [t]); continue; } for (const o of l) if (along(o, t) > 0.9995 && level(o, t)) up[find(t)] = find(o); l.push(t); }
  // which one covers the other: what one walks on lies over what a wall is made of, a lit ceiling under the slab, otherwise the smaller part (a panel, a frame) lies on the larger one
  const size = new Map(), plane = (t) => `${look[t]}|${Math.round(N[t * 3] * 40)},${Math.round(N[t * 3 + 1] * 40)},${Math.round(N[t * 3 + 2] * 40)}|${Math.round(D[t] * 50)}`; for (let t = 0; t < n; t++) if (A[t] > 0 && looks.has(look[t])) size.set(plane(t), (size.get(plane(t)) ?? 0) + A[t]);
  const rank = (t) => { const m = look[t] >> 16, y = N[t * 3 + 1]; return y > 0.7 ? (FLOOR.has(m) ? 2 : WALL.has(m) ? 0 : 1) : LIT.has(m) ? 2 : 1; }, over = (a, b) => rank(a) - rank(b) || size.get(plane(b)) - size.get(plane(a)) || look[a] - look[b];   // > 0: a covers b
  const under = new Map(), covers = new Map(), put = (m, p, q) => { let s = m.get(p); if (!s) m.set(p, (s = new Set())); s.add(q); }; for (const [a, b] of pairs) { const [top, low] = over(a, b) > 0 ? [a, b] : [b, a], p = find(low), q = find(top); if (p === q || under.get(q)?.has(p)) continue; put(under, p, q); put(covers, q, p); }
  // what lies close behind (s > 0) or in front (s < 0) of each patch
  const room = new Map(), near = (p, q, s) => { let m = room.get(p); if (!m) room.set(p, (m = new Map())); const o = m.get(q); if (o === undefined || Math.abs(s) < Math.abs(o)) m.set(q, s); }; for (const [a, b, s] of close) { near(find(a), find(b), s); near(find(b), find(a), -s); }
  const deep = new Map(), depth = (p, way) => { if (deep.has(p)) return deep.get(p); if (way.includes(p)) return 0; let d = 0; for (const q of under.get(p) ?? []) d = Math.max(d, depth(q, [...way, p]) + 1); if (!way.length) deep.set(p, d); return d; }; for (const p of under.keys()) depth(p, []);
  const step = new Map(), of = (p) => step.get(p) ?? 0;   // units; > 0 back, < 0 forward
  const free = (p, o) => { for (const [q, s] of room.get(p) ?? []) { const w = s + (of(q) - o) * UNIT; if (s > 0 ? w < FREE : w > -FREE) return false; } return true; };
  // a patch that steps may open a gap at its border, through which one looks into the hollow house: rays past the border, slanting to the side of the gap, tell how many metres of it come open
  const list = new Map(), part = (p) => list.get(p) ?? [], corners = new Map(); for (let t = 0; t < n; t++) if (A[t] > 0 && looks.has(look[t])) { const p = find(t); if (under.has(p) || covers.has(p)) { const l = list.get(p); l ? l.push(t) : list.set(p, [t]); } }
  const ends = (p) => { let c = corners.get(p); if (c) return c; const V = new Set(), E = new Map(), g = part(p)[0]; for (const t of part(p)) for (let k = 0; k < 3; k++) { const a = name.get(t)[k], b = name.get(t)[(k + 1) % 3], e = a < b ? `${a}|${b}` : `${b}|${a}`; for (const f of at.get(`${a}|${look[t]}`) ?? []) for (let j = 0; j < 3; j++) if (name.get(f)[j] === a) V.add(all[f * 3 + j]); E.set(e, E.has(e) ? null : [t, k]); } corners.set(p, (c = { V: [...V], E: [...E.values()].filter(Boolean), g: [N[g * 3], N[g * 3 + 1], N[g * 3 + 2]] })); return c; };
  const go = (p, d) => { const { V, g } = ends(p); for (const v of V) for (let c = 0; c < 3; c++) pos[v * 3 + c] -= g[c] * d * UNIT; };
  const cast = (o, d, most) => {
    let best = most, last = NaN; const seen = new Set(); for (let u = 0; u <= most + 0.1; u += 0.12) {
      const w = Math.min(u, most), key = ((Math.floor((o[0] + d[0] * w) / CELL) + 8192) * 16384 + Math.floor((o[2] + d[2] * w) / CELL) + 8192) * 2048 + Math.floor((o[1] + d[1] * w) / CELL) + 1024; if (key === last) continue; last = key;
      for (const t of cells.get(key) ?? []) { if (seen.has(t)) continue; seen.add(t); if (N[t * 3] * d[0] + N[t * 3 + 1] * d[1] + N[t * 3 + 2] * d[2] > -1e-4) continue; const a = all[t * 3] * 3, b = all[t * 3 + 1] * 3, c = all[t * 3 + 2] * 3, e0 = pos[b] - pos[a], e1 = pos[b + 1] - pos[a + 1], e2 = pos[b + 2] - pos[a + 2], f0 = pos[c] - pos[a], f1 = pos[c + 1] - pos[a + 1], f2 = pos[c + 2] - pos[a + 2], h0 = d[1] * f2 - d[2] * f1, h1 = d[2] * f0 - d[0] * f2, h2 = d[0] * f1 - d[1] * f0, det = e0 * h0 + e1 * h1 + e2 * h2; if (Math.abs(det) < 1e-12) continue; const i = 1 / det, s0 = o[0] - pos[a], s1 = o[1] - pos[a + 1], s2 = o[2] - pos[a + 2], x = i * (s0 * h0 + s1 * h1 + s2 * h2); if (x < -1e-6 || x > 1 + 1e-6) continue; const q0 = s1 * e2 - s2 * e1, q1 = s2 * e0 - s0 * e2, q2 = s0 * e1 - s1 * e0, y = i * (d[0] * q0 + d[1] * q1 + d[2] * q2); if (y < -1e-6 || x + y > 1 + 1e-6) continue; const r = i * (f0 * q0 + f1 * q1 + f2 * q2); if (r > 1e-5 && r < best) best = r; }
    } return best;
  };
  const gap = (p, d, most) => {   // metres of border that come open when p steps by d units; stops counting beyond most
    if (wide > 1) return 0;
    const { E, g } = ends(p), side = d > 0 ? 1 : -1, tests = []; for (const [t, k] of E) { const a = all[t * 3 + k] * 3, b = all[t * 3 + ((k + 1) % 3)] * 3, u = [0, 1, 2].map((c) => pos[b + c] - pos[a + c]), l = Math.hypot(...u); if (l < 0.03) continue; const T = [u[1] * g[2] - u[2] * g[1], u[2] * g[0] - u[0] * g[2], u[0] * g[1] - u[1] * g[0]].map((x) => x / l), m = Math.max(1, Math.min(40, Math.round(l / 0.25))); for (let i = 0; i < m; i++) { const w = (i + 0.5) / m, q = [0, 1, 2].map((c) => pos[a + c] + u[c] * w); for (const th of [0.5, 0.87]) { const r = [0, 1, 2].map((c) => -g[c] * Math.sqrt(1 - th * th) + T[c] * th * side), o = q.map((x, c) => x - (g[c] * d * UNIT) / 2 - r[c] * 0.5), h = cast(o, r, 0.7); if (h > 0.45 && h < 0.56) tests.push([o, r, h, l / m, q]); } } }
    go(p, d); let open = 0, last = null; for (const [o, r, h, l, q] of tests) { if (q === last) continue; if (cast(o, r, 0.7) - h < 0.05) continue; if (d > 0 && cast(q.map((x, c) => x + g[c] * 0.01 - r[c] * 0.5), r, 0.7) > 0.6) continue; last = q; if ((open += l) > most) break; } go(p, -d); return open;
  };
  const worth = new Map(); for (const [a, b, m] of pairs) for (const p of new Set([find(a), find(b)])) worth.set(p, (worth.get(p) ?? 0) + m);
  let left = 0, faces = 0, slit = 0; const take = (p, o) => { go(p, o - of(p)); step.set(p, o); faces += part(p).length; };
  for (const p of [...under.keys()].sort((a, b) => deep.get(a) - deep.get(b))) {
    const tops = [...under.get(p)].filter((q) => of(p) - of(q) < 2); if (!tops.length) continue; const most = Math.min(3, 0.05 + (worth.get(p) ?? 0) * 0.3);   // a short slit is better than a large flickering floor
    // the upper parts come forward, if there is room and nothing comes open; otherwise the covered one goes back
    let open = 0; const ahead = []; for (const q of tops) { const o = AHEAD.map((k) => of(p) - k).find((o) => free(q, o) && [...(under.get(q) ?? [])].every((r) => o - of(r) >= 2)); if (o === undefined) { open = Infinity; break; } open += gap(q, o - of(q), most); ahead.push([q, o]); if (open > most) break; } if (open <= 0.02) { for (const [q, o] of ahead) take(q, o); continue; }
    const base = Math.max(...[...under.get(p)].map(of)); let best = null; for (const k of BACK) { const o = base + k; if (!free(p, o) || ![...(covers.get(p) ?? [])].every((q) => !step.has(q) || of(q) - o >= 2)) continue; const g = gap(p, o - of(p), Math.min(most, open)); if (!best || g < best[1]) best = [o, g]; if (g <= 0.02) break; }
    if (best && best[1] <= Math.min(most, open)) { take(p, best[0]); slit += best[1]; } else if (open <= most) { for (const [q, o] of ahead) take(q, o); slit += open; } else left++;
  }
  return { pairs: pairs.length, area, faces, left, slit };
}
