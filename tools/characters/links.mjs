#!/usr/bin/env node
// The last metres between the footways and the doors, so that people go in and out of buildings: the footways of the map mostly pass a door at some distance.
// Runs in the game itself (dev server), because only there it is known where steps, walls, rails and benches are; asks src/play/doors.ts for the way on foot.
//   node tools/characters/links.mjs            writes data/geo-like input for build_life.py: .cache/work/characters/links.json  [[x, z, x, z, …, width], …] from the footway to the door
import { execFileSync } from 'node:child_process'; import { writeFileSync, mkdirSync } from 'node:fs'; import { dirname, join, resolve } from 'node:path'; import { fileURLToPath } from 'node:url';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..'), work = join(root, '.cache/work/characters'); mkdirSync(work, { recursive: true });
const find = async (REACH, WIDE, APART, JOINED) => {
  const M = await import('/src/play/doors.ts'), g = window.__game, w = g.engine.ctx.world, play = window.__ui.host.play; M.onFoot((x, y, z) => play.step(x, y, z));
  const doors = (await M.Doors.load(g.engine.ctx.assets)).all.slice().sort((a, b) => b.w - a.w), nav = await g.engine.ctx.assets.json('world/nav.json'), N = nav.nodes, deg = new Map(), E = [];
  for (const [a, b, wide, k] of nav.edges) { const kind = nav.kinds[k]; if (kind === 'indoor') continue; for (const n of [a, b]) deg.set(n, (deg.get(n) ?? 0) + 1); if (kind !== 'road' && kind !== 'crossing' && a !== b) E.push([N[a][0], N[a][1], N[b][0], N[b][1]]); }
  const ends = [...deg].filter(([, d]) => d === 1).map(([n]) => N[n]), out = [], why = { joined: 0, far: 0, twin: 0, shut: 0, grass: 0, ok: 0 }, r = (v) => Math.round(v * 10) / 10; let t0 = performance.now();
  for (const d of doors) {
    if (d.w < WIDE) continue; if (ends.some((p) => Math.hypot(p[0] - d.x, p[1] - d.z) < JOINED)) { why.joined++; continue; } if (out.some((l) => Math.hypot(l.d.x - d.x, l.d.z - d.z) < APART)) { why.twin++; continue; }
    const f = M.front(d), near = []; for (const [x0, z0, x1, z1] of E) { const ex = x1 - x0, ez = z1 - z0, t = Math.min(1, Math.max(0, ((f.x - x0) * ex + (f.z - z0) * ez) / (ex * ex + ez * ez || 1))), x = x0 + ex * t, z = z0 + ez * t, l = Math.hypot(x - f.x, z - f.z); if (l < REACH && !near.some((q) => Math.hypot(q.x - x, q.z - z) < 1.5)) near.push({ x, z, l }); }
    near.sort((a, b) => a.l - b.l); if (!near.length) { why.far++; continue; } let done = null, soft = false;
    for (const q of near.slice(0, 4)) {
      const c = M.Doors.prototype.tail.call({ all: doors }, q.x, q.z, f.x, f.z); if (!c) continue; const h = (d.heading * Math.PI) / 180, p = [q.x, q.z, ...c, f.x, f.z, d.x + Math.sin(h) * 0.35, d.z - Math.cos(h) * 0.35]; let len = 0, bad = 0, n = 0;
      for (let i = 2; i < p.length; i += 2) { const l = Math.hypot(p[i] - p[i - 2], p[i + 1] - p[i - 1]); len += l; for (let s = 0.25; s < l; s += 0.5) { const k = w.surfaceAt(p[i - 2] + ((p[i] - p[i - 2]) * s) / l, p[i - 1] + ((p[i + 1] - p[i - 1]) * s) / l); n++; if (/grass|turf|mulch|leaves|soil|dirt|water|gravel/.test(k)) bad++; } }
      if (len > REACH * 1.4) continue; if (bad * 0.5 > 4 && bad > 0.4 * n) { soft = true; continue; } done = { d, p, len }; break;
    }
    if (done) { why.ok++; out.push(done); } else if (soft) why.grass++; else why.shut++; if (performance.now() - t0 > 60) { await new Promise((f) => setTimeout(f)); t0 = performance.now(); }
  }
  return 'LINKS' + JSON.stringify({ why, l: out.map(({ d, p }) => [...p.map(r), Math.min(2.4, Math.max(1.4, r(d.w + 0.2)))]), id: out.map(({ d, len }) => [d.id, r(len)]) });
};
const steps = join(work, 'links_steps.json'); writeFileSync(steps, JSON.stringify([{ eval: 'window.__ui?.begin?.(); return ""', wait: 2500 }, { eval: `return await (${find.toString()})(25, 1.2, 5, 4)`, wait: 50 }]));
const said = execFileSync('node', ['tools/shot.mjs', '--page', 'index.html', '--query', 'test&quality=low', '--size', '640x360', '--timeout', '150', '--steps', steps], { cwd: root, encoding: 'utf8', maxBuffer: 1e8 }), line = said.split('\n').find((l) => l.includes('LINKS')); if (!line) { console.error(said.slice(0, 2000)); process.exit(1); }
const r = JSON.parse(JSON.parse(line).step.slice(5)); writeFileSync(join(work, 'links.json'), JSON.stringify(r.l)); writeFileSync(join(work, 'links_id.json'), JSON.stringify(r.id)); console.log(r.why, r.l.length, 'links', Math.round(r.id.reduce((a, b) => a + b[1], 0)), 'm in all');
