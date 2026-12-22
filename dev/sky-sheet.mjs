#!/usr/bin/env node
// Contact sheet of dev/sky.html: one page load, many states.
//   node dev/sky-sheet.mjs out.jpg --hours 8,12,17 --weathers clear,partly --views quad,up [--days 295] [--quality medium] [--cols N] [--size 1280x720] [--thumb 640] [--query "…"]
// Each cell is labelled. Frames are rendered at --size and scaled to --thumb pixels wide.
import { spawnSync } from 'node:child_process';
import { mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..'); const a = process.argv.slice(2), out = a[0], o = {}; for (let i = 1; i < a.length; i += 2) o[a[i].slice(2)] = a[i + 1];
const list = (k, d) => String(o[k] ?? d).split(','); const hours = list('hours', '12').map(Number), weathers = list('weathers', 'clear'), views = list('views', 'quad'), days = list('days', '295').map(Number); const size = o.size ?? '1280x720', [W, H] = size.split('x').map(Number), tw = Number(o.thumb ?? 640), th = Math.round(tw * H / W);
const tmp = `.cache/sky/sheet-${process.pid}`; mkdirSync(resolve(root, tmp), { recursive: true }); const steps = [], cells = [];
for (const v of views) for (const d of days) for (const w of weathers) for (const h of hours) { const f = `${tmp}/${cells.length}.png`; cells.push({ f, label: `${w}  ${Math.floor(h)}:${String(Math.round((h % 1) * 60)).padStart(2, '0')}${days.length > 1 ? `  day ${d}` : ''}${views.length > 1 ? `  ${v}` : ''}` }); steps.push({ eval: `const s=__sky; s.setDay(${d}); s.setTime(${h}); s.setWeather('${w}',0); s.snap(); __view('${v}'); ${o.eval ?? ''}; await new Promise((r) => setTimeout(r, 420)); __stage.post.settle();`, wait: Number(o.wait ?? 350), out: f }); }
writeFileSync(resolve(root, `${tmp}/steps.json`), JSON.stringify(steps));
const r = spawnSync(process.execPath, ['tools/shot.mjs', '--page', 'dev/sky.html', '--query', `quality=${o.quality ?? 'medium'}&${o.query ?? ''}`, '--size', size, '--steps', `${tmp}/steps.json`], { cwd: root, encoding: 'utf8' });
for (const l of (r.stdout + r.stderr).split('\n')) if (l && !l.includes('"saved"') && !/X3595|gradient instruction/.test(l)) console.log(l);
const cols = Number(o.cols ?? (hours.length > 1 ? hours.length : Math.ceil(Math.sqrt(cells.length)))), rows = Math.ceil(cells.length / cols);
const svg = (t) => Buffer.from(`<svg width="${tw}" height="24"><rect width="${t.length * 7.6 + 10}" height="20" fill="#000" opacity=".55"/><text x="5" y="14.5" font-family="Segoe UI,Arial" font-size="13" fill="#fff">${t}</text></svg>`);
const tiles = []; for (const [i, c] of cells.entries()) tiles.push({ input: await sharp(resolve(root, c.f)).resize(tw, th).composite([{ input: svg(c.label), left: 0, top: 0 }]).toBuffer(), left: (i % cols) * (tw + 4), top: Math.floor(i / cols) * (th + 4) });
mkdirSync(dirname(resolve(root, out)), { recursive: true }); await sharp({ create: { width: cols * (tw + 4) - 4, height: rows * (th + 4) - 4, channels: 3, background: '#111' } }).composite(tiles).jpeg({ quality: 90 }).toFile(resolve(root, out)); rmSync(resolve(root, tmp), { recursive: true, force: true }); console.log(out, `${cols}x${rows}`);
