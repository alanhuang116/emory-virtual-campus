import * as THREE from 'three';
import { injectCore } from '../render/shaderCore.ts';
import { BONE_COUNT, LayerTexture, RowTexture, type LodRange, type MeshData, type Transcoder } from './data.ts';

/** One row of the pose texture is one person: three texels per bone (rows of its 3×4 matrix), then the clothing tints. */
export const TINT_SLOTS = 7;         // none, top, bottom, shoes, hair, accent, bag
export const POSE_WIDTH = BONE_COUNT * 3 + TINT_SLOTS;

/**
 * Drawing people.  Everybody (body, bag, phone, umbrella) lives in one texture of vertices and triangles, and a crowd is one draw call per pass without
 * any vertex buffers: the picture is cut into pieces of 32 triangles, and the vertex shader looks up in a small table which piece of whom it is working on.
 * (With one sub-draw per person, WebGL on Windows updates a constant buffer each time: 3 µs of GPU time apiece on a fast card, far more than the triangles.)
 * Lighting is the shared campus core with skin, cloth, hair and eye behaviour on top.
 */

const POS_SIZE = '2.2', POS_MIN = 'vec3( -1.1, -0.05, -1.1 )';
/** Indices in a piece; texels in a row of the mesh texture and of the table of pieces. */
const PIECE = 96, ROW = 256, TABLE = 128;

// --- shaders ------------------------------------------------------------------------------------------------------------------------------

const VERT_PARS = /* glsl */ `
uniform highp sampler2D uPose; uniform highp usampler2D uPMesh; uniform ivec2 uPBase;   // where the bones and the triangles begin
varying vec3 vPp;                 // uv, baked occlusion
flat varying vec4 vPTint; flat varying vec3 vPLayer;   // layer, material kind, how much is missing while somebody fades in or out
varying vec3 vPObj;
vec3 ppPos; vec3 ppNrm;
uvec4 ppAt( int i ) { return texelFetch( uPMesh, ivec2( i & ${ROW - 1}, i / ${ROW} ), 0 ); }
void ppSkin() {
	int pc = int( ( float( gl_VertexID ) + 0.5 ) / ${PIECE}.0 ), k = gl_VertexID - pc * ${PIECE}; uvec4 di = texelFetch( batchingIdTexture, ivec2( pc & ${TABLE - 1}, pc / ${TABLE} ), 0 );   // first index, person and texture layer, how many indices and how faded
	ppPos = vec3( 0.0 ); ppNrm = vec3( 0.0, 1.0, 0.0 ); vPp = vec3( 0.0 ); vPLayer = vec3( 0.0 ); vPObj = vec3( 0.0 ); vPTint = vec4( 0.0 ); if ( uint( k ) >= ( di.z & 65535u ) ) return;   // past the end of this piece: a triangle without area
	int ix = int( di.x ) + k, q = ix & 3, row = int( di.y & 65535u ); uvec4 tr = ppAt( uPBase.y + ( ix >> 2 ) ); int vi = int( q < 2 ? ( q == 0 ? tr.x : tr.y ) : ( q == 2 ? tr.z : tr.w ) ); uvec4 a = ppAt( vi ), bb = ppAt( uPBase.x + ( vi >> 1 ) ); uvec2 jw = ( vi & 1 ) == 0 ? bb.xy : bb.zw;
	vec4 p = vec4( vec3( float( a.x & 65535u ), float( a.x >> 16 ), float( a.y & 65535u ) ) / 65535.0 * ${POS_SIZE} + ${POS_MIN}, 1.0 ); uint meta = a.y >> 16; vec2 nn = unpackSnorm2x16( a.z );
	vec3 n = vec3( nn, 1.0 - abs( nn.x ) - abs( nn.y ) ); float nt = max( - n.z, 0.0 ); n.xy += vec2( n.x >= 0.0 ? - nt : nt, n.y >= 0.0 ? - nt : nt );
	vec4 r0 = vec4( 0.0 ), r1 = r0, r2 = r0;
	for ( int i = 0; i < 4; i ++ ) { float w = float( ( jw.y >> ( 8 * i ) ) & 255u ) / 255.0; if ( w <= 0.0 ) break; ivec2 c = ivec2( int( ( jw.x >> ( 8 * i ) ) & 255u ), row ); r0 += w * texelFetch( uPose, c, 0 ); r1 += w * texelFetch( uPose, c + ivec2( ${BONE_COUNT}, 0 ), 0 ); r2 += w * texelFetch( uPose, c + ivec2( ${BONE_COUNT * 2}, 0 ), 0 ); }
	ppPos = vec3( dot( r0, p ), dot( r1, p ), dot( r2, p ) ); ppNrm = normalize( vec3( dot( r0.xyz, n ), dot( r1.xyz, n ), dot( r2.xyz, n ) ) );
	vPp = vec3( unpackUnorm2x16( a.w ), float( meta & 255u ) / 255.0 ); vPLayer = vec3( float( di.y >> 16 ), float( meta >> 12 ), float( di.z >> 16 ) / 255.0 ); vPObj = p.xyz;
	int slot = int( ( meta >> 8 ) & 15u ); vPTint = slot == 0 ? vec4( 0.0 ) : texelFetch( uPose, ivec2( ${BONE_COUNT * 3} + slot, row ), 0 );
}
`;

function vertex(src: string): string {
  return src.replace('#include <batching_pars_vertex>', '#include <batching_pars_vertex>\n' + VERT_PARS).replace('#include <batching_vertex>', 'ppSkin();')
    .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = ppNrm;').replace('#include <defaultnormal_vertex>', 'vec3 transformedNormal = normalMatrix * objectNormal;')
    .replace('#include <begin_vertex>', 'vec3 transformed = ppPos;').replace('#include <project_vertex>', 'vec4 mvPosition = modelViewMatrix * vec4( transformed, 1.0 ); gl_Position = projectionMatrix * mvPosition;')
    .replace('#include <worldpos_vertex>', 'vec4 worldPosition = modelMatrix * vec4( transformed, 1.0 );');
}

const FRAG_PARS = /* glsl */ `
uniform mediump sampler2DArray uPColor; uniform mediump sampler2DArray uPNormal; uniform mediump sampler2DArray uPData; uniform mediump sampler2DArray uPHair; uniform float uPPhase;
varying vec3 vPp; flat varying vec4 vPTint; flat varying vec3 vPLayer; varying vec3 vPObj;
/** Different grains every frame, so that the temporal filter makes an even veil of them. */
float ppVeil() { vec3 q = fract( vec3( gl_FragCoord.xyx ) * 0.1031 ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.x + q.y ) * q.z + uPPhase ); }
#define PP_FADED if ( vPLayer.z > 0.0 && ppVeil() < vPLayer.z ) discard;
float ppSkin = 0.0; float ppKind = 0.0; float ppFuzz = 0.0; float ppHair = 0.0; float ppStrand = 1.0; vec3 ppFlow = vec3( 0.0 );
/** Clothing and hair recolouring: the texture keeps its light and dark, the tint sets the colour. a = 1 / mean brightness of the original. */
vec3 ppDye( vec3 c, float mask ) {
	if ( vPTint.a <= 0.0 ) return c; float l = dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ), k = l * vPTint.a;
	return mix( c, mix( vPTint.rgb * min( k, 2.6 ), vec3( min( l, 0.5 ) ), smoothstep( 2.6, 4.4, k ) ), mask );   // zips, cords and trims much lighter than the cloth stay undyed
}
mat3 ppFrame( vec3 eye, vec3 n, vec2 uv ) {
	vec3 q0 = dFdx( eye ), q1 = dFdy( eye ); vec2 s0 = dFdx( uv ), s1 = dFdy( uv ); vec3 q1p = cross( q1, n ), q0p = cross( n, q0 );
	vec3 T = q1p * s0.x + q0p * s1.x, B = q1p * s0.y + q0p * s1.y; float d = max( dot( T, T ), dot( B, B ) ), k = d == 0.0 ? 0.0 : inversesqrt( d ); return mat3( T * k, B * k, n );
}
`;

/**
 * Skin: light that enters one side of the terminator leaves on the other, red travelling farthest. The normal-mapped diffuse is
 * softened per channel, and a second, tighter highlight gives the slight sheen of real skin.
 * Hair: highlights run across the strands (Kajiya-Kay), one white from the surface and a wider one that has picked up the hair colour.
 */
const FRAG_LIGHT = /* glsl */ `
void RE_Direct_People( const in IncidentLight incoming, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
	float nl = dot( geometryNormal, incoming.direction ); IncidentLight directLight = incoming;
	directLight.color *= mix( 0.3, 1.0, smoothstep( 0.03, 0.42, vPp.z ) );   // creases too narrow for the shadow map (under a collar, between fingers) keep the sun out
	if ( ppHair > 0.5 ) {
		vec3 h = normalize( directLight.direction + geometryViewDir ); float sh = ( ppStrand - 1.0 ) * 0.09;
		float a = dot( normalize( ppFlow + geometryNormal * ( sh - 0.05 ) ), h ), b = dot( normalize( ppFlow + geometryNormal * ( sh + 0.13 ) ), h ); float wrap = saturate( ( nl + 0.3 ) / 1.3 ), lit = smoothstep( -0.1, 0.35, nl );
		float s1 = pow( max( 1.0 - a * a, 0.0 ), 48.0 ), s2 = pow( max( 1.0 - b * b, 0.0 ), 9.0 ); vec3 tone = sqrt( material.diffuseContribution );
		reflectedLight.directDiffuse += directLight.color * wrap * RECIPROCAL_PI * material.diffuseContribution;
		reflectedLight.directSpecular += directLight.color * lit * min( ppStrand * ppStrand, 3.0 ) * ( s1 * 0.018 * ( 0.4 + tone ) + s2 * 0.05 * tone ); return;
	}
	vec3 d0 = reflectedLight.directDiffuse, s0 = reflectedLight.directSpecular;
	RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	if ( ppSkin > 0.01 ) {
		vec3 w = vec3( 0.34, 0.15, 0.09 ) * ppSkin; vec3 k = saturate( ( vec3( nl ) + w ) / ( 1.0 + w ) ); k *= mix( vec3( 1.0 ), k * 0.35 + 0.65, ppSkin );
		reflectedLight.directDiffuse = d0 + directLight.color * k * RECIPROCAL_PI * material.diffuseContribution * 0.96;
		PhysicalMaterial m2 = material; m2.roughness = max( material.roughness * 0.62, 0.2 );
		reflectedLight.directSpecular = s0 + mix( reflectedLight.directSpecular - s0, saturate( nl ) * directLight.color * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, m2 ), 0.22 * ppSkin );
	}
	if ( ppFuzz > 0.0 ) reflectedLight.directDiffuse += directLight.color * saturate( nl * 0.7 + 0.3 ) * ppFuzz * RECIPROCAL_PI * material.diffuseContribution;
}
#undef RE_Direct
#define RE_Direct RE_Direct_People
`;

function fragment(src: string, xy: string, hair: boolean): string {
  let s = src.replace('#include <uv_pars_fragment>', '#include <uv_pars_fragment>\n' + FRAG_PARS).replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>\n' + FRAG_LIGHT);
  if (hair) s = s.replace('#include <map_fragment>', /* glsl */ `
	PP_FADED ppKind = vPLayer.y; vec4 ppC = texture( uPHair, vec3( vPp.xy, vPLayer.x ) ); ppHair = ppKind < 6.5 ? 1.0 : 0.0;
	diffuseColor = vec4( ppDye( ppC.rgb, ppHair ), ppC.a ); if ( ppHair > 0.5 && vPTint.a > 0.0 ) ppStrand = dot( ppC.rgb, vec3( 0.2126, 0.7152, 0.0722 ) ) * vPTint.a;`)
    .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = 0.62;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = 0.0;')
    .replace('#include <normal_fragment_begin>', 'float faceDirection = 1.0; vec3 normal = normalize( vNormal ); vec3 nonPerturbedNormal = normal;').replace('#include <normal_fragment_maps>', '');
  else s = s.replace('#include <map_fragment>', /* glsl */ `
	PP_FADED vec3 ppUv = vec3( vPp.xy, vPLayer.x ); ppKind = vPLayer.y;
	vec3 ppC = texture( uPColor, ppUv ).rgb; vec2 ppD = texture( uPData, ppUv ).${xy}; float ppM = saturate( ( ppD.y - 0.53 ) / 0.44 ); if ( ppKind == 2.0 ) ppC = pow( ppC, vec3( 1.32 ) ); diffuseColor.rgb = ppDye( ppC, ppM ); ppSkin = ppKind > 1.5 && ppKind < 3.5 ? 0.0 : saturate( ( 0.47 - ppD.y ) / 0.44 );   // skin 0 … plain 0.5 … takes the dye 1
	if ( ppKind == 4.0 ) { ppHair = step( 0.6, ppD.y ); if ( vPTint.a > 0.0 ) ppStrand = dot( ppC, vec3( 0.2126, 0.7152, 0.0722 ) ) * vPTint.a; }`)
    .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = ppKind == 2.0 ? 0.07 : ppD.x;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = 0.0;')
    .replace('#include <normal_fragment_maps>', /* glsl */ `
	if ( ppKind != 2.0 ) { vec2 ppN = texture( uPNormal, ppUv ).${xy} * 2.0 - 1.0; normal = normalize( ppFrame( - vViewPosition, normal, vPp.xy ) * vec3( ppN, sqrt( saturate( 1.0 - dot( ppN, ppN ) ) ) ) ); }`);
  s = s.replace('#include <lights_physical_fragment>', /* glsl */ `#include <lights_physical_fragment>
	if ( ppHair > 0.5 ) { vec3 g = ( viewMatrix * vec4( 0.0, -1.0, 0.0, 0.0 ) ).xyz; ppFlow = normalize( g - normal * dot( g, normal ) + 1e-4 ); }
	ppFuzz = ( 1.0 - ppSkin ) * ( ppKind < 0.5 ? 0.16 : 0.0 ) * pow( 1.0 - saturate( dot( normal, normalize( vViewPosition ) ) ), 3.0 );
	{ float f0 = ppKind == 2.0 ? 0.045 : mix( ppKind < 0.5 ? 0.024 : 0.04, 0.028, ppSkin ); material.specularColor = vec3( f0 ); material.specularColorBlended = vec3( f0 ); material.specularF90 = mix( 1.0, 0.4, ppSkin ); }   // down and pores: skin does not turn into a mirror along the jaw`);
  if (hair) s = s.replace('#include <alphatest_fragment>', /* glsl */ `
	#ifdef ALPHA_TO_COVERAGE
		diffuseColor.a = smoothstep( 0.10, 0.66, diffuseColor.a ); if ( diffuseColor.a < 0.04 ) discard;   // strands thin out over the samples instead of ending in a saw edge
	#else
		if ( diffuseColor.a < alphaTest ) discard;
	#endif`);
  s = s.replace('#include <aomap_fragment>', /* glsl */ `
	{ float ao = clamp( vPp.z, 0.02, 1.0 ); vec3 aoc = mix( vec3( ao ), pow( vec3( ao ), vec3( 0.74, 0.9, 0.97 ) ), ppSkin ); reflectedLight.indirectDiffuse *= aoc;
	  reflectedLight.indirectSpecular *= saturate( ao * 1.15 - 0.1 ) * mix( 1.0, saturate( ao * 1.6 - 0.45 ), ppSkin * 0.5 );
	  if ( ppHair > 0.5 ) reflectedLight.indirectSpecular *= 0.42 * min( ppStrand, 1.8 );
	  if ( ppKind == 3.0 ) { reflectedLight.directDiffuse *= ao * ao; reflectedLight.directSpecular *= ao; } if ( ppKind == 2.0 ) { reflectedLight.directDiffuse *= ( 0.35 + 0.65 * ao ) * vec3( 0.86, 0.80, 0.76 ); reflectedLight.indirectDiffuse *= vec3( 0.80, 0.74, 0.70 ); } }`);
  return s;
}

const shared = { uPPhase: { value: 0 } };
/** Once a frame. */
export const nextGrain = (): void => { shared.uPPhase.value = (shared.uPPhase.value + 0.61803399) % 1; };

/** The texture arrays one group of people shares. */
export class PeopleTextures {
  readonly color: LayerTexture; readonly normal: LayerTexture; readonly data: LayerTexture; readonly hair: LayerTexture;
  constructor(renderer: THREE.WebGLRenderer, tc: Transcoder, o: { color: number; normal: number; data: number; hair: number; layers: number; hairLayers: number; anisotropy: number }) {
    this.color = new LayerTexture(renderer, tc, 'rgb', o.color, o.layers, true, o.anisotropy); this.normal = new LayerTexture(renderer, tc, 'xy', o.normal, o.layers, false, Math.min(4, o.anisotropy));
    this.data = new LayerTexture(renderer, tc, 'xy', o.data, o.layers, false, 2); this.hair = new LayerTexture(renderer, tc, 'rgba', o.hair, Math.max(1, o.hairLayers), true, Math.min(4, o.anisotropy));
  }
  dispose(): void { this.color.dispose(); this.normal.dispose(); this.data.dispose(); this.hair.dispose(); }
}

function uniformsOf(t: PeopleTextures, pool: MeshPool, pose: THREE.Texture): Record<string, { value: unknown }> {
  return { ...shared, uPMesh: { value: pool.texture }, uPBase: { value: pool.base }, uPColor: { value: t.color.texture }, uPNormal: { value: t.normal.texture }, uPData: { value: t.data.texture }, uPHair: { value: t.hair.texture }, uPose: { value: pose } };
}

export interface PeopleMaterials { opaque: THREE.MeshStandardMaterial; cards: THREE.MeshStandardMaterial; opaqueDepth: THREE.MeshDepthMaterial; cardsDepth: THREE.MeshDepthMaterial; dispose(): void }
export function makeMaterials(tc: Transcoder, t: PeopleTextures, pool: MeshPool, pose: THREE.Texture, msaa: boolean): PeopleMaterials {
  const u = uniformsOf(t, pool, pose), xy = tc.xySwizzle;
  const opaque = new THREE.MeshStandardMaterial({ roughness: 0.8 }); opaque.name = 'people'; opaque.userData.em = { wet: 0.7, snow: 0.25 };
  opaque.onBeforeCompile = (s) => { injectCore(s, opaque); Object.assign(s.uniforms, u); s.vertexShader = vertex(s.vertexShader); s.fragmentShader = fragment(s.fragmentShader, xy, false); }; const k0 = opaque.customProgramCacheKey.bind(opaque); opaque.customProgramCacheKey = () => 'people-opaque' + xy + k0().slice(-8);
  // Coverage must not reach the alpha channel of the picture: the temporal filter reads it as "moving, forget the past".
  const cards = new THREE.MeshStandardMaterial({ roughness: 0.5, side: THREE.DoubleSide, alphaTest: 0.42, alphaToCoverage: msaa, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }); cards.name = 'people-hair'; cards.userData.em = { wet: 0.7, snow: 0.2 };
  cards.onBeforeCompile = (s) => { injectCore(s, cards); Object.assign(s.uniforms, u); s.vertexShader = vertex(s.vertexShader); s.fragmentShader = '#define PP_HAIR\n' + fragment(s.fragmentShader, xy, true); }; const k1 = cards.customProgramCacheKey.bind(cards); cards.customProgramCacheKey = () => 'people-hair' + k1().slice(-8);
  const opaqueDepth = new THREE.MeshDepthMaterial(); opaqueDepth.name = 'people-depth'; opaqueDepth.onBeforeCompile = (s) => { Object.assign(s.uniforms, u); s.vertexShader = vertex(s.vertexShader); }; opaqueDepth.customProgramCacheKey = () => 'people-depth';
  const cardsDepth = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide, alphaTest: 0.5 }); cardsDepth.name = 'people-hair-depth';
  cardsDepth.onBeforeCompile = (s) => { Object.assign(s.uniforms, u); s.vertexShader = vertex(s.vertexShader); s.fragmentShader = s.fragmentShader.replace('#include <map_pars_fragment>', FRAG_PARS).replace('#include <map_fragment>', 'diffuseColor.a = texture( uPHair, vec3( vPp.xy, vPLayer.x ) ).a;'); }; cardsDepth.customProgramCacheKey = () => 'people-hair-depth';
  return { opaque, cards, opaqueDepth, cardsDepth, dispose() { opaque.dispose(); cards.dispose(); opaqueDepth.dispose(); cardsDepth.dispose(); } };
}

// --- geometry pool ---------------------------------------------------------------------------------------------------------------------------

export interface MeshSlot { lods: LodRange[]; parts: Record<string, LodRange[]>; vertices: number }
/** A stretch of the store that belongs to one mesh; it can be filled again with another one of at most the same size. */
export interface Room { v: number; i: number; vertices: number; indices: number }
const up = (n: number, to: number): number => Math.ceil(n / to) * to;
/** Vertices and indices a store needs for meshes of these sizes. */
export const spaceFor = (l: readonly (readonly [number, number])[]): [number, number] => l.reduce<[number, number]>((a, m) => [a[0] + up(m[0], ROW * 2), a[1] + up(m[1], ROW * 4)], [0, 0]);

/**
 * All meshes of a group of people in one texture, filled as they arrive.  Three parts: vertices (one texel each: position, occlusion and material, normal, uv),
 * bones and weights (two vertices to a texel), triangles (four indices to a texel).  Every mesh starts a new row, so nothing has to be kept in main memory.
 */
export class MeshPool {
  /** No buffers at all: the shader makes the vertices. */ readonly geometry = new THREE.BufferGeometry(); readonly base: THREE.Vector2; private rows: RowTexture; private v = 0; private i = 0; private maxV: number; private maxI: number;
  constructor(renderer: THREE.WebGLRenderer, maxVertices: number, maxIndices: number) {
    const V = (this.maxV = up(maxVertices, ROW * 2)), I = (this.maxI = up(maxIndices, ROW * 4)); this.base = new THREE.Vector2(V, V * 1.5); this.rows = new RowTexture(renderer, ROW, (V * 1.5 + I / 4) / ROW); this.geometry.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(3), 3)); this.geometry.setDrawRange(0, 3);   // never read; without it three.js would shade flat
    this.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e9);
  }
  get texture(): THREE.Texture { return this.rows.texture; }
  /** Set space aside; null when the store is full. */
  reserve(vertices: number, indices: number): Room | null { const V = up(vertices, ROW * 2), I = up(indices, ROW * 4); if (this.v + V > this.maxV || this.i + I > this.maxI) return null; const r = { v: this.v, i: this.i, vertices: V, indices: I }; this.v += V; this.i += I; return r; }
  /** Fills a room in steps of well under a millisecond, to be run in order, one a frame if there is time. null: too big for it. `quarter`: which fourth of its layer holds the small picture for the distance. */
  fill(r: Room, m: MeshData, quarter = 0): { steps: (() => void)[]; slot: MeshSlot } | null {
    const n = m.vertices, l = m.index.length, T = this.rows; if (n > r.vertices || l > r.indices) return null; const steps = [
      (): void => { const a = new Uint16Array(up(n, ROW) * 8), P = m.position, N = new Uint16Array(m.normal.buffer, m.normal.byteOffset, n * 2), U = m.uv; for (let k = 0, o = 0, p = 0, q = 0; k < n; k++, o += 8, p += 4, q += 2) { a[o] = P[p]; a[o + 1] = P[p + 1]; a[o + 2] = P[p + 2]; a[o + 3] = P[p + 3]; a[o + 4] = N[q]; a[o + 5] = N[q + 1]; a[o + 6] = U[q]; a[o + 7] = U[q + 1]; } if (m.far) for (let k = m.far[0], o = k * 8, e = k + m.far[1]; k < e; k++, o += 8) { a[o + 6] = (a[o + 6] >> 1) + (quarter & 1) * 32768; a[o + 7] = (a[o + 7] >> 1) + (quarter >> 1) * 32768; } T.write(r.v / ROW, a.length / (ROW * 8), new Uint32Array(a.buffer)); },
      (): void => { const b = new Uint32Array(up(n, ROW * 2) * 2), J = new Uint32Array(m.joints.buffer, m.joints.byteOffset, n), W = new Uint32Array(m.weights.buffer, m.weights.byteOffset, n); for (let k = 0; k < n; k++) { b[k * 2] = J[k]; b[k * 2 + 1] = W[k]; } T.write(this.base.x / ROW + r.v / (ROW * 2), b.length / (ROW * 4), b); },
      (): void => { const ix = new Uint32Array(up(l, ROW * 4)), I = m.index; for (let k = 0; k < l; k++) ix[k] = I[k] + r.v; T.write(this.base.y / ROW + r.i / (ROW * 4), ix.length / (ROW * 4), ix); }];
    const move = (q: LodRange): LodRange => ({ opaque: [r.i + q.opaque[0], q.opaque[1]], cards: [r.i + q.cards[0], q.cards[1]] }); return { steps, slot: { vertices: n, lods: m.lods.map(move), parts: Object.fromEntries(Object.entries(m.parts).map(([k, v]) => [k, v.map(move)])) } };
  }
  /** Room and mesh at once, behind the start page. */
  add(m: MeshData): MeshSlot | null { const r = this.reserve(m.vertices, m.index.length), f = r && this.fill(r, m); if (!f) return null; for (const s of f.steps) s(); return f.slot; }
  dispose(): void { this.geometry.dispose(); this.rows.dispose(); }
}

/** How much of a body dissolves when its middle is `d` metres from the lens: nothing from 0.88 m on, all of it at 0.42 m. */
export const melt = (d: number): number => { const t = Math.min(1, Math.max(0, (0.88 - d) / 0.46)); return t * t * (3 - 2 * t); };

// --- draw lists --------------------------------------------------------------------------------------------------------------------------------

/** What one pass draws: pieces of at most 32 triangles, each with its person, texture layer and how faded it is. */
export class DrawList {
  readonly starts = new Int32Array(1); readonly counts = new Int32Array(1); /** Pieces. */ count = 0; triangles = 0; private t: Uint32Array; private rows: RowTexture;
  /** `triangles`: about as many as will ever be drawn at once. */
  constructor(renderer: THREE.WebGLRenderer, triangles: number) { const h = Math.max(1, Math.ceil((triangles * 1.25 * 3) / PIECE / TABLE)); this.t = new Uint32Array(TABLE * h * 4); this.rows = new RowTexture(renderer, TABLE, h); }
  get table(): THREE.Texture { return this.rows.texture; } get max(): number { return this.t.length >> 2; }
  reset(): void { this.count = 0; this.triangles = 0; }
  /** `gone`: 0 solid … 1 not there. */
  push(range: [number, number], pose: number, layer: number, gone = 0): void {
    const t = this.t, who = pose | (layer << 16), faded = Math.round(gone * 255) << 16; let at = range[0], left = range[1]; if (this.count + Math.ceil(left / PIECE) > this.max) return; this.triangles += left / 3;
    for (; left > 0; at += PIECE, left -= PIECE) { const o = this.count++ * 4; t[o] = at; t[o + 1] = who; t[o + 2] = (left < PIECE ? left : PIECE) | faded; }
  }
  commit(): void { this.counts[0] = this.count * PIECE; this.rows.write(0, Math.ceil(this.count / TABLE), this.t); }
  dispose(): void { this.rows.dispose(); }
}

const dummy = new THREE.DataTexture(new Float32Array(16), 2, 2, THREE.RGBAFormat, THREE.FloatType); dummy.needsUpdate = true;

/** A mesh that shows a DrawList. For three.js it is a batched mesh with one entry: those may bring a table of their own to every pass. */
export class PeopleMesh extends THREE.Mesh {
  readonly isBatchedMesh = true; _multiDrawStarts!: Int32Array; _multiDrawCounts!: Int32Array; _multiDrawCount = 0; _matricesTexture: THREE.Texture = dummy; _indirectTexture!: THREE.Texture; _colorsTexture = null;
  constructor(pool: MeshPool, material: THREE.Material, depth: THREE.Material, list: DrawList) {
    super(pool.geometry, material); this.customDepthMaterial = depth; this.frustumCulled = false; this.use(list); this.raycast = () => {};
  }
  use(l: DrawList): void { this._multiDrawStarts = l.starts; this._multiDrawCounts = l.counts; this._multiDrawCount = l.count ? 1 : 0; this._indirectTexture = l.table; }
}

/** Clothing colours of one person inside a pose row: colour and 1 / mean brightness of the texture it replaces (0 = leave as painted). */
export function setTint(row: Float32Array, offset: number, slot: number, c: THREE.Color | null, gain: number): void {
  const o = offset + (BONE_COUNT * 3 + slot) * 4; row[o] = c ? c.r : 0; row[o + 1] = c ? c.g : 0; row[o + 2] = c ? c.b : 0; row[o + 3] = c ? gain : 0;
}

export function poseTexture(rows: number): THREE.DataTexture {
  const t = new THREE.DataTexture(new Float32Array(POSE_WIDTH * rows * 4), POSE_WIDTH, rows, THREE.RGBAFormat, THREE.FloatType); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t;
}
