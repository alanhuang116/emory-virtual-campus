import * as THREE from 'three';
import { EM_SHARED, LAYER_SHADOW_PROXY } from '../render/globals.ts';
import { SunMap } from '../render/sunMap.ts';
import { colorTarget, depthOnly } from './pass.ts';

/** GLSL: 1 where falling drops arrive, 0 behind a roof or wall. Needs the uniforms of `Shelter` and EM_PARS of the globals. */
export const SHELTER_GLSL = /* glsl */ `
${EM_SHARED} uniform highp sampler2D uRoofTex; uniform highp mat4 uRoofMat; uniform float uRoof;
float unsheltered( vec3 p ) {
	if ( uEmDry > 0.5 ) { vec3 b = abs( ( uEmCarried * vec4( p, 1.0 ) ).xyz ); if ( max( b.x, max( b.y, b.z ) ) < 1.0 ) return 0.0; }
	if ( emNoGlass( p ) < 0.5 ) return 0.0; if ( uRoof < 0.5 ) return 1.0; vec3 q = ( uRoofMat * vec4( p, 1.0 ) ).xyz; vec2 d = abs( q.xy - 0.5 );
	return max( d.x, d.y ) > 0.495 ? 1.0 : step( q.z, textureLod( uRoofTex, q.xy, 0.0 ).r );
}
`;

/**
 * What stands in the way of the rain: a depth map of the campus around the player, seen from where the drops come, so that porches and the
 * lee side of a wall stay dry even when the wind drives the rain. It borrows three's shadow renderer with a light of its own that shines on
 * nothing, which makes every module's shadow proxies work unchanged. Drawn once every few seconds; only on the higher tiers.
 * Elsewhere the heights that the sun map has anyway say what lies under a roof or a bridge, a metre exactly and straight from above (coarse).
 */
const HALF = 34, AWAY = 130, REST = 5, MOVE = 8, SIZE = 512;
export class Shelter {
  readonly uniforms = { uRoofTex: { value: null as THREE.Texture | null }, uRoofMat: { value: new THREE.Matrix4() }, uRoof: { value: 0 } };
  private map = new THREE.WebGLRenderTarget(SIZE, SIZE); private light = new THREE.DirectionalLight(); private stage = new THREE.Scene(); private target = colorTarget(1, 1, { type: THREE.UnsignedByteType }); private at = new THREE.Vector3(1e9, 0, 0); private dir = new THREE.Vector3(); private age = 0; private c = new THREE.Vector3(); private d = new THREE.Vector3();

  constructor(private renderer: THREE.WebGLRenderer, private scene: THREE.Scene) {
    const s = this.light.shadow, cam = s.camera; this.light.castShadow = true; this.light.name = 'rain-shelter'; s.mapSize.set(SIZE, SIZE); s.autoUpdate = false; cam.left = cam.bottom = -HALF; cam.right = cam.top = HALF; cam.near = 1; cam.far = AWAY * 2; cam.updateProjectionMatrix(); cam.layers.set(LAYER_SHADOW_PROXY);
    // A plain depth texture: Direct3D cannot compare depths in a vertex shader (it loses the context), so three's own comparing one must not be used.
    const z = new THREE.DepthTexture(SIZE, SIZE, THREE.UnsignedIntType); z.minFilter = z.magFilter = THREE.NearestFilter; z.compareFunction = null; this.map.depthTexture = z; this.uniforms.uRoofTex.value = z;
    // The shadow renderer only works while three is drawing something, so draw a single invisible point.
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(3), 3)); const o = new THREE.Points(g, new THREE.RawShaderMaterial({ name: 'rain-shelter', glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, vertexShader: 'in vec3 position; void main() { gl_Position = vec4( 2.0, 2.0, position.z, 1.0 ); gl_PointSize = 1.0; }', fragmentShader: 'precision lowp float; out vec4 c; void main() { c = vec4( 0.0 ); }' }));
    o.frustumCulled = false; o.onBeforeRender = (r, _s, camera) => { r.shadowMap.render([this.light], this.scene, camera); }; this.stage.add(o);
  }
  off(): void { this.uniforms.uRoof.value = 0; this.at.x = 1e9; }
  coarse(): void { const u = this.uniforms, r = SunMap.roofs; this.at.x = 1e9; u.uRoof.value = r.tex ? 1 : 0; if (r.tex) { u.uRoofTex.value = r.tex; u.uRoofMat.value.copy(r.mat); } }
  /** `fall` = mean velocity of the drops. */
  update(dt: number, camera: THREE.PerspectiveCamera, fall: THREE.Vector3): void {
    const s = this.light.shadow; if (s.map !== this.map) s.map = depthOnly(this.renderer, this.map); this.age += dt; const d = this.d.copy(fall).normalize(); if (d.y > -0.5) { const k = Math.sqrt(0.75 / Math.max(d.x * d.x + d.z * d.z, 1e-6)); d.set(d.x * k, -0.5, d.z * k); }
    camera.getWorldDirection(this.c); this.c.y = 0; this.c.normalize().multiplyScalar(HALF * 0.35).add(camera.position);
    this.uniforms.uRoofTex.value = this.map.depthTexture; if (this.at.x < 1e8 && this.uniforms.uRoof.value > 0 && this.age < REST && this.c.distanceTo(this.at) < MOVE && d.dot(this.dir) > 0.996) return;
    this.age = 0; this.at.copy(this.c); this.dir.copy(d); const l = this.light; l.target.position.copy(this.at); l.position.copy(this.at).addScaledVector(d, -AWAY); l.updateMatrixWorld(); l.target.updateMatrixWorld(); l.shadow.needsUpdate = true;
    const r = this.renderer, prev = r.getRenderTarget(), auto = r.autoClear; r.autoClear = false; r.setRenderTarget(this.target); r.render(this.stage, camera); r.setRenderTarget(prev); r.autoClear = auto;
    if (l.shadow.needsUpdate || l.shadow.map !== this.map) { this.uniforms.uRoof.value = 0; return; } this.uniforms.uRoofMat.value.copy(l.shadow.matrix); this.uniforms.uRoof.value = 1;
  }
}
