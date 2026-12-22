// The building system by itself, on a patch of the real ground, with the real sky.  ?dir=pieces (a folder in .cache/work/bpack, or "public" for the shipped files)
// Camera: &tx= &tz= target in campus metres (z south), &ty= height above ground there, &dist= &az= &el= &fov=  or &at=slug with the same offsets.  &occ=0 no occlusion.  &walk=1 moves the camera slowly (LOD changes).
import * as THREE from 'three';
import { Assets } from '../src/core/assets.ts';
import type { GameContext } from '../src/core/types.ts';
import { attachToStage } from '../src/sky/sky.ts';
import { BuildingSystem } from '../src/world/buildings.ts';
import { loadTerrain } from '../src/world/terrainData.ts';
import { createStage, num, params } from './stage.ts';

const dir = params.get('dir') ?? 'pieces';
const stage = createStage({ ground: false, hour: 15 }), A = new Assets(stage.renderer), T = await loadTerrain(A), path = dir === 'public' ? 'buildings/' : `../.cache/work/bpack/${dir}/`;
const list = await A.json<{ slug: string; bbox: number[] }[]>(`${path}buildings.json`), hit = list.find((b) => b.slug === params.get('at')), cx = hit ? (hit.bbox[0] + hit.bbox[3]) / 2 : 0, cz = hit ? (hit.bbox[2] + hit.bbox[5]) / 2 : 0, x = cx + num('tx', 0), z = cz + num('tz', 0), y = T.height(x, z) + num('ty', 1.65);
stage.look({ target: [x, y, z], dist: num('dist', 30), az: num('az', 215), el: num('el', 2), fov: num('fov', 55) });
if (num('eye', -1) >= 0) { stage.camera.position.y = T.height(stage.camera.position.x, stage.camera.position.z) + num('eye', 1.65); stage.controls.update(); }
const S = 500, N = 250, g = new THREE.PlaneGeometry(S, S, N, N).rotateX(-Math.PI / 2), p = g.attributes.position; for (let i = 0; i < p.count; i++) { p.setX(i, p.getX(i) + x); p.setZ(i, p.getZ(i) + z); p.setY(i, T.height(p.getX(i), p.getZ(i))); } g.computeVertexNormals();
const lawn = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: 0x55613a, roughness: 0.95 })); lawn.receiveShadow = true; stage.scene.add(lawn);
const sky = await attachToStage(stage, { hour: num('hour', 15), day: num('day', 290), weather: 'clear' }); sky.snap();
const env = (sky as unknown as { context: GameContext }).context.env, ctx = { renderer: stage.renderer, scene: stage.scene, camera: stage.camera, quality: stage.quality, assets: A, env, player: { position: stage.camera.position.clone() } } as unknown as GameContext;
const sys = new BuildingSystem(path, { occlusion: num('occ', 1) === 1 }); await sys.init(ctx); let t = 0;
stage.onFrame((dt) => { if (num('walk', 0)) { t += dt; stage.look({ dist: num('dist', 30) + 60 * (1 - Math.cos(t * 0.4)), az: num('az', 215), el: num('el', 2) }); } sys.update(dt); });
if (num('hide', 0)) sys.group.visible = false; Object.assign(window, { __sys: sys, __sky: sky }); stage.shadows.invalidate(); setTimeout(() => { stage.shadows.invalidate(); stage.ready(); }, 1200);
