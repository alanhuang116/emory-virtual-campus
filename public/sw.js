// Keeps what the campus has loaded, so that the next visit starts at once and works without a connection.
// Files whose address carries a hash never change: they come from the store. The page itself comes from the network, and from the store when there is none.
// src/core/offline.ts tells this worker what the running version consists of; everything else is thrown away then.
const BOX = 'campus', HERE = new URL('./', self.location).href, VOICE = 'campus-voice', MOST = 300;
const fixed = (u) => /^\?[\w-]{8}$/.test(u.search) || /[-.][\w-]{8}\.(js|css|woff2|wasm|json|webp|avif|png|jpg|bin)$/.test(u.pathname);
const good = (r) => r.ok && r.status === 200 && r.type === 'basic';

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(Promise.all([self.clients.claim(), heal().catch(() => {})])));
/** The worker of before 30 December 2026 took every page for the campus, also the new one of the drone's film, and kept it under the address of the campus: such a page goes away again. */
async function heal() { const box = await caches.open(BOX), s = await box.match(HERE); if (s && /<title>Drone View/.test(await s.text())) await box.delete(HERE); }

async function kept(request) {
  const box = await caches.open(BOX), hit = await box.match(request.url, { ignoreVary: true }); if (hit) return hit;
  const r = await fetch(request); if (good(r)) box.put(request.url, r.clone()).catch(() => {}); return r; // no room left: then not
}
async function page(request) {
  const box = await caches.open(BOX), stored = box.match(HERE), late = new Promise((f) => setTimeout(f, 5000, null));
  const net = fetch(request).then((r) => { if (good(r)) box.put(HERE, r.clone()).catch(() => {}); return r; });
  try { const r = await Promise.race([net, stored.then((s) => (s ? late : new Promise(() => {})))]); if (r) return r; } catch (e) { const s = await stored; if (s) return s; throw e; }
  return (await stored) ?? net;
}
async function other(request) {
  const box = await caches.open(BOX); try { const r = await fetch(request); if (good(r)) box.put(request.url, r.clone()).catch(() => {}); return r; } catch (e) { const s = await box.match(request.url, { ignoreVary: true }); if (s) return s; throw e; }
}
/** What somebody says: only what has been heard is kept, for a visit without a connection, in a box of its own: the lists of what there is and the last three hundred recordings, some ten megabytes. */
async function words(request) {
  const box = await caches.open(VOICE); try { const r = await fetch(request); if (good(r)) box.put(request.url, r.clone()).then(async () => { const l = (await box.keys()).filter((q) => q.url.endsWith('.mp3')); for (const q of l.slice(0, Math.max(0, l.length - MOST))) await box.delete(q); }).catch(() => {}); return r; } catch (e) { const s = await box.match(request.url, { ignoreVary: true }); if (s) return s; throw e; }
}
self.addEventListener('fetch', (e) => {
  const r = e.request, u = new URL(r.url); if (r.method !== 'GET' || !u.href.startsWith(HERE) || /^(film|year|drone)\//.test(u.href.slice(HERE.length)) || r.headers.has('range')) return; // music is played in pieces, straight from the network; the films (public/film, public/year, public/drone) have pages of their own
  e.respondWith(r.mode === 'navigate' ? page(r) : u.href.startsWith(`${HERE}voice/`) ? words(r) : fixed(u) ? kept(r) : other(r));
});

/** { have: addresses this version may ask for, now: those it has loaded already }: tidy up, then take over from the browser's own store what is still missing here, one file after the other. */
self.addEventListener('message', (e) => {
  const { have, now } = e.data ?? {}; if (!Array.isArray(have) || !Array.isArray(now)) return;
  e.waitUntil((async () => {
    const box = await caches.open(BOX), mine = new Set([HERE, ...have]); for (const q of await box.keys()) if (!mine.has(q.url)) await box.delete(q);
    for (const url of now) try { if (mine.has(url) && !(await box.match(url, { ignoreVary: true }))) { const r = await fetch(url, { cache: 'force-cache' }); if (good(r)) await box.put(url, r); } } catch { /* another time */ }
    if (!(await box.match(HERE))) try { const r = await fetch(HERE); if (good(r)) await box.put(HERE, r); } catch { /* another time */ }
  })());
});
