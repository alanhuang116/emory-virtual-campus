// Measure how wide the crown of every model really looks from above, with the game's own renderer, and keep it in crowns.json:
// the radius of a disc that hides as much ground as the crown does, small gaps included. build.mjs passes it on as `rc`, and the runtime
// scales trees so that this radius equals the one measured on the aerial photo.
//   node tools/vegetation/measure.mjs        after build.mjs, whenever shapes or leaf tiles changed; then run build.mjs and assign.py again
import { execFileSync } from 'node:child_process';
import { writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
// the view from straight above is the fifth picture of the lower row, see impostor.ts
const js = `const f = __veg.field, I = f.impostors, out = {}; __kit.models.forEach((m, i) => { const b = I.blocks[i], n = b.w, p = new Uint8Array(n * n * 4); __stage.renderer.readRenderTargetPixels(I.atlasA, b.x + 4 * n, b.y, n, n, p); let a = 0; for (let k = 3; k < p.length; k += 4) a += Math.min(1, Math.max(0, (p[k] / 255 - 0.22) / 0.56)); out[m.id] = +Math.sqrt((a * (2 * m.rb * 1.03 / n) ** 2) / Math.PI).toFixed(2); }); return JSON.stringify(out);`;
const log = execFileSync('node', ['tools/shot.mjs', '--page', 'dev/vegetation.html', '--query', 'show=one&quality=ultra&season=summer&sky=0', '--size', '400x300', '--eval', js], { cwd: root, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] });
const hit = log.split('\n').find((l) => l.includes('"eval"')); if (!hit) throw new Error(log); const rc = JSON.parse(JSON.parse(hit.trim()).eval);
writeFileSync(resolve(root, 'tools/vegetation/crowns.json'), JSON.stringify(rc, null, 1)); console.log(rc);
