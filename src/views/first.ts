import { curtain, recall } from '../core/here.ts';
import { part } from '../core/line.ts';
import { loadSettings } from '../ui/store.ts';
import { sharp } from './paint.ts';
import type { Place } from './pano.ts';
import START from './start.json';
import { View, type Files } from './view.ts';

/**
 * The page begins here. One second after the address has been opened the visitor looks at the campus: a picture in all directions that was computed in advance (tools/views/render.mjs).
 * Everything else, the interface too, is loaded behind it. This file and what it needs must stay small and may not import three.js.
 */
const q = new URLSearchParams(location.search), root = `${import.meta.env.BASE_URL}views/`, mark = (s: string): void => { performance.mark(`campus: ${s}`); };
/** Choices in the address that lead to another place or into another light. The picture would promise something that does not come: then the page starts without it. */
const other = ['at', 'to', 'place', 'heading', 'hour', 'time', 'day', 'date', 'season', 'weather'].some((k) => q.has(k)) || q.get('view') === 'none';
/** The pictures for a large screen are three times as big. A phone does not show the difference, and it has to keep them in memory while the campus arrives. How quick the line is tells the first small picture; the browser's own figure is a guess on a first visit. */
function large(): boolean {
  const s = performance.getEntriesByName(new URL(url(START.sheet), location.href).href)[0] as PerformanceResourceTiming | undefined, line = (navigator as { connection?: { effectiveType?: string; saveData?: boolean } }).connection;
  return !matchMedia('(pointer: coarse)').matches && innerHeight * (devicePixelRatio || 1) > 640 && !line?.saveData && !/2g|3g/.test(line?.effectiveType ?? '') && (!s || s.responseEnd - s.requestStart < 400);
}

export const start: Place & { files: Files; sheet: string; sharp: string } = { x: START.x, y: START.y, z: START.z, yaw: START.yaw, files: START.fine, sheet: START.sheet, sharp: START.wide.avif }, url = (name: string): string => root + name;
const veil = document.documentElement.classList;
/** He was out on the campus a moment ago, in this tab: no start page and no picture of the start, but what he saw last, until the campus stands again. */
export const here = recall(), cover = here && curtain();
/** What stands in front of the campus until it is there. Null: nothing does, or `cover`. */
export let view: View | null = null;
/** The most important pictures have arrived, or it takes too long: from now on the campus may have the line for itself. */
export let served: Promise<void> = Promise.resolve();

/** Firefox makes the programs of the living campus one after the other, and whatever else wants to draw with the graphics system stands still meanwhile, up to ten seconds at a time. The browser's own means (Box in paint.ts) go on turning. */
const FIREFOX = /Firefox\//.test(navigator.userAgent);
/** Why this tab has to make do with the pictures (src/main.ts), null as a rule. */
const why = ((): string | null => { try { return sessionStorage.getItem('campus.why'); } catch { return null; } })();
/** The graphics system has been taken from the page: the pictures come by the browser's own means. In Safari a page that asks for it again may stand still for long. */
const taken = why === 'lost';
/** The usual beginning: a view of the start in which one can look about. `bare`: without its pictures, because he goes on somewhere else at once. */
export function open(bare = false): View | null {
  try {
    const s = loadSettings(), shape = q.get('view'), busy = FIREFOX && shape !== 'pictures' && !why, still = s.motion === 'reduced' || (s.motion === 'auto' && matchMedia('(prefers-reduced-motion: reduce)').matches);
    const v = (view = new View(document.body, { x: start.x, y: start.y, z: start.z, yaw: (start.yaw * Math.PI) / 180, pitch: START.pitch, fov: s.fov }, { calm: still, fov: s.fov, sensitivity: s.sensitivity, invertY: s.invertY }, (shape === 'flat' || busy || taken) && sharp())); v.stand(start); v.bare = bare;
    void v.shown.then(() => { veil.remove('soon'); v.el.classList.add('on'); mark('picture'); }); if (bare) { v.el.classList.add('on'); return view; } const small = v.sheet(start, url(START.sheet)).catch((e: unknown) => console.warn('picture', e));
    const fine = small.then(() => v.bring(start, url, large() ? START.wide : START.fine)).then(() => mark('picture complete'), (e: unknown) => { if ((e as Error).name !== 'AbortError') console.warn('picture', e); /* else he has gone on to the next one */ }); served = Promise.race([v.ahead, fine, new Promise<void>((f) => setTimeout(f, 6000))]);
  } catch (e) { console.warn('picture', e); view = null; } return view;
}
if (here) mark('picture'); else if (other || !open()) veil.remove('soon');

try { sessionStorage.removeItem('campus.first'); } catch { /* no store: then index.html has not counted either */ }
void part(() => import('../main.ts'));
