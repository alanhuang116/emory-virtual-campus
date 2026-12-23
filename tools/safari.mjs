#!/usr/bin/env node
// The real Safari: on this Mac, or on a simulated iPhone or iPad. Only for a Mac; .github/workflows/devices.yml runs it on GitHub's machines.
//
//   node tools/safari.mjs [--dist dist] [--device "iPhone 17"] [--ios 18] [--query "quality=low"] [--out pictures] [--minutes 12]        without --device: Safari of the Mac itself; without --query the page chooses the quality
//   node tools/safari.mjs --query "view=flat&short" …                                                                                    a short visit (only the start and a few steps), here with the start picture drawn in the simple way
//   node tools/safari.mjs --only a.html,b.html …                                                                                         no visit: only these pages, one after the other; what they leave in window.__result is written down
//   node tools/safari.mjs --browser "C:/…/chrome.exe" …                                                                                  any other browser, to try the tool itself
//
// Apple's safaridriver often does not find the browser on such machines, so nobody drives here: the page is opened like any other, makes the visit of tools/visit.mjs by itself and tells this program what it sees; pictures are taken from outside where the
// system allows it, and of the campus alone from inside.
import { execFile, execFileSync, spawn } from 'node:child_process'; import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs'; import { basename, dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url'; import { serve } from './serve.mjs';
const arg = {}, argv = process.argv.slice(2); for (let i = 0; i < argv.length; i++) if (argv[i].startsWith('--')) { const n = argv[i + 1]; arg[argv[i].slice(2)] = n === undefined || n.startsWith('--') ? true : (i++, n); }
const dist = arg.dist ?? 'dist', out = arg.out ?? 'pictures', name = String(arg.device ?? (arg.browser ? 'other' : 'mac')).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/-$/, ''), t0 = Date.now(), note = [], rest = (ms) => new Promise((f) => setTimeout(f, ms)); mkdirSync(out, { recursive: true });
const say = (s) => { const l = `${((Date.now() - t0) / 1000).toFixed(0).padStart(4)} s  ${s}`; console.log(l); note.push(l); writeFileSync(join(out, `${name}.txt`), note.join('\n')); };
/** Runs in the page. */
const RUN = `import { visit } from './__visit.mjs';
const send = (path, body = '') => fetch('__' + path, { method: 'POST', body }).catch(() => {}), page = async (f, ...a) => f(...a);
addEventListener('error', (e) => send('say', 'error ' + e.message)); addEventListener('unhandledrejection', (e) => send('say', 'refused ' + (e.reason?.stack ?? e.reason)));
let lines = 0; for (const k of ['error', 'warn']) { const old = console[k].bind(console); console[k] = (...a) => { if (lines++ < 40) send('say', k + ' ' + a.map((x) => (x?.stack ? x.message + ' @ ' + x.stack.slice(0, 400) : String(x))).join(' ').slice(0, 700)); old(...a); }; }
send('say', 'the page begins: ' + location.search + ' ' + JSON.stringify(performance.getEntriesByType('mark').filter((m) => m.name.startsWith('campus')).map((m) => m.name.slice(8) + ' ' + Math.round(m.startTime))));
document.addEventListener('visibilitychange', () => send('say', 'visible: ' + !document.hidden));
const inside = async (what) => { const e = window.__game?.engine; if (!e || e.paused) return; const b = await Promise.race([e.capture(), new Promise((f) => setTimeout(f, 15000))]).catch((x) => { send('say', 'no picture from inside: ' + x); }); if (b) await send('picture/' + what, b); };
{ const gaps = []; let last = 0; const look = (t) => { if (last && t - last > 100) gaps.push([Math.round(last), Math.round(t - last)]); last = t; if (!window.__ready) requestAnimationFrame(look); else send('say', 'before the campus was ready the page stood still at (ms after opening, for how long) ' + JSON.stringify(gaps.sort((a, b) => b[1] - a[1]).slice(0, 10)) + ', ready at ' + Math.round(t)); }; requestAnimationFrame(look); }
const bad = await visit({ short: new URLSearchParams(location.search).has('short'), url: '', go: async () => {}, page, later: page, shot: async (what) => { await send('look/' + what); await inside(what); }, say: (s) => send('say', s), wait: 420 }); await send('done', String(bad));`;
const pages = String(arg.only ?? '').split(',').filter(Boolean); let udid = '', over; const done = new Promise((f) => (over = f)), sim = (...a) => { try { return execFileSync('xcrun', ['simctl', ...a], { encoding: 'utf8', timeout: 420e3, stdio: ['ignore', 'pipe', 'pipe'] }); } catch (e) { say(`simctl ${a[0]}: ${String(e.stderr || e.message).trim().slice(0, 240)}`); return ''; } };
/** A picture of the whole screen, with the interface. */
const look = (what) => new Promise((f) => { const file = join(out, `${name}-${what}.png`); if (udid) execFile('xcrun', ['simctl', 'io', udid, 'screenshot', file], { timeout: 60e3 }, () => f()); else if (process.platform === 'darwin') execFile('screencapture', ['-x', file], { timeout: 30e3 }, () => f()); else f(); });
const body = (q) => new Promise((f) => { const l = []; q.on('data', (d) => l.push(d)); q.on('end', () => f(Buffer.concat(l))); });
const site = await serve(dist, { extra: async (path, q) => {
  if (path.startsWith('__only/')) return ['text/html', readFileSync(pages.find((f) => basename(f) === path.slice(7)), 'utf8') + `<script type="module">addEventListener('error', (e) => fetch('/__say', { method: 'POST', body: 'error ' + e.message })); const k = setInterval(() => { if (window.__result === undefined) return; clearInterval(k); fetch('/__say', { method: 'POST', body: JSON.stringify(window.__result) }); }, 300);</script>`];
  if (path === 'index.html') return ['text/html', readFileSync(join(dist, 'index.html'), 'utf8').replace('</body>', '<script type="module" src="./__run.mjs"></script></body>')];
  if (path === '__run.mjs') return ['text/javascript', RUN]; if (path === '__visit.mjs') return ['text/javascript', readFileSync(join(dirname(fileURLToPath(import.meta.url)), 'visit.mjs'))]; if (!path.startsWith('__')) return undefined;
  const b = await body(q), [what, id = ''] = path.slice(2).split('/'); if (what === 'say') say(b.toString().slice(0, 1500)); else if (what === 'look') await look(id.replace(/[^\w-]/g, '')); else if (what === 'picture') writeFileSync(join(out, `${name}-${id.replace(/[^\w-]/g, '')}-campus.png`), b); else if (what === 'done') over(Number(b.toString())); return ['text/plain', 'ok'];
} }), url = `${site.url}?test${arg.query ? `&${arg.query}` : ''}`;
/** The simulated device of this name, or the one that comes nearest to it, with the newest system, or with the newest one of version --ios; started and come to rest. */
function wake(device) {
  const all = Object.entries(JSON.parse(sim('list', 'devices', 'available', '-j') || '{"devices":{}}').devices).filter(([k, d]) => /iOS/.test(k) && d.length).map(([k, d]) => ({ v: k.match(/iOS-(\d+)-(\d+)/).slice(1).map(Number), d })).sort((a, b) => b.v[0] - a.v[0] || b.v[1] - a.v[1]); for (const e of all) say(`iOS ${e.v.join('.')}: ${e.d.map((d) => d.name).join(', ')}`);
  const some = all.filter((e) => !arg.ios || e.v[0] === Number(arg.ios)), words = device.split(' '); let hit = null; for (let n = words.length; n > 0 && !hit; n--) for (const e of some.length ? some : all) { const d = e.d.find((x) => x.name === device) ?? e.d.filter((x) => x.name.startsWith(words.slice(0, n).join(' '))).pop(); if (d) { hit = { v: e.v, d }; break; } }
  if (!hit) throw new Error(`nothing like ${device} here`); const u = hit.d.udid; sim('boot', u); sim('bootstatus', u, '-b'); say(`${hit.d.name} with iOS ${hit.v.join('.')} is awake`); return u;
}
let child = null, bad = 1, opened = Date.now(); try {
  for (const [i, f] of pages.entries()) { const at = `${site.url}__only/${basename(f)}`; if (arg.device) { if (!udid) { udid = wake(arg.device); await rest(15000); } sim('openurl', udid, at); } else if (arg.browser) child = spawn(arg.browser, [at], { stdio: 'ignore' }); else execFileSync('open', ['-a', 'Safari', at]); say(`opened ${at}`); await rest(i ? 35e3 : 50e3); await look(basename(f, '.html')); bad = 0; }
  if (pages.length) { /* that was all */ } else if (arg.device) { udid = wake(arg.device); await rest(15000); sim('openurl', udid, url); } else if (arg.browser) child = spawn(arg.browser, [...(arg.flags ? String(arg.flags).split(' ') : []), url], { stdio: 'ignore' }); else execFileSync('open', ['-a', 'Safari', url]);
  if (!pages.length) { opened = Date.now(); say(`opened ${url}`); const early = setTimeout(() => void look('0-early'), 25e3), end = setTimeout(async () => { say('time is up'); await look('x-end'); over(1); }, Number(arg.minutes ?? 12) * 60e3); bad = await done; clearTimeout(early); clearTimeout(end); }
} catch (e) { say(`stopped: ${e.message.slice(0, 600)}`); }
/** What the system has noted meanwhile: reports of programs that crashed, and what the browser's graphics process complained about. */
function notes() {
  const dir = join(process.env.HOME ?? '', 'Library/Logs/DiagnosticReports'); if (existsSync(dir)) for (const f of readdirSync(dir)) if (/WebKit|Safari/i.test(f) && statSync(join(dir, f)).mtimeMs > t0) { copyFileSync(join(dir, f), join(out, f)); say(`crash report ${f}`); }
  const ask = ['log', 'show', '--last', `${Math.ceil((Date.now() - opened) / 60e3) + 1}m`, '--style', 'compact', '--predicate', 'process CONTAINS "WebKit.GPU" AND (messageType == error OR messageType == fault OR eventMessage CONTAINS[c] "webgl" OR eventMessage CONTAINS[c] "metal")']; let s = '';
  try { s = udid ? sim('spawn', udid, ...ask) : execFileSync(ask[0], ask.slice(1), { encoding: 'utf8', timeout: 180e3, maxBuffer: 1 << 28, stdio: ['ignore', 'pipe', 'ignore'] }); } catch (e) { say(`no system notes: ${e.message.slice(0, 200)}`); } writeFileSync(join(out, `${name}-system.txt`), s.split('\n').slice(0, 1500).join('\n'));
}
if (process.platform === 'darwin' && !arg.browser) notes(); say(bad ? `${bad} checks failed` : 'all checks passed'); if (udid) sim('shutdown', udid); child?.kill(); site.close(); process.exit(bad ? 1 : 0);
