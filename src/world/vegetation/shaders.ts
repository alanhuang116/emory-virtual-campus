import * as THREE from 'three';
import { EM_LENS, EM_PARS, EM_SHARED, G } from '../../render/globals.ts';
import { DAY } from './day.ts';
import { SWAY_GLSL } from './sway.ts';

/**
 * All plants are drawn from data textures: an instance is a group of 16 leaf cards or 16 wood segments of one plant, and the
 * vertex shader fetches the rest. That puts every species and every detail level of the near field into one draw per pass.
 *
 *   tGeo    RGBA32UI  two texels per record (card or segment), written by tools/vegetation/build.mjs and data.ts
 *   tTree   RGBA32UI  one texel per plant, 16 bytes, written and read by plants.ts as well (pack, read):
 *                     x, z in 1/16 m from (-1700, -2300) | y in 1/128 m from -120, yaw in 1/256 turn, model | scale xz and scale y in 8/4095, crown base / height in 1/255 (0 = as grown) | seed, leaf scale in 1/128, crowding in 1/255
 *   tModel  RGBA32F   per model: E, Y, H, R | species, kind, height of the crown base, trunk diameter | place and size of the view from above, see far.ts
 *   tSpec   RGBA32F   per species, rewritten when the season changes (season.ts)
 *   tTile   RGBA32F   per leaf tile: u, v, du, layer | size, mean luminance, cover, fine | mean rgb
 */
export const GEO_W = 2048, TREE_W = 1024, SMALL = 1.7, /** where shrubs change to fewer cards, relative to the distance where trees change from twigs to boughs */ FEW_AT = 0.42;
/** Empty rim of the distance pictures. */
export const PAD = 1.03;

export const COMMON = /* glsl */ `
precision highp usampler2D; precision highp sampler2DArray;
uniform highp usampler2D tGeo, tTree; uniform highp sampler2D tModel, tSpec, tTile;
uniform vec4 uEye;  // the player's camera (also while drawing shadows), w = size of a pixel at one metre
uniform vec4 uLod;  // detail → bough distance and band, bough → impostor distance and band
#define TAU 6.2831853
#define FEW_AT ${FEW_AT}
${SWAY_GLSL}
struct Plant { vec3 pos; vec3 sc; float leaf, seed, crowd, c, s, H, yb, yt, k0, k1; int model, sp; vec4 m0, m1; } P;

void loadPlant( int id ) {
	uvec4 t = texelFetch( tTree, ivec2( id & ${TREE_W - 1}, id >> ${Math.log2(TREE_W)} ), 0 ); P.pos = vec3( uvec3( t.x & 65535u, t.y & 65535u, t.x >> 16 ) ) * vec3( 0.0625, 0.0078125, 0.0625 ) - vec3( 1700.0, 120.0, 2300.0 );
	float yaw = float( ( t.y >> 16 ) & 255u ) * ( TAU / 256.0 ), low = float( t.z >> 24 ); P.model = int( t.y >> 24 ); P.c = cos( yaw ); P.s = sin( yaw ); P.sc = vec3( uvec3( t.z & 4095u, ( t.z >> 12 ) & 4095u, t.z & 4095u ) ) * ( 8.0 / 4095.0 );
	P.seed = ( float( t.w & 65535u ) + 0.5 ) / 65536.0; P.leaf = float( ( t.w >> 16 ) & 255u ) / 128.0; P.crowd = float( t.w >> 24 ) / 255.0;
	P.m0 = texelFetch( tModel, ivec2( 0, P.model ), 0 ); P.m1 = texelFetch( tModel, ivec2( 1, P.model ), 0 ); P.sp = int( P.m1.x ); P.H = P.m0.z * P.sc.y;
	// the crown starts where it was measured on this very tree: the bare trunk grows, the crown gives way (or the other way round)
	P.yb = P.m1.z; P.yt = low < 0.5 ? P.yb : low / 255.0 * P.m0.z; P.k0 = P.yt / max( P.yb, 0.01 ); P.k1 = ( P.m0.z - P.yt ) / max( P.m0.z - P.yb, 0.01 );
}
vec3 turn( vec3 v ) { return vec3( P.c * v.x + P.s * v.z, v.y, P.c * v.z - P.s * v.x ); }
float lift( float y ) { return y < P.yb ? y * P.k0 : P.yt + ( y - P.yb ) * P.k1; }
/** Model space to world axes, relative to the foot. */
vec3 onTrunk( vec3 p ) { return turn( vec3( p.x, lift( p.y ), p.z ) * P.sc ); }
/** The same for boughs and leaves: what hangs below the crown base moves with it, only the trunk is drawn out. */
vec3 place( vec3 p ) { return turn( vec3( p.x, p.y < P.yb ? P.yt + ( p.y - P.yb ) * min( P.k0, 1.0 ) : lift( p.y ), p.z ) * P.sc ); }
/** Either of the two. */
vec3 along( vec3 p, bool trunk ) { float h = p.y - P.yb; return turn( vec3( p.x, h < 0.0 ? ( trunk ? p.y * P.k0 : P.yt + h * min( P.k0, 1.0 ) ) : P.yt + h * P.k1, p.z ) * P.sc ); }
vec3 scaleAt( float y ) { return P.sc * vec3( 1.0, clamp( y < P.yb ? min( P.k0, 1.0 ) : P.k1, 0.65, 1.5 ), 1.0 ); }
vec3 octDecode( uint v ) { vec2 f = vec2( float( v & 255u ), float( ( v >> 8 ) & 255u ) ) / 127.5 - 1.0; vec3 n = vec3( f.x, 1.0 - abs( f.x ) - abs( f.y ), f.y ); float t = max( - n.y, 0.0 ); n.x += n.x >= 0.0 ? - t : t; n.z += n.z >= 0.0 ? - t : t; return normalize( n ); }
vec3 unpackPos( uint xy, uint z ) { return vec3( ( float( xy & 65535u ) / 65535.0 - 0.5 ) * 2.0 * P.m0.x, float( xy >> 16 ) / 65535.0 * P.m0.y - 1.0, ( float( z ) / 65535.0 - 0.5 ) * 2.0 * P.m0.x ); }
/** Where the crown base was measured nothing hangs far below it. The distance pictures are the same for all trees, so they always leave it out. */
#ifdef BAKE
	#define CROWN_CUT ( P.m1.y < 0.5 )
#else
	#define CROWN_CUT ( P.m1.y < 0.5 && P.k0 != 1.0 )
#endif
float hash1( float x ) { return fract( sin( x * 91.3458 ) * 47453.5453 ); }
/** Random number 0 … 1 of this plant and of its branch number n. Made of integers: the passes must agree on it to the last bit, or a card that only one of them draws leaves a black hole. */
float chance( uint n, uint salt ) { uint h = n * 374761393u + uint( P.seed * 65536.0 ) * 668265263u + salt * 2654435761u; h = ( h ^ ( h >> 13 ) ) * 1274126177u; h = ( h ^ ( h >> 15 ) ) * 2246822519u; h ^= h >> 16; return float( h & 65535u ) / 65536.0; }

/** Four of them at once. */
vec4 chances( uvec4 n, uvec4 salt ) { uvec4 h = n * 374761393u + uint( P.seed * 65536.0 ) * 668265263u + salt * 2654435761u; h = ( h ^ ( h >> 13 ) ) * 1274126177u; h = ( h ^ ( h >> 15 ) ) * 2246822519u; h ^= h >> 16; return vec4( h & 65535u ) / 65536.0; }
/** Of the plant itself: tint, brightness, place in the order in which far trees are left out (rankOf in plants.ts). */
#define SELF chances( uvec4( 0u ), uvec4( 31u, 77u, 91u, 0u ) )

/** Amplitude of the sway at a point given relative to the foot of its plant, see sway.ts. */
float swing( vec3 p ) { float h = clamp( p.y / max( P.H, 0.1 ), 0.0, 1.0 ); return min( length( p.xz ) * 0.030, 0.26 ) + h * h * P.H * 0.011; }

vec3 flowerTint( int sp, float seed ) { vec4 a = texelFetch( tSpec, ivec2( 8, sp ), 0 ), b = texelFetch( tSpec, ivec2( 9, sp ), 0 ), c = texelFetch( tSpec, ivec2( 10, sp ), 0 ); float s = fract( seed * 13.7 ); return s < a.w ? a.rgb : s < b.w ? b.rgb : c.rgb; }
/** Distance that decides bough or picture; small plants switch earlier. Same rule in vegetation.ts. */
uniform float uWide; float farness() { return distance( P.pos + vec3( 0.0, P.H * 0.5, 0.0 ), uEye.xyz ) * ( P.m1.y < 0.5 ? clamp( 8.0 / max( P.m0.w * P.sc.x, P.H * 0.36 ), 1.0 / uWide, 1.0 ) : ${SMALL.toFixed(1)} ); }

/** 1 where no baked sky visibility exists, so that a crowded plant has to darken itself. */
float unbaked( vec3 wp ) { vec2 q = ( wp.xz - uEmBounceBox.xy ) * uEmBounceBox.zw, e = min( q, 1.0 - q ); return uEmVisGround.w < 0.5 ? 1.0 : 1.0 - smoothstep( 0.0, 0.02, min( e.x, e.y ) ); }
/** How much of the sky a point at relative height y keeps between crowded neighbours. */
float deepness( vec3 wp, float y ) { return mix( 1.0, mix( 0.30, 1.0, smoothstep( 0.05, 0.95, y ) ), P.crowd * unbaked( wp ) ); }

/** Way from a point in the crown (relative to its foot) along the sun until it has left the crown: from there on others may cast their shadow on it, its own shade is baked. */
float wayOut( vec3 p ) { float h = max( P.H - P.yt * P.sc.y, 0.2 ) * 0.5; vec3 k = 1.0 / ( vec3( P.m0.w * P.sc.x, h, P.m0.w * P.sc.x ) * 1.12 ), q = vec3( p.x, p.y - P.H + h, p.z ) * k, l = uEmSunDir * k; float c = dot( l, l ), b = dot( q, l ), d = b * b - c * ( dot( q, q ) - 1.0 ); return d <= 0.0 ? 0.3 : max( ( sqrt( d ) - b ) / c, 0.0 ) + 0.4; }
/** The same point moved outside: the baked sky visibility holds the crown as well, and its shade must not count twice. */
vec3 outside( vec3 p, vec3 bent ) { float a = P.yt * P.sc.y, h = max( P.H - a, 0.2 ) * 0.5; vec3 k = vec3( P.m0.w * P.sc.x, h, P.m0.w * P.sc.x ) + 0.01, q = ( p - vec3( 0.0, a + h, 0.0 ) ) / k; float l = length( q ); vec3 o = l > 0.05 ? q / l : bent; o = normalize( o + bent * 0.6 ); return vec3( 0.0, a + h, 0.0 ) + o * ( k * max( l, 1.0 ) + 1.6 ); }

/** Season state of a plant: leaf colour now, and how many of its leaves are on the tree. r = random number of the branch, open = 0 deep in the crown … 1 outside. */
struct Leaves { vec3 green; vec3 turned; float k; float st; float amount; float bloom; } S;
/** Leaves turn branch by branch: soft noise in the crown, set before loadSeason where colour is wanted. Below 0: every bough for itself. */
float branch = - 1.0;
void loadSeason( float r, float open ) {
	vec4 a = texelFetch( tSpec, ivec2( 0, P.sp ), 0 ), A = texelFetch( tSpec, ivec2( 1, P.sp ), 0 ), B = texelFetch( tSpec, ivec2( 2, P.sp ), 0 ), C = texelFetch( tSpec, ivec2( 3, P.sp ), 0 ), d = texelFetch( tSpec, ivec2( 4, P.sp ), 0 );
	vec4 self = SELF; float s1 = P.seed, s2 = self.x, s3 = self.y, st = A.w * ( 0.24 + 1.06 * s2 ), on = min( A.w * 2.0, 1.0 ); S.st = st; st += ( ( r - 0.5 ) * 0.26 + ( open - 0.55 ) * 0.42 ) * on; float b = branch < 0.0 ? r : mix( r, clamp( branch * 1.5 - 0.25, 0.0, 1.0 ), 0.68 );
	S.k = smoothstep( 0.34, 0.80, st + ( b - r ) * 0.26 * on ); float h = clamp( s1 + ( b - 0.5 ) * 0.35, 0.0, 1.0 ) * 2.0; S.turned = ( h < 1.0 ? mix( A.rgb, B.rgb, h ) : mix( B.rgb, C.rgb, h - 1.0 ) ) * ( 0.85 + 0.3 * s3 ); S.turned = mix( S.turned, vec3( 0.215, 0.150, 0.085 ), uEmSeason.w * 0.9 );
	S.green = a.rgb * ( 0.86 + 0.28 * s3 ) * vec3( 0.93 + 0.16 * s2, 1.0, 1.0 ); S.amount = a.w * ( 1.0 - C.w * smoothstep( 0.72, 1.35, st ) ); S.bloom = d.x;
}
`;

/**
 * One card of leaves, as the body of main(): first whether it is there at all, then, in CARD, where its corner lies. No function with returns in the middle, the compiler copies everything at each of them.
 * `cut`: only the outline, for the depth before the colour and (uCast = 1) for the shadow maps.
 */
const CARD_HEAD = /* glsl */ `
	loadPlant( int( aInst.x ) ); vec2 q = vec2( gl_VertexID & 1, ( gl_VertexID >> 1 ) & 1 ); int rec = int( aInst.y ) + ( gl_VertexID >> 2 ); ivec2 g = ivec2( ( rec << 1 ) & ${GEO_W - 1}, rec >> ${Math.log2(GEO_W) - 1} ); uvec4 a = texelFetch( tGeo, g, 0 ), b = texelFetch( tGeo, g + ivec2( 1, 0 ), 0 );
	uint fl = b.x >> 24; bool twig = ( fl & 4u ) != 0u, tree = P.m1.y < 0.5; float size = float( ( a.y >> 16 ) & 255u ) * ( 4.0 / 255.0 ); vec3 p = unpackPos( a.x, a.y & 65535u ), foot = place( p );
	// which detail level is this card, and how much of it shows here
	float away = distance( P.pos + ( twig ? place( unpackPos( b.y, b.z & 65535u ) ) : foot ), uEye.xyz ), lod = smoothstep( 0.0, 1.0, tree ? ( away - uLod.x ) / uLod.y + 1.0 : ( away / FEW_AT - uLod.x ) / ( 1.6 * uLod.y ) + 1.0 );
	#ifdef BAKE
		if ( ! tree ) lod = 0.0;
	#endif
	bool coarse = tree ? ! twig : ( fl & 8u ) != 0u; if ( uCast > 0.5 ) lod = 1.0; float lo = coarse ? 1.0 - lod : 0.0, hi = coarse ? 1.0 : 1.0 - lod;
	#ifndef BAKE
		if ( uCast < 0.5 ) hi = min( hi, 1.0 - smoothstep( uLod.z - uLod.w * 0.5, uLod.z, farness() ) ); // the picture is there before the leaves go
	#endif
	bool shown = size > 0.0 && hi > lo && ! ( CROWN_CUT && p.y < P.yb * 0.72 );
`;
const CARD = /* glsl */ `
		uint nth = a.y >> 24; float rnd = float( nth ) / 255.0, out1 = float( a.w >> 24 ) / 255.0, open = 0.975 * out1 + 0.35 * clamp( p.y / P.m0.z, 0.0, 1.0 ), mass = max( smoothstep( 8.0, 60.0, away ), 0.6 ) * ( twig ? 0.7 : 1.0 ); if ( ! tree ) mass = 0.55 + 0.45 * mass; // the twigs of a shrub hold leaves of all directions
		#ifdef BRANCHES
			branch = grain( ( p.xz + p.y * vec2( 0.7, - 0.6 ) ) * 0.42 + P.seed * 61.0 );
		#endif
		loadSeason( rnd, open ); vec4 luck = chances( uvec4( nth, nth, twig ? b.w & 255u : nth, 0u ), uvec4( 3u, 5u, 7u, 0u ) ); bool bare = luck.x >= S.amount, few = S.bloom < 0.15;
		// single large flowers (magnolia) sit at the ends of outer branches: the bough decides, and near by its end twig carries the same flower
		bool bloom = ! bare && ( few ? tree && ( ! twig || ( b.w & 256u ) != 0u ) && luck.z < S.bloom * 1.8 * smoothstep( 0.35, 0.75, open ) : luck.y < S.bloom );
		vec4 tiles = texelFetch( tSpec, ivec2( bare ? 6 : bloom ? 7 : 5, P.sp ), 0 ); vec2 pair = twig || ! tree ? tiles.xy : tiles.zw; int tile = int( ( fl & 1u ) != 0u ? pair.y : pair.x ); vec4 e = texelFetch( tTile, ivec2( 0, max( tile, 0 ) ), 0 ), e1 = texelFetch( tTile, ivec2( 1, max( tile, 0 ) ), 0 );
		vec3 sc = scaleAt( p.y ), is = 1.0 / sc, d = turn( normalize( octDecode( a.z ) * sc ) ), n = turn( octDecode( a.z >> 16 ) * is ); n = normalize( n - d * dot( n, d ) ); float s = size * P.leaf, near = 1.0 - smoothstep( 2.5, 7.0, away ); vec3 at = P.pos + foot;
		#ifdef BAKE
			vec3 view = uView;
		#else
			vec3 view = uCast > 0.5 ? castFrom( at ) : normalize( cameraPosition - ( at + d * s * 0.5 ) );
		#endif
		// turn part of the way toward the viewer, smoothly through the edge-on position (beyond 9 m at once, there nobody sees it), and drop what is still seen edge-on. The twig pivots on its foot and stays on its bough.
		// Farther away the whole twig lies down in the plane of the picture: a leaf spray seen at a slant is only a smear there. The small dense twigs of shrubs smear sooner.
		float soft = 1.0 - smoothstep( 2.2, 9.0, away ), flat1 = ( 1.0 - uCast ) * ( tree ? 1.0 - soft : smoothstep( 0.25, 1.25, away ) ); d = normalize( d - view * dot( d, view ) * ( 1.0 - uCast ) * mix( tree ? 0.45 : 0.0, 0.72, flat1 ) + 1e-5 );
		vec3 grown = n, f = view - d * dot( view, d ); f /= max( length( f ), 1e-3 ); float fd = dot( f, n ); n = normalize( n + f * ( fd * ( uCast > 0.5 || ! tree ? uTurn : mix( 2.2, uTurn, flat1 ) ) + clamp( fd * 8.0 / max( soft, 1e-3 ), - 1.0, 1.0 ) * 2.2 * flat1 ) ); float face = dot( n, view );
		vec3 side = cross( d, n ); float fr = rnd * 40.0 + P.seed * 17.0, flap = q.y * s * uEmWind.z * ( 0.5 + uEmWind.w ) * near, amp = swing( foot ); vec2 flip = vec2( ( fl & 2u ) != 0u ? 1.0 - q.x : q.x, 1.0 - q.y );
		vec3 wp = at + d * s * ( q.y - 0.02 ) + side * s * ( q.x - 0.5 ) + n * ( sin( uEmTime * 5.7 + fr + q.x * 2.0 ) * 0.045 * flap ) + side * ( sin( uEmTime * 4.3 + fr * 1.7 ) * 0.03 * flap ); wp += emSway( wp, uEmTime ) * amp;
		vUv = e.xy + flip * e.z; vCut = vec4( e.w + 0.45 * e1.w, lo, hi, smoothstep( tree ? mix( 0.20, 0.10, flat1 ) : 0.18, tree ? mix( 0.50, 0.34, flat1 ) : 0.46, abs( face ) ) * ( bare ? 1.0 + 0.24 * mass : tree ? 1.0 + 1.2 * ( 1.0 - smoothstep( 0.35, 0.90, open ) ) * S.amount * ( 1.0 - e1.w ) : 1.0 ) ); /* deep in the crown the leaves close */ if ( tile >= 0 ) gl_Position = projectionMatrix * ( viewMatrix * vec4( wp, 1.0 ) );
`;

const NOISE = /* glsl */ `
#define BIAS - 0.9 // the temporal filter resolves what a single frame cannot, so stay one mip sharper
// Leaves have an edge at every distance; needles and bare twigs are thinner than a texel and make a veil (fraction of vCut.x: 0 … 0.45).
#define CUT( n ) mix( 0.36 + 0.28 * n, 0.05 + 0.84 * fract( n * 5.31 + 0.17 ), fract( vCut.x ) * 2.2222 )
uniform float uPhase; // moves every frame: the temporal filter turns dither into soft edges
float veil() { vec3 q = fract( vec3( gl_FragCoord.xyx ) * 0.1031 ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.x + q.y ) * q.z + uPhase ); } // no grid, unlike interleaved gradient noise
`;

/** Guards: a colour that is no number, infinite or negative would spread through the glow and the temporal filter; a dot product may round to a little more than 1. */
export const GUARD = `
#define SANE( c ) clamp( c, vec3( 0.0 ), vec3( 8.0 ) )
#define GRAZING( d ) clamp( 1.0 - ( d ), 0.0, 1.0 )
#define HALFWAY( l, v ) normalize( ( l ) + ( v ) + vec3( 0.0, 1e-4, 0.0 ) )
`;
export const HEAD = (extra = '') => `#define EM_CORE\n${GUARD}${extra}\n`;
/** Shared values and functions for materials that are drawn with the visitor's lens only: it comes from the shared block, so three.js need not set it for every program. */
export const LENS_PARS = EM_SHARED + EM_LENS + EM_PARS;

/** The shadow maps one after the other as emSunShadow has them, but beyond the last one the share of the sun that the corners have found in the map of the campus. */
const SUN = /* glsl */ `
float sunAt( vec3 wp, vec3 n, float beyond ) {
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
		#define PLACE( k ) c = ( uEmCascade[ k ] * vec4( wp + n * uEmCascadeFit[ k ].y, 1.0 ) ).xyz; c.z += uEmCascadeFit[ k ].x;
		#define READ( k ) emTap( directionalShadowMap[ k ], c, uEmCascadeFit[ k ].z )
		vec3 PLACE( 0 ) float rim = emRim( c, uEmNear.xy ), lit = 0.0; if ( rim < 1.0 ) lit = READ( 0 );
		#if NUM_DIR_LIGHT_SHADOWS > 1
			if ( rim > 0.0 ) {
				PLACE( 1 ) float h = emRim( c, uEmNear.zw ), mid = 0.0; if ( h < 1.0 ) mid = READ( 1 );
				#if NUM_DIR_LIGHT_SHADOWS > 2
					if ( h > 0.0 ) { PLACE( 2 ) float i = emRim( c, vec2( 0.5 ) ); if ( i < 1.0 ) beyond = mix( READ( 2 ), beyond, i ); }
				#endif
				beyond = mix( mid, beyond, h );
			}
		#endif
		return mix( lit, beyond, rim );
	#else
		return beyond;
	#endif
}
`;
/** The direction from which a shadow map sees a point: that of the sun, or that of a lamp (w = 1, src/render/lamps.ts). */
const FROM = 'uniform vec4 uFrom; vec3 castFrom( vec3 p ) { return uFrom.w > 0.5 ? normalize( uFrom.xyz - p ) : uView; }';
/** `cut`: only where the leaves are, for the depth before the colour and (uCast = 1) for the shadow maps. */
export const LEAF_VERT = (o: { cut?: boolean; bake?: boolean }): string => /* glsl */ `
${HEAD(o.bake ? '#define BAKE\n' : o.cut ? '' : '#define BRANCHES\n')}
#include <common>
${o.cut || o.bake ? EM_PARS : LENS_PARS} ${COMMON} ${o.cut || o.bake ? '' : DAY} uniform vec3 uView; uniform float uTurn; in uvec2 aInst; ${o.cut ? `uniform float uCast; // 1 while the shadow maps are drawn: whole leaves on boughs, as the sun sees them\n${FROM}` : 'const float uCast = 0.0; vec3 castFrom( vec3 p ) { return uView; }'}
invariant gl_Position;
out vec2 vUv; flat out vec4 vCut; // layer, shown range of the dither, edge-on fade
${o.cut ? '' : `flat out vec4 vGreen, vTurned, vMat; out vec3 vT, vB, vN, vWp; ${o.bake ? 'out vec3 vBent; out vec4 vLight;' : 'out vec4 vShade, vAir; out vec3 vAmb0, vAmb1; out float vMove, vFar, vGlint, vCloud, vUp; flat out vec4 vFlat;'}`}
void main() {
	gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); vUv = vec2( 0.0 ); vCut = vec4( 0.0 ); ${o.cut ? '' : `vGreen = vTurned = vMat = vec4( 0.0 ); vT = vB = vN = vWp = vec3( 0.0 ); ${o.bake ? 'vBent = vec3( 0.0 ); vLight = vec4( 0.0 );' : 'vShade = vAir = vFlat = vec4( 0.0 ); vAmb0 = vAmb1 = vec3( 0.0 ); vMove = vFar = vGlint = vCloud = vUp = 0.0;'}`}
	${CARD_HEAD}
	if ( shown ) {
		${CARD}
${o.cut ? '' : /* glsl */ `
		// the light falls on the leaves as they grew, not as they were turned. A clump is round: the leaves at its rim look outwards
		grown = normalize( ( dot( grown, view ) < 0.0 ? - grown : grown ) + ( face < 0.0 ? - n : n ) * 0.35 ); grown = normalize( grown + ( side * ( q.x - 0.5 ) + d * ( q.y - 0.5 ) ) * ( twig ? 0.9 : 1.5 ) ); vec3 gs = normalize( cross( d, grown ) ), bent = turn( normalize( octDecode( a.w ) * is ) );
		// open sky, depth in the crown, how much of it depends on the direction. Fewer leaves on the tree let more light through, and flowers stand at the very tips
		float thin = mix( 0.25, 1.0, S.amount ), in1 = mix( 1.0, mix( float( ( a.w >> 16 ) & 255u ) / 255.0, out1, q.y ), thin ), depth = mix( float( b.x & 255u ), float( ( b.x >> 8 ) & 255u ), q.y ) * ( 5.0 / 255.0 ) * thin, dir = float( ( b.x >> 16 ) & 255u ) * ( 3.0 / 255.0 ) * thin; if ( bloom ) { in1 = mix( in1, 1.0, 0.45 ); depth *= 0.55; dir *= 0.55; }
		vec4 mat = texelFetch( tSpec, ivec2( 4, P.sp ), 0 ); float hue = hash1( rnd * 7.7 + P.seed ); vT = ( fl & 2u ) != 0u ? - gs : gs; vB = d; vN = grown; vWp = wp; vMat = vec4( mat.yz, rnd, mass );
		vGreen = vec4( S.green * ( ( 0.95 + 0.10 * rnd ) * vec3( 0.97 + 0.07 * hue, 1.0, 1.02 - 0.05 * hue ) ), e1.y ); vTurned = bloom ? vec4( flowerTint( P.sp, P.seed ), few ? - 2.0 : - 1.0 ) : vec4( S.turned, S.k );
${o.bake ? 'vBent = bent; vLight = vec4( in1, depth, dir, 0.0 );' : /* glsl */ `
		// where the crown is a ball of radius 1: how far the sun has come through it, and a place outside of it. The baked sky visibility holds the crown as well, and its shade must not count twice
		vec3 L = uEmSunDir, rel = wp - P.pos, half1 = vec3( P.m0.w * P.sc.x, max( P.H - P.yt * P.sc.y, 0.2 ) * 0.5, P.m0.w * P.sc.x ), u = ( rel - vec3( 0.0, P.H - half1.y, 0.0 ) ) / half1, l = L / half1, o; float uu = dot( u, u ), ll = dot( l, l ), ul = dot( u, l ), ball = ul * ul - ll * ( uu - 1.2544 );
		float past = ball <= 0.0 ? 0.3 : max( ( sqrt( ball ) - ul ) / ll, 0.0 ) + 0.4, ur = sqrt( uu ); o = normalize( ( ur > 0.05 ? u / ur : bent ) + bent * 0.6 );
		vec4 vis = skyAt( tree ? P.pos + vec3( 0.0, P.H - half1.y, 0.0 ) + o * ( half1 * max( ur, 1.0 ) + 1.6 ) : wp + bent * 0.35 ); float cloud = clouds( wp ), bl = dot( bent, L ), dist = length( cameraPosition - wp ), bare1 = 1.0 - baked; vec3 V = ( cameraPosition - wp ) / dist;
		// light that has come through leaves is green
		vec3 occ = exp( log( max( in1, 1e-3 ) ) * ( mix( vec3( 1.12, 1.00, 1.30 ), vec3( 1.00, 1.16, 1.40 ), S.k ) + 0.10 * bare1 ) ) * mix( 1.0, mix( 0.30, 1.0, smoothstep( 0.05, 0.95, rel.y / P.H ) ), P.crowd * bare1 ), back = thrown( vis, cloud ), top = normalize( bent * 0.6 + vec3( 0.0, 1.0, 0.0 ) ), low = normalize( bent * 0.8 - vec3( 0.0, 1.0, 0.0 ) );
		vec3 more = uEmSunColor * ( cloud * exp( - 0.55 * max( depth - dir * bl, 0.0 ) ) * vec3( 0.028, 0.032, 0.020 ) ), lv = lamps( wp, rel.y ); float ls = length( lv ); lv /= ls; ls *= ( 0.30 + 0.70 * abs( dot( grown, lv ) ) ) * exp( - 0.45 * max( depth - dir * dot( bent, lv ), 0.0 ) );
		vAmb0 = around( skyUp( top ), top, vis, back ) * occ + more + lampHue * ( ls * ( 0.75 + 0.25 * lv.y ) ); vAmb1 = around( skyDown( low ), low, vis, back ) * occ + more + lampHue * ( ls * ( 0.75 - 0.25 * lv.y ) );
		// its own shade: exp( - max( x - y * dot( N, L ), 0 ) ) * z, by the depth along a direction between that of the bough and that of the leaf. Near the player the shadow maps resolve single branches, there w is short
		float k = 0.35 + 0.65 * mass, il = 0.9 * dir / sqrt( 1.0 + k * k + 1.2 * k ), wet = emOpen( vis ) * smoothstep( 0.15, 0.6, in1 ); vShade = vec4( 0.9 * depth - bl * il, k * il, mix( 1.0, smoothstep( - 0.7, 0.4, bl ), 0.35 ), mix( past, 0.30, near ) );
		vN = grown * ( 0.93 - 0.42 * mass ) + bent * ( 0.20 + 0.90 * mass ); vFar = emSunFar( wp + L * vShade.w, vec3( 0.0 ) ); vCloud = cloud; vMove = 1.0 + amp; vUp = uEmWeather.z * wet * 1.25; vAir = air( - V * dist, dist );
		vec3 rain = mix( vec3( 1.0 ), vec3( 0.80, 0.98, 0.66 ), uEmWeather.x * wet ), H = HALFWAY( L, V ), upw = normalize( bent + vec3( 0.0, 0.8, 0.0 ) ); vGreen = vec4( vGreen.rgb * rain, 1.0 / e1.y ); vTurned.rgb *= rain;
		// leaves that mirror the sun, shrubs have real ones everywhere and need none. Cells of 8.5 cm along the edge of the layer, or as large as a pixel where that is more
		float pix = uEye.w * dist, m = log2( max( s / ( 0.085 * e.z ), 2.0 ) ), z = min( m, log2( 0.75 * s / ( pix * e.z ) ) ), gone = pow( GRAZING( dot( V, H ) ), 3.0 ); vGlint = tree ? min( 1.0 - near, 1.0 - smoothstep( 10.0, 26.0, 0.085 / pix ) ) * RECIPROCAL_PI * smoothstep( - 0.1, 0.9, dot( upw, H ) ) * ( 0.17 + 1.3 * gone ) * ( 0.75 + 0.5 * mat.y ) : 0.0;
		vFlat = vec4( near, exp2( floor( z ) ), clamp( ( m - z ) * 0.8 + 0.1, 0.0, 1.0 ), max( mass, smoothstep( 0.008, 0.045, pix * 1.4 ) ) ); if ( ! tree ) vFlat.y = 0.0;
`}`}
	}
}`;

/** Depth first, colour later: with leaves, almost every pixel is covered several times and only the front one should be lit. */
export const LEAF_CUT_FRAG = /* glsl */ `
precision highp sampler2DArray; uniform sampler2DArray tLeaf; uniform float uCast; in vec2 vUv; flat in vec4 vCut; ${NOISE}
void main() {
	float a = texture( tLeaf, vec3( vUv, vCut.x ), BIAS ).a * vCut.w, n = veil(); // in a shadow map no noise: it would make the shade on the ground flicker
	if ( uCast > 0.5 ? a < 0.46 : ( a < CUT( n ) || n < vCut.y || n >= vCut.z ) ) discard; gl_FragColor = vec4( 1.0 );
}`;

export const LEAF_FRAG = /* glsl */ `
${HEAD('#define EM_SHADOW_TAPS LEAF_TAPS')}
#include <common>
#include <shadowmap_pars_fragment>
${LENS_PARS} precision highp sampler2DArray; uniform sampler2DArray tLeaf, tLeafN; in vec2 vUv; flat in vec4 vCut, vGreen, vTurned, vMat, vFlat; in vec3 vT, vB, vN, vWp, vAmb0, vAmb1; in vec4 vShade, vAir; in float vMove, vFar, vGlint, vCloud, vUp;
${NOISE} ${SUN}
/** Sun that finds its way through the gaps of a crown lights a few leaves fully and leaves the others dark. s = share of the sun, rel = how bright this spot is in its twig (mean 1). */
float fleck( float s, float rel ) { s = smoothstep( 0.12, 0.78, s ); /* whole boughs lie in the light or in the shade of the next one */ float t = 2.3 * pow( max( 1.0 - s, 0.0 ), 0.75 ) - 0.4; return 0.12 * s + 0.88 * smoothstep( t - 0.22, t + 0.22, rel ) * smoothstep( 0.0, 0.14, s ); }
/** One leaf in a cell that mirrors the sun: a slim oval in any direction; far = 1 where a cell is no larger than a pixel and holds its share of the light as a dot. */
float shine( vec2 p, float far ) {
	vec2 i = floor( p ), f = p - i - 0.5; vec3 h = fract( vec3( i.xyx + vMat.z * 57.0 ) * 0.1031 ); h += dot( h, h.yzx + 33.33 ); float r = fract( ( h.x + h.y ) * h.z ), k = fract( r * 311.7 ) * 5.0 - 2.5; vec2 g = vec2( f.x + f.y * k, f.y - f.x * k ) / vec2( 0.34, 0.13 );
	return step( 0.94, r ) * mix( 1.0 - smoothstep( 0.35, 1.0, dot( g, g ) / ( 1.0 + k * k ) ), 0.28 * smoothstep( 0.52, 0.25, length( f ) ), far );
}
void main() {
	vec4 ca = texture( tLeaf, vec3( vUv, vCut.x ), BIAS ), m = texture( tLeafN, vec3( vUv, vCut.x ), BIAS ); float n = veil(); if ( ca.a * vCut.w < CUT( n ) || n < vCut.y || n >= vCut.z ) discard;
	// tile colour to leaf, twig or flower colour of this plant today. A turned leaf is paler and yellower along its veins, redder and browner between them
	vec3 c = ca.rgb, L = uEmSunDir, V = normalize( cameraPosition - vWp ); vec2 t = vec2( m.r, m.a ) * 2.0 - 1.0; float mass = vMat.w, lum = dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ), rel = lum * vGreen.a, leaf = smoothstep( 0.02, 0.13, ( c.g - c.r ) / ( c.r + c.g + c.b + 1e-4 ) ); bool flower = vTurned.a < 0.0;
	vec3 alb = mix( c * mix( mix( vec3( 1.0 ), vec3( 0.56, 0.58, 0.58 ), uEmSeason.w ), vGreen.rgb, leaf ), vTurned.rgb * ( flower ? vec3( vTurned.a < - 1.5 ? 0.46 + 0.60 * min( lum, 1.0 ) : clamp( lum * 2.2, 0.35, 1.15 ) ) : pow( rel, 0.75 ) * mix( vec3( 1.06, 0.85, 0.82 ), vec3( 0.94, 1.15, 1.18 ), smoothstep( 0.45, 1.55, rel ) ) ), flower ? ( 1.0 - leaf ) * smoothstep( 0.05, 0.16, max( c.r, c.b ) ) : vTurned.a * leaf );
	vec3 N = normalize( vT * t.x + vB * t.y + vN ); float nl = dot( N, L ), nv = dot( N, V ), sun = sunAt( vWp + L * vShade.w, N, vFar ) * mix( exp( - max( vShade.x - vShade.y * nl, 0.0 ) ) * vShade.z, 1.0, vFlat.x ); sun = mix( fleck( sun, rel ), sun, vFlat.x ) * vCloud;
	float snow = vUp > 0.0 ? min( vUp * smoothstep( 0.25, 0.75, N.y * 0.9 + ( leaf - 0.5 ) * 0.1 ), 0.95 ) : 0.0; alb = mix( alb, vec3( 0.84, 0.87, 0.92 ), snow );
	// reflection and transmission of a canopy. mass: 0 single leaves with their own normals … 1 a pixel holds many leaves of all directions; many: the same for what mirrors, which needs the normal of each leaf
	float trans = vMat.y * leaf * ( 1.0 - snow ), gloss = vMat.x * leaf, many = vFlat.w, wet = uEmWeather.x, front = max( nl, 0.0 ) * ( 1.0 - 0.38 * mass ) + 0.24 * mass, fw = max( - dot( V, L ), 0.0 ), fr = pow( GRAZING( nv ), 5.0 ), sheen = 0.85 + 0.6 * gloss + 1.1 * wet, p = mix( mix( 14.0, 60.0, gloss ) * ( 1.0 + 1.5 * wet ), 7.0, many * 0.9 ); fw *= fw;
	vec3 amb = mix( vAmb1, vAmb0, 0.5 + 0.5 * N.y ), S = uEmSunColor * sun, through = mix( vec3( 1.15, 1.18, 0.60 ), vec3( 1.25, 1.0, 0.6 ), clamp( vTurned.a, 0.0, 1.0 ) );
	// the tile carries the baked play of light and shade between the leaves; under an even sky it is weaker, but the leaves of a shrub lie close together, with black gaps between them even then
	vec3 col = RECIPROCAL_PI * alb * ( S * ( front + ( max( - nl, 0.0 ) * 0.7 + 0.3 * fw * fw ) * trans * through ) + ( amb + ( vAmb0 + vAmb1 - amb ) * trans * 0.7 ) * ( vFlat.y > 0.0 ? 2.5 / ( 1.5 + rel ) : clamp( 0.40 + 0.62 * rel, 0.35, 1.7 ) ) );
	col += S * ( front * ( 0.04 + 0.4 * fr ) * pow( max( dot( N, HALFWAY( L, V ) ), 0.0 ), p ) * ( p + 8.0 ) * 0.01592 * sheen * ( 1.0 - 0.75 * many ) );
	// a leaf that mirrors the sky shines, one that mirrors the ground or other leaves does not
	col += amb * ( RECIPROCAL_PI * smoothstep( 0.0, 0.06, gloss ) ) * ( ( 0.012 + 0.009 * gloss + 0.08 * fr ) * ( sheen - 0.85 * wet ) * mix( 0.45 + 1.30 * smoothstep( - 0.15, 0.95, 2.0 * nv * N.y - V.y ), 1.0, mass * 0.7 ) + 0.016 * gloss * gloss * vec3( 0.75, 1.10, 0.60 ) );
	if ( vFlat.y > 0.0 ) col += uEmSunColor * ( shine( vUv * vFlat.y, vFlat.z ) * vGlint * smoothstep( 0.35, 0.9, sun ) * leaf * ( 1.0 - snow ) );
	gl_FragColor = vec4( SANE( col * vAir.a + vAir.rgb ), vMove );
}`;

/* ------------------------------------------------------------------ wood ------------------------------------------------------------------ */

/** Half tubes that always face the viewer: the outline of a full cylinder for half the triangles. Segments bend through a middle ring. */
export const WOOD_VERT = (o: { caster?: boolean; bake?: boolean; /** closer model of the foot of a trunk: one segment per instance with so many rings */ rings?: number }): string => /* glsl */ `
${HEAD(`${o.caster ? '#define CASTER\n' : ''}${o.bake ? '#define BAKE\n' : ''}${o.caster || o.bake ? '#define FIXED_VIEW\n' : ''}${o.rings ? `#define RINGS ${o.rings}\n` : ''}`)}
#include <common>
${o.caster || o.bake ? EM_PARS : LENS_PARS} ${COMMON} ${o.caster || o.bake ? '' : DAY} uniform vec3 uView; ${o.caster ? FROM : ''} in uvec2 aInst; in vec3 aCorner;
#ifndef CASTER
	out vec4 vCyl; out vec3 vFront, vSide, vAxis, vWp, vLamp; flat out vec4 vBark, vRange; out vec3 vLight2; // vRange: shown range of the dither, moss, lichen | vLight2: light inside the crown, slant of the roots, lamps
	#ifndef BAKE
		out vec4 vVis, vGlow, vAir; out vec3 vMove; uniform float uFoot; // vGlow: light of the surroundings, share of the sun | vMove: sway, sun by the map of the campus, open sky for the light between leaves
	#endif
#endif
#ifdef RINGS
	uniform highp sampler2D tMapA; uniform sampler2D tMapE; uniform vec4 uWin; uniform vec3 uHere; out vec3 vHull, vN;
#endif
/** Radius of a trunk relative to its round stem, at an angle and a height above the ground, and how fast it shrinks upwards: the foot spreads into roots that run out into the soil. */
vec2 spread( float ph, float y, float r, float k ) {
	float q = P.seed * 43.0, e = max( y, - 0.06 ), s1 = 1.0 / ( 1.6 * r ), s2 = 1.0 / ( 0.42 * r + 0.06 ), root = 0.5 + 0.5 * sin( ph * ( 4.0 + floor( fract( P.seed * 7.7 ) * 2.99 ) ) + q + 0.8 * sin( ph * 2.0 + q * 1.7 ) );
	float a = 0.15 * k * exp( - e * s1 ), b = 0.66 * k * exp( - e * s2 ) * root * root * ( 0.72 + 0.38 * sin( ph + q * 2.3 ) ); return vec2( 1.0 + a + b + ( 0.02 + 0.026 * k ) * sin( ph * 3.0 + y * 0.8 + q ), a * s1 + b * s2 );
}
void main() {
	loadPlant( int( aInst.x ) ); int rec = int( aInst.y ) + int( aCorner.x ); float u = aCorner.y, th = aCorner.z; ivec2 g = ivec2( ( rec << 1 ) & ${GEO_W - 1}, rec >> ${Math.log2(GEO_W) - 1} ); uvec4 a = texelFetch( tGeo, g, 0 ), b = texelFetch( tGeo, g + ivec2( 1, 0 ), 0 );
	vec3 pa = unpackPos( a.x, a.y & 65535u ), pb = vec3( ( float( a.y >> 16 ) / 65535.0 - 0.5 ) * 2.0 * P.m0.x, float( a.z & 65535u ) / 65535.0 * P.m0.y - 1.0, ( float( a.z >> 16 ) / 65535.0 - 0.5 ) * 2.0 * P.m0.x );
	float rs = sqrt( P.sc.x * P.sc.y ), ra = float( a.w & 65535u ) / 65535.0 * 2.0 * rs, rb = float( a.w >> 16 ) / 65535.0 * 2.0 * rs; uint fl = b.z >> 24; bool trunk = ( fl & 1u ) != 0u, twig = ( fl & 2u ) != 0u, on = a.w != 0u && ( trunk || ! CROWN_CUT || min( pa.y, pb.y ) >= P.yb * 0.72 );
	vec3 fa = along( pa, trunk ), fb = along( pb, trunk ), way = fb - fa, Ta = turn( normalize( octDecode( b.x ) * scaleAt( pa.y ) ) ), Tb = turn( normalize( octDecode( b.x >> 16 ) * scaleAt( pb.y ) ) ), f = fa + way * u; float r = mix( ra, rb, u ), d = distance( P.pos + fa, uEye.xyz ), len = max( length( way ), 1e-4 );
	#ifdef RINGS
		{ float w = u * u * ( 3.0 - 2.0 * u ), v = 1.0 - u; f = fa + way * w + ( Ta * ( u * v * v ) - Tb * ( u * u * v ) ) * len; } vec3 T = normalize( way * ( 6.0 * u * ( 1.0 - u ) / len ) + Ta * ( ( 1.0 - u ) * ( 1.0 - 3.0 * u ) ) + Tb * ( u * ( 3.0 * u - 2.0 ) ) );
	#else
		float mid = u == 0.5 ? 1.0 : 0.0; vec3 T = normalize( mix( Ta, Tb, u ) + way * ( mid * 1.2 / len ) ); f += ( Ta - Tb ) * ( mid * len * 0.125 );
	#endif
	#ifdef CASTER
		on = on && ! twig;
	#elif ! defined( BAKE )
		// the closer model of the foot takes over within uFoot metres
		float close = uFoot > 0.0 && ( fl & 4u ) != 0u ? 1.0 - smoothstep( uFoot * 0.75, uFoot, d ) : 0.0; vec2 range = vec2( 0.0, 1.0 - smoothstep( uLod.z - uLod.w * 0.5, uLod.z, farness() ) ); if ( twig ) range.y = min( range.y, 1.0 - smoothstep( uLod.x - uLod.y, uLod.x, d ) );
		#ifdef RINGS
			range.y = min( range.y, close );
		#else
			range.x = close;
		#endif
		// thinner than a pixel: keep some of the twigs at one pixel each, so that the amount of wood in view stays right (b.w: luck of the branch, tools/vegetation/pack_models.mjs)
		float px = uEye.w * d * 0.45, m = max( ra, rb ); on = on && range.y > range.x && ( m >= px || float( b.w & 65535u ) <= m / px * 65535.0 ); if ( m < px ) r = max( r, px );
	#endif
	vec3 C = P.pos + f; float amp = swing( f ); C += emSway( C, uEmTime ) * amp;
	#ifdef CASTER
		vec3 V = castFrom( C ), V0 = V;
	#elif defined( FIXED_VIEW )
		vec3 V = uView, V0 = uView;
	#else
		vec3 V = normalize( cameraPosition - C ), V0 = cameraPosition - P.pos - ( fa + fb ) * 0.5;
	#endif
	vec3 side = cross( T, V ); float sl = length( side ); side = sl > 1e-3 ? side / sl : normalize( cross( T, vec3( 0.31, 0.2, 0.93 ) ) ); vec3 front = cross( side, T ); float cs = cos( th ), sn = sin( th ); vec3 n = front * cs + side * sn;
	#ifdef CASTER
		vec3 wp = C + n * r;
	#else
		// angle around the branch, counted from a direction that belongs to the tree and not to the viewer; it jumps by a whole turn behind the trunk or in front of it, but never within a segment
		vec3 up = turn( trunk ? vec3( 0.0, 0.0, 1.0 ) : vec3( 0.12, 1.0, 0.07 ) ), xr = normalize( cross( T, up ) ); float at = atan( dot( front, cross( T, xr ) ), dot( front, xr ) ), y = f.y, grown = 0.0, lean = 0.0; if ( at < 0.0 && dot( V0, cross( way, up ) ) < 0.0 ) at += TAU;
		vec4 foot = texelFetch( tSpec, ivec2( 12, P.sp ), 0 ), w = texelFetch( tSpec, ivec2( 13, P.sp ), 0 );
		#ifdef RINGS
			vN = n; { vec2 b = P.pos.xz + f.xz + n.xz * r * 1.4, m = ( b - uWin.xy ) * uWin.z; vec4 g = textureLod( tMapA, m, 0.0 ); if ( g.w > 0.002 && g.x > - 100.0 && max( abs( b.x - uHere.x ), abs( b.y - uHere.y ) ) < uHere.z ) { y = P.pos.y + f.y - uWin.w - g.x; foot.x *= 1.0 - 0.7 * textureLod( tMapE, m, 0.0 ).w; } } // the ground as it is drawn, so that the roots follow a slope and stay off a walk
		#endif
		if ( trunk ) {
			vec2 s = spread( at + th, y, r, foot.x ); lean = min( s.y * r, 2.0 ); grown = r * ( s.x - 1.0 );
			#ifdef RINGS
				vN = n - ( side * cs - front * sn ) * ( ( spread( at + th + 0.07, y, r, foot.x ).x - s.x ) / ( 0.07 * s.x ) ) + T * lean;
			#endif
			r += grown;
		}
		#ifdef RINGS
			float deep = foot.y * min( 1.0, r / 0.22 ) * ( 1.0 - smoothstep( uFoot * 0.45, uFoot * 0.72, distance( C, cameraPosition ) ) ); r += deep * 0.4; vHull = vec3( r, deep, 1.0 / w.y ); // the surface is the hull of the ridges, the furrows lie below it
		#endif
		vec3 wp = C + n * r; vWp = wp; vFront = front; vSide = side; vAxis = T; vec2 v01 = vec2( b.y & 65535u, b.y >> 16 ) * ( 64.0 / 65535.0 ), l01 = vec2( b.z & 255u, ( b.z >> 8 ) & 255u ) / 255.0; v01 = ( trunk ? v01 + vec2( lift( pa.y ) - pa.y, lift( pb.y ) - pb.y ) : v01 * P.k1 ) * P.sc.y;
		#ifdef RINGS
			vCyl = vec4( th, at, 0.0, y );
		#else
			vCyl = vec4( sn, at, 0.0, y );
		#endif
		float in1 = mix( 1.0, mix( l01.x, l01.y, u ), mix( 0.35, 1.0, texelFetch( tSpec, ivec2( 0, P.sp ), 0 ).w ) ); vCyl.z = ( mix( v01.x, v01.y, u ) - grown * 0.55 ) / w.y; vBark = vec4( w.x, max( 1.0, round( float( ( b.z >> 16 ) & 255u ) * rs ) ), P.seed, max( ra, rb ) ); vRange = vec4( 0.0, 1.0, foot.zw ); vLight2 = vec3( in1, lean, 0.0 ); vLamp = vec3( 0.0 );
		#ifndef BAKE
			vec4 vis = skyAt( wp + n * 0.7 ); float cloud = clouds( wp ); vec3 look = wp - cameraPosition; vVis = vis; vRange.xy = range; vLamp = lamps( C, y ); vLight2.z = lampWhite; vGlow = vec4( thrown( vis, cloud ), cloud * mix( smoothstep( 0.12, 0.80, in1 ), 1.0, exp( - 0.5 * max( y - 2.0, 0.0 ) ) ) ); vAir = air( look, length( look ) ); vMove = vec3( 1.0 + amp, emSunFar( wp, n ), mix( in1, mix( 1.0, in1, 0.35 ), baked ) );
		#endif
	#endif
	gl_Position = projectionMatrix * ( viewMatrix * vec4( wp, 1.0 ) ); if ( ! on ) gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 );
}`;

export const WOOD_CUT_FRAG = 'void main() { gl_FragColor = vec4( 1.0 ); }';

export const BARK = /* glsl */ `
precision highp sampler2DArray; uniform sampler2DArray tBark, tBarkN; in vec4 vCyl; in vec3 vFront, vSide, vAxis, vWp, vLamp; flat in vec4 vBark, vRange; in vec3 vLight2;
#ifdef RINGS
	in vec3 vHull, vN;
#endif
/** Colour, height (0 furrow … 1 ridge) and normal of the bark. False where the look passes between two ridges at the edge of a trunk. */
bool bark( out vec3 alb, out float hgt, out vec3 N, out vec3 Ng ) {
	vec3 F = normalize( vFront ), S = normalize( vSide ), A = normalize( vAxis ), T; vec2 uv, dx, dy; bool there = true;
	#ifdef RINGS
		float cs = cos( vCyl.x ), sn = sin( vCyl.x ), per = vBark.y / 6.2831853; uv = vec2( ( vCyl.y + vCyl.x ) * per, vCyl.z ); dx = dFdx( uv ); dy = dFdy( uv ); T = S * cs - F * sn; Ng = normalize( vN );
		#if RELIEF > 0
			// follow the look below the hull until it meets the bark, on the round trunk and not on a plane, so that the outline gets its ridges too; where the roots spread the surface counts as flat
			vec3 D = normalize( vWp - cameraPosition ); float stem = pow( max( dot( Ng, F * cs + S * sn ), 0.0 ), 8.0 ), wide = 1.0 / max( stem, 0.05 ), R = vHull.x * wide, deep = vHull.y, dt = dot( D, T ), dr = dot( D, Ng ), da = dot( D, A ) * vHull.z; per *= wide;
			if ( deep > 5e-4 && dr < - 0.01 ) {
				float q = dt * dt + dr * dr, e = R * R * dr * dr - q * deep * ( 2.0 * R - deep ), end = e > 0.0 ? ( - R * dr - sqrt( e ) ) / q : - 2.0 * R * dr / q, t0 = 0.0, f0 = - 1.0, t = 0.0, f = - 1.0, x = 0.0, z = R; vec2 at = uv; bool hit = false;
				for ( int i = 0; i <= RELIEF; i ++ ) {
					t = end * float( i ) / float( RELIEF ); x = t * dt; z = R + t * dr; at = uv + vec2( atan( x, z ) * per, t * da ); f = R - sqrt( x * x + z * z ) - deep * ( 1.0 - textureGrad( tBark, vec3( at, vBark.x ), dx * 0.6, dy * 0.6 ).a ); if ( f >= 0.0 ) { hit = true; break; } t0 = t; f0 = f;
				}
				there = hit || stem <= 0.6; t = mix( t0, t, clamp( f0 / ( f0 - f - 1e-6 ), 0.0, 1.0 ) ); x = t * dt; z = R + t * dr; uv += vec2( atan( x, z ) * per, t * da ); Ng = normalize( Ng + T * ( x / z ) );
			}
		#endif
	#else
		float s = clamp( vCyl.x, - 0.999, 0.999 ); vec2 sq = vec2( vBark.y / ( 6.2831853 * sqrt( 1.0 - s * s * 0.96 ) ), 1.0 ); uv = vec2( ( vCyl.y + asin( s ) ) / 6.2831853 * vBark.y, vCyl.z ); dx = dFdx( vCyl.xz ) * sq; dy = dFdy( vCyl.xz ) * sq; Ng = normalize( F * sqrt( 1.0 - s * s ) + S * s + A * vLight2.y ); T = normalize( cross( A, Ng ) );
	#endif
	vec4 c = textureGrad( tBark, vec3( uv, vBark.x ), dx, dy ), m = textureGrad( tBarkN, vec3( uv, vBark.x ), dx, dy ); vec2 t2 = vec2( m.r, m.a ) * 2.0 - 1.0; alb = c.rgb; hgt = c.a;
	N = normalize( Ng * sqrt( max( 1.0 - dot( t2, t2 ), 0.05 ) ) + T * t2.x + A * t2.y ); return there;
}
`;
export const WOOD_FRAG = /* glsl */ `
${HEAD('#define EM_SHADOW_TAPS WOOD_TAPS')}
#include <common>
#include <shadowmap_pars_fragment>
${LENS_PARS} ${DAY} ${SUN} ${NOISE} ${BARK} in vec4 vVis, vGlow, vAir; in vec3 vMove;
/** Noise on a surface that stands upright: from the front and from the side, whichever it faces. */
float patchy( vec3 p, float k, float f ) { p *= f; return mix( grain( p.xy ), grain( p.zy + 31.0 ), k ); }
void main() {
	float v = veil(); if ( v < vRange.x || v >= vRange.y ) discard;
	vec3 alb, N, Ng, L = uEmSunDir; float hgt; if ( ! bark( alb, hgt, N, Ng ) ) discard; float open = emOpen( vVis ), y = max( vCyl.w, 0.0 ), k = smoothstep( 0.25, 0.75, Ng.x * Ng.x / ( dot( Ng.xz, Ng.xz ) + 1e-4 ) ), big = patchy( vWp, k, 2.1 ), thick = step( 0.045, vBark.w );
	{ // what grows on bark: a film of algae on the shaded north side, pale crusts of lichen, moss on the roots
		float px = length( fwidth( vWp ) ), tree = fract( vBark.z * 11.3 ) - 0.5, north = - Ng.z, fin = mix( patchy( vWp, k, 37.0 ), 0.5, smoothstep( 0.008, 0.03, px ) ), mid = mix( patchy( vWp + vec3( 0.0, 0.06, 0.05 ) * ( fin - 0.5 ), k, 11.0 ), 0.5, smoothstep( 0.025, 0.10, px ) );
		alb *= 1.0 - vec3( 0.20, 0.07, 0.36 ) * ( thick * clamp( vRange.z * smoothstep( - 0.1, 1.0, north ) * exp( - y * 0.22 ) * ( 0.25 + 0.75 * big ) * ( 1.3 - 0.6 * open ), 0.0, 0.9 ) );
		alb = mix( alb, mix( vec3( 0.27, 0.285, 0.225 ), vec3( 0.38, 0.385, 0.34 ), big ) * ( 0.5 + 0.7 * hgt ), thick * 0.62 * step( 0.01, vRange.w ) * smoothstep( 0.60, 0.68, mid * 0.44 + fin * 0.34 + big * 0.22 + ( vRange.w - 0.6 ) * 0.24 + tree * 0.14 ) );
		float moss = smoothstep( 0.0, 0.30, vRange.z * 0.5 + tree * 0.35 + 0.42 * exp( - y * 5.0 ) + 0.14 * north * exp( - y * 0.5 ) + 0.18 * max( Ng.y, 0.0 ) + 0.18 * ( 1.0 - open ) + 0.75 * ( mid - 0.5 ) + 0.35 * ( big - 0.5 ) + 0.45 * ( fin - 0.5 ) - 0.90 );
		alb = mix( alb, mix( mix( vec3( 0.050, 0.068, 0.016 ), vec3( 0.075, 0.066, 0.030 ), smoothstep( 0.4, 0.8, big ) ), vec3( 0.120, 0.142, 0.036 ), fin * 0.55 + hgt * 0.45 ), thick * moss * 0.9 );
	}
	alb *= ( 0.86 + 0.28 * fract( vBark.z * 7.3 ) ) * mix( 0.5, 1.0, smoothstep( 0.008, 0.07, vBark.w ) ) * ( 1.0 - vec3( 0.20, 0.20, 0.30 ) * ( thick * exp( - y * 1.6 ) ) ); // splashed soil and algae at the foot
	// rain and snow, as emWeatherSurface has them for rough things
	float wet = uEmWeather.x * mix( 0.45, 1.0, smoothstep( - 0.1, 0.7, Ng.y ) ) * mix( 0.35, 1.0, open ), white = smoothstep( 0.0, 0.25, uEmWeather.z * 1.35 * smoothstep( 0.25, 0.85, Ng.y ) * open - ( 0.6 * grain( vWp.xz * 1.7 ) + 0.4 * grain( vWp.xz * 7.3 ) ) * 0.35 * ( 1.0 - 0.6 * uEmWeather.z ) );
	alb = mix( alb * ( 1.0 - 0.48 * wet ), vec3( 0.86, 0.89, 0.94 ), white ); wet = mix( 0.1, 0.6, wet ); vec3 H = HALFWAY( L, normalize( cameraPosition - vWp ) ); float nl = max( dot( N, L ), 0.0 ), sun = vGlow.w * sunAt( vWp + L * 0.04, Ng, vMove.y );
	vec3 E = uEmSunColor * ( sun * nl * smoothstep( - 0.05, 0.12, dot( Ng, L ) ) ) + around( skySide( N ), N, vVis, vGlow.rgb ) * ( vMove.z * mix( 0.55, 1.0, smoothstep( 0.0, 0.5, vCyl.w ) ) ) + uEmLampNow * mix( vec3( 1.0 ), vec3( 0.93, 1.12, 1.55 ), vLight2.z ) * ( max( dot( N, vLamp ), 0.0 ) + 0.08 * length( vLamp ) );
	gl_FragColor = vec4( SANE( ( alb * RECIPROCAL_PI * E + uEmSunColor * ( sun * nl * pow( max( dot( N, H ), 0.0 ), mix( 8.0, 60.0, wet ) ) * 0.05 * wet ) ) * vAir.a + vAir.rgb ), vMove.x );
}`;
/** Uniform set for a material that uses the shared light, sharing everything else by reference. */
export function litUniforms(own: Record<string, THREE.IUniform>): Record<string, THREE.IUniform> { return Object.assign(THREE.UniformsUtils.clone(THREE.UniformsLib.lights), G, own) as Record<string, THREE.IUniform>; }
