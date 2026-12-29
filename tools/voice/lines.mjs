// Every line that somebody on the campus says aloud, taken out of the game's own code and content, so that what is recorded is letter for letter what stands on the screen.
//   node tools/voice/lines.mjs            -> .cache/voice/lines.json, a list of { key, voice, lang, text, say, kind, id }
//   node tools/voice/lines.mjs --odd      prints what is not plain words (figures, abbreviations, foreign names) and how it will be read
//   node tools/voice/lines.mjs --count    only the sums
// Words that somebody else needs, a game for instance: a file of its own in tools/voice/more/, a list of { "en": "…", "zh": "…", "who": "all" }, letter for letter as they stand on the screen.
//   `who`: all (the six people; also when it is left out), students (f1 f2 m1 m2), older (p1 p2), guide, or single voices: "f1,m2". Then lines.mjs, record.py, record.py --mix: only what is new is spoken.
// `text` is what the visitor reads and what the name of the recording is made of; `say` is what the voice reads (tools/voice/say.json, and figures written out as words).
import { build } from 'esbuild'; import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'; import { dirname, join, resolve } from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..'), OUT = join(ROOT, '.cache/voice'), flag = (n) => process.argv.includes(`--${n}`), read = (f) => JSON.parse(readFileSync(join(ROOT, f), 'utf8')), LANGS = ['en', 'zh']; mkdirSync(OUT, { recursive: true });

// ---- the game itself: its modules, with the constants that they keep to themselves ----
const INNER = { 'src/play/talk.ts': ['PLAIN', 'HELLO', 'AGAIN', 'GOODBYE', 'OFF', 'ELSE', 'SURE', 'THERE', 'WANTS', 'ASIDE'], 'src/play/play.ts': ['THINGS'] };
async function game() {
  const file = join(OUT, `game.${process.pid}.mjs`), own = { name: 'inner', setup(b) { b.onLoad({ filter: /src[\\/]play[\\/](talk|play)\.ts$/ }, ({ path }) => { const n = path.replace(/\\/g, '/').slice(ROOT.length + 1); return { loader: 'ts', contents: `${readFileSync(path, 'utf8')}\nexport { ${INNER[n].join(', ')} };` }; }); } };
  await build({ stdin: { contents: ["export * from './src/play/talk.ts'", "export { THINGS } from './src/play/play.ts'", "export * as way from './src/play/directions.ts'", "export * as voices from './src/audio/voices.ts'", "export { normalise } from './src/ui/content.ts'"].join(';\n'), resolveDir: ROOT, loader: 'ts' }, outfile: file, bundle: true, format: 'esm', platform: 'node', target: 'node20', external: ['three', 'three/*', 'three-mesh-bvh', 'virtual:*'], logLevel: 'error', plugins: [own] });
  try { return await import(pathToFileURL(file).href); } finally { rmSync(file, { force: true }); }
}

// ---- how it is read ----------------------------------------------------------------------------------------------------------
const SAY = read('tools/voice/say.json'), ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(' '), TENS = '- - twenty thirty forty fifty sixty seventy eighty ninety'.split(' ');
const word = (n) => (n < 20 ? ONES[n] : n < 100 ? TENS[Math.floor(n / 10)] + (n % 10 ? `-${ONES[n % 10]}` : '') : n < 1000 ? `${ONES[Math.floor(n / 100)]} hundred${n % 100 ? ` ${word(n % 100)}` : ''}` : n > 1000 && n < 2000 && n % 100 === 0 ? `${word(n / 100)} hundred` : n < 1e6 ? `${word(Math.floor(n / 1000))} thousand${n % 1000 ? ` ${word(n % 1000)}` : ''}` : `${word(Math.floor(n / 1e6))} million${n % 1e6 ? ` ${word(n % 1e6)}` : ''}`);
const year = (n) => { const a = Math.floor(n / 100), b = n % 100; return n >= 2000 && n < 2010 ? `two thousand${b ? ` ${ONES[b]}` : ''}` : b === 0 ? `${word(a)} hundred` : `${word(a)} ${b < 10 ? `oh ${ONES[b]}` : word(b)}`; };
const nth = (w) => { const m = /^(.*?)([a-z]+)$/.exec(w), last = { one: 'first', two: 'second', three: 'third', five: 'fifth', eight: 'eighth', nine: 'ninth', twelve: 'twelfth' }[m[2]] ?? (m[2].endsWith('y') ? `${m[2].slice(0, -1)}ieth` : `${m[2]}th`); return m[1] + last; };
const plain = (s) => +s.replace(/,/g, ''), figure = (s) => { const [a, b] = s.split('.'); return word(plain(a)) + (b ? ` point ${[...b].map((c) => ONES[+c]).join(' ')}` : ''); }, spelt = (s) => [...s].map((c) => (c === '0' ? 'oh' : ONES[+c])).join(' '), MONTH = '(January|February|March|April|May|June|July|August|September|October|November|December)';
/** Figures as an American guide says them: telephone numbers and house numbers one by one, days as "the sixth", money with its dollars behind it. */
function english(t) {
  return t.replace(/\b(\d{3})-(\d{3})-(\d{4})\b/g, (_, a, b, c) => `${spelt(a)}, ${spelt(b)}, ${spelt(c)}`).replace(/\b(\d{1,2}):(\d\d)\b/g, (_, a, b) => `${word(+a)}${b === '00' ? '' : ` ${+b < 10 ? `oh ${ONES[+b]}` : word(+b)}`}`).replace(/\b(1[1-9]|20)(\d)0s\b/g, (_, a, b) => `${word(+a)} ${b === '0' ? 'hundreds' : TENS[+b].replace(/y$/, 'ies')}`).replace(/\b(\d{1,3}(?:,\d{3})+|\d+)(st|nd|rd|th)\b/g, (_, a) => nth(word(plain(a)))).replace(new RegExp(`\\b${MONTH} (\\d{1,2})\\b(?!,?\\d)`, 'g'), (_, m, d) => `${m} ${nth(word(+d))}`)
    .replace(/(\ba )\$(\d[\d,]*(?:\.\d+)?)( million| billion)?(?= [a-z])/g, (_, a, n, m = '') => `${a}${`${figure(n)}${m}`.replace(/ /g, '-')}-dollar`).replace(/\$(\d[\d,]*\d|\d)((?:\.\d+)?)( million| billion)?/g, (_, a, b, m = '') => `${figure(a + b)}${m} dollars`).replace(/\bNo\. (?=\d)/g, 'Number ').replace(/#(?=\d)/g, 'number ').replace(/\b(\d)0(\d)(?= [A-Z])/g, (a) => spelt(a))
    .replace(/\b(\d{1,3}(?:,\d{3})+|\d{3})(?=-[a-z])/g, (a) => figure(a).replace(/ /g, '-')).replace(/\b\d{1,3}(?:,\d{3})+\b/g, (a) => figure(a)).replace(/\b\d+\.\d+\b/g, (a) => figure(a)).replace(/\b(1[1-9]|20)\d\d\b(?!-)/g, (a) => year(+a)).replace(/\b(\d+)D\b/g, (_, a) => `${word(+a)}-D`).replace(/%/g, ' percent').replace(/\b\d+\b/g, (a) => word(+a)).replace(/ {2,}/g, ' ');
}
const DIG = '零一二三四五六七八九', han = (n) => { if (n < 10) return DIG[n]; for (const [u, s] of [[1e8, '亿'], [1e4, '万'], [1000, '千'], [100, '百'], [10, '十']]) if (n >= u) { const q = Math.floor(n / u), r = n % u; return (s === '十' && q === 1 ? '' : han(q)) + s + (r ? (r < u / 10 ? '零' : '') + (r >= 10 && r < 20 && u > 10 ? `一${han(r)}` : han(r)) : ''); } return ''; };
const spell = (s) => [...s].map((c) => DIG[+c]).join('');
function chinese(t) {
  return t.replace(/(\d{3})-(\d{3})-(\d{4})/g, (_, a, b, c) => `${spell(a)}，${spell(b)}，${spell(c)}`).replace(/(\d),(?=\d{3})/g, '$1').replace(/(\d+)\.(\d+)/g, (_, a, b) => `${han(+a)}点${spell(b)}`).replace(/\d{4}(?=年|届|级|和\d{4}年)/g, spell).replace(/\d{3,4}(?= [A-Z])/g, spell).replace(/(\d+)%/g, (_, a) => `百分之${han(+a)}`).replace(/(?<!\d)2(?=[个座层条张间棵位次场道种家只头把块对群天周小栋扇])/g, '两').replace(/\d+/g, (a) => han(+a));
}
/** say.json: `voices` for whole lines of one voice, `lines` for whole lines, then `words`, longer ones first, then figures; what stands in brackets is said between two commas, a new line is the end of a sentence. */
function aloud(text, lang, who) {
  const { voices, lines, words } = SAY[lang], zh = lang === 'zh', whole = voices[who]?.[text] ?? lines[text]; let t = whole ?? text; if (whole === undefined) for (const [a, b] of Object.entries(words).sort((x, y) => y[0].length - x[0].length)) t = /^[\w.’' -]+$/.test(a) ? t.replace(new RegExp(`(^|[^A-Za-z0-9])${a.replace(/[.]/g, '\\.')}(?![A-Za-z0-9])`, 'g'), (_, p) => p + b) : t.split(a).join(b);
  t = zh ? chinese(t).replace(/（([^）]*)）/g, '，$1，').replace(/，(?=[，。！？、；：\n]|$)/g, '') : english(t).replace(/ \(([^)]*)\)/g, ', $1,').replace(/,(?=[,.!?;:\n]|$)/g, '');
  return t.replace(/ ?\.\.\./g, '…').replace(/\n/g, zh ? '。' : '. ').replace(/([。！？.!?])[。.]\s*/g, zh ? '$1' : '$1 ').replace(/\s+/g, ' ').trim();
}

// ---- who says what ------------------------------------------------------------------------------------------------------------
const G = await game(), V = G.voices, all = V.EVERYBODY, seen = new Set(), out = [];
/** `t` in both languages, by each of these voices. */
const add = (kind, id, t, who) => { for (const lang of LANGS) add1(kind, id, lang, t[lang], who); };
const add1 = (kind, id, lang, text, who) => { const s = String(text ?? '').trim(); if (!s) return; for (const w of who) { const voice = `${lang}-${w}`, k = V.key(s), n = `${voice}/${k}`; if (seen.has(n)) continue; seen.add(n); out.push({ key: k, voice, lang, kind, id, text: s, say: aloud(s, lang, w) }); } };
const list = (v) => (Array.isArray(v) ? v : Object.values(v).find(Array.isArray));
const content = G.normalise({ places: read('data/content/places.json'), routes: read('data/content/routes.json'), art: read('data/content/art.json') }), raw = new Map(list(read('data/content/places.json')).map((p) => [p.id, p])), dialogue = read('data/content/dialogue.json'), places = new Map(content.places.map((p) => [p.id, p]));
const people = new G.People({ places, extra: raw }); people.use(dialogue);

// People: the lines of the file, each by one of the two women, one of the two men …; what they say about a place, by everybody, for anybody may be asked.
for (const l of people.lines) if (l.use !== 'what') add('line', l.id, l, V.cast(l.id, l.tags)); for (const l of G.PLAIN) add('line', `plain-${l.id}`, l, all);
for (const p of content.places) people.story(p.id).forEach((t, i) => add('story', `${p.id}/${i}`, t, all));
for (const n of ['HELLO', 'AGAIN', 'GOODBYE', 'OFF', 'ELSE', 'SURE', 'THERE', 'ASIDE']) G[n].forEach((t, i) => add('phrase', `${n.toLowerCase()}/${i}`, t, all));
// The way: the beginning (where to, which way), how long it takes, how it ends, what it looks like. The turns between are put together as they come and stay in writing: for every voice they would be an hour and a half of speech.
const { planRoute, tellWay, howLong } = G.way, line = (m) => Float32Array.from({ length: Math.ceil(m / 2) * 2 }, (_, i) => (i % 2 ? -(i - 1) : 0)), plan = (m, goal) => planRoute(line(m), [], { goal }), piece = (t, i) => ({ en: V.sentences(t.en, 'en')[i], zh: V.sentences(t.zh, 'zh')[i] }), X = { name: { en: 'Xx', zh: '某某' }, x: 0, z: -200 };
for (const m of [30, 200]) for (const facing of [0, 90, 180, 270]) for (const seed of [0, 1]) { const intro = m < 48 ? { en: 'So.', zh: '好。' } : undefined, t = tellWay(plan(m, { ...X, z: -m }), { facing, seed, intro }).lines[0]; add('way', `${m < 48 ? 'near' : 'first'}/${facing}/${seed}`, { en: V.sentences(t.en, 'en').slice(1).join(' '), zh: V.sentences(t.zh, 'zh').slice(1).join('') }, all); }
for (const m of [0.3, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 20, 25, 30]) add('way', `minutes/${m}`, howLong(m), all); for (const [up, down] of [[20, 0], [0, 20]]) for (const seed of [0, 1]) { const t = tellWay(plan(200, X), { facing: 0, seed, climb: { up, down } }).lines[2]; add('way', `hill/${up}/${seed}`, piece(t, 1), all); }
const zigzag = (leg) => planRoute(Float32Array.from([0, 0, 0, -leg, leg, -leg, leg, -2 * leg, 2 * leg, -2 * leg, 2 * leg, -3 * leg]), [], { goal: X }), ends = [...['left', 'right', 'ahead'].map((side) => ({ ...plan(200, X), side })), zigzag(40), zigzag(70)];
for (const p of ends) for (const seed of [0, 1]) { const t = tellWay(p, { facing: 0, seed }).lines[1]; add('way', `end/${ends.indexOf(p)}/${seed}`, piece(t, V.sentences(t.en, 'en').length - 1), all); }
for (const w of G.WANTS) w.at.forEach((id, i) => { const p = places.get(id); if (!p) return; if (w.answer) add('way', `answer/${id}`, w.answer[i], all); const looks = raw.get(id)?.looks; if (looks && !w.known) add('way', `looks/${id}`, { en: `Look for ${looks.en}.`, zh: `你就找${looks.zh}。` }, all); });
// Whoever is on the way to somewhere already may ask for that, wherever it is.
for (const p of content.places) for (const seed of [0, 1]) { const t = tellWay(plan(200, { id: p.id, name: p.name, x: 0, z: -200 }), { facing: 0, seed }).lines[0], cut = (l) => { const s = V.sentences(t[l], l); return s.slice(0, s.length - 1).join(l === 'en' ? ' ' : ''); }; add('way', `name/${p.id}`, { en: cut('en'), zh: cut('zh') }, all); }
// The guide: the pages of the places, the stops of the walks, and whatever cannot speak for itself: doors, works of art, signs.
for (const lang of LANGS) { for (const p of content.places) V.chapters(p, lang).forEach((t, i) => add1('place', `${p.id}/${i}`, lang, t, ['g'])); for (const w of content.walks) w.stops.forEach((s, i) => add1('walk', `${w.id}/${i + 1}`, lang, V.titled(places.get(s.placeId).name, s.narration, lang), ['g'])); }
for (const a of content.art) G.pages(a.about).forEach((t, i) => add('art', `${a.id}/${i}`, t, ['g'])); for (const [id, p] of raw) if (p.door?.text) G.pages(p.door.text).forEach((t, i) => add('door', `${id}/${i}`, t, ['g'])); for (const [k, t] of Object.entries(G.THINGS)) add('thing', k, people.thing(k) ?? t.line, ['g']);
const MORE = 'tools/voice/more', WHO = { all, students: ['f1', 'f2', 'm1', 'm2'], older: ['p1', 'p2'], guide: ['g'] };
for (const f of existsSync(join(ROOT, MORE)) ? readdirSync(join(ROOT, MORE)).filter((f) => f.endsWith('.json')).sort() : []) read(`${MORE}/${f}`).forEach((l, i) => {
  const who = WHO[l.who ?? 'all'] ?? String(l.who).split(/[ ,]+/), id = `${f.slice(0, -5)}/${l.id ?? i}`, odd = who.find((w) => w !== 'g' && !all.includes(w)); if (odd || !l.en || !l.zh) throw new Error(`${MORE}/${f}, ${id}: ${odd ? `nobody is called ${odd}` : 'both languages, please'}`); add('more', id, l, who);
});

// ---- the sums --------------------------------------------------------------------------------------------------------------------
/** Seconds, roughly: characters a second as measured. */
const long = (l) => (l.lang === 'zh' ? l.text.length / 4.4 : l.text.length / 14.3) * (l.voice.endsWith('-g') ? 1.12 : 1) + 0.25, sum = (f) => { const m = new Map(); for (const l of out) { const k = f(l), q = m.get(k) ?? [0, 0]; q[0]++; q[1] += long(l); m.set(k, q); } for (const [k, [n, s]] of m) console.log(`${String(k).padEnd(10)} ${String(n).padStart(5)} lines  ${(s / 60).toFixed(0).padStart(4)} min  ${((s * 5000) / 1e6).toFixed(1).padStart(6)} MB at 40 kbit/s`); };
if (flag('odd')) for (const l of out) if (l.voice.endsWith('-g') || !out.some((o) => o.key === l.key && o.lang === l.lang && o !== l && out.indexOf(o) < out.indexOf(l))) if (l.lang === 'en' ? /[\d%$&@/]|[A-Z]{2,}|\b[A-Z]\./.test(l.text) : /[\dA-Za-z%&@/]/.test(l.text)) console.log(`${l.voice} ${l.kind} ${l.id}\n   ${l.text.replace(/\n/g, ' / ')}\n   ${l.say}`);
sum((l) => l.voice); console.log(); sum((l) => `${l.lang} ${l.kind}`); console.log(); sum(() => 'all'); if (!flag('count') && !flag('odd')) { writeFileSync(join(OUT, 'lines.json'), JSON.stringify(out, null, 0).replace(/\},\{/g, '},\n{')); console.log(`\n${join(OUT, 'lines.json')}`); }
