// More checks of the real campus with the visitor's own body: every footpath in both directions, somebody who runs about without a plan, and whether one stands on what one sees.
//   node tools/play/check.mjs ways | roam | floats [building or x0,z0,x1,z1]
import * as THREE from 'three';
import { inside, Motor, SPEED, type Wish } from '../src/player/motor.ts';
import { Scout } from '../src/player/scout.ts';
import type { NavFile } from '../src/ui/graph.ts';
import { World } from '../src/world/query.ts';
import { CLIMB, FALL, Felt, S } from './ride-felt.ts';
import { housesOf, namer, part, type Out } from './ride-real.ts';
import { shellsOf } from './ride-shell.ts';
import { sightOf } from './ride-sight.ts';
import { soup, type Real } from './ride-world.ts';

/** Where a run along a stretch of footpath ended, and the deepest fall on it. */
interface Run { ok: boolean; s: number; x: number; y: number; z: number; ux: number; uz: number; fall: number; fx: number; fz: number }
interface Stop { e: number; from: number; r: Run }
const f1 = (v: number): string => v.toFixed(1), at3 = (x: number, y: number, z: number): string => `(${f1(x)}, ${f1(y)}, ${f1(z)})`;

/** Walks every stretch of the footpath map in both directions, from the Quad outwards and on every storey he gets to: what stops him, where he falls, and does the autopilot find a way round? */
export async function ways(R: Real, where = '', speed = String(SPEED.walk)): Promise<Out> {
  const { world, files, things, lib } = R, on = await part(R, where), at = await namer(R), nav = await files.json<NavFile>('world/nav.json'), N = nav.nodes, E = nav.edges, V = +speed, m = new Motor(world), w: Wish = { x: 0, z: 0, speed: 0, face: null, high: false }, q = new THREE.Vector3(), d = new THREE.Vector3();
  const ok = E.map(([a, b, , k]) => nav.kinds[k] !== 'indoor' && inside(N[a][0], N[a][1], m.bounds) && inside(N[b][0], N[b][1], m.bounds) && (on(N[a][0], N[a][1]) || on(N[b][0], N[b][1]))), next: number[][] = N.map(() => []); E.forEach(([a, b], e) => { if (ok[e]) { next[a].push(e); next[b].push(e); } });
  // the storeys of every node, from above
  const levels = N.map(([x, z], i) => { const out: number[] = []; if (!next[i].length) return [0]; const g = world.groundHeight(x, z); for (let y = g + 14, n = 0; n < 12; n++) { const h = world.floorHeight(x, z, y); if (!out.length || out[out.length - 1] - h > 1.7) out.push(h); if (h <= g + 0.02) break; y = h - 0.25; } return out; });
  /** From one node to the next, a little beside the middle of the path. */
  const go = (a: number, y: number, b: number, side: number): Run => {
    const [ax, az] = N[a], [bx, bz] = N[b], l = Math.hypot(bx - ax, bz - az) || 1e-3, ux = (bx - ax) / l, uz = (bz - az) / l, ox = -uz * side, oz = ux * side, p = m.pos; let far = 0, still = 0, fall = 0, fx = 0, fz = 0, top = y, air = false; m.place(ax, y, az, Math.atan2(ux, -uz));
    for (let n = 0; n < (l / V) * 200 + 270; n++) {
      const s = (p.x - ax) * ux + (p.z - az) * uz; if (s >= l - 0.35 && m.grounded) return { ok: true, s, x: p.x, y: p.y, z: p.z, ux, uz, fall, fx, fz };
      if (s > far + 0.05) { far = s; still = 0; } else if (++still > 100) break; if (Math.abs((p.x - ax) * -uz + (p.z - az) * ux) > 1.7) break;
      const t = Math.min(l + 0.3, s + 1), k = Math.max(0, Math.min(1, t / 1.5, (l - t) / 1.5)), dx = ax + ux * t + ox * k - p.x, dz = az + uz * t + oz * k - p.z, far1 = Math.hypot(dx, dz) || 1; w.x = dx / far1; w.z = dz / far1; w.speed = V; m.step(w);
      if (!m.grounded && !air) { air = true; top = p.y; } else if (m.grounded && air) { air = false; if (top - p.y > fall) { fall = top - p.y; fx = p.x; fz = p.z; } }
    } return { ok: false, s: far, x: p.x, y: p.y, z: p.z, ux, uz, fall, fx, fz };
  };
  const base: number[] = []; let total = 0, runs = 0, islands = 0, first = -1; for (const l of levels) { base.push(total); total += l.length; } const seen = new Uint8Array(total), stops: Stop[] = [], falls: Stop[] = [], done = new Set<number>(), todo: [number, number][] = [];
  const begin = (n: number): void => { seen[base[n] + levels[n].length - 1] = 1; todo.push([n, levels[n].length - 1]); while (todo.length) { const [a, i] = todo.pop()!; for (const e of next[a]) {
    const o = E[e][0] === a ? E[e][1] : E[e][0], y = levels[a][i]; let r: Run | null = null; for (const side of E[e][2] > 1.4 ? [0.3, -0.5, 1, -1] : [0, 0.4, -0.4]) { const c = go(a, y, o, side); runs++; if (!r || c.ok || c.s > r.s) r = c; if (c.ok) break; } const f = { e, from: a, r: r! }; if (!r!.ok) stops.push(f); else { if (r!.fall > 0.45) falls.push(f); done.add(e); }
    let j = 0; levels[o].forEach((h, k) => { if (Math.abs(h - r!.y) < Math.abs(levels[o][j] - r!.y)) j = k; }); if (!seen[base[o] + j]) { seen[base[o] + j] = 1; todo.push([o, j]); } } } };
  N.forEach(([x, z], i) => { if (next[i].length && (first < 0 || Math.hypot(x + 60, z - 30) < Math.hypot(N[first][0] + 60, N[first][1] - 30))) first = i; }); if (first >= 0) begin(first); for (let n = 0; n < N.length; n++) if (next[n].length && !levels[n].some((_, i) => seen[base[n] + i])) { islands++; begin(n); }
  const scout = new Scout(world, m), len = (e: number): number => Math.hypot(N[E[e][0]][0] - N[E[e][1]][0], N[E[e][0]][1] - N[E[e][1]][1]);
  /** Metres the way round is longer; "hop": only over something low. */ const round = (s: Stop): string => { const [ax, az] = N[s.from], [bx, bz] = N[E[s.e][0] === s.from ? E[s.e][1] : E[s.e][0]], long = len(s.e) > 44, x = long ? s.r.x : ax, z = long ? s.r.z : az; scout.ask(x, long || s.r.s < 0.3 ? s.r.y : world.floorHeight(ax, az, world.groundHeight(ax, az) + 3), z, bx, bz); while (scout.state === 'busy') scout.work(2000); if (scout.state !== 'found') return 'no way round'; let l = 0, px = x, pz = z; for (let i = 0; i < scout.way.length; i += 2) { l += Math.hypot(scout.way[i] - px, scout.way[i + 1] - pz); px = scout.way[i]; pz = scout.way[i + 1]; } return scout.hops ? 'round it over something low' : `${f1(Math.max(0, l - Math.hypot(bx - x, bz - z)))} m round it`; };
  const walls: Record<string, World> = {}; for (const [k, p] of [['wall', 'ground/solid.bin.gz'], ['building', 'buildings/colliders.bin.gz']]) { const o = (walls[k] = new World(world.terrain)); await soup(files, p, (a, i) => o.addSolid(a, i)); o.build(); }
  const cause = (r: Run): string => { // what stands before him
    const out: string[] = []; for (const k in walls) for (const s of [0, 0.15, 0.3]) { q.set(r.x + r.ux * s, r.y, r.z + r.uz * s); const { x, z } = q; walls[k].resolveCapsule(q, 0.33, 1.75); if (Math.hypot(q.x - x, q.z - z) > 0.012) { out.push(k); break; } }
    let up = 0; for (let s = 0.1; s <= 0.75; s += 0.05) up = Math.max(up, world.floorHeight(r.x + r.ux * s, r.z + r.uz * s, r.y + 4) - r.y); if (up > 0.45) out.push(`a step of ${up.toFixed(2)} m`); if (!out.length && world.surfaceAt(r.x + r.ux * 0.5, r.z + r.uz * 0.5) === 'water') out.push('water');
    if (!out.length) { let b = 1.3; for (const t of things) { const l = Math.hypot(t.x - r.x - r.ux * 0.4, t.z - r.z - r.uz * 0.4); if (l < b) { b = l; out[0] = (lib.types[t.type] as unknown as { n: string }).n; } } } if (!out.length && world.raycast(q.set(r.x, r.y + 1, r.z), d.set(r.ux, 0, r.uz), 1.2)?.surface === 'wood') out.push('trunk'); return out.join(', ') || 'something'; };
  const by = new Map<number, Stop[]>(); for (const s of stops) by.set(s.e, [...(by.get(s.e) ?? []), s]);
  const rows = [...by].map(([e, l]) => ({ both: !done.has(e), l: len(e), text: `${at(l[0].r.x, l[0].r.z)}: ${nav.kinds[E[e][3]]} ${N[E[e][0]].map(f1)} → ${N[E[e][1]].map(f1)}, stopped at ${l.map((s) => at3(s.r.x, s.r.y, s.r.z)).join(' and ')} by ${[...new Set(l.map((s) => cause(s.r)))].join('; ')}; ${round(l[0])}${done.has(e) ? ' (one way only)' : ''}` })).sort((a, b) => +b.both - +a.both || b.l - a.l);
  return { stretches: ok.filter(Boolean).length, runs, islands, blocked: rows.length, inBothDirections: rows.filter((r) => r.both).length, metres: rows.reduce((s, r) => s + r.l, 0).toFixed(0), rows: rows.map((r) => r.text), falls: [...new Map(falls.map((f) => [f.e, f])).values()].sort((a, b) => b.r.fall - a.r.fall).map((f) => `${at(f.r.fx, f.r.fz)}: ${nav.kinds[E[f.e][3]]}, ${f.r.fall.toFixed(2)} m down at (${f1(f.r.fx)}, ${f1(f.r.fz)})`) };
}

/** Somebody runs about without a plan, a minute from every start: what does he fall off, how long does he stand against walls, and does he ever stand in the air? */
export async function roam(R: Real, where = '', pace = 'run', runs = '400', first = '7'): Promise<Out> {
  const { world } = R, on = await part(R, where), at = await namer(R), nav = await R.files.json<NavFile>('world/nav.json'), m = new Motor(world), starts = nav.nodes.filter(([x, z]) => inside(x, z, m.bounds) && on(x, z)), w: Wish = { x: 0, z: -1, speed: SPEED[pace as keyof typeof SPEED], face: null, high: false }, falls: { h: number; x: number; z: number; text: string }[] = [], air: string[] = []; let seed = +first, top = 0, still = 0, metres = 0; const rnd = (): number => (seed = (Math.imul(seed, 1103515245) + 12345) & 0x7fffffff) / 0x7fffffff, T = +runs * 5400;
  if (!starts.length) return { starts: 0 }; m.onLand = (v) => { falls.push({ h: top - m.pos.y, x: m.pos.x, z: m.pos.z, text: `${at(m.pos.x, m.pos.z)}: ${(top - m.pos.y).toFixed(2)} m down, ${f1(v)} m/s, to ${at3(m.pos.x, m.pos.y, m.pos.z)}` }); };
  for (let r = 0; r < +runs; r++) { const n = starts[Math.floor(rnd() * starts.length)]; m.place(n[0], world.floorHeight(n[0], n[1], world.groundHeight(n[0], n[1]) + 1), n[1], rnd() * 6.283); let a = m.yaw, b = 0, hold = 0; top = m.pos.y;
    for (let t = 0; t < 5400; t++) {
      if (t % 30 === 0) b = (b + (rnd() - 0.5) * 1.2) * 0.8; a += b * 0.011; if (m.speed < 0.3 && t > 60) { still++; if (++hold > 45) { a += 1.2 + rnd() * 2.4; hold = b = 0; } } else hold = 0; w.x = Math.sin(a); w.z = -Math.cos(a); const { x, z } = m.pos; m.step(w); top = m.grounded ? m.pos.y : Math.max(top, m.pos.y); metres += Math.hypot(m.pos.x - x, m.pos.z - z);
      if (m.grounded && air.length < 20 && t % 9 === 0) { const y = world.floorHeight(m.pos.x, m.pos.z, m.pos.y + 0.45); if (y < m.pos.y - 0.5) air.push(`${at(m.pos.x, m.pos.z)}: stands ${(m.pos.y - y).toFixed(2)} m over the floor at ${at3(m.pos.x, m.pos.y, m.pos.z)}`); } } }
  const hours = T / 324000; falls.sort((p, q) => q.h - p.h); return { hours: f1(hours), km: f1(metres / 1000), timeStopped: `${((100 * still) / T).toFixed(1)} %`, fallsAnHourOver: Object.fromEntries([0.45, 0.8, 1.35, 2, 3].map((h) => [`${h} m`, +(falls.filter((f) => f.h > h).length / hours).toFixed(1)])), air, falls: falls.filter((f) => f.h > 1.35).slice(0, 40).map((f) => f.text) };
}

/** Does one stand on what one sees? On every floor of a house, a deck or a bridge that he gets to from the Quad (or from the edge of the box): how far the drawn floor lies over or under the one that carries him. */
export async function floats(R: Real, where = '', least = '0.06'): Promise<Out> {
  const { world } = R, at = await namer(R), n4 = where.split(',').map(Number), all = !where, l = all || (n4.length === 4 && n4.every(Number.isFinite)) ? [] : (await housesOf(R)).filter((h) => where.split(',').some((t) => h.slug.includes(t))), [x0, z0, x1, z1] = all ? [-599.5, -939.5, 799.5, 459.5] : l.length ? [Math.min(...l.map((h) => h.bbox[0])) - 15, Math.min(...l.map((h) => h.bbox[2])) - 15, Math.max(...l.map((h) => h.bbox[3])) + 15, Math.max(...l.map((h) => h.bbox[5])) + 15] : n4;
  const f = new Felt(world, await shellsOf(R), x0, z0, x1, z1, 3), { N, M, Y, P } = f, seen = new Uint8Array(N * M), todo: number[] = []; if (all) { const k = f.at(-60, 30) * M; if (f.ok(k)) todo.push(k); } else for (let c = 0; c < N; c++) if (f.edge(c)) for (let k = c * M; k < (c + 1) * M; k++) if (f.ok(k) && !f.inside(k)) todo.push(k); for (const k of todo) seen[k] = 1;
  while (todo.length) { const a = todo.pop()!, c = Math.floor(a / M); for (let s = 0; s < 4; s++) { const n = f.next(c, s); if (n >= 0) for (let b = n * M; b < (n + 1) * M; b++) if (!seen[b] && f.ok(b) && f.pass(a, b)) { seen[b] = 1; todo.push(b); } } }
  const drawn = (await sightOf(R, true)).world, own = new World(world.terrain), built = new World(world.terrain), o = new THREE.Vector3(), off = new Float32Array(N * M).fill(NaN); await soup(R.files, 'ground/walk.bin.gz', (p, i) => own.addSolid(p, i)); own.build(); await soup(R.files, 'buildings/colliders.bin.gz', (p, i) => built.addSolid(p, i)); built.build(); let floors = 0, bad = 0; const all1: number[] = [];
  for (let k = 0; k < N * M; k++) {
    if (!seen[k] || f.inside(k)) continue; const x = P[k * 2], z = P[k * 2 + 1], y = Y[k]; if (Math.abs(y - world.groundHeight(x, z)) < 0.04) continue; const g = own.raycast(o.set(x, y + 0.3, z), FALL, 0.6, false); if (g && Math.abs(g.point.y - y) < 0.04) continue; const t = built.raycast(o.set(x, y + 0.3, z), FALL, 0.6, false); if (!t || Math.abs(t.point.y - y) > 0.04) continue; // the ground draws its own stairs, and what stands about is drawn as it is felt
    floors++; let b = Infinity; for (let from = y + 0.7, i = 0; i < 6; i++) { const h = drawn.raycast(o.set(x, from, z), FALL, from - y + 0.7, false); if (!h) break; if (Math.abs(h.point.y - y) < Math.abs(b)) b = h.point.y - y; from = h.point.y - 0.01; } if (Math.abs(b) > +least) { off[k] = b; bad++; } else all1.push(Math.abs(b));
  }
  const rows: { n: number; text: string }[] = []; for (let k = 0; k < N * M; k++) { if (Number.isNaN(off[k])) continue; const st = [k], none = off[k] === Infinity; let n = 0, x = 0, y = 0, z = 0, sum = 0, lo = 1e9, hi = -1e9; const take = (a: number): void => { n++; x += P[a * 2]; y += Y[a]; z += P[a * 2 + 1]; if (!none) { sum += off[a]; lo = Math.min(lo, off[a]); hi = Math.max(hi, off[a]); } off[a] = NaN; }; take(k);
    while (st.length) { const c = Math.floor(st.pop()! / M); for (let s = 0; s < 4; s++) { const o1 = f.next(c, s); if (o1 >= 0) for (let b = o1 * M; b < (o1 + 1) * M; b++) if (!Number.isNaN(off[b]) && (off[b] === Infinity) === none && (none || off[b] > 0 === sum > 0) && Math.abs(Y[b] - y / n) < 6) { st.push(b); take(b); } } }
    rows.push({ n, text: `${(n * S * S).toFixed(1)} m² of ${at(x / n, z / n)} round ${at3(x / n, y / n, z / n)}: ${none ? 'nothing is drawn under his feet' : `the drawn floor lies ${Math.abs(sum / n).toFixed(2)} m ${sum > 0 ? 'over' : 'under'} it (${lo.toFixed(2)}…${hi.toFixed(2)})`}` }); }
  all1.sort((a, b) => a - b); rows.sort((a, b) => b.n - a.n); void CLIMB; return { floorsLookedAt: `${(floors * S * S).toFixed(0)} m²`, right: `${(100 * (1 - bad / (floors || 1))).toFixed(1)} %, middle ${((all1[all1.length >> 1] ?? 0) * 100).toFixed(1)} cm, 99 of 100 within ${((all1[Math.floor(all1.length * 0.99)] ?? 0) * 100).toFixed(1)} cm`, places: rows.length, rows: rows.filter((r) => r.n > 1).slice(0, 60).map((r) => r.text) };
}
