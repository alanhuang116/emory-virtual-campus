// How wide the crown of every model really looks from above, kept in crowns.json: the radius of a disc that hides as much ground as the crown does, small gaps included.
// build.mjs passes it on as `rc`, and the game scales trees so that this radius equals the one measured on the aerial photo.
//   node tools/vegetation/pictures.mjs --above; node tools/vegetation/measure.mjs        after build.mjs, whenever shapes or leaf tiles changed; then run build.mjs and assign.py again
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..'), pics = resolve(root, '.cache/vegetation/pics'), { models } = JSON.parse(readFileSync(resolve(pics, 'pics.json'))), file = resolve(root, 'tools/vegetation/crowns.json'), rc = JSON.parse(readFileSync(file));
for (const m of models) {
  const f = resolve(pics, `${m.id}_leaf_4.bin`); if (!existsSync(f)) continue; // the view from straight above, 12 pixels per metre, eight bytes per pixel, the first of them is the cover
  const b = readFileSync(f), w = b.readUInt32LE(0), h = b.readUInt32LE(4); let a = 0; for (let i = 0; i < w * h; i++) a += Math.min(1, Math.max(0, (b[8 + i * 8] / 255 - 0.22) / 0.56));
  const r = +Math.sqrt(a / 144 / Math.PI).toFixed(3); if (Math.abs(r / rc[m.id] - 1) > 0.02) console.log(`${m.id}: ${rc[m.id]} -> ${r}`); rc[m.id] = r;
}
writeFileSync(file, JSON.stringify(rc, null, 1)); console.log(`${models.length} models`);
