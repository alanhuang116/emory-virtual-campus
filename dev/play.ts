// Controller test on the measured terrain: boxes to bump into, a stair to climb, scripted key presses.
import * as THREE from 'three';
import { Engine } from '../src/core/engine.ts';
import type { QualityTier } from '../src/core/types.ts';
import { Input } from '../src/player/input.ts';
import { PlayerSystem, type AvatarLike } from '../src/player/player.ts';
import { loadBakedLight } from '../src/render/bakedLight.ts';
import { World } from '../src/world/query.ts';
import { loadTerrain } from '../src/world/terrainData.ts';

const q = new URLSearchParams(location.search), eng = new Engine(document.getElementById('app')!, (q.get('quality') as QualityTier) ?? 'high');
const terrain = await loadTerrain(eng.assets), world = new World(terrain); eng.ctx.world = world; await loadBakedLight(eng.assets);
const x0 = -160, z0 = -140, n = 280, pos = new Float32Array((n + 1) ** 2 * 3), idx: number[] = [];
for (let r = 0, i = 0; r <= n; r++) for (let c = 0; c <= n; c++, i += 3) { pos[i] = x0 + c; pos[i + 2] = z0 + r; pos[i + 1] = terrain.height(x0 + c, z0 + r); if (r < n && c < n) { const a = r * (n + 1) + c; idx.push(a, a + n + 2, a + 1, a, a + n + 1, a + n + 2); } }
const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
const ground = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: 0x5f6b45, roughness: 0.95 })); ground.receiveShadow = true; eng.scene.add(ground, new THREE.HemisphereLight(0xffffff, 0x888888, 0)); eng.scene.background = new THREE.Color(0.35, 0.5, 0.8);
const px = Number(q.get('x') ?? -45), pz = Number(q.get('z') ?? 0), y0 = terrain.height(px, pz), grey = new THREE.MeshStandardMaterial({ color: 0xb9b4aa, roughness: 0.8 });
function box(x: number, y: number, z: number, w: number, h: number, d: number, walk = false): void {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), grey); m.position.set(x, y + h / 2, z); m.castShadow = m.receiveShadow = true; eng.scene.add(m); m.updateMatrixWorld();
  const a = m.geometry.clone().applyMatrix4(m.matrixWorld), p = a.getAttribute('position').array as Float32Array, ix = Uint32Array.from(a.getIndex()!.array); if (walk) world.addWalkable(p, ix); else world.addSolid(p, ix);
}
box(px, y0 - 2, pz - 12, 12, 6, 0.5); box(px + 6, y0 - 2, pz - 8, 0.5, 6, 8);          // wall straight ahead, corner to the right
for (let i = 0; i < 10; i++) box(px - 8, y0 - 1 + i * 0.16 - 0.16, pz - 4 - i * 0.32, 3, 1.16, 0.34, true); box(px - 8, y0 + 0.44, pz - 9.2, 3, 1.16, 3.6, true); // stair and landing
world.addPosts([px + 3, pz - 5, 0.3, y0 - 1, y0 + 6]); const post = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.3, 6), grey); post.position.set(px + 3, y0 + 2.5, pz - 5); post.castShadow = true; eng.scene.add(post); world.build();
const input = new Input(eng.renderer.domElement); input.setEnabled(true); const player = eng.add(new PlayerSystem(input)); await player.init(eng.ctx);
const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.28, 1.15, 6, 16), new THREE.MeshStandardMaterial({ color: 0x2b4a7a })); body.position.y = 0.86; body.castShadow = true; const nose = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.1, 0.3), grey); nose.position.set(0, 1.5, 0.3);
const av: AvatarLike = { object3D: new THREE.Group(), update() {} }; av.object3D.add(body, nose); player.setAvatar(av);
player.teleport(px, pz, 0); eng.onFrame(() => eng.focus.copy(eng.ctx.player.position)); eng.post.exposure = 0.62; eng.start();
const log: string[] = []; for (const e of ['player:jump', 'player:land', 'player:step'] as const) eng.events.on(e, () => log.push(e));
const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
async function run(): Promise<unknown> {
  const P = eng.ctx.player, out: Record<string, unknown> = {}, f = (v: number) => +v.toFixed(2);
  const hold = async (keys: string[], ms: number) => { keys.forEach((k) => input.press(k, true)); await wait(ms); keys.forEach((k) => input.press(k, false)); };
  player.teleport(px + 60, pz + 40, 90); let s = P.position.clone(); input.press('KeyW', true); await wait(900); s = P.position.clone(); let t = performance.now(); await wait(700); out.runSpeed = f((P.position.distanceTo(s) / (performance.now() - t)) * 1000);
  input.press('ShiftLeft', true); await wait(700); s = P.position.clone(); t = performance.now(); await wait(700); out.sprintSpeed = f((P.position.distanceTo(s) / (performance.now() - t)) * 1000); input.press('KeyW', false); input.press('ShiftLeft', false); await wait(600); out.stopped = f(Math.hypot(P.velocity.x, P.velocity.z));
  player.teleport(px, pz, 0); await wait(200); const base = P.position.y; let top = 0; const iv = setInterval(() => { top = Math.max(top, P.position.y - base); }, 4); t = performance.now(); input.press('Space', true); input.fire('jump'); await wait(60); while (!P.grounded && performance.now() - t < 3000) await wait(8); out.jump = { height: f(top), air: f((performance.now() - t) / 1000) }; clearInterval(iv); input.press('Space', false);
  await hold(['KeyW', 'ShiftLeft'], 3200); out.wallAhead = { gapToWall: f(P.position.z - (pz - 12 + 0.25)), y: f(P.position.y - world.groundHeight(P.position.x, P.position.z)) };
  await hold(['KeyD', 'ShiftLeft'], 2200); out.corner = { gapToSide: f(px + 5.75 - P.position.x), inside: P.position.z > pz - 12 };
  player.teleport(px + 3, pz - 1, 0); await hold(['KeyW'], 2200); out.post = { dist: f(Math.hypot(P.position.x - px - 3, P.position.z - pz + 5)), passed: P.position.z < pz - 5 };
  player.teleport(px - 8, pz - 1, 0); await hold(['KeyW'], 2300); out.stair = { climbed: f(P.position.y - y0), z: f(P.position.z - pz) };
  player.teleport(px, pz - 11, 0); player.yaw = Math.PI; await wait(900); out.cameraInFrontOfWall = { camZ: f(eng.camera.position.z - (pz - 12)), dist: f(eng.camera.position.distanceTo(P.position)) };
  out.events = Object.fromEntries(['player:jump', 'player:land', 'player:step'].map((k) => [k, log.filter((q2) => q2 === k).length])); player.teleport(px - 2, pz + 2, 340); await wait(500); return out;
}
Object.assign(window, { __run: run, __eng: eng, __player: player, __world: world }); (window as unknown as { __ready: boolean }).__ready = true;
