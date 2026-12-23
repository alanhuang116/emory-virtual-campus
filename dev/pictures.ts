// The viewer of "the campus in pictures" alone, without interface and campus.
//   ?flat: without WebGL   ?big: 2048 px   ?webp: as for browsers without AVIF   ?sheet: only the small preview   ?calm: reduced motion   ?tour: with the ways to other places   ?finger: a finger pushes the picture
import START from '../src/views/start.json';
import { View } from '../src/views/view.ts';
import type { Place } from '../src/views/pano.ts';

const q = new URLSearchParams(location.search), p: Place = { x: START.x, y: START.y, z: START.z, yaw: START.yaw }, f = q.has('big') ? START.wide : START.fine, url = (n: string): string => `/views/${n}`;
const v = new View(document.body, { x: p.x, y: p.y, z: p.z, yaw: (p.yaw * Math.PI) / 180, pitch: START.pitch, fov: 62 }, { calm: q.has('calm'), fov: 62, sensitivity: 1, invertY: false }, q.has('flat')); v.stand(p); v.grab = q.has('finger'); const t0 = performance.now(), log: Record<string, number> = {};
void v.shown.then(() => { log.shown = performance.now() - t0; }); void v.ahead.then(() => { log.ahead = performance.now() - t0; });
await v.sheet(p, url(START.sheet)); log.sheet = performance.now() - t0; if (!q.has('sheet')) await v.bring(p, url, q.has('webp') ? { avif: '', webp: f.webp } : f); log.all = performance.now() - t0;
/** Looks somewhere without easing. */
const look = async (o: Partial<{ x: number; y: number; z: number; yaw: number; pitch: number; fov: number }>): Promise<void> => { const { calm } = v.wish; v.wish.calm = true; if (o.fov) v.wish.fov = o.fov; v.turnTo(o.yaw ?? v.pose.yaw, o.pitch); Object.assign(v.pose, o); await new Promise((r) => setTimeout(r, 120)); v.wish.calm = calm; };
if (q.has('tour')) {
  const { Tour, stops, signs } = await import('../src/views/tour.ts');
  const t = new Tour(stops(Object.assign(p, { files: f, sheet: START.sheet })), v, url, { ...signs((id) => ({ en: id, zh: id })), missing: () => { log.missing = (log.missing ?? 0) + 1; } }); v.enter(false); Object.assign(window, { __tour: t });
}
Object.assign(window, { __view: v, __look: look, __log: log, __ready: true });
