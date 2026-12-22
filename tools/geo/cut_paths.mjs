#!/usr/bin/env node
// Walks every way of the walkway graph with the game's own collision and takes out what nobody can walk: the map draws ways through halls, car parks and arcades,
// and people and route guidance would run into the wall there. Run it after buildings, bridges or the ground have changed (node tools/refresh.mjs paths).
//   node tools/geo/cut_paths.mjs            writes public/assets/world/nav.json and .cache/geo/cut_paths.json (what was cut, what stands in the way elsewhere)
//   node tools/geo/cut_paths.mjs --dry      only the report
// A way that runs into a wall ends in front of it; the rest becomes "indoor", which people and guidance leave out. A passage the map calls indoor is opened when the model has it.
// The file keeps what it was before ("uncut"), so the tool can be run again and again.
import { createServer } from 'vite'; import { chromium } from 'playwright-core'; import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'; import { resolve } from 'node:path';
process.on('uncaughtException', (e) => { if (e.code === 'EBUSY' || e.code === 'ENOENT') return; console.error(e); process.exit(1); });
const root = process.cwd(), FILE = resolve(root, 'public/assets/world/nav.json'), dry = process.argv.includes('--dry'), nav = JSON.parse(readFileSync(FILE, 'utf8'));
if (nav.uncut) { nav.nodes.length = nav.uncut.nodes; nav.edges.length = nav.uncut.edges; for (const [i, k] of nav.uncut.kinds) nav.edges[i][3] = k; delete nav.uncut; }
const { nodes, edges, kinds } = nav, INDOOR = kinds.indexOf('indoor'), FOOTWAY = kinds.indexOf('footway'), uncut = { nodes: nodes.length, edges: edges.length, kinds: [] };
const close = (e) => { if (e < uncut.edges) uncut.kinds.push([e, edges[e][3]]); edges[e][3] = INDOOR; };

// ---- where the map is wrong and somebody has looked closer: the stretch between two points goes, the other way comes (x, z of the scene)
const FIXES = [
  { drop: [[56.63, 95.8], [31.82, 94.38]], way: [[59.22, 99.47], [57, 105.7], [46.9, 99.2], [31.82, 94.38]] }, // "Source Route" begins behind the end of the Mizell Bridge, not on it: there it would cross the parapet
];
for (const f of FIXES) {
  const at = ([x, z]) => nodes.findIndex((n) => Math.hypot(n[0] - x, n[1] - z) < 0.3), [a, b] = f.drop.map(at), e = edges.findIndex((q) => (q[0] === a && q[1] === b) || (q[0] === b && q[1] === a)); if (a < 0 || b < 0 || e < 0) { console.warn('the map has changed, no such way:', JSON.stringify(f.drop)); continue; }
  const [, , wide, kind] = edges[e]; close(e); f.way.map((q) => (at(q) >= 0 ? at(q) : nodes.push(q) - 1)).forEach((n, i, l) => { if (i) edges.push([l[i - 1], n, wide, kind]); });
}

// ---- in the game: walk it
const cacheDir = resolve(root, `.cache/vite/${process.pid}`), server = await (await createServer({ root, configFile: resolve(root, 'vite.config.ts'), cacheDir, logLevel: 'error', server: { port: 20000 + Math.floor(Math.random() * 30000), hmr: false, watch: null } })).listen();
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }), page = await (await browser.newContext({ viewport: { width: 640, height: 360 } })).newPage();
await page.goto(`http://localhost:${server.config.server.port}/index.html?test&quality=low`, { waitUntil: 'commit' }); await page.waitForFunction(() => window.__ready, null, { timeout: 120000 });
const found = await page.evaluate(({ nodes, edges }) => {
  const w = window.__game.campus.engine.ctx.world, p = { x: 0, y: 0, z: 0 }, HIGH = 14;
  // As the figure's own feet do it (src/play/play.ts step): up to 0.45 m onto a ledge, walls push aside.
  const step = (x, y, z) => { const h = w.floorHeight(x, z, y + 0.45); if (h - y > 0.45 || y - h > 0.6) return h > y ? 'step' : 'drop'; p.x = x; p.y = h; p.z = z; w.resolveCapsule(p, 0.32, 1.75); return p; };
  /** From a to b along the straight line, `side` metres to the right of it. The height at b, or where and why it ends. */
  const walk = (ax, az, y, bx, bz, side) => {
    const l = Math.hypot(bx - ax, bz - az), ux = (bx - ax) / l, uz = (bz - az) / l, ox = -uz * side, oz = ux * side; let x = ax, z = az, far = 0, still = 0;
    for (let n = 0; n < l * 14 + 30; n++) {
      const s = (x - ax) * ux + (z - az) * uz; if (s >= l - 0.35) return { y };
      if (s > far + 0.05) { far = s; still = 0; } else if (++still > 14) return { s: far, x, z, y, why: 'wall' };
      const t = Math.min(l, s + 0.7), k = Math.min(1, t / 1.5, (l - t) / 1.5), dx = ax + ux * t + ox * k - x, dz = az + uz * t + oz * k - z, d = Math.hypot(dx, dz) || 1, m = Math.min(0.18, d), r = step(x + (dx / d) * m, y, z + (dz / d) * m);
      if (typeof r === 'string') return { s: Math.max(far, s), x, z, y, why: r }; x = r.x; y = r.y; z = r.z; if (Math.abs((x - ax) * -uz + (z - az) * ux) > 1.6) return { s: far, x, z, y, why: 'wall' };
    } return { s: far, x, z, y, why: 'wall' };
  };
  const levels = nodes.map(([x, z]) => { const g = w.groundHeight(x, z), out = []; for (let y = g + HIGH, n = 0; n < 12; n++) { const h = w.floorHeight(x, z, y); if (!out.length || out[out.length - 1] - h > 1.7) out.push(h); if (h <= g + 0.02) break; y = h - 0.25; } return out; });
  const near = (n, y) => { let b = -1, d = 0.8; levels[n].forEach((h, i) => { if (Math.abs(h - y) < d) { d = Math.abs(h - y); b = i; } }); return b; };
  const base = nodes.reduce((a, _, i) => (a.push(i ? a[i - 1] + levels[i - 1].length : 0), a), []), total = base[base.length - 1] + levels[levels.length - 1].length, next = Array.from({ length: total }, () => []), stop = [];
  edges.forEach(([a, b, wide], e) => {
    for (const [m, n, dir] of [[a, b, 1], [b, a, -1]]) levels[m].forEach((y, i) => {
      let r; for (const side of wide > 1.4 ? [0.3, -0.5, 1, -1] : [0, 0.4, -0.4]) { const q = walk(nodes[m][0], nodes[m][1], y, nodes[n][0], nodes[n][1], side); if (!r || !q.why || (r.why && q.s > r.s)) r = q; if (!q.why) break; }
      const j = r.why ? -1 : near(n, r.y); if (j >= 0) next[base[m] + i].push([base[n] + j, e]); else stop.push({ e, dir, from: base[m] + i, s: r.s ?? 0, x: r.x ?? nodes[n][0], z: r.z ?? nodes[n][1], y: r.y, why: r.why ?? 'height' });
    });
  });
  return { levels, base, next, stop };
}, { nodes, edges });
await browser.close(); await server.close(); rmSync(cacheDir, { recursive: true, force: true });

// ---- which obstacles are houses
const map = JSON.parse(readFileSync(resolve(root, 'public/assets/world/map.json'), 'utf8')).buildings.map((b) => ({ id: b.id, name: b.name, ring: b.ring.map(([x, y]) => [x, -y]), holes: b.holes.map((h) => h.map(([x, y]) => [x, -y])) }));
for (const b of map) { const X = b.ring.map((q) => q[0]), Z = b.ring.map((q) => q[1]); b.box = [Math.min(...X), Math.min(...Z), Math.max(...X), Math.max(...Z)]; }
const within = (r, x, z) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) if (r[i][1] > z !== r[j][1] > z && x < ((r[j][0] - r[i][0]) * (z - r[i][1])) / (r[j][1] - r[i][1]) + r[i][0]) c = !c; return c; };
const edge = (r, x, z) => { let d = 1e9; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const dx = r[i][0] - r[j][0], dz = r[i][1] - r[j][1], t = Math.max(0, Math.min(1, ((x - r[j][0]) * dx + (z - r[j][1]) * dz) / (dx * dx + dz * dz || 1))); d = Math.min(d, Math.hypot(r[j][0] + dx * t - x, r[j][1] + dz * t - z)); } return d; };
/** The house at a point, or within `m` metres of it. */
const house = (x, z, m) => map.find((b) => x > b.box[0] - m && x < b.box[2] + m && z > b.box[1] - m && z < b.box[3] + m && ((within(b.ring, x, z) && !b.holes.some((h) => within(h, x, z))) || [b.ring, ...b.holes].some((r) => edge(r, x, z) < m)));
const stops = new Map(); for (const s of found.stop) { s.house = s.why === 'height' ? null : house(s.x, s.z, 1.6) ?? null; const l = stops.get(s.e); if (l) l.push(s); else stops.set(s.e, [s]); }

// ---- who gets where: from the Quad; a bench or a post in the way is a finding, not the end of the way
const owner = []; found.levels.forEach((l, n) => l.forEach(() => owner.push(n))); const reach = new Set(), used = new Set(), at = (n, y) => { let b = 0; found.levels[n].forEach((h, i) => { if (Math.abs(h - y) < Math.abs(found.levels[n][b] - y)) b = i; }); return found.base[n] + b; };
let s0 = 0; nodes.forEach(([x, z], i) => { if (Math.hypot(x + 60, z - 30) < Math.hypot(nodes[s0][0] + 60, nodes[s0][1] - 30)) s0 = i; }); const by = new Map(); for (const s of found.stop) { const l = by.get(s.from); if (l) l.push(s); else by.set(s.from, [s]); }
const stack = [found.base[s0] + found.levels[s0].length - 1]; reach.add(stack[0]);
while (stack.length) { const v = stack.pop(), go = (u, e, really) => { if (really) used.add(e); if (!reach.has(u)) { reach.add(u); stack.push(u); } }; for (const [u, e] of found.next[v]) go(u, e, true); for (const s of by.get(v) ?? []) if (!s.house && edges[s.e][3] !== INDOOR) go(at(edges[s.e][s.dir > 0 ? 1 : 0], s.y), s.e, false); }

// ---- cut
const report = { cut: [], opened: [], blocked: [] }, dist = (a, b) => Math.hypot(nodes[a][0] - nodes[b][0], nodes[a][1] - nodes[b][1]), n0 = edges.length; let lost = 0, houses = new Map();
for (let e = 0; e < n0; e++) {
  const [a, b, wide, kind] = edges[e], l = dist(a, b), mx = (nodes[a][0] + nodes[b][0]) / 2, mz = (nodes[a][1] + nodes[b][1]) / 2, name = (h) => h.name || h.id;
  if (kind === INDOOR) { if (used.has(e)) { close(e); edges[e][3] = FOOTWAY; report.opened.push({ x: mx, z: mz, l: +l.toFixed(1) }); } continue; }
  if (used.has(e)) continue;
  const here = (stops.get(e) ?? []).filter((s) => reach.has(s.from)), wall = here.filter((s) => s.house), inside = house(mx, mz, 0);
  if (!wall.length) { if (inside && !here.length) { close(e); lost += l; houses.set(name(inside), (houses.get(name(inside)) ?? 0) + l); } else for (const s of here.slice(0, 1)) report.blocked.push({ x: +s.x.toFixed(1), z: +s.z.toFixed(1), why: s.why, kind: kinds[kind], y: +s.y.toFixed(2), from: nodes[edges[e][s.dir > 0 ? 0 : 1]] }); continue; }
  // What can be walked from either end stays, up to an arm's length before the wall.
  close(e); let left = l; const h = name(wall[0].house);
  for (const dir of [1, -1]) { const s = Math.max(0, ...wall.filter((q) => q.dir === dir).map((q) => q.s)) - 0.5; if (s < 1.5) continue; const m = dir > 0 ? a : b, o = dir > 0 ? b : a, k = Math.min(1, s / l), n = nodes.length; nodes.push([+(nodes[m][0] + (nodes[o][0] - nodes[m][0]) * k).toFixed(2), +(nodes[m][1] + (nodes[o][1] - nodes[m][1]) * k).toFixed(2)]); edges.push([m, n, wide, kind]); left -= s; }
  lost += Math.max(0, left); houses.set(h, (houses.get(h) ?? 0) + Math.max(0, left)); report.cut.push({ house: h, x: +wall[0].x.toFixed(1), z: +wall[0].z.toFixed(1), kind: kinds[kind], why: wall[0].why, l: +l.toFixed(1), left: +left.toFixed(1) });
}
if (process.argv.includes('--why')) { const l = new Map(); for (let e = 0; e < n0; e++) { if (edges[e][3] === INDOOR) continue; const [a, b] = edges[e], mx = (nodes[a][0] + nodes[b][0]) / 2, mz = (nodes[a][1] + nodes[b][1]) / 2, h = house(mx, mz, 0); if (!h) continue; const k = (h.name || h.id) + (used.has(e) ? ' walked' : ' not reached') + ' ' + kinds[edges[e][3]], q = l.get(k) ?? { l: 0, at: [] }; q.l += dist(a, b); if (q.at.length < 3) q.at.push([Math.round(mx), Math.round(mz), found.levels[a].map((y) => +y.toFixed(1)).join('/')]); l.set(k, q); } for (const [k, q] of [...l].sort((x, y) => y[1].l - x[1].l).slice(0, 45)) console.log(Math.round(q.l), k, JSON.stringify(q.at)); }
nav.uncut = uncut; report.houses = [...houses].sort((p, q) => q[1] - p[1]).map(([n, l]) => [n, Math.round(l)]);
mkdirSync(resolve(root, '.cache/geo'), { recursive: true }); writeFileSync(resolve(root, '.cache/geo/cut_paths.json'), JSON.stringify(report, null, 1));
if (!dry) writeFileSync(FILE, JSON.stringify(nav));
console.log(`${Math.round(lost)} m of ways taken out of ${report.houses.length} houses (${report.cut.length} cuts), ${report.opened.length} passages opened, ${report.blocked.length} ways with something else in the way${dry ? ' (dry run, nothing written)' : ''}`);
console.log(report.houses.slice(0, 14).map(([n, l]) => `${n} ${l}`).join(', ')); const why = {}; for (const b of report.blocked) why[`${b.kind} ${b.why}`] = (why[`${b.kind} ${b.why}`] ?? 0) + 1; console.log(why); process.exit(0);
