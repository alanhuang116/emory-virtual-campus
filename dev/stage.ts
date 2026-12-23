// A lit test stage for one module at a time. Same lighting, shadows and tone curve as the game, so what looks right
// here looks right there.  URL parameters: quality=low|medium|high|ultra, hour=0..24, az, el, dist, tx, ty, tz, fov.
import '../src/render/shaderCore.ts';
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { Sky } from 'three/addons/objects/Sky.js';
import { LightProbeGenerator } from 'three/addons/lights/LightProbeGenerator.js';
import { PerfProbe } from '../src/core/perf.ts';
import { QUALITY } from '../src/core/quality.ts';
import type { QualitySettings, QualityTier } from '../src/core/types.ts';
import { G } from '../src/render/globals.ts';
import { PostChain } from '../src/render/post.ts';
import { share } from '../src/render/share.ts';
import { SunShadows } from '../src/render/sunShadows.ts';

export const params = new URLSearchParams(location.search);
export const num = (k: string, d: number) => (params.has(k) ? Number(params.get(k)) : d);

export interface Stage {
  renderer: THREE.WebGLRenderer; scene: THREE.Scene; camera: THREE.PerspectiveCamera; controls: OrbitControls; quality: QualitySettings;
  post: PostChain; shadows: SunShadows; ground: THREE.Mesh | null;
  setSun(hour: number): void;
  /** Point the camera: azimuth and elevation in degrees around the target. */
  look(o: { target?: [number, number, number]; dist?: number; az?: number; el?: number; fov?: number }): void;
  onFrame(fn: (dt: number, now: number) => void): void;
  /** Call once everything is loaded. */
  ready(): void;
}

export function createStage(opts: { ground?: boolean; target?: [number, number, number]; dist?: number; az?: number; el?: number; fov?: number; hour?: number } = {}): Stage {
  const quality = { ...QUALITY[(params.get('quality') as QualityTier) || 'high'] };
  const renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance', stencil: false });
  share(renderer);
  renderer.setPixelRatio(1); renderer.setSize(innerWidth, innerHeight); document.body.style.margin = '0'; document.body.style.overflow = 'hidden'; document.body.append(renderer.domElement);
  const scene = new THREE.Scene(); const camera = new THREE.PerspectiveCamera(opts.fov ?? 50, innerWidth / innerHeight, 0.1, 4000);
  const shadows = new SunShadows(scene, renderer, quality); const post = new PostChain(renderer, scene, camera, quality); post.setSize(innerWidth, innerHeight);
  const controls = new OrbitControls(camera, renderer.domElement); const probe = new PerfProbe(renderer);
  // Stand-in sky until the real one exists: Preetham dome, its reflection cube and its SH.
  const sky = new Sky(); sky.scale.setScalar(3000); (sky.material as THREE.ShaderMaterial).uniforms.turbidity.value = 3; (sky.material as THREE.ShaderMaterial).uniforms.rayleigh.value = 1.2; (sky.material as THREE.ShaderMaterial).uniforms.mieCoefficient.value = 0.004;
  const skyScene = new THREE.Scene(); const cubeRT = new THREE.WebGLCubeRenderTarget(64, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); const cubeCam = new THREE.CubeCamera(1, 5000, cubeRT);
  const pm = new THREE.PMREMGenerator(renderer); let env: THREE.WebGLRenderTarget | null = null;
  // Preetham output is display-referred; scale it into our radiometric range.
  const dim = (sky.material as THREE.ShaderMaterial); dim.fragmentShader = dim.fragmentShader.replace(/#include <tonemapping_fragment>/, 'gl_FragColor.rgb = min( pow( gl_FragColor.rgb, vec3( 1.25 ) ) * 0.17, vec3( 2.2 ) );\n#include <tonemapping_fragment>');
  let sunHour = -1;
  function setSun(hour: number): void {
    sunHour = hour; const h = ((hour - 12.6) / 12) * Math.PI, lat = 33.79 * THREE.MathUtils.DEG2RAD, dec = 0.18;
    const el = Math.asin(Math.sin(lat) * Math.sin(dec) + Math.cos(lat) * Math.cos(dec) * Math.cos(h)); const az = Math.atan2(-Math.cos(dec) * Math.sin(h), Math.sin(dec) * Math.cos(lat) - Math.cos(dec) * Math.sin(lat) * Math.cos(h));
    const d = new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)); G.uEmSunDir.value.copy(d);
    const k = THREE.MathUtils.smoothstep(d.y, -0.02, 0.35), warm = 1 - THREE.MathUtils.smoothstep(d.y, 0.02, 0.45);
    G.uEmSunColor.value.setRGB(5.2 * k, 5.0 * k * (1 - 0.3 * warm), 4.6 * k * (1 - 0.62 * warm)); shadows.sun.color.copy(G.uEmSunColor.value); shadows.sun.intensity = 1;
    dim.uniforms.sunPosition.value.copy(d); skyScene.add(sky); cubeCam.update(renderer, skyScene); scene.add(sky);
    const old = env; env = pm.fromCubemap(cubeRT.texture); scene.environment = env.texture; old?.dispose();
    LightProbeGenerator.fromCubeRenderTarget(renderer, cubeRT).then((p) => { p.sh.coefficients.forEach((c, i) => G.uEmSH.value[i].copy(c)); });
    shadows.invalidate();
  }
  let ground: THREE.Mesh | null = null;
  if (opts.ground !== false) {
    ground = new THREE.Mesh(new THREE.PlaneGeometry(1200, 1200).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x5f6b45, roughness: 0.95 })); ground.receiveShadow = true; scene.add(ground);
  }
  const look: Stage['look'] = (o) => {
    if (o.target) controls.target.set(...o.target); if (o.fov) { camera.fov = o.fov; camera.updateProjectionMatrix(); }
    const a = (o.az ?? 30) * THREE.MathUtils.DEG2RAD, e = (o.el ?? 12) * THREE.MathUtils.DEG2RAD, r = o.dist ?? 10;
    camera.position.set(Math.sin(a) * Math.cos(e) * r, Math.sin(e) * r, Math.cos(a) * Math.cos(e) * r).add(controls.target); controls.update();
  };
  look({ target: [num('tx', opts.target?.[0] ?? 0), num('ty', opts.target?.[1] ?? 1), num('tz', opts.target?.[2] ?? 0)], dist: num('dist', opts.dist ?? 10), az: num('az', opts.az ?? 30), el: num('el', opts.el ?? 12), fov: num('fov', opts.fov ?? 50) });
  setSun(num('hour', opts.hour ?? 15)); post.exposure = num('exposure', 0.62);
  const fns: ((dt: number, now: number) => void)[] = []; let last = performance.now(), frames = 0, done = false;
  renderer.setAnimationLoop((t) => {
    const dt = Math.min(0.1, (t - last) / 1000); last = t; G.uEmTime.value = t / 1000; probe.begin(); controls.update(); for (const f of fns) f(dt, t / 1000);
    shadows.update(camera, controls.target, G.uEmSunDir.value); post.render(dt); probe.end(); if (done && ++frames === 6) (window as unknown as { __ready: boolean }).__ready = true;
  });
  addEventListener('resize', () => { renderer.setSize(innerWidth, innerHeight); post.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); });
  const stage: Stage = { renderer, scene, camera, controls, quality, post, shadows, ground, setSun, look, onFrame: (f) => { fns.push(f); }, ready: () => { done = true; } };
  Object.assign(window, { __stage: stage, THREE, G }); return stage;
}
