// The things one can ride: ?what=bicycle|disc|shuttle  &colour=hex &steer=deg &crank=deg &stand=1 &lights=1 &open=0..1 &spin=1 &view=seat (shuttle: look out of seat n: &seat=n)
import * as THREE from 'three';
import { createStage, num, params } from './stage.ts';
import { Assets } from '../src/core/assets.ts';
import { G } from '../src/render/globals.ts';
import { loadLibrary, stack } from '../src/world/props/library.ts';
import { PropField } from '../src/world/props/field.ts';
import { makeBicycle, makeDisc, makeShuttle } from '../src/world/props/rides.ts';
const what = params.get('what') ?? 'bicycle', s = createStage({ target: [0, what === 'shuttle' ? 1.5 : 0.55, what === 'shuttle' ? 2.5 : 0], dist: what === 'shuttle' ? 14 : 3, az: 60, el: 10, fov: 40 }), as = new Assets(s.renderer), lib = await loadLibrary(as), f = new PropField(lib, s.scene); f.setQuality(s.quality); f.showLod = -1;
for (const [slot, n] of [['uPropDetail', 'detail'], ['uPropSigns', 'signs'], ['uPropCars', 'cars']]) { const low = await as.texture(`props/${n}.ktx2`, { repeat: n === 'detail' }); f.uniforms[slot].value = params.has('half') ? low : stack(await as.texture(`props/${n}_top.ktx2`), low); f.uniforms[slot].value.anisotropy = s.quality.anisotropy; }
if (s.ground) (s.ground.material as THREE.MeshStandardMaterial).color.set(params.get('ground') ?? '#8d8880'); f.set([]); if (s.ground) s.ground.position.y = 0;
if (params.has('night')) { G.uEmNight.value = 1; G.uEmSunColor.value.setRGB(0.02, 0.03, 0.05); s.shadows.sun.color.copy(G.uEmSunColor.value); s.scene.environmentIntensity = 0.03; setTimeout(() => { for (const v of G.uEmSH.value) v.multiplyScalar(0.02); }, 300); }
const D = Math.PI / 180, colour = parseInt(params.get('colour') ?? '1f5a4a', 16); let tick = (_t: number) => {};
if (what === 'bicycle') {
  const b = makeBicycle(f, colour); s.scene.add(b.object); b.steering.rotation.y = num('steer', 0) * D; b.cranks.rotation.x = num('crank', 0) * D; for (const p of b.pedals) p.rotation.x = -b.cranks.rotation.x; b.setStand(+(params.get('stand') || params.has('stand'))); b.setLights(params.has('lights')); if (params.has('dots')) for (const p of [b.seat, ...b.bars, b.crank]) { const m = new THREE.Mesh(new THREE.SphereGeometry(0.012), new THREE.MeshBasicMaterial({ color: 0xff00ff, depthTest: false })); m.position.copy(p); b.object.add(m); }
  if (params.has('spin')) tick = (t) => { b.wheels[0].rotation.x = b.wheels[1].rotation.x = t * 8; b.cranks.rotation.x = t * 4; for (const p of b.pedals) p.rotation.x = -t * 4; b.steering.rotation.y = 0.3 * Math.sin(t); };
} else if (what === 'disc') { const d = makeDisc(f); d.position.y = 0.5; d.rotation.set(num('rx', 0) * D, 0, 0); s.scene.add(d); }
else { const b = makeShuttle(f); s.scene.add(b.object); b.setDoors(num('open', 0)); b.setLights(params.has('lights')); for (const w of b.steered) w.rotation.y = num('steer', 0) * D; if (params.has('seat')) { const e = b.seats[num('seat', 0)], a = (e.heading + num('look', 0)) * D; s.controls.enabled = false; tick = () => { s.camera.position.copy(e.eye); s.camera.lookAt(e.eye.x - Math.sin(a), e.eye.y + num('pitch', 0) * D, e.eye.z + Math.cos(a)); if (params.has('fov')) { s.camera.fov = num('fov', 60); s.camera.updateProjectionMatrix(); } }; } }
s.onFrame(() => { tick(performance.now() / 1000); s.scene.updateMatrixWorld(); f.update(s.camera, s.controls.target, innerHeight); }); Object.assign(window, { __field: f, __lib: lib }); s.ready();
