import * as THREE from 'three';
import { drop, setAnisotropy, slim } from '../../core/slim.ts';
import type { AssetLoader, QualitySettings } from '../../core/types.ts';
import { injectCore } from '../../render/shaderCore.ts';
import { CLEAR_FRAGMENT, CLEAR_VERTEX } from './clear.glsl.ts';
import { FACADE_MIRROR, facadeUniform } from './facade.glsl.ts';
import { EM_SHARED, G } from '../../render/globals.ts';
import { DECODE, SASH_READ } from './format.ts';
import { GLASS_END, GLASS_MIRROR, GLASS_NORMAL, GLASS_PARS, GLASS_SUN, GLASS_VARYINGS } from './glass.glsl.ts';
import { AMBIENT, type Look, OPAQUE_MAIN, OPAQUE_MATTE, OPAQUE_SUN, OPAQUE_VIS, opaqueEnd, opaquePars, opaqueVaryings, SUNNY, TABLE_PARS, tableRead } from './opaque.glsl.ts';
import { SIMPLE_FRAGMENT, SIMPLE_VERTEX } from './simple.glsl.ts';
import { COUNT, isClear, isGlass, isSpecial, isWater, LAYER, MATERIALS, MEAN, MEAN_COLOUR, simpleData, tableData } from './table.ts';
import { USE_NAMES, writeUses } from './uses.ts';
import { WATER_END, WATER_MAIN, WATER_MIRROR, WATER_MOVE, WATER_PARS } from './water.glsl.ts';

/**
 * The long programs; the look comes from the material id of each vertex (table.ts, uses.ts). Geometry must use the vertex format of format.ts.
 * near: nearest level of detail; glass; far: the other levels; special: materials for which isSpecial() holds, near the visitor; house: stand-ins near the visitor. This is also the order in which they are made.
 * One more, water, is only made when a fountain is near.
 */
export const LONG = ['near', 'glass', 'far', 'special', 'house'] as const;
export type Long = (typeof LONG)[number];
export type Longs = Record<Long, THREE.MeshStandardMaterial>;
/** The same looks laid over what is drawn already, for a change of detail; share: how much of them shows, 0…1. They run the programs of the others. */
export interface Veil extends Longs { simple: THREE.ShaderMaterial; share: number }
export interface BuildingMaterials extends Longs {
  /** One short program for everything (simple.glsl.ts): all there is on small devices, elsewhere what the campus begins with, and the stand-ins farther away. */ simple: THREE.ShaderMaterial;
  veil(): Veil;
  /** Nearest level of a fountain, in place of glass (water.glsl.ts). */ water: THREE.MeshStandardMaterial;
  /** Panes without a room behind them, for every class of device (clear.glsl.ts); reach: metres up to which they are drawn. */ clear: THREE.ShaderMaterial; reach: { value: number };
  depth: THREE.MeshDepthMaterial; /** For the middle level. */ depthMid: THREE.MeshDepthMaterial;
  /** Call when the clock moves: decides which rooms have their lights on. */ setHour(hour: number): void;
  uniforms: Record<string, THREE.IUniform>;
  /** Approximate video memory of all textures, MB. */ readonly textureMB: number;
  /** Fetch what this class of device needs and has not got yet. */ fetch(q: Wanted): Promise<void>;
  /** Fetch the full-size textures; until then they are at half size. */ refine(): Promise<void>;
  /** After a change to a smaller class of device: let go of what the short program does without, take the smaller files again. */ trim(q: Wanted): Promise<void>;
  /** Sharpness at a flat angle, when the class of device changes. */ sharpen(renderer: THREE.WebGLRenderer, anisotropy: number): void;
}
/** lean: without what only the long programs look at, relief and rooms; it can follow while the visitor is on the campus. */
export type Wanted = Pick<QualitySettings, 'anisotropy'> & Partial<Pick<QualitySettings, 'tier'>> & { lean?: boolean };

const WALLS = 7, MOSAIC: Record<number, number[]> = { [LAYER.grey]: [0.62, 0.625, 0.625], [LAYER.flow]: [0.57, 0.573, 0.57], [LAYER.dark]: [1.137, 1.089, 1.01], [LAYER.veil]: [0.83, 0.8, 0.763], [LAYER.pink]: [0.928, 0.748, 0.693], [LAYER.peach]: [1.078, 0.92, 0.877], [LAYER.white]: [1.16, 1.123, 1.058] };
/** [x, y, width - 1, height - 1, class | mirrored << 2 | three random bits << 3, random byte], in cells. */
type Slab = readonly [number, number, number, number, number, number];
/** The seven walls of slabs.bin.gz (tools/buildings/textures/layout.py); without the file: blocks of 16 × 8 cells. */
function slabs(buf: ArrayBuffer | null): Slab[][] {
  if (!buf) return Array.from({ length: WALLS }, () => Array.from({ length: 1024 }, (_, i): Slab => [(i & 31) * 16, (i >> 5) * 8, 15, 7, 0, 100 + ((i * 37) & 63)]));
  const head = [...new Uint32Array(buf, 0, WALLS)], d = new DataView(buf); let o = WALLS * 4 - 8; if (head.reduce((a, b) => a + b, 0) * 8 + WALLS * 4 !== buf.byteLength) throw new Error('slabs.bin.gz does not belong to this program');
  return head.map((n) => Array.from({ length: n }, (): Slab => { o += 8; return [d.getUint16(o, true), d.getUint8(o + 2), d.getUint8(o + 3), d.getUint8(o + 4), d.getUint8(o + 5), d.getUint8(o + 6)]; }));
}
/** How one slab of wall p looks: colour and power, place on the sheet, sheet, cut (2 × 2), random numbers. Same rules as kind(), slab() and bake() in layout.py. */
function lookOf([, , , , c, r1]: Slab, p: number): number[] {
  const L = LAYER, cls = c & 3, r2 = c >> 3, k: number = p === 6 ? (cls === 3 ? (r2 < 3 ? L.peach : L.pink) : cls === 2 ? (r2 < 4 ? L.veil : L.dark) : cls === 1 ? (r2 < 3 ? L.grey : L.flow) : L.white) : p === 5 ? (cls === 3 ? (r2 < 3 ? L.peach : L.white) : cls === 0 && r2 > 6 ? L.gold : cls) : p === 4 ? (cls === 2 ? L.peach : cls === 1 && r2 < 1 ? L.dark : cls) : p === 2 ? L.flow : p === 3 || cls === 3 ? (r2 < (p === 3 ? 2 : 3) ? L.peach : L.pink) : cls === 0 && r2 > 5 ? L.gold : cls;
  const pink = k === L.pink || k === L.peach, grey = k === L.grey || k === L.dark, one = [1, 1, 1], b = r2 / 7, lo = pink ? [1.01, 0.99, 0.97] : [0.985, 1, 1.02], hi = pink ? [1, 0.955, 0.88] : [1.005, 0.997, 0.97];
  const f = p === 0 ? (k === L.pink ? [1.27, 1.32, 1.45] : k === L.peach ? [1.05, 0.87, 0.86] : one) : p === 1 ? (pink ? [1.2, 1.17, 1.22] : grey ? [0.97, 1, 1.06] : [1.02, 1, 1.05]) : p === 6 ? MOSAIC[k] ?? one : p === 5 ? (pink ? [0.98, 1.03, 1.06] : grey ? [0.93, 0.97, 1] : [0.985, 1, 1.01]) : p === 4 ? (k === L.grey ? (r2 === 1 ? [0.78, 0.79, 0.8] : [1.17, 1.165, 1.175]) : k === L.dark ? [1.04, 1.04, 1.04] : k === L.pink ? [1.24, 1.05, 1.06] : k === L.peach ? [1.05, 0.97, 1] : [1, 1, 1.02]) : one;
  const power = 2 ** ((r1 / 255 - 0.5) * [0.55, 0.8, 0.45, 0.6, 0.8, 0.4, 0.5, 0.6][k] * (p === 0 ? 0.8 : p > 3 ? 0.6 : 1)), s = (p === 2 ? 0.5 : p === 3 ? 0.7 : 1) / 1.28, m = c & 4 ? -s : s, g = (((r1 * 13 + r2) & 15) / 7.5 - 1) * (p === 2 ? 0.9 : p === 3 ? 0.35 : 1), cs = Math.cos(g), sn = Math.sin(g);
  return [...f.map((v, i) => v * (lo[i] + (hi[i] - lo[i]) * b) * 160), power * 160, (r1 * 97 + r2 * 41) & 255, -(r1 * 57 + r2 * 113) & 255, k, r1, ...[m * cs, s * sn, m * sn, -s * cs].map((v) => v * 160 + 128), (r1 * 73 + r2 * 19) & 255, (r1 * 151 + r2 * 83) & 255, (r1 * 41 + r2 * 7) & 255, r2].map(Math.round);
}
/**
 * The slab lists as a texture of whole numbers, 512 wide. Rows 0…1791: seven walls of 256 rows, one texel per cell: place in the slab (5 + 4 bits), size of the slab - 1 (5 + 4 bits), number
 * of the slab (3 + 3 + 8 bits). Below: four texels per slab, see lookOf(). The seventh wall, a mosaic, repeats after 54 × 27 cells.
 */
export function buildLayout(buf: ArrayBuffer | null): THREE.DataTexture {
  const walls = slabs(buf), rows = WALLS * 256 + Math.ceil(walls.reduce((a, w) => a + w.length, 0) / 128), out = new Uint8Array(512 * rows * 4); let s = 0;
  walls.forEach((wall, p) => { const [nx, ny] = p === 6 ? [54, 27] : [512, 256]; for (const slab of wall) {
    const [x, y, w, h] = slab; out.set(lookOf(slab, p), (WALLS * 256 * 512 + s * 4) * 4);
    for (let j = 0; j <= h; j++) for (let i = 0; i <= w; i++) { const q = ((((y + j) % ny) + p * 256) * 512 + ((x + i) % nx)) * 4; out[q] = i | (s & 7) << 5; out[q + 1] = w | ((s >> 3) & 7) << 5; out[q + 2] = j | h << 4; out[q + 3] = s >> 6; }
    s++;
  } });
  const t = new THREE.DataTexture(out, 512, rows, THREE.RGBAIntegerFormat, THREE.UnsignedByteType); t.internalFormat = 'RGBA8UI'; t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t;
}

/** The looks of all materials (table.ts). */
function table(): THREE.DataTexture { const t = new THREE.DataTexture(tableData(), 4, COUNT * 2, THREE.RGBAIntegerFormat, THREE.UnsignedIntType); t.internalFormat = 'RGBA32UI'; t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t; }

/** Vertex stage: unpack the 24-byte vertex; with B_PLAIN read position, normal, uv (metres) and em (0…1) as the kit's viewer supplies them. */
const VERTEX = /* glsl */ `
	#ifdef B_PLAIN
		vec3 bN = normalize( normal ); vec4 bE = floor( em * 255.0 + 0.5 );
		#ifdef B_GLASS
			vBUv = vec4( uv, bE.y < 200.0 ? 3.0 : 4.5, 2.45 ); vBRoom = vec2( bE.y < 200.0 ? 4.2 : 7.3, bE.z ); vBPane = vec3( 0.5, 0.5, bE.w / 255.0 ); vBSash = uvec4( 0u ); vBEm = vec4( bE.x, bE.y < 120.0 ? floor( bE.y / 20.0 ) : bE.y < 140.0 ? 0.0 : bE.y < 200.0 ? 6.0 : floor( bE.y / 20.0 ), bE.z, bE.z ); vBT.xyz = bAxis( bN );
		#else
			vBUv = vec4( uv, 100.0, 1.0 ); vBEm = vec4( bE.x, ( bE.y - 128.0 ) / 128.0, bE.z / 255.0, bE.w / 255.0 ); vBT = vec3( 0.0 ); vBWall = vec3( 0.0 );
		#endif
	#else
		vec3 bN = bNormal(); float bAux = floor( fUv.z / 256.0 );
		#ifdef B_GLASS
			vBUv = vec4( fUv.x / 512.0 - 64.0, fUv.y / 512.0 - 32.0, floor( fUv.w / 256.0 ) / 16.0, mod( fUv.w, 256.0 ) / 16.0 ); vBRoom = vec2( mod( fUv.z, 256.0 ) / 8.0, floor( bAux / 16.0 ) );
			vBPane = vec3( mod( bAux, 4.0 ) / 3.0, mod( floor( bAux / 4.0 ), 4.0 ) / 3.0, floor( fEm.y / 16.0 ) / 15.0 ); vBEm = vec4( fEm.x, mod( fEm.y, 16.0 ), fEm.zw ); vBT.xyz = bAxis( bN );
			float bK; vec4 bG; vec3 bC; bool bS = bSash( fEm.x, vBRoom.y, floor( fUv.w / 256.0 ), bK, bG, bC ); vBSash = uvec4( packHalf2x16( bG.xy ), packHalf2x16( bG.zw ), packHalf2x16( bC.rg ), packHalf2x16( vec2( bC.b, bS ? 1.0 : 0.0 ) ) );
			if ( bS ) { vBEm.x = bK; vBUv.z = floor( vBUv.z ); vBRoom.y = 0.0; }
		#else
			float bU = fUv.x + mod( fUv.z, 256.0 ) * 65536.0; vBUv = vec4( bU / 512.0 - 16384.0, fUv.y / 512.0 - 32.0, 100.0, 1.0 ); if ( fUv.w > 0.0 ) vBUv.z = bPosition().y - ( fUv.w / 128.0 - 128.0 );
			vBEm = vec4( fEm.x, ( fEm.y - 128.0 ) / 128.0, fEm.z / 255.0, mod( fEm.w, 32.0 ) / 31.0 );
			float bA = mod( bAux, 128.0 ) * 0.049087385, bW = floor( fEm.w / 32.0 ); vec3 bT = bAxis( bN ); bT = bT * cos( bA ) + cross( bN, bT ) * sin( bA ); vBT = ( viewMatrix * vec4( bT, 0.0 ) ).xyz; if ( bU + fUv.y < 0.5 ) { vec3 bP = bPosition(); vBUv.xy = vec2( dot( bP, bT ), dot( bP, cross( bN, bT ) ) - ( bN.y > 0.3 ? 2048.0 : 0.0 ) ); }   // on roofs far below 0, where the shader looks for eaves
			#ifdef B_HOUSE
			vBFac = vec4( 0.0 );
			if ( bW > 6.5 && abs( bN.y ) < 0.3 ) { bW = 0.0; vBFac = vec4( bAux, mod( fUv.w, 256.0 ), floor( fUv.w / 256.0 ) * 32.0, floor( fEm.z / 16.0 ) * 32.0 ) / 32.0; vBUv.z = vBUv.y + mod( fEm.w, 32.0 ) * 0.25 - 2.0; vBEm.w = 1.0; vBT = ( viewMatrix * vec4( bAxis( bN ), 0.0 ) ).xyz; vBEm.z = mod( fEm.z, 16.0 ) / 15.0; }
			#endif
			if ( bW > 6.5 ) { bW = 0.0; vBEm.y = ( exp2( vBEm.y * 1.3 ) - 1.0 ) / 0.22; }   // a roof of the massing: its tint reaches farther
			vec2 bF = bW < 2.5 ? bT.xz : bW < 4.5 ? bN.xz : cross( bN, bT ).xz; vBWall.xy = bW < 0.5 ? vec2( 0.0 ) : bF * ( mod( bW, 2.0 ) > 0.5 ? 1.0 : - 1.0 ) / max( length( bF ), 1e-3 ); vBUv.w = bW < 0.5 ? 1.0 : smoothstep( -0.01, 0.06, dot( vBWall.xy, uEmSunDir.xz ) );
		#endif
	#endif
	{
		vec3 bP = bPosition(); float bY = bP.y - textureLod( uEmBounceTex, ( bP.xz - uEmBounceBox.xy ) * uEmBounceBox.zw, 0.0 ).a * uEmVisGround.y - uEmVisGround.x;
		#ifdef B_GLASS
			vBT.w = bSunny( bP, bY, bN, bN.xz );
		#else
			vBWall.z = bSunny( bP, bY, bN, dot( vBWall.xy, vBWall.xy ) > 0.1 ? vBWall.xy : bN.xz );
		#endif
	}
	vec3 objectNormal = bN;
`;
const PLAIN_DECODE = 'attribute vec4 em;\nvec3 bPosition() { return position; }\nvec3 bAxis( vec3 n ) { return abs( n.y ) > 0.985 ? vec3( 1.0, 0.0, 0.0 ) : normalize( vec3( n.z, 0.0, - n.x ) ); }\n';
/**
 * Near the visitor the middle level throws the shadows on the finest one. Its flat faces have no joints, pads and falls and lie a finger's breadth higher here and there: decks and roofs were flecked with
 * their own shadow. In the shadow map they lie this much lower (metres). Walls and parapets keep their height; larger differences are taken away by the packer (settle() in tools/buildings/pack/lids.mjs).
 */
const SUNK = 0.12;
const depthOf = (name: string, more = ''): THREE.MeshDepthMaterial => { const m = new THREE.MeshDepthMaterial(); m.name = name; m.customProgramCacheKey = () => name; m.onBeforeCompile = (shader) => { shader.vertexShader = DECODE + shader.vertexShader.replace('#include <begin_vertex>', `vec3 transformed = bPosition();${more}`); }; return m; };

/**
 * emSunShadow() of the core with a different guard against self-shadowing: every tap is compared with the plane of the surface instead of lifting the whole
 * point 1.6 texels off it. Texels measure 2–8 cm, so lifting lit the undersides of eaves and drew speckled lines along mouldings.
 * At the border of two maps both are read and pass softly into each other. A lot for every pixel, which the temporal resolve was to smooth, left a mesh of
 * flickering dots wherever the maps disagree (the far one knows no eaves): seen from the air, along every shadow on a roof.
 */
const SHADOW = /* glsl */ `
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
	float bRead( int i, vec3 c, vec3 n ) {
		float lit = 1.0; mat3 M = mat3( uEmCascade[ i ] ); vec3 g = M * n, a = vec3( M[ 0 ].x, M[ 1 ].x, M[ 2 ].x ), b = vec3( M[ 0 ].z, M[ 1 ].z, M[ 2 ].z ); float bb = dot( b, b ); vec2 size = vec2( uEmCascadeFit[ i ].z ), slope = g.xy * ( bb / ( dot( a, a ) * max( - g.z, 0.16 * sqrt( bb ) ) ) );
		c.z += uEmCascadeFit[ i ].x * 0.4 - dot( abs( slope ), 1.0 / size ) * 0.9;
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
		return lit;
	}
	float bSunShadow( vec3 wp, vec3 n ) {
		float lit = 0.0, left = 1.0;
		for ( int k = 0; k < NUM_DIR_LIGHT_SHADOWS; k ++ ) if ( left > 0.0 ) {
			vec3 c = ( uEmCascade[ k ] * vec4( wp + n * ( k > 1 ? 0.55 : 0.0 ), 1.0 ) ).xyz; vec2 d = abs( c.xy - 0.5 ); float rim = c.z > 1.0 ? 1.0 : clamp( max( d.x, d.y ) * 20.0 - 8.7, 0.0, 1.0 );
			if ( rim < 1.0 ) { lit += left * ( 1.0 - rim ) * bRead( k, c, n ); left *= rim; }
		}
		return lit + left;
	}
#endif
`;
/** emWeatherSurface() of the core with its noise from the map of blotches instead of computed. */
const WEATHER = /* glsl */ `
	void bWeather( inout vec3 albedo, inout float rough, inout float metal, vec3 wp, vec3 nW, vec4 vis ) {
		float open = emOpen( vis ) * emNoGlass( wp ), wet = uEmWeather.x * mix( 0.45, 1.0, smoothstep( - 0.1, 0.7, nW.y ) ) * mix( 0.35, 1.0, open ), s = uEmWeather.z;
		if ( wet > 0.001 ) { albedo *= 1.0 - 0.48 * wet * smoothstep( 0.35, 0.9, rough ) * ( 1.0 - metal ); rough = mix( rough, mix( 0.22, 0.42, rough ), wet ); albedo *= 1.0 - 0.36 * bPool; rough = mix( rough, 0.05, bPool ); }
		if ( s > 0.001 ) {
			// swept together in long soft drifts, thinner over warm rooms; what stands out of it, like the crowns of tiles, is seen first, and courses and laps show through; the butt edges of flat tiles, two centimetres high, are snowed under (bLie)
			float l = log2( max( bPx * 107.0, 1.0 ) ), n; vec4 z = textureLod( uBMacro, wp.xz * 0.21, l ), y = textureLod( uBMacro, nW.y > 0.98 ? wp.xz * mat2( 0.031, 0.013, - 0.013, 0.031 ) : vBUv.xy * vec2( 0.052, 0.017 ), max( l - 2.0, 0.0 ) ); n = 0.07 + 0.86 * z.b;
			float thin = ( 0.75 - 0.58 * s ) * smoothstep( 0.42, 0.92, y.b * 0.8 + z.b * 0.2 ), k = smoothstep( 0.0, 0.25, s * 1.35 * smoothstep( 0.25, 0.85, max( nW.y, bLie ) ) * open - n * 0.35 * ( 1.0 - s * 0.6 ) ) * ( 1.0 - bBare ) * ( 1.0 - max( bHigh * ( 0.75 - 0.5 * s + 0.35 * ( y.r - 0.5 ) ), thin ) );
			albedo = mix( albedo, vec3( 0.80, 0.83, 0.88 ) * ( ( 1.0 + ( y.r - 0.5 ) * 0.30 + ( z.r - 0.5 ) * 0.14 ) * mix( 1.0, bRow, 0.22 ) ), k ); rough = mix( rough, 0.72, k ); metal *= 1.0 - k; bWhite = k; bSun = mix( bSun, 1.0, 0.8 * k ); bAO = mix( bAO, 1.0, 0.5 * k );
		}
	}
`;
/** Lines of render/shaderCore.ts that buildings do differently: mirror image in the glass, sunlight on tiles and small faces, shadows that follow the slope of the surface, rain and snow. */
/** A stored normal more than 60 degrees away from its triangle is a mistake of the model (the under side of a tent with the normals of its top): there the triangle itself counts. */
const TRUE_SIDE = '\n{ vec3 bFace = cross( dFdx( vViewPosition ), dFdy( vViewPosition ) ); float bLen = length( bFace ); if ( dot( bFace, normal ) < 0.5 * bLen ) { normal = bFace / bLen; nonPerturbedNormal = normal; } }';
const CORE_MIRROR = 'iblRadiance = mix( emBounceRadiance( emWorldPos, emVisC ), iblRadiance, emOcc );', CORE_SUN = 'float emSun = emCloudShadow( emWorldPos );', CORE_SHADOW = 'emSunShadow( emWorldPos, emGeoN )', CORE_AMBIENT = 'emAmbientIrradiance( emWorldPos, emN, emVisC )', CORE_VIS = 'emVisCoeffs( emWorldPos + emGeoN * 0.6 )',
  CORE_WEATHER = 'emWeatherSurface( diffuseColor.rgb, roughnessFactor, metalnessFactor, EM_SNOW_AT, emGeoN, emVisC, EM_WET, EM_SNOW );';
/** Paste one of three's chunks (as patched by render/shaderCore.ts) with some lines replaced. */
function swap(fragment: string, chunk: string, lines: [from: string, to: string][], after = ''): string {
  let c = (THREE.ShaderChunk as unknown as Record<string, string>)[chunk];
  for (const [from, to] of lines) { if (!c.includes(from)) throw new Error(`buildings: shaderCore.ts no longer contains "${from}"`); c = c.replace(from, to); }
  return fragment.replace(`#include <${chunk}>`, `${c}\n${after}`);
}

/** The short program for small devices (simple.glsl.ts): one for everything. */
function short(uniforms: Record<string, THREE.IUniform>, looks: THREE.DataTexture): THREE.ShaderMaterial {
  const m = new THREE.ShaderMaterial({ name: 'buildings-simple', lights: true, blending: THREE.NoBlending, vertexShader: SIMPLE_VERTEX, fragmentShader: SIMPLE_FRAGMENT, uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.lights), ...G, ...uniforms, uBSimple: { value: looks } } });
  m.onBeforeCompile = (s) => { if (G.uEmMovers.value) { s.vertexShader = `#define EM_MOVERS\n${s.vertexShader}`; s.fragmentShader = `#define EM_MOVERS\n${s.fragmentShader}`; } };   // small devices: moving things have a shadow map of their own
  m.shadowSide = THREE.DoubleSide; return m;
}

/** See-through panes (clear.glsl.ts). What lies behind them is dimmed; the picture's own alpha stays as it is. */
function clear(reach: { value: number }, plain = false): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({ name: 'buildings-clear', vertexShader: CLEAR_VERTEX(plain), fragmentShader: CLEAR_FRAGMENT, uniforms: { ...G, uBReach: reach }, side: THREE.DoubleSide, transparent: true, depthWrite: false,
    blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
}

/** three.js makes one program for what is blended with the picture and one for what is not, though both are the same: with NoBlending instead of its usual value for solid things there is only one. The same corner may come out a hair's breadth off in another program, hence the offset. */
const over = <T extends THREE.Material>(m: T): T => Object.assign(m, { transparent: true, forceSinglePass: true, polygonOffset: true, polygonOffsetFactor: 0, polygonOffsetUnits: -4, blending: THREE.CustomBlending, blendSrc: THREE.ConstantAlphaFactor, blendDst: THREE.OneMinusConstantAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });

function make(kind: Look | 'glass' | 'water', uniforms: Record<string, THREE.IUniform>, plain = false): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, metalness: 0 }), glass = kind === 'glass', water = kind === 'water', name = `buildings-${kind}`; m.name = name; m.userData.em = glass || water ? { wet: 0, snow: 0 } : { wet: 1, snow: 1 };
  m.shadowSide = THREE.DoubleSide; // walls are single sheets: with back faces only, sunlight would pass through the sunny side of a building
  if (water) { m.transparent = true; m.side = THREE.DoubleSide; } else m.blending = THREE.NoBlending;
  m.onBeforeCompile = (shader) => {
    injectCore(shader, m); Object.assign(shader.uniforms, uniforms);
    const defs = '#undef FLAT_SHADED\n' /* three.js sets it by itself where a geometry has no attribute called normal; ours is aNrm */ + (glass ? '#define B_GLASS\n' : kind === 'house' ? '#define B_HOUSE\n' : '') + (plain ? '#define B_PLAIN\n' : ''), vary = glass ? GLASS_VARYINGS : opaqueVaryings(kind) + (water ? '' : TABLE_PARS);
    shader.vertexShader = defs + shader.vertexShader.replace('#include <begin_vertex>', (plain ? 'vec3 transformed = position;' : 'vec3 transformed = bPosition();') + (water && !plain ? WATER_MOVE : '')).replace('#include <common>', `#include <common>\n${EM_SHARED}\n${vary}uniform sampler2D uEmBounceTex, uEmSunMap;\n${SUNNY}${plain ? PLAIN_DECODE : DECODE + (glass ? SASH_READ : '')}`).replace('#include <beginnormal_vertex>', VERTEX + (glass || water ? '' : tableRead(kind)));
    let f = defs + shader.fragmentShader.replace('#include <map_fragment>', '').replace('#include <normal_fragment_begin>', `#include <normal_fragment_begin>${TRUE_SIDE}`).replace('#include <clipping_planes_pars_fragment>', `#include <clipping_planes_pars_fragment>\n${SHADOW}${AMBIENT}${glass ? GLASS_PARS : water ? WATER_PARS : opaquePars(kind) + WEATHER}`);
    f = f.replace('#include <normal_fragment_maps>', glass ? GLASS_NORMAL : water ? WATER_MAIN : OPAQUE_MAIN).replace('#include <aomap_fragment>', glass ? GLASS_END : water ? WATER_END : opaqueEnd(kind));
    if (!glass && !water) f = swap(f, 'lights_physical_fragment', [[CORE_VIS, OPAQUE_VIS], [CORE_WEATHER, 'bWeather( diffuseColor.rgb, roughnessFactor, metalnessFactor, emWorldPos, emGeoN, emVisC ); normal = normalize( mix( normal, nonPerturbedNormal, bWhite * 0.9 ) );']], OPAQUE_MATTE);
    f = swap(f, 'lights_fragment_begin', [...(water ? [] : [[CORE_SUN, glass ? GLASS_SUN : OPAQUE_SUN]]) as [string, string][], [CORE_SHADOW, 'bSunShadow( emWorldPos, emGeoN )']]); f = swap(f, 'lights_fragment_maps', [[CORE_AMBIENT, `bAmbient( emWorldPos, emN, emVisC, ${glass ? 'vBT.w' : 'vBWall.z'} )`], ...(glass ? [[CORE_MIRROR, GLASS_MIRROR]] : water ? [[CORE_MIRROR, WATER_MIRROR]] : kind === 'house' ? [[CORE_MIRROR, FACADE_MIRROR]] : []) as [string, string][]]);
    shader.fragmentShader = f;
  };
  const key = `${name}-${plain}-`, base = THREE.Material.prototype.customProgramCacheKey; m.customProgramCacheKey = function () { return key + base.call(this); };
  return m;
}
const longs = (uniforms: Record<string, THREE.IUniform>, plain = false): Longs => Object.fromEntries(LONG.map((k) => [k, make(k, uniforms, plain)])) as Longs;

type Slot = 'uBAlbedo' | 'uBNormal' | 'uBWalls' | 'uBRooms';
/** Uniform, name of the files, sRGB. `<name>_half.ktx2` has every level but the largest, `<name>_top.ktx2` the largest alone; `_mini` is a quarter of the size. */
const ARRAYS: [Slot, string, boolean][] = [['uBAlbedo', 'albedo', true], ['uBWalls', 'walls', true], ['uBNormal', 'normal', false], ['uBRooms', 'rooms', true]];
/** What the short program does without: relief, rooms, the slabs of the marble one by one. */
const SPARE = new Set(['uBNormal', 'uBRooms', 'uBLayout']), LATE = new Set(['uBNormal', 'uBRooms']), NONE = new Set<string>();

/** One pixel per layer in place of a file that cannot be had: the buildings then look painted, but they stand there. Colours are linear. */
function plain(colours: readonly (readonly number[])[], srgb: boolean): THREE.DataArrayTexture {
  const enc = (v: number) => Math.round(255 * (srgb ? (v < 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055) : v)), t = new THREE.DataArrayTexture(new Uint8Array(colours.flatMap(([r, g, b, a]) => [enc(r), enc(g), enc(b), Math.round((a ?? 1) * 255)])), 1, 1, colours.length);
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true; return t;
}
const PLAIN: Record<Slot, () => THREE.DataArrayTexture> = {
  uBAlbedo: () => plain(Object.values(LAYER).map((k) => MEAN_COLOUR[k] ?? [0, 0, 0].fill(MEAN[k] ?? 0.5)), true), uBNormal: () => plain(Array.from({ length: 6 }, () => [0.5, 0.5, 0.5, 0.5]), false),
  uBWalls: () => plain([[0.51, 0.505, 0.5], [0.5, 0.495, 0.49], [0.465, 0.475, 0.49], [0.475, 0.355, 0.29], [0.52, 0.5, 0.5], [0.5, 0.503, 0.507], [0.456, 0.409, 0.382]], true), uBRooms: () => plain(Array.from({ length: 16 }, () => [0.1, 0.09, 0.075]), true),
};
/** The largest level on top of the others. */
function join(top: THREE.CompressedArrayTexture, low: THREE.CompressedArrayTexture): THREE.CompressedArrayTexture | null {
  const { width, height, depth } = top.image; if (top.format !== low.format || low.image.width * 2 !== width || low.image.depth !== depth) return null;
  const t = new THREE.CompressedArrayTexture([top.mipmaps![0], ...low.mipmaps!] as THREE.CompressedTextureMipmap[], width, height, depth, top.format as THREE.CompressedPixelFormat, top.type); t.colorSpace = low.colorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
}
/** Sends a texture to the card layer by layer, one for each picture that is drawn meanwhile: all at once would hold up a picture. Nobody may be using it yet. */
async function send(renderer: THREE.WebGLRenderer, t: THREE.Texture): Promise<void> {
  const a = t as THREE.CompressedArrayTexture, n = (a.image as { depth?: number }).depth ?? 1; if (!a.isCompressedArrayTexture || a.format === (THREE.RGBAFormat as unknown) || n < 2) { slim(t); return; }
  a.mipmaps = a.mipmaps!.filter((m) => m.width > 3 && m.height > 3);   // one layer of a level under 4 × 4 is an error in browsers of 2021 (Chrome 98)
  a.source.dataReady = false; a.needsUpdate = true; renderer.initTexture(a); a.source.dataReady = true;   // room for it
  for (let i = 0; i < n; i++) { await new Promise((r) => setTimeout(r, 17)); a.addLayerUpdate(i); a.needsUpdate = true; renderer.initTexture(a); } drop(a);
}
const bytesOf = (t: THREE.Texture): number => (t.mipmaps?.length ? (t.mipmaps as { data?: ArrayBufferView }[]).reduce((a, l) => a + (l.data?.byteLength ?? 0), 0) : (t.image as { data?: ArrayBufferView }).data?.byteLength ?? 0);

/**
 * Half-size textures first, on the smallest devices a quarter and only what the short program needs. `refine` fetches the full size, one file after another, while the game runs.
 * A file that cannot be had (the loader has tried four times by then) is replaced by plain colours and asked for again after 5, 15 and 45 seconds. Once the graphics card has a
 * texture, its copy in memory goes.
 */
async function load(assets: AssetLoader, quality: Wanted, renderer?: THREE.WebGLRenderer): Promise<{ uniforms: Record<string, THREE.IUniform>; textureMB: () => number } & Pick<BuildingMaterials, 'fetch' | 'refine' | 'trim' | 'sharpen'>> {
  const dir = 'buildings/', uses = new Float32Array(USE_NAMES.length * 8), grey = new THREE.DataTexture(new Uint8Array([128, 128, 128, 128]), 1, 1); grey.needsUpdate = true; writeUses(uses, 15);
  const uniforms: Record<string, THREE.IUniform> = { uBMacro: { value: grey }, uBLayout: { value: grey }, uBTable: { value: table() }, uBUse: { value: uses }, uBFacade: { value: facadeUniform() } }, size = new Map<string, number>(), have = new Map<string, number>(); let sharp = quality.anisotropy, running = false;
  const flat = (u: string) => (u === 'uBRooms' ? Math.min(2, sharp) : u === 'uBNormal' ? Math.max(1, sharp / 2) : u === 'uBLayout' || u === 'uBMacro' ? 1 : sharp);
  const put = (u: string, t: THREE.Texture) => { const old = uniforms[u]?.value as THREE.Texture | undefined; size.set(u, size.get(t.uuid) ?? bytesOf(t)); size.delete(t.uuid); if (uniforms[u]) uniforms[u].value = t; else uniforms[u] = { value: t }; if (old && old !== t) old.dispose(); };
  /** Into the programs; while the campus is already to be seen, only once all of it is on the card. */
  const bring = async (u: string, t: THREE.Texture) => { t.anisotropy = flat(u); if (running && renderer) { size.set(t.uuid, bytesOf(t)); await send(renderer, t); } else slim(t); put(u, t); };
  /** rank: 1 a quarter of the size, 2 half, 3 all of it. */
  const need = async (u: string, rank: number, get: () => Promise<THREE.Texture>) => {
    if ((have.get(u) ?? 0) >= rank) return; have.set(u, rank); const once = async () => { const t = await get(); if (have.get(u) === rank) await bring(u, t); else t.dispose(); };
    try { await once(); return; } catch (e) { console.error('buildings:', e); }
    void (async () => { for (const s of [5, 15, 45]) { await new Promise((r) => setTimeout(r, s * 1000)); try { await once(); return; } catch { /* once more */ } } })();
  };
  const array = (name: string, srgb: boolean) => assets.texture(`${dir}${name}.ktx2`, { srgb, repeat: true }); for (const [u] of ARRAYS) put(u, PLAIN[u]());
  let asked = false; const fetch = async (q: Wanted) => {
    asked = false; const mini = q.tier === 'mini', short = mini || q.tier === 'low', not = short ? SPARE : q.lean ? LATE : NONE; if (!short && !have.has('uBLayout')) put('uBLayout', buildLayout(null));
    await Promise.all([...ARRAYS.filter(([u]) => !not.has(u)).map(([u, name, srgb]) => (mini && u === 'uBAlbedo' ? need(u, 1, () => array(`${name}_mini`, srgb)) : need(u, 2, () => array(`${name}_half`, srgb)))),
      need('uBMacro', mini ? 1 : 2, () => assets.texture(`${dir}macro${mini ? '_mini' : ''}.ktx2`, { repeat: true })), ...(short ? [] : [need('uBLayout', 2, async () => buildLayout(await assets.bytes(`${dir}slabs.bin.gz`)))])]);
  };
  await fetch(quality); running = true;
  const refine = async () => {
    if (asked) return; asked = true;
    for (const [u, name, srgb] of ARRAYS) if (have.get(u) !== 3) try {
      const top = (await array(`${name}_top`, srgb)) as THREE.CompressedArrayTexture, now = uniforms[u].value as THREE.CompressedArrayTexture, low = now.isCompressedArrayTexture ? await assets.whole(now) : null, t = low ? join(top, low) : null; if (!t) continue; have.set(u, 3); await bring(u, t);
      await new Promise((r) => setTimeout(r, 200)); // one upload per moment
    } catch (e) { console.warn(`buildings: ${name} stays at half size`, e); }
  };
  const trim = async (q: Wanted) => { asked = false; for (const u of SPARE) if (have.delete(u)) put(u, u === 'uBLayout' ? grey : PLAIN[u as Slot]()); for (const [u] of ARRAYS) if (have.get(u) === 3) have.delete(u); await fetch(q); };
  return { uniforms, textureMB: () => [...size.values()].reduce((a, b) => a + b, 0) / 1e6, fetch, refine, trim, sharpen: (renderer, n) => { sharp = n; for (const u of ['uBAlbedo', 'uBNormal', 'uBWalls', 'uBRooms']) setAnisotropy(renderer, uniforms[u].value as THREE.Texture, flat(u)); } };
}

export async function createBuildingMaterial(assets: AssetLoader, quality: Wanted, renderer?: THREE.WebGLRenderer): Promise<BuildingMaterials> {
  const { uniforms, textureMB, ...more } = await load(assets, quality, renderer);
  const reach = { value: 200 }, looks = new THREE.DataTexture(simpleData(), 6, COUNT, THREE.RGBAFormat, THREE.FloatType), depth = depthOf('buildings-depth'), depthMid = depthOf('buildings-depth-mid', ` transformed.y -= ${SUNK.toFixed(2)} * step( 0.975, bNormal().y );`); looks.needsUpdate = true;
  return {
    ...longs(uniforms), water: make('water', uniforms), simple: short(uniforms, looks), clear: clear(reach), reach, depth, depthMid, uniforms, get textureMB() { return textureMB(); }, ...more, setHour: (h) => writeUses(uniforms.uBUse.value as Float32Array, h),
    veil: () => { const m = { ...longs(uniforms), simple: short(uniforms, looks) }, all = Object.values(m).map(over); return { ...m, get share() { return all[0].blendAlpha; }, set share(v) { for (const a of all) a.blendAlpha = v; } }; },
  };
}

/** For viewers that hand over plain attributes: position, normal, uv in metres and em (four bytes as 0…1). Returns the material for an id or a name of materials.json. */
export async function createViewerMaterials(assets: AssetLoader): Promise<Record<string | number, THREE.Material>> {
  const { uniforms, refine } = await load(assets, { anisotropy: 8 }); await refine(); const M = { ...longs(uniforms, true), water: make('water', uniforms, true), clear: clear({ value: 1e4 }, true) }, pick = (id: number) => (isClear(id) ? M.clear : isGlass(id) ? M.glass : isWater(id) ? M.water : isSpecial(id) ? M.special : M.near);
  return Object.fromEntries(MATERIALS.flatMap((m) => [[m.id, pick(m.id)], [m.name, pick(m.id)]]));
}
