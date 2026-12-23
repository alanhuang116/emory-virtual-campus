// Plants on the empty stage.  ?show=row (every tree model beside a 1.8 m figure) | one&id=oak_open_l | shrubs | grove | avenue | photo (marble wall and lawn as in the summer photos of the Quadrangle)
// ?show=grid&gap=110 (all of them so far apart that none shades another)
//   &lod=0|1|2 forces a detail level   &season=spring|summer|autumn|winter  &hour= &weather= &wind=0..1   &from=0&n=8 part of the row
import { createStage, num, params } from './stage.ts';
import * as THREE from 'three';
import { Assets } from '../src/core/assets.ts';
import { Events } from '../src/core/events.ts';
import type { GameContext, WorldQuery } from '../src/core/types.ts';
import { G } from '../src/render/globals.ts';
import { VegetationSystem } from '../src/world/vegetation.ts';
import type { Plant } from '../src/world/vegetation/plants.ts';

const show = params.get('show') ?? 'row', S = createStage({ target: [0, 4, 0], dist: 24, el: 6, hour: 15, fov: 45 }), assets = new Assets(S.renderer);
const flat = { groundHeight: () => 0, floorHeight: () => 0, surfaceAt: () => 'grass', groundNormal: (_x: number, _z: number, o: THREE.Vector3) => o.set(0, 1, 0) } as unknown as WorldQuery;
const player = { position: new THREE.Vector3() }, ctx = { renderer: S.renderer, scene: S.scene, camera: S.camera, quality: S.quality, world: flat, assets, events: new Events(), player } as unknown as GameContext;
if (params.get('sky') !== '0') { const { attachToStage } = await import('../src/sky/sky.ts'); await attachToStage(S, { hour: num('hour', 15) }); }
const seasons = ['spring', 'summer', 'autumn', 'winter'], se = seasons.indexOf(params.get('season') ?? 'summer'); G.uEmSeason.value.set(+(se === 0), +(se === 1), +(se === 2), +(se === 3)); if (params.has('wind')) G.uEmWind.value.z = num('wind', 0.25);
const v = new VegetationSystem({ trees: false }); await v.init(ctx); const kit = (v as unknown as { kit: import('../src/world/vegetation/data.ts').Kit }).kit; v.field.force = num('lod', -1);
const figure = (x: number, z: number) => { const m = new THREE.Mesh(new THREE.CapsuleGeometry(0.23, 1.34, 6, 14), new THREE.MeshStandardMaterial({ color: 0x3a4f78, roughness: 0.8 })); m.position.set(x, 0.9, z); m.castShadow = m.receiveShadow = true; S.scene.add(m); };
let seed = 7; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
const put = (id: string, x: number, z: number, o: Partial<Plant> = {}): Plant => ({ x, y: 0, z, model: kit.modelIndex(id), yaw: rnd() * 6.28, sx: 1, sy: 1, leaf: 1, crowd: 0, seed: rnd(), ...o });
const trees = kit.models.filter((m) => m.kind === 'tree'), shrubs = kit.models.filter((m) => m.kind !== 'tree');
if (show === 'row') { let x = 0; const list = trees.slice(num('from', 0), num('from', 0) + num('n', 8)), P: Plant[] = []; for (const m of list) { x += m.R + 0.8; P.push(put(m.id, x, 0)); figure(x + m.R * 0.6, 3); x += m.R + 0.8; } for (const p of P) p.x -= x / 2; S.scene.traverse((o) => { if ((o as THREE.Mesh).geometry instanceof THREE.CapsuleGeometry) o.position.x -= x / 2; }); v.field.add(P); }
else if (show === 'grid') { const gap = num('gap', 110), P = trees.map((m, i) => put(m.id, ((i % 6) - 2.5) * gap, (Math.floor(i / 6) - 2.5) * gap)); v.field.add(P); }
else if (show === 'one') { v.field.add([put(params.get('id') ?? 'oak_open_l', 0, 0, { yaw: num('yaw', 0), seed: num('seed', 0.37) })]); figure(2.5, 2); }
else if (show === 'shrubs') { let x = -shrubs.length * 1.4; for (const m of shrubs) { v.field.add([put(m.id, x, 0, { yaw: 0 })]); x += 2.8; } figure(0, 1.6); }
else if (show === 'grove') { const P: Plant[] = []; for (let i = 0; i < 420; i++) { const a = i * 2.39996, r = 5.2 * Math.sqrt(i + 0.8), big = trees.filter((m) => m.id.includes('forest')), m = rnd() < 0.24 ? 'understory' : big[Math.floor(rnd() * big.length)].id; P.push(put(m, Math.cos(a) * r + rnd() * 2, Math.sin(a) * r + rnd() * 2, { sx: 0.85 + rnd() * 0.3, sy: 0.85 + rnd() * 0.3, crowd: 0.9 })); } v.field.add(P); figure(2, 5); }
else if (show === 'photo') {
  const wall = new THREE.Mesh(new THREE.BoxGeometry(70, 12, 2), new THREE.MeshStandardMaterial({ color: new THREE.Color().setRGB(0.70, 0.69, 0.67), roughness: 0.8 })); wall.position.set(0, 6, -17); wall.castShadow = wall.receiveShadow = true; S.scene.add(wall); (S.ground!.material as THREE.MeshStandardMaterial).color.setRGB(0.082, 0.135, 0.030);
  v.field.add([put('maple_open_m', -12.5, -7, { sx: 1.25, sy: 0.9 }), put('oak_open_m', 12.5, -7, { sx: 1.1, sy: 0.85 }), put('willow_open_l', -27, 3), put('oak_open_l', 27, 1, { sy: 0.9 }), put('magnolia_l', 25, -13, { sy: 0.7, sx: 0.8 })]); figure(1, -12);
}
else { const id = params.get('id') ?? 'willow_open_l', P: Plant[] = []; for (let i = -12; i < 13; i++) for (const s of [-1, 1]) P.push(put(id, s * 6.5, i * 11 + rnd(), { sx: 0.9 + rnd() * 0.2, sy: 0.9 + rnd() * 0.2 })); v.field.add(P); figure(1.5, -2); }
S.onFrame(() => { if (params.has('wind')) G.uEmWind.value.z = num('wind', 0.25); player.position.copy(S.controls.target); player.position.y = 0; v.update(); }); Object.assign(window, { __veg: v, __kit: kit }); S.ready();
