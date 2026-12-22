// Swatch wall for the building material. ?mats=marble_slab,brick_red,…  &cols=4  &cell=4 (metres)  &roof=1 (tilted panels)  &yaw=45 (which way the wall looks: 0 south, 90 east, -45 south-west)
// &sky=0 plain stage light instead of the real sky; otherwise hour, day, season, weather as in src/sky.  &d=8 &x= &y= camera distance and position on the wall, &side=60 look along the wall
import * as THREE from 'three';
import { Assets } from '../src/core/assets.ts';
import { encode, type Raw } from '../src/world/buildings/format.ts';
import { createBuildingMaterial } from '../src/world/buildings/material.ts';
import { ID, isSpecial, MATERIALS } from '../src/world/buildings/table.ts';
import { attachToStage } from '../src/sky/sky.ts';
import { createStage, num, params } from './stage.ts';

const cell = num('cell', 4), gap = 0.25, names = params.get('mats')?.split(',') ?? MATERIALS.filter((m) => m.kind !== 'glass').map((m) => m.name), cols = num('cols', Math.ceil(Math.sqrt(names.length * 1.6))), rows = Math.ceil(names.length / cols);
const yaw = num('yaw', -45), cy = Math.cos((yaw * Math.PI) / 180), sy = Math.sin((yaw * Math.PI) / 180), turn = (x: number, y: number, z: number): [number, number, number] => [x * cy + z * sy, y, -x * sy + z * cy];
const W = (cell + gap) * cols - gap, H = (cell + gap) * rows - gap;
const stage = createStage({ target: turn(num('x', 0), num('y', H / 2 + 0.02), 0), dist: num('d', Math.max(H, W / 1.6) * 1.12), az: yaw + num('side', 0), el: num('el', 0), hour: 15 });
if (num('sky', 1)) (await attachToStage(stage, { hour: 15, day: 290, weather: 'clear' })).snap();

export function mesh(raw: Raw, idx: number[], mat: THREE.Material, depth?: THREE.Material): THREE.Mesh {
  const e = encode(raw), g = new THREE.BufferGeometry(); g.setAttribute('aPos', new THREE.BufferAttribute(e.aPos, 4)); g.setAttribute('aUv', new THREE.BufferAttribute(e.aUv, 4));
  g.setAttribute('aNrm', new THREE.BufferAttribute(e.aNrm, 2, true)); g.setAttribute('aEm', new THREE.BufferAttribute(e.aEm, 4)); g.setIndex(idx);
  const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.castShadow = m.receiveShadow = true; m.customDepthMaterial = depth; return m;
}
const mats = await createBuildingMaterial(new Assets(stage.renderer), stage.quality); if (num('half', 0) === 0) await mats.refine(); console.log('building textures', mats.textureMB.toFixed(1), 'MB');
const raw = { n: 0, pos: [] as number[], nrm: [] as number[], uv: [] as number[], em: [] as number[], h: [] as number[] }, idx: number[] = [], tilt = num('roof', 0) ? 0.35 : 0;
names.forEach((name, k) => {
  const x0 = (k % cols) * (cell + gap) - W / 2, y0 = (rows - 1 - Math.floor(k / cols)) * (cell + gap) + 0.02, n0 = raw.n, id = ID[name] ?? 0, up = tilt * cell, len = Math.hypot(cell, up);
  for (const [a, b] of [[0, 0], [1, 0], [1, 1], [0, 1]]) { raw.pos.push(...turn(x0 + a * cell, y0 + b * cell, -b * up)); raw.nrm.push(...turn(0, up / len, cell / len)); raw.uv.push(x0 + a * cell, (tilt ? 0 : y0) + b * len); raw.em.push(id, 128, (k * 37) & 255, 255); raw.h.push(num('base', 0) ? 0.001 : 0); raw.n++; }
  idx.push(n0, n0 + 1, n0 + 2, n0, n0 + 2, n0 + 3);
});
// each quad with the program that the game uses for it; &far=1 the one for a distance
for (const k of ['near', 'special'] as const) { const part = idx.filter((_, i) => isSpecial(raw.em[idx[i - (i % 6)] * 4]) === (k === 'special')); if (part.length) stage.scene.add(mesh(raw, part, num('far', 0) ? mats.far : mats[k], mats.depth)); }
stage.ready();
