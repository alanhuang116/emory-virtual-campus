#!/usr/bin/env node
// Where the pictures of "the campus in pictures" are taken: a net along the real walks, so that one can go from picture to picture. render.mjs uses it.
//   node tools/views/net.mjs [--places 130]      draws the net into .cache/views/net.png
// Taken from what is there already: the walkways (nav.json), the described places, the four walks of the content and the outlines of the buildings. Nothing is placed by hand.
import { build } from 'esbuild'; import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'; import { dirname, resolve } from 'node:path'; import { pathToFileURL } from 'node:url';

const root = resolve(dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '../..').replace(/%20/g, ' '), json = (f) => JSON.parse(readFileSync(resolve(root, f), 'utf8'));
/** The rules of the map in the game: where one is set down to see a place, what counts as a walkway. */
async function rules() {
  const out = resolve(root, '.cache/views/rules.mjs'); mkdirSync(dirname(out), { recursive: true });
  await build({ stdin: { contents: "export * from './src/ui/graph.ts'; export * from './src/ui/geo.ts'; export { normalise } from './src/ui/content.ts';", resolveDir: root, loader: 'ts' }, bundle: true, format: 'esm', platform: 'node', logLevel: 'silent', outfile: out }); return import(`${pathToFileURL(out).href}?${Date.now()}`);
}
/** How gladly one walks there, per metre. A net along car lanes would show car lanes. */
const COST = { footway: 1, sidewalk: 1.05, crossing: 1.05, path: 1.05, plaza: 1, steps: 1.2, road: 2.6 };
/** Metres from one picture to the next: close together between the Quadrangle and Asbury Circle, where everything is near and people look around most, wide along the streets. All of them are stretched alike until the number is right. */
const HEART = [[-40, 20], [60, -10], [40, -185]], NEAR = 14, WIDE = 90;
/** Metres from the way along which most people come: from the Quadrangle to Asbury Circle. */
export const aside = (x, z) => { let d = Infinity; for (let i = 0; i + 1 < HEART.length; i++) { const [ax, az] = HEART[i], dx = HEART[i + 1][0] - ax, dz = HEART[i + 1][1] - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz))); d = Math.min(d, Math.hypot(ax + dx * t - x, az + dz * t - z)); } return d; };
const apart = (x, z) => NEAR + (WIDE - NEAR) * Math.max(0, Math.min(1, (aside(x, z) - 40) / 380)) ** 1.25;

/** `count`: how many places there may be, the start not counted. `start`: where the picture of the start was taken; it belongs to the net. */
export async function net(count, start) {
  const list = await lay(count, start, []), more = list.unseen; if (!more.length) return list; for (const q of more) console.log(`one more place for ${q.house}`); return lay(count, start, more);
}
/** `more`: spots from which one sees a house that the net would pass by. */
async function lay(count, start, more) {
  const { WalkGraph, Atlas, normalise, crosses, inside, distanceTo } = await rules(), nav = json('public/assets/world/nav.json'), map = json('public/assets/world/map.json'), read = (n) => json(`data/content/${n}.json`);
  const content = normalise({ places: read('places'), routes: read('routes'), sources: read('sources'), art: read('art') }), atlas = await Atlas.load({ json: async () => map }, content), graph = new WalkGraph(nav);

  // ---- the walkways as a graph; every place one wants to see gets a point of its own on them
  const X = nav.nodes.map((n) => n[0]), Z = nav.nodes.map((n) => n[1]), raw = nav.edges.filter((e) => nav.kinds[e[3]] !== 'indoor'), cuts = new Map();
  const walls = atlas.buildings.filter((b) => b.h > 2.5), main = biggest(X.length, raw);
  // The rule of the map wants a walkway close by. A greenhouse behind a parking lot has none, nor has a hospital between two streets: there one looks from the nearest way of any kind.
  /** How well a thing is seen from there, 0 to 1: how much of it nothing stands before, and how large it is. `box`: x0, z0, x1, z1. */
  const seen = (px, pz, { box: [x0, z0, x1, z1] }) => {
    const d = Math.hypot(Math.max(x0 - px, 0, px - x1), Math.max(z0 - pz, 0, pz - z1)); if (d > 95) return 0; const own = (w) => (w.box[0] + w.box[2]) / 2 > x0 - 3 && (w.box[0] + w.box[2]) / 2 < x1 + 3 && -(w.box[1] + w.box[3]) / 2 > z0 - 3 && -(w.box[1] + w.box[3]) / 2 < z1 + 3, l = walls.filter((w) => !own(w) && w.box[0] < Math.max(px, x1) && w.box[2] > Math.min(px, x0) && -w.box[3] < Math.max(pz, z1) && -w.box[1] > Math.min(pz, z0));
    let free = 0; for (const [u, v] of [[0.5, 0.5], [0.15, 0.15], [0.85, 0.15], [0.15, 0.85], [0.85, 0.85]]) if (!l.some((w) => crosses(w.ring, px, -pz, x0 + (x1 - x0) * u, -(z0 + (z1 - z0) * v)))) free += 0.2; return free * Math.min(1, Math.max(x1 - x0, z1 - z0) / Math.max(8, d) / 0.7) * (d < 5 ? 0.6 : 1);
  };
  /** The best spot on any way to see it from: { x, z, heading }. */
  const outlook = (t) => {
    const [x0, z0, x1, z1] = t.box, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, ideal = Math.min(38, Math.max(12, Math.max(x1 - x0, z1 - z0) * 0.55)); let best = null; for (const [a, b, , k] of raw) {
      if (main[a] !== 0 || nav.kinds[k] === 'steps') continue; const l = Math.hypot(X[b] - X[a], Z[b] - Z[a]), n = Math.max(1, Math.round(l / 3)); for (let i = 0; i <= n; i++) { const x = X[a] + ((X[b] - X[a]) * i) / n, z = Z[a] + ((Z[b] - Z[a]) * i) / n, d = Math.hypot(Math.max(x0 - x, 0, x - x1), Math.max(z0 - z, 0, z - z1)); if (d > 90 || d < 4) continue; const s = seen(x, z, t) * 100 - Math.abs(d - ideal) - (nav.kinds[k] === 'road' ? 8 : 0); if ((!best || s > best.s) && !walls.some((w) => x > w.box[0] - 2 && x < w.box[2] + 2 && -z > w.box[1] - 2 && -z < w.box[3] + 2 && distanceTo(w.ring, x, -z) < 2)) best = { s, x, z }; } }
    return best && best.s > 5 ? { x: best.x, z: best.z, heading: (Math.atan2((t.x ?? cx) - best.x, best.z - (t.z ?? cz)) * 180) / Math.PI } : null;
  };
  const want = [{ id: 'start', x: start.x, z: start.z, w: 9 }]; for (const p of content.places) { const v = atlas.vantage(atlas.spot(p), graph); if (v) want.push({ id: p.id, x: v.x, z: -v.y, w: 2 + p.weight, heading: v.heading }); else { const o = atlas.spot(p).building, b = (o ? [o] : walls.filter((w) => distanceTo(w.ring, p.x, p.y) < 12)).map((w) => w.box), s = outlook({ x: p.x, z: -p.y, box: [Math.min(p.x - 9, ...b.map((v) => v[0])), Math.min(-p.y - 9, ...b.map((v) => -v[3])), Math.max(p.x + 9, ...b.map((v) => v[2])), Math.max(9 - p.y, ...b.map((v) => -v[1]))] }); if (s) want.push({ id: p.id, w: 2 + p.weight, any: true, ...s }); else console.log(`no view of ${p.id}`); } }
  want.push(...more); for (const q of want) {
    let best = null; raw.forEach(([a, b, , k], i) => { if (main[a] !== 0 || (nav.kinds[k] === 'road' && q.id !== 'start' && !q.any)) return; const dx = X[b] - X[a], dz = Z[b] - Z[a], l = dx * dx + dz * dz, t = l ? Math.max(0, Math.min(1, ((q.x - X[a]) * dx + (q.z - Z[a]) * dz) / l)) : 0, d = Math.hypot(X[a] + dx * t - q.x, Z[a] + dz * t - q.z); if (!best || d < best.d) best = { i, t, d }; });
    q.node = X.length; const e = raw[best.i]; X.push(X[e[0]] + (X[e[1]] - X[e[0]]) * best.t); Z.push(Z[e[0]] + (Z[e[1]] - Z[e[0]]) * best.t); if (!cuts.has(best.i)) cuts.set(best.i, []); cuts.get(best.i).push([best.t, q.node]);
  }
  const links = Array.from(X, () => []), join = (a, b, k) => { const l = Math.hypot(X[a] - X[b], Z[a] - Z[b]); links[a].push([b, l, l * (COST[nav.kinds[k]] ?? 1.1)]); links[b].push([a, l, l * (COST[nav.kinds[k]] ?? 1.1)]); };
  raw.forEach(([a, b, , k], i) => { let from = a; for (const [, n] of (cuts.get(i) ?? []).sort((p, q) => p[0] - q[0])) { join(from, n, k); from = n; } join(from, b, k); });

  // ---- the walks of the content, then the shortest way from every other place to what is there already; what is used once costs less the next time
  const used = new Set(), key = (a, b) => (a < b ? `${a}:${b}` : `${b}:${a}`), on = new Set();
  /** Shortest way from any of `from` to `to`, as nodes. */
  const way = (from, to, share = 0.6) => { const g = new Map(), back = new Map(), heap = new Heap(); for (const n of from) { g.set(n, 0); heap.push(n, 0); } for (;;) { const top = heap.pop(); if (!top) return null; const [n, c] = top; if (c > g.get(n)) continue; if (n === to) { const l = [n]; let q = n; while (back.has(q)) l.push((q = back.get(q))); return { nodes: l.reverse(), cost: c }; } for (const [m, , cost] of links[n]) { const v = c + cost * (used.has(key(n, m)) ? share : 1); if (v < (g.get(m) ?? Infinity)) { g.set(m, v); back.set(m, n); heap.push(m, v); } } } };
  const take = (w) => { if (!w) return; w.nodes.forEach((n, i) => { on.add(n); if (i) used.add(key(n, w.nodes[i - 1])); }); }, at = new Map(want.map((q) => [q.id, q.node]));
  take(way([at.get('start')], at.get('quadrangle'))); for (const r of content.walks) for (let i = 1; i < r.stops.length; i++) { const a = at.get(r.stops[i - 1].placeId), b = at.get(r.stops[i].placeId); if (a !== undefined && b !== undefined) take(way([a], b)); }
  const rest = want.filter((q) => !on.has(q.node)); while (rest.length) { let best = null; for (const q of rest) { const w = way(on, q.node); if (w && (!best || w.cost < best.w.cost)) best = { q, w }; } if (!best) break; take(best.w); rest.splice(rest.indexOf(best.q), 1); }
  // Nobody likes to go back the way he came: where two places are near each other but far apart in the net, the way between them is added.
  const near = want.flatMap((a) => want.filter((b) => a.node < b.node && Math.hypot(X[a.node] - X[b.node], Z[a.node] - Z[b.node]) < 170).map((b) => ({ a: a.node, b: b.node, w: way([a.node], b.node, 1) }))).filter((q) => q.w);
  for (let round = 0; round < 40; round++) { let best = null; for (const q of near) { const d = within(q.a, q.b), k = d / q.w.cost; if (d > q.w.cost * 1.7 + 25 && (!best || k > best.k)) best = { k, w: q.w }; } if (!best) break; take(best.w); }
  function within(a, b) { const g = new Map([[a, 0]]), heap = new Heap(); heap.push(a, 0); for (;;) { const top = heap.pop(); if (!top) return Infinity; const [n, c] = top; if (n === b) return c; if (c > g.get(n)) continue; for (const [m, , cost] of links[n]) if (used.has(key(n, m)) && c + cost < (g.get(m) ?? Infinity)) { g.set(m, c + cost); heap.push(m, c + cost); } } }

  // ---- from the ways to places on them
  const through = (w, a, b) => w.box[0] < Math.max(a.x, b.x) + 1 && w.box[2] > Math.min(a.x, b.x) - 1 && w.box[1] < Math.max(-a.z, -b.z) + 1 && w.box[3] > Math.min(-a.z, -b.z) - 1 && crosses(w.ring, a.x, -a.z, b.x, -b.z);
  /** Is there a wall between the two? A bridge or a passage, which the way itself leads through (`by`: its points), is none. */
  const behind = (a, b, by = []) => walls.some((w) => through(w, a, b) && !by.some((p, i) => i && through(w, by[i - 1], p)));
  const by = new Map(want.map((q) => [q.node, q])), next = new Map(); for (const k of used) { const [a, b] = k.split(':').map(Number); if (!next.has(a)) next.set(a, []); if (!next.has(b)) next.set(b, []); next.get(a).push(b); next.get(b).push(a); }
  const make = (f) => {
    const pts = [], ids = new Map(), add = (x, z, w, q) => { pts.push({ ...(q?.id === 'start' ? { x: q.x, z: q.z } : { x, z }), w, q, to: new Set() }); return pts.length - 1; }, tie = (a, b) => { if (a !== b) { pts[a].to.add(b); pts[b].to.add(a); } };
    for (const [n, l] of next) if (l.length !== 2 || by.has(n)) ids.set(n, add(X[n], Z[n], by.get(n)?.w ?? 1 + (l.length > 2 ? 1 : 0), by.get(n)));
    const seen = new Set(); for (const [n] of ids) for (const m of next.get(n)) {
      if (seen.has(`${n}>${m}`)) continue; const line = [n, m]; let p = n, q = m; while (!ids.has(q)) { const o = next.get(q).find((v) => v !== p); p = q; q = o; line.push(q); } seen.add(`${n}>${m}`); seen.add(`${q}>${p}`);
      const len = [0]; for (let i = 1; i < line.length; i++) len.push(len[i - 1] + Math.hypot(X[line[i]] - X[line[i - 1]], Z[line[i]] - Z[line[i - 1]])); const L = len.at(-1), spot = (d) => { let i = 1; while (i < len.length - 1 && len[i] < d) i++; const k = (d - len[i - 1]) / (len[i] - len[i - 1] || 1); return [X[line[i - 1]] + (X[line[i]] - X[line[i - 1]]) * k, Z[line[i - 1]] + (Z[line[i]] - Z[line[i - 1]]) * k]; };
      const [mx, mz] = spot(L / 2), n2 = Math.max(1, Math.round(L / (apart(mx, mz) * f))), chain = [[0, ids.get(n)]]; for (let i = 1; i < n2; i++) chain.push([(L * i) / n2, -1]); chain.push([L, ids.get(q)]);
      // Between two pictures one sees from the one to the other: a corner of a house gets a picture of its own.
      for (let i = 1; i < chain.length; i++) { const a = chain[i - 1], b = chain[i], [ax, az] = spot(a[0]), [bx, bz] = spot(b[0]); if (b[0] - a[0] < 9) continue; const by = []; for (let d = a[0]; d < b[0]; d += 2) { const [x, z] = spot(d); by.push({ x, z }); } by.push({ x: bx, z: bz }); if (!behind(by[0], by.at(-1), by)) continue; let far = 0, best = (a[0] + b[0]) / 2; for (let d = a[0] + 3; d < b[0] - 3; d += 1) { const [x, z] = spot(d), dx = bx - ax, dz = bz - az, e = Math.abs((x - ax) * dz - (z - az) * dx) / (Math.hypot(dx, dz) || 1); if (e > far) { far = e; best = d; } } chain.splice(i, 0, [best, -1]); i--; }
      for (let i = 1; i < chain.length - 1; i++) { const [x, z] = spot(chain[i][0]); chain[i][1] = add(x, z, 1, undefined); } for (let i = 1; i < chain.length; i++) tie(chain[i - 1][1], chain[i][1]);
    }
    // Two pictures of nearly the same spot are one too many. The better known place keeps its own.
    for (;;) {
      let best = null; for (let i = 0; i < pts.length; i++) if (pts[i]) for (let j = i + 1; j < pts.length; j++) if (pts[j]) { const a = pts[i], b = pts[j], d = Math.hypot(a.x - b.x, a.z - b.z), lim = apart(a.x, a.z) * f * (a.w > 2 && b.w > 2 ? 0.36 : 0.56); if (d < lim && (d < 4 || !behind(a, b)) && (!best || d / lim < best.k)) best = { k: d / lim, i, j }; }
      if (!best) break; let { i, j } = best; if (pts[j].w > pts[i].w) [i, j] = [j, i]; const a = pts[i], b = pts[j]; for (const k of b.to) { pts[k].to.delete(j); if (k !== i) tie(k, i); } a.also = [...(a.also ?? []), ...(b.also ?? []), ...(b.q ? [b.q] : [])]; pts[j] = null;
    }
    // A picture in the middle of a straight way that leads nowhere else may go when its neighbours see each other and are close enough.
    for (let i = 0; i < pts.length; i++) { const p = pts[i]; if (!p || p.w > 1 || p.to.size !== 2) continue; const [a, b] = [...p.to]; if (Math.hypot(pts[a].x - pts[b].x, pts[a].z - pts[b].z) < apart(p.x, p.z) * f * 1.15 && !behind(pts[a], pts[b])) { pts[a].to.delete(i); pts[b].to.delete(i); tie(a, b); pts[i] = null; } }
    return pts;
  };
  let lo = 0.6, hi = 3, pts = null; for (let i = 0; i < 18; i++) { const f = (lo + hi) / 2, l = make(f); if (l.filter(Boolean).length - 1 > count) lo = f; else { hi = f; pts = l; } } if (!pts) pts = make(hi);
  // From the start one looks over the lawn of the Quadrangle, and the walkways lead away to the sides. The first step leads straight into the picture all the same, as people cross the lawn.
  const s = pts.findIndex((p) => p?.q?.id === 'start'), h = (start.yaw * Math.PI) / 180, bearing = (a, b) => Math.atan2(b.x - a.x, a.z - b.z), off = (a, b) => Math.abs(Math.atan2(Math.sin(a - b), Math.cos(a - b))), S = pts[s];
  if (![...S.to].some((k) => off(bearing(S, pts[k]), h) < 0.5)) {
    const m = { x: S.x + Math.sin(h) * 21, z: S.z - Math.cos(h) * 21, w: 1, q: { id: 'w000', heading: start.yaw }, to: new Set() }, i = pts.push(m) - 1, tie = (k) => { m.to.add(k); pts[k].to.add(i); }; tie(s);
    for (const [, k] of pts.map((p, k) => [p ? Math.hypot(p.x - m.x, p.z - m.z) : 1e9, k]).filter(([d, k]) => d < 48 && k !== i && k !== s).sort((a, b) => a[0] - b[0])) if (!behind(m, pts[k]) && [...m.to].every((o) => off(bearing(m, pts[o]), bearing(m, pts[k])) > 0.65)) tie(k);
  }

  // ---- names, links and the direction of the front picture: along the way, so that what one walks towards arrives first
  const all = pts.filter(Boolean), index = new Map(pts.map((p, i) => [p, i])); let n = 0; const id = new Map(all.map((p) => [index.get(p), p.q?.id ?? `w${String(++n).padStart(3, '0')}`]));
  // A walkway that runs close under a wall may lie within the outline of the house, or end behind its door. Whoever looks around there stands outside. A passage right through a house stays where it is.
  for (const p of all) {
    const ring = walls.find((b) => inside(b.ring, p.x, -p.z))?.ring; if (!ring) continue; let best = null; ring.forEach(([ax, ay], i) => { const [bx, by] = ring[(i + 1) % ring.length], dx = bx - ax, dy = by - ay, l = Math.hypot(dx, dy) || 1, t = Math.max(0, Math.min(1, ((p.x - ax) * dx + (-p.z - ay) * dy) / (l * l))), x = ax + dx * t, y = ay + dy * t, d = Math.hypot(p.x - x, -p.z - y); if (!best || d < best.d) best = { d, x, y, u: dy / l, v: -dx / l }; });
    if (best.d < 4) for (const s of [1.3, -1.3]) { const x = best.x + best.u * s, y = best.y + best.v * s; if (!walls.some((b) => inside(b.ring, x, y))) { p.x = x; p.z = -y; break; } }
  }
  /** How high the way lies on a bridge; undefined elsewhere. The ground is far below there: whoever looks for it stands under the bridge. */
  const deck = (x, z) => { let best = null; for (const [a, b, , , h] of raw) { const dx = X[b] - X[a], dz = Z[b] - Z[a], t = Math.max(0, Math.min(1, ((x - X[a]) * dx + (z - Z[a]) * dz) / (dx * dx + dz * dz || 1))), d = Math.hypot(X[a] + dx * t - x, Z[a] + dz * t - z); if (d < 3 && (!best || d < best.d - 0.01)) best = { d, h: h?.[Math.round(t * (h.length - 1))] }; } return best?.h; };
  const list = all.map((p) => { const to = [...p.to], dir = to.map((k) => Math.atan2(pts[k].x - p.x, -(pts[k].z - p.z))), q = p.q, main = q?.heading !== undefined ? q.heading : dir.length ? (dir.reduce((b, a) => { const s = (v) => dir.reduce((m, o) => m + Math.abs(Math.cos(o - v)), 0); return s(a) > s(b) ? a : b; }) * 180) / Math.PI : 0;
    return { id: id.get(index.get(p)), x: +p.x.toFixed(2), z: +p.z.toFixed(2), yaw: Math.round((main + 360) % 360), to: to.map((k) => id.get(k)), walls: walls.filter((b) => p.x > b.box[0] - 10 && p.x < b.box[2] + 10 && -p.z > b.box[1] - 10 && -p.z < b.box[3] + 10).map((b) => b.ring), top: deck(p.x, p.z), ...(p.also?.some((o) => o.id) ? { also: p.also.map((o) => o.id).filter(Boolean) } : {}), w: p.w }; });
  // Whatever somebody has built by hand is worth a look. The net knows only what the content describes: a hall or a bridge that lies aside of all ways between those gets a place too.
  const houses = more.length ? [] : json('public/assets/buildings/buildings.json').filter((b) => !/^(way|g|relation)-/.test(b.slug)).map((b) => ({ slug: b.slug, box: [b.bbox[0], b.bbox[2], b.bbox[3], b.bbox[5]] })).filter((b) => Math.max(b.box[2] - b.box[0], b.box[3] - b.box[1]) > 12 && list.some((p) => Math.hypot(p.x - (b.box[0] + b.box[2]) / 2, p.z - (b.box[1] + b.box[3]) / 2) < 130));
  list.unseen = []; for (const b of houses) if (!list.some((p) => seen(p.x, p.z, b) > 0.5) && !list.unseen.some((q) => seen(q.x, q.z, b) > 0.5)) { const s = outlook(b); if (s) list.unseen.push({ w: 2.5, any: true, house: b.slug, ...s }); else console.log(`no view of ${b.slug}`); }
  return list;
}

/** Labels the nodes with their connected part; the largest is 0. */
function biggest(n, edges) { const l = Array.from({ length: n }, () => []); for (const [a, b] of edges) { l[a].push(b); l[b].push(a); } const id = new Int32Array(n).fill(-1), size = []; for (let i = 0; i < n; i++) { if (id[i] >= 0) continue; const c = size.length, st = [i]; id[i] = c; let k = 0; while (st.length) { const u = st.pop(); k++; for (const v of l[u]) if (id[v] < 0) { id[v] = c; st.push(v); } } size.push(k); } const big = size.indexOf(Math.max(...size)); return id.map((c) => (c === big ? 0 : c + 1)); }
class Heap { constructor() { this.n = []; this.v = []; } push(n, v) { let i = this.n.length; this.n.push(n); this.v.push(v); while (i) { const p = (i - 1) >> 1; if (this.v[p] <= this.v[i]) break; this.swap(i, p); i = p; } } swap(i, j) { [this.n[i], this.n[j]] = [this.n[j], this.n[i]]; [this.v[i], this.v[j]] = [this.v[j], this.v[i]]; }
  pop() { if (!this.n.length) return null; const r = [this.n[0], this.v[0]], l = this.n.length - 1; this.swap(0, l); this.n.pop(); this.v.pop(); let i = 0; for (;;) { let m = 2 * i + 1; if (m >= l) break; if (m + 1 < l && this.v[m + 1] < this.v[m]) m++; if (this.v[i] <= this.v[m]) break; this.swap(i, m); i = m; } return r; } }

/** The net on the map, to look at. */
export async function draw(list, file) {
  const { default: sharp } = await import('sharp'), map = json('public/assets/world/map.json'), xs = list.map((p) => p.x), zs = list.map((p) => p.z), x0 = Math.min(...xs) - 60, x1 = Math.max(...xs) + 60, z0 = Math.min(...zs) - 60, z1 = Math.max(...zs) + 60, k = 1.9, W = (x1 - x0) * k, H = (z1 - z0) * k, P = (x, z) => `${((x - x0) * k).toFixed(1)},${((z - z0) * k).toFixed(1)}`, by = new Map(list.map((p) => [p.id, p])), color = { grass: '#cfe3b8', wood: '#a8c890', water: '#9cc4e0', pitch: '#bcd99a', plaza: '#eadfce', parking: '#ddd' };
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}"><rect width="100%" height="100%" fill="#f4f1ea"/>${map.areas.map((a) => `<polygon points="${a.ring.map(([x, y]) => P(x, -y)).join(' ')}" fill="${color[a.kind] ?? '#e8e4da'}"/>`).join('')}${map.paths.map((p) => `<polyline points="${p.pts.map(([x, y]) => P(x, -y)).join(' ')}" fill="none" stroke="${p.kind === 'foot' || p.kind === 'steps' ? '#d9b98a' : '#fff'}" stroke-width="${p.kind === 'foot' || p.kind === 'steps' ? 1.4 : 5}"/>`).join('')}${map.buildings.map((b) => `<polygon points="${b.ring.map(([x, y]) => P(x, -y)).join(' ')}" fill="#b9b3aa"/>`).join('')}${list.flatMap((p) => p.to.map((q) => `<polyline points="${P(p.x, p.z)} ${P(by.get(q).x, by.get(q).z)}" stroke="#012169" stroke-width="1.6"/>`)).join('')}${list.map((p) => `<circle cx="${(p.x - x0) * k}" cy="${(p.z - z0) * k}" r="${p.id.startsWith('w') && /^w\d/.test(p.id) ? 4 : 7}" fill="${p.id === 'start' ? '#d00' : /^w\d/.test(p.id) ? '#0a62c4' : '#f2a900'}"/>${/^w\d/.test(p.id) ? '' : `<text x="${(p.x - x0) * k + 9}" y="${(p.z - z0) * k + 4}" font-size="13" font-family="Arial">${p.id}</text>`}`).join('')}</svg>`;
  mkdirSync(dirname(file), { recursive: true }); await sharp(Buffer.from(svg)).png().toFile(file);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const i = process.argv.indexOf('--places'), n = i > 0 ? Number(process.argv[i + 1]) : 130, s = json('src/views/start.json'), t = Date.now(), l = await net(n, s), by = new Map(l.map((p) => [p.id, p])), d = l.flatMap((p) => p.to.map((q) => Math.hypot(p.x - by.get(q).x, p.z - by.get(q).z))).sort((a, b) => a - b);
  console.log(`${l.length} places, ${d.length / 2} links; metres between neighbours: middle ${d[d.length >> 1].toFixed(0)}, nine tenths below ${d[Math.floor(d.length * 0.9)].toFixed(0)}, longest ${d.at(-1).toFixed(0)}; ${Date.now() - t} ms`); await draw(l, resolve(root, '.cache/views/net.png')); writeFileSync(resolve(root, '.cache/views/net.json'), JSON.stringify(l));
}
