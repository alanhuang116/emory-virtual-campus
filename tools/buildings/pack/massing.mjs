// Buildings nobody has modelled yet: arrays from massing.py → the runtime's vertex format. Walls and roofs have one level of detail for all distances;
// plinths, doors, steps, copings and pipes are an entry of their own that is drawn within 200 m.
import { readFileSync } from 'node:fs';
import { frameOf, tangents } from './convert.mjs';
import { readNpz } from './npz.mjs';
import { occluder } from './occluder.mjs';

const STEPS = new Set(JSON.parse(readFileSync(new URL('../materials.json', import.meta.url), 'utf8')).filter((m) => m.name.startsWith('step_')).map((m) => m.id));
const slugOf = (id) => id.replace(/[/#]/g, '-');   // 'way/1#2' is the second part of an outline
const NONE = { pos: new Float32Array(0), idx: new Uint32Array(0) };

/** Those stand-ins whose outline no model covers (skip: ids of OpenStreetMap or lidar). Houses away from the campus are joined in tiles of 128 m (`parts`). */
export function massing(all, skip) {
  const out = [], tiles = new Map(); for (const s of all) { if (skip.has(s.id.split('#')[0])) continue; if (s.entry) { out.push(s.entry); if (s.detail) out.push(s.detail); } else { const g = tiles.get(s.tile); g ? g.push(s.level) : tiles.set(s.tile, [s.level]); } }
  for (const [t, parts] of tiles) { const box = parts[0].chunks[0].slice(4); for (const p of parts) for (let c = 0; c < 3; c++) { box[c] = Math.min(box[c], p.chunks[0][4 + c]); box[c + 3] = Math.max(box[c + 3], p.chunks[0][7 + c]); } out.push({ meta: { massing: true }, slug: `tile_${t}`, kind: '', frame: parts[0].frame, occ: [], levels: [parts[0], parts[0], parts[0]], parts, shadow: NONE, col: NONE, box }); }
  return out;
}

/** Every stand-in in the runtime's format: `entry` near the campus, `tile` and `level` for the others. */
export function standIns(file, F, ground) {
  const z = readNpz(file), meta = JSON.parse(z.meta), out = [];
  /** One mesh of building k: q = '' walls and roofs, 'd' details. */
  const mesh = (m, k, q, fr) => {
    const V = z[`${q}v`].data, I = z[`${q}i`].data, [v0, v1, i0, i1] = [V[k], V[k + 1], I[k] * 3, I[k + 1] * 3], n = v1 - v0, cut = (key, c, a = v0, b = v1) => z[q + key].data.subarray(a * c, b * c), pos = cut('pos', 3), nrm = cut('nrm', 3), em = cut('em', 4), fac = cut('fac', 4), raw = z[`${q}idx`].data.subarray(i0, i1), odd = (i) => F.SPECIAL.has(em[raw[i] * 4]), T3 = Array.from({ length: raw.length / 3 }, (_, t) => t * 3), plain = T3.filter((i) => !odd(i)), idx = Uint32Array.from([...plain, ...T3.filter(odd)].flatMap((i) => [raw[i], raw[i + 1], raw[i + 2]])), box = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]; let uv = cut('uv', 2); fr ??= frameOf(m, pos);
    for (let i = 0; i < n; i++) for (let c = 0; c < 3; c++) { const v = pos[i * 3 + c]; if (v < box[c]) box[c] = v; if (v > box[c + 3]) box[c + 3] = v; }
    const aux = new Uint8Array(n), h = new Float32Array(n), L = new Float32Array(n * 3), O = F.ORIGIN, snap = (v) => Math.round(v * 64) / 64, T = [fr.cos, 0, -fr.sin]; tangents(F, idx, pos, nrm, uv, aux);
    uv = uv.map(snap); for (let i = 0; i < n; i++) if (uv[i * 2] < -16000 && Math.abs(nrm[i * 3 + 1]) > 0.985) aux[i] = F.packTangent([0, Math.sign(nrm[i * 3 + 1]), 0], T, false);   // level faces without coordinates follow the building
    for (let i = 0; i < n; i++) { const x = pos[i * 3] - fr.x, q = pos[i * 3 + 2] - fr.z; L[i * 3] = snap(x * fr.cos - q * fr.sin) + O[0] + 2048; L[i * 3 + 1] = snap(pos[i * 3 + 1] - fr.y) + O[1] + 4096; L[i * 3 + 2] = snap(x * fr.sin + q * fr.cos) + O[2] + 2048; if (Math.abs(nrm[i * 3 + 1]) < 0.3) h[i] = Math.round((ground(pos[i * 3], pos[i * 3 + 2]) + 128) * 8) / 8; }
    const e = F.encode({ n, pos: L, nrm, uv, em, aux, h, fac }); for (let i = 0; i < n; i++) { const x = nrm[i * 3], q = nrm[i * 3 + 2]; F.oct(e.aNrm, i * 2, x * fr.cos - q * fr.sin, nrm[i * 3 + 1], x * fr.sin + q * fr.cos, 32767, 32); }
    // one record per distinct vertex, in the order of first use
    const key = new Map(), order = new Int32Array(n).fill(-1), list = [], ix = new Uint32Array(idx.length); for (let i = 0; i < idx.length; i++) { const v = idx[i]; if (order[v] < 0) { const s = `${e.aPos.subarray(v * 4, v * 4 + 4)}|${e.aUv.subarray(v * 4, v * 4 + 4)}|${e.aNrm.subarray(v * 2, v * 2 + 2)}|${e.aEm.subarray(v * 4, v * 4 + 4)}`; let q = key.get(s); if (q === undefined) { q = list.length; key.set(s, q); list.push(v); } order[v] = q; } ix[i] = order[v]; }
    const pick = (a, c) => { const o = new a.constructor(list.length * c); list.forEach((v, i) => { for (let q = 0; q < c; q++) o[i * c + q] = a[v * c + q]; }); return o; };
    return { level: { n: list.length, aPos: pick(e.aPos, 4), aUv: pick(e.aUv, 4), aNrm: pick(e.aNrm, 2), aEm: pick(e.aEm, 4), idx: ix, chunks: [[0, plain.length * 3, ix.length - plain.length * 3, 0, ...box]], frame: fr }, box, fr, pos, nrm, idx, em };
  };
  meta.forEach((m, k) => {
    const { level, box, fr, pos, nrm, idx } = mesh(m, k, '');
    if (m.close) {
      const shell = { pos: Float32Array.from(pos), idx: Uint32Array.from(idx) }, big = m.core && m.area > 260, d = z.dv.data[k + 1] > z.dv.data[k] ? mesh(m, k, 'd', fr) : null;
      const detail = d && { meta: { massing: true }, slug: `${slugOf(m.id)}-detail`, kind: '', frame: fr, occ: [], levels: [d.level, d.level, null], shadow: NONE, col: solid(d, ground), box: d.box };
      out.push({ id: m.id, detail, entry: { meta: { slug: slugOf(m.id), name: m.name, osmIds: [m.id.split('#')[0]], massing: true, doors: m.doors ?? [] }, slug: slugOf(m.id), kind: '', frame: fr, occ: big ? occluder(shell, m.angle) : [], levels: [level, level, level], shadow: m.core || m.area > 150 ? shell : NONE, col: walls(shell, nrm, WALKED.has(m.id)), box } });
      return;
    }
    out.push({ id: m.id, tile: `${Math.floor((box[0] + box[3]) / 256)}_${Math.floor((box[2] + box[5]) / 256)}`, level });
  });
  return out;
}

/** Collision with details: landings and steps, not the walks (3 cm above the ground), mouldings and lamps. */
function solid({ pos, idx, em }, ground) {
  const p = [], ix = [], at = new Map(); for (let i = 0; i < idx.length; i += 3) {
    if (!STEPS.has(em[idx[i] * 4])) continue; const t = [idx[i], idx[i + 1], idx[i + 2]]; if (t.every((v) => pos[v * 3 + 1] < ground(pos[v * 3], pos[v * 3 + 2]) + 0.06)) continue;
    for (const v of t) { const s = `${pos[v * 3].toFixed(2)},${pos[v * 3 + 1].toFixed(2)},${pos[v * 3 + 2].toFixed(2)}`; let q = at.get(s); if (q === undefined) { q = p.length / 3; at.set(s, q); p.push(pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2]); } ix.push(q); }
  }
  return { pos: Float32Array.from(p), idx: Uint32Array.from(ix) };
}
/** Stand-ins with a public terrace on their roof: Tull Plaza on the Quadrangle Energy Plant, reached over a footbridge. */
const WALKED = new Set(['way/171973383']);
/** Collision: the walls only, nobody walks on these roofs; with `roof` the level faces too. */
function walls({ pos, idx }, nrm, roof = false) {
  const p = [], ix = [], at = new Map(); for (let i = 0; i < idx.length; i += 3) { const up = nrm[idx[i] * 3 + 1]; if (Math.abs(up) > 0.3 && !(roof && up > 0.97)) continue; for (let k = 0; k < 3; k++) { const v = idx[i + k], s = `${pos[v * 3].toFixed(2)},${pos[v * 3 + 1].toFixed(2)},${pos[v * 3 + 2].toFixed(2)}`; let q = at.get(s); if (q === undefined) { q = p.length / 3; at.set(s, q); p.push(pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2]); } ix.push(q); } }
  return { pos: Float32Array.from(p), idx: Uint32Array.from(ix) };
}
