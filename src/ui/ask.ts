import { retry } from '../core/line.ts';

/** Fetches a file, and once more when the line was bad: without a connection it waits until there is one again (src/core/line.ts). A file that does not exist is not asked for twice. */
export async function ask<T>(url: string, read: (r: Response) => Promise<T>, init?: RequestInit): Promise<T> {
  for (let n = 1, first = true; ; n++, first = false) {
    let none = false; try { const r = await fetch(url, first ? init : { ...init, cache: 'reload' }); none = r.status === 404 || r.status === 410; if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`); return await read(r); }
    catch (e) { const next = none ? 'no' : await retry(n); if (next === 'no') throw e; if (next === 'anew') n = 0; }
  }
}
