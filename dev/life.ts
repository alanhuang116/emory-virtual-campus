// The animals by themselves.   ?mode=sheet&clip=hop&n=8            one clip as a contact sheet, phases side by side
//                              ?mode=turn&clip=sit&t=0.4&n=6       one moment from all sides
//                              ?mode=poses&list=SIT,EAT            several poses, from the side and at an angle
//                              ?mode=bird&kind=robin&model=air     a bird from all sides;  &list=robin,crow  several kinds;  &pose=peck|perch|flap  &ph=0.2
//                              &hen  the other plumage of the sparrow
//                              &run  drawn as something that moves   &lod=0  &dist=1  &az=  &el=  &hour=  &quality=
// On the real campus:          ?mode=scene&view=quad&hour=10&season=autumn&skip=crowd,props      then in the page:
//   __watch(i, dist, az, el, fov)  the camera stays with squirrel i;  __visitor(x, z) puts the player somewhere;  __test(minutes)  simulates and checks.
import * as THREE from 'three';
import { CHANNELS, SquirrelRig, euler } from '../src/world/life/rig.ts';
import { compile, sample } from '../src/world/life/clips.ts';
import { B, beat, BIRD_CHANNELS, BirdRig, type BirdMeta } from '../src/world/life/birdrig.ts';
const params = new URLSearchParams(location.search), mode = params.get('mode') ?? 'turn', num = (k: string, d: number): number => (params.has(k) ? Number(params.get(k)) : d);
if (mode === 'scene') void (await import('./life-scene.ts')).scene(); else await studio();


async function studio(): Promise<void> {
  const [{ createStage }, { attachToStage }, { Assets }, { loadLife }, { Herd }] = await Promise.all([import('./stage.ts'), import('../src/sky/sky.ts'), import('../src/core/assets.ts'), import('../src/world/life/data.ts'), import('../src/world/life/gpu.ts')]);
  if (mode === 'bird') return birds();
  const list = (params.get('list') ?? 'STAND,CROUCH,FORAGE,SIT,ALERT,EAT').split(','), n = mode === 'poses' ? list.length * 2 : num('n', mode === 'turn' ? 6 : 8), cols = num('cols', mode === 'poses' ? list.length : Math.min(n, 4)), gap = num('gap', 0.42), gapZ = num('gapz', gap), rows = Math.ceil(n / cols), lod = num('lod', 0);
  const S = createStage({ target: [((cols - 1) * gap) / 2, num('ty', 0.09), ((rows - 1) * gapZ) / 2], dist: num('dist', 1.6), az: num('az', 0), el: num('el', 12), fov: num('fov', 40), hour: 10 });
  await attachToStage(S, { hour: num('hour', 10) });
  const data = await loadLife(new Assets(S.renderer, '/assets/'), params.get('quality') === 'low'), herd = new Herd(), meta = data.meta.models.squirrel, rig = new SquirrelRig(meta), clips = compile(rig); herd.fill(data, 64 * 30, 1200, 400); S.scene.add(herd.group);
  const q = new Float32Array(CHANNELS), e = new Float64Array(9), slots = Array.from({ length: n }, () => herd.reserve(meta.bones.length)); let frame = 0, strain = 0;
  const yaw0 = num('yaw', 0) * (Math.PI / 180), one = clips[params.get('clip') ?? 'sit']; const speed = num('speed', 0);
  S.onFrame((_dt, now) => {
    herd.begin(frame++);
    for (let i = 0; i < n; i++) {
      const x = (i % cols) * gap, z = Math.floor(i / cols) * gapZ, a = mode === 'poses' ? yaw0 + (i < cols ? Math.PI / 2 : 0.6) : mode === 'turn' ? (i / n) * 2 * Math.PI + yaw0 : yaw0 + Math.PI / 2; sample(mode === 'poses' ? clips[list[i % cols]] : one, mode !== 'sheet' ? num('t', 0) + now * speed : (i / n) * one.dur + now * speed, q); rig.solve(q); strain = Math.max(strain, rig.strain); euler(e, 0, 0, a, 0); rig.emit(herd.bones, slots[i], e, x, 0, z, 1);
      herd.add(meta.lods, lod, slots[i], params.has('run') ? 0.93 : 1, 0, num('tone', 1)); herd.add(meta.lods, Math.max(lod, 1), slots[i], 1, 0, 1, 0, true);
    }
    herd.end();
  });
  Object.assign(window, { __life: { herd, rig, clips, get strain() { return strain; } }, THREE }); S.ready();
}
/** Birds: every kind of `list` in one row from the side, or one kind from all sides. */
async function birds(): Promise<void> {
  const [{ createStage }, { attachToStage }, { Assets }, { loadLife }, { Herd }] = await Promise.all([import('./stage.ts'), import('../src/sky/sky.ts'), import('../src/core/assets.ts'), import('../src/world/life/data.ts'), import('../src/world/life/gpu.ts')]);
  const list = params.get('list')?.split(',') ?? null, kinds = list ?? [params.get('kind') ?? 'robin'], n = list ? list.length : num('n', 6), cols = num('cols', Math.min(n, 3)), gap = num('gap', 0.32), gapZ = num('gapz', gap), rows = Math.ceil(n / cols), air = params.get('model') === 'air', lod = num('lod', 0), pose = params.get('pose') ?? (air ? 'flap' : 'stand');
  const S = createStage({ target: [((cols - 1) * gap) / 2, num('ty', 0.08), ((rows - 1) * gapZ) / 2], dist: num('dist', 1.4), az: num('az', 0), el: num('el', 12), fov: num('fov', 34), hour: 10 }); await attachToStage(S, { hour: num('hour', 10) });
  const data = await loadLife(new Assets(S.renderer, '/assets/'), false), herd = new Herd(), rigs = kinds.map((k) => new BirdRig(data.meta.models[k] as BirdMeta)), q = new Float32Array(BIRD_CHANNELS), e = new Float64Array(9), slots: number[] = []; herd.fill(data, 17 * 40, 1200, 400); for (let i = 0; i < n; i++) slots.push(herd.reserve(17)); S.scene.add(herd.group); let frame = 0;
  S.onFrame(() => {
    herd.begin(frame++);
    for (let i = 0; i < n; i++) {
      const g = rigs[i % rigs.length], k = kinds[i % kinds.length], a = list ? num('yaw', 90) * (Math.PI / 180) : (i / n) * 2 * Math.PI + num('yaw', 0) * (Math.PI / 180), x = (i % cols) * gap, z = Math.floor(i / cols) * gapZ; g.rest(q);
      if (pose === 'peck') { q[B.Y] = g.peckY; q[B.P] = g.peckP; q[B.NP] = g.peckP - 0.55; q[B.HP] = Math.max(-1.45, g.peckP - 0.95); }
      if (air) { q[B.Y] = num('y', 0.12); q[B.P] = num('pitch', 8) * (Math.PI / 180); q[B.NP] = q[B.P] - 0.05; q[B.TS] = num('tail', 0.7); q[B.LEGS] = pose === 'glide' ? 0 : num('legs', 0); beat(q, list || params.has('ph') ? num('ph', 0) : i / n, pose === 'glide' ? 0 : num('amp', 0.85), num('mid', 0.12), num('flex', 0.75), num('fold', 0), num('sweep', 0.12), 0); }
      g.solve(q); euler(e, 0, 0, a, 0); g.emit(herd.bones, slots[i], e, x, 0, z, 1); const L = data.meta.models[air ? `${k}_fly` : k].lods; herd.add(L, lod, slots[i], 1, 0, 1, 0, false, params.has('hen') ? 0.125 : 0); herd.add(L, Math.max(lod, 1), slots[i], 1, 0, 1, 0, true);
    }
    herd.end();
  });
  Object.assign(window, { __life: { herd, rigs }, THREE }); S.ready();
}
