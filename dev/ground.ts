// The ground on its own, at real places and in the light of the game. All parameters of dev/world.ts work here too:
//   ?view=quad|candler|asbury|track|ravine|crossing|lot…   &hour= &weather= &season= &quality=   &with=buildings,vegetation adds modules
//   &dbg=1 paving pattern  2 edge, litter, wear   &core=ground heights of the ground pipeline
import type { TerrainSystem } from '../src/world/terrain.ts';
import { VIEWS } from './views.ts';
Object.assign(VIEWS, {
  candler: { x: 28, z: -72, yaw: 20 }, asbury: { x: 70, z: -205, yaw: 200 }, field: { x: -45, z: -350, yaw: 150 }, crossing: { x: 296, z: -128, yaw: 80 }, crossing2: { x: 309, z: -100, yaw: 0 }, lot: { x: 40, z: -470, yaw: 90 }, track: { x: -160, z: -140, yaw: 330 }, ravine: { x: -20, z: 120, yaw: 120 },
});
const q = new URLSearchParams(location.search), keep = new Set((q.get('with') ?? '').split(',')); if (!q.has('skip')) q.set('skip', ['crowd', 'props', 'vegetation', 'buildings'].filter((k) => !keep.has(k)).join(',')); if (!q.has('solid')) q.set('solid', '0'); if (!q.has('quality')) q.set('quality', 'medium'); history.replaceState(null, '', `?${q}`);
if (q.get('core') === 'ground') { // walk on the heights of tools/ground/heights.py whatever world.json names
  const f = window.fetch.bind(window), g = await (await f('/assets/ground/ground.json')).json(); window.fetch = async (u, o) => { const r = await f(u, o); if (!String(u instanceof Request ? u.url : u).includes('world/world.json')) return r; const w = await r.json(); w.terrain.core = g.heights; return new Response(JSON.stringify(w), { headers: { 'content-type': 'application/json' } }); };
}
await import('./world.ts'); const c = (window as unknown as { __campus: { systems: { terrain: TerrainSystem } } }).__campus, t = c.systems.terrain; Object.assign(window, { __t: t }); if (q.has('dbg')) t.material.uniforms.uGrDebug.value = Number(q.get('dbg'));
