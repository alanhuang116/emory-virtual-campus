#!/usr/bin/env node
// Everything that is heard, for a release. Neither belongs into the project: together they are larger than all the rest of it.
//   node tools/voice/pack.mjs [--out .cache/voice] [--partly]
//     voice.tar        the recordings and their two lists, as they lie beside the campus: unpacked in the folder of a finished build it gives voice/index.en.bin, voice/en-f1/….mp3 …
//     voice-cast.tar   the reference recordings of the fourteen voices and of the understudy of one: without them no line could ever be added in the same voices (put into .cache/voice/cast)
//     voice-zh-g.tar   the Chinese pages read by the other voice of the guide, a man (cast.json: `spare`; since 29 December 2026 the woman has the part), if he is there (record.py … --site .cache/voice/spare): unpacked over the first he has the part, and nothing else changes
//     voice.sha256     the sums of all, as `sha256sum -c` reads them
// The same recordings always give the same file. Before that everything is counted: a line of lines.json without its recording, a recording nobody asks for or one that is missing in the lists stops the work, unless --partly.
import { createHash } from 'node:crypto'; import { closeSync, existsSync, openSync, readFileSync, readdirSync, writeFileSync, writeSync } from 'node:fs'; import { dirname, join, resolve } from 'node:path'; import { fileURLToPath } from 'node:url';
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..'), CACHE = join(ROOT, '.cache/voice'), SITE = join(CACHE, 'site'), at = process.argv.indexOf('--out'), OUT = at < 0 ? CACHE : resolve(process.argv[at + 1]), SEATS = ['f1', 'f2', 'm1', 'm2', 'p1', 'p2', 'g'], DAY = Date.UTC(2026, 11, 29) / 1000;

// ---- is everything there ----
const lines = JSON.parse(readFileSync(join(CACHE, 'lines.json'), 'utf8')), want = new Set(lines.map((l) => `${l.voice}/${l.key}`)), have = new Map(), wrong = [];
for (const v of readdirSync(SITE, { withFileTypes: true })) if (v.isDirectory()) for (const f of readdirSync(join(SITE, v.name))) if (f.endsWith('.mp3')) have.set(`${v.name}/${f.slice(0, -4)}`, readFileSync(join(SITE, v.name, f)));
for (const n of want) if (!have.has(n)) wrong.push(`not recorded: ${n}`); for (const [n, b] of have) { if (!want.has(n)) wrong.push(`nobody asks for: ${n}`); if (b.length < 900 || b[0] !== 0xff || (b[1] & 0xe0) !== 0xe0) wrong.push(`no sound in: ${n} (${b.length} bytes)`); }
let seconds = 0; for (const lang of ['en', 'zh']) { // the two lists, read as src/audio/voices.ts reads them
  const b = readFileSync(join(SITE, `index.${lang}.bin`)); let o = 0; for (const s of SEATS) { const n = b.readUInt32LE(o), low = new Set(); o += 4; for (let i = 0; i < n; i++) { low.add(b.readUInt32LE(o + i * 4)); seconds += b.readUInt16LE(o + n * 4 + i * 2) / 100; } o += n * 4 + (n + (n & 1)) * 2; const all = [...have.keys()].filter((k) => k.startsWith(`${lang}-${s}/`)); if (low.size !== n) wrong.push(`${lang}-${s}: two names with the same lower half`); if (all.length !== n || all.some((k) => !low.has(parseInt(k.split('/')[1], 36) % 4294967296))) wrong.push(`${lang}-${s}: ${all.length} recordings, ${n} in the list`); } if (o !== b.length) wrong.push(`index.${lang}.bin: ${b.length - o} bytes too many`);
}
if (wrong.length) { console.log(`${wrong.length} things are not right:\n  ${wrong.slice(0, 20).join('\n  ')}`); if (!process.argv.includes('--partly')) process.exit(1); }

// ---- one file after the other, each behind a head of 512 bytes ----
function tar(file, entries) {
  const to = openSync(file, 'w'), sum = createHash('sha256'); let size = 0; const put = (b) => { for (let o = 0; o < b.length; ) o += writeSync(to, b, o); sum.update(b); size += b.length; };
  for (const [name, body] of entries) { const h = Buffer.alloc(512), oct = (v, o, n) => h.write(`${v.toString(8).padStart(n - 1, '0')}\0`, o, 'latin1'); h.write(name, 0, 'latin1'); oct(body ? 0o644 : 0o755, 100, 8); oct(0, 108, 8); oct(0, 116, 8); oct(body?.length ?? 0, 124, 12); oct(DAY, 136, 12); h.write(' '.repeat(8), 148); h.write(body ? '0' : '5', 156); h.write('ustar\u000000', 257, 'latin1'); let c = 0; for (const q of h) c += q; h.write(`${c.toString(8).padStart(6, '0')}\0 `, 148, 'latin1'); put(h); if (body) { put(body); if (body.length % 512) put(Buffer.alloc(512 - (body.length % 512))); } }
  put(Buffer.alloc(1024)); closeSync(to); return { size, sum: sum.digest('hex') };
}
const names = [...have.keys()].sort(), dirs = [...new Set(names.map((n) => n.split('/')[0]))], list = ['en', 'zh'].map((l) => [`voice/index.${l}.bin`, readFileSync(join(SITE, `index.${l}.bin`))]);
const a = tar(join(OUT, 'voice.tar'), [['voice/', null], ...list, ...dirs.flatMap((d) => [[`voice/${d}/`, null], ...names.filter((n) => n.startsWith(`${d}/`)).map((n) => [`voice/${n}.mp3`, have.get(n)])])]), cast = readdirSync(join(CACHE, 'cast')).filter((f) => /\.(wav|json)$/.test(f)).sort(), b = tar(join(OUT, 'voice-cast.tar'), [['cast/', null], ...cast.map((f) => [`cast/${f}`, readFileSync(join(CACHE, 'cast', f))])]);
// ---- the understudy: her recordings, and the list of her language with her lengths in it ----
const spare = []; for (const [name, { spare: part }] of Object.entries(JSON.parse(readFileSync(join(ROOT, 'tools/voice/cast.json'), 'utf8')))) if (part && existsSync(join(CACHE, 'spare', part))) {
  const own = JSON.parse(readFileSync(join(CACHE, 'spare/made.json'), 'utf8')), mine = lines.filter((l) => l.voice === part), gone = mine.filter((l) => !own[`${part}/${l.key}`] || !existsSync(join(CACHE, 'spare', part, `${l.key}.mp3`))), [lang, seat] = part.split('-'); if (gone.length) { console.log(`${name}: ${gone.length} of ${mine.length} pages are missing, so she gets no archive`); continue; }
  const old = readFileSync(join(SITE, `index.${lang}.bin`)), rows = mine.map((l) => [parseInt(l.key, 36) % 4294967296, Math.round(own[`${part}/${l.key}`][1] * 100)]).sort((x, y) => x[0] - y[0]), out = []; let o = 0; for (const s of SEATS) { const n = old.readUInt32LE(o), end = o + 4 + n * 4 + (n + (n & 1)) * 2; if (s !== seat) out.push(old.subarray(o, end)); else { const h = Buffer.alloc(4 + rows.length * 4 + (rows.length + (rows.length & 1)) * 2); h.writeUInt32LE(rows.length, 0); rows.forEach(([k, c], i) => { h.writeUInt32LE(k, 4 + i * 4); h.writeUInt16LE(c, 4 + rows.length * 4 + i * 2); }); out.push(h); } o = end; }
  const file = `voice-${name}.tar`, c = tar(join(OUT, file), [['voice/', null], [`voice/index.${lang}.bin`, Buffer.concat(out)], [`voice/${part}/`, null], ...mine.map((l) => l.key).sort().map((k) => [`voice/${part}/${k}.mp3`, readFileSync(join(CACHE, 'spare', part, `${k}.mp3`))])]); spare.push({ file, ...c, n: mine.length });
}
writeFileSync(join(OUT, 'voice.sha256'), [[a.sum, 'voice.tar'], [b.sum, 'voice-cast.tar'], ...spare.map((q) => [q.sum, q.file])].map((q) => `${q.join('  ')}\n`).join(''));
console.log(`${names.length} recordings of ${dirs.length} voices, ${(seconds / 60).toFixed(0)} minutes\n${join(OUT, 'voice.tar')}  ${(a.size / 1e6).toFixed(1)} MB  ${a.sum}\n${join(OUT, 'voice-cast.tar')}  ${(b.size / 1e6).toFixed(1)} MB, ${cast.filter((f) => f.endsWith('.wav')).length} references  ${b.sum}`);
for (const q of spare) console.log(`${join(OUT, q.file)}  ${(q.size / 1e6).toFixed(1)} MB, ${q.n} pages  ${q.sum}`);
