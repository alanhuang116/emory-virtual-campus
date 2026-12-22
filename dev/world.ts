// The whole campus without the interface, whatever modules exist so far. For checking views:
//   ?view=quad&hour=16&weather=clear&quality=medium   or   ?x=&z=&h=(height above ground)&yaw=(deg)&pitch=(deg)&fov=
//   &cam=x,y,h,yaw,pitch,roll,vfov (campus metres, y north, h absolute; tools/photo/compare.py) stands where a real photo was taken.
//   &play=1 puts the player there instead.   &skip=vegetation,crowd leaves modules out.   &solid=0 leaves collision out (faster).
// In the page: __view(x, z, h, yaw, pitch, fov) moves the camera, __sky(hour, weather, season) changes the light.
import * as THREE from 'three';
import { createCampus, loadCollision, loadModules } from '../src/play/boot.ts';
import type { QualityTier, WeatherId } from '../src/core/types.ts';
import { VIEWS } from './views.ts';
const q = new URLSearchParams(location.search), n = (k: string, d: number) => (q.has(k) ? Number(q.get(k)) : d);
const c = await createCampus(document.getElementById('app')!, (q.get('quality') as QualityTier) ?? 'high'); c.engine.frozenScale = 1; c.engine.capped = false; c.engine.resize();
const times = await loadModules(c, new Set((q.get('skip') ?? '').split(','))); if (q.get('solid') !== '0') await loadCollision(c); else c.world.build();
const sky = c.systems.sky as unknown as { setTime(h: number): void; setWeather(w: WeatherId, s: number): void; setSeason?(s: string): void; setDay?(d: number): void; timeScale: number } | undefined;
function light(hour: number, weather?: WeatherId, season?: string): void { if (!sky) return; sky.timeScale = 0; if (season) sky.setSeason?.(season); sky.setTime(hour); if (weather) sky.setWeather(weather, 0); c.engine.shadows.invalidate(); c.engine.post.reset(); }
if (sky && q.has('day')) sky.setDay?.(n('day', 280)); light(n('hour', 15), (q.get('weather') as WeatherId) ?? 'clear', q.get('season') ?? undefined);
const cam = c.engine.camera, play = q.has('play'), dir = new THREE.Vector3();
function view(x: number, z: number, h = 1.65, yaw = 0, pitch = 0, fov = 55): void {
  c.player.cameraEnabled = false; const g = c.world.groundHeight(x, z), y = Math.max(g, c.world.floorHeight(x, z, g + 1)) + h; cam.position.set(x, y, z); const a = (yaw * Math.PI) / 180, p = (pitch * Math.PI) / 180; cam.fov = fov; cam.updateProjectionMatrix(); cam.lookAt(x + Math.sin(a) * Math.cos(p), y + Math.sin(p), z - Math.cos(a) * Math.cos(p));
  c.engine.ctx.player.position.set(x, g, z); cam.getWorldDirection(dir); const k = Math.min(140, 6 + h * 1.6) / (Math.hypot(dir.x, dir.z) || 1); c.engine.focus.set(x + dir.x * k, 0, z + dir.z * k); c.engine.focus.y = c.world.groundHeight(c.engine.focus.x, c.engine.focus.z); c.engine.shadows.invalidate(); c.engine.post.reset();
}
const v = VIEWS[q.get('view') ?? 'quad'] ?? VIEWS.quad;
if (play) { c.input.setEnabled(true); c.player.teleport(n('x', v.x), n('z', v.z), n('yaw', v.yaw)); c.engine.onFrame(() => c.engine.focus.copy(c.engine.ctx.player.position)); } else view(n('x', v.x), n('z', v.z), n('h', v.h ?? 1.65), n('yaw', v.yaw), n('pitch', v.pitch ?? 2), n('fov', v.fov ?? 55));
/** Exactly a photographer's camera: campus metres, absolute height, degrees, roll clockwise. */
function pose(x: number, north: number, h: number, yaw: number, pitch: number, roll: number, fov: number, focus?: [number, number]): void {
  view(x, -north, 2, yaw, pitch, fov); cam.position.set(x, h, -north); cam.up.set(0, 1, 0); const a = (yaw * Math.PI) / 180, p = (pitch * Math.PI) / 180; cam.lookAt(x + Math.sin(a) * Math.cos(p), h + Math.sin(p), -north - Math.cos(a) * Math.cos(p)); cam.rotateZ((-roll * Math.PI) / 180); cam.far = 6000; cam.updateProjectionMatrix();
  if (focus) c.engine.focus.set(focus[0], c.world.groundHeight(focus[0], -focus[1]), -focus[1]); c.engine.shadows.invalidate(); c.engine.post.reset();
}
if (q.has('cam')) { const p = q.get('cam')!.split(',').map(Number) as [number, number, number, number, number, number, number]; pose(...p, q.has('focus') ? (q.get('focus')!.split(',').map(Number) as [number, number]) : undefined); }
c.engine.start(); let f = 0; c.engine.onFrame(() => { if (++f === 40) (window as unknown as { __ready: boolean }).__ready = true; }); Object.assign(window, { __campus: c, __view: view, __pose: pose, __sky: light, __views: VIEWS, __times: { ...times, failed: c.failed }, THREE });
