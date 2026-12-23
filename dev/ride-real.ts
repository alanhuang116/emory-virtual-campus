// Checks of the real campus with the visitor's own body: is there a floor behind every stair, does every footpath let him through, can he get out of everywhere?
// Whoever changes ground, buildings, props or paths repeats them: node tools/play/check.mjs tops | doors | pits [building or x0,z0,x1,z1]; ways | roam | floats are in ride-ways.ts
import * as THREE from 'three';
import { HEIGHT, Motor, RADIUS } from '../src/player/motor.ts';
import { CLIMB, Felt, S } from './ride-felt.ts';
import { shellsOf } from './ride-shell.ts';
import { soup, type Real } from './ride-world.ts';

export type Out = Record<string, unknown>;
interface House { slug: string; name?: string; bbox: number[] }
export const housesOf = (R: Real): Promise<House[]> => R.files.json<House[]>('buildings/buildings.json');
/** Part of the campus: a building by its slug, or a box "x0,z0,x1,z1"; nothing means everything. */
export type Part = (x: number, z: number) => boolean;
export async function part(R: Real, text = ''): Promise<Part> {
  if (!text) return () => true; const n = text.split(',').map(Number); if (n.length === 4 && n.every(Number.isFinite)) return (x, z) => x >= Math.min(n[0], n[2]) && x <= Math.max(n[0], n[2]) && z >= Math.min(n[1], n[3]) && z <= Math.max(n[1], n[3]);
  const l = (await housesOf(R)).filter((h) => text.split(',').some((t) => h.slug === t || h.slug.includes(t))); if (!l.length) throw new Error(`no building called ${text}`); return (x, z) => l.some((h) => x > h.bbox[0] - 3 && x < h.bbox[3] + 3 && z > h.bbox[2] - 3 && z < h.bbox[5] + 3);
}
/** Which building stands here: by the box round it. */
export async function namer(R: Real): Promise<(x: number, z: number) => string> { const l = await housesOf(R); return (x, z) => l.filter((h) => x > h.bbox[0] - 1 && x < h.bbox[3] + 1 && z > h.bbox[2] - 1 && z < h.bbox[5] + 1).map((h) => h.slug).slice(0, 2).join(' / ') || 'ground'; }

/** Upper edges of the ramps that stand for flights of steps: is there a floor behind them? He falls into the gap otherwise. */
export async function tops(R: Real, where = ''): Promise<Out> {
  const { world } = R, on = await part(R, where), at = await namer(R), rows: { by: string; text: string; deep: number }[] = []; let flights = 0;
  for (const path of ['buildings/colliders.bin.gz', 'ground/walk.bin.gz']) await soup(R.files, path, (P, I) => {
    const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), n = new THREE.Vector3(), e = new THREE.Vector3(), seen = new Set<string>();
    for (let t = 0; t < I.length; t += 3) {
      a.fromArray(P, I[t] * 3); b.fromArray(P, I[t + 1] * 3); c.fromArray(P, I[t + 2] * 3); n.copy(b).sub(a).cross(e.copy(c).sub(a)); if (n.length() < 0.1) continue; n.normalize(); if (n.y < 0) n.negate(); if (n.y > 0.97 || n.y < 0.72) continue; // as steep as a stair
      const l = Math.hypot(n.x, n.z), ux = -n.x / l, uz = -n.z / l, hi = Math.max(a.y, b.y, c.y); if (hi - Math.min(a.y, b.y, c.y) < 0.28) continue; const top = [a, b, c].filter((p) => p.y > hi - 0.02); if (top.length < 2) continue;
      const x = (top[0].x + top[1].x) / 2, z = (top[0].z + top[1].z) / 2, wide = Math.hypot(top[0].x - top[1].x, top[0].z - top[1].z), k = `${x.toFixed(1)},${z.toFixed(1)},${hi.toFixed(1)}`; if (wide < 0.6 || seen.has(k) || !on(x, z)) continue; seen.add(k); flights++;
      let gap = 0, deep = 0, back = false; for (let s = 0.03; s <= 1.2; s += 0.04) { const y = world.floorHeight(x + ux * s, z + uz * s, hi + 0.5); if (y < hi - 0.22) { gap = s; deep = Math.max(deep, hi - y); } else if (gap) { back = true; break; } else if (s > 0.35) break; }
      if (gap) rows.push({ by: at(x, z), deep, text: `${at(x, z)}: top edge (${x.toFixed(2)}, ${z.toFixed(2)}) y ${hi.toFixed(2)}, ${wide.toFixed(1)} m wide, uphill (${ux.toFixed(2)}, ${uz.toFixed(2)}): ${back ? `a gap of ${gap.toFixed(2)} m` : 'no floor behind it at all'}, ${deep.toFixed(2)} m deep` });
    }
  });
  rows.sort((p, q) => (p.by < q.by ? -1 : p.by > q.by ? 1 : q.deep - p.deep)); return { flights, withoutFloor: rows.length, rows: rows.map((r) => r.text) };
}

/** Every door of the campus: does something solid stand in it? Behind the doors the houses are hollow, and their floor may lie storeys below. He walks at it, and he runs and jumps at it, in the middle and at both sides. */
export async function doors(R: Real, where = ''): Promise<Out> {
  const { world } = R, on = await part(R, where), at = await namer(R), list = (await R.files.json<{ id: string; name: string; x: number; y: number; z: number; heading: number; w: number }[]>('buildings/doors.json')).filter((d) => on(d.x, d.z)), m = new Motor(world), rows: { by: string; deep: number; text: string }[] = [], far: string[] = []; const p = new THREE.Vector3(); let open = 0;
  for (const d of list) {
    const h = (d.heading * Math.PI) / 180, ox = Math.sin(h), oz = -Math.cos(h); let how = '', deep = 0, stood = 0;
    for (const u of [0, -0.3, 0.3]) for (const jump of [false, true]) {
      const x = d.x + ox * 1.5 - oz * u * d.w, z = d.z + oz * 1.5 + ox * u * d.w; p.set(x, world.floorHeight(x, z, d.y + 0.7), z); if (Math.abs(p.y - d.y) > 1.2) continue; world.resolveCapsule(p, RADIUS, HEIGHT); if (Math.hypot(p.x - x, p.z - z) > 0.4) continue; stood++; m.place(p.x, p.y, p.z, Math.atan2(-ox, oz));
      for (let t = 0; t < 200; t++) { if (jump && t === 25) m.jump(); m.step({ x: -ox, z: -oz, speed: jump ? 3.6 : 1.5, face: null, high: true }); if ((m.pos.x - d.x) * ox + (m.pos.z - d.z) * oz < -0.7 && Math.abs(-(m.pos.x - d.x) * oz + (m.pos.z - d.z) * ox) < d.w) { how ||= jump ? 'jumping' : 'walking'; for (let k = 0; k < 90; k++) m.step({ x: -ox, z: -oz, speed: 0, face: null, high: false }); deep = Math.max(deep, d.y - m.pos.y); break; } }
    }
    const name = `${at(d.x, d.z) === 'ground' ? d.name : at(d.x, d.z)} ${d.id}: (${d.x.toFixed(1)}, ${d.y.toFixed(1)}, ${d.z.toFixed(1)}) heading ${d.heading.toFixed(0)}, ${d.w} m`; if (how) { open++; rows.push({ by: at(d.x, d.z), deep, text: `${name}, ${how}, then ${deep.toFixed(1)} m down` }); } else if (!stood) far.push(name);
  }
  rows.sort((a, b) => (a.by < b.by ? -1 : a.by > b.by ? 1 : b.deep - a.deep)); return { doors: list.length, open, nobodyCanStandBefore: far.length, rows: rows.map((r) => r.text), far };
}

/**
 * Places he gets into and not out of again: yards, parking decks behind their parapets, gaps beside a terrace, and houses with a hole in the wall, for behind their walls they are hollow. The ground is felt every
 * half metre, on two storeys; the campus from the Quad on, a house from the edge of a box 25 m around it. Then the real body tries to get in there: "by walking", "by jumping".
 */
export async function pits(R: Real, where = '', least = '1.5'): Promise<Out> {
  const { world } = R, at = await namer(R), n4 = where.split(',').map(Number), all = !where, l = all || (n4.length === 4 && n4.every(Number.isFinite)) ? [] : (await housesOf(R)).filter((h) => where.split(',').some((t) => h.slug.includes(t))); if (!all && !l.length && n4.length !== 4) throw new Error(`no building called ${where}`);
  const [x0, z0, x1, z1] = all ? [-599.5, -939.5, 799.5, 459.5] : l.length ? [Math.max(-599.5, Math.min(...l.map((h) => h.bbox[0])) - 25), Math.max(-939.5, Math.min(...l.map((h) => h.bbox[2])) - 25), Math.min(799.5, Math.max(...l.map((h) => h.bbox[3])) + 25), Math.min(459.5, Math.max(...l.map((h) => h.bbox[5])) + 25)] : n4;
  const f = new Felt(world, await shellsOf(R), x0, z0, x1, z1, all ? 2 : 4), { N, M, Y, P } = f, seeds: number[] = []; if (all) { const k = f.at(-60, 30) * M; /* `ok` feels the cell; a start nobody has felt would find nothing at all */ if (!f.ok(k)) throw new Error('no floor on the Quad at (-60, 30), where the survey begins'); seeds.push(k); } else for (let c = 0; c < N; c++) if (f.edge(c) && f.ok(c * M) && at(f.x(c), f.z(c)) === 'ground') seeds.push(c * M);
  /** From where he came first, plus one. */ const came = new Int32Array(N * M);
  const flood = (back: boolean): Uint8Array => { const seen = new Uint8Array(N * M), todo = new Int32Array(N * M); let t = 0; for (const k of seeds) { seen[k] = 1; todo[t++] = k; } for (let h = 0; h < t; h++) { const a = todo[h], p = Math.floor(a / M); for (let s = 0; s < 4; s++) { const c = f.next(p, s); if (c < 0) continue; for (let b = c * M; b < (c + 1) * M; b++) if (!seen[b] && f.ok(b) && (back ? f.pass(b, a) : f.pass(a, b))) { seen[b] = 1; if (!back) came[b] = a + 1; todo[t++] = b; } } } return seen; };
  const there = flood(false), home = flood(true), lab = new Int32Array(N * M), found: { n: number; x: number; y: number; z: number; ins: [number, number][]; out: number }[] = [], shut = (k: number): boolean => !!there[k] && !home[k];
  for (let k = 0; k < N * M; k++) {
    if (!shut(k) || lab[k]) continue; const g = { n: 0, x: 0, y: 0, z: 0, ins: [] as [number, number][], out: 99 }, st = [k]; found.push(g); lab[k] = found.length;
    while (st.length) { const a = st.pop()!; g.n++; g.x += P[a * 2]; g.y += Y[a]; g.z += P[a * 2 + 1]; for (let s = 0; s < 4; s++) { const c = f.next(Math.floor(a / M), s); if (c < 0) continue; for (let b = c * M; b < (c + 1) * M; b++) { if (shut(b)) { if (!lab[b] && Math.abs(Y[b] - Y[a]) < CLIMB) { lab[b] = found.length; st.push(b); } } else if (there[b] && home[b]) { if (f.pass(b, a)) g.ins.push([b, a]); if (Y[b] - Y[a] < g.out && f.pass(a, b, 30)) g.out = Y[b] - Y[a]; } } } }
  }
  const m = new Motor(world), rows: string[] = []; let real = 0, area = 0; found.sort((a, b) => b.n - a.n);
  /** The body itself at some of the edges that lead in, first walking, then with a run-up and a jump. */
  const enter = (ins: [number, number][], inside: (k: number) => boolean): string => {
    const some = ins.sort((a, b) => Y[a[0]] - Y[a[1]] - Y[b[0]] + Y[b[1]]).filter((_, i, l) => i % Math.max(1, Math.floor(l.length / 14)) === 0);
    for (const jump of [false, true]) for (const [b, a] of some) {
      const x = P[b * 2], z = P[b * 2 + 1], l = Math.hypot(P[a * 2] - x, P[a * 2 + 1] - z) || 1, ux = (P[a * 2] - x) / l, uz = (P[a * 2 + 1] - z) / l, back = [1.5, 1, 0.5, 0].find((v) => { const h = world.floorHeight(x - ux * v, z - uz * v, Y[b] + 0.5); return Math.abs(h - Y[b]) < 0.4 && f.room(x - ux * v, h, z - uz * v, 0.1); }) ?? 0; m.place(x - ux * back, world.floorHeight(x - ux * back, z - uz * back, Y[b] + 0.5), z - uz * back, Math.atan2(ux, -uz));
      let off = !jump; for (let t = 0; t < 300; t++) { if (!off && t > 8 && (m.pos.x - x) * ux + (m.pos.z - z) * uz > -0.35) { off = true; m.jump(); } m.step({ x: ux, z: uz, speed: t < 110 ? (jump ? 3.6 : 1.5) : 0, face: null, high: true }); if (m.grounded && t > 20 && inside(f.under(m.pos))) return `${jump ? 'jumping' : 'walking'} from (${x.toFixed(1)}, ${Y[b].toFixed(1)}, ${z.toFixed(1)}) to (${m.pos.x.toFixed(1)}, ${m.pos.y.toFixed(1)}, ${m.pos.z.toFixed(1)})`; }
    } return '';
  };
  const spots = (x: number, y: number, z: number, n: number): string => `${(n * S * S).toFixed(0)} m² round (${x.toFixed(0)}, ${y.toFixed(1)}, ${z.toFixed(0)})${at(x, z) === 'ground' ? '' : ` in ${at(x, z)}`}`;
  for (const g of found) { area += g.n * S * S; if (g.n * S * S < +least || !g.ins.length) continue; const id = lab[g.ins[0][1]], how = enter(g.ins, (k) => k >= 0 && lab[k] === id); if (!how) continue; real++; rows.push(`${spots(g.x / g.n, g.y / g.n, g.z / g.n, g.n)}: ${how}; the lowest way out is ${g.out > 30 ? 'none' : `${g.out.toFixed(2)} m high`}`); }
  // The way he came shows the hole in a house.
  const seen = new Uint8Array(N * M), holes = new Map<string, { n: number; x: number; y: number; z: number; way: number[] }>(), houses2: string[] = [];
  for (let j = 0; j < f.H; j += 4) for (let i = 0; i < f.W; i += 4) for (let k = (j * f.W + i) * M, e = k + M; k < e; k++) {
    if (seen[k] || !there[k] || !f.inside(k)) continue; const st = [k]; let n = 0, x = 0, y = 0, z = 0; seen[k] = 1;
    while (st.length) { const a = st.pop()!; n++; x += P[a * 2]; y += Y[a]; z += P[a * 2 + 1]; for (let s = 0; s < 4; s++) { const c = f.next(Math.floor(a / M), s); if (c < 0) continue; for (let b = c * M; b < (c + 1) * M; b++) if (!seen[b] && there[b] && Math.abs(Y[b] - Y[a]) < CLIMB && f.shut(b) > 0.6) { seen[b] = 1; st.push(b); } } }
    const way = [k]; while (came[way[way.length - 1]] && way.length < 4000) way.push(came[way[way.length - 1]] - 1); way.reverse(); let last = 0; for (let i = 0; i < way.length; i++) if (f.outside(way[i])) last = i; const g = way[last], key = `${Math.round(P[g * 2] / 4)},${Math.round(P[g * 2 + 1] / 4)}`, h = holes.get(key); if (h) { h.x += x; h.y += y; h.z += z; h.n += n; } else holes.set(key, { n, x, y, z, way: way.slice(Math.max(0, last - 3), last + 8) });
  }
  /** The body goes that way: does it stand inside in the end? Where it gets no further it jumps, as anybody would. */
  const follow = (way: number[], hole: number): string => {
    m.place(P[way[0] * 2], Y[way[0]], P[way[0] * 2 + 1], 0); let i = 1, still = 0, jumped = 0; for (let t = 0; t < 1500; t++) { const n = way[i], dx = P[n * 2] - m.pos.x, dz = P[n * 2 + 1] - m.pos.z, l = Math.hypot(dx, dz), px = m.pos.x, pz = m.pos.z; if (l < 0.3 && i < way.length - 1) { i++; continue; } m.step({ x: dx / (l || 1), z: dz / (l || 1), speed: l > 0.1 ? 2.4 : 0, face: null, high: true }); still = Math.hypot(m.pos.x - px, m.pos.z - pz) < 0.004 && m.grounded ? still + 1 : 0; if (still === 25) { jumped++; still = 0; if (jumped > 12) return ''; m.jump(); } const k = m.grounded ? f.under(m.pos) : -1; if (k >= 0 && i > hole && there[k] && f.inside(k)) return jumped ? 'jumping' : 'walking'; } return '';
  };
  let open = 0; for (const h of [...holes.values()].sort((a, b) => b.n - a.n)) {
    const x = h.x / h.n, z = h.z / h.n; if (h.n * S * S < 6 || at(x, z) === 'ground') continue; // cars and fences have no outside, and nobody is inside of them
    const i = Math.min(3, h.way.length - 1), g = h.way[i], t = h.way[Math.min(h.way.length - 1, i + 3)], how = follow(h.way, i); if (how) open++; houses2.push(`${spots(x, h.y / h.n, z, h.n)}: through the wall near (${P[g * 2].toFixed(1)}, ${Y[g].toFixed(1)}, ${P[g * 2 + 1].toFixed(1)}) → (${P[t * 2].toFixed(1)}, ${Y[t].toFixed(1)}, ${P[t * 2 + 1].toFixed(1)}), ${how || 'the body does not follow'}`);
  }
  return { area: `${area.toFixed(0)} m² in ${found.length} places without a way out`, heGetsInto: real, rows, holesInHouses: open, houses: houses2 };
}
