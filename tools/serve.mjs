// A small server that behaves like GitHub Pages (parts of a file on request, text packed, a hash as etag) and, when asked, like a bad line in front of it. For tools/flaky.mjs.
import { createServer } from 'node:http'; import { existsSync, readFileSync, statSync } from 'node:fs'; import { extname, join, resolve } from 'node:path'; import { gzipSync } from 'node:zlib';
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.avif': 'image/avif', '.png': 'image/png', '.jpg': 'image/jpeg', '.woff2': 'font/woff2', '.wasm': 'application/wasm', '.m4a': 'audio/mp4', '.opus': 'audio/ogg', '.ogg': 'audio/ogg', '.mp3': 'audio/mpeg' };
/**
 * `fault(path, nth)` is asked for every request (nth: how often this file has been asked for, from 1) and answers with undefined (all is well), 'reset' (the connection breaks at once), a number from 0 to 1 (it breaks after that
 * share of the file), 'hang' (nothing ever comes), or a status such as 404. `mbit`: speed of the whole line. `state.down`: the line is dead: open answers stand still, new ones hang (or break, with state.hard).
 * `extra(path, request)` may answer first, with [type, body] or a promise of it (tools/safari.mjs).
 * The recorded voices are not part of a build: as long as there is no `voice` in it they come from where they were made (or from VOICE_DIR).
 */
const VOICE = resolve(process.env.VOICE_DIR ?? '.cache/voice/site');
export async function serve(dist, { fault = () => undefined, mbit = 0, base = '/', extra } = {}) {
  const root = resolve(dist), asked = new Map(), packed = new Map(), state = { down: false, hard: false, log: [], sent: 0 }, rest = (ms) => new Promise((f) => setTimeout(f, ms)); let free = 0;
  const server = createServer(async (q, r) => {
    const path = decodeURIComponent(q.url.split('?')[0]).slice(base.length).replace(/(^|\/)$/, '$1index.html'), away = path.startsWith('voice/') && !existsSync(join(root, 'voice')), home = away ? VOICE : root, file = join(home, away ? path.slice(6) : path), nth = (asked.get(path) ?? 0) + 1; asked.set(path, nth); r.on('error', () => {}); q.on('error', () => {});
    const own = await extra?.(path, q); if (own) { r.writeHead(200, { 'content-type': own[0], 'cache-control': 'no-store' }); r.end(own[1]); return; }
    while (state.down) { if (state.hard) { q.socket.destroy(); return; } await rest(100); if (q.socket.destroyed) return; }
    const how = path === 'icon.svg' ? undefined : fault(path, nth); if (how !== undefined) state.log.push(`${path} #${nth} ${how}`); if (how === 'reset') { q.socket.destroy(); return; } if (how === 'hang') return; if (typeof how === 'number' && how >= 100) { r.writeHead(how); r.end('no'); return; }
    if (!file.startsWith(home) || !existsSync(file) || !statSync(file).isFile()) { r.writeHead(404); r.end('not found'); return; }
    let body = readFileSync(file); const ext = extname(file), head = { 'content-type': TYPE[ext] ?? 'application/octet-stream', 'cache-control': 'max-age=600', etag: `"${body.length.toString(36)}"`, 'accept-ranges': 'bytes' }, text = ['.html', '.js', '.css', '.json', '.svg'].includes(ext) && /gzip/.test(q.headers['accept-encoding'] ?? '');
    if (text) { if (!packed.has(file)) packed.set(file, gzipSync(body)); body = packed.get(file); head['content-encoding'] = 'gzip'; }
    let status = 200; const part = /bytes=(\d+)-(\d*)/.exec(q.headers.range ?? ''); if (part) { const a = Number(part[1]), b = part[2] ? Number(part[2]) + 1 : body.length; status = 206; head['content-range'] = `bytes ${a}-${b - 1}/${body.length}`; body = body.subarray(a, b); }
    r.writeHead(status, { ...head, 'content-length': body.length }); const end = typeof how === 'number' ? Math.floor(body.length * how) : body.length;
    for (let o = 0; o < end; o += 16384) { while (state.down) { if (state.hard) { q.socket.destroy(); return; } await rest(100); } if (r.destroyed) return; const p = body.subarray(o, Math.min(end, o + 16384)); if (mbit) { const now = performance.now(); free = Math.max(free, now) + (p.length * 8) / (mbit * 1000); if (free - now > 1) await rest(free - now); } state.sent += p.length; if (!r.write(p)) await new Promise((f) => { const on = () => { r.off('drain', on); r.off('close', on); f(); }; r.on('drain', on); r.on('close', on); }); }
    if (end < body.length) q.socket.destroy(); else r.end();
  });
  server.keepAliveTimeout = 30000; await new Promise((f) => server.listen(0, f)); return { url: `http://localhost:${server.address().port}${base}`, state, asked, close: () => { server.closeAllConnections?.(); server.close(); } };
}
