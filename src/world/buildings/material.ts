import * as THREE from 'three';
import type { AssetLoader, QualitySettings } from '../../core/types.ts';
import { injectCore } from '../../render/shaderCore.ts';
import { FACADE_MIRROR, facadeUniform } from './facade.glsl.ts';
import { DECODE } from './format.ts';
import { GLASS_END, GLASS_MIRROR, GLASS_NORMAL, GLASS_PARS, GLASS_SUN, GLASS_VARYINGS } from './glass.glsl.ts';
import { OPAQUE_AO, OPAQUE_MAIN, OPAQUE_MATTE, OPAQUE_PARS, OPAQUE_SUN, OPAQUE_VARYINGS, OPAQUE_VIS } from './opaque.glsl.ts';
import { gridUniform, isGlass, materialUniform, MATERIALS } from './table.ts';
import { USE_NAMES, writeUses } from './uses.ts';

/**
 * All buildings are drawn with one opaque and one glass material; the look comes from the material id of each vertex (table.ts, uses.ts).
 * Geometry must use the vertex format of format.ts.
 */
export interface BuildingMaterials {
  opaque: THREE.MeshStandardMaterial; glass: THREE.MeshStandardMaterial;
  /** A further pair that shows only a share of its pixels: fade 0…1, negative = the complementary pixels. */
  fading(): { opaque: THREE.MeshStandardMaterial; glass: THREE.MeshStandardMaterial; fade: { value: number } };
  depth: THREE.MeshDepthMaterial;
  /** Call when the clock moves: decides which rooms have their lights on. */ setHour(hour: number): void;
  uniforms: Record<string, THREE.IUniform>;
  /** Approximate video memory of all textures, MB. */ textureMB: number;
}

/** Rebuild the slab layout (512 × 1024 cells, four walls on top of one another) from the slab list; see tools/buildings/textures/layout.py. */
export function buildLayout(buf: ArrayBuffer): THREE.DataTexture {
  const head = new Uint32Array(buf, 0, 4), d = new DataView(buf), out = new Uint8Array(512 * 1024 * 4); let o = 16;
  for (let p = 0; p < 4; p++) for (let k = 0; k < head[p]; k++, o += 8) {
    const x = d.getUint16(o, true), y = d.getUint8(o + 2), w = d.getUint8(o + 3), h = d.getUint8(o + 4), c = d.getUint8(o + 5), r = d.getUint8(o + 6);
    for (let j = 0; j <= h; j++) for (let i = 0; i <= w; i++) {
      const q = ((((y + j) & 255) + p * 256) * 512 + ((x + i) & 511)) * 4;
      out[q] = i | (c & 7) << 5; out[q + 1] = w | (c >> 3) << 5; out[q + 2] = j | h << 4; out[q + 3] = r;
    }
  }
  const t = new THREE.DataTexture(out, 512, 1024, THREE.RGBAIntegerFormat, THREE.UnsignedByteType); t.internalFormat = 'RGBA8UI'; t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t;
}

/** Vertex stage: unpack the 24-byte vertex; with B_PLAIN read position, normal, uv (metres) and em (0…1) as the kit's viewer supplies them. */
const VERTEX = /* glsl */ `
	#ifdef B_PLAIN
		vec3 bN = normalize( normal ); vec4 bE = floor( em * 255.0 + 0.5 );
		#ifdef B_GLASS
			vBUv = vec4( uv, 3.0, 2.45 ); vBRoom = vec2( 4.2, bE.z ); vBPane = vec3( 0.5, 0.5, bE.w / 255.0 ); vBEm = vec4( bE.x, bE.y < 120.0 ? floor( bE.y / 20.0 ) : bE.y < 140.0 ? 0.0 : 6.0, bE.z, bE.z ); vBT = bAxis( bN );
		#else
			vBFac = vec4( 0.0 ); vBUv = vec4( uv, 100.0, 1.0 ); vBEm = vec4( bE.x, ( bE.y - 128.0 ) / 128.0, bE.z / 255.0, bE.w / 255.0 ); vBT = vec3( 0.0 ); vBWall = vec2( 0.0 );
		#endif
	#else
		vec3 bN = bNormal(); float bAux = floor( aUv.z / 256.0 );
		#ifdef B_GLASS
			vBUv = vec4( aUv.x / 512.0 - 64.0, aUv.y / 512.0 - 32.0, floor( aUv.w / 256.0 ) / 16.0, mod( aUv.w, 256.0 ) / 16.0 ); vBRoom = vec2( mod( aUv.z, 256.0 ) / 8.0, floor( bAux / 16.0 ) );
			vBPane = vec3( mod( bAux, 4.0 ) / 3.0, mod( floor( bAux / 4.0 ), 4.0 ) / 3.0, floor( aEm.y / 16.0 ) / 15.0 ); vBEm = vec4( aEm.x, mod( aEm.y, 16.0 ), aEm.zw ); vBT = bAxis( bN );
		#else
			float bU = aUv.x + mod( aUv.z, 256.0 ) * 65536.0; vBUv = vec4( bU / 512.0 - 16384.0, aUv.y / 512.0 - 32.0, 100.0, 1.0 ); if ( aUv.w > 0.0 ) vBUv.z = bPosition().y - ( aUv.w / 128.0 - 128.0 );
			vBEm = vec4( aEm.x, ( aEm.y - 128.0 ) / 128.0, aEm.z / 255.0, mod( aEm.w, 32.0 ) / 31.0 );
			float bA = mod( bAux, 128.0 ) * 0.049087385, bW = floor( aEm.w / 32.0 ); vec3 bT = bAxis( bN ); bT = bT * cos( bA ) + cross( bN, bT ) * sin( bA ); vBT = ( viewMatrix * vec4( bT, 0.0 ) ).xyz; if ( bU + aUv.y < 0.5 ) { vec3 bP = bPosition(); vBUv.xy = vec2( dot( bP, bT ), dot( bP, cross( bN, bT ) ) ); }
			vBFac = vec4( 0.0 );
			if ( bW > 6.5 ) {
				bW = 0.0; if ( abs( bN.y ) < 0.3 ) { vBFac = vec4( bAux, mod( aUv.w, 256.0 ), floor( aUv.w / 256.0 ) * 32.0, floor( aEm.z / 16.0 ) * 32.0 ) / 32.0; vBUv.z = vBUv.y + mod( aEm.w, 32.0 ) * 0.25 - 2.0; vBEm.w = 1.0; vBT = ( viewMatrix * vec4( bAxis( bN ), 0.0 ) ).xyz; vBEm.z = mod( aEm.z, 16.0 ) / 15.0; }
				else vBEm.y = ( exp2( vBEm.y * 1.3 ) - 1.0 ) / 0.22;
			}
			vec2 bF = bW < 2.5 ? bT.xz : bW < 4.5 ? bN.xz : cross( bN, bT ).xz; vBWall = bW < 0.5 ? vec2( 0.0 ) : bF * ( mod( bW, 2.0 ) > 0.5 ? 1.0 : - 1.0 ) / max( length( bF ), 1e-3 ); vBUv.w = bW < 0.5 ? 1.0 : smoothstep( -0.01, 0.06, dot( vBWall, uEmSunDir.xz ) );
		#endif
	#endif
	vec3 objectNormal = bN;
`;
const PLAIN_DECODE = 'attribute vec4 em;\nvec3 bPosition() { return position; }\nvec3 bAxis( vec3 n ) { return abs( n.y ) > 0.985 ? vec3( 1.0, 0.0, 0.0 ) : normalize( vec3( n.z, 0.0, - n.x ) ); }\n';
const decode = (shader: { vertexShader: string }): void => { shader.vertexShader = DECODE + shader.vertexShader.replace('#include <begin_vertex>', 'vec3 transformed = bPosition();'); };

/**
 * emSunShadow() of the core with a different guard against self-shadowing: every tap is compared with the plane of the surface instead of lifting the whole
 * point 1.6 texels off it. Texels measure 2–8 cm, so lifting lit the undersides of eaves and drew speckled lines along mouldings.
 */
const SHADOW = /* glsl */ `
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
	#define B_CASCADE( k ) { \
		vec3 c = ( directionalShadowMatrix[ k ] * vec4( wp, 1.0 ) ).xyz; vec2 d = abs( c.xy - 0.5 ); \
		if ( max( d.x, d.y ) < 0.485 - 0.05 * dither && c.z < 1.0 ) { \
			mat3 M = mat3( directionalShadowMatrix[ k ] ); vec3 g = M * n, a = vec3( M[ 0 ].x, M[ 1 ].x, M[ 2 ].x ), b = vec3( M[ 0 ].z, M[ 1 ].z, M[ 2 ].z ); float bb = dot( b, b ); \
			vec2 slope = g.xy * bb / ( dot( a, a ) * max( - g.z, 0.16 * sqrt( bb ) ) ), px = 1.0 / directionalLightShadows[ k ].shadowMapSize; \
			c.z += directionalLightShadows[ k ].shadowBias * 0.4 - dot( abs( slope ), px ) * 0.9; float s = 0.0; \
			for ( int i = 0; i < EM_SHADOW_TAPS; i ++ ) { vec2 o = EM_SHADOW_TAPS > 1 ? vogelDiskSample( i, EM_SHADOW_TAPS, phi ) * directionalLightShadows[ k ].shadowRadius * px : vec2( 0.0 ); s += textureLod( directionalShadowMap[ k ], vec3( c.xy + o, c.z + dot( o, slope ) ), 0.0 ); } \
			return s / float( EM_SHADOW_TAPS ); } }
	float bSunShadow( vec3 wp, vec3 n ) {
		float dither = interleavedGradientNoise( gl_FragCoord.xy ), phi = dither * PI2;
		B_CASCADE( 0 )
		#if NUM_DIR_LIGHT_SHADOWS > 1
			B_CASCADE( 1 )
		#endif
		#if NUM_DIR_LIGHT_SHADOWS > 2
			B_CASCADE( 2 )
		#endif
		#if NUM_DIR_LIGHT_SHADOWS > 3
			B_CASCADE( 3 )
		#endif
		return 1.0;
	}
#endif
`;
/** emAmbientIrradiance() of the core, but light from the ground depends on where the wall looks: toward the sun it sees sunny ground, away from it the shadow of its own building. */
const AMBIENT = /* glsl */ `
	float bShade = 1.0; vec3 bGround = vec3( 0.0 ); // 0 = this small face belongs to a wall that looks away from the sun; light that the last point asked about gets from the ground
	vec3 bAmbient( vec3 wp, vec3 n, vec4 c ) {
		float v = emVis( c, n ), open = clamp( c.x + c.z, 0.0, 1.0 ), y = emHeight + 1.5, face = dot( n.xz, uEmSunDir.xz ), s = max( - face, 0.0 ) / max( uEmSunDir.y, 0.05 ) * ( y + 7.0 );
		float lit = ( 0.25 + 0.55 * open ) * open * min( y / sqrt( y * y + s * s ) * ( 1.0 + 0.8 * max( face, 0.0 ) ), 0.3 + 1.5 * bShade );
		vec3 e = uEmSunColor * max( uEmSunDir.y, 0.0 ) * emShade * lit + emSkyIrradiance( vec3( 0, 1, 0 ) ) * ( 0.25 + 0.75 * open );
		float low = clamp( - n.y, 0.0, 1.0 ); vec3 g = emBounceAlbedo( wp ); g = mix( g, dot( g, vec3( 0.3, 0.55, 0.15 ) ) * vec3( 0.42, 0.39, 0.34 ), low );   // the ground at the foot of a wall is planted, shaded by the building and dark
		bGround = g * e * ( 1.0 - v ); return emSkyIrradiance( n ) * clamp( v / max( 0.5 + 0.5 * n.y, 0.08 ), 0.0, 1.15 ) + bGround;
	}
`;
/** uBFade 0…1: share of pixels shown; negative values show the complementary pixels. */
const FADE = 'float bD = interleavedGradientNoise( gl_FragCoord.xy ); if ( uBFade >= 0.0 ? bD >= uBFade : bD < 1.0 + uBFade ) discard;\n';
/** Lines of render/shaderCore.ts that buildings do differently: mirror image in the glass, sunlight on tiles and small faces, and shadows that follow the slope of the surface. */
const CORE_MIRROR = 'iblRadiance = mix( emBounceRadiance( emWorldPos, emVisC ), iblRadiance, emOcc );', CORE_SUN = 'float emSun = emCloudShadow( emWorldPos );', CORE_SHADOW = 'emSunShadow( emWorldPos, emGeoN )', CORE_AMBIENT = 'emAmbientIrradiance( emWorldPos, emN, emVisC )', CORE_VIS = 'emVisCoeffs( emWorldPos + emGeoN * 0.6 )';
/** Paste one of three's chunks (as patched by render/shaderCore.ts) with some lines replaced. */
function swap(fragment: string, chunk: string, lines: [from: string, to: string][], after = ''): string {
  let c = (THREE.ShaderChunk as unknown as Record<string, string>)[chunk];
  for (const [from, to] of lines) { if (!c.includes(from)) throw new Error(`buildings: shaderCore.ts no longer contains "${from}"`); c = c.replace(from, to); }
  return fragment.replace(`#include <${chunk}>`, `${c}\n${after}`);
}

interface Variant { fade?: { value: number }; plain?: boolean }
function make(kind: 'opaque' | 'glass', uniforms: Record<string, THREE.IUniform>, v: Variant = {}): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, metalness: 0 }), glass = kind === 'glass'; m.name = `buildings-${kind}${v.fade ? '-fade' : ''}`; m.userData.em = glass ? { wet: 0, snow: 0 } : { wet: 1, snow: 1 };
  m.shadowSide = THREE.DoubleSide; // walls are single sheets: with back faces only, sunlight would pass through the sunny side of a building
  m.onBeforeCompile = (shader) => {
    injectCore(shader, m); Object.assign(shader.uniforms, uniforms, v.fade ? { uBFade: v.fade } : null);
    const defs = (glass ? '#define B_GLASS\n' : '') + (v.plain ? '#define B_PLAIN\n' : ''), vary = glass ? GLASS_VARYINGS : OPAQUE_VARYINGS;
    shader.vertexShader = defs + shader.vertexShader.replace('#include <begin_vertex>', v.plain ? 'vec3 transformed = position;' : 'vec3 transformed = bPosition();').replace('#include <common>', `#include <common>\nuniform vec3 uEmSunDir;\n${vary}${v.plain ? PLAIN_DECODE : DECODE}`).replace('#include <beginnormal_vertex>', VERTEX);
    let f = defs + shader.fragmentShader.replace('#include <map_fragment>', v.fade ? FADE : '').replace('#include <clipping_planes_pars_fragment>', `#include <clipping_planes_pars_fragment>\n${v.fade ? 'uniform float uBFade;\n' : ''}${SHADOW}${AMBIENT}${glass ? GLASS_PARS : OPAQUE_PARS}`);
    f = f.replace('#include <normal_fragment_maps>', glass ? GLASS_NORMAL : OPAQUE_MAIN).replace('#include <aomap_fragment>', glass ? GLASS_END : OPAQUE_AO);
    if (!glass) f = swap(f, 'lights_physical_fragment', [[CORE_VIS, OPAQUE_VIS]], OPAQUE_MATTE);
    f = swap(f, 'lights_fragment_begin', [[CORE_SUN, glass ? GLASS_SUN : OPAQUE_SUN], [CORE_SHADOW, 'bSunShadow( emWorldPos, emGeoN )']]); f = swap(f, 'lights_fragment_maps', [[CORE_AMBIENT, 'bAmbient( emWorldPos, emN, emVisC )'], [CORE_MIRROR, glass ? GLASS_MIRROR : FACADE_MIRROR]]);
    shader.fragmentShader = f;
  };
  const key = `buildings-${kind}-${!!v.fade}-${!!v.plain}-`, base = THREE.Material.prototype.customProgramCacheKey; m.customProgramCacheKey = function () { return key + base.call(this); };
  return m;
}

async function load(assets: AssetLoader, quality: Pick<QualitySettings, 'textureScale' | 'anisotropy'>): Promise<{ uniforms: Record<string, THREE.IUniform>; textureMB: number }> {
  const h = quality.textureScale < 1 ? '_half' : '', dir = 'buildings/';
  const [albedo, normal, walls, rooms, macro, slabs] = await Promise.all([
    assets.texture(`${dir}albedo${h}.ktx2`, { srgb: true, repeat: true }), assets.texture(`${dir}normal${h}.ktx2`, { repeat: true }), assets.texture(`${dir}walls${h}.ktx2`, { srgb: true, repeat: true }),
    assets.texture(`${dir}rooms${h}.ktx2`, { srgb: true, repeat: true }), assets.texture(`${dir}macro.ktx2`, { repeat: true }), assets.bytes(`${dir}slabs.bin.gz`)]);
  albedo.anisotropy = walls.anisotropy = quality.anisotropy; normal.anisotropy = Math.max(1, quality.anisotropy / 2); rooms.anisotropy = 2;
  const uses = new Float32Array(USE_NAMES.length * 8); writeUses(uses, 15);
  const uniforms = {
    uBAlbedo: { value: albedo }, uBNormal: { value: normal }, uBWalls: { value: walls }, uBMacro: { value: macro }, uBLayout: { value: buildLayout(slabs) }, uBRooms: { value: rooms },
    uBMat: { value: materialUniform() }, uBGrid: { value: gridUniform() }, uBUse: { value: uses }, uBFacade: { value: facadeUniform() },
  };
  return { uniforms, textureMB: [albedo, normal, walls, macro, rooms].reduce((s, t) => s + (t as THREE.CompressedTexture).mipmaps!.reduce((a, l) => a + (l.data as ArrayBufferView).byteLength, 0), 512 * 1024 * 4) / 1e6 };
}

export async function createBuildingMaterial(assets: AssetLoader, quality: Pick<QualitySettings, 'textureScale' | 'anisotropy'>): Promise<BuildingMaterials> {
  const { uniforms, textureMB } = await load(assets, quality);
  const depth = new THREE.MeshDepthMaterial(); depth.name = 'buildings-depth'; depth.onBeforeCompile = decode; depth.customProgramCacheKey = () => 'buildings-depth';
  return {
    opaque: make('opaque', uniforms), glass: make('glass', uniforms), depth, uniforms, textureMB, setHour: (h) => writeUses(uniforms.uBUse.value as Float32Array, h),
    fading: () => { const fade = { value: 1 }; return { opaque: make('opaque', uniforms, { fade }), glass: make('glass', uniforms, { fade }), fade }; },
  };
}

/** For viewers that hand over plain attributes: position, normal, uv in metres and em (four bytes as 0…1). Returns the material for an id or a name of materials.json. */
export async function createViewerMaterials(assets: AssetLoader): Promise<Record<string | number, THREE.Material>> {
  const { uniforms } = await load(assets, { textureScale: 1, anisotropy: 8 }), opaque = make('opaque', uniforms, { plain: true }), glass = make('glass', uniforms, { plain: true });
  return Object.fromEntries(MATERIALS.flatMap((m) => [[m.id, isGlass(m.id) ? glass : opaque], [m.name, isGlass(m.id) ? glass : opaque]]));
}
