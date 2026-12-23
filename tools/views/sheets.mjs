#!/usr/bin/env node
// All places of the campus in pictures on a few sheets, with their names, to look them over after a rendering: somebody before the lens, a spot inside a wall, a dark one. render.mjs makes them at its end; alone: node tools/views/sheets.mjs [id,id]
// Each place shows its six pictures as in the preview: ahead and to the sides above, behind, up and down below. "+": there are finer ones.
import sharp from 'sharp'; import { mkdirSync, readFileSync, rmSync } from 'node:fs'; import { dirname, resolve } from 'node:path'; import { fileURLToPath } from 'node:url';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..'), W = 384, H = 256, L = 16, COLS = 6, ROWS = 5;
/** Writes .cache/views/sheets/1.jpg and so on; returns how many. */
export async function sheets(only) {
  const dir = resolve(root, '.cache/views/sheets'), list = JSON.parse(readFileSync(resolve(root, 'src/views/net.json'), 'utf8')).places.filter((p) => p.file && (!only || only.includes(p.id))), n = Math.ceil(list.length / (COLS * ROWS)); rmSync(dir, { recursive: true, force: true }); mkdirSync(dir, { recursive: true });
  for (let k = 0; k < n; k++) {
    const part = list.slice(k * COLS * ROWS, (k + 1) * COLS * ROWS), tiles = await Promise.all(part.map(async (p, i) => {
      const b = readFileSync(resolve(root, 'public/views', p.file)), from = 36 + b.readUInt32LE(4), left = (i % COLS) * W, top = Math.floor(i / COLS) * (H + L), name = `<svg width="${W}" height="${L}"><rect width="100%" height="100%" fill="#fff"/><text x="3" y="12" font-family="Arial" font-size="12">${p.id} (${p.x}, ${p.z})${p.sharp ? ' +' : ''}</text></svg>`;
      return [{ input: await sharp(b.subarray(from, from + b.readUInt32LE(8))).resize(W, H).toBuffer(), left, top: top + L }, { input: Buffer.from(name), left, top }];
    }));
    await sharp({ create: { width: COLS * W, height: Math.ceil(part.length / COLS) * (H + L), channels: 3, background: '#000' } }).composite(tiles.flat()).jpeg({ quality: 82 }).toFile(resolve(dir, `${k + 1}.jpg`));
  }
  return n;
}
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) console.log(`${await sheets(process.argv[2]?.split(','))} sheets in .cache/views/sheets`);
