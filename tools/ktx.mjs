#!/usr/bin/env node
// Encode images to KTX2 with Khronos toktx (kept in .cache/tools/ktx, not shipped).
//   node tools/ktx.mjs out.ktx2 in.png [in2.png …]        several inputs = one 2D array texture, one layer each
//   --linear     data texture (normals, roughness, masks); default is sRGB colour
//   --uastc [L]  high quality (normal maps, faces), about 1 byte/texel before zstd; default is ETC1S, about 0.2–0.3 byte/texel
//   --q N        ETC1S quality 1–255, default 160          --size N  resize to N×N first
//   --normal     store XY only; rebuild Z in the shader (n.z = sqrt(1 - x² - y²)), X in RGB, Y in A for ETC1S / UASTC
// Load with KTX2Loader; its transcoder is served from public/assets/basis/.
import { spawnSync } from 'node:child_process';
import { readdirSync, existsSync, statSync, mkdtempSync, rmSync } from 'node:fs';
import { dirname, resolve, join } from 'node:path';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const find = (d) => { for (const e of existsSync(d) ? readdirSync(d, { withFileTypes: true }) : []) { const p = join(d, e.name); if (e.isDirectory()) { const r = find(p); if (r) return r; } else if (e.name === 'toktx.exe' || e.name === 'toktx') return p; } return null; };
const exe = find(join(root, '.cache/tools/ktx/app')); if (!exe) { console.error('toktx not found in .cache/tools/ktx/app'); process.exit(1); }
const a = process.argv.slice(2), pos = [], o = {};
for (let i = 0; i < a.length; i++) { if (a[i] === '--linear' || a[i] === '--normal') o[a[i].slice(2)] = true; else if (a[i] === '--uastc') o.uastc = /^\d$/.test(a[i + 1] ?? '') ? a[++i] : '2'; else if (a[i].startsWith('--')) o[a[i].slice(2)] = a[++i]; else pos.push(a[i]); }
const [out, ...ins] = pos; const tmp = mkdtempSync(join(tmpdir(), 'ktx-')); const files = [];
for (const [i, f] of ins.entries()) { let s = sharp(f); if (o.size) s = s.resize(+o.size, +o.size, { kernel: 'lanczos3', fit: 'fill' }); const p = join(tmp, `${String(i).padStart(3, '0')}.png`); await s.png().toFile(p); files.push(p); }
const t = ['--t2', '--genmipmap', '--filter', 'lanczos4', '--assign_oetf', o.linear || o.normal ? 'linear' : 'srgb', ...(ins.length > 1 ? ['--layers', String(ins.length)] : [])];
if (o.normal) t.push('--normal_mode', '--normalize');
if (o.uastc) t.push('--encode', 'uastc', '--uastc_quality', o.uastc, '--uastc_rdo_l', '1.0', '--zcmp', '18'); else t.push('--encode', 'etc1s', '--clevel', '2', '--qlevel', String(o.q ?? 160));
const r = spawnSync(exe, [...t, '--', out, ...files], { encoding: 'utf8' }); rmSync(tmp, { recursive: true, force: true });
if (r.status !== 0) { console.error(r.stderr || r.stdout); process.exit(1); } console.log(out, (statSync(out).size / 1024).toFixed(0) + ' KB', ins.length > 1 ? `${ins.length} layers` : '');
