#!/usr/bin/env node
// The soft transitions of the interface as tiny pictures: node tools/ui/ramps.mjs   writes src/ui/ramps.css
// A gradient, a blurred shadow or a mask of the stylesheet makes the browser build a program for the graphics card when it is first drawn, 50 to 250 ms each, during which the picture of the campus stands still (measured in
// Chrome 159: linear-gradient 134 ms, one with more than four stops 151, one with round corners 255, radial-gradient 112, a ring as box-shadow round a rounded box 139). Drawing a stretched picture is something it can do from the start.
import sharp from 'sharp'; import { writeFileSync } from 'node:fs';

const NIGHT = [12, 35, 64], DUSK = [4, 10, 22], WHITE = [255, 255, 255], BLUE = [0, 47, 108], YELLOW = [242, 169, 0], clamp = (v) => Math.min(1, Math.max(0, v)), soft = (v) => { const x = clamp(v); return x * x * (3 - 2 * x); };
/** Alpha between stops [place, alpha]. */
const stops = (...s) => (t) => { let i = 0; while (i < s.length - 2 && t > s[i + 1][0]) i++; const [a, u] = s[i], [b, v] = s[i + 1]; return u + (v - u) * clamp((t - a) / (b - a)); };
/** Distance to a box with round corners, in pixels; negative inside. */
const box = (x, y, w, h, r) => { const a = Math.abs(x) - w / 2 + r, b = Math.abs(y) - h / 2 + r; return Math.hypot(Math.max(a, 0), Math.max(b, 0)) + Math.min(Math.max(a, b), 0) - r; };
async function png(w, h, rgb, alpha) { const d = Buffer.alloc(w * h * 4); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = (y * w + x) * 4; d.set(rgb, i); d[i + 3] = Math.round(255 * clamp(alpha((x + 0.5) / w, (y + 0.5) / h, x + 0.5 - w / 2, y + 0.5 - h / 2))); } const b = await sharp(d, { raw: { width: w, height: h, channels: 4 } }).png({ compressionLevel: 9, effort: 10, adaptiveFiltering: true }).toBuffer(); return `url("data:image/png;base64,${b.toString('base64')}")`; }

const plate = (a) => png(30, 30, NIGHT, (_x, _y, x, y) => a * soft(-box(x, y, 30, 30, 13) / 13)), all = {
  'px-night': ['one pixel each, for fields that lie under a part of something', await png(1, 1, NIGHT, () => 1)], 'px-blue': [null, await png(1, 1, BLUE, () => 1)], 'px-white': [null, await png(1, 1, WHITE, () => 1)], 'px-yellow': [null, await png(1, 1, YELLOW, () => 1)],
  'ramp-start': ['the shade the words of the start page stand on', await png(1, 64, NIGHT, (_x, y) => stops([0, 0], [0.34, 0.4], [0.66, 0.74], [1, 0.9])(y))],
  'ramp-names': ['the sky behind the names of the buildings', await png(1, 48, NIGHT, (_x, y) => stops([0, 0.58], [0.4, 0.4], [0.7, 0.14], [1, 0])(y))],
  'ramp-in': ['masks: a row that fades at its ends', await png(32, 1, NIGHT, (x) => x)], 'ramp-out': [null, await png(32, 1, NIGHT, (x) => 1 - x)],
  'ramp-sheen': ['what runs along the line while the campus is put together', await png(96, 1, WHITE, stops([0, 0], [0.3, 0], [0.5, 0.85], [0.7, 0], [1, 0]))],
  'ramp-more': ['there is more to read below', await png(1, 16, WHITE, (_x, y) => 0.42 * y)],
  'shade-round': ['soft shade behind the compass at night', await png(32, 20, DUSK, (x, y) => stops([0, 0.74], [0.48, 0.44], [1, 0], [2, 0])(Math.hypot(2 * x - 1, 2 * y - 1)))],
  'shade-disc': ['under the round map', await png(48, 48, NIGHT, (_x, _y, x, y) => 0.5 * soft((24 - Math.hypot(x, y)) / 6))],
  'plate-dim': ['nine-part plates behind a name, on a bright and on a darkened picture', await plate(0.5)], plate: [null, await plate(0.64)],
  'edge-left': ['the shadow a page throws on the campus beside it', await png(32, 1, NIGHT, (x) => 0.36 * x ** 2)],
};
const css = `/* Made by tools/ui/ramps.mjs, which also says why; do not edit. */\n.em-ui {\n${Object.entries(all).map(([k, [note, url]]) => `${note ? `  /* ${note} */\n` : ''}  --${k}: ${url};`).join('\n')}\n}\n`;
writeFileSync(new URL('../../src/ui/ramps.css', import.meta.url), css); for (const [k, [, url]] of Object.entries(all)) console.log(k.padEnd(12), url.length, 'characters'); console.log('together', css.length);
