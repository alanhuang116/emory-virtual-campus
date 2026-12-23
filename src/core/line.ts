/**
 * The connection. Somebody on a train loses it for half a minute, somebody in a lift for ten seconds: what is being loaded then waits and goes on where it stopped, instead of leaving holes in the campus or giving up.
 * While it is away the document hears `em:line` with { down: true }, and { down: false } when it is back.
 */
const rest = (ms: number): Promise<void> => new Promise((f) => setTimeout(f, ms));
const tell = (down: boolean): void => { document.dispatchEvent(new CustomEvent('em:line', { detail: { down } })); };
let asking: Promise<boolean> | null = null, away: Promise<boolean> | null = null;

/** Whether the site answers, asked with its smallest file. Several at a time share one question. */
export function reachable(): Promise<boolean> {
  return (asking ??= (async () => {
    if (navigator.onLine === false) return false; const stop = new AbortController(), t = setTimeout(() => stop.abort(), 8000);
    try { await (await fetch(`${import.meta.env.BASE_URL}icon.svg?line=${Date.now().toString(36)}`, { cache: 'no-store', signal: stop.signal })).arrayBuffer(); return true; } catch { return false; } finally { clearTimeout(t); }
  })().finally(() => { asking = null; }));
}
/** Resolves when the site answers again: true. False: whoever has been here before has nearly everything in store (public/sw.js), so without a connection the campus opens with that after a moment. */
export function back(): Promise<boolean> {
  return (away ??= (async () => {
    const end = navigator.serviceWorker?.controller ? performance.now() + (navigator.onLine === false ? 0 : 8000) : Infinity; tell(true);
    try { for (;;) { if (performance.now() >= end) return false; await Promise.race([rest(2500), new Promise((f) => addEventListener('online', f, { once: true }))]); if (await reachable()) return true; } } finally { tell(false); }
  })().finally(() => { away = null; }));
}
/** After failure number `n` (from 1) with the same thing: waits for the right moment and says whether another try makes sense, and whether the counting begins anew. */
export async function retry(n: number): Promise<'again' | 'anew' | 'no'> {
  if (navigator.onLine === false || (n >= 3 && !(await reachable()))) return (await back()) ? 'anew' : 'no'; if (n >= 5) return 'no'; await rest(300 * 2 ** n); return 'again';
}

/** A style sheet, asked for by hand. */
const dress = (href: string): Promise<void> => new Promise((ok, no) => { const l = document.createElement('link'); l.rel = 'stylesheet'; l.crossOrigin = ''; l.onload = () => ok(); l.onerror = () => { l.remove(); no(new TypeError(`load ${href}`)); }; l.href = href; document.head.appendChild(l); });
/**
 * Parts of the program that arrive later. Vite asks for the style sheet of a part only once and would go on without it, so one that broke off is asked for here until it has come: otherwise the interface stands there undressed.
 * Safari remembers for good that a part failed whose own parts did not arrive; there the page starts once more, with everything that has come so far.
 */
export async function part<T>(load: () => Promise<T>): Promise<T> {
  let sheet = ''; for (let n = 1; ; n++) try { if (sheet) { await dress(sheet); sheet = ''; } return await load(); } catch (e) {
    sheet = /CSS for (\S+)/.exec(String(e))?.[1] ?? sheet;
    if (!(e instanceof TypeError) && !/fetch|load|import/i.test(String(e))) throw e; const next = await retry(n); if (next === 'anew') n = 0; if (next !== 'no') continue;
    let last = 0; try { last = Number(sessionStorage.getItem('campus.again')) || 0; sessionStorage.setItem('campus.again', String(Date.now())); } catch { throw e; } if (navigator.onLine === false || Date.now() - last < 120e3) throw e; location.reload(); return new Promise(() => {});
  }
}
