#!/usr/bin/env node
// Walks every way of the walkway graph with the game's own collision and takes out what nobody can walk: the map draws ways through halls, car parks and arcades,
// and people and route guidance would run into the wall there. Run it after buildings, bridges or the ground have changed (node tools/refresh.mjs paths).
//   node tools/geo/cut_paths.mjs            writes public/assets/world/nav.json and .cache/geo/cut_paths.json (what was cut, what stands in the way elsewhere)
//   node tools/geo/cut_paths.mjs --dry      only the report; --to FILE writes somewhere else; --worst lists the ways that lie worst
// A way that runs into a wall ends in front of it; the rest becomes "indoor", which people and guidance leave out. A passage the map calls indoor is opened when the model has it.
// The file keeps what it was before ("uncut"), so the tool can be run again and again.
// Ways that lie on a bridge or a deck get their heights as a fifth entry, from the first node to the second at equal distances: people who appear there begin at that height and not on the ground below.
// The roof over a covered walk is no deck: from a deck one gets down to the ground on foot.
import { createServer } from 'vite'; import { chromium } from 'playwright-core'; import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'; import { resolve } from 'node:path';
process.on('uncaughtException', (e) => { if (e.code === 'EBUSY' || e.code === 'ENOENT') return; console.error(e); process.exit(1); });
const root = process.cwd(), FILE = resolve(root, 'public/assets/world/nav.json'), dry = process.argv.includes('--dry'), nav = JSON.parse(readFileSync(FILE, 'utf8'));
if (nav.uncut) { const u = nav.uncut; nav.nodes.length = u.nodes; nav.edges.length = u.edges; for (const [i, k] of u.kinds) nav.edges[i][3] = k; for (const [i, ...p] of u.moved ?? []) nav.nodes[i] = p; for (const [i, ...p] of u.ends ?? []) nav.edges[i].splice(0, 3, ...p); delete nav.uncut; }
for (const q of nav.edges) q.length = 4; const { nodes, edges, kinds } = nav, INDOOR = kinds.indexOf('indoor'), FOOTWAY = kinds.indexOf('footway'), uncut = { nodes: nodes.length, edges: edges.length, kinds: [], moved: [], ends: [] }, before = { nodes: nodes.map((n) => [...n]), edges: edges.map((e) => [...e]) };
const close = (e) => { if (e < uncut.edges) uncut.kinds.push([e, edges[e][3]]); edges[e][3] = INDOOR; };

// ---- where the map is wrong and somebody has looked closer: the stretch between two points goes, the other way comes (x, z of the scene)
const FIXES = [
  { drop: [[-398.19, -857.84], [-400.23, -852.87], [-403.7, -845.29], [-407.72, -839.46], [-409.91, -837.2], [-412.15, -834.9], [-421.63, -826.85]], way: [[-398.19, -857.84], [-398.8, -853.97], [-399.71, -849.94], [-401.22, -845.92], [-403.33, -842.19], [-405.75, -838.87], [-408.66, -835.86], [-411.37, -833.45], [-414.36, -830.79], [-421.63, -826.85]] }, // pond footbridge near the WaterHub: the map runs beside the deck
  { drop: [[56.63, 95.8], [31.82, 94.38]], way: [[59.22, 99.47], [57, 105.7], [46.9, 99.2], [31.82, 94.38]] }, // "Source Route" begins behind the end of the Mizell Bridge, not on it: there it would cross the parapet
  { drop: [[116.84, 103.77], [104.45, 106.31]], way: [[116.84, 103.77], [112.6, 105.5], [104.45, 106.31]] }, // passage of the Rich Building: its paving begins further west than the map says
  { drop: [[116.84, 103.77], [119.19, 114.82], [115.76, 121.21], [118.65, 136.96], [113.84, 144.4]], way: [[112.6, 105.5], [114.6, 112], [116, 116.5], [116.7, 118.5], [116.7, 141], [113.84, 144.4]] },
  { drop: [[-207.91, 315.64], [-205.45, 318.58], [-166.77, 303.25]], way: [[-207.91, 315.64], [-199.3, 312.9], [-188.2, 309.7], [-183.2, 308.2], [-176.2, 305.8], [-166.77, 302.6]] }, // Emory Village: people walk on the band of brick, not between the tables
  { drop: [[55.72, -305.58], [48.15, -304.52], [14.63, -299.17], [6.31, -297.58]], way: [[55.72, -305.58], [48.1, -305.3], [38.2, -306.6], [16.7, -305.4], [13, -303.5], [6.31, -297.58]] }, // Student Center: up the stair along the glass hall, not over the granite blocks one sits on
  { drop: [[-231.66, 191.09], [-214.43, 207.84]], way: [[-231.66, 191.09], [-226, 196.6], [-214.43, 207.84]] }, // Oxford Road: a point on the sidewalk, for the next line
  { drop: [[-218.61, 191.82], [-220.92, 192.61], [-223.02, 192.63], [-225.02, 191.86], [-226.88, 190.03]], way: [[-218.61, 191.82], [-223, 194.1], [-226, 196.6]] }, // from the curved stair one leaves through the opening beside the seat wall, not over it
  { drop: [[90.43, -244.75], [97.4, -234.32], [71.15, -214.42]], way: [[90.43, -244.75], [93.4, -240.2], [93.8, -237.9], [94.2, -236.6], [95.3, -231.5], [93.3, -228.4], [90.8, -227.6], [71.15, -214.42]] }, // Alabama Hall: through the opening beside the corner of the house onto the terrace, and out beside the long wing; the map crosses the terrace wall twice
  { drop: [[22.29, -178.5], [25.93, -181.12], [31.39, -185.05], [37.68, -189.57]], way: [[22.29, -178.5], [24.4, -181.5], [26.4, -182.35], [28.5, -182.05], [31.0, -182.0], [33.4, -183.4], [34.5, -186.2], [37.68, -189.57]] }, // plaza of the skeleton sculpture: between the two planted beds, not over the island
  { drop: [[1.65, -151.96], [13.85, -162.32], [19.9, -172.15], [22.29, -178.5]], way: [[1.65, -151.96], [7.13, -157.63], [10.63, -161.63], [12.12, -163.68], [17.4, -170.2], [18.7, -172.3], [20, -173.25], [21.4, -173.7], [22, -175.4], [22.29, -178.5]] }, // and up to it from the south: round the end of the long hedge, past the bollards
  { wide: 5, kind: 'plaza', drop: [[765.54, -185.65], [734.19, -143.62], [696.24, -98.52]], way: [[765.54, -185.65], [734.19, -143.62], [696.24, -98.52]] }, // between the two houses of The Ridge: a broad paved walk, no street (way 1309209066)
  { wide: 5, kind: 'plaza', way: [[61.91, -374.3], [100.97, -375.24]] }, // north of the Student Center: the brick goes on to the residence halls round the Wagner Quadrangle (aerial picture of October 2025), the map leaves out 39 m of it
  { drop: [[-154.76, -912.53], [-168.23, -919], [-165.75, -927.07]] }, // north-west of the School of Nursing: between the yard and the terrace above it stands a wall of 3.5 m, and nothing shows the stair that the map must mean
  // Health Sciences Research Buildings, a court without a single way on the map (docs/buildings/centre-hsrb.md; tried with the visitor's own body): from the road to the terrace with the tables,
  // and on to the hall, to the cafe and to the atrium. Nobody of the crowd turns into the last three, which end at doors; they are for whoever asks the way.
  { wide: 2.3, kind: 'footway', way: [[601.66, -447.12], [601, -444], [600, -437.6], [603.5, -435.2], [607, -435.3], [608.51, -436.6]] },
  { wide: 2.3, kind: 'footway', way: [[600, -437.6], [597, -430.5], [592.5, -427.5], [578, -413]] },
  { wide: 2.3, kind: 'footway', way: [[597, -430.5], [596, -427], [596, -420], [598.5, -415], [598.5, -413.5]] },
  { wide: 2.3, kind: 'footway', way: [[592.5, -427.5], [588, -431.5], [581, -433.5], [578, -433.5], [574, -436], [573, -439]] },
  { drop: [[568.75, -401.2], [573.16, -399.06]], way: [[568.75, -401.2], [570.85, -400.18], [573.16, -399.06]] }, // their portal on Haygood Drive
  { wide: 2.3, kind: 'footway', way: [[570.85, -400.18], [574.5, -407.5]] },
  { wide: 2.3, kind: 'footway', way: [[640.06, -362.35], [637.5, -365], [635.5, -366]] }, // and the main entrance on the drive
  // The curved walk at their west corner: down its middle, as the aerial picture of October 2025 shows it, and not along its inner edge.
  { drop: [[487.3, -432.51], [489.06, -433.56], [490.52, -434.24], [491.69, -434.65], [493.07, -434.71], [494.56, -434.53], [495.8, -434.05], [497.84, -432.96], [499.37, -432.33], [500.85, -432.15], [502.29, -432.6], [504.78, -434.33]], way: [[487.3, -432.51], [489, -432.6], [490.5, -433.5], [492, -433.9], [493.8, -433.8], [495.7, -433.1], [497.8, -432.1], [499.6, -431.2], [501, -431], [502.2, -431.5], [503.3, -432.5], [504.78, -434.33]] },
  // North side of the Goizueta Business School: the map draws the pavement in the lawn; the laser's echo shows it between the lawn and the wall, then on the brick before the passage, then along the kerb.
  { drop: [[230.5, 53.78], [227.81, 81.71]], way: [[230.5, 53.78], [230.33, 55.6], [227.81, 81.71]] }, // a point on the brick, for the next line
  { drop: [[200.71, 53.9], [230.5, 53.78], [238.52, 53.75], [245.88, 50.25]], way: [[200.71, 53.9], [203.8, 56.2], [212, 56.7], [221.5, 56.4], [230.33, 55.6], [236.5, 54.2], [240.5, 52.3], [245.88, 50.25]] },
  { drop: [[245.88, 50.25], [260.22, 49.5]], way: [[245.88, 50.25], [250.5, 49.3], [256, 48.95], [260.22, 49.5]] },
  { drop: [[164.45, 251.86], [190.67, 246.97], [194.67, 245.66], [220.01, 237.34]], way: [[164.45, 251.86], [175, 250.1], [185, 248.1], [193, 246.1], [200, 244.1], [210, 240.7], [220.01, 237.34]] }, // a pavement one or two metres beside its line
  { drop: [[10.59, -659.86], [14.7, -662.33], [16.44, -665.29], [17.31, -668.02], [19.42, -670.36], [27.7, -674.35]], way: [[10.59, -659.86], [20, -658.9], [28, -659.5], [32.5, -664]] }, // the drive into the Michael Street Parking Deck, as it is paved; the map leads it over the lawn
  // Glass bridges and corridors between upper floors (ways 40543943, 40543944, 293658371, 1081976392, 41169861, 41169866): on the map they look like ways on the ground.
  ...[[[287.68, -117.69], [290.95, -109.34], [292.29, -107], [294.33, -105.19], [296.87, -104.22], [299.74, -103.9], [321.41, -103.71], [344.22, -104.44], [381.34, -105.61]], [[296.87, -104.22], [281.26, -104.25], [278.64, -104.58], [276.37, -105.88], [274.23, -107.99], [272.03, -112.04]],
    [[375.73, -131.66], [370.19, -113.19]], [[441.08, -155.26], [402.35, -141.94]], [[464.75, 26.82], [464.68, 24.89], [464.34, 14.6]], [[542, 28.56], [558.52, 27.44]], [[381.34, -105.61], [382.9, -105.99]]].map((drop) => ({ drop })), // the last one: a stub that was left of these bridges before the hospital tower
];
for (const f of FIXES) {
  const at = ([x, z]) => nodes.findIndex((n) => Math.hypot(n[0] - x, n[1] - z) < 0.3), chain = (f.drop ?? []).map(at), gone = chain.slice(1).map((b, i) => edges.findIndex((q) => (q[0] === chain[i] && q[1] === b) || (q[0] === b && q[1] === chain[i]))); if (gone.some((e) => e < 0)) { console.warn('the map has changed, no such way:', JSON.stringify(f.drop)); continue; }
  const [, , wide, kind] = f.kind ? [0, 0, f.wide, kinds.indexOf(f.kind)] : edges[gone[0]]; for (const e of gone) edges[e][1] = edges[e][0]; (f.way ?? []).map((q) => (at(q) >= 0 ? at(q) : nodes.push(q) - 1)).forEach((n, i, l) => { if (i) edges.push([l[i - 1], n, wide, kind]); });
}

// ---- in the game: walk it
const cacheDir = resolve(root, `.cache/vite/${process.pid}`), server = await (await createServer({ root, configFile: resolve(root, 'vite.config.ts'), cacheDir, logLevel: 'error', server: { port: 20000 + Math.floor(Math.random() * 30000), hmr: false, watch: null } })).listen();
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }), page = await (await browser.newContext({ viewport: { width: 640, height: 360 } })).newPage();
await page.goto(`http://localhost:${server.config.server.port}/index.html?test&quality=low`, { waitUntil: 'commit' }); await page.waitForFunction(() => window.__ready, null, { timeout: 120000 });

// ---- lines of the map that run beside the real paving, along a wall or beside a bridge move over to it: the cheapest way on foot within 3 m of the line, found step by step at the height
// of the feet, so stairs and bridges count as what they are. Lines that lie well stay as they are.
const settled = await page.evaluate(({ nodes, edges, kinds }) => {
  const w = window.__game.campus.engine.ctx.world, p = { x: 0, y: 0, z: 0 }, S = 0.25, R = 3, WALK = new Set(['footway', 'sidewalk', 'crossing', 'steps', 'path', 'plaza'].map((k) => kinds.indexOf(k))), SOFT = { grass: 2, turf: 1.5, dirt: 2, mulch: 4, water: 60, asphalt: 0.3 }, BOX = [-670, -1010, 870, 530];
  const ground = new Map(), soft = (i, j) => { const k = (i + 32768) * 65536 + j + 32768; let v = ground.get(k); if (v === undefined) ground.set(k, (v = SOFT[w.surfaceAt((i + 0.5) * S, (j + 0.5) * S)] ?? 0)); return v; }, foot = (x, z) => w.floorHeight(x, z, w.groundHeight(x, z) + 1.2);
  let floor = 0; const pushed = (x, y, z, r) => { p.x = x; p.y = y; p.z = z; w.resolveCapsule(p, r, 1.75); return Math.hypot(p.x - x, p.z - z) > 0.03; };
  /** What a metre costs in a cell when one comes from height y: 1 on paving, 3 on grass; 0 = nobody can go there. Leaves the height in `floor`. */
  const cell = (i, j, y) => {
    const x = (i + 0.5) * S, z = (j + 0.5) * S, f = (floor = w.floorHeight(x, z, y + 0.45)), d = f - y; if (d > 0.45 || d < -0.6) return 0; const slab = f - w.groundHeight(x, z) > 0.04, s = slab ? 0 : soft(i, j); if (!slab && s > 0.5 && Math.abs(d) > 0.2) return 0;
    if (pushed(x, f, z, 0.28)) return 0; let c = 1 + s; if (pushed(x, f, z, 0.6)) c += 0.8; if (!slab) for (const [a, b] of [[2, 0], [-2, 0], [0, 2], [0, -2]]) if (soft(i + a, j + b) > s + 0.5) c += 0.15; return c;
  };
  /** Cost of a line from point to point; 1e9 when it cannot be walked. */
  const along = (pts, y) => { let c = 0; for (let k = 1; k < pts.length; k++) { const [ax, az] = pts[k - 1], [bx, bz] = pts[k], l = Math.hypot(bx - ax, bz - az), n = Math.max(1, Math.ceil(l / S)); for (let q = 1; q <= n; q++) { const v = cell(Math.floor((ax + ((bx - ax) * q) / n) / S), Math.floor((az + ((bz - az) * q) / n) / S), y); if (!v) return 1e9; y = floor; c += (v * l) / n; } } return c; };
  const inBox = ([x, z]) => x > BOX[0] && x < BOX[2] && z > BOX[1] && z < BOX[3], N = nodes.map((n) => [...n]), E = edges.map((e) => [...e]), at = N.map(() => []); E.forEach(([a, b], e) => { if (kinds[E[e][3]] === 'indoor') return; at[a].push(e); at[b].push(e); });
  const walks = (n) => at[n].length > 0 && at[n].every((e) => WALK.has(E[e][3])), joint = N.map((_, n) => at[n].length !== 2 || !walks(n));
  // Where ways meet, the meeting point looks for a clear place first. Ends of ways stay: they are doors.
  let moved = 0; for (let n = 0; n < N.length; n++) {
    if (!joint[n] || at[n].length < 2 || !walks(n) || !inBox(N[n])) continue; const [x0, z0] = N[n], y0 = foot(x0, z0), c0 = cell(Math.floor(x0 / S), Math.floor(z0 / S), y0); if (c0 && c0 < 1.5) continue; let best = c0 || 60, bx = x0, bz = z0;
    for (let i = -10; i <= 10; i++) for (let j = -10; j <= 10; j++) { const d = Math.hypot(i, j) * S; if (d > 2.5) continue; const a = Math.floor(x0 / S) + i, b = Math.floor(z0 / S) + j, x = (a + 0.5) * S, z = (b + 0.5) * S, y = foot(x, z); if (Math.abs(y - y0) > 0.7) continue; const c = cell(a, b, y); if (c && c + 0.35 * d < best - 0.2) { best = c + 0.35 * d; bx = x; bz = z; } }
    if (bx !== x0 || bz !== z0) { N[n] = [bx, bz]; moved++; }
  }
  /** The cheapest way from one end of a line to the other, as cells; null when there is none. */
  const find = (line) => {
    const [ax, az] = line[0], [bx, bz] = line[line.length - 1], key = (i, j) => (i + 32768) * 65536 + j + 32768, off = (x, z) => { let d = 1e9; for (let k = 1; k < line.length; k++) { const [px, pz] = line[k - 1], dx = line[k][0] - px, dz = line[k][1] - pz, t = Math.max(0, Math.min(1, ((x - px) * dx + (z - pz) * dz) / (dx * dx + dz * dz || 1))); d = Math.min(d, Math.hypot(px + dx * t - x, pz + dz * t - z)); if (d < 0.5) break; } return d; };
    const D = new Map(), H = new Map(), from = new Map(), done = new Set(), C = new Map(), heap = [], less = (p, q) => heap[p][0] < heap[q][0], swap = (p, q) => { const t = heap[p]; heap[p] = heap[q]; heap[q] = t; };
    const push = (f, i, j) => { heap.push([f, i, j]); let k = heap.length - 1; while (k && less(k, (k - 1) >> 1)) { swap(k, (k - 1) >> 1); k = (k - 1) >> 1; } }, pop = () => { const t = heap[0], l = heap.pop(); if (heap.length) { heap[0] = l; let k = 0; for (;;) { let c = 2 * k + 1; if (c >= heap.length) break; if (c + 1 < heap.length && less(c + 1, c)) c++; if (!less(c, k)) break; swap(c, k); k = c; } } return t; };
    const i0 = Math.floor(ax / S), j0 = Math.floor(az / S), yb = foot(bx, bz), left = (i, j) => Math.hypot((i + 0.5) * S - bx, (j + 0.5) * S - bz); D.set(key(i0, j0), 0); H.set(key(i0, j0), foot(ax, az)); push(left(i0, j0), i0, j0); let n = 0;
    while (heap.length && n++ < 90000) {
      const [, i, j] = pop(), k = key(i, j); if (done.has(k)) continue; done.add(k); const y = H.get(k), d = D.get(k); if (left(i, j) < 0.4 && Math.abs(y - yb) < 0.8) { const way = [[bx, bz]]; for (let q = k; q !== undefined; q = from.get(q)) { const u = Math.floor(q / 65536) - 32768, v = q - (u + 32768) * 65536 - 32768; way.push([(u + 0.5) * S, (v + 0.5) * S]); } way.push([ax, az]); return { way: way.reverse(), cost: d }; }
      for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) { if (!a && !b) continue; const u = i + a, v = j + b, q = key(u, v); if (done.has(q)) continue; if (off((u + 0.5) * S, (v + 0.5) * S) > R) continue; const c = cell(u, v, y); if (!c) continue; const e = d + c * S * (a && b ? 1.4142 : 1); if (e < (D.get(q) ?? 1e9) - 1e-6) { D.set(q, e); H.set(q, floor); from.set(q, k); push(e + left(u, v), u, v); } }
    } return null;
  };
  const seen = new Uint8Array(E.length), lists = new Map(), stat = { chains: 0, good: 0, better: 0, none: 0, was: 0, is: 0 }, lost = [];
  for (let n = 0; n < N.length; n++) for (const e0 of joint[n] ? at[n] : []) {
    if (seen[e0] || !WALK.has(E[e0][3])) continue; const ids = [n], es = []; let e = e0, m = n; for (;;) { seen[e] = 1; es.push(e); m = E[e][0] === m ? E[e][1] : E[e][0]; ids.push(m); if (joint[m]) break; e = at[m][0] === e ? at[m][1] : at[m][0]; if (seen[e]) break; }
    const line = ids.map((q) => N[q]); if (!line.every(inBox)) continue; stat.chains++; const len = line.reduce((c, q, k) => (k ? c + Math.hypot(q[0] - line[k - 1][0], q[1] - line[k - 1][1]) : 0), 0); if (len < 1) continue;
    const now = along(line, foot(...line[0])); if (now < len * 1.12 + 0.3) { stat.good++; continue; } const r = find(line); if (!r) { stat.none++; if (now > 1e8) lost.push([line[0].map((v) => +v.toFixed(1)).join(','), line[line.length - 1].map((v) => +v.toFixed(1)).join(','), +len.toFixed(0)]); continue; } if (now < 1e8 && r.cost > now * 0.93 - 0.3) { stat.good++; continue; }
    // Pull the string tight: as far as a straight piece costs no more than the way it replaces.
    const W = r.way, acc = [0]; let y = foot(...W[0]); const Y = [y]; for (let k = 1; k < W.length; k++) { const c = along([W[k - 1], W[k]], y); y = floor; Y.push(y); acc.push(acc[k - 1] + Math.min(c, 60)); }
    const keep = [0]; for (let i = 0; i < W.length - 1; ) { let j = i + 1; for (let step = 32; step; step >>= 1) while (j + step < W.length && along([W[i], W[j + step]], Y[i]) < (acc[j + step] - acc[i]) * 1.04 + 0.12) j += step; keep.push(j); i = j; }
    const T = keep.map((k) => W[k]), L = [0]; for (let k = 1; k < T.length; k++) L.push(L[k - 1] + Math.hypot(T[k][0] - T[k - 1][0], T[k][1] - T[k - 1][1])); stat.better++; stat.was += Math.min(now, len * 6); stat.is += acc[acc.length - 1];
    // The points of the map come to lie on the new line, in their order; what lies between them belongs to the way between them.
    let from = 0; const on = [0]; for (let q = 1; q < ids.length - 1; q++) { const [x, z] = N[ids[q]]; let best = 1e9, s = from; for (let k = 1; k < T.length; k++) { const l = L[k] - L[k - 1] || 1, t = Math.max(0, Math.min(1, ((x - T[k - 1][0]) * (T[k][0] - T[k - 1][0]) + (z - T[k - 1][1]) * (T[k][1] - T[k - 1][1])) / (l * l))), v = L[k - 1] + t * l, d = Math.hypot(T[k - 1][0] + (T[k][0] - T[k - 1][0]) * t - x, T[k - 1][1] + (T[k][1] - T[k - 1][1]) * t - z) + (v < from ? 1e6 : 0); if (d < best) { best = d; s = v; } } from = Math.max(from, s); on.push(from); } on.push(L[L.length - 1]);
    const point = (v) => { let k = 1; while (k < L.length - 1 && L[k] < v) k++; const t = (v - L[k - 1]) / (L[k] - L[k - 1] || 1); return [T[k - 1][0] + (T[k][0] - T[k - 1][0]) * t, T[k - 1][1] + (T[k][1] - T[k - 1][1]) * t]; };
    es.forEach((q, k) => { const mid = []; L.forEach((v, i) => { if (v > on[k] + 0.4 && v < on[k + 1] - 0.4) mid.push(T[i]); }); if (mid.length) lists.set(q, { a: ids[k], b: ids[k + 1], mid }); }); for (let q = 1; q < ids.length - 1; q++) N[ids[q]] = point(on[q]);
  }
  for (const [e, { a, b, mid }] of lists) { const [, , wide, kind] = E[e], chain = [a, ...mid.map((q) => N.push(q) - 1), b], turned = E[e][0] !== a; if (turned) chain.reverse(); E[e][1] = chain[1]; E[e][0] = chain[0]; for (let i = 1; i < chain.length - 1; i++) E.push([chain[i], chain[i + 1], wide, kind]); }
  // How wide the paving really is: people spread over it. From the middle to the nearer edge, along the way.
  let sum = 0, off = 0; const worst = []; for (const q of E) {
    if (!WALK.has(q[3]) || !inBox(N[q[0]]) || !inBox(N[q[1]])) continue; const [ax, az] = N[q[0]], [bx, bz] = N[q[1]], l = Math.hypot(bx - ax, bz - az); if (l < 0.05) continue; let y = foot(ax, az); const c = along([[ax, az], [bx, bz]], y), n = Math.max(3, Math.min(14, Math.round(l / 1.5))), ux = (bx - ax) / l, uz = (bz - az) / l, W = []; sum += l; if (c > l * 1.9) { off += l; worst.push([+(Math.min(c, l * 9) - l).toFixed(1), +((ax + bx) / 2).toFixed(1), +((az + bz) / 2).toFixed(1), kinds[q[3]], +l.toFixed(1), c > 1e8 ? 'closed' : '']); }
    if (l < 1.5 || kinds[q[3]] === 'crossing' || c > 1e8) continue; for (let i = 0; i < n; i++) { const t = (i + 0.5) / n, x = ax + (bx - ax) * t, z = az + (bz - az) * t; if (!cell(Math.floor(x / S), Math.floor(z / S), y)) break; y = floor; let r = 2.75; for (const d of [1, -1]) { let o = 0, h = y; while (o < r) { const v = cell(Math.floor((x - uz * (o + S) * d) / S), Math.floor((z + ux * (o + S) * d) / S), h); if (!v || v > 2.4) break; h = floor; o += S; } r = Math.min(r, o); } W.push(r + 0.15); }
    if (W.length >= 3) { W.sort((p, q) => p - q); q[2] = +Math.max(1.2, Math.min(5, 2 * W[Math.floor(W.length * 0.3)])).toFixed(1); }
  }
  return { nodes: N.map((q) => q.map((v) => +v.toFixed(2))), edges: E, moved, stat, lost, sum, off, worst: worst.sort((a, b) => b[0] - a[0]).slice(0, 60) };
}, { nodes, edges, kinds });
{ const { nodes: N, edges: E, moved, stat, lost, sum, off, worst } = settled; let n = 0, far = 0; before.nodes.forEach((q, i) => { const d = Math.hypot(q[0] - N[i][0], q[1] - N[i][1]); if (d > 0.02) { n++; far = Math.max(far, d); uncut.moved.push([i, ...q]); } else N[i] = q; }); before.edges.forEach((q, i) => { if (q[0] !== E[i][0] || q[1] !== E[i][1] || q[2] !== E[i][2]) uncut.ends.push([i, q[0], q[1], q[2]]); });
  nodes.splice(0, nodes.length, ...N); edges.splice(0, edges.length, ...E); console.log(`lines on the campus: ${stat.chains}, ${stat.good} lie well, ${stat.better} moved onto the paving (cost ${stat.was.toFixed(0)} → ${stat.is.toFixed(0)}), ${stat.none} without a way on foot; ${moved} meeting points and ${n - moved} other points moved, at most ${far.toFixed(1)} m; ${N.length - before.nodes.length} points more; ${(off / 1000).toFixed(1)} of ${(sum / 1000).toFixed(1)} km not on paving`);
  if (process.argv.includes('--worst')) { for (const q of worst) console.log('  ', q.join(' ')); console.log('no way on foot:', lost.map((q) => q.join(' ')).join(' | ')); } }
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
    if (a === b) return; for (const [m, n, dir] of [[a, b, 1], [b, a, -1]]) levels[m].forEach((y, i) => {
      let r; for (const side of wide > 1.4 ? [0.3, -0.5, 1, -1] : [0, 0.4, -0.4]) { const q = walk(nodes[m][0], nodes[m][1], y, nodes[n][0], nodes[n][1], side); if (!r || !q.why || (r.why && q.s > r.s)) r = q; if (!q.why) break; }
      const j = r.why ? -1 : near(n, r.y); if (j >= 0) next[base[m] + i].push([base[n] + j, e]); else stop.push({ e, dir, from: base[m] + i, s: r.s ?? 0, x: r.x ?? nodes[n][0], z: r.z ?? nodes[n][1], y: r.y, why: r.why ?? 'height' });
    });
  });
  return { levels, base, next, stop };
}, { nodes, edges });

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
  if (edges[e][0] === edges[e][1]) continue; const [a, b, wide, kind] = edges[e], l = dist(a, b), mx = (nodes[a][0] + nodes[b][0]) / 2, mz = (nodes[a][1] + nodes[b][1]) / 2, name = (h) => h.name || h.id;
  if (kind === INDOOR) { if (used.has(e)) { close(e); edges[e][3] = FOOTWAY; report.opened.push({ x: mx, z: mz, l: +l.toFixed(1) }); } continue; }
  if (used.has(e)) continue;
  const here = (stops.get(e) ?? []).filter((s) => reach.has(s.from)), wall = here.filter((s) => s.house), inside = house(mx, mz, 0);
  if (!wall.length) { if (inside && !here.length) { close(e); lost += l; houses.set(name(inside), (houses.get(name(inside)) ?? 0) + l); } else for (const s of here.slice(0, 1)) report.blocked.push({ x: +s.x.toFixed(1), z: +s.z.toFixed(1), why: s.why, kind: kinds[kind], y: +s.y.toFixed(2), from: nodes[edges[e][s.dir > 0 ? 0 : 1]] }); continue; }
  // What can be walked from either end stays, up to an arm's length before the wall.
  close(e); let left = l; const h = name(wall[0].house);
  for (const dir of [1, -1]) { const s = Math.max(0, ...wall.filter((q) => q.dir === dir).map((q) => q.s)) - 0.5; if (s < 1.5) continue; const m = dir > 0 ? a : b, o = dir > 0 ? b : a, k = Math.min(1, s / l), n = nodes.length; nodes.push([+(nodes[m][0] + (nodes[o][0] - nodes[m][0]) * k).toFixed(2), +(nodes[m][1] + (nodes[o][1] - nodes[m][1]) * k).toFixed(2)]); edges.push([m, n, wide, kind]); left -= s; }
  lost += Math.max(0, left); houses.set(h, (houses.get(h) ?? 0) + Math.max(0, left)); report.cut.push({ house: h, x: +wall[0].x.toFixed(1), z: +wall[0].z.toFixed(1), kind: kinds[kind], why: wall[0].why, l: +l.toFixed(1), left: +left.toFixed(1) });
}
// ---- ways that lie on a deck
const start = nodes.map((_, n) => (n < found.levels.length ? found.levels[n].filter((_, i) => reach.has(found.base[n] + i)) : [])), high = await page.evaluate(({ nodes, edges, start, INDOOR }) => {
  const w = window.__game.campus.engine.ctx.world, out = [], p = { x: 0, y: 0, z: 0 }, C = 0.25, fits = (x, y, z) => { p.x = x; p.y = y; p.z = z; return !w.resolveCapsule(p, 0.28, 1.7) || Math.hypot(p.x - x, p.z - z) < 0.06; };
  /** Does one get down to the ground on foot from where this way is highest above it? Outward in cells of 25 cm, up to 0.45 m up and 0.6 m down at a time. */
  const down = (x0, z0, dx, dz, ys) => {
    let up = 0, best = null; ys.forEach((y, i) => { const t = i / Math.max(1, ys.length - 1), x = x0 + dx * t, z = z0 + dz * t, h = y - w.groundHeight(x, z); if (h > up) { up = h; best = [Math.round(x / C), Math.round(z / C), y]; } }); if (up < 0.3) return true;
    const row = [best], seen = new Set([best[0] + '/' + best[1]]); for (let k = 0; k < row.length && k < 60000; k++) { const [i, j, y] = row[k]; if (k && y - w.groundHeight(i * C, j * C) < 0.12) return true; for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const I = i + a, J = j + b, q = I + '/' + J; if (seen.has(q)) continue; const h = w.floorHeight(I * C, J * C, y + 0.45); if (h - y > 0.45 || y - h > 0.6 || !fits(I * C, h, J * C)) continue; seen.add(q); row.push([I, J, h]); } } return false;
  };
  edges.forEach(([a, b, , kind], e) => {
    const l = Math.hypot(nodes[b][0] - nodes[a][0], nodes[b][1] - nodes[a][1]), n = Math.max(1, Math.ceil(l / 2)), m = Math.max(1, Math.ceil(l / n / 0.4)); if (a === b || kind === INDOOR || l < 0.05) return;
    for (const [from, to] of [[a, b], [b, a]]) for (const first of start[from]) {
      const [x0, z0] = nodes[from], dx = nodes[to][0] - x0, dz = nodes[to][1] - z0, ys = []; let y = first, off = 0, i = 0;
      for (; i <= n * m; i++) { const x = x0 + (dx * i) / (n * m), z = z0 + (dz * i) / (n * m), h = w.floorHeight(x, z, y + 0.8); if (Math.abs(h - y) > 0.62) break; y = h; off = Math.max(off, Math.abs(h - w.floorHeight(x, z, w.groundHeight(x, z) + 2.2))); if (i % m === 0) ys.push(+h.toFixed(2)); }
      if (i <= n * m || (start[to].length && !start[to].some((q) => Math.abs(q - y) < 0.8))) continue; if (off > 0.3 && down(x0, z0, dx, dz, ys)) out.push([e, from === a ? ys : ys.reverse()]); return;
    }
  }); return out;
}, { nodes, edges, start, INDOOR }); for (const [e, ys] of high) edges[e][4] = ys;
{ let m = 0; const l = high.map(([e, ys]) => { const [a, b] = edges[e], d = dist(a, b); m += d; return [d, `${((nodes[a][0] + nodes[b][0]) / 2).toFixed(0)},${((nodes[a][1] + nodes[b][1]) / 2).toFixed(0)} y ${Math.min(...ys).toFixed(1)}…${Math.max(...ys).toFixed(1)}`]; }).sort((p, q) => q[0] - p[0]); console.log(`${high.length} ways on decks, ${Math.round(m)} m: ${l.slice(0, 24).map((q) => `${q[1]} (${q[0].toFixed(0)} m)`).join('; ')}`); }
await browser.close(); await server.close(); rmSync(cacheDir, { recursive: true, force: true });
if (process.argv.includes('--why')) { const l = new Map(); for (let e = 0; e < n0; e++) { if (edges[e][3] === INDOOR) continue; const [a, b] = edges[e], mx = (nodes[a][0] + nodes[b][0]) / 2, mz = (nodes[a][1] + nodes[b][1]) / 2, h = house(mx, mz, 0); if (!h) continue; const k = (h.name || h.id) + (used.has(e) ? ' walked' : ' not reached') + ' ' + kinds[edges[e][3]], q = l.get(k) ?? { l: 0, at: [] }; q.l += dist(a, b); if (q.at.length < 3) q.at.push([Math.round(mx), Math.round(mz), found.levels[a].map((y) => +y.toFixed(1)).join('/')]); l.set(k, q); } for (const [k, q] of [...l].sort((x, y) => y[1].l - x[1].l).slice(0, 45)) console.log(Math.round(q.l), k, JSON.stringify(q.at)); }
nav.uncut = uncut; report.houses = [...houses].sort((p, q) => q[1] - p[1]).map(([n, l]) => [n, Math.round(l)]);
mkdirSync(resolve(root, '.cache/geo'), { recursive: true }); writeFileSync(resolve(root, '.cache/geo/cut_paths.json'), JSON.stringify(report, null, 1));
const TO = process.argv.includes('--to') ? resolve(root, process.argv[process.argv.indexOf('--to') + 1]) : FILE; if (!dry) writeFileSync(TO, JSON.stringify(nav));
console.log(`${Math.round(lost)} m of ways taken out of ${report.houses.length} houses (${report.cut.length} cuts), ${report.opened.length} passages opened, ${report.blocked.length} ways with something else in the way${dry ? ' (dry run, nothing written)' : ''}`);
console.log(report.houses.slice(0, 14).map(([n, l]) => `${n} ${l}`).join(', ')); const why = {}; for (const b of report.blocked) why[`${b.kind} ${b.why}`] = (why[`${b.kind} ${b.why}`] ?? 0) + 1; console.log(why); process.exit(0);
