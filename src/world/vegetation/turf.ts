import * as THREE from 'three';
import type { MeshBVH } from 'three-mesh-bvh';
import type { GameContext, QualitySettings } from '../../core/types.ts';
import { EM_PARS, G } from '../../render/globals.ts';
import { LAWN_ALBEDO, LAWN_GLSL, lawnBlades } from '../lawn.ts';
import { Hold, startPass } from './pool.ts';
import { GUARD, litUniforms, TRAIL } from './shaders.ts';
import { SWAY_GLSL, sway } from './sway.ts';

/**
 * Mown grass round the player: single blades, clover, weeds and their flowers.  None of them is stored anywhere: cell and number of a blade
 * give its place, length and colour by hashing, so the same blade always stands on the same spot.  A cell of level l covers 4^l small cells and
 * draws only the first blades of each, which makes distant grass a subset of near grass; blades grow and shrink with their rank, so nothing pops.
 *
 * What grows where, how high the ground is there and its colour come from a small map of the surroundings (GroundWindow) that is drawn from the
 * ground mesh itself, seen from above.  With the distance a blade takes on the colour of the ground, so that no border is visible.
 */
const S0 = 0.5, RANKS = 2048, BATCH = 64, TUFTS = 64, LEVELS = 5, LAYER = 30;
/** Blades per square metre next to the player at density 1, distance up to which that holds, mean height of the turf and half width of a blade. */
const FULL = 6500, NEAR = 2.4, HALF = 0.0019; export const HEIGHT = 0.054;
interface Reach { window: number; texels: number }
const REACH: Record<QualitySettings['tier'], Reach> = { low: { window: 28, texels: 448 }, medium: { window: 72, texels: 1152 }, high: { window: 96, texels: 1536 }, ultra: { window: 144, texels: 2048 } };

const CAPTURE_VERT = /* glsl */ `
uniform vec4 uWin; in vec4 aMat; in vec4 aMix; out vec4 vMat, vMix; out vec3 vW;
void main() { vMat = aMat; vMix = aMix; vW = position; gl_Position = vec4( ( position.xz - uWin.xy ) * uWin.z * 2.0 - 1.0, 0.0, 1.0 ); }`;
const FLAT_VERT = /* glsl */ `uniform vec4 uWin; out vec4 vMat, vMix; out vec3 vW; void main() { vMat = vec4( 0.0 ); vMix = vec4( 1.0, 0.0, 0.0, 0.0 ); vW = vec3( uWin.x, 0.0, uWin.y ) + vec3( position.x * 0.5 + 0.5, 0.0, position.y * 0.5 + 0.5 ) / uWin.z; gl_Position = vec4( position.xy, 0.0, 1.0 ); }`;
/** Heights alone, drawn first: the map then sees where the ground jumps between two texels. The second number says that there is ground at all. */
const HEIGHT_FRAG = 'uniform vec4 uWin; in vec3 vW; out vec4 o; void main() { o = vec4( vW.y - uWin.w, 1.0, 0.0, 1.0 ); }';
/**
 * a: height above the base, share of grass, metres to the edge, sky visibility
 * b: square root of the lawn colour / 2, share of dry blades      c: height of the turf / 2.5, clover, fallen leaves, weeds      d: slope of the soft bumps, coarse grass, sports turf
 * e: pine straw bed, shredded bark bed, woodland floor, paving
 */
const CAPTURE_FRAG = /* glsl */ `
#include <common>
uniform vec4 uWin; uniform sampler2D tNoise, tMacro; uniform highp sampler2D tHeight; in vec4 vMat, vMix; in vec3 vW;
layout( location = 0 ) out vec4 o0; layout( location = 1 ) out vec4 o1; layout( location = 2 ) out vec4 o2; layout( location = 3 ) out vec4 o3; layout( location = 4 ) out vec4 o4;
${EM_PARS} ${LAWN_GLSL}
vec4 grNoise( vec2 p, float metres ) { return textureLod( tNoise, p / metres, 0.0 ); }
float beside( int x, int y, float h ) { vec2 q = texelFetch( tHeight, clamp( ivec2( gl_FragCoord.xy ) + ivec2( x, y ), ivec2( 0 ), textureSize( tHeight, 0 ) - 1 ), 0 ).rg; return q.g > 0.5 ? q.r : h; }
void main() {
	float h0 = vW.y - uWin.w, hl = beside( - 1, 0, h0 ), hr = beside( 1, 0, h0 ), hd = beside( 0, - 1, h0 ), hu = beside( 0, 1, h0 ), bend = max( abs( hl + hr - 2.0 * h0 ), abs( hd + hu - 2.0 * h0 ) ), jump = max( max( abs( hl - h0 ), abs( hr - h0 ) ), max( abs( hd - h0 ), abs( hu - h0 ) ) ), level = 1.0 - max( smoothstep( 0.07, 0.15, bend ), smoothstep( 0.14, 0.22, jump ) ); vec2 hill = vec2( hr - hl, hu - hd ) * 0.5 * float( textureSize( tHeight, 0 ).x ) * uWin.z;
	vec2 xz = vW.xz; vec4 slow = grNoise( xz, 61.0 ), fine = grNoise( xz, 7.3 ), clouds = vec4( slow.rg, fine.rg ), more = lawnMore( xz ), k = lawnKinds( xz, clouds, more ); float edge = vMix.x * 2.55, cool = lawnCool( xz ), sport = vMat.z / 255.0; int code = int( vMat.x + 0.5 ) % 32; bool lawn = code == 0, paved = code > 0 && code != 6 && code < 11 || code > 13;
	float forest = lawn ? smoothstep( 0.42, 0.66, vMix.y + ( clouds.y - 0.5 ) * 0.35 ) : 0.0, bare = lawnBare( xz, vMix.z, edge, clouds ), grass = lawn && vMat.x < 31.5 ? ( 1.0 - forest ) * ( 1.0 - bare ) : 0.0; k *= 1.0 - sport;
	grass *= mix( 1.0, 0.55 + 0.45 * smoothstep( 0.30, 0.62, fine.g * 0.6 + more.g * 0.4 ), ( 1.0 - cool ) * max( smoothstep( 0.10, 0.40, vMix.y ), k.z ) ); // thin under trees and on dry spots
	// snow as the ground has it (grWinter in terrain/shader.ts): where it covers the tips of the turf, no blade stands
	float flakes = uEmWeather.z * 1.18 * smoothstep( 0.35, 0.90, inversesqrt( 1.0 + dot( hill, hill ) ) ); if ( flakes > 0.01 ) { flakes *= emOpen( emVisCoeffs( vW + vec3( 0.0, 0.6, 0.0 ) ) ); grass *= 1.0 - 0.996 * smoothstep( 0.02, 0.34, flakes * mix( 1.9, 0.60, vMix.z * 0.6 ) - 0.28 - ( fine.r * 0.36 + fine.g * 0.26 + textureLod( tNoise, xz / 1.9, 1.94 ).g * 0.18 + slow.g * 0.20 - 0.5 ) * 1.6 ); }
	grass *= level; k *= level;
	vec3 tone = lawnTone( xz, clouds ) * textureLod( tMacro, ( xz + vec2( 620.0, 960.0 ) ) / 1440.0, 0.0 ).rgb * 2.0; vec4 vis = emVisCoeffs( vW + vec3( 0.0, 0.3, 0.0 ) );
	float high = mix( 0.72, 1.30, smoothstep( 0.25, 0.75, more.g * 0.55 + fine.r * 0.45 ) ) * mix( 1.0, 1.06, cool ) * ( 1.0 + 0.22 * k.x - 0.20 * k.z ) * mix( 1.0, 0.48, sport );
	o0 = vec4( vW.y - uWin.w, grass, edge, clamp( vis.x + vis.z, 0.0, 1.0 ) ); o1 = vec4( sqrt( clamp( tone * 0.25, 0.0, 1.0 ) ), clamp( 0.05 + 0.16 * k.z + ( uEmSeason.w * 0.75 + uEmSeason.z * 0.30 ) * ( 0.5 + clouds.w ) * ( 1.0 - 0.6 * cool ), 0.0, 1.0 ) );
	o2 = vec4( high / 2.5, k.y, min( lawnDrop( xz, vMix.y, clouds, forest ).a * lawnGather( edge, ( int( vMat.w + 0.5 ) & 2 ) != 0, code == 4 || code == 5 || code == 14, paved ), 0.9 ) * level, k.w ); o4 = vec4( vec3( code == 6 && vMat.z < 127.5, code == 6 && vMat.z > 127.5, forest ) * level, paved ); o3 = vec4( 0.5 + ( slow.ba - 0.5 ) * 0.42 + ( fine.ba - 0.5 ) * 0.58, k.x, sport );
}`;
/** Trunks, posts and walls: the mower does not reach the last centimetres, and leaves come to rest there. Drawn over the map with MAX, so everything else must stay below what is there. */
const STAND_VERT = /* glsl */ `
uniform vec4 uWin; in vec2 aAt; in vec4 aSeg; in float aR; out vec2 vP; flat out vec4 vSeg; flat out float vR;
void main() { vec2 d = aSeg.zw - aSeg.xy; float l = length( d ), e = aR + 0.55; d = l > 1e-3 ? d / l : vec2( 1.0, 0.0 ); vP = mix( aSeg.xy, aSeg.zw, aAt.x * 0.5 + 0.5 ) + d * aAt.x * e + vec2( - d.y, d.x ) * aAt.y * e; vSeg = aSeg; vR = aR; gl_Position = vec4( ( vP - uWin.xy ) * uWin.z * 2.0 - 1.0, 0.0, 1.0 ); }`;
const STAND_FRAG = /* glsl */ `
#include <common>
uniform sampler2D tNoise; ${EM_PARS} ${LAWN_GLSL}
vec4 grNoise( vec2 p, float metres ) { return textureLod( tNoise, p / metres, 0.0 ); }
in vec2 vP; flat in vec4 vSeg; flat in float vR; layout( location = 0 ) out vec4 o0; layout( location = 1 ) out vec4 o1; layout( location = 2 ) out vec4 o2; layout( location = 3 ) out vec4 o3; layout( location = 4 ) out vec4 o4;
void main() { o4 = vec4( 0.0 ); vec2 d = vSeg.zw - vSeg.xy, q = vP - vSeg.xy; float t = clamp( dot( q, d ) / max( dot( d, d ), 1e-6 ), 0.0, 1.0 ), r = length( q - d * t ) - vR; o0 = vec4( - 1e4, 0.0, 0.0, 0.0 ); o1 = vec4( 0.0 ); vec4 clouds = vec4( grNoise( vP, 61.0 ).rg, grNoise( vP, 7.3 ).rg ); o2 = vec4( ( 1.0 - smoothstep( 0.05, 0.20, r ) ) * 0.74, 0.0, min( lawnDrop( vP, 0.4, clouds, 0.0 ).a * 3.2 * exp( - max( r, 0.0 ) / 0.15 ) * ( 1.0 - smoothstep( 0.40, 0.55, r ) ), 0.85 ), 0.0 ); o3 = vec4( 0.0 ); }`;

/** What stands on the ground, as the collision has it. */
interface Standing { post?: number[]; solid?: MeshBVH | null; groundHeight(x: number, z: number): number }

/** Map of the ground round the player for the blades: one texel is about 6 cm. */
export class GroundWindow {
  readonly uWin = { value: new THREE.Vector4(0, 0, 1, 0) }; readonly maps = [0, 1, 2, 3, 4].map(() => ({ value: null as THREE.Texture | null })); size = 60;
  private rt: THREE.WebGLRenderTarget | null = null; private cam = new THREE.OrthographicCamera(); private ground: THREE.BatchedMesh | null = null; private mat: THREE.ShaderMaterial; private stage = new THREE.Scene(); private flat: THREE.Mesh; private stands: THREE.Mesh; private segs = new THREE.InstancedBufferAttribute(new Float32Array(4 * 3000), 4); private radii = new THREE.InstancedBufferAttribute(new Float32Array(3000), 1);
  private clear = new THREE.Color(); private at = new THREE.Vector2(1e9, 0); private tiles = -1; private age = 0; private grey: THREE.DataTexture; private season = new THREE.Vector4(-1); private noise: THREE.Texture | null = null; private solid: unknown = null;
  private pre: THREE.WebGLRenderTarget | null = null; private heights: THREE.ShaderMaterial; private snow = 0;
  constructor(private ctx: GameContext) {
    this.grey = new THREE.DataTexture(new Uint8Array([112, 128, 128, 128]), 1, 1); this.grey.needsUpdate = true; const uniforms = { ...G, ...lawnBlades, uWin: this.uWin, tNoise: { value: this.grey as THREE.Texture }, tMacro: { value: this.grey as THREE.Texture }, tHeight: { value: null as THREE.Texture | null } };
    const o = { glslVersion: THREE.GLSL3, uniforms, depthTest: false, depthWrite: false, blending: THREE.NoBlending, side: THREE.DoubleSide } as const; this.mat = new THREE.ShaderMaterial({ name: 'turf-map', vertexShader: CAPTURE_VERT, fragmentShader: CAPTURE_FRAG, ...o }); this.heights = new THREE.ShaderMaterial({ name: 'turf-map-height', vertexShader: CAPTURE_VERT, fragmentShader: HEIGHT_FRAG, ...o });
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); this.flat = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: 'turf-map-flat', vertexShader: FLAT_VERT, fragmentShader: CAPTURE_FRAG, ...o }));
    const s = new THREE.InstancedBufferGeometry(); s.setAttribute('aAt', new THREE.BufferAttribute(new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), 2)); s.setAttribute('aSeg', this.segs); s.setAttribute('aR', this.radii); s.setIndex([0, 1, 2, 2, 1, 3]);
    this.stands = new THREE.Mesh(s, new THREE.ShaderMaterial({ name: 'turf-map-stands', glslVersion: THREE.GLSL3, vertexShader: STAND_VERT, fragmentShader: STAND_FRAG, uniforms, depthTest: false, depthWrite: false, side: THREE.DoubleSide, transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor }));
    for (const m of [this.flat, this.stands]) { m.frustumCulled = false; m.layers.set(LAYER); } this.cam.layers.set(LAYER); this.stage.matrixWorldAutoUpdate = false;
  }
  resize(r: Reach): void {
    this.rt?.dispose(); this.pre?.dispose(); this.size = r.window; this.pre = new THREE.WebGLRenderTarget(r.texels, r.texels, { type: THREE.HalfFloatType, format: THREE.RGFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false, depthBuffer: false, colorSpace: THREE.NoColorSpace }); this.mat.uniforms.tHeight.value = this.pre.texture; const t = (this.rt = new THREE.WebGLRenderTarget(r.texels, r.texels, { count: 5, type: THREE.UnsignedByteType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false, depthBuffer: false, colorSpace: THREE.NoColorSpace }));
    t.textures[0].type = THREE.HalfFloatType; t.textures.forEach((x, i) => { this.maps[i].value = x; }); this.refresh();
  }
  /** Start the programs, see GameSystem.compile. The ground mesh gets its own one, because it is a batch. */
  compile(): void {
    if (!this.rt) return; const { ctx, stage } = this, m = (this.ground ??= (ctx.scene.getObjectByName('ground-near') as THREE.BatchedMesh | undefined) ?? null), was = m?.material, go = (o: THREE.Object3D, to = this.rt): void => { stage.children.length = 0; stage.children.push(o); startPass(ctx.renderer, to, stage, this.cam); stage.children.length = 0; };
    if (m) { m.material = this.heights; go(m, this.pre); m.material = this.mat; go(m); m.material = was!; } else go(this.flat); go(this.stands);
  }
  /** Draw the map again when the player has left its middle, the ground tiles have changed or the season has. */
  update(x: number, z: number, radius: number): void {
    const { ctx } = this, w = ctx.world as unknown as Standing; this.ground ??= (ctx.scene.getObjectByName('ground-near') as THREE.BatchedMesh | undefined) ?? null; const m = this.ground, t = m?.userData.textures as { noise?: THREE.Texture; macro?: THREE.Texture } | undefined, s = G.uEmSeason.value, o = this.season;
    if (m && this.age++ % 12 === 0) { let sig = 0; for (let i = 0, n = m.instanceCount; i < n; i++) if (m.getVisibleAt(i)) sig = (sig * 31 + i + 1) % 1000003; if (sig !== this.tiles) { this.tiles = sig; this.refresh(); } }
    if ((t?.noise ?? null) !== this.noise || (w.solid ?? null) !== this.solid) { this.noise = t?.noise ?? null; this.solid = w.solid ?? null; this.refresh(); }
    if (Math.max(Math.abs(x - this.at.x), Math.abs(z - this.at.y)) < this.size / 2 - radius && Math.abs(s.x - o.x) + Math.abs(s.z - o.z) + Math.abs(s.w - o.w) < 0.03 && Math.abs(G.uEmWeather.value.z - this.snow) < 0.04) return;
    o.copy(s); this.snow = G.uEmWeather.value.z; const cx = Math.round(x / 4) * 4, cz = Math.round(z / 4) * 4, h = this.size / 2, y = m ? w.groundHeight(cx, cz) : 0; this.at.set(cx, cz); this.uWin.value.set(cx - h, cz - h, 1 / this.size, y); this.mat.uniforms.tNoise.value = t?.noise ?? this.grey; this.mat.uniforms.tMacro.value = t?.macro ?? this.grey;
    const r = ctx.renderer, target = r.getRenderTarget(), auto = r.autoClear, alpha = r.getClearAlpha(), c = this.cam; r.getClearColor(this.clear); r.setClearColor(0, 0); c.left = -h; c.right = h; c.top = h; c.bottom = -h; c.near = 1; c.far = 800; c.position.set(cx, y + 400, cz); c.up.set(0, 0, -1); c.lookAt(cx, y, cz); c.updateProjectionMatrix(); c.updateMatrixWorld();
    // a private scene that borrows the ground mesh: no lights, no shadow maps, nothing else to walk through
    const show = (mesh: THREE.Mesh, over: THREE.Material | null): void => { this.stage.children.length = 0; this.stage.children.push(mesh); this.stage.overrideMaterial = over; r.render(this.stage, c); this.stage.children.length = 0; r.autoClear = false; };
    const to = (rt: THREE.WebGLRenderTarget | null): void => { r.setRenderTarget(rt); r.autoClear = true; };
    if (m) { m.layers.enable(LAYER); to(this.pre); show(m, this.heights); to(this.rt); show(m, this.mat); m.layers.disable(LAYER); } else { to(this.pre); r.clear(); to(this.rt); show(this.flat, null); } const n = this.collect(w, cx, cz, h); if (n) { (this.stands.geometry as THREE.InstancedBufferGeometry).instanceCount = n; show(this.stands, null); }
    r.setRenderTarget(target); r.setClearColor(this.clear, alpha); r.autoClear = auto;
  }
  /** Posts and the feet of walls within the map. */
  private collect(w: Standing, cx: number, cz: number, h: number): number {
    const S = this.segs.array as Float32Array, R = this.radii.array as Float32Array, max = R.length; let n = 0; const put = (ax: number, az: number, bx: number, bz: number, r: number): void => { if (n < max) { S.set([ax, az, bx, bz], n * 4); R[n++] = r; } }, p = w.post ?? [];
    for (let i = 0; i < p.length; i += 5) if (Math.abs(p[i] - cx) < h && Math.abs(p[i + 1] - cz) < h && p[i + 3] < w.groundHeight(p[i], p[i + 1]) + 0.3) put(p[i], p[i + 1], p[i], p[i + 1], p[i + 2] * (p[i + 2] > 0.12 ? 1.22 : 1)); // the feet of trunks are wider than what stops a walker
    const box = new THREE.Box3(new THREE.Vector3(cx - h, -1e3, cz - h), new THREE.Vector3(cx + h, 1e3, cz + h)); (w.solid ?? null)?.shapecast({
      intersectsBounds: (b: THREE.Box3) => b.intersectsBox(box),
      intersectsTriangle: (t: { a: THREE.Vector3; b: THREE.Vector3; c: THREE.Vector3 }) => { // where the triangle cuts the height of 12 cm above the ground
        const v = [t.a, t.b, t.c], y = w.groundHeight((t.a.x + t.b.x + t.c.x) / 3, (t.a.z + t.b.z + t.c.z) / 3) + 0.12, q: number[] = []; for (let i = 0; i < 3; i++) { const a = v[i], b = v[(i + 1) % 3]; if (a.y > y !== b.y > y) { const f = (y - a.y) / (b.y - a.y); q.push(a.x + (b.x - a.x) * f, a.z + (b.z - a.z) * f); } } if (q.length === 4) put(q[0], q[1], q[2], q[3], 0.01); return n >= max;
      },
    } as never); this.segs.needsUpdate = this.radii.needsUpdate = true; return n;
  }
  /** Something has changed: draw the map again with the next frame. */
  refresh(): void { this.at.x = 1e9; }
  dispose(): void { this.rt?.dispose(); this.pre?.dispose(); }
}

/** Sunlight at a small thing on the ground (turfSun), for vertex shaders with lights: true. */
export const GROUND_SUN = /* glsl */ `
#ifdef USE_SHADOWMAP
	#if NUM_DIR_LIGHT_SHADOWS > 0
		uniform mat4 directionalShadowMatrix[ NUM_DIR_LIGHT_SHADOWS ]; uniform highp sampler2DShadow directionalShadowMap[ NUM_DIR_LIGHT_SHADOWS ];
	#endif
#endif
/** Sunlight at a blade from the shadow cascades. ANGLE knows this look-up in a vertex shader only as texture(), not as textureLod(). */
float turfSun( vec3 wp ) {
	float s = 1.0;
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 1
		vec3 c = ( directionalShadowMatrix[ 0 ] * vec4( wp, 1.0 ) ).xyz; vec2 e = abs( c.xy - 0.5 );
		if ( max( e.x, e.y ) < 0.47 ) s = texture( directionalShadowMap[ 0 ], vec3( c.xy, min( c.z, 1.0 ) - 0.0004 ) );
		else {
			c = ( directionalShadowMatrix[ 1 ] * vec4( wp, 1.0 ) ).xyz; e = abs( c.xy - 0.5 );
			if ( max( e.x, e.y ) < 0.47 ) s = texture( directionalShadowMap[ 1 ], vec3( c.xy, min( c.z, 1.0 ) - 0.0004 ) );
			#if NUM_DIR_LIGHT_SHADOWS > 2
				else { c = ( directionalShadowMatrix[ 2 ] * vec4( wp, 1.0 ) ).xyz; e = abs( c.xy - 0.5 ); if ( max( e.x, e.y ) < 0.47 ) s = texture( directionalShadowMap[ 2 ], vec3( c.xy, min( c.z, 1.0 ) - 0.0004 ) ); }
			#endif
		}
	#endif
	return s;
}
`;
export const HASH = /* glsl */ `${GUARD}
uvec3 pcg( uvec3 v ) { v = v * 1664525u + 1013904223u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v ^= v >> 16u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; return v; }
#define LOW( h ) ( vec3( h & 65535u ) / 65535.0 )
#define HIGH( h ) ( vec3( h >> 16u ) / 65535.0 )
`;

const BLADE_VERT = (rows: number): string => /* glsl */ `
#define EM_CORE
#define ROWS ${rows}
#define VERTS ${rows > 3 ? rows * 2 : rows * 2 - 1}
#include <common>
uniform highp sampler2D tMapA; uniform sampler2D tMapB, tMapC, tMapD; uniform vec4 uWin, uEye, uTurf; uniform vec3 uFoot; uniform vec2 uGain; uniform float uMotion, uStep; in ivec4 aCell; out vec4 vCol;
${EM_PARS} ${LAWN_GLSL} ${SWAY_GLSL} ${TRAIL}
vec4 grNoise( vec2 p, float metres ) { return vec4( 0.5 ); }
${GROUND_SUN} ${HASH}
void main() {
	// ---- which blade: number i of a small cell, number nth of a tuft
	int j = aCell.w * ${BATCH} + gl_VertexID / VERTS, corner = gl_VertexID % VERTS, l = aCell.z, c = j & ( ( 1 << ( 2 * l ) ) - 1 ), i = j >> ( 2 * l ), tuft = i % ${TUFTS}, nth = i / ${TUFTS}; ivec2 cell = aCell.xy * ( 1 << l ) + ivec2( c & ( ( 1 << l ) - 1 ), c >> l );
	uvec3 h1 = pcg( uvec3( cell.x + 65536, cell.y + 65536, i ) ), h2 = pcg( h1 + 77u ), h3 = pcg( uvec3( cell.x + 65536, cell.y + 65536, 5000 + tuft ) ); vec3 r = LOW( h1 ), q = HIGH( h1 ), k = LOW( h2 ), u = LOW( h3 ), w = HIGH( h3 );
	float phi = r.x * 6.2831853, cell1 = 1.0 / ${S0.toFixed(1)}; vec2 way = vec2( cos( phi ), sin( phi ) ), home = ( vec2( cell ) + u.xy ) * ${S0}, at = home + way * ( 0.014 + 0.032 * u.z ) * sqrt( r.y );
	vec4 mc = textureLod( tMapC, ( home - uWin.xy ) * uWin.z, 0.0 ); bool rosette = w.z < mc.w * 0.34 && nth < 7, loose = ! rosette && q.y < 0.36; if ( loose ) at = ( vec2( cell ) + r.yz ) * ${S0}; if ( rosette ) at = home + way * 0.008;
	vec2 m = ( at - uWin.xy ) * uWin.z; vec4 ma = textureLod( tMapA, m, 0.0 ); vec3 p = vec3( at.x, uWin.w + ma.x, at.y );
	// ---- how much of it: fewer with the distance, at bare spots and along the edge of a walk
	float d = distance( p, uEye.xyz ), rank = ( float( i ) + q.z ) / ${RANKS}.0, lim = uTurf.y * min( 1.0, pow( uTurf.z / d, 1.4 ) ) * ma.y * ( 1.0 - 0.75 * mc.z * mc.z );
	float s = clamp( ( lim - rank ) / ( 0.30 * lim + 1e-6 ), 0.0, 1.0 ) * ( 1.0 - smoothstep( uTurf.x * ( 0.50 + 0.30 * r.z ), uTurf.x * ( 0.70 + 0.30 * r.z ), d ) ) * smoothstep( 0.012, 0.045, ma.z + ( q.x - 0.5 ) * 0.05 ); vCol = vec4( 0.0 );
	if ( s <= 0.03 ) { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); return; }
	mc = textureLod( tMapC, m, 0.0 ); vec4 mb = textureLod( tMapB, m, 0.0 ), md = textureLod( tMapD, m, 0.0 ); vec2 bump = ( md.xy - 0.5 ) * 0.38;
	float bloom = clamp( uEmSeason.x * 1.3 + uEmSeason.y * 0.7, 0.0, 1.0 ), snow = uEmWeather.z, border = 1.0 - smoothstep( 0.03, 0.16, ma.z ), stand = uTurf.w * mc.x * 2.5, edge = max( 0.0, mc.x * 2.5 - 1.5 );
	bool clover = ! rosette && k.x < mc.y * 0.92, head = clover && i % 23 == 5 && k.y < bloom, gold = rosette && nth == 6 && u.z < 0.42 * bloom, coarse = ! clover && ! rosette && w.x < 0.05 + 0.22 * md.z;
	float H = stand * ( 0.60 + 0.62 * r.z ) * ( 0.78 + 0.46 * u.z ) * ( 1.0 + border * ( 0.15 + 0.8 * q.x * q.x ) ) * ( coarse ? 1.35 : 1.0 ) * ( rosette ? 1.35 : 1.0 ); H = min( H, stand * 1.9 ) * ( 0.35 + 0.65 * s ) * ( 1.0 - 0.30 * snow );
	// ---- posture: tufts open outward, neighbours lean the same way, the mower leaves every second band lying the other way
	float sport = md.w, band = sin( dot( p.xz, vec2( - 0.581, - 0.814 ) ) * 2.1 ); band /= sqrt( 0.10 + band * band ); vec2 lie = ( loose ? way : way * 0.75 + ( w.xy - 0.5 ) * 1.3 ) + ( md.xy - 0.5 ) * 3.2 + vec2( 0.814, - 0.581 ) * band * 0.22; lie /= max( length( lie ), 1e-3 );
	float lean = ( 0.24 + 1.15 * q.x * q.x + 0.20 * border ) * mix( 1.0, 0.6, sport ); if ( rosette ) { lean = 1.9; lie = vec2( cos( float( nth ) * 1.05 + phi * 0.12 ), sin( float( nth ) * 1.05 + phi * 0.12 ) ); }
	vec2 push = lie * lean, off = p.xz - uFoot.xz; float close = length( off ); push += off / max( close, 0.02 ) * 1.6 * ( 1.0 - smoothstep( 0.10, 0.34, close ) ) * step( abs( p.y - uFoot.y ), 0.4 );
	vec3 V = ( uEye.xyz - p ) / d, side = normalize( vec3( V.z, 0.0, - V.x ) + 1e-4 );
	// ---- the point of the blade that this vertex is
	#if ROWS == 4
		float v = float( corner >> 1 ) / 3.0, e = float( corner & 1 ) * 2.0 - 1.0, wide = corner < 2 ? 0.80 : corner < 4 ? 1.0 : corner < 6 ? 0.88 : 0.30, disc = corner < 2 || corner > 5 ? 0.45 : 1.0, along = v * 2.0 - 1.0;
	#elif ROWS == 3
		float v = corner == 4 ? 1.0 : float( corner >> 1 ) * 0.55, e = corner == 4 ? 0.0 : float( corner & 1 ) * 2.0 - 1.0, wide = corner < 2 ? 0.9 : 0.95, disc = corner < 2 ? 0.62 : 1.0, along = corner == 4 ? 1.0 : corner < 2 ? - 0.85 : 0.2;
	#else
		float v = corner == 2 ? 1.0 : 0.0, e = corner == 2 ? 0.0 : float( corner ) * 2.0 - 1.0, wide = 1.15, disc = 1.0, along = corner == 2 ? 1.1 : - 0.7;
	#endif
	float bend = min( length( push ), 1.9 ), flop = 1.0 / ( 1.0 + 0.28 * bend * bend ), thin = uEye.w * d; // a pixel here
	float hw = ${HALF} * mix( 0.72, 1.35, r.y ) * ( coarse ? 1.7 : 1.0 ) * mix( 1.0, 0.7, sport ); if ( rosette ) { hw = 0.0085; wide = v < 0.1 ? 0.3 : v < 0.9 ? 1.0 : 0.25; } hw = max( hw, thin * ${rows > 2 ? '0.46' : '0.60'} ) * mix( 0.55, 1.0, s );
	vec3 T = normalize( vec3( push.x * 2.0 * v, 1.0 - 0.45 * bend * v, push.y * 2.0 * v ) + vec3( 0.0, 0.02, 0.0 ) ), across = normalize( vec3( - lie.y + ( w.z - 0.5 ) * 0.9, 0.0, lie.x + ( u.z - 0.5 ) * 0.9 ) ); if ( dot( across, side ) < 0.0 ) side = - side;
	vec3 S = normalize( mix( across, side, rosette ? 0.0 : 0.22 + 0.68 * smoothstep( 1.5, 6.0, d ) ) ), P = p + ( vec3( push.x, 0.0, push.y ) * v * v * 0.72 + vec3( 0.0, v * ( 1.0 - 0.22 * bend * v ), 0.0 ) ) * H * flop + S * ( e * hw * wide ), n = normalize( cross( S, T ) ); float y = P.y - p.y;
	if ( head || gold || clover ) { // a leaf lying on its stalk, or a flower that faces the eye
		float size = head ? 0.0088 : gold ? 0.0165 : 0.0085 * ( 0.75 + 0.6 * r.y ); size = max( size, thin * 0.62 ) * s; vec3 up = vec3( 0.0, 1.0, 0.0 ), C = p + vec3( push.x * 0.4, 0.0, push.y * 0.4 ) * H + up * ( head ? stand * 1.05 + 0.02 * r.z : gold ? stand * 0.8 + 0.05 * r.z : stand * ( 0.45 + 0.5 * r.z ) );
		vec3 lay = normalize( up + vec3( k.y - 0.5, 0.0, k.z - 0.5 ) * ( clover && ! head ? 0.9 : 0.4 ) + ( head ? V * 2.5 : gold ? V * 0.7 : vec3( 0.0 ) ) ), a1 = normalize( cross( lay, vec3( way.x, 0.0, way.y ) ) ), b1 = cross( lay, a1 ); float frill = head || gold ? 0.82 + 0.36 * fract( sin( float( corner ) * 7.1 + phi * 5.0 ) * 43.7 ) : 1.0; P = C + ( a1 * along + b1 * e * disc ) * size * frill; n = lay; T = a1; v = 0.85; y = C.y - p.y;
	}
	if ( dot( n, V ) < 0.0 ) n = - n; float amp = 0.013 * min( H / ${HEIGHT}, 2.0 ) * v * v; P += emSway( p, uEmTime ) * amp; gl_Position = projectionMatrix * ( viewMatrix * vec4( P, 1.0 ) );

	// ---- colour: every blade a little different, pale at the foot, some with a dry tip, some dead
	vec3 lawn = ${LAWN_ALBEDO} * mb.rgb * mb.rgb * 4.0, tint = mix( vec3( 1.20, 1.10, 0.86 ), vec3( 0.76, 0.90, 1.06 ), q.y * 0.45 + u.y * 0.55 ) * ( 0.66 + 0.68 * k.z ) * ( 0.70 + 0.60 * w.y ), alb = lawn * tint; float dead = step( fract( q.z * 7.0 + w.x ), mb.a + 0.02 );
	if ( coarse ) alb *= vec3( 1.16, 1.12, 0.88 ); if ( rosette ) alb = lawn * vec3( 0.92, 1.08, 0.90 ) * ( 0.8 + 0.4 * r.y ); if ( clover ) { alb = lawn * vec3( 0.88, 0.97, 0.74 ) * ( 0.62 + 0.56 * k.z ); dead = 0.0; }
	alb = mix( alb, vec3( 0.300, 0.232, 0.120 ) * ( 0.5 + 0.8 * r.y ), dead * 0.88 ); alb = mix( alb, vec3( 0.230, 0.190, 0.095 ), step( k.y, 0.22 ) * smoothstep( 0.76, 1.0, v ) * 0.45 * ( 1.0 - float( clover ) ) ); alb = mix( vec3( 0.088, 0.096, 0.036 ), alb, smoothstep( - 0.25, 0.40, v ) );
	if ( head ) alb = mix( vec3( 0.26, 0.21, 0.13 ), vec3( 0.72, 0.70, 0.62 ), smoothstep( - 0.9, 0.9, dot( P - ( p + vec3( 0.0, y, 0.0 ) ), vec3( 0.0, 1.0, 0.0 ) ) / 0.0088 + k.z * 0.6 - 0.1 ) ); if ( gold ) alb = vec3( 0.70, 0.42, 0.016 ) * ( 0.75 + 0.35 * fract( float( corner ) * 0.37 + phi ) ); bool flower = head || gold; if ( ! flower ) alb /= mix( vec3( 0.99, 1.0, 0.96 ), vec3( 0.270, 0.209, 0.108 ) / lawn, ( mb.a + 0.02 ) * 0.80 );

	// ---- light: near by from the blade itself, far away from the ground it stands on
	vec3 L = uEmSunDir, up3 = normalize( vec3( - bump.x, 1.0, - bump.y ) ); float deep = max( 1.0 - y / ( stand * 1.12 ), 0.0 ), sun = turfSun( P + L * 0.03 + vec3( q.x - 0.5, 0.0, q.y - 0.5 ) * 0.05 ) * emCloudShadow( p ), far1 = flower ? 0.0 : smoothstep( 2.5, 12.0, d );
	float wet = uEmWeather.x * smoothstep( 0.3, 0.8, ma.w ), fresh = 1.0 - 0.16 * wet, white = snow * 0.07 * ( clover ? 0.6 : v ); vec3 own = alb / max( lawn, 1e-3 ); alb = mix( alb * fresh, vec3( 0.80, 0.83, 0.88 ), white );
	float nl = dot( n, L ), through = exp( - deep * 1.35 / ( 0.32 + L.y ) ), open = ma.w * mix( 1.0, 0.24, deep ), lit = max( nl, 0.0 ) * 0.86 + 0.10, thro = max( - nl, 0.0 ) * 0.92 + 0.05; vec3 E = uEmSunColor * sun, sky = emAmbientIrradiance( p, up3, vec4( 0.5 * ma.w, 0.0, 0.5 * ma.w, 0.0 ) ) + emLampIrradiance( p );
	vec3 near = alb * RECIPROCAL_PI * ( E * through * ( lit + thro * vec3( 1.22, 1.20, 0.50 ) * ( 1.0 - 0.8 * snow ) ) + sky * open * 1.05 ) * ( flower ? 0.62 : uGain.x );
	vec3 Hh = HALFWAY( L, V ); float shine = pow( max( dot( n, Hh ), 0.0 ), mix( 22.0, 60.0, wet ) ) * ( 0.05 + 0.95 * pow( GRAZING( dot( V, Hh ) ), 5.0 ) ) * mix( 1.0, 3.2, wet ) * smoothstep( 0.25, 0.8, v ); near += E * through * shine * 0.9 + sky * RECIPROCAL_PI * open * ( 0.018 + 0.10 * pow( GRAZING( dot( n, V ) ), 5.0 ) ) * ( 1.0 + 1.5 * wet ) * v;
	float gain = 1.0 + uLawnBlades.y * ( 1.0 - lawnCover( d ) ), streak = 0.58 + ${rows > 2 ? '0.80' : '1.26'} * v; vec3 all = mix( lawn * fresh, vec3( 0.80, 0.83, 0.88 ), white ) * mix( vec3( 1.0 ), own, 0.85 * ( 1.0 - white ) );
	vec3 far = ( all * lawnView( - V ) * RECIPROCAL_PI * ( E * max( dot( up3, L ), 0.0 ) + sky * ma.w ) * gain + ( sky * ma.w * 0.040 + E * max( L.y, 0.0 ) * 0.012 ) * RECIPROCAL_PI ) * mix( 1.0, streak, 0.9 ) * uGain.y;
	vCol = vec4( SANE( emAtmosphere( mix( near, far, far1 ), P ) ), trail( amp, p ) );
}`;
const BLADE_FRAG = 'in vec4 vCol; void main() { gl_FragColor = vCol; }';

/** One of the three meshes: blades of four rows of points right in front of the eye, of three rows near by, single triangles farther away. */
class BladeMesh {
  readonly mesh: THREE.Mesh; readonly geometry = new THREE.InstancedBufferGeometry(); readonly data: Int16Array; private attr: THREE.InstancedBufferAttribute; readonly tris: number; n = 0;
  constructor(rows: number, readonly capacity: number, uniforms: Record<string, THREE.IUniform>) {
    const one: number[] = []; for (let r = 0; r < rows - 1; r++) { const o = r * 2; one.push(o, o + 1, o + 2); if (rows > 3 || r < rows - 2) one.push(o + 2, o + 1, o + 3); } const v = rows > 3 ? rows * 2 : rows * 2 - 1, k = one.length, ix = new Uint16Array(BATCH * k); for (let i = 0; i < BATCH; i++) ix.set(one.map((q) => q + i * v), i * k); this.tris = k / 3;
    this.data = new Int16Array(capacity * 4); this.attr = new THREE.InstancedBufferAttribute(this.data, 4); this.attr.gpuType = THREE.IntType; this.attr.setUsage(THREE.DynamicDrawUsage); this.geometry.setIndex(new THREE.BufferAttribute(ix, 1)); this.geometry.setAttribute('aCell', this.attr); this.geometry.instanceCount = 0; this.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
    const m = new THREE.ShaderMaterial({ name: `turf-${rows}`, vertexShader: BLADE_VERT(rows), fragmentShader: BLADE_FRAG, uniforms, lights: true, side: THREE.DoubleSide }); this.mesh = new THREE.Mesh(this.geometry, m); this.mesh.name = m.name; this.mesh.frustumCulled = false; this.mesh.receiveShadow = true; this.mesh.castShadow = false; this.mesh.renderOrder = -4 - rows * 0.1; this.mesh.matrixAutoUpdate = false; this.mesh.raycast = () => {};
  }
  put(x: number, z: number, l: number, b: number): void { if (this.n >= this.capacity) return; const o = this.n++ * 4, d = this.data; d[o] = x; d[o + 1] = z; d[o + 2] = l; d[o + 3] = b; }
  flush(): void { this.geometry.instanceCount = this.n; this.mesh.visible = this.n > 0; if (!this.n) return; this.attr.clearUpdateRanges(); this.attr.addUpdateRange(0, this.n * 4); this.attr.needsUpdate = true; }
}

const GRASSY = new Set([0, 13, 14, 15, 20]);
/** Which small cells may hold grass, and the same for bigger and bigger cells: lets the walk over the cells skip streets, roofs and woods. */
function pyramid(s: { data: Uint8Array; cols: number; rows: number }): Uint8Array[] {
  const n = s.cols, a = new Uint8Array((n * n) / 4), out: Uint8Array[] = [new Uint8Array(0), a]; for (let r = 0; r < n; r++) for (let c = 0, o = r * n; c < n; c++) if (GRASSY.has(s.data[o + c])) a[(r >> 1) * (n >> 1) + (c >> 1)] = 1;
  for (let l = 2, w = n >> 1; l < LEVELS; l++, w >>= 1) { const p = out[l - 1], q = new Uint8Array((w >> 1) * (w >> 1)); for (let r = 0; r < w; r++) for (let c = 0; c < w; c++) if (p[r * w + c]) q[(r >> 1) * (w >> 1) + (c >> 1)] = 1; out.push(q); } return out;
}

export class Turf {
  readonly map: GroundWindow; private meshes: BladeMesh[]; private u: Record<string, THREE.IUniform>; private uEye = { value: new THREE.Vector4() }; private uTurf = { value: new THREE.Vector4() }; private uFoot = { value: new THREE.Vector3() }; readonly uGain = { value: new THREE.Vector2(2.6, 1) };
  private held = new Hold(0.18, 0.028); private lawn: Uint8Array[] | null = null; private frame = 0; private R = 0; private full = 0; private e = new THREE.Vector3(); /** height of the ground below the camera */ floor = 0; readonly stats = { blades: 0, tris: 0, cells: 0 }; enabled = true;
  constructor(private ctx: GameContext) {
    this.map = new GroundWindow(ctx); const [a, b, c, d] = this.map.maps, u = (this.u = litUniforms({ tMapA: a, tMapB: b, tMapC: c, tMapD: d, uWin: this.map.uWin, uEye: this.uEye, uTurf: this.uTurf, uFoot: this.uFoot, uGain: this.uGain, uMotion: { value: 1 }, uStep: { value: 1 / 60 }, ...lawnBlades })); this.meshes = [new BladeMesh(4, 5000, u), new BladeMesh(3, 14000, u), new BladeMesh(2, 40000, u)]; for (const m of this.meshes) ctx.scene.add(m.mesh); this.setQuality(ctx.quality);
    const s = (ctx.world as unknown as { surface?: { data: Uint8Array; cols: number; rows: number; x0: number; y1: number } }).surface; if (s?.data) this.lawn = pyramid(s);
  }
  setQuality(q: QualitySettings): void {
    const low = q.tier === 'low' && !q.grass.density; this.R = low ? 8 : q.grass.density > 0 ? q.grass.radius * (q.tier === 'medium' ? 1.3 : 1) : 0; this.full = Math.min(1, (FULL * (low ? 0.4 : Math.pow(q.grass.density, 0.7)) * S0 * S0) / RANKS); this.held.drop(); if (this.R) this.map.resize(REACH[q.tier]); else this.hide();
  }
  /** The ground has new textures. */
  refresh(): void { this.map.refresh(); }
  compile(): void { this.map.compile(); }
  private hide(): void { for (const m of this.meshes) { m.n = 0; m.flush(); } lawnBlades.uLawnBlades.value.x = 0; this.held.drop(); }

  update(camera: THREE.PerspectiveCamera, foot: THREE.Vector3): void {
    this.frame++; if (!this.R || !this.enabled) { if (this.meshes[2].n) this.hide(); return; } camera.updateMatrixWorld(); const e = this.e.setFromMatrixPosition(camera.matrixWorld), pix = (2 * Math.tan((camera.fov * Math.PI) / 360)) / Math.max(1, this.ctx.renderer.domElement.height); this.floor = this.ctx.world.groundHeight(e.x, e.z); const up = e.y - this.floor;
    if (up > this.R || this.frame < 2) { this.hide(); return; } this.map.update(e.x, e.z, this.R); this.uEye.value.set(e.x, e.y, e.z, pix); this.uTurf.value.set(this.R, this.full, NEAR, HEIGHT); this.uFoot.value.copy(foot); this.u.uMotion.value = sway.motionVectors ? 1 : 0;
    const n0 = (this.full * RANKS) / (S0 * S0); lawnBlades.uLawnBlades.value.set(this.R, 0.6, Math.max(0.1, up), 0); lawnBlades.uLawnStand.value.set(n0 * HEIGHT * HALF * 1.6, n0 * HEIGHT * 0.6 * pix * NEAR ** 1.4 * 0.7);
    if (!this.held.stale(camera)) return;
    for (const m of this.meshes) m.n = 0; const s = S0 * 2 ** (LEVELS - 1), R = this.R + this.held.room; let cells = 0; for (let j = Math.floor((e.z - R) / s), j1 = Math.floor((e.z + R) / s); j <= j1; j++) for (let i = Math.floor((e.x - R) / s), i1 = Math.floor((e.x + R) / s); i <= i1; i++) cells += this.visit(LEVELS - 1, i, j); const t = this.stats; t.cells = cells; t.blades = t.tris = 0; for (const m of this.meshes) { m.flush(); t.blades += m.n * BATCH; t.tris += m.n * BATCH * m.tris; }
  }
  private visit(l: number, i: number, j: number): number {
    const s = S0 * 2 ** l, x = i * s, z = j * s, e = this.e, h = Math.max(0, e.y - this.floor - 0.06), dx = Math.max(x - e.x, 0, e.x - x - s), dz = Math.max(z - e.z, 0, e.z - z - s), { held } = this, d = Math.max(0, Math.sqrt(dx * dx + dz * dz + h * h) - held.room); if (d > this.R) return 0;
    if (this.lawn && l > 0) { const n = 2880 >> l, c = i + (1240 >> l), r = j + (1920 >> l); if (c < 0 || r < 0 || c >= n || r >= n) return 0; let any = 0; for (let k = 0; k < 9 && !any; k++) { const a = c + (k % 3) - 1, b = r + ((k / 3) | 0) - 1; if (a >= 0 && b >= 0 && a < n && b < n && this.lawn[l][b * n + a]) any = 1; } if (!any) return 0; }
    const mx = x + s / 2, mz = z + s / 2; if (held.side(mx, l > 1 || Math.abs(mx - e.x) + Math.abs(mz - e.z) > 6 ? this.ctx.world.groundHeight(mx, mz) + 0.03 : this.floor, mz, s * 0.84 + 0.15 + held.room + (d + s) * held.turn) < 0) return 0;
    if (l > 0 && s > 0.3 * d) return this.visit(l - 1, i * 2, j * 2) + this.visit(l - 1, i * 2 + 1, j * 2) + this.visit(l - 1, i * 2, j * 2 + 1) + this.visit(l - 1, i * 2 + 1, j * 2 + 1);
    const lim = this.full * Math.min(1, (NEAR / Math.max(d, 0.1)) ** 1.4), ranks = Math.min(RANKS, Math.ceil(lim * RANKS)), n = Math.ceil((ranks * 4 ** l) / BATCH), m = this.meshes[d < 1.7 ? 0 : d < 4.6 ? 1 : 2]; for (let b = 0; b < n; b++) m.put(i, j, l, b); return 1;
  }
  dispose(): void { this.hide(); for (const m of this.meshes) { this.ctx.scene.remove(m.mesh); m.geometry.dispose(); (m.mesh.material as THREE.Material).dispose(); } this.map.dispose(); }
}
