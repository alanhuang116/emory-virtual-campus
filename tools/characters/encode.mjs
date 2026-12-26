#!/usr/bin/env node
// People and bags → the files the game loads (public/assets/characters/).
//   node tools/characters/encode.mjs --bags               simplify bag and prop meshes (before fit_bags.py), encode their textures
//   node tools/characters/encode.mjs [id …] [--jobs N]    people, then people.json from everything that exists (--manifest: people.json only)
//   node tools/characters/encode.mjs --mesh [id …]        the fine meshes alone, when no picture has changed
//   node tools/characters/encode.mjs --things             what lies beside people on the lawn (build_things.py), and the wheelchair (build_chair.py)
//   … --try '[".near",null,"",1536,1024,512,1024,150,130,150]' --out <dir>   one version of these people somewhere else, to compare
// The whole way, from nothing: fetch.py avatars, fetch.py anims → dump_avatars.py → tailor.py (clothes the library does not have) → build_people.py → far.py → build_bags.py → encode.mjs --bags → fit_bags.py → encode.mjs → drape.mjs → through.mjs → twins.mjs (all three always after encode.mjs, --mesh too);
// build_things.py → build_chair.py → encode.mjs --things; build_anim.py (uses gait.py, poses.py, retarget.py); then, with the finished campus, links.mjs → build_life.py → wheels.mjs, and treads.mjs → stairs.mjs; at last portraits.py and credits.py.
// Each person becomes a few gzipped containers, loaded as they come closer: p/<id>.far.bin.gz (levels 2 and 3, 256 px colour, about 50 KB), p/<id>.bin.gz (level 1, 512 px), and p/<id>.mesh.bin.gz
// (levels 0 and 1, and what the face can do) with p/<id>.near.bin.gz (1k maps) for somebody who stands close and for the visitor's own figure.
// Container: [u32 header length][JSON header][chunks]; chunks are meshopt vertex / index streams and KTX2 files.
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, readdirSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { cpus } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gunzipSync, gzipSync } from 'node:zlib';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..'), WORK = join(root, '.cache/work/characters'), OUT = process.env.CH_OUT ? resolve(process.env.CH_OUT) : join(root, 'public/assets/characters');
const TOKTX = join(root, '.cache/tools/ktx/app/bin/toktx.exe');
await MeshoptEncoder.ready; await MeshoptSimplifier.ready;
MeshoptSimplifier.useExperimentalFeatures = true;

/** Position box shared by every vertex buffer: x, z ±1.1 m, y −0.05 … 2.15 m. */
export const BOX = { min: [-1.1, -0.05, -1.1], size: 2.2 };

function readPack(file) {
  const b = readFileSync(file), n = b.readUInt32LE(0), head = JSON.parse(b.subarray(4, 4 + n).toString('utf8')), base = 4 + n, T = { float32: Float32Array, uint32: Uint32Array, uint8: Uint8Array };
  const o = { ...head }; delete o.arrays;
  for (const [k, a] of Object.entries(head.arrays)) { const C = T[a.type], len = a.shape.reduce((x, y) => x * y, 1); o[k] = new C(b.buffer.slice(b.byteOffset + base + a.offset, b.byteOffset + base + a.offset + len * C.BYTES_PER_ELEMENT)); }
  return o;
}
const run = (cmd, args) => new Promise((ok, no) => { const p = spawn(cmd, args); let e = ''; p.stderr.on('data', (d) => (e += d)); p.stdout.on('data', (d) => (e += d)); p.on('close', (c) => (c ? no(new Error(e.slice(0, 800))) : ok())); });

async function ktx(out, png, o) {
  const a = ['--t2', '--genmipmap', '--filter', 'lanczos4', '--assign_oetf', o.linear ? 'linear' : 'srgb', '--encode', 'etc1s', '--clevel', String(o.clevel ?? 3), '--qlevel', String(o.q ?? 160)];
  if (o.rgba) a.push('--target_type', 'RGBA');
  if (o.levels) { a.splice(a.indexOf('--genmipmap'), 1); a.splice(a.indexOf('--filter'), 2); a.push('--mipmap', '--levels', String(png.length)); }
  const from = Array.isArray(png) ? png : [png], h = createHash('sha1').update(a.join(' ')); for (const f of from) h.update(readFileSync(f)); const kept = join(WORK, 'ktx', h.digest('hex') + '.ktx2');   // compressing takes nearly all the time, and most pictures are the same as last time
  if (existsSync(kept)) return readFileSync(kept); await run(TOKTX, [...a, '--', out, ...from]); const r = readFileSync(out); mkdirSync(join(WORK, 'ktx'), { recursive: true }); writeFileSync(`${kept}.${process.pid}`, r); renameSync(`${kept}.${process.pid}`, kept); return r;
}

/** Cut-out hair: shrink with the alpha rescaled so that every mip keeps the same coverage; otherwise hair thins out with distance. */
async function coverageMips(file, size, tmp, ref = 0.5) {
  const files = []; let want = 0;
  for (let s = size, l = 0; s >= 4; s >>= 1, l++) {
    const { data, info } = await sharp(file).resize(s, s, { kernel: 'lanczos3', fit: 'fill' }).raw().toBuffer({ resolveWithObject: true }), n = info.width * info.height;
    const cov = (k) => { let c = 0; for (let i = 0; i < n; i++) if (data[i * 4 + 3] * k >= ref * 255) c++; return c / n; };
    if (l === 0) { const f = await sharp(file).raw().toBuffer(); let c = 0; const m = f.length / 4; for (let i = 0; i < m; i++) if (f[i * 4 + 3] >= ref * 255) c++; want = c / m; }
    let lo = 0.5, hi = 4; for (let i = 0; i < 18; i++) { const k = (lo + hi) / 2; if (cov(k) < want) lo = k; else hi = k; }
    const k = (lo + hi) / 2; for (let i = 0; i < n; i++) data[i * 4 + 3] = Math.min(255, Math.round(data[i * 4 + 3] * k));
    const p = join(tmp, `hair_${size}_${l}.png`); await sharp(data, { raw: { width: s, height: s, channels: 4 } }).png().toFile(p); files.push(p);
  }
  return files;
}

function octahedral(n) {
  const out = new Int16Array((n.length / 3) * 2);
  for (let i = 0, j = 0; i < n.length; i += 3, j += 2) {
    const s = Math.abs(n[i]) + Math.abs(n[i + 1]) + Math.abs(n[i + 2]) || 1; let x = n[i] / s, y = n[i + 1] / s;
    if (n[i + 2] < 0) { const a = (1 - Math.abs(y)) * (x >= 0 ? 1 : -1), b = (1 - Math.abs(x)) * (y >= 0 ? 1 : -1); x = a; y = b; }
    out[j] = Math.round(Math.max(-1, Math.min(1, x)) * 32767); out[j + 1] = Math.round(Math.max(-1, Math.min(1, y)) * 32767);
  }
  return out;
}

/** Levels 0 and 1 over one vertex buffer: heads keep more triangles than bodies, hands fewer. Levels 2 and 3 are meshes of their own (far.py).
 *  The mouth stays closed towards the inside, or the campus shows through an open one: what lies behind the lips counts a tenth, some fifty triangles are left of it. */
function makeLods(m, target) {
  const n = m.pos.length / 3, P = new Float32Array(m.pos), headY = m.gender === 'f' ? 1.44 : 1.5, spot = (v) => [0, 1, 2].map((k) => Math.round(m.pos[v * 3 + k] * 2e4)).join(), skin = new Set(), INNER = 0.1; let lips = -9;
  for (let v = 0; v < n; v++) if (m.kind[v] !== 3) skin.add(spot(v)); else lips = Math.max(lips, m.pos[v * 3 + 2]);
  for (let i = 0; i < n; i++) {
    const y = P[i * 3 + 1], t = Math.min(1, Math.max(0, (y - headY) / 0.08)), hand = Math.min(1, Math.max(0, (Math.abs(P[i * 3]) - 0.5) / 0.06)), s = 1 + 0.9 * t * t * (3 - 2 * t) - 0.35 * hand;
    if (t > 0) { P[i * 3] *= s; P[i * 3 + 2] *= s; P[i * 3 + 1] = headY + (y - headY) * s; } if (m.kind[i] === 3 && !skin.has(spot(i))) P[i * 3 + 2] = lips * s + (P[i * 3 + 2] - lips * s) * INNER;
  }
  const attr = new Float32Array(n * 5); for (let i = 0; i < n; i++) { const w = m.kind[i] === 3 ? INNER : 1; for (let k = 0; k < 3; k++) attr[i * 5 + k] = m.nrm[i * 3 + k] * w; attr[i * 5 + 3] = m.uv[i * 2] * w; attr[i * 5 + 4] = m.uv[i * 2 + 1] * w; }
  const keep = (idx, f) => { const r = []; for (let i = 0; i < idx.length; i += 3) if (f(idx[i])) r.push(idx[i], idx[i + 1], idx[i + 2]); return new Uint32Array(r); }, all = m.cards ?? new Uint32Array(0), hair = keep(all, (v) => m.kind[v] !== 7);
  const [opaque, err] = MeshoptSimplifier.simplifyWithAttributes(new Uint32Array(m.opaque), P, 3, attr, 5, [0.35, 0.35, 0.35, 1.1, 1.1], null, Math.min(m.opaque.length, target.opaque * 3), 0.2, ['Prune']), cards = hair.length ? MeshoptSimplifier.simplifyWithAttributes(hair, P, 3, attr, 5, [0.1, 0.1, 0.1, 0.6, 0.6], null, Math.min(hair.length, target.cards * 3), 0.15, ['Prune'])[0] : hair;
  return [{ opaque: m.opaque, cards: all }, { opaque, cards, err }];
}

/** The baked animation (anim.bin.gz), as far as a tool needs it: skinning matrices, 12 numbers per bone, at t = 0 … 1 of a clip. */
let anim = null;
function moves() { if (!anim) { const b = gunzipSync(readFileSync(join(OUT, 'anim.bin.gz'))), n = b.readUInt32LE(0), h = JSON.parse(b.toString('utf8', 4, 4 + n)); anim = { h, raw: b.subarray(4 + n), use: h.step.flatMap((s, k) => (s ? [k] : [])) }; } return anim; }
function posed(g, clip, t) {
  const { h, raw, use } = moves(), F = h.frames, C = h.channels, c = h.clips.find((x) => x.g === g && x.name === clip), at = Math.round(t * (c.frames - 1)), f = new Float64Array(C), J = h.joints[g], n = J.length, D = [], P = [], M = new Float32Array(n * 12);
  use.forEach((k, j) => { let v = 0, s = 0; for (let i = c.start; i <= c.start + at; i++) { const z = raw[j * F + i] | (raw[(use.length + j) * F + i] << 8), e = (z >> 1) ^ -(z & 1); if (i === c.start) v = e; else { s += e; v += s; } } f[k] = v * h.step[k]; });   // the change of the change was stored; w follows from the rest
  for (let b = 0; b < n; b++) f[b * 4 + 3] = Math.sqrt(Math.max(0, h.quant ** 2 - f[b * 4] ** 2 - f[b * 4 + 1] ** 2 - f[b * 4 + 2] ** 2));
  for (let b = 0; b < n; b++) {
    const l = Math.hypot(f[b * 4], f[b * 4 + 1], f[b * 4 + 2], f[b * 4 + 3]), x = f[b * 4] / l, y = f[b * 4 + 1] / l, z = f[b * 4 + 2] / l, w = f[b * 4 + 3] / l, R = [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], u = h.parent[b];
    if (u < 0) { D.push(R); P.push([0, 1, 2].map((k) => f[C - 3 + k] / h.pos)); } else { const A = D[u], o = [0, 1, 2].map((k) => J[b][k] - J[u][k]); D.push(R.map((_, k) => A[(k / 3 | 0) * 3] * R[k % 3] + A[(k / 3 | 0) * 3 + 1] * R[3 + (k % 3)] + A[(k / 3 | 0) * 3 + 2] * R[6 + (k % 3)])); P.push([0, 1, 2].map((r) => P[u][r] + A[r * 3] * o[0] + A[r * 3 + 1] * o[1] + A[r * 3 + 2] * o[2])); }
    for (let r = 0; r < 3; r++) { const A = D[b]; for (let k = 0; k < 3; k++) M[b * 12 + r * 4 + k] = A[r * 3 + k]; M[b * 12 + r * 4 + 3] = P[b][r] - (A[r * 3] * J[b][0] + A[r * 3 + 1] * J[b][1] + A[r * 3 + 2] * J[b][2]); }
  }
  return M;
}

/**
 * What the face can do (FACE in build_people.py): eight shapes, for each vertex an offset and a change of the normal.  Of every shape the jaw bone takes the part that it can do: chin, lower lip
 * and teeth turn about their hinge.  What is left is a matter of millimetres and fits signed bytes: x of the eight shapes, then y, then z, then the same for the normals.  `jaw`: radians per shape.
 */
const STEP = 8e-5, BEND = 0.01;   // metres and parts of a unit vector per step; people.ts knows them too
function faces(m) {
  const n = m.pos.length / 3, S = m.faces.length, { h } = moves(), jaw = h.bones.indexOf('Jaw'), O = h.joints[m.gender][jaw], hang = new Float64Array(n), jaws = [], out = new Int8Array(n * S * 6), teeth = [], first = new Map(), weld = new Uint32Array(n), step = (x) => Math.max(-127, Math.min(127, Math.round(x))); let top = 0;
  for (let v = 0; v < n; v++) { for (let k = 0; k < 4; k++) if (m.joints[v * 4 + k] === jaw) hang[v] += m.weights[v * 4 + k] / 255; if (hang[v] > 0.9) teeth.push(v); const key = [0, 1, 2].map((k) => Math.round(m.pos[v * 3 + k] * 2e4)).join(); if (!first.has(key)) first.set(key, v); weld[v] = first.get(key); }
  const skin = []; for (let t = 0; t < m.opaque.length; t += 3) { const k = m.kind[m.opaque[t]]; if (k !== 2 && k !== 3) skin.push(m.opaque[t], m.opaque[t + 1], m.opaque[t + 2]); }
  const normals = (P) => { const N = new Float64Array(n * 3); for (let t = 0; t < skin.length; t += 3) { const [a, b, c] = [skin[t], skin[t + 1], skin[t + 2]].map((v) => v * 3), ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx; for (const v of [skin[t], skin[t + 1], skin[t + 2]]) { const o = weld[v] * 3; N[o] += x; N[o + 1] += y; N[o + 2] += z; } } for (let v = 0; v < n; v++) { const o = v * 3, l = Math.hypot(N[o], N[o + 1], N[o + 2]); if (l > 0) for (let k = 0; k < 3; k++) N[o + k] /= l; } return N; }, N0 = normals(m.pos);
  for (let s = 0; s < S; s++) {
    const off = (a) => { let e = 0; const sn = Math.sin(a), cs = Math.cos(a) - 1; for (const v of teeth) { const y = m.pos[v * 3 + 1] - O[1], z = m.pos[v * 3 + 2] - O[2], q = (v * S + s) * 3; e += (m.face[q + 1] - (y * cs - z * sn)) ** 2 + (m.face[q + 2] - (y * sn + z * cs)) ** 2; } return e; };
    let lo = -0.1, hi = 0.5; for (let i = 0; i < 40; i++) { const a = lo + (hi - lo) * 0.382, b = lo + (hi - lo) * 0.618; if (off(a) < off(b)) hi = b; else lo = a; } let a = (lo + hi) / 2; if (Math.abs(a) < 0.004 || !teeth.length) a = 0; jaws.push(+a.toFixed(4)); const sn = Math.sin(a), cs = Math.cos(a) - 1, P = Float64Array.from(m.pos);
    for (let v = 0; v < n; v++) { const y = m.pos[v * 3 + 1] - O[1], z = m.pos[v * 3 + 2] - O[2], q = (v * S + s) * 3, w = hang[v], d = [m.face[q], m.face[q + 1] - w * (y * cs - z * sn), m.face[q + 2] - w * (y * sn + z * cs)]; for (let k = 0; k < 3; k++) { if (Math.abs(d[k]) < 1.2e-4) d[k] = 0; top = Math.max(top, Math.abs(d[k])); P[v * 3 + k] += d[k]; out[(v * 6 + k) * S + s] = step(d[k] / STEP); } }
    const N = normals(P); for (let v = 0; v < n; v++) if (m.kind[v] !== 2 && m.kind[v] !== 3 && m.kind[v] < 6) for (let k = 0; k < 3; k++) { const o = weld[v] * 3 + k, d = N[o] - N0[o]; out[(v * 6 + 3 + k) * S + s] = Math.abs(d) < 0.025 ? 0 : step(d / BEND); }
  }
  return { face: out, jaw: jaws, top };
}
/** Teeth and tongue were baked in a closed mouth, where it is dark; what one sees of them is lit through the open lips, less and less towards the throat. */
function mouth(m) {
  const up = Int32Array.from({ length: m.kind.length }, (_, i) => i), top = (a) => { while (up[a] !== a) a = up[a] = up[up[a]]; return a; }, at = new Map(), T = m.opaque, box = new Map();   // a ring in the lip (off the middle, a few millimetres) hangs in the air when somebody speaks: it is left out
  for (let v = 0; v < m.kind.length; v++) if (m.kind[v] === 3) { const k = [0, 1, 2].map((j) => Math.round(m.pos[v * 3 + j] * 2e4)).join(); if (at.has(k)) up[top(v)] = top(at.get(k)); else at.set(k, v); } for (let t = 0; t < T.length; t += 3) if (m.kind[T[t]] === 3) { up[top(T[t])] = top(T[t + 1]); up[top(T[t + 1])] = top(T[t + 2]); }
  for (let v = 0; v < m.kind.length; v++) if (m.kind[v] === 3) { const r = top(v), x = m.pos[v * 3], b = box.get(r) ?? [9, -9]; box.set(r, [Math.min(b[0], x), Math.max(b[1], x)]); } const ring = (v) => { if (m.kind[v] !== 3) return false; const [a, b] = box.get(top(v)); return b - a < 0.012 && Math.abs(a + b) > 0.016; }; if ([...box.values()].some(([a, b]) => b - a < 0.012 && Math.abs(a + b) > 0.016)) { const keep = []; for (let t = 0; t < T.length; t += 3) if (!ring(T[t])) keep.push(T[t], T[t + 1], T[t + 2]); m.opaque = Uint32Array.from(keep); }
  let front = -9; for (let v = 0; v < m.kind.length; v++) if (m.kind[v] === 3) front = Math.max(front, m.pos[v * 3 + 2]); for (let v = 0; v < m.kind.length; v++) if (m.kind[v] === 3) m.ao[v] = Math.round(255 * 0.8 * Math.exp(-(front - m.pos[v * 3 + 2]) / 0.045));
}

/** Clothes are single sheets: through the gap between collar and neck, under a hem or into an open jacket one would look at nothing and see the campus behind. Triangles whose back
 *  can be seen from anywhere around somebody who stands, walks, talks or sits (drawn from 192 sides on a 2.5 mm grid) get a second, dark face on the inside. */
const MOMENTS = [['idle', 0.2, 16], ['walk', 0.02, 8], ['walk', 0.52, 8], ['talk', 0.4, 8], ['text', 0.5, 8], ['sit', 0.5, 16], ['look', 0.3, 8]];
function lining(m, lods) {
  const n0 = m.pos.length / 3, twin = new Map(), W = 640, H = 860, C = 0.0025, depth = new Float32Array(W * H), who = new Int32Array(W * H), hits = lods.map((l) => new Uint32Array(l.opaque.length / 3)), X = new Float32Array(n0 * 3), q = new Float32Array(n0 * 3);
  for (const [clip, moment, sides] of MOMENTS) {
    const M = posed(m.gender, clip, moment); let cx = 0, cy = 0, cz = 0;
    for (let v = 0; v < n0; v++) { const x = m.pos[v * 3], y = m.pos[v * 3 + 1], z = m.pos[v * 3 + 2]; let a = 0, b = 0, c = 0; for (let k = 0; k < 4; k++) { const w = m.weights[v * 4 + k] / 255; if (!w) continue; const o = m.joints[v * 4 + k] * 12; a += w * (M[o] * x + M[o + 1] * y + M[o + 2] * z + M[o + 3]); b += w * (M[o + 4] * x + M[o + 5] * y + M[o + 6] * z + M[o + 7]); c += w * (M[o + 8] * x + M[o + 9] * y + M[o + 10] * z + M[o + 11]); } X[v * 3] = a; X[v * 3 + 1] = b; X[v * 3 + 2] = c; cx += a / n0; cy += b / n0; cz += c / n0; }
    for (const el of [-14, 9, 34]) for (let k = 0; k < sides; k++) {
      const e = (el * Math.PI) / 180, a = (k + (el === 9 ? 0.5 : 0)) * ((2 * Math.PI) / sides), d = [Math.cos(e) * Math.sin(a), Math.sin(e), Math.cos(e) * Math.cos(a)], r = [Math.cos(a), 0, -Math.sin(a)], u = [d[1] * r[2] - d[2] * r[1], d[2] * r[0] - d[0] * r[2], d[0] * r[1] - d[1] * r[0]];   // towards the eye, to its right, up
      for (let v = 0; v < n0; v++) { const x = X[v * 3] - cx, y = X[v * 3 + 1] - cy, z = X[v * 3 + 2] - cz; q[v * 3] = (x * r[0] + y * r[1] + z * r[2]) / C + W / 2; q[v * 3 + 1] = (x * u[0] + y * u[1] + z * u[2]) / C + H * 0.45; q[v * 3 + 2] = x * d[0] + y * d[1] + z * d[2]; }
      for (const [l, lod] of lods.entries()) {
        const idx = lod.opaque, nt = idx.length / 3, seen = hits[l]; depth.fill(-1e9); who.fill(-1);
        for (let t = 0; t < nt; t++) {
          const a = idx[t * 3] * 3, b = idx[t * 3 + 1] * 3, c = idx[t * 3 + 2] * 3, ax = q[a], ay = q[a + 1], bx = q[b] - ax, by = q[b + 1] - ay, cx = q[c] - ax, cy = q[c + 1] - ay, det = bx * cy - cx * by; if (Math.abs(det) < 1e-6) continue;
          const x0 = Math.max(0, Math.ceil(ax + Math.min(0, bx, cx) - 0.5)), x1 = Math.min(W - 1, Math.floor(ax + Math.max(0, bx, cx) - 0.5)), y0 = Math.max(0, Math.ceil(ay + Math.min(0, by, cy) - 0.5)), y1 = Math.min(H - 1, Math.floor(ay + Math.max(0, by, cy) - 0.5)), za = q[a + 2], zb = q[b + 2] - za, zc = q[c + 2] - za;
          for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const px = x + 0.5 - ax, py = y + 0.5 - ay, v = (px * cy - cx * py) / det, w = (bx * py - px * by) / det; if (v < 0 || w < 0 || v + w > 1) continue; const z = za + v * zb + w * zc, k = y * W + x; if (z > depth[k]) { depth[k] = z; who[k] = det > 0 ? -1 : t; } }
        }
        for (let k = 0; k < who.length; k++) if (who[k] >= 0) seen[who[k]]++;
      }
    }
  }
  const out = lods.map((lod, l) => { const idx = lod.opaque, add = []; let c = 0; for (let t = 0; t < idx.length / 3; t++) { const k = m.kind[idx[t * 3]]; if (hits[l][t] < (k === 4 && m.pos[idx[t * 3] * 3 + 1] > (m.gender === 'f' ? 1.5 : 1.56) ? 60 : 4) || k === 2 || k === 3 || k > 6) continue; c++; for (const j of [0, 2, 1]) { const v = idx[t * 3 + j]; if (!twin.has(v)) twin.set(v, n0 + twin.size); add.push(twin.get(v)); } } return { ...lod, opaque: Uint32Array.from([...idx, ...add]), lined: c }; });   // not eyes, teeth, lashes and glasses; the inside of hair only where a lot of it shows
  const from = [...twin.keys()], o = { ...m }; for (const k of keys(m)) { const w = m[k].length / n0, z = new m[k].constructor(from.length * w); from.forEach((v, i) => { for (let j = 0; j < w; j++) z[i * w + j] = k === 'nrm' || (k === 'face' && j >= w / 2) ? -m[k][v * w + j] : k === 'ao' ? Math.round(m[k][v] * 0.34) : m[k][v * w + j]; }); o[k] = join2(m[k], z); }
  return { m: o, lods: out };
}

/** Put the vertices of the coarse levels first (with `moving`: those of the face before all others), drop unused ones, and pack everything into small integer streams. */
export function packMesh(m, lods, moving = false) {
  const n = m.pos.length / 3, map = new Int32Array(n).fill(-1), F = moving ? m.face.length / n : 0; let c = 0, some = 0;
  if (F) { for (let l = lods.length - 1; l >= 0; l--) for (const k of ['opaque', 'cards']) for (const v of lods[l][k]) if (map[v] < 0) for (let j = v * F; j < v * F + F; j++) if (m.face[j]) { map[v] = c++; break; } some = c; }
  for (let l = lods.length - 1; l >= 0; l--) for (const k of ['opaque', 'cards']) { const [r] = lods[l][k].length ? MeshoptEncoder.reorderMesh(new Uint32Array(lods[l][k]), true, false) : [null]; if (r) { const idx = lods[l][k]; const re = optimise(idx, n); lods[l][k] = re; for (const v of re) if (map[v] < 0) map[v] = c++; } }
  const fine = (x, step) => Math.max(0, Math.min(65532, Math.round(x / step) * step));   // 0.13 mm, an eighth of a texel and a twentieth of a degree are enough, and even numbers pack better
  const old = new Uint32Array(c); for (let i = 0; i < n; i++) if (map[i] >= 0) old[map[i]] = i;
  const pos = new Uint16Array(c * 4), uv = new Uint16Array(c * 2), jo = new Uint8Array(c * 4), we = new Uint8Array(c * 4), on = octahedral(m.nrm), nr = new Int16Array(c * 2);
  for (let i = 0; i < c; i++) {
    const v = old[i]; for (let k = 0; k < 3; k++) pos[i * 4 + k] = fine(((m.pos[v * 3 + k] - BOX.min[k]) / BOX.size) * 65535, 4);
    pos[i * 4 + 3] = m.ao[v] | (m.slot[v] << 8) | (m.kind[v] << 12); nr[i * 2] = Math.min(32736, Math.round(on[v * 2] / 32) * 32); nr[i * 2 + 1] = Math.min(32736, Math.round(on[v * 2 + 1] / 32) * 32);
    uv[i * 2] = fine(m.uv[v * 2] * 65535, 4); uv[i * 2 + 1] = fine(m.uv[v * 2 + 1] * 65535, 4);
    for (let k = 0; k < 4; k++) { jo[i * 4 + k] = m.joints[v * 4 + k]; we[i * 4 + k] = m.weights[v * 4 + k]; }
  }
  const u8 = (a) => new Uint8Array(a.buffer, a.byteOffset, a.byteLength), chunks = [], streams = {};
  const add = (name, bytes) => { streams[name] = chunks.length; chunks.push(Buffer.from(bytes)); };
  add('pos', MeshoptEncoder.encodeVertexBuffer(u8(pos), c, 8)); add('nrm', MeshoptEncoder.encodeVertexBuffer(u8(nr), c, 4)); add('uv', MeshoptEncoder.encodeVertexBuffer(u8(uv), c, 4));
  add('joints', MeshoptEncoder.encodeVertexBuffer(u8(jo), c, 4)); add('weights', MeshoptEncoder.encodeVertexBuffer(u8(we), c, 4));
  if (some) { const f = new Int8Array(some * F); for (let i = 0; i < some; i++) f.set(m.face.subarray(old[i] * F, old[i] * F + F), i * F); add('face', MeshoptEncoder.encodeVertexBuffer(u8(f), some, F)); }
  const all = [], ranges = []; let at = 0;
  for (const l of lods) { const r = {}; for (const k of ['opaque', 'cards']) { const idx = Uint32Array.from(l[k], (v) => map[v]); r[k] = [at, idx.length]; at += idx.length; all.push(idx); } ranges.push(r); }
  const index = new Uint32Array(at); let q = 0; for (const a of all) { index.set(a, q); q += a.length; }
  add('index', MeshoptEncoder.encodeIndexBuffer(u8(index), at, 4)); return { count: c, indexCount: at, lods: ranges, streams, chunks, index, moving: some };
}
function optimise(idx, n) { const [remap] = MeshoptEncoder.reorderMesh(new Uint32Array(idx), true, false); void remap; return idx.slice(); }

function container(head, chunks) {
  let off = 0; head.chunks = chunks.map((c) => { const r = [off, c.length]; off += (c.length + 7) & ~7; return r; });
  let h = Buffer.from(JSON.stringify(head), 'utf8'); h = Buffer.concat([h, Buffer.alloc((8 - ((h.length + 4) & 7)) & 7, 32)]); const n = Buffer.alloc(4); n.writeUInt32LE(h.length);
  return gzipSync(Buffer.concat([n, h, ...chunks.map((c) => Buffer.concat([c, Buffer.alloc((8 - (c.length & 7)) & 7)]))]), { level: 9 });
}

const KEYS = ['pos', 'nrm', 'uv', 'joints', 'weights', 'ao', 'slot', 'kind'], keys = (m) => (m.face ? [...KEYS, 'face'] : KEYS), join2 = (x, y) => { const z = new x.constructor(x.length + y.length); z.set(x); z.set(y, x.length); return z; };
/** Vertices of `f` after those of `m`; only faces move on their own. */
const append = (m, f) => { const o = { ...m }, n = m.pos.length / 3, a = f.pos.length / 3; for (const k of keys(m)) o[k] = join2(m[k], k === 'face' ? new Int8Array((m.face.length / n) * a) : f[k]); return o; };
/** Append the wrapped figure (far.py) as levels 2 and 3. */
function withFar(m, lods, file) {
  const f = readPack(file), base = m.pos.length / 3; return { m: append(m, f), lods: [...lods, ...[f.lod2, f.lod3].map((l) => ({ opaque: Uint32Array.from(l, (v) => v + base), cards: new Uint32Array(0) }))] };
}
/** First vertex and number of those that only these levels use. */
function span(g, levels) { let a = Infinity, b = -1; for (const l of levels) { const [i, n] = g.lods[l].opaque; for (let k = i; k < i + n; k++) { a = Math.min(a, g.index[k]); b = Math.max(b, g.index[k]); } } for (const [l, r] of g.lods.entries()) if (!levels.includes(l)) for (const [i, n] of [r.opaque, r.cards]) for (let k = i; k < i + n; k++) if (g.index[k] >= a && g.index[k] <= b) throw new Error('levels share vertices'); return [a, b - a + 1]; }

/** Append further meshes (bags) to a person's vertex arrays; every part brings its own four levels of detail. */
function withParts(m, lods, file) {
  if (typeof file === 'string' && !existsSync(file)) return { m, lods, names: [] }; const b = typeof file === 'string' ? readPack(file) : file, all = [...lods]; let o = m;
  for (const n of b.parts) {
    const base = o.pos.length / 3; o = append(o, Object.fromEntries(KEYS.map((k) => [k, b[`${n}.${k}`]])));
    for (let l = 0; l < 4; l++) all.push({ opaque: Uint32Array.from(b[`${n}.lod${l}`], (v) => v + base), cards: new Uint32Array(0) });
  }
  return { m: o, lods: all, names: b.parts };
}
/** Ranges of the parts that follow the first `skip` ones, `per` levels each. */
const split = (ranges, names, skip = 4, per = 4) => Object.fromEntries(names.map((n, i) => [n, ranges.slice(skip + i * per, skip + i * per + per)]));

/** Roughness of skin: the scans' gloss maps make it look like wax (0.32 … 0.62), measured skin lies between 0.41 and 0.64. */
const dull = (rough, skin) => Math.round(rough + (Math.min(163, Math.max(105, 105 + (rough - 82) * 0.76)) - rough) * (skin / 255) * (rough > 60 ? 1 : 0));

/** Colour, normal and data maps of one atlas → KTX2 chunks. */
async function maps(D, tmp, chunks, tex, set, c, n, d, q, qn = q, src = '') {
  const put = (k, b) => { tex[k] = chunks.length; chunks.push(b); };
  const ry = async (name, size) => { const f = join(tmp, `${name}_${size}.png`); await sharp(join(D, name + '.png')).resize(size, size, { kernel: 'cubic', fit: 'fill' }).png({ compressionLevel: 1 }).toFile(f); return f; };
  const pair = async (name, size, of = (r, g) => g, calm = false) => {   // two independent numbers, the first in rgb, the second in alpha: ETC1S keeps those apart, but cannot store an edge between two channels of rgb; BC5 / EAC RG on the GPU
    const at = (px) => sharp(join(D, name + '.png')).resize(px, px, { kernel: 'cubic', fit: 'fill' }).removeAlpha().raw().toBuffer(), data = await at(size), n = size * size, o = Buffer.alloc(n * 4);
    const first = calm ? await sharp(await at(size / 2), { raw: { width: size / 2, height: size / 2, channels: 3 } }).resize(size, size, { kernel: 'cubic' }).raw().toBuffer() : data;   // fine grain in the roughness costs bytes and nobody sees it
    for (let i = 0; i < n; i++) { o[i * 4] = o[i * 4 + 1] = o[i * 4 + 2] = calm ? dull(first[i * 3], data[i * 3 + 2]) : first[i * 3]; o[i * 4 + 3] = Math.max(0, Math.min(255, of(data[i * 3], data[i * 3 + 1], data[i * 3 + 2]))); }
    const f = join(tmp, `${name}_${size}.png`); await sharp(o, { raw: { width: size, height: size, channels: 4 } }).png({ compressionLevel: 1 }).toFile(f); return f;
  };
  put('color', await ktx(join(tmp, `${src}c${set}.ktx2`), await ry(src + 'color', c), { q })); put('normal', await ktx(join(tmp, `${src}n${set}.ktx2`), await pair(src + 'normal', n), { q: qn, linear: true, rgba: true })); put('data', await ktx(join(tmp, `${src}d${set}.ktx2`), await pair(src + 'data', d, (_, dyed, skin) => 127.5 + (dyed - skin) / 2, true), { q: 150, linear: true, rgba: true })); return put;   // roughness; skin 0 … plain 0.5 … takes the dye 1
}

const NOTHING = () => ({ pos: new Float32Array(0), nrm: new Float32Array(0), uv: new Float32Array(0), joints: new Uint8Array(0), weights: new Uint8Array(0), ao: new Uint8Array(0), slot: new Uint8Array(0), kind: new Uint8Array(0) });
/** Four levels of detail of a thing, of at most so many triangles each. */
function levels(m, t) {
  const nv = m.pos.length / 3, attr = new Float32Array(nv * 5), W = [0.25, 0.25, 0.25, 0.8, 0.8]; for (let i = 0; i < nv; i++) { attr.set(m.nrm.subarray(i * 3, i * 3 + 3), i * 5); attr[i * 5 + 3] = m.uv[i * 2]; attr[i * 5 + 4] = m.uv[i * 2 + 1]; }
  return t.map((k, l) => { if (!k) return []; if (k * 3 >= m.opaque.length) return [...m.opaque]; let [r] = MeshoptSimplifier.simplifyWithAttributes(m.opaque, m.pos, 3, attr, 5, W, null, k * 3, 0.5, l < 2 ? ['Prune'] : ['Prune', 'Permissive']); if (r.length > k * 3 * 1.3) { const [s2] = MeshoptSimplifier.simplifySloppy(r, m.pos, 3, null, k * 3, 0.5); if (s2.length > 30) r = s2; } return [...r]; });
}

/** What is carried comes in two sizes: colour, relief and data maps. The small one is all that small machines need, and what everybody starts with. */
const HALVES = [['', 1024, 512, 512, 190], ['.far', 512, 256, 256, 120]];
async function halves(id, D, tmp, head, mesh) {
  for (const [set, c, n, d, q] of HALVES) { const chunks = [...mesh], tex = {}; await maps(D, tmp, chunks, tex, id + set, c, n, d, q); const file = container({ ...head, tex }, chunks); writeFileSync(join(OUT, 'p', `${id}${set}.bin.gz`), file); console.log(id + set, (file.length / 1024).toFixed(0), 'KB'); }
}
async function bags() {
  const B = join(WORK, 'bags'), tmp = join(WORK, 'tmp', 'bags'), T = { backpack: ['backpack/mesh.bin', [1900, 560, 150, 40]], messenger: ['kit/messenger.bin', [1000, 340, 100, 28]], phone: ['kit/phone.bin', [60, 28, 12, 0]], umbrella: ['kit/umbrella.bin', [820, 360, 130, 48]] }, out = {}; mkdirSync(tmp, { recursive: true }); mkdirSync(join(OUT, 'p'), { recursive: true });
  for (const [n, [f, t]] of Object.entries(T)) {
    out[n] = levels(readPack(join(B, f)), t);
    console.log(n, out[n].map((x) => x.length / 3).join(' '));
  }
  writeFileSync(join(B, 'lods.json'), JSON.stringify(out));
  for (const n of ['backpack', 'kit']) {
    const chunks = [], head = { id: n, tints: readPack(join(B, n === 'kit' ? 'kit/messenger.bin' : 'backpack/mesh.bin')).tints, vertices: 0, indices: 0, lods: [], streams: {} };
    if (n === 'kit' && existsSync(join(B, 'kit/props.bin'))) { const w = withParts(NOTHING(), [], join(B, 'kit/props.bin')), g = packMesh(w.m, w.lods); chunks.push(...g.chunks); Object.assign(head, { vertices: g.count, indices: g.indexCount, streams: g.streams, parts: split(g.lods, w.names, 0) }); }
    await halves(n, join(B, n), tmp, head, chunks);
  }
  rmSync(tmp, { recursive: true, force: true });
}

/** What people have with them on the lawn: meshes with four levels of detail and one atlas (p/things.bin.gz). The bags among them show the pictures of the bags that are carried. */
async function things() {
  const D = process.env.CH_THINGS ? resolve(process.env.CH_THINGS) : join(WORK, 'bags/things'), tmp = join(WORK, 'tmp', 'things'), b = readPack(join(D, 'things.bin')), T = { rug_a: [1300, 420, 110, 2], rug_b: [1700, 520, 130, 2], book: [174, 60, 12, 0], books: [44, 24, 12, 0], laptop: [24, 24, 12, 0], bottle: [334, 110, 30, 0], cup: [210, 80, 20, 0], pack: [1900, 560, 150, 40], pack_flat: [1800, 520, 140, 36], satchel: [1000, 340, 100, 28] }; mkdirSync(tmp, { recursive: true }); mkdirSync(join(OUT, 'p'), { recursive: true });
  for (const n of b.parts) {
    const m = Object.fromEntries([...KEYS, 'opaque'].map((k) => [k, b[`${n}.${k}`]])), L = b[`${n}.lod0`] ? [0, 1, 2, 3].map((l) => [...b[`${n}.lod${l}`]]) : levels(m, T[n]);   // the wheelchair brings its own
    if (n.startsWith('rug')) { const at = (x, z) => { let best = 0, d = 1e9; for (let v = 0; v < m.pos.length / 3; v++) { const q = (m.pos[v * 3] - x) ** 2 + (m.pos[v * 3 + 2] - z) ** 2 + (m.pos[v * 3 + 1] < -0.005 ? 1 : 0); if (q < d) { d = q; best = v; } } return best; }, [a, c, d, e] = [[-1.2, -1.2], [1.2, -1.2], [1.2, 1.2], [-1.2, 1.2]].map(([x, z]) => at(x, z)); L[3] = [a, d, c, a, e, d]; }   // far away a sheet between its four corners, with the folds in its normal map
    L.forEach((l, k) => { b[`${n}.lod${k}`] = l; }); console.log(n, L.map((l) => l.length / 3).join(' '));
  }
  const w = withParts(NOTHING(), [], b), g = packMesh(w.m, w.lods); console.log(`things: ${g.count} v ${g.indexCount / 3} t`); await halves('things', D, tmp, { id: 'things', tints: {}, vertices: g.count, indices: g.indexCount, streams: g.streams, lods: [], parts: split(g.lods, w.names, 0) }, g.chunks); rmSync(tmp, { recursive: true, force: true });
}

/** Name, levels of detail (null: the fine mesh, in a file of its own), which pictures, then the sizes of colour, normal, data and hair maps, and the quality of ETC1S (1 … 255) for colour, normal and hair. */
const SETS = [['.far', [2, 3], 'far_', 256, 128, 128, 0, 190, 190, 0], ['', [1], '', 512, 256, 256, 256, 170, 160, 170], ['.near', null, '', 1024, 512, 512, 512, 130, 120, 130]], FINE = [0, 1];
async function person(id, SETS_ = SETS, OUT_ = join(OUT, 'p'), fine = SETS_.some((s) => !s[1])) {
  const D = join(WORK, 'people', id), tmp = join(WORK, 'tmp', `${id}_${process.pid}`); mkdirSync(tmp, { recursive: true }); mkdirSync(OUT_, { recursive: true });
  const raw = readPack(join(D, 'mesh.bin')), acts = faces(raw); raw.face = acts.face; mouth(raw); const lined = lining(raw, makeLods(raw, { opaque: 2300, cards: 420 })), body = withFar(lined.m, lined.lods, join(D, 'far.bin')), { m, lods, names } = withParts(body.m, body.lods, join(D, 'bags.bin')), sizes = {}, info = [];
  const some = (levels, moving = false) => { const use = [], many = lods.length / 4; for (let p = 0; p < many; p++) for (const l of levels) use.push(lods[p * 4 + l]); return packMesh(m, use, moving); };
  const meshHead = (g, levels) => ({ levels, vertices: g.count, indices: g.indexCount, lods: g.lods.slice(0, levels.length), parts: split(g.lods, names, levels.length, levels.length), streams: g.streams }), kb = (n) => (n / 1024).toFixed(0);
  if (fine) { const g = some(FINE, true), file = container({ id, ...meshHead(g, FINE), face: { vertices: g.moving, jaw: acts.jaw } }, g.chunks); writeFileSync(join(OUT_, `${id}.mesh.bin.gz`), file); sizes.mesh = `${kb(file.length)} KB, face ${g.moving} v ${kb(g.chunks[g.streams.face].length)}, jaw ${acts.jaw.map((a) => a.toFixed(2)).join(' ')}, rest up to ${(acts.top * 1e3).toFixed(1)} mm`; info.push(`${g.count} v ${g.lods.slice(0, 2).map((l) => l.opaque[1] / 3 + '+' + l.cards[1] / 3).join(' ')}, lined ${lined.lods.map((l) => l.lined).join(' ')}`); }
  for (const [set, levels, src, c, n, d, h, q, qn, qh] of SETS_) {
    const g = levels ? some(levels) : null, chunks = g ? [...g.chunks] : [], tex = {}, put = await maps(D, tmp, chunks, tex, set, c, n, d, q, qn, src), far = levels?.includes(2) ? { far: span(g, [0, 1]) } : {};
    if (m.hair && h) put('hair', await ktx(join(tmp, `h${set}.ktx2`), await coverageMips(join(D, 'hair.png'), h, tmp), { q: qh, rgba: true, levels: true }));
    const file = container({ id, gender: m.gender, tints: m.tints, ...(g ? meshHead(g, levels) : {}), ...far, tex }, chunks);
    writeFileSync(join(OUT_, `${id}${set}.bin.gz`), file); sizes[set || 'light'] = `${kb(file.length)} KB (${Object.entries(tex).map(([k, i]) => `${k} ${kb(chunks[i].length)}`).join(', ')}${g ? `, mesh ${kb(g.chunks.reduce((a, b) => a + b.length, 0))}` : ''})`;
  }
  rmSync(tmp, { recursive: true, force: true });
  console.log(id, info.join(' | '), names.join(' '), JSON.stringify(sizes));
}

const headOf = (file) => { const b = gunzipSync(readFileSync(file)); return JSON.parse(b.toString('utf8', 4, 4 + b.readUInt32LE(0))); };
function manifest() {
  const bags = Object.fromEntries(['backpack', 'kit'].map((n) => [n, headOf(join(OUT, 'p', `${n}.far.bin.gz`)).tints])), { people: cast, dress } = JSON.parse(readFileSync(join(root, 'tools/characters/cast.json'), 'utf8')), base = (id) => Object.fromEntries(Object.entries(cast.find((p) => p.id === id)).filter(([k]) => !dress.includes(k))), people = [], near = [0, 0, 0], short = (t) => JSON.parse(JSON.stringify(t, (_, v) => (typeof v === 'number' ? +v.toPrecision(4) : v)));   // the page reads this list before it can show anybody
  for (const own of cast) {
    const c = own.of ? { ...base(own.of), ...own } : own;   // somebody in other clothes, see people() in common.py
    const [f, dist, fine, mesh] = ['', '.far', '.near', '.mesh'].map((x) => join(OUT, 'p', `${c.id}${x}.bin.gz`)); if (![f, dist, fine, mesh].every(existsSync)) continue; const h = headOf(mesh), light = headOf(f), far = headOf(dist); near[0] = Math.max(near[0], h.vertices); near[1] = Math.max(near[1], h.indices); near[2] = Math.max(near[2], h.face?.vertices ?? 0); const m = readPack(join(WORK, 'people', c.id, 'mesh.bin'));
    people.push({ id: c.id, gender: c.g, role: c.role, label: c.player ?? !c.of ? c.label : undefined, wear: c.wear, outfits: (c.outfits ?? [{}]).map((o) => ({ ...c.base, ...o })), tints: short(m.tints), hair: !!m.hair, bags: c.bags ?? [], height: c.h ?? [0.96, 1.04], pace: c.pace ?? 1, runner: c.runner || undefined, of: c.of, rain: c.rain, only: c.only, sport: c.sport, player: c.player ?? !c.of, zone: c.zone, skirt: c.skirt || undefined, mesh: [light.vertices, light.indices], far: [far.vertices, far.indices], farBytes: statSync(dist).size, bytes: statSync(f).size, nearBytes: statSync(fine).size + statSync(mesh).size });
  }
  const mb = (k) => (people.reduce((a, p) => a + p[k], 0) / 1e6).toFixed(1); writeFileSync(join(OUT, 'people.json'), JSON.stringify({ near, bags, people })); console.log(`people.json: ${people.length} people, near versions up to ${near}, distant ${mb('farBytes')}, light ${mb('bytes')}, near ${mb('nearBytes')} MB`);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  if (process.argv.includes('--bags')) { await bags(); process.exit(0); } if (process.argv.includes('--things')) { await things(); process.exit(0); } if (process.argv.includes('--manifest')) { manifest(); process.exit(0); }
  const a = process.argv.slice(2), alone = a.indexOf('--mesh'); if (alone >= 0) a.splice(alone, 1); const j = a.indexOf('--jobs'); let jobs = Math.min(8, cpus().length); if (j >= 0) { jobs = +a[j + 1]; a.splice(j, 2); }
  const opt = (k) => { const i = a.indexOf(k); return i < 0 ? null : a.splice(i, 2)[1]; }, sets = opt('--try'), out = opt('--out');
  const ids = a.length ? a : readdirSync(join(WORK, 'people')).filter((d) => existsSync(join(WORK, 'people', d, 'mesh.bin'))), q = [...ids];
  await Promise.all(Array.from({ length: jobs }, async () => { for (let id; (id = q.shift()); ) await (sets ? person(id, [JSON.parse(sets)], out) : alone >= 0 ? person(id, [], undefined, true) : person(id)); })); if (!sets) manifest();
}
