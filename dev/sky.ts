// Test scene for src/sky: marble colonnade, 18 % grey card, chrome and matte ball, leafy cards, a person-sized box, lawn, concrete, asphalt,
// tree lines at 60 m … 1.6 km for haze.  URL: quality, hour, day, season, weather, timescale, view=quad|sun|up|horizon|away|close.
import * as THREE from 'three';
import { createStage, num, params } from './stage.ts';
import { attachToStage, EM_RIPPLES, type SkySystem } from '../src/sky/sky.ts';
import { injectCore } from '../src/render/shaderCore.ts';
import { G, LAYER_SHADOW_PROXY } from '../src/render/globals.ts';

const s = createStage({ ground: false, hour: 12 }); const { scene, camera, controls } = s;
const mat = (o: THREE.MeshStandardMaterialParameters, em?: object) => { const m = new THREE.MeshStandardMaterial(o); if (em) m.userData.em = em; return m; };
const lin = (r: number, g = r, b = r) => new THREE.Color().setRGB(r, g, b, THREE.LinearSRGBColorSpace);
const add = (g: THREE.BufferGeometry, m: THREE.Material, x = 0, y = 0, z = 0, cast = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = cast; o.receiveShadow = true; if (cast) o.layers.enable(LAYER_SHADOW_PROXY); scene.add(o); return o; };

/** Value-noise canvas texture so that surfaces are not perfectly flat in tone. */
function grain(size: number, base: [number, number, number], amp: number, scales: number[], repeat: number, seed = 1): THREE.CanvasTexture {
  const c = document.createElement('canvas'); c.width = c.height = size; const x = c.getContext('2d')!, d = x.createImageData(size, size); const h = (i: number, j: number, k: number) => { let n = Math.imul(i, 374761393) ^ Math.imul(j, 668265263) ^ Math.imul(k + seed, 1274126177); n = Math.imul(n ^ (n >>> 13), 1274126177); return ((n ^ (n >>> 16)) >>> 0) / 4294967296; };
  for (let j = 0; j < size; j++) for (let i = 0; i < size; i++) { let v = 0, w = 0; scales.forEach((f, k) => { const u = (i / size) * f, t = (j / size) * f, a = Math.floor(u), b = Math.floor(t), fu = u - a, ft = t - b, q = (m: number, n: number) => h((a + m) % f, (b + n) % f, k), A = 1 / (k + 1); v += A * ((q(0, 0) * (1 - fu) + q(1, 0) * fu) * (1 - ft) + (q(0, 1) * (1 - fu) + q(1, 1) * fu) * ft - 0.5); w += A; }); const m = 1 + (amp * v * 2) / w, o = (j * size + i) * 4; for (let c = 0; c < 3; c++) d.data[o + c] = Math.min(255, 255 * Math.pow(Math.max(base[c] * m, 0), 1 / 2.2)); d.data[o + 3] = 255; }
  x.putImageData(d, 0, 0); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(repeat, repeat); t.anisotropy = 8; return t;
}
const grass = mat({ map: grain(512, [0.075, 0.105, 0.032], 0.55, [512, 128, 32, 7], 240), roughness: 0.95 }, { wet: 0.3 }), concrete = mat({ map: grain(256, [0.42, 0.4, 0.36], 0.16, [256, 40, 6], 1), roughness: 0.85 }), asphalt = mat({ map: grain(256, [0.085, 0.085, 0.088], 0.5, [256, 128, 9], 1), roughness: 0.9 });
const marble = mat({ map: grain(256, [0.69, 0.68, 0.665], 0.12, [64, 14, 5], 1, 5), roughness: 0.5 }), dark = mat({ color: lin(0.03), roughness: 0.5 });
add(new THREE.PlaneGeometry(4000, 4000).rotateX(-Math.PI / 2), grass, 0, 0, 0, false);
// Puddles on the road: how a ground shader is meant to use emRipples().
asphalt.onBeforeCompile = (sh) => { injectCore(sh, asphalt); sh.fragmentShader = sh.fragmentShader.replace('void main() {', EM_RIPPLES + 'float puddle = 0.0;\nvoid main() {').replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
	vec3 pw = cameraPosition - vViewPosition * mat3( viewMatrix ); float hollow = emNoise( pw.xz * 0.55 ) * 0.7 + emNoise( pw.xz * 1.9 ) * 0.3; puddle = smoothstep( 1.02 - uEmWeather.y * 0.55, 1.1 - uEmWeather.y * 0.55, hollow + 0.12 );
	if ( puddle > 0.0 ) { vec2 r = emRipples( pw.xz ) * puddle; roughnessFactor = mix( roughnessFactor, 0.04, puddle ); diffuseColor.rgb *= 1.0 - 0.45 * puddle; normal = normalize( mix( normal, ( viewMatrix * vec4( normalize( vec3( - r.x, 1.0, - r.y ) ), 0.0 ) ).xyz, puddle ) ); }`)
	.replace('#include <lights_fragment_begin>', 'material.roughness = mix( material.roughness, 0.05, puddle );\n#include <lights_fragment_begin>'); }; asphalt.customProgramCacheKey = () => 'dev-puddles';
const strip = (m: THREE.MeshStandardMaterial, w: number, l: number, x: number, z: number, y: number) => { const g = new THREE.PlaneGeometry(w, l).rotateX(-Math.PI / 2); const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * w / 3, uv.getY(i) * l / 3); return add(g, m, x, y, z, false); };
strip(concrete, 3.2, 60, 2.2, 6, 0.012); strip(asphalt, 90, 7, 0, 16, 0.012);
// Colonnade facing south (toward +z): steps, columns, entablature, wall with dark windows.
for (let i = 0; i < 4; i++) add(new THREE.BoxGeometry(17 - i * 0.7, 0.16, 5.4 - i * 0.7), marble, 0, 0.08 + i * 0.16, -14.6);
for (let i = 0; i < 6; i++) { add(new THREE.CylinderGeometry(0.36, 0.44, 5.4, 32), marble, -6.5 + i * 2.6, 3.34, -12.9); add(new THREE.BoxGeometry(1.05, 0.22, 1.05), marble, -6.5 + i * 2.6, 6.15, -12.9); }
add(new THREE.BoxGeometry(15.4, 1.3, 1.1), marble, 0, 6.9, -12.95); add(new THREE.BoxGeometry(16.2, 0.25, 6), marble, 0, 7.65, -15.2); add(new THREE.BoxGeometry(26, 8.6, 9), marble, 0, 4.3, -20.6);
for (let i = 0; i < 8; i++) if (i < 2 || i > 5) for (let j = 0; j < 2; j++) add(new THREE.BoxGeometry(1.25, 2, 0.12), dark, -11.2 + i * 3.2, 2.5 + j * 3.6, -16.08);
add(new THREE.BoxGeometry(26.8, 0.4, 9.8), mat({ color: lin(0.32, 0.105, 0.055), roughness: 0.8 }), 0, 8.8, -20.6);
// A canopy over the road: rain must stop at its edge (quality high and up).
add(new THREE.BoxGeometry(6, 0.14, 4.4), dark, 3.5, 2.9, 14.6); for (const [x, z] of [[-2.8, -2], [2.8, -2], [-2.8, 2], [2.8, 2]]) add(new THREE.CylinderGeometry(0.06, 0.06, 2.9), dark, 3.5 + x, 1.45, 14.6 + z);
// Photographic references.
add(new THREE.BoxGeometry(0.6, 0.6, 0.02), mat({ color: lin(0.18), roughness: 1 }), -1.05, 1.25, 1.2); add(new THREE.CylinderGeometry(0.012, 0.012, 1), dark, -1.05, 0.5, 1.2);
add(new THREE.SphereGeometry(0.35, 48, 32), mat({ color: lin(0.95), metalness: 1, roughness: 0.03 }), 0.95, 0.9, 1.6); add(new THREE.CylinderGeometry(0.02, 0.02, 0.6), dark, 0.95, 0.3, 1.6);
add(new THREE.SphereGeometry(0.35, 48, 32), mat({ color: lin(0.5), roughness: 0.95 }), 0.05, 0.9, 1.6); add(new THREE.CylinderGeometry(0.02, 0.02, 0.6), dark, 0.05, 0.3, 1.6);
const person = add(new THREE.CapsuleGeometry(0.22, 0.95, 6, 16), mat({ color: lin(0.06, 0.1, 0.24), roughness: 0.85 }), 3.1, 0.95, -1.5); add(new THREE.SphereGeometry(0.115, 24, 16), mat({ color: lin(0.33, 0.19, 0.12), roughness: 0.55 }), 3.1, 1.66, -1.5);
// Leafy cards.
const leaf = (() => { const c = document.createElement('canvas'); c.width = c.height = 512; const x = c.getContext('2d')!; let r = 7; const R = () => (r = (r * 16807) % 2147483647) / 2147483647; for (let i = 0; i < 1500; i++) { const a = R() * 6.28, d = Math.sqrt(R()) * 226, l = 9 + R() * 9; x.save(); x.translate(256 + Math.cos(a) * d, 256 + Math.sin(a) * d); x.rotate(R() * 6.28); const g = 78 + R() * 26; x.fillStyle = `rgb(${g * 0.76},${g},${g * 0.47})`; x.beginPath(); x.ellipse(0, 0, l, l * 0.45, 0, 0, 6.3); x.fill(); x.restore(); } const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; })();
const leafMat = mat({ map: leaf, alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.7 }, { translucency: 0.35, wet: 0.5 }), bark = mat({ color: lin(0.11, 0.085, 0.06), roughness: 0.95 });
let seed = 5; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const treeAt = (x: number, z: number, h: number, cards: number) => { add(new THREE.CylinderGeometry(0.16, 0.34, h * 0.75, 12), bark, x, h * 0.375, z); const parts: THREE.Matrix4[] = []; const o = new THREE.Object3D(); for (let i = 0; i < cards; i++) { const a = rnd() * 6.28, e = Math.acos(1 - 1.5 * rnd()), d = h * 0.3 * Math.pow(rnd(), 0.4); o.position.set(x + Math.cos(a) * Math.sin(e) * d, h * 0.66 + Math.cos(e) * d * 0.95, z + Math.sin(a) * Math.sin(e) * d); o.rotation.set(rnd() * 3, rnd() * 6, rnd() * 3); o.scale.setScalar(h * (0.16 + rnd() * 0.08)); o.updateMatrix(); parts.push(o.matrix.clone()); } const im = new THREE.InstancedMesh(new THREE.PlaneGeometry(1.6, 1.6), leafMat, parts.length); parts.forEach((m, i) => im.setMatrixAt(i, m)); im.castShadow = im.receiveShadow = true; scene.add(im); };
treeAt(-9.5, -4, 12, 130); treeAt(10.5, -7, 14, 150); treeAt(17, 5, 11, 110); treeAt(-19, 8, 13, 110);
// Distant tree lines and a far tower, for aerial perspective.
const far = mat({ map: grain(256, [0.045, 0.062, 0.022], 0.9, [90, 40, 13], 1, 3), roughness: 1 }, { wet: 0.3 }); for (const [d, n, h] of [[70, 40, 13], [180, 70, 18], [450, 110, 26], [900, 150, 38], [1600, 180, 60]] as const) { const g = new THREE.SphereGeometry(1, 14, 10), im = new THREE.InstancedMesh(g, far, n), o = new THREE.Object3D(); for (let i = 0; i < n; i++) { const a = (i + rnd() * 0.7) / n * 6.283, hh = h * (0.55 + rnd() * 0.5); o.position.set(Math.sin(a) * d * (1 + rnd() * 0.15), hh * 0.35, -Math.cos(a) * d * (1 + rnd() * 0.15)); o.scale.set(d * 3.6 / n * (0.7 + rnd() * 0.5), hh * 0.65, d * 3.6 / n); o.updateMatrix(); im.setMatrixAt(i, o.matrix); } im.castShadow = d < 100; im.receiveShadow = d < 100; scene.add(im); }

// Street lamps: baked pools of light on the ground, as tools/geo makes them for the campus, plus glowing heads.
{ const L = [[5, -9], [-0.6, 1], [5, 11], [-14, 2], [18, -2], [-6, 20.5], [14, 20.5], [32, 12], [44, 20.5]], H = 4.4, n = 256, S = 120, d = new Uint8Array(n * n); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { let e = 0; for (const [x, z] of L) { const r2 = ((i + 0.5) / n * S - S / 2 - x) ** 2 + ((j + 0.5) / n * S - S / 2 - z) ** 2; e += (1 + r2 / (H * H)) ** -1.5; } d[j * n + i] = Math.min(255, 255 * Math.sqrt(Math.min(1, e))); }
  const t = new THREE.DataTexture(d, n, n, THREE.RedFormat); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; G.uEmLampTex.value = t; G.uEmLampBox.value.set(-S / 2, -S / 2, 1 / S, 1 / S);
  const bulb = new THREE.MeshStandardMaterial({ color: 0, emissive: lin(1, 0.72, 0.42), roughness: 0.4 }); for (const [x, z] of L) { add(new THREE.SphereGeometry(0.16, 20, 12), bulb, x, H, z); add(new THREE.CylinderGeometry(0.045, 0.07, H), dark, x, H / 2, z); } s.onFrame(() => { bulb.emissiveIntensity = 0.02 + 9 * G.uEmNight.value; }); }

const VIEWS: Record<string, [number, number, number, number, number, number, number]> = { // eye xyz, heading, pitch, fov, —
  quad: [1.2, 1.68, 9.5, -8, 5, 55, 0], close: [0, 1.5, 4.2, 0, -7, 45, 0], up: [1.2, 1.68, 9.5, 20, 42, 65, 0], horizon: [26, 1.7, 30, 60, 9, 55, 0], away: [1.2, 1.68, 2, 165, 7, 60, 0], zenith: [26, 1.7, 30, 0, 89, 90, 0], road: [-6, 1.68, 19.5, 40, -4, 55, 0], canopy: [-2.5, 1.68, 17.5, 62, -4, 55, 0],
};
let target: SkySystem;
export function view(name: string): void {
  const v = VIEWS[name === 'sun' ? 'horizon' : name] ?? VIEWS.quad; let h = v[3] * Math.PI / 180, p = v[4] * Math.PI / 180; if (name === 'sun') { const d = (target as unknown as { sun: THREE.Vector3 }).sun; h = Math.atan2(d.x, -d.z); p = Math.max(0.12, Math.min(Math.asin(d.y), 0.9)); }
  camera.fov = num('fov', v[5]); camera.updateProjectionMatrix(); camera.position.set(v[0], v[1], v[2]); controls.target.set(v[0] + Math.sin(h) * Math.cos(p), v[1] + Math.sin(p), v[2] - Math.cos(h) * Math.cos(p)); controls.update();
}
const t0 = performance.now(); target = await attachToStage(s, { hour: 14, weather: 'partly' }); (window as unknown as { __initMs: number }).__initMs = Math.round(performance.now() - t0); (window as unknown as { __view: typeof view }).__view = view; view(params.get('view') ?? 'quad'); target.snap();
s.ready();
