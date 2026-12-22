import * as THREE from 'three';
import type { AssetLoader, QualitySettings } from '../../core/types.ts';
import { injectCore } from '../../render/shaderCore.ts';
import { FACADE_MIRROR, facadeUniform } from './facade.glsl.ts';
import { DECODE } from './format.ts';
import { GLASS_END, GLASS_MIRROR, GLASS_NORMAL, GLASS_PARS, GLASS_SUN, GLASS_VARYINGS } from './glass.glsl.ts';
import { type Look, OPAQUE_MAIN, OPAQUE_MATTE, OPAQUE_SUN, OPAQUE_VIS, opaqueEnd, opaquePars, opaqueVaryings } from './opaque.glsl.ts';
import { gridUniform, isGlass, isSpecial, LAYER, materialUniform, MATERIALS, MEAN, MEAN_COLOUR } from './table.ts';
import { USE_NAMES, writeUses } from './uses.ts';

/**
 * All buildings are drawn with four materials; the look comes from the material id of each vertex (table.ts, uses.ts). Geometry must use the vertex format of format.ts.
 * near: nearest level of detail; special: materials for which isSpecial() holds, near the visitor; far: everything else; glass.
 */
export type Set4 = Record<Look | 'glass', THREE.MeshStandardMaterial>;
export interface BuildingMaterials extends Set4 {
  /** Further ones that show only a share of their pixels: fade 0…1, negative = the complementary pixels. */
  fading(): Set4 & { fade: { value: number } };
  depth: THREE.MeshDepthMaterial;
  /** Call when the clock moves: decides which rooms have their lights on. */ setHour(hour: number): void;
  uniforms: Record<string, THREE.IUniform>;
  /** Approximate video memory of all textures, MB. */ readonly textureMB: number;
  /** Fetch the full-size textures; until then they are at half size. */ refine(): Promise<void>;
}

/** [x, y, width - 1, height - 1, class | mirrored << 2 | three random bits << 3, random byte], in cells. */
type Slab = readonly [number, number, number, number, number, number];
/** The five walls of slabs.bin.gz (tools/buildings/textures/layout.py); without the file: blocks of 16 × 8 cells. */
function slabs(buf: ArrayBuffer | null): Slab[][] {
  if (!buf) return Array.from({ length: 5 }, () => Array.from({ length: 1024 }, (_, i): Slab => [(i & 31) * 16, (i >> 5) * 8, 15, 7, 0, 100 + ((i * 37) & 63)]));
  const head = [...new Uint32Array(buf, 0, 5)], d = new DataView(buf); let o = 12; if (head.reduce((a, b) => a + b, 0) * 8 + 20 !== buf.byteLength) throw new Error('slabs.bin.gz does not belong to this program');
  return head.map((n) => Array.from({ length: n }, (): Slab => { o += 8; return [d.getUint16(o, true), d.getUint8(o + 2), d.getUint8(o + 3), d.getUint8(o + 4), d.getUint8(o + 5), d.getUint8(o + 6)]; }));
}
/** How one slab of wall p looks: colour and power, place on the sheet, sheet, cut (2 × 2), random numbers. Same rules as kind(), slab() and bake() in layout.py. */
function lookOf([, , , , c, r1]: Slab, p: number): number[] {
  const L = LAYER, cls = c & 3, r2 = c >> 3, k: number = p === 5 ? (cls === 3 ? (r2 < 3 ? L.peach : L.white) : cls === 0 && r2 > 6 ? L.gold : cls) : p === 4 ? (cls === 2 ? L.peach : cls === 1 && r2 < 3 ? L.dark : cls) : p === 2 ? L.flow : p === 3 || cls === 3 ? (r2 < (p === 3 ? 2 : 3) ? L.peach : L.pink) : cls === 0 && r2 > 5 ? L.gold : cls;
  const pink = k === L.pink || k === L.peach, grey = k === L.grey || k === L.dark, one = [1, 1, 1], b = r2 / 7, lo = pink ? [1.01, 0.99, 0.97] : [0.985, 1, 1.02], hi = pink ? [1, 0.955, 0.88] : [1.005, 0.997, 0.97];
  const f = p === 0 ? (k === L.pink ? [1.29, 1.26, 1.34] : k === L.peach ? [1.05, 0.84, 0.82] : one) : p === 1 ? (pink ? [1.05, 1.06, 1.17] : grey ? [0.97, 1, 1.06] : one) : p === 5 ? (pink ? [0.98, 1.03, 1.06] : grey ? [0.93, 0.97, 1] : [0.985, 1, 1.01]) : p === 4 ? (grey ? [0.86, 0.86, 0.86] : k === L.pink ? [1.12, 1.06, 1.16] : [1, 1, 1.04]) : one;
  const power = 2 ** ((r1 / 255 - 0.5) * [0.55, 0.8, 0.45, 0.6, 0.8, 0.4, 0.5][k] * (p === 0 ? 0.8 : p > 3 ? 0.6 : 1)), s = (p === 2 ? 0.5 : p === 3 ? 0.7 : 1) / 1.28, m = c & 4 ? -s : s, g = (((r1 * 13 + r2) & 15) / 7.5 - 1) * (p === 2 ? 0.9 : p === 3 ? 0.35 : 1), cs = Math.cos(g), sn = Math.sin(g);
  return [...f.map((v, i) => v * (lo[i] + (hi[i] - lo[i]) * b) * 160), power * 160, (r1 * 97 + r2 * 41) & 255, -(r1 * 57 + r2 * 113) & 255, k, r1, ...[m * cs, s * sn, m * sn, -s * cs].map((v) => v * 160 + 128), (r1 * 73 + r2 * 19) & 255, (r1 * 151 + r2 * 83) & 255, (r1 * 41 + r2 * 7) & 255, r2].map(Math.round);
}
/**
 * The slab lists as a texture of whole numbers, 512 wide. Rows 0…1535: six walls of 256 rows, one texel per cell: place in the slab (5 + 4 bits), size of the slab - 1 (5 + 4 bits), number
 * of the slab (3 + 3 + 8 bits). Below: four texels per slab, see lookOf(). The sixth wall has the slabs of the second in other stones.
 */
export function buildLayout(buf: ArrayBuffer | null): THREE.DataTexture {
  const walls = slabs(buf); walls.push(walls[1]); const rows = 1536 + Math.ceil(walls.reduce((a, w) => a + w.length, 0) / 128), out = new Uint8Array(512 * rows * 4); let s = 0;
  walls.forEach((wall, p) => { for (const slab of wall) {
    const [x, y, w, h] = slab; out.set(lookOf(slab, p), (1536 * 512 + s * 4) * 4);
    for (let j = 0; j <= h; j++) for (let i = 0; i <= w; i++) { const q = ((((y + j) & 255) + p * 256) * 512 + ((x + i) & 511)) * 4; out[q] = i | (s & 7) << 5; out[q + 1] = w | ((s >> 3) & 7) << 5; out[q + 2] = j | h << 4; out[q + 3] = s >> 6; }
    s++;
  } });
  const t = new THREE.DataTexture(out, 512, rows, THREE.RGBAIntegerFormat, THREE.UnsignedByteType); t.internalFormat = 'RGBA8UI'; t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t;
}

/** Vertex stage: unpack the 24-byte vertex; with B_PLAIN read position, normal, uv (metres) and em (0…1) as the kit's viewer supplies them. */
const VERTEX = /* glsl */ `
	#ifdef B_PLAIN
		vec3 bN = normalize( normal ); vec4 bE = floor( em * 255.0 + 0.5 );
		#ifdef B_GLASS
			vBUv = vec4( uv, 3.0, 2.45 ); vBRoom = vec2( 4.2, bE.z ); vBPane = vec3( 0.5, 0.5, bE.w / 255.0 ); vBEm = vec4( bE.x, bE.y < 120.0 ? floor( bE.y / 20.0 ) : bE.y < 140.0 ? 0.0 : 6.0, bE.z, bE.z ); vBT = bAxis( bN );
		#else
			vBUv = vec4( uv, 100.0, 1.0 ); vBEm = vec4( bE.x, ( bE.y - 128.0 ) / 128.0, bE.z / 255.0, bE.w / 255.0 ); vBT = vec3( 0.0 ); vBWall = vec2( 0.0 );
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
			#ifdef B_FAR
			vBFac = vec4( 0.0 );
			if ( bW > 6.5 ) {
				bW = 0.0; if ( abs( bN.y ) < 0.3 ) { vBFac = vec4( bAux, mod( aUv.w, 256.0 ), floor( aUv.w / 256.0 ) * 32.0, floor( aEm.z / 16.0 ) * 32.0 ) / 32.0; vBUv.z = vBUv.y + mod( aEm.w, 32.0 ) * 0.25 - 2.0; vBEm.w = 1.0; vBT = ( viewMatrix * vec4( bAxis( bN ), 0.0 ) ).xyz; vBEm.z = mod( aEm.z, 16.0 ) / 15.0; }
				else vBEm.y = ( exp2( vBEm.y * 1.3 ) - 1.0 ) / 0.22;
			}
			#endif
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
	float bSunShadow( vec3 wp, vec3 n ) {
		#define B_CASCADE( k ) if ( off ) { i = k; c = ( directionalShadowMatrix[ k ] * vec4( wp + n * ( k > 1 ? 0.55 : 0.0 ), 1.0 ) ).xyz; off = max( abs( c.x - 0.5 ), abs( c.y - 0.5 ) ) > edge || c.z > 1.0; }
		float edge = 0.485 - 0.05 * interleavedGradientNoise( gl_FragCoord.xy ), lit = 1.0; vec3 c = vec3( 0.0 ); int i = 0; bool off = true;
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
		mat3 M = mat3( directionalShadowMatrix[ i ] ); vec3 g = M * n, a = vec3( M[ 0 ].x, M[ 1 ].x, M[ 2 ].x ), b = vec3( M[ 0 ].z, M[ 1 ].z, M[ 2 ].z ); float bb = dot( b, b ); vec2 size = directionalLightShadows[ i ].shadowMapSize, slope = g.xy * ( bb / ( dot( a, a ) * max( - g.z, 0.16 * sqrt( bb ) ) ) );
		c.z += directionalLightShadows[ i ].shadowBias * 0.4 - dot( abs( slope ), 1.0 / size ) * 0.9;
		// emTap() of the core: 1, 4 or 9 reads
		vec2 u = c.xy * size + 0.5, t = floor( u ), f = u - t; float z0 = c.z - dot( c.xy, slope );
		#if EM_SHADOW_TAPS <= 1
			#define B_READ( k ) textureLod( directionalShadowMap[ k ], c, 0.0 )
		#elif EM_SHADOW_TAPS < 9
			vec2 w = 1.0 + 2.0 * f, v = 4.0 - w, p = ( t - 1.5 + ( 2.0 - f ) / v ) / size, q = ( t + 0.5 + f / w ) / size; vec4 X = vec4( p.x, q.x, p.x, q.x ), Y = vec4( p.yy, q.yy ), Z = z0 + X * slope.x + Y * slope.y, K = vec4( v.x, w.x, v.x, w.x ) * vec4( v.yy, w.yy ) / 16.0;
			#define B_TAP( k, e ) textureLod( directionalShadowMap[ k ], vec3( X.e, Y.e, Z.e ), 0.0 )
			#define B_READ( k ) dot( K, vec4( B_TAP( k, x ), B_TAP( k, y ), B_TAP( k, z ), B_TAP( k, w ) ) )
		#else
			vec2 v = 4.0 - 3.0 * f, w = 1.0 + 3.0 * f, p = ( t - 2.5 + ( 3.0 - 2.0 * f ) / v ) / size, o = ( t - 0.5 + ( 3.0 + f ) / 7.0 ) / size, q = ( t + 1.5 + f / w ) / size; vec3 X = vec3( p.x, o.x, q.x ), Y = vec3( p.y, o.y, q.y ), KX = vec3( v.x, 7.0, w.x ) / 144.0, KY = vec3( v.y, 7.0, w.y );
			#define B_TAP( k, e, r ) textureLod( directionalShadowMap[ k ], vec3( X.e, Y.r, z0 + X.e * slope.x + Y.r * slope.y ), 0.0 )
			#define B_ROW( k, r ) dot( KX, vec3( B_TAP( k, x, r ), B_TAP( k, y, r ), B_TAP( k, z, r ) ) )
			#define B_READ( k ) dot( KY, vec3( B_ROW( k, x ), B_ROW( k, y ), B_ROW( k, z ) ) )
		#endif
		if ( ! off ) {
			if ( i == 0 ) lit = B_READ( 0 );
			#if NUM_DIR_LIGHT_SHADOWS > 1
				else if ( i == 1 ) lit = B_READ( 1 );
			#endif
			#if NUM_DIR_LIGHT_SHADOWS > 2
				else if ( i == 2 ) lit = B_READ( 2 );
			#endif
			#if NUM_DIR_LIGHT_SHADOWS > 3
				else lit = B_READ( 3 );
			#endif
		}
		return lit;
	}
#endif
`;
/** emWeatherSurface() of the core with its noise from the map of blotches instead of computed. */
const WEATHER = /* glsl */ `
	void bWeather( inout vec3 albedo, inout float rough, inout float metal, vec3 wp, vec3 nW, vec4 vis ) {
		float open = emOpen( vis ), wet = uEmWeather.x * mix( 0.45, 1.0, smoothstep( - 0.1, 0.7, nW.y ) ) * mix( 0.35, 1.0, open ), s = uEmWeather.z;
		if ( wet > 0.001 ) { albedo *= 1.0 - 0.48 * wet * smoothstep( 0.35, 0.9, rough ) * ( 1.0 - metal ); rough = mix( rough, mix( 0.22, 0.42, rough ), wet ); }
		if ( s > 0.001 ) {
			float n = 0.07 + 0.86 * textureLod( uBMacro, wp.xz * 0.21, log2( max( bPx * 107.0, 1.0 ) ) ).b, k = smoothstep( 0.0, 0.25, s * 1.35 * smoothstep( 0.25, 0.85, nW.y ) * open - n * 0.35 * ( 1.0 - s * 0.6 ) );
			albedo = mix( albedo, vec3( 0.86, 0.89, 0.94 ), k ); rough = mix( rough, 0.72, k ); metal *= 1.0 - k;
		}
	}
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
/** Lines of render/shaderCore.ts that buildings do differently: mirror image in the glass, sunlight on tiles and small faces, shadows that follow the slope of the surface, rain and snow. */
const CORE_MIRROR = 'iblRadiance = mix( emBounceRadiance( emWorldPos, emVisC ), iblRadiance, emOcc );', CORE_SUN = 'float emSun = emCloudShadow( emWorldPos );', CORE_SHADOW = 'emSunShadow( emWorldPos, emGeoN )', CORE_AMBIENT = 'emAmbientIrradiance( emWorldPos, emN, emVisC )', CORE_VIS = 'emVisCoeffs( emWorldPos + emGeoN * 0.6 )',
  CORE_WEATHER = 'emWeatherSurface( diffuseColor.rgb, roughnessFactor, metalnessFactor, emWorldPos, emGeoN, emVisC, EM_WET, EM_SNOW );';
/** Paste one of three's chunks (as patched by render/shaderCore.ts) with some lines replaced. */
function swap(fragment: string, chunk: string, lines: [from: string, to: string][], after = ''): string {
  let c = (THREE.ShaderChunk as unknown as Record<string, string>)[chunk];
  for (const [from, to] of lines) { if (!c.includes(from)) throw new Error(`buildings: shaderCore.ts no longer contains "${from}"`); c = c.replace(from, to); }
  return fragment.replace(`#include <${chunk}>`, `${c}\n${after}`);
}

interface Variant { fade?: { value: number }; plain?: boolean }
function make(kind: Look | 'glass', uniforms: Record<string, THREE.IUniform>, v: Variant = {}): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, metalness: 0 }), glass = kind === 'glass', name = `buildings-${kind}${v.fade ? '-fade' : ''}`; m.name = name; m.userData.em = glass ? { wet: 0, snow: 0 } : { wet: 1, snow: 1 };
  m.shadowSide = THREE.DoubleSide; // walls are single sheets: with back faces only, sunlight would pass through the sunny side of a building
  m.onBeforeCompile = (shader) => {
    injectCore(shader, m); Object.assign(shader.uniforms, uniforms, kind === 'far' ? { uBMat: uniforms.uBMatFar } : null, v.fade ? { uBFade: v.fade } : null);
    const defs = (glass ? '#define B_GLASS\n' : kind === 'far' ? '#define B_FAR\n' : '') + (v.plain ? '#define B_PLAIN\n' : ''), vary = glass ? GLASS_VARYINGS : opaqueVaryings(kind);
    shader.vertexShader = defs + shader.vertexShader.replace('#include <begin_vertex>', v.plain ? 'vec3 transformed = position;' : 'vec3 transformed = bPosition();').replace('#include <common>', `#include <common>\nuniform vec3 uEmSunDir;\n${vary}${v.plain ? PLAIN_DECODE : DECODE}`).replace('#include <beginnormal_vertex>', VERTEX);
    let f = defs + shader.fragmentShader.replace('#include <map_fragment>', v.fade ? FADE : '').replace('#include <clipping_planes_pars_fragment>', `#include <clipping_planes_pars_fragment>\n${v.fade ? 'uniform float uBFade;\n' : ''}${SHADOW}${AMBIENT}${glass ? GLASS_PARS : opaquePars(kind) + WEATHER}`);
    f = f.replace('#include <normal_fragment_maps>', glass ? GLASS_NORMAL : OPAQUE_MAIN).replace('#include <aomap_fragment>', glass ? GLASS_END : opaqueEnd(kind));
    if (!glass) f = swap(f, 'lights_physical_fragment', [[CORE_VIS, OPAQUE_VIS], [CORE_WEATHER, 'bWeather( diffuseColor.rgb, roughnessFactor, metalnessFactor, emWorldPos, emGeoN, emVisC );']], OPAQUE_MATTE);
    f = swap(f, 'lights_fragment_begin', [[CORE_SUN, glass ? GLASS_SUN : OPAQUE_SUN], [CORE_SHADOW, 'bSunShadow( emWorldPos, emGeoN )']]); f = swap(f, 'lights_fragment_maps', [[CORE_AMBIENT, 'bAmbient( emWorldPos, emN, emVisC )'], ...(glass ? [[CORE_MIRROR, GLASS_MIRROR]] : kind === 'far' ? [[CORE_MIRROR, FACADE_MIRROR]] : []) as [string, string][]]);
    shader.fragmentShader = f;
  };
  const key = `${name}-${!!v.plain}-`, base = THREE.Material.prototype.customProgramCacheKey; m.customProgramCacheKey = function () { return key + base.call(this); };
  return m;
}
const LOOKS = ['near', 'special', 'far', 'glass'] as const;
const four = (uniforms: Record<string, THREE.IUniform>, v?: Variant): Set4 => Object.fromEntries(LOOKS.map((k) => [k, make(k, uniforms, v)])) as Set4;

type Slot = 'uBAlbedo' | 'uBNormal' | 'uBWalls' | 'uBRooms';
/** Uniform, name of the files, sRGB. `<name>_half.ktx2` has every level but the largest, `<name>_top.ktx2` the largest alone. */
const ARRAYS: [Slot, string, boolean][] = [['uBAlbedo', 'albedo', true], ['uBWalls', 'walls', true], ['uBNormal', 'normal', false], ['uBRooms', 'rooms', true]];

/** One pixel per layer in place of a file that cannot be had: the buildings then look painted, but they stand there. Colours are linear. */
function plain(colours: readonly (readonly number[])[], srgb: boolean): THREE.DataArrayTexture {
  const enc = (v: number) => Math.round(255 * (srgb ? (v < 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055) : v)), t = new THREE.DataArrayTexture(new Uint8Array(colours.flatMap(([r, g, b, a]) => [enc(r), enc(g), enc(b), Math.round((a ?? 1) * 255)])), 1, 1, colours.length);
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true; return t;
}
const PLAIN: Record<Slot, () => THREE.DataArrayTexture> = {
  uBAlbedo: () => plain(Object.values(LAYER).map((k) => MEAN_COLOUR[k] ?? [0, 0, 0].fill(MEAN[k] ?? 0.5)), true), uBNormal: () => plain(Array.from({ length: 7 }, () => [0.5, 0.5, 0.5, 0.5]), false),
  uBWalls: () => plain([[0.51, 0.505, 0.5], [0.5, 0.495, 0.49], [0.465, 0.475, 0.49], [0.475, 0.355, 0.29], [0.52, 0.5, 0.5], [0.5, 0.503, 0.507]], true), uBRooms: () => plain(Array.from({ length: 16 }, () => [0.1, 0.09, 0.075]), true),
};
/** The largest level on top of the others. */
function join(top: THREE.CompressedArrayTexture, low: THREE.CompressedArrayTexture): THREE.CompressedArrayTexture | null {
  const { width, height, depth } = top.image; if (top.format !== low.format || low.image.width * 2 !== width || low.image.depth !== depth) return null;
  const t = new THREE.CompressedArrayTexture([top.mipmaps![0], ...low.mipmaps!] as THREE.CompressedTextureMipmap[], width, height, depth, top.format as THREE.CompressedPixelFormat, top.type); t.colorSpace = low.colorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
}
const bytesOf = (t: THREE.Texture): number => (t.mipmaps as { data?: ArrayBufferView }[] | undefined)?.reduce((a, l) => a + (l.data?.byteLength ?? 0), 0) ?? 0;

/**
 * Half-size textures first. `refine` fetches the full size, one file after another, while the game runs. A file that cannot be had (the loader has tried
 * four times by then) is replaced by plain colours and asked for again after 5, 15 and 45 seconds.
 */
async function load(assets: AssetLoader, quality: Pick<QualitySettings, 'anisotropy'>): Promise<{ uniforms: Record<string, THREE.IUniform>; textureMB: () => number; refine: () => Promise<void> }> {
  const dir = 'buildings/', uses = new Float32Array(USE_NAMES.length * 8), grey = new THREE.DataTexture(new Uint8Array([128, 128, 128, 128]), 1, 1); grey.needsUpdate = true; writeUses(uses, 15);
  const uniforms: Record<string, THREE.IUniform> = { uBMacro: { value: grey }, uBLayout: { value: buildLayout(null) }, uBMat: { value: materialUniform() }, uBMatFar: { value: materialUniform(true) }, uBGrid: { value: gridUniform() }, uBUse: { value: uses }, uBFacade: { value: facadeUniform() } }, size = new Map<string, number>();
  const put = (u: string, t: THREE.Texture) => {
    const old = uniforms[u]?.value as THREE.Texture | undefined; t.anisotropy = u === 'uBRooms' ? 2 : u === 'uBNormal' ? Math.max(1, quality.anisotropy / 2) : u === 'uBLayout' || u === 'uBMacro' ? 1 : quality.anisotropy;
    size.set(u, bytesOf(t)); if (uniforms[u]) uniforms[u].value = t; else uniforms[u] = { value: t }; if (old && old !== t) old.dispose();
  };
  const need = async (u: string, get: () => Promise<THREE.Texture>) => {
    try { put(u, await get()); return; } catch (e) { console.error('buildings:', e); }
    void (async () => { for (const s of [5, 15, 45]) { await new Promise((r) => setTimeout(r, s * 1000)); try { put(u, await get()); return; } catch { /* once more */ } } })();
  };
  const array = (name: string, srgb: boolean) => assets.texture(`${dir}${name}.ktx2`, { srgb, repeat: true }); for (const [u] of ARRAYS) put(u, PLAIN[u]());
  await Promise.all([...ARRAYS.map(([u, name, srgb]) => need(u, () => array(`${name}_half`, srgb))), need('uBMacro', () => assets.texture(`${dir}macro.ktx2`, { repeat: true })), need('uBLayout', async () => buildLayout(await assets.bytes(`${dir}slabs.bin.gz`)))]);
  let asked = false; const refine = async () => {
    if (asked) return; asked = true;
    for (const [u, name, srgb] of ARRAYS) try {
      const top = (await array(`${name}_top`, srgb)) as THREE.CompressedArrayTexture, low = uniforms[u].value as THREE.CompressedArrayTexture, t = low.isCompressedArrayTexture ? join(top, low) : null; if (!t) continue; put(u, t);
      t.onUpdate = () => { for (const l of t.mipmaps!) (l as { data: unknown }).data = null; }; await new Promise((r) => setTimeout(r, 200)); // the card has it now; one upload per moment
    } catch (e) { console.warn(`buildings: ${name} stays at half size`, e); }
  };
  return { uniforms, textureMB: () => [...size.values()].reduce((a, b) => a + b, 512 * 1616 * 4) / 1e6, refine };
}

export async function createBuildingMaterial(assets: AssetLoader, quality: Pick<QualitySettings, 'anisotropy'>): Promise<BuildingMaterials> {
  const { uniforms, textureMB, refine } = await load(assets, quality);
  const depth = new THREE.MeshDepthMaterial(); depth.name = 'buildings-depth'; depth.onBeforeCompile = decode; depth.customProgramCacheKey = () => 'buildings-depth';
  return {
    ...four(uniforms), depth, uniforms, get textureMB() { return textureMB(); }, refine, setHour: (h) => writeUses(uniforms.uBUse.value as Float32Array, h),
    fading: () => { const fade = { value: 1 }; return { ...four(uniforms, { fade }), fade }; },
  };
}

/** For viewers that hand over plain attributes: position, normal, uv in metres and em (four bytes as 0…1). Returns the material for an id or a name of materials.json. */
export async function createViewerMaterials(assets: AssetLoader): Promise<Record<string | number, THREE.Material>> {
  const { uniforms, refine } = await load(assets, { anisotropy: 8 }); await refine(); const M = four(uniforms, { plain: true }), pick = (id: number) => (isGlass(id) ? M.glass : isSpecial(id) ? M.special : M.near);
  return Object.fromEntries(MATERIALS.flatMap((m) => [[m.id, pick(m.id)], [m.name, pick(m.id)]]));
}
