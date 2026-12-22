#!/usr/bin/env node
// People and bags → the files the game loads (public/assets/characters/).
//   node tools/characters/encode.mjs --bags               simplify bag and prop meshes (before fit_bags.py), encode their textures
//   node tools/characters/encode.mjs [id …] [--jobs N]    people, then people.json from everything that exists (--manifest: people.json only)
//   … --try '[".hi",[0,1],1536,1024,512,1024,200]' --out <dir>   one version of these people somewhere else, to compare
// Each person becomes a few gzipped containers: p/<id>.bin.gz light, for the crowd (mesh of levels 1 to 3, 512 px colour, 256 px for levels 2 and 3); p/<id>.mesh.bin.gz, the mesh of levels 0 and 1, with
// p/<id>.near.bin.gz, 1k maps for somebody who stands close, or p/<id>.hi.bin.gz, 1.5k maps for the player's own figure (only of people one can play as).
// Container: [u32 header length][JSON header][chunks]; chunks are meshopt vertex / index streams and KTX2 files.
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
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
  await run(TOKTX, [...a, '--', out, ...(Array.isArray(png) ? png : [png])]); return readFileSync(out);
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

/** Levels 0 and 1 over one vertex buffer: heads keep more triangles than bodies, hands fewer. Levels 2 and 3 are meshes of their own (far.py). */
function makeLods(m, target) {
  const n = m.pos.length / 3, P = new Float32Array(m.pos), headY = m.gender === 'f' ? 1.44 : 1.5;
  for (let i = 0; i < n; i++) {
    const y = P[i * 3 + 1], t = Math.min(1, Math.max(0, (y - headY) / 0.08)), hand = Math.min(1, Math.max(0, (Math.abs(P[i * 3]) - 0.5) / 0.06)), s = 1 + 0.9 * t * t * (3 - 2 * t) - 0.35 * hand;
    if (t > 0) { P[i * 3] *= s; P[i * 3 + 2] *= s; P[i * 3 + 1] = headY + (y - headY) * s; }
  }
  const attr = new Float32Array(n * 5); for (let i = 0; i < n; i++) { attr.set(m.nrm.subarray(i * 3, i * 3 + 3), i * 5); attr[i * 5 + 3] = m.uv[i * 2]; attr[i * 5 + 4] = m.uv[i * 2 + 1]; }
  const keep = (idx, f) => { const r = []; for (let i = 0; i < idx.length; i += 3) if (f(idx[i])) r.push(idx[i], idx[i + 1], idx[i + 2]); return new Uint32Array(r); }, all = m.cards ?? new Uint32Array(0), src = keep(m.opaque, (v) => m.kind[v] !== 3), hair = keep(all, (v) => m.kind[v] !== 7);
  const [opaque, err] = MeshoptSimplifier.simplifyWithAttributes(src, P, 3, attr, 5, [0.35, 0.35, 0.35, 1.1, 1.1], null, Math.min(src.length, target.opaque * 3), 0.2, ['Prune']), cards = hair.length ? MeshoptSimplifier.simplifyWithAttributes(hair, P, 3, attr, 5, [0.1, 0.1, 0.1, 0.6, 0.6], null, Math.min(hair.length, target.cards * 3), 0.15, ['Prune'])[0] : hair;
  return [{ opaque: m.opaque, cards: all }, { opaque, cards, err }];
}

/** Put the vertices of the coarse levels first, drop unused ones, and pack everything into small integer streams. */
export function packMesh(m, lods) {
  const n = m.pos.length / 3, map = new Int32Array(n).fill(-1); let c = 0;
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
  const all = [], ranges = []; let at = 0;
  for (const l of lods) { const r = {}; for (const k of ['opaque', 'cards']) { const idx = Uint32Array.from(l[k], (v) => map[v]); r[k] = [at, idx.length]; at += idx.length; all.push(idx); } ranges.push(r); }
  const index = new Uint32Array(at); let q = 0; for (const a of all) { index.set(a, q); q += a.length; }
  add('index', MeshoptEncoder.encodeIndexBuffer(u8(index), at, 4)); return { count: c, indexCount: at, lods: ranges, streams, chunks, index };
}
function optimise(idx, n) { const [remap] = MeshoptEncoder.reorderMesh(new Uint32Array(idx), true, false); void remap; return idx.slice(); }

function container(head, chunks) {
  let off = 0; head.chunks = chunks.map((c) => { const r = [off, c.length]; off += (c.length + 7) & ~7; return r; });
  let h = Buffer.from(JSON.stringify(head), 'utf8'); h = Buffer.concat([h, Buffer.alloc((8 - ((h.length + 4) & 7)) & 7, 32)]); const n = Buffer.alloc(4); n.writeUInt32LE(h.length);
  return gzipSync(Buffer.concat([n, h, ...chunks.map((c) => Buffer.concat([c, Buffer.alloc((8 - (c.length & 7)) & 7)]))]), { level: 9 });
}

const KEYS = ['pos', 'nrm', 'uv', 'joints', 'weights', 'ao', 'slot', 'kind'], join2 = (x, y) => { const z = new x.constructor(x.length + y.length); z.set(x); z.set(y, x.length); return z; };
/** Append the wrapped figure (far.py) as levels 2 and 3. */
function withFar(m, lods, file) {
  const f = readPack(file), base = m.pos.length / 3, o = { ...m }; for (const k of KEYS) o[k] = join2(m[k], f[k]); return { m: o, lods: [...lods, ...[f.lod2, f.lod3].map((l) => ({ opaque: Uint32Array.from(l, (v) => v + base), cards: new Uint32Array(0) }))] };
}
/** First vertex and number of those that only these levels use. */
function span(g, levels) { let a = Infinity, b = -1; for (const l of levels) { const [i, n] = g.lods[l].opaque; for (let k = i; k < i + n; k++) { a = Math.min(a, g.index[k]); b = Math.max(b, g.index[k]); } } for (const [l, r] of g.lods.entries()) if (!levels.includes(l)) for (const [i, n] of [r.opaque, r.cards]) for (let k = i; k < i + n; k++) if (g.index[k] >= a && g.index[k] <= b) throw new Error('levels share vertices'); return [a, b - a + 1]; }

/** Append further meshes (bags) to a person's vertex arrays; every part brings its own four levels of detail. */
function withParts(m, lods, file) {
  if (!existsSync(file)) return { m, lods, names: [] }; const b = readPack(file), all = [...lods], o = { ...m };
  for (const n of b.parts) {
    const base = o.pos.length / 3; for (const k of KEYS) o[k] = join2(o[k], b[`${n}.${k}`]);
    for (let l = 0; l < 4; l++) all.push({ opaque: Uint32Array.from(b[`${n}.lod${l}`], (v) => v + base), cards: new Uint32Array(0) });
  }
  return { m: o, lods: all, names: b.parts };
}
/** Ranges of the parts that follow the first `skip` ones, `per` levels each. */
const split = (ranges, names, skip = 4, per = 4) => Object.fromEntries(names.map((n, i) => [n, ranges.slice(skip + i * per, skip + i * per + per)]));

/** Colour, normal and data maps of one atlas → KTX2 chunks. */
async function maps(D, tmp, chunks, tex, set, c, n, d, q, qn = q, src = '') {
  const put = (k, b) => { tex[k] = chunks.length; chunks.push(b); };
  const ry = async (name, size) => { const f = join(tmp, `${name}_${size}.png`); await sharp(join(D, name + '.png')).resize(size, size, { kernel: 'cubic', fit: 'fill' }).png({ compressionLevel: 1 }).toFile(f); return f; };
  const pair = async (name, size, of = (r, g) => g, calm = false) => {   // two independent numbers, the first in rgb, the second in alpha: ETC1S keeps those apart, but cannot store an edge between two channels of rgb; BC5 / EAC RG on the GPU
    const at = (px) => sharp(join(D, name + '.png')).resize(px, px, { kernel: 'cubic', fit: 'fill' }).removeAlpha().raw().toBuffer(), data = await at(size), n = size * size, o = Buffer.alloc(n * 4);
    const first = calm ? await sharp(await at(size / 2), { raw: { width: size / 2, height: size / 2, channels: 3 } }).resize(size, size, { kernel: 'cubic' }).raw().toBuffer() : data;   // fine grain in the roughness costs bytes and nobody sees it
    for (let i = 0; i < n; i++) { o[i * 4] = o[i * 4 + 1] = o[i * 4 + 2] = first[i * 3]; o[i * 4 + 3] = Math.max(0, Math.min(255, of(data[i * 3], data[i * 3 + 1], data[i * 3 + 2]))); }
    const f = join(tmp, `${name}_${size}.png`); await sharp(o, { raw: { width: size, height: size, channels: 4 } }).png({ compressionLevel: 1 }).toFile(f); return f;
  };
  put(src + 'color', await ktx(join(tmp, `${src}c${set}.ktx2`), await ry(src + 'color', c), { q })); put(src + 'normal', await ktx(join(tmp, `${src}n${set}.ktx2`), await pair(src + 'normal', n), { q: qn, linear: true, rgba: true })); put(src + 'data', await ktx(join(tmp, `${src}d${set}.ktx2`), await pair(src + 'data', d, (_, dyed, skin) => 127.5 + (dyed - skin) / 2, true), { q: 150, linear: true, rgba: true })); return put;   // roughness; skin 0 … plain 0.5 … takes the dye 1
}

async function bags() {
  const B = join(WORK, 'bags'), tmp = join(WORK, 'tmp', 'bags'), T = { backpack: ['backpack/mesh.bin', [1900, 560, 150, 40]], messenger: ['kit/messenger.bin', [1000, 340, 100, 28]], phone: ['kit/phone.bin', [60, 28, 12, 0]], umbrella: ['kit/umbrella.bin', [820, 360, 130, 48]] }, out = {}; mkdirSync(tmp, { recursive: true }); mkdirSync(join(OUT, 'p'), { recursive: true });
  for (const [n, [f, t]] of Object.entries(T)) {
    const m = readPack(join(B, f)), nv = m.pos.length / 3, attr = new Float32Array(nv * 5), W = [0.25, 0.25, 0.25, 0.8, 0.8]; for (let i = 0; i < nv; i++) { attr.set(m.nrm.subarray(i * 3, i * 3 + 3), i * 5); attr[i * 5 + 3] = m.uv[i * 2]; attr[i * 5 + 4] = m.uv[i * 2 + 1]; }
    out[n] = t.map((k, l) => { if (!k) return []; if (k * 3 >= m.opaque.length) return [...m.opaque]; let [r] = MeshoptSimplifier.simplifyWithAttributes(m.opaque, m.pos, 3, attr, 5, W, null, k * 3, 0.5, l < 2 ? ['Prune'] : ['Prune', 'Permissive']); if (r.length > k * 3 * 1.3) { const [s2] = MeshoptSimplifier.simplifySloppy(r, m.pos, 3, null, k * 3, 0.5); if (s2.length > 30) r = s2; } return [...r]; });
    console.log(n, out[n].map((x) => x.length / 3).join(' '));
  }
  writeFileSync(join(B, 'lods.json'), JSON.stringify(out));
  for (const n of ['backpack', 'kit']) {
    const chunks = [], tex = {}, head = { id: n, tints: readPack(join(B, n === 'kit' ? 'kit/messenger.bin' : 'backpack/mesh.bin')).tints, vertices: 0, indices: 0, lods: [], streams: {}, tex };
    if (n === 'kit' && existsSync(join(B, 'kit/props.bin'))) { const e = { pos: new Float32Array(0), nrm: new Float32Array(0), uv: new Float32Array(0), joints: new Uint8Array(0), weights: new Uint8Array(0), ao: new Uint8Array(0), slot: new Uint8Array(0), kind: new Uint8Array(0) }, w = withParts(e, [], join(B, 'kit/props.bin')), g = packMesh(w.m, w.lods); chunks.push(...g.chunks); Object.assign(head, { vertices: g.count, indices: g.indexCount, streams: g.streams, parts: split(g.lods, w.names, 0) }); }
    await maps(join(B, n), tmp, chunks, tex, n, 1024, 512, 512, 190); const file = container(head, chunks); writeFileSync(join(OUT, 'p', `${n}.bin.gz`), file); console.log(n, (file.length / 1024).toFixed(0), 'KB');
  }
  rmSync(tmp, { recursive: true, force: true });
}

/** Name, levels of detail, then the sizes of colour, normal, data and hair maps, and the quality of ETC1S (1 … 255) for colour, normal and hair. */
const SETS = [['', [1, 2, 3], 512, 256, 256, 256, 170, 160, 170], ['.near', null, 1024, 512, 512, 512, 130, 120, 130], ['.hi', null, 1536, 1024, 512, 1024, 150, 130, 150]], FINE = [0, 1];
const NPC = new Set(JSON.parse(readFileSync(join(root, 'tools/characters/cast.json'), 'utf8')).people.filter((p) => p.player === false).map((p) => p.id));
async function person(id, SETS_ = SETS, OUT_ = join(OUT, 'p')) {
  const D = join(WORK, 'people', id), tmp = join(WORK, 'tmp', `${id}_${process.pid}`); mkdirSync(tmp, { recursive: true }); mkdirSync(OUT_, { recursive: true });
  const raw = readPack(join(D, 'mesh.bin')), body = withFar(raw, makeLods(raw, { opaque: 2300, cards: 420 }), join(D, 'far.bin')), { m, lods, names } = withParts(body.m, body.lods, join(D, 'bags.bin')), sizes = {}, info = [];
  const some = (levels) => { const use = [], many = lods.length / 4; for (let p = 0; p < many; p++) for (const l of levels) use.push(lods[p * 4 + l]); return packMesh(m, use); };
  const meshHead = (g, levels) => ({ levels, vertices: g.count, indices: g.indexCount, lods: g.lods.slice(0, levels.length), parts: split(g.lods, names, levels.length, levels.length), streams: g.streams }), kb = (n) => (n / 1024).toFixed(0);
  if (SETS_.some((s) => !s[1])) { const g = some(FINE), file = container({ id, ...meshHead(g, FINE) }, g.chunks); writeFileSync(join(OUT_, `${id}.mesh.bin.gz`), file); sizes.mesh = `${kb(file.length)} KB`; info.push(`${g.count} v ${g.lods.slice(0, 2).map((l) => l.opaque[1] / 3 + '+' + l.cards[1] / 3).join(' ')}`); }
  for (const [set, levels, c, n, d, h, q, qn, qh] of SETS_) {
    if (set === '.hi' && NPC.has(id)) { rmSync(join(OUT_, `${id}.hi.bin.gz`), { force: true }); continue; }
    const g = levels ? some(levels) : null, chunks = g ? [...g.chunks] : [], tex = {}, put = await maps(D, tmp, chunks, tex, set, c, n, d, q, qn), far = levels?.includes(2) ? { far: span(g, [levels.indexOf(2), levels.indexOf(3)]) } : {}; if (far.far) await maps(D, tmp, chunks, tex, set, 256, 128, 128, 190, 190, 'far_');
    if (m.hair) put('hair', await ktx(join(tmp, `h${set}.ktx2`), await coverageMips(join(D, 'hair.png'), h, tmp), { q: qh, rgba: true, levels: true }));
    const file = container({ id, gender: m.gender, tints: m.tints, ...(g ? meshHead(g, levels) : {}), ...far, tex }, chunks);
    writeFileSync(join(OUT_, `${id}${set}.bin.gz`), file); sizes[set || 'light'] = `${kb(file.length)} KB (${Object.entries(tex).map(([k, i]) => `${k} ${kb(chunks[i].length)}`).join(', ')}${g ? `, mesh ${kb(g.chunks.reduce((a, b) => a + b.length, 0))}` : ''})`;
  }
  rmSync(tmp, { recursive: true, force: true });
  console.log(id, info.join(' | '), names.join(' '), JSON.stringify(sizes));
}

function manifest() {
  const cast = JSON.parse(readFileSync(join(root, 'tools/characters/cast.json'), 'utf8')).people, people = [], near = [0, 0];
  for (const c of cast) {
    const f = join(OUT, 'p', `${c.id}.bin.gz`), fine = join(OUT, 'p', `${c.id}.near.bin.gz`), mesh = join(OUT, 'p', `${c.id}.mesh.bin.gz`); if (![f, fine, mesh].every(existsSync)) continue; const headOf = (x) => { const b = gunzipSync(readFileSync(x)); return JSON.parse(b.toString('utf8', 4, 4 + b.readUInt32LE(0))); }, h = headOf(mesh), light = headOf(f); near[0] = Math.max(near[0], h.vertices); near[1] = Math.max(near[1], h.indices); const m = readPack(join(WORK, 'people', c.id, 'mesh.bin'));
    people.push({ id: c.id, gender: c.g, role: c.role, label: c.label, wear: c.wear, outfits: (c.outfits ?? [{}]).map((o) => ({ ...c.base, ...o })), tints: m.tints, hair: !!m.hair, bags: c.bags ?? [], height: c.h ?? [0.96, 1.04], pace: c.pace ?? 1, runner: c.runner || undefined, player: c.player ?? true, zone: c.zone, mesh: [light.vertices, light.indices], bytes: statSync(f).size, nearBytes: statSync(fine).size + statSync(mesh).size });
  }
  writeFileSync(join(OUT, 'people.json'), JSON.stringify({ near, people })); console.log(`people.json: ${people.length} people, near versions up to ${near}, light set ${(people.reduce((a, p) => a + p.bytes, 0) / 1e6).toFixed(1)} MB`);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  if (process.argv.includes('--bags')) { await bags(); process.exit(0); } if (process.argv.includes('--manifest')) { manifest(); process.exit(0); }
  const a = process.argv.slice(2), j = a.indexOf('--jobs'); let jobs = Math.min(8, cpus().length); if (j >= 0) { jobs = +a[j + 1]; a.splice(j, 2); }
  const opt = (k) => { const i = a.indexOf(k); return i < 0 ? null : a.splice(i, 2)[1]; }, sets = opt('--try'), out = opt('--out');
  const ids = a.length ? a : readdirSync(join(WORK, 'people')).filter((d) => existsSync(join(WORK, 'people', d, 'mesh.bin'))), q = [...ids];
  await Promise.all(Array.from({ length: jobs }, async () => { for (let id; (id = q.shift()); ) await (sets ? person(id, [JSON.parse(sets)], out) : person(id)); })); if (!sets) manifest();
}
