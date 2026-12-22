// The ground on its own, at real places and in the light of the game. All parameters of dev/world.ts work here too:
//   ?view=quad|candler|asbury|track|ravine|crossing|lot…   &hour= &weather= &season= &quality=   &with=buildings,vegetation adds modules
//   &dbg=1 paving pattern  2 edge, litter, wear   &stage=1 the ground build that is not published yet
import type { TerrainSystem } from '../src/world/terrain.ts';
import { VIEWS } from './views.ts';
Object.assign(VIEWS, {
  candler: { x: 28, z: -72, yaw: 20 }, asbury: { x: 70, z: -205, yaw: 200 }, field: { x: -45, z: -350, yaw: 150 }, crossing: { x: 296, z: -128, yaw: 80 }, crossing2: { x: 309, z: -100, yaw: 0 }, lot: { x: 40, z: -470, yaw: 90 }, track: { x: -160, z: -140, yaw: 330 }, ravine: { x: -20, z: 120, yaw: 120 },
});
const q = new URLSearchParams(location.search), keep = new Set((q.get('with') ?? '').split(',')); if (!q.has('skip')) q.set('skip', ['crowd', 'props', 'vegetation', 'buildings'].filter((k) => !keep.has(k)).join(',')); if (!q.has('solid')) q.set('solid', '0'); if (!q.has('quality')) q.set('quality', 'medium'); history.replaceState(null, '', `?${q}`);
if (q.has('stage')) { // the build that waits in .cache/ground/stage (tools/ground/publish.py), with its records for world.json
  const f = window.fetch.bind(window), dir = `/.cache/ground/${q.get('stage') === '1' ? 'stage' : q.get('stage')}/`, rec = await (await f(`${dir}record.json`)).json() as Record<string, unknown>, has = new Map<string, Promise<Response>>();
  window.fetch = async (u, o) => {
    const url = String(u instanceof Request ? u.url : u), m = /assets\/((?:ground|world)\/[\w./]+)/.exec(url); if (!m) return f(u, o);
    if (m[1] === 'world/world.json') { const w = await (await f(u, o)).json(); for (const [k, v] of Object.entries(rec)) { const p = k.split('.'), last = p.pop()!; let t = w; for (const x of p) t = t[x]; t[last] = v; } return new Response(JSON.stringify(w), { headers: { 'content-type': 'application/json' } }); }
    if (!has.has(m[1])) has.set(m[1], f(dir + m[1])); const r = (await has.get(m[1])!).clone(); return r.ok && !(r.headers.get('content-type') ?? '').includes('html') ? r : f(u, o);
  };
}
let ok: unknown; Object.defineProperty(window, '__ready', { get: () => ok, set: (v) => { const t = (window as unknown as { __t?: TerrainSystem }).__t; if (t && v === true) void t.whole.then(() => { ok = v; }); else ok = v; } }); // ready means: with the full textures and all the ground
await import('./world.ts'); const c = (window as unknown as { __campus: { systems: { terrain: TerrainSystem } } }).__campus, t = c.systems.terrain; Object.assign(window, { __t: t }); if (q.has('dbg')) t.material.uniforms.uGrDebug.value = Number(q.get('dbg'));
