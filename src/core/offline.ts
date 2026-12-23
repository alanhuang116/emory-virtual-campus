import MANIFEST from 'virtual:assets';

/** Lets the browser keep the campus (public/sw.js): the next visit starts without a download and even without a connection. Called when everything stands and nothing is waiting. */
export async function keepOffline(): Promise<void> {
  const link = (navigator as { connection?: { saveData?: boolean } }).connection; if (!('serviceWorker' in navigator) || !Object.keys(MANIFEST).length || link?.saveData) return;
  try {
    const room = await navigator.storage?.estimate?.(); if (room?.quota && room.quota - (room.usage ?? 0) < 120e6) return; const base = new URL(import.meta.env.BASE_URL, location.href).href, files = (await (await fetch(`${base}files.json`, { cache: 'no-cache' })).json()) as string[];
    await navigator.serviceWorker.register(`${base}sw.js`, { updateViaCache: 'none' }); const worker = (await navigator.serviceWorker.ready).active; if (!worker) return;
    const have = [...Object.entries(MANIFEST).map(([p, m]) => `${base}assets/${p}?${m[1]}`), ...files.map((f) => base + f), `${base}icon.svg`, `${base}files.json`], known = new Set(have);
    worker.postMessage({ have, now: [...new Set([...performance.getEntriesByType('resource').map((e) => e.name).filter((n) => known.has(n)), ...files.filter((f) => /\.(js|css|woff2)$/.test(f)).map((f) => base + f)])] });
  } catch (e) { console.info('the campus could not be stored for the next visit', e); }
}
