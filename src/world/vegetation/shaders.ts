import * as THREE from 'three';
import { EM_PARS, G } from '../../render/globals.ts';
import { SWAY_GLSL } from './sway.ts';

/**
 * All plants are drawn from data textures: an instance is a group of 16 leaf cards or 16 wood segments of one plant, and the
 * vertex shader fetches the rest. That puts every species and every detail level of the near field into one draw per pass.
 *
 *   tGeo    RGBA32UI  two texels per record (card or segment), written by tools/vegetation/build.mjs and data.ts
 *   tTree   RGBA32F   two texels per plant: x, y, z, model + yaw/2π | scale xz, scale y, leaf scale + 2·255·crown base, 255·crowding + seed
 *   tModel  RGBA32F   per model: E, Y, H, R | species, kind, height of the crown base, trunk diameter | impostor cell
 *   tSpec   RGBA32F   per species, rewritten when the season changes (season.ts)
 *   tTile   RGBA32F   per leaf tile: u, v, du, layer | size, mean luminance, cover, fine | mean rgb
 */
export const GEO_W = 2048, TREE_W = 1024, SMALL = 1.7;
/** Empty rim of the distance pictures, so that they do not run into each other when they get small. */
export const PAD = 1.03;

export const COMMON = /* glsl */ `
precision highp usampler2D; precision highp sampler2DArray;
uniform highp usampler2D tGeo; uniform highp sampler2D tTree, tModel, tSpec, tTile;
uniform vec4 uEye;  // the player's camera (also while drawing shadows), w = size of a pixel at one metre
uniform vec4 uLod;  // detail → bough distance and band, bough → impostor distance and band
uniform float uStep, uMotion; // seconds since the last frame; 1: the temporal filter follows the sway
#define TAU 6.2831853
${SWAY_GLSL}
struct Plant { vec3 pos; vec3 sc; float leaf, seed, crowd, c, s, H, yb, yt, k0, k1; int model, sp; vec4 m0, m1; } P;

void loadPlant( int id ) {
	ivec2 q = ivec2( ( id % ${TREE_W} ) * 2, id / ${TREE_W} ); vec4 a = texelFetch( tTree, q, 0 ), b = texelFetch( tTree, q + ivec2( 1, 0 ), 0 );
	P.pos = a.xyz; float m = floor( a.w ), yaw = ( a.w - m ) * TAU; P.model = int( m ); P.c = cos( yaw ); P.s = sin( yaw ); P.sc = b.xyx; float low = floor( b.z * 0.5 ); P.leaf = b.z - 2.0 * low; P.seed = fract( b.w ); P.crowd = floor( b.w ) / 255.0;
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

/** Amplitude of the sway at a point given relative to the foot of its plant, see sway.ts. */
float swing( vec3 p ) { float h = clamp( p.y / max( P.H, 0.1 ), 0.0, 1.0 ); return min( length( p.xz ) * 0.030, 0.26 ) + h * h * P.H * 0.011; }

vec3 flowerTint( int sp, float seed ) { vec4 a = texelFetch( tSpec, ivec2( 8, sp ), 0 ), b = texelFetch( tSpec, ivec2( 9, sp ), 0 ), c = texelFetch( tSpec, ivec2( 10, sp ), 0 ); float s = fract( seed * 13.7 ); return s < a.w ? a.rgb : s < b.w ? b.rgb : c.rgb; }
/** Distance that decides bough or picture; small plants switch earlier. Same rule in vegetation.ts. */
uniform float uWide; float farness() { return distance( P.pos + vec3( 0.0, P.H * 0.5, 0.0 ), uEye.xyz ) * ( P.m1.y < 0.5 ? clamp( 8.0 / ( P.m0.w * P.sc.x ), 1.0 / uWide, 1.0 ) : ${SMALL.toFixed(1)} ); }

/** 1 where no baked sky visibility exists, so that a crowded plant has to darken itself. */
float unbaked( vec3 wp ) { vec2 q = ( wp.xz - uEmBounceBox.xy ) * uEmBounceBox.zw, e = min( q, 1.0 - q ); return uEmVisGround.w < 0.5 ? 1.0 : 1.0 - smoothstep( 0.0, 0.02, min( e.x, e.y ) ); }
/** How much of the sky a point at relative height y keeps between crowded neighbours. */
float deepness( vec3 wp, float y ) { return mix( 1.0, mix( 0.30, 1.0, smoothstep( 0.05, 0.95, y ) ), P.crowd * unbaked( wp ) ); }

/** Way from a point in the crown (relative to its foot) along the sun until it has left the crown: from there on others may cast their shadow on it, its own shade is baked. */
float wayOut( vec3 p ) { float a = P.yt * P.sc.y, h = max( P.H - a, 0.2 ) * 0.5; vec3 k = 1.0 / vec3( P.m0.w * P.sc.x * 1.12, h * 1.12, P.m0.w * P.sc.x * 1.12 ), q = ( p - vec3( 0.0, a + h, 0.0 ) ) * k, l = uEmSunDir * k; float b = dot( q, l ), c = dot( l, l ), d = b * b - c * ( dot( q, q ) - 1.0 ); return d <= 0.0 ? 0.3 : max( ( sqrt( d ) - b ) / c, 0.0 ) + 0.4; }
/** The same point moved outside: the baked sky visibility holds the crown as well, and its shade must not count twice. */
vec3 outside( vec3 p, vec3 bent ) { float a = P.yt * P.sc.y, h = max( P.H - a, 0.2 ) * 0.5; vec3 k = vec3( P.m0.w * P.sc.x, h, P.m0.w * P.sc.x ) + 0.01, q = ( p - vec3( 0.0, a + h, 0.0 ) ) / k; float l = length( q ); vec3 o = l > 0.05 ? q / l : bent; o = normalize( o + bent * 0.6 ); return vec3( 0.0, a + h, 0.0 ) + o * ( k * max( l, 1.0 ) + 1.6 ); }

/** Season state of a plant: leaf colour now, and how many of its leaves are on the tree. r = random number of the branch, open = 0 deep in the crown … 1 outside. */
struct Leaves { vec3 green; vec3 turned; float k; float st; float amount; float bloom; } S;
void loadSeason( float r, float open ) {
	vec4 a = texelFetch( tSpec, ivec2( 0, P.sp ), 0 ), A = texelFetch( tSpec, ivec2( 1, P.sp ), 0 ), B = texelFetch( tSpec, ivec2( 2, P.sp ), 0 ), C = texelFetch( tSpec, ivec2( 3, P.sp ), 0 ), d = texelFetch( tSpec, ivec2( 4, P.sp ), 0 );
	float s1 = P.seed, s2 = hash1( P.seed + 0.31 ), s3 = hash1( P.seed + 0.77 ), st = A.w * ( 0.24 + 1.06 * s2 ), on = min( A.w * 2.0, 1.0 ); S.st = st; st += ( ( r - 0.5 ) * 0.26 + ( open - 0.55 ) * 0.42 ) * on;
	S.k = smoothstep( 0.34, 0.80, st ); float h = clamp( s1 + ( r - 0.5 ) * 0.35, 0.0, 1.0 ) * 2.0; S.turned = ( h < 1.0 ? mix( A.rgb, B.rgb, h ) : mix( B.rgb, C.rgb, h - 1.0 ) ) * ( 0.85 + 0.3 * s3 ); S.turned = mix( S.turned, vec3( 0.215, 0.150, 0.085 ), uEmSeason.w * 0.9 );
	S.green = a.rgb * ( 0.86 + 0.28 * s3 ) * vec3( 0.93 + 0.16 * s2, 1.0, 1.0 ); S.amount = a.w * ( 1.0 - C.w * smoothstep( 0.72, 1.35, st ) ); S.bloom = d.x;
}
`;

/** What a swaying point writes into alpha: its amplitude, or a value that makes the temporal filter forget just fast enough for a trail of half a pixel. */
export const TRAIL = /* glsl */ `
float trail( float amp, vec3 wp ) {
	if ( uMotion > 0.5 ) return 1.0 + amp; float px = amp * length( emSway( wp, uEmTime ) - emSway( wp, uEmTime - uStep ) ) / ( uEye.w * distance( wp, uEye.xyz ) + 1e-5 ), k = clamp( px * 2.0, 0.0, 0.42 ) / 0.92;
	return 1.0 - 0.004 - 0.066 * ( 0.5 - sin( asin( 1.0 - 2.0 * k ) / 3.0 ) );
}
`;
/** Shared by the foliage passes: position, orientation and tile of one card. */
const CARD = /* glsl */ `
in uvec2 aInst;
struct Card { vec3 wp, T, B, N, bent, base; vec2 uv, corner; float layer, rnd, lo, hi, size, mass, near; vec4 light; float lum, shape, amp; int tile; bool bloom, bare; } K;
void loadCard( int rec, vec2 q ) {
	ivec2 g = ivec2( ( rec * 2 ) % ${GEO_W}, ( rec * 2 ) / ${GEO_W} ); uvec4 a = texelFetch( tGeo, g, 0 ), b = texelFetch( tGeo, g + ivec2( 1, 0 ), 0 );
	K.size = float( ( a.y >> 16 ) & 255u ) / 255.0 * 4.0; K.lo = 0.0; K.hi = 0.0; K.wp = P.pos; if ( K.size == 0.0 ) return;
	vec3 p = unpackPos( a.x, a.y & 65535u ), d = octDecode( a.z ), n = octDecode( a.z >> 16 ); K.rnd = float( a.y >> 24 ) / 255.0; uint fl = b.x >> 24; bool twig = ( fl & 4u ) != 0u, tree = P.m1.y < 0.5;
	if ( CROWN_CUT && p.y < P.yb * 0.72 ) { K.size = 0.0; return; }
	// which detail level is this card, and how much of it shows here
	vec3 pivot = twig ? unpackPos( b.y, b.z & 65535u ) : p; float lod = tree ? smoothstep( uLod.x - uLod.y, uLod.x, distance( P.pos + place( pivot ), uEye.xyz ) ) : 0.0;
	#ifdef CASTER
		if ( twig ) return; K.hi = 1.0;
	#else
		if ( twig ) K.hi = 1.0 - lod; else { K.lo = tree ? 1.0 - lod : 0.0; K.hi = 1.0; }
		#ifndef BAKE
			K.hi = min( K.hi, 1.0 - smoothstep( uLod.z - uLod.w, uLod.z, farness() ) );
		#endif
		if ( K.hi <= K.lo ) return;
	#endif
	float away = distance( P.pos + place( p ), uEye.xyz ); K.mass = smoothstep( 8.0, 60.0, away ) * ( twig ? 0.7 : 1.0 ); if ( ! tree ) K.mass = 0.55 + 0.45 * K.mass; // the twigs of a shrub hold leaves of all directions
	float open = 0.65 * float( a.w >> 24 ) / 255.0 * 1.5 + 0.35 * clamp( p.y / P.m0.z, 0.0, 1.0 ); loadSeason( K.rnd, open ); float r2 = hash1( K.rnd * 3.1 + P.seed * 0.37 + 0.13 ); vec4 t0 = texelFetch( tSpec, ivec2( 5, P.sp ), 0 ), t1 = texelFetch( tSpec, ivec2( 6, P.sp ), 0 ), t2 = texelFetch( tSpec, ivec2( 7, P.sp ), 0 ); int v = int( fl & 1u ); bool fine = twig || ! tree;
	K.bare = r2 >= S.amount; K.bloom = ! K.bare && hash1( K.rnd * 5.7 + 0.5 ) < S.bloom;
	K.tile = int( K.bare ? ( fine ? t1.x : t1[ 1 + v ] ) : K.bloom ? ( fine ? t1.w : t2.x ) : ( fine ? t0[ v ] : t0[ 2 + v ] ) ); if ( K.tile < 0 ) { K.hi = K.lo; return; }
	vec4 e = texelFetch( tTile, ivec2( 0, K.tile ), 0 ), e1 = texelFetch( tTile, ivec2( 1, K.tile ), 0 ); K.layer = e.w + 0.45 * e1.w; K.near = 1.0 - smoothstep( 2.5, 7.0, away ); K.lum = e1.y; K.uv = e.xy + vec2( ( fl & 2u ) != 0u ? 1.0 - q.x : q.x, 1.0 - q.y ) * e.z; K.corner = q;

	vec3 sc = scaleAt( p.y ), is = 1.0 / sc; d = turn( normalize( d * sc ) ); n = turn( normalize( n * is ) ); n = normalize( n - d * dot( n, d ) ); K.bent = turn( normalize( octDecode( a.w ) * is ) );
	float s = K.size * P.leaf; vec3 foot = place( p ), at = P.pos + foot; K.amp = swing( foot );
	#ifdef FIXED_VIEW
		vec3 view = uView;
	#else
		vec3 view = normalize( cameraPosition - ( at + d * s * 0.5 ) );
	#endif
	// turn part of the way toward the viewer, smoothly through the edge-on position, and drop what is still seen edge-on.
	// Farther away the whole twig lies down in the plane of the picture: a leaf spray seen at a slant is only a smear there.
	
	#ifdef CASTER
		float flat1 = 0.0;
	#else
		float flat1 = tree ? smoothstep( 2.5, 12.0, away ) : smoothstep( 0.4, 2.6, away ); // the small dense twigs of shrubs smear sooner
	#endif
	 d = normalize( d - view * dot( d, view ) * 0.72 * flat1 + 1e-5 );
	vec3 grown = n, f = view - d * dot( view, d ); float fl2 = length( f ); f = fl2 > 1e-3 ? f / fl2 : n; float fd = dot( f, n ); n = normalize( n + f * ( fd * uTurn + ( fd < 0.0 ? - 2.2 : 2.2 ) * flat1 ) ); float face = dot( n, view ); K.shape = smoothstep( 0.10, 0.34, abs( face ) );
	vec3 side = cross( d, n ); float k = uEmWind.z * ( 0.5 + uEmWind.w ), fr = K.rnd * 40.0 + P.seed * 17.0;
	vec3 flap = ( n * sin( uEmTime * 5.7 + fr + q.x * 2.0 ) * 0.045 + side * sin( uEmTime * 4.3 + fr * 1.7 ) * 0.03 ) * q.y * s * k * K.near;
	K.wp = at + d * s * ( q.y - 0.02 ) + side * s * ( q.x - 0.5 ) + flap; K.wp += emSway( K.wp, uEmTime ) * K.amp; // the light falls on the leaves as they grew, not as they were turned
	grown = normalize( ( dot( grown, view ) < 0.0 ? - grown : grown ) + ( face < 0.0 ? - n : n ) * 0.35 ); vec3 gs = normalize( cross( d, grown ) ); K.T = ( fl & 2u ) != 0u ? - gs : gs; K.B = d; K.N = grown; K.base = at;
	float y = q.y; K.light = vec4( mix( float( ( a.w >> 16 ) & 255u ), float( a.w >> 24 ), y ) / 255.0, mix( float( b.x & 255u ), float( ( b.x >> 8 ) & 255u ), y ) / 255.0 * 5.0, float( ( b.x >> 16 ) & 255u ) / 255.0 * 3.0, wayOut( K.wp - P.pos ) );
	// fewer leaves on the tree let more light through
	float thin = mix( 0.25, 1.0, S.amount ); K.light.x = mix( 1.0, K.light.x, thin ); K.light.yz *= thin;
}
`;

const NOISE = /* glsl */ `
#define BIAS - 0.9 // the temporal filter resolves what a single frame cannot, so stay one mip sharper
// Leaves have an edge at every distance; needles and bare twigs are thinner than a texel and make a veil (fraction of vCut.x: 0 … 0.45).
#define CUT( n ) mix( 0.36 + 0.28 * n, 0.05 + 0.84 * fract( n * 5.31 + 0.17 ), fract( vCut.x ) * 2.2222 )
uniform float uPhase; // moves every frame: the temporal filter turns dither into soft edges
float veil() { vec3 q = fract( vec3( gl_FragCoord.xyx ) * 0.1031 ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.x + q.y ) * q.z + uPhase ); } // no grid, unlike interleaved gradient noise
`;

const HEAD = (extra = '') => `#define EM_CORE\n${extra}\n`;

export const LEAF_VERT = (o: { pre?: boolean; caster?: boolean; bake?: boolean }): string => /* glsl */ `
${HEAD(`${o.caster ? '#define CASTER\n#define FIXED_VIEW\n' : ''}${o.bake ? '#define BAKE\n#define FIXED_VIEW\n' : ''}`)}
#include <common>
${EM_PARS} ${COMMON} uniform vec3 uView; uniform float uTurn; ${TRAIL} ${CARD}
invariant gl_Position;
out vec2 vUv; flat out vec4 vCut; // layer, shown range of the dither, edge-on fade
${o.pre || o.caster ? '' : /* glsl */ `
out vec3 vT, vB, vN, vBent, vWp; flat out vec4 vGreen, vTurned; flat out vec4 vMat; out vec4 vLight;
${o.bake ? '' : /* glsl */ `out vec3 vAmb0, vAmb1; out vec2 vSelf; flat out float vCard, vMove, vCells;
#ifdef USE_SHADOWMAP
	#if NUM_DIR_LIGHT_SHADOWS > 0
		uniform mat4 directionalShadowMatrix[ NUM_DIR_LIGHT_SHADOWS ];
	#endif
#endif`}`}
void main() {
	loadPlant( int( aInst.x ) ); vec2 q = vec2( gl_VertexID & 1, ( gl_VertexID >> 1 ) & 1 ); loadCard( int( aInst.y ) + ( gl_VertexID >> 2 ), q );
	vUv = K.uv; vCut = vec4( K.layer, K.lo, K.hi, K.shape ); ${o.pre || o.caster ? '' : 'vT = vB = vN = vBent = vWp = vec3( 0.0 ); vGreen = vTurned = vMat = vLight = vec4( 0.0 );'}${o.pre || o.caster || o.bake ? '' : ' vAmb0 = vAmb1 = vec3( 0.0 ); vSelf = vec2( 0.0 ); vCard = K.near; vMove = 1.0; vCells = 10.0;'}
	if ( K.size == 0.0 || K.hi <= K.lo ) { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); return; }
	gl_Position = projectionMatrix * ( viewMatrix * vec4( K.wp, 1.0 ) );
${o.pre || o.caster ? '' : /* glsl */ `
	vT = K.T; vB = K.B; vN = K.N; vBent = K.bent; vWp = K.wp; vLight = K.light; vec4 d = texelFetch( tSpec, ivec2( 4, P.sp ), 0 ); vec3 mean = texelFetch( tTile, ivec2( 2, K.tile ), 0 ).rgb;
	vGreen = vec4( S.green, K.lum ); vTurned = vec4( S.turned, K.bloom ? - 1.0 : S.k ); vMat = vec4( d.y, d.z, K.rnd, K.mass ); float hue = hash1( K.rnd * 7.7 + P.seed ); vGreen.rgb *= ( 0.95 + 0.10 * K.rnd ) * vec3( 0.97 + 0.07 * hue, 1.0, 1.02 - 0.05 * hue );
	if ( K.bloom ) vTurned.rgb = flowerTint( P.sp, P.seed );
${o.bake ? '' : /* glsl */ `
	vec3 at = P.pos + vec3( 0.0, P.H * 0.55, 0.0 ); vec4 vis = emVisCoeffs( P.m1.y < 0.5 ? P.pos + outside( K.wp - P.pos, K.bent ) : K.wp + K.bent * 0.35 );
	// light that has come through leaves is green
	float bare1 = unbaked( K.wp ); vec3 occ = pow( vec3( K.light.x ), mix( vec3( 1.12, 1.00, 1.30 ), vec3( 1.00, 1.16, 1.40 ), S.k ) + 0.10 * bare1 ), lamp = emLampIrradiance( K.wp ) * 0.6; occ *= deepness( K.wp, clamp( ( K.wp.y - P.pos.y ) / P.H, 0.0, 1.0 ) ); vAmb0 = emAmbientIrradiance( K.wp, normalize( K.bent * 0.6 + vec3( 0.0, 1.0, 0.0 ) ), vis ) * occ + lamp; vAmb1 = emAmbientIrradiance( K.wp, normalize( K.bent * 0.8 - vec3( 0.0, 1.0, 0.0 ) ), vis ) * occ + lamp;
	vSelf = vec2( emOpen( vis ) * smoothstep( 0.15, 0.6, K.light.x ), 0.0 ); vMove = trail( K.amp, K.wp ); vCells = P.m1.y < 0.5 ? max( K.size * P.leaf / 0.085, 2.0 ) : 0.0; // shrubs have real leaves everywhere, no sparkles needed
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 1
		vec3 c = ( directionalShadowMatrix[ 1 ] * vec4( K.wp, 1.0 ) ).xyz; vec2 e = abs( c.xy - 0.5 ); vSelf.y = max( smoothstep( 0.40, 0.475, max( e.x, e.y ) ), 1.0 - K.near );
	#endif`}`}
}`;

/** Depth first, colour later: with leaves, almost every pixel is covered several times and only the front one should be lit. */
export const LEAF_CUT_FRAG = /* glsl */ `
precision highp sampler2DArray; uniform sampler2DArray tLeaf; in vec2 vUv; flat in vec4 vCut; ${NOISE}
void main() {
	float a = texture( tLeaf, vec3( vUv, vCut.x ), BIAS ).a * vCut.w, n = veil();
	#ifdef SOLID
		if ( a < 0.20 + 0.52 * n ) discard;
	#else
		if ( a < CUT( n ) || n < vCut.y || n >= vCut.z ) discard;
	#endif
	gl_FragColor = vec4( 1.0 );
}`;

/** Reflection and transmission of a leaf canopy, the same terms as the shared core uses for translucent materials. */
export const LEAF_LIGHT = /* glsl */ `
/** Sun that finds its way through the gaps of a crown lights a few leaves fully and leaves the others dark. s = share of the sun, rel = how bright this spot is in its twig (mean 1). */
float fleck( float s, float rel ) { s = smoothstep( 0.12, 0.78, s ); // whole boughs lie in the light or in the shade of the next one
	 float t = 2.3 * pow( max( 1.0 - s, 0.0 ), 0.75 ) - 0.4; return 0.12 * s + 0.88 * smoothstep( t - 0.22, t + 0.22, rel ) * smoothstep( 0.0, 0.14, s ); }
/** alb carries the baked play of light and shade between the leaves; under an even sky it is weaker (albSky). */
vec3 skyAlbedo( vec3 alb, float rel ) { return alb * ( 2.5 / ( 1.5 + rel ) ); }
/** The leaves of a shrub lie close together, with black gaps between them even under a cloudy sky. */
vec3 skyAlbedoDense( vec3 alb, float rel ) { return alb * clamp( 0.40 + 0.62 * rel, 0.35, 1.7 ); }
float cellHash( vec2 g, float seed ) { vec3 q = fract( vec3( g.xyx + seed * 57.0 ) * 0.1031 ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.x + q.y ) * q.z ); }
/** Leaves that happen to mirror the sun: dots of the size of a leaf, or of a pixel where that is larger. cells = leaves along the edge of the tile. */
float glint( vec2 uv, float seed, float cells ) {
	float w = max( length( dFdx( uv ) ), length( dFdy( uv ) ) ), e = min( log2( cells ), log2( 0.75 / max( w, 1e-5 ) ) ), k = floor( e ), f = e - k; vec2 a = uv * exp2( k ), b = a * 2.0;
	vec2 ra = fract( a ) - 0.5, rb = fract( b ) - 0.5; return mix( step( 0.955, cellHash( floor( a ), seed ) ) * smoothstep( 0.52, 0.25, length( ra ) ), step( 0.955, cellHash( floor( b ), seed + 0.5 ) ) * smoothstep( 0.52, 0.25, length( rb ) ), smoothstep( 0.6, 1.0, f ) );
}
vec3 mirrored( float g, vec3 up, vec3 V, float sun, float gloss ) { vec3 H = normalize( uEmSunDir + V ); float f = pow( 1.0 - max( dot( V, H ), 0.0 ), 3.0 ); return uEmSunColor * RECIPROCAL_PI * g * smoothstep( 0.35, 0.9, sun ) * smoothstep( -0.1, 0.9, dot( up, H ) ) * ( 0.17 + 1.5 * f ) * ( 0.7 + 0.9 * gloss ); }
vec3 leafLight( vec3 alb, vec3 albSky, vec3 N, vec3 V, vec3 amb, vec3 ambBack, float sun, float trans, float gloss, vec3 through, float mass ) {
	// mass: 0 single leaves with their own normals … 1 a pixel holds many leaves of all directions
	vec3 L = uEmSunDir; float nl = dot( N, L ), front = mix( max( nl, 0.0 ), max( nl, 0.0 ) * 0.62 + 0.24, mass ), fw = max( - dot( V, L ), 0.0 ), back = max( - nl, 0.0 ) * 0.7 + 0.3 * fw * fw * fw * fw;
	vec3 c = RECIPROCAL_PI * ( alb * uEmSunColor * sun * ( front + back * trans * through ) + albSky * ( amb + ambBack * trans * 0.7 ) );
	vec3 H = normalize( L + V ); float nh = max( dot( N, H ), 0.0 ), fr = pow( 1.0 - max( dot( N, V ), 0.0 ), 5.0 ), wet = uEmWeather.x, p = mix( mix( 14.0, 60.0, gloss ) * ( 1.0 + 1.5 * wet ), 7.0, mass * 0.85 );
	float sheen = 0.85 + 0.6 * gloss + 1.1 * wet; c += uEmSunColor * sun * front * ( 0.04 + 0.4 * fr ) * pow( nh, p ) * ( p + 8.0 ) * 0.0398 * sheen * ( 1.0 - 0.75 * mass );
	// a leaf that mirrors the sky shines, one that mirrors the ground or other leaves does not
	float up = mix( 0.35 + 1.75 * smoothstep( 0.05, 0.75, reflect( - V, N ).y ), 1.0, mass * 0.7 ); return c + amb * RECIPROCAL_PI * ( 0.013 + 0.020 * gloss + 0.10 * fr ) * ( sheen - 0.85 * wet ) * up;
}
`;

const COLOR = /* glsl */ `
/** Tile colour to leaf, twig or flower colour of this plant today. mask: 1 leaf … 0 wood. */
vec3 seasonColor( vec3 c, vec4 green, vec4 turned, out float leaf ) {
	leaf = smoothstep( 0.02, 0.13, ( c.g - c.r ) / ( c.r + c.g + c.b + 1e-4 ) ); float lum = dot( c, vec3( 0.2126, 0.7152, 0.0722 ) );
	if ( turned.a < 0.0 ) { float f = ( 1.0 - leaf ) * smoothstep( 0.05, 0.16, max( c.r, c.b ) ); return mix( c * mix( vec3( 1.0 ), green.rgb, leaf ), turned.rgb * clamp( lum * 2.2, 0.35, 1.15 ), f ); }
	return mix( c * mix( vec3( 1.0 ), vec3( 0.62, 0.53, 0.46 ), uEmSeason.w ), mix( c * green.rgb, turned.rgb * pow( lum / green.a, 0.75 ), turned.a ), leaf );
}
`;

export const LEAF_FRAG = /* glsl */ `
${HEAD('#define EM_SHADOW_TAPS LEAF_TAPS')}
#include <common>
#include <shadowmap_pars_fragment>
${EM_PARS} precision highp sampler2DArray; uniform sampler2DArray tLeaf, tLeafN;
in vec2 vUv; flat in vec4 vCut; in vec3 vT, vB, vN, vBent, vWp; flat in vec4 vGreen, vTurned, vMat; in vec4 vLight; in vec3 vAmb0, vAmb1; in vec2 vSelf; flat in float vCard, vMove, vCells;
${NOISE} ${LEAF_LIGHT} ${COLOR}
void main() {
	vec4 ca = texture( tLeaf, vec3( vUv, vCut.x ), BIAS ); float n = veil(); if ( ca.a * vCut.w < CUT( n ) || n < vCut.y || n >= vCut.z ) discard; vec3 c = ca.rgb; vec4 m = texture( tLeafN, vec3( vUv, vCut.x ), BIAS ); vec2 t = vec2( m.r, m.a ) * 2.0 - 1.0; float leaf; vec3 alb = seasonColor( c, vGreen, vTurned, leaf );
	float mass = vMat.w; vec3 bent = normalize( vBent ), N = normalize( normalize( vT ) * t.x + normalize( vB ) * t.y + normalize( vN ) * sqrt( max( 1.0 - dot( t, t ), 0.05 ) ) * ( 1.0 - 0.45 * mass ) + bent * ( 0.20 + 0.90 * mass ) ), V = normalize( cameraPosition - vWp );
	// Near the player the shadow maps resolve single branches; farther out the crown shades itself by its measured depth.
	vec3 L = uEmSunDir; float rel = dot( ca.rgb, vec3( 0.2126, 0.7152, 0.0722 ) ) / vGreen.a, self = exp( - 1.1 * max( vLight.y - vLight.z * dot( normalize( bent + N * ( 0.35 + 0.65 * mass ) ), L ), 0.0 ) ), sun = 1.0;
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
		sun = emSunShadow( vWp + L * mix( 0.30, vLight.w, vSelf.y ), N ) * mix( 1.0, self, vSelf.y );
	#else
		sun = self;
	#endif
	sun = mix( fleck( sun, rel ), sun, vCard ) * emCloudShadow( vWp );
	vec3 glow = uEmSunColor * emCloudShadow( vWp ) * exp( - max( vLight.y - vLight.z * dot( bent, L ), 0.0 ) * 0.55 ) * vec3( 0.028, 0.032, 0.020 );
	float wet = uEmWeather.x * vSelf.x; alb *= mix( vec3( 1.0 ), vec3( 0.80, 0.98, 0.66 ), wet ); float snow = uEmWeather.z * smoothstep( 0.25, 0.75, N.y * 0.7 + bent.y * 0.4 + ( leaf - 0.5 ) * 0.1 ) * vSelf.x; alb = mix( alb, vec3( 0.84, 0.87, 0.92 ), min( snow * 1.25, 0.95 ) );
	float g = 0.5 + 0.5 * N.y; vec3 col = leafLight( alb, vCells > 0.0 ? skyAlbedo( alb, rel ) : skyAlbedoDense( alb, rel ), N, V, mix( vAmb1, vAmb0, g ) + glow, mix( vAmb0, vAmb1, g ) + glow, sun, vMat.y * leaf * ( 1.0 - snow ), vMat.x * leaf, mix( vec3( 1.15, 1.18, 0.60 ), vec3( 1.25, 1.0, 0.6 ), clamp( vTurned.a, 0.0, 1.0 ) ), mass );
	if ( vCells > 0.0 ) col += mirrored( glint( vUv, vMat.z, vCells ), normalize( bent + vec3( 0.0, 0.8, 0.0 ) ), V, sun, vMat.x ) * leaf * ( 1.0 - vCard ) * ( 1.0 - snow );
	gl_FragColor = vec4( emAtmosphere( col, vWp ), vMove );
}`;

/** Impostor bake: relative brightness, normal in the picture plane, alpha | optical depth, its directionality, wood, ambient occlusion. */
export const LEAF_BAKE_FRAG = /* glsl */ `
precision highp sampler2DArray; uniform sampler2DArray tLeaf, tLeafN; in vec2 vUv; flat in vec4 vCut; in vec3 vT, vB, vN, vBent, vWp; flat in vec4 vGreen, vTurned, vMat; in vec4 vLight; uniform mat3 uFrame;
layout( location = 0 ) out vec4 o0; layout( location = 1 ) out vec4 o1;
void main() {
	vec4 c = texture( tLeaf, vec3( vUv, vCut.x ) ); if ( c.a * vCut.w < 0.05 + 0.84 * fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) ) ) discard; vec4 m = texture( tLeafN, vec3( vUv, vCut.x ) ); vec2 t = vec2( m.r, m.a ) * 2.0 - 1.0;
	float leaf = smoothstep( 0.02, 0.13, ( c.g - c.r ) / ( c.r + c.g + c.b + 1e-4 ) ), lum = dot( c.rgb, vec3( 0.2126, 0.7152, 0.0722 ) ); if ( vTurned.a < 0.0 ) leaf = 1.0;
	vec3 N = normalize( normalize( vT ) * t.x + normalize( vB ) * t.y + normalize( vN ) * 0.75 * sqrt( max( 1.0 - dot( t, t ), 0.05 ) ) + normalize( vBent ) * 0.8 ); vec3 v = N * uFrame;
	o0 = vec4( clamp( lum / vGreen.a * 0.4, 0.0, 1.0 ), v.xy * 0.5 + 0.5, 1.0 ); o1 = vec4( vLight.y / 5.0, vLight.z / 3.0, 1.0 - leaf, vLight.x );
}`;

/* ------------------------------------------------------------------ wood ------------------------------------------------------------------ */

/** Half tubes that always face the viewer: the outline of a full cylinder for half the triangles. Segments bend through a middle ring. */
export const WOOD_VERT = (o: { strips: number; caster?: boolean; bake?: boolean }): string => /* glsl */ `
${HEAD(`#define STRIPS ${o.strips}\n${o.caster ? '#define CASTER\n#define FIXED_VIEW\n' : ''}${o.bake ? '#define BAKE\n#define FIXED_VIEW\n' : ''}`)}
#include <common>
${EM_PARS} ${COMMON} uniform vec3 uView; ${TRAIL} in uvec2 aInst;
out vec4 vCyl; out vec3 vFront, vSide, vAxis, vWp; flat out vec4 vBark; flat out vec2 vRange; out vec2 vLight2; ${o.caster || o.bake ? '' : 'out vec4 vVis; flat out float vVisOut; out float vMove;'}
void main() {
	loadPlant( int( aInst.x ) ); int per = ( STRIPS + 1 ) * 3, rec = int( aInst.y ) + gl_VertexID / per, k = gl_VertexID % per; float u = float( k % 3 ) * 0.5, th = ( float( k / 3 ) / float( STRIPS ) * 2.0 - 1.0 ) * 1.5707963;
	ivec2 g = ivec2( ( rec * 2 ) % ${GEO_W}, ( rec * 2 ) / ${GEO_W} ); uvec4 a = texelFetch( tGeo, g, 0 ), b = texelFetch( tGeo, g + ivec2( 1, 0 ), 0 ); gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 );
	vCyl = vec4( 0.0 ); vFront = vSide = vAxis = vWp = vec3( 0.0 ); vBark = vec4( 0.0 ); vRange = vLight2 = vec2( 0.0 ); ${o.caster || o.bake ? '' : 'vVis = vec4( 0.0 ); vVisOut = 0.0; vMove = 1.0;'} if ( a.w == 0u ) return;
	vec3 pa = unpackPos( a.x, a.y & 65535u ), pb = vec3( ( float( a.y >> 16 ) / 65535.0 - 0.5 ) * 2.0 * P.m0.x, float( a.z & 65535u ) / 65535.0 * P.m0.y - 1.0, ( float( a.z >> 16 ) / 65535.0 - 0.5 ) * 2.0 * P.m0.x );
	float rs = sqrt( P.sc.x * P.sc.y ), ra = float( a.w & 65535u ) / 65535.0 * 2.0 * rs, rb = float( a.w >> 16 ) / 65535.0 * 2.0 * rs; uint fl = b.z >> 24; bool trunk = ( fl & 1u ) != 0u, twig = ( fl & 2u ) != 0u;
	if ( ! trunk && CROWN_CUT && min( pa.y, pb.y ) < P.yb * 0.72 ) return; vec3 fa = trunk ? onTrunk( pa ) : place( pa ), fb = trunk ? onTrunk( pb ) : place( pb ), Ta = turn( normalize( octDecode( b.x ) * scaleAt( pa.y ) ) ), Tb = turn( normalize( octDecode( b.x >> 16 ) * scaleAt( pb.y ) ) ), f = mix( fa, fb, u ); float r = mix( ra, rb, u ), d = distance( P.pos + fa, uEye.xyz ), len = distance( fa, fb ); vec3 T = normalize( mix( Ta, Tb, u ) + ( fb - fa ) * ( u == 0.5 ? 1.2 / max( len, 1e-4 ) : 0.0 ) ); if ( u == 0.5 ) f += ( Ta - Tb ) * len * 0.125; vRange = vec2( 0.0, 1.0 );
	#if ! defined( BAKE )
		#ifndef CASTER
			if ( twig ) vRange.y = 1.0 - smoothstep( uLod.x - uLod.y, uLod.x, d ); vRange.y = min( vRange.y, 1.0 - smoothstep( uLod.z - uLod.w, uLod.z, farness() ) ); if ( vRange.y <= 0.0 ) return;
		#else
			if ( twig ) return;
		#endif
		// thinner than a pixel: keep some of the twigs at one pixel each, so that the amount of wood in view stays right
		float px = uEye.w * d * 0.45, m = max( ra, rb ); if ( m < px ) { if ( hash1( float( rec ) * 0.0137 + P.seed ) > m / px ) return; r = max( r, px ); }
	#endif
	vec3 C = P.pos + f; float amp = swing( f ); C += emSway( C, uEmTime ) * amp;
	#ifdef FIXED_VIEW
		vec3 V = uView, Va = uView, Vb = uView;
	#else
		vec3 V = normalize( cameraPosition - C ), Va = normalize( cameraPosition - P.pos - fa ), Vb = normalize( cameraPosition - P.pos - fb );
	#endif
	vec3 side = cross( T, V ); float sl = length( side ); side = sl > 1e-3 ? side / sl : normalize( cross( T, vec3( 0.31, 0.2, 0.93 ) ) ); vec3 front = cross( side, T ), n = front * cos( th ) + side * sin( th );
	// angle around the branch, counted from a direction that belongs to the tree and not to the viewer
	vec3 up = trunk ? vec3( 0.0, 0.0, 1.0 ) : vec3( 0.12, 1.0, 0.07 ); up = turn( up );
	vec3 xa = normalize( cross( Ta, up ) ), ya = cross( xa, Ta ), xb = normalize( cross( Tb, up ) ), yb = cross( xb, Tb ), sa = normalize( cross( Ta, Va ) + 1e-5 ), sb = normalize( cross( Tb, Vb ) + 1e-5 ), na = cross( sa, Ta ), nb = cross( sb, Tb );
	float A = atan( dot( na, ya ), dot( na, xa ) ), Bq = atan( dot( nb, yb ), dot( nb, xb ) ); Bq += round( ( A - Bq ) / TAU ) * TAU; float at = mix( A, Bq, u );
	if ( trunk ) { float ph = at + th, y = max( f.y, 0.0 ), fl2 = exp( - y / ( 0.9 * r + 0.12 ) ); r *= 1.0 + fl2 * ( 0.42 + 0.34 * sin( ph * 5.0 + P.seed * 20.0 ) * sin( ph * 2.0 + P.seed * 9.0 ) ) + 0.045 * sin( ph * 3.0 + f.y * 0.8 + P.seed * 6.0 ); }
	vWp = C + n * r; vFront = front; vSide = side; vAxis = T; float rep = float( ( b.z >> 16 ) & 255u ), v0 = float( b.y & 65535u ) / 65535.0 * 64.0, v1 = float( b.y >> 16 ) / 65535.0 * 64.0; if ( trunk ) { v0 += lift( pa.y ) - pa.y; v1 += lift( pb.y ) - pb.y; } else { v0 *= P.k1; v1 *= P.k1; } v0 *= P.sc.y; v1 *= P.sc.y; vec4 w = texelFetch( tSpec, ivec2( 7, P.sp ), 0 );
	vCyl = vec4( sin( th ), at, mix( v0, v1, u ) / w.z, f.y ); vBark = vec4( w.y, max( 1.0, round( rep * rs ) ), P.seed, max( ra, rb ) ); vLight2 = vec2( mix( float( b.z & 255u ), float( ( b.z >> 8 ) & 255u ), u ) / 255.0, 0.0 ); vLight2.x = mix( 1.0, vLight2.x, mix( 0.35, 1.0, texelFetch( tSpec, ivec2( 0, P.sp ), 0 ).w ) );
	${o.caster || o.bake ? '' : 'vVis = emVisCoeffs( vWp + n * 0.7 ); vVisOut = unbaked( vWp ); vMove = trail( amp, vWp );'} gl_Position = projectionMatrix * ( viewMatrix * vec4( vWp, 1.0 ) );
}`;

export const WOOD_CUT_FRAG = 'void main() { gl_FragColor = vec4( 1.0 ); }';

const BARK = /* glsl */ `
precision highp sampler2DArray; uniform sampler2DArray tBark, tBarkN; in vec4 vCyl; in vec3 vFront, vSide, vAxis, vWp; flat in vec4 vBark; flat in vec2 vRange; in vec2 vLight2;
void bark( out vec3 alb, out vec3 N, out vec3 Ng ) {
	float s = clamp( vCyl.x, - 0.999, 0.999 ), a = vCyl.y + asin( s ); vec3 uv = vec3( a / 6.2831853 * vBark.y, vCyl.z, vBark.x ); vec2 sq = vec2( vBark.y / ( 6.2831853 * sqrt( 1.0 - s * s * 0.96 ) ), 1.0 ), dx = dFdx( vCyl.xz ) * sq, dy = dFdy( vCyl.xz ) * sq;
	alb = textureGrad( tBark, uv, dx, dy ).rgb; vec4 m = textureGrad( tBarkN, uv, dx, dy ); vec2 t = vec2( m.r, m.a ) * 2.0 - 1.0; Ng = normalize( normalize( vFront ) * sqrt( 1.0 - s * s ) + normalize( vSide ) * s ); vec3 T = normalize( cross( vAxis, Ng ) );
	N = normalize( Ng * sqrt( max( 1.0 - dot( t, t ), 0.05 ) ) + T * t.x + normalize( vAxis ) * t.y );
}
`;
export const WOOD_FRAG = /* glsl */ `
${HEAD('#define EM_SHADOW_TAPS WOOD_TAPS')}
#include <common>
#include <shadowmap_pars_fragment>
${EM_PARS} ${NOISE} ${BARK} in vec4 vVis; flat in float vVisOut; in float vMove;
void main() {
	if ( vRange.y < 1.0 && veil() >= vRange.y ) discard;
	vec3 alb, N, Ng; bark( alb, N, Ng ); alb *= ( 0.86 + 0.28 * fract( vBark.z * 7.3 ) ) * mix( 0.5, 1.0, smoothstep( 0.008, 0.07, vBark.w ) ); float near = exp( - max( vCyl.w, 0.0 ) * 1.6 ); alb *= mix( vec3( 1.0 ), vec3( 0.80, 0.80, 0.70 ), near * step( 0.05, vBark.w ) ); // splashed soil and algae at the foot
	float rough = 0.9, metal = 0.0; emWeatherSurface( alb, rough, metal, vWp, Ng, vVis, 1.0, 1.0 ); vec3 L = uEmSunDir, V = normalize( cameraPosition - vWp ); float sun = emCloudShadow( vWp );
	sun *= mix( smoothstep( 0.12, 0.80, vLight2.x ), 1.0, exp( - max( vCyl.w - 2.0, 0.0 ) * 0.5 ) );
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
		sun *= emSunShadow( vWp + L * 0.04, Ng );
	#endif
	float ao = mix( mix( 1.0, vLight2.x, 0.35 ), vLight2.x, vVisOut ) * mix( 0.55, 1.0, smoothstep( 0.0, 0.5, vCyl.w ) ); vec3 E = uEmSunColor * sun * max( dot( N, L ), 0.0 ) * smoothstep( - 0.05, 0.12, dot( Ng, L ) ) + ( emAmbientIrradiance( vWp, N, vVis ) * ao + emLampIrradiance( vWp ) * 0.7 );
	vec3 H = normalize( L + V ); float wet = 1.0 - rough; vec3 col = alb * RECIPROCAL_PI * E + uEmSunColor * sun * max( dot( N, L ), 0.0 ) * pow( max( dot( N, H ), 0.0 ), mix( 8.0, 60.0, wet ) ) * 0.05 * wet;
	gl_FragColor = vec4( emAtmosphere( col, vWp ), vMove );
}`;
export const WOOD_BAKE_FRAG = /* glsl */ `
#include <common>
${BARK} uniform mat3 uFrame; layout( location = 0 ) out vec4 o0; layout( location = 1 ) out vec4 o1;
void main() { vec3 alb, N, Ng; bark( alb, N, Ng ); vec3 v = N * uFrame; o0 = vec4( clamp( dot( alb, vec3( 0.2126, 0.7152, 0.0722 ) ) / 0.18 * 0.4, 0.0, 1.0 ), v.xy * 0.5 + 0.5, 1.0 ); o1 = vec4( ( 0.25 + ( 1.0 - vLight2.x ) * 2.4 ) / 5.0, 0.0, 1.0, vLight2.x * 0.8 ); }`;

/* ---------------------------------------------------------------- impostors ---------------------------------------------------------------- */

/**
 * One quad per plant. Pictures were taken from four sides at the horizon (used mirrored for the opposite sides), four sides from
 * 45° above and from straight above; see impostor.ts for the layout of a cell. As shadow caster the "viewer" is the sun.
 */
export const IMP_VERT = (o: { caster?: boolean }): string => /* glsl */ `
${HEAD(o.caster ? '#define CASTER' : '')}
#define PAD ${PAD.toFixed(3)}
#include <common>
${EM_PARS} ${COMMON} uniform float uSmallEnd; in uint aInst; flat out vec2 vSize;
flat out vec4 vFrame; out vec2 vQ; flat out vec4 vShow; flat out float vGloss, vBare; flat out vec3 vLift; flat out vec4 vBand; // uv origin of both pictures | mirror a, mirror b, blend, elevation row
${o.caster ? '' : /* glsl */ `
out vec3 vWp; flat out vec4 vLeaf, vAutumn, vWood, vTurn, vPetal; flat out vec3 vR, vU, vD; out vec3 vAmb, vAmbLow, vIns; out vec4 vMisc; flat out vec3 vMid, vRad;
#ifdef USE_SHADOWMAP
	#if NUM_DIR_LIGHT_SHADOWS > 0
		uniform mat4 directionalShadowMatrix[ NUM_DIR_LIGHT_SHADOWS ];
	#endif
#endif`}
void main() {
	loadPlant( int( aInst ) ); vec2 q = vec2( gl_VertexID & 1, ( gl_VertexID >> 1 ) & 1 ); vec4 cell = texelFetch( tModel, ivec2( 2, P.model ), 0 ), box = texelFetch( tModel, ivec2( 3, P.model ), 0 ); float Rb = cell.z * P.sc.x, H0 = cell.w * P.sc.y, H = lift( cell.w ) * P.sc.y; vec3 mid = P.pos + vec3( 0.0, H * 0.5, 0.0 );
	#ifdef CASTER
		vec3 D = uEmSunDir; float show = 1.0;
	#else
		vec3 D = uEye.xyz - mid; float dist = length( D ); D /= max( dist, 1e-3 ); float show = smoothstep( uLod.z - uLod.w, uLod.z, farness() ); if ( P.m1.y > 0.5 ) show *= 1.0 - smoothstep( uSmallEnd * 0.8, uSmallEnd, dist ); if ( show <= 0.0 ) { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); return; }
	#endif
	vec2 h = normalize( D.xz + vec2( 1e-5, 0.0 ) ); float el = asin( clamp( D.y, - 1.0, 1.0 ) ) + ( hash1( P.seed + 0.9 ) - 0.5 ) * 0.10; int row = el < 0.38 ? 0 : el < 1.15 ? 1 : 2; float e = float( row ) * 0.7853982;
	// azimuth of the viewer in the frame of the model
	float az = atan( P.c * h.y + P.s * h.x, P.c * h.x - P.s * h.y ) / TAU; vec2 o0, o1; vec4 sh = vec4( 1.0, 1.0, 0.0, float( row ) );
	if ( row == 0 ) { float k = az * 8.0 + 8.0, i = floor( k ), f = k - i; int a = int( i ) % 8, b = ( a + 1 ) % 8; sh.z = smoothstep( 0.36, 0.64, f ); sh.x = a >= 4 ? - 1.0 : 1.0; sh.y = b >= 4 ? - 1.0 : 1.0; o0 = vec2( float( a % 4 ) * box.x, 0.0 ); o1 = vec2( float( b % 4 ) * box.x, 0.0 ); vSize = box.xy; }
	else if ( row == 1 ) { float k = az * 4.0 + 4.0, i = floor( k ), f = k - i; int a = int( i ) % 4, b = ( a + 1 ) % 4; sh.z = smoothstep( 0.36, 0.64, f ); o0 = vec2( float( a ) * box.x, box.y ); o1 = vec2( float( b ) * box.x, box.y ); vSize = box.xz; }
	else { o0 = o1 = vec2( 4.0 * box.x, 0.0 ); vSize = box.xw; }
	vec3 R = vec3( h.y, 0.0, - h.x ), up = vec3( 0.0, cos( e ), 0.0 ) - vec3( h.x, 0.0, h.y ) * sin( e ), N = vec3( h.x * cos( e ), sin( e ), h.y * cos( e ) ); float hv = 0.5 * H * cos( e ) + Rb * sin( e ), hv0 = 0.5 * H0 * cos( e ) + Rb * sin( e );
	// the picture shows the model as it was grown: move its crown base (seen from this height) to the one of this tree
	float rim = Rb * sin( e ), m0 = 0.5 + ( ( P.yb * P.sc.y - 0.5 * H0 ) * cos( e ) - rim ) / ( 2.0 * hv0 ), m1 = 0.5 + ( ( P.yt * P.sc.y - 0.5 * H ) * cos( e ) - rim ) / ( 2.0 * hv ); m0 = clamp( m0, 0.002, 0.99 ); m1 = clamp( m1, 0.002, 0.99 ); vLift = row == 2 ? vec3( 0.5, 1.0, 1.0 ) : vec3( m1, m0 / m1, ( 1.0 - m0 ) / ( 1.0 - m1 ) );
	vBand = vec4( 2.0 * hv / ( 0.055 * H + 0.2 ), row == 2 ? 1.0 : hv * P.sc.y / ( hv0 * P.sc.x ), P.seed * 40.0, P.m1.y < 0.5 ? Rb * 24.0 : 0.0 ); // bands of the crown per frame, picture per frame without squeezing, phase, leaves across
	if ( row == 2 ) { R = turn( vec3( 1.0, 0.0, 0.0 ) ); up = turn( vec3( 0.0, 0.0, - 1.0 ) ); N = vec3( 0.0, 1.0, 0.0 ); hv = Rb; }
	vec3 wp = mid + ( R * ( q.x * 2.0 - 1.0 ) * Rb + up * ( q.y * 2.0 - 1.0 ) * hv ) * PAD; if ( row == 0 && q.y > 0.5 ) wp += emSway( wp, uEmTime ) * swing( vec3( 0.0, H, 0.0 ) );
	vFrame = vec4( cell.xy + o0, cell.xy + o1 ); vQ = ( q - 0.5 ) * PAD + 0.5; vShow = sh; gl_Position = projectionMatrix * ( viewMatrix * vec4( wp, 1.0 ) );
${o.caster ? '' : /* glsl */ `
	vWp = wp; vR = R; vU = up; vD = N; loadSeason( 0.5, 0.55 ); vec4 t0 = texelFetch( tSpec, ivec2( 5, P.sp ), 0 ), mat = texelFetch( tSpec, ivec2( 4, P.sp ), 0 ), w = texelFetch( tSpec, ivec2( 7, P.sp ), 0 ); vec3 mean = texelFetch( tTile, ivec2( 2, int( t0.z ) ), 0 ).rgb;
	vPetal = vec4( flowerTint( P.sp, P.seed ) * 0.80, S.bloom * mat.w ); vLeaf = vec4( mean * S.green, mat.z ); vAutumn = vec4( S.turned, S.st - 0.10 ); vGloss = mat.y; vBare = unbaked( mid ); vWood = vec4( texelFetch( tSpec, ivec2( 11, P.sp ), 0 ).rgb * ( 0.86 + 0.28 * fract( P.seed * 7.3 ) ), show ); vTurn = vec4( S.k, S.amount, P.crowd, hash1( P.seed + 0.4 ) );
	float y = clamp( ( wp.y - P.pos.y ) / H, 0.0, 1.0 ); vec4 vis = emVisCoeffs( wp + N * Rb * 1.1 + vec3( 0.0, 1.0, 0.0 ) );
	// A wood closes over its own floor: the lower a point between crowded trees, the less sky and sun reach it.
	float deep = deepness( wp, y ), veiled = P.crowd;
		#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 2
			vec3 sc = ( directionalShadowMatrix[ NUM_DIR_LIGHT_SHADOWS - 1 ] * vec4( mid, 1.0 ) ).xyz; vec2 se = abs( sc.xy - 0.5 ); veiled *= smoothstep( 0.40, 0.48, max( se.x, se.y ) ); // beyond the last shadow map
		#endif
		vec3 lamp = emLampIrradiance( wp ) * 0.5; vAmb = emAmbientIrradiance( wp, normalize( N * 0.6 + vec3( 0.0, 1.0, 0.0 ) ), vis ) * deep + lamp; vAmbLow = emAmbientIrradiance( wp, normalize( N * 0.8 - vec3( 0.0, 1.0, 0.0 ) ), vis ) * deep + lamp;
	vec3 f0 = emAtmosphere( vec3( 0.0 ), wp ); vIns = f0; vMisc = vec4( emAtmosphere( vec3( 1.0 ), wp ).g - f0.g, emCloudShadow( mid ) * mix( 1.0, smoothstep( 0.35, 0.85, y + uEmSunDir.y * 0.25 ), veiled * ( row == 0 ? 1.0 : 0.35 ) ), emOpen( vis ), P.seed ); float ca = P.yt * P.sc.y, ch = max( H - ca, 0.2 ) * 0.5; vMid = P.pos + vec3( 0.0, ca + ch, 0.0 ); vRad = vec3( Rb, ch * 1.05, Rb );`}
}`;

/** From the picture proper (0 … 1) to its frame with the rim. */
const FRAMED = `#define PAD ${PAD.toFixed(3)}\n#define INSIDE( q ) clamp( ( ( q ) - 0.5 ) / PAD + 0.5, 0.004, 0.996 )\n`;
const LIFT = 'float lifted( float y ) { return y < vLift.x ? y * vLift.y : 1.0 - ( 1.0 - y ) * vLift.z; }';
/** A crown whose base was moved would be squeezed like a picture on rubber, and its leaves drawn out into stripes. So it is laid in bands about a metre high:
 *  inside a band the leaves keep their shape, from band to band a piece of the picture is left out (or comes twice). The seams wander and are dithered. */
const BANDS = `float banded( vec2 q, float n ) {
	if ( q.y < vLift.x ) return q.y * vLift.y;
	float d = 1.0 - q.y, D = 1.0 - vLift.x, j = 1.0 + 0.40 * sin( q.x * 11.0 + vBand.z ) + 0.18 * sin( q.x * 29.0 - vBand.z * 1.7 ), i = floor( d * vBand.x + j + 0.35 * ( n - 0.5 ) ) - j, a = clamp( ( i + clamp( ( i + 0.5 ) / ( vBand.x * D ), 0.0, 1.0 ) ) / vBand.x, 0.0, D );
	return clamp( 1.0 - a * vLift.z - ( d - a ) * vBand.y, 0.0, 1.0 );
}`;
export const IMP_CUT_FRAG = /* glsl */ `
uniform sampler2D tImpA; flat in vec2 vSize; flat in vec4 vFrame; in vec2 vQ; flat in vec4 vShow; flat in vec3 vLift; ${NOISE} ${FRAMED} ${LIFT}
void main() { vec2 q = vec2( vShow.x < 0.0 ? 1.0 - vQ.x : vQ.x, lifted( vQ.y ) ); if ( texture( tImpA, vFrame.xy + INSIDE( q ) * vSize ).a < 0.42 ) discard; gl_FragColor = vec4( 1.0 ); }`;

export const IMP_FRAG = /* glsl */ `
${HEAD('#define EM_SHADOW_TAPS 1')}
#include <common>
#include <shadowmap_pars_fragment>
${EM_PARS} ${NOISE} uniform sampler2D tImpA, tImpB; flat in vec2 vSize; flat in vec4 vFrame; in vec2 vQ; flat in vec4 vShow; in vec3 vWp; flat in vec4 vLeaf, vAutumn, vWood, vTurn, vPetal; flat in vec3 vR, vU, vD; in vec3 vAmb, vAmbLow, vIns; in vec4 vMisc; flat in vec3 vMid, vRad; flat in float vGloss, vBare; flat in vec3 vLift; flat in vec4 vBand; ${LEAF_LIGHT} ${FRAMED} ${BANDS}
// Single leaves for pictures that are seen larger than they were taken: brightness and whether there is a leaf at all, two layers of small ovals.
vec2 oval( vec2 p, float s ) { vec2 i = floor( p ), f = p - i - 0.5; float h = cellHash( i, s ), k = h * 3.6 - 1.8; f = vec2( f.x + f.y * k, f.y - f.x * k ) / vec2( 0.60, 0.34 ); return vec2( fract( h * 57.3 ), 1.0 - smoothstep( 0.55, 1.15, dot( f, f ) / ( 1.0 + k * k ) ) ); }
void main() {
	float n = veil(); if ( n < 1.0 - vWood.a ) discard; vec2 s = vSize / PAD; bool b = fract( n * 7.31 ) < vShow.z; float mir = b ? vShow.y : vShow.x; vec2 q = vec2( mir < 0.0 ? 1.0 - vQ.x : vQ.x, banded( vQ, fract( n * 3.7 + 0.2 ) ) ), uv = ( b ? vFrame.zw : vFrame.xy ) + INSIDE( q ) * vSize; s *= vec2( 0.55, 0.55 * vBand.y ); vec2 dx = dFdx( vQ ) * s, dy = dFdy( vQ ) * s; // sharper than one frame can show, the temporal filter resolves it
	vec4 A = textureGrad( tImpA, uv, dx, dy ); float soft = fract( n + 0.37 ), grain = 1.0; vec2 pm = vec2( dot( vWp - vMid, vR ), dot( vWp - vMid, vU ) ); float fine = 1.0 - smoothstep( 0.065, 0.135, length( dFdx( pm ) ) );
	if ( fine > 0.0 ) { vec2 u = oval( mat2( 0.88, 0.47, - 0.47, 0.88 ) * pm * 7.0, vMisc.w ), w = oval( mat2( 0.62, - 0.78, 0.78, 0.62 ) * pm * 6.3 + 9.4, vMisc.w + 0.31 ); float in1 = u.y, in2 = w.y * ( 1.0 - in1 ), gap = ( 1.0 - in1 ) * ( 1.0 - w.y ); grain = mix( 1.0, ( 0.82 + 0.62 * u.x ) * in1 + ( 0.62 + 0.50 * w.x ) * in2 + 0.42 * gap, fine * 0.85 ); soft = mix( soft, clamp( 0.55 - 0.45 * u.x * in1 + 0.5 * gap + ( soft - 0.5 ) * 0.3, 0.0, 1.0 ), fine ); }
	if ( A.a < mix( 0.22, 0.78, soft ) + ( 1.0 - vTurn.y ) * 0.12 ) discard; vec4 B = textureGrad( tImpB, uv, dx, dy ) / A.a; A.rgb /= A.a;
	vec2 t = A.gb * 2.0 - 1.0; t.x *= mir; vec3 N = normalize( vR * t.x + vU * t.y + vD * sqrt( max( 1.0 - dot( t, t ), 0.02 ) ) ), L = uEmSunDir, V = normalize( cameraPosition - vWp ), alb = mix( mix( vLeaf.rgb, vAutumn.rgb, smoothstep( 0.34, 0.80, vAutumn.a + 0.42 * B.a * 1.5 * min( vAutumn.a + 0.10, 1.0 ) - 0.12 ) ), vWood.rgb, B.b ) * A.r * 2.5; alb *= mix( 0.78, 1.22, smoothstep( 0.12, 0.62, A.r ) ) * mix( grain, 1.0, B.b );
	if ( vPetal.a > 0.0 ) alb = mix( alb, vPetal.rgb * clamp( 0.45 + A.r * 1.4, 0.0, 1.15 ), smoothstep( 0.78 - vPetal.a, 0.98 - vPetal.a, B.a * 0.75 + N.y * 0.22 + 0.12 + ( cellHash( floor( q * vRad.x * 5.0 ), vMisc.w ) - 0.5 ) * 0.35 ) * ( 1.0 - B.b ) );
	float tau = max( B.r * 5.0 - B.g * 3.0 * dot( N, L ), 0.0 ), sun = exp( - tau );
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 2
		vec3 e = ( vWp - vMid ) / vRad, l = L / vRad, o3 = e + vD / vRad * ( sqrt( max( 1.0 - dot( e, e ), 0.0 ) ) * vRad.x * 0.85 ) * ( 1.0 - B.b ) + ( N - vD ) * 0.10; // seen from here the crown is a rounded thing, not a board
			float bq = dot( o3, l ), cq = dot( l, l ), dq = bq * bq - cq * ( dot( o3, o3 ) - 1.1 ); sun *= emSunShadow( vMid + o3 * vRad + L * ( dq > 0.0 ? max( ( sqrt( dq ) - bq ) / cq, 0.0 ) + 0.6 : 0.6 ), N );
	#endif
	sun = mix( fleck( sun, A.r * 2.5 ), sun, B.b ) * vMisc.y;
	float snow = uEmWeather.z * smoothstep( 0.1, 0.8, N.y ) * smoothstep( 0.2, 0.6, B.a ) * vMisc.z; alb = mix( alb * mix( vec3( 1.0 ), vec3( 0.80, 0.98, 0.66 ), uEmWeather.x * ( 1.0 - B.b ) ), vec3( 0.80, 0.83, 0.88 ), min( snow * 1.2, 0.9 ) );
	vec3 occ = pow( vec3( max( B.a, 0.02 ) ), mix( vec3( 1.12, 1.00, 1.30 ), vec3( 1.00, 1.16, 1.40 ), vTurn.x ) + 0.10 * vBare ), glow = uEmSunColor * vMisc.y * exp( - tau * 0.55 ) * vec3( 0.028, 0.032, 0.020 ) * ( 1.0 - B.b ), up = mix( vAmbLow, vAmb, 0.5 + 0.5 * N.y ) * occ + glow, dn = mix( vAmb, vAmbLow, 0.5 + 0.5 * N.y ) * occ + glow;
	vec3 col = leafLight( alb, vBand.w > 0.0 ? skyAlbedo( alb, A.r * 2.5 ) : skyAlbedoDense( alb, A.r * 2.5 ), N, V, up, dn, sun, vLeaf.a * ( 1.0 - B.b ) * ( 1.0 - snow ), vGloss * ( 1.0 - B.b ), mix( vec3( 1.15, 1.18, 0.60 ), vec3( 1.25, 1.0, 0.6 ), vTurn.x ), 1.0 );
	if ( vBand.w > 0.0 ) col += mirrored( glint( q, vMisc.w, vBand.w ), normalize( N + vec3( 0.0, 0.8, 0.0 ) ), V, sun, vGloss ) * 0.7 * ( 1.0 - B.b ) * ( 1.0 - snow );
	gl_FragColor = vec4( col * vMisc.x + vIns, 1.0 );
}`;

/** Uniform set for a material that uses the shared light, sharing everything else by reference. */
export function litUniforms(own: Record<string, THREE.IUniform>): Record<string, THREE.IUniform> { return Object.assign(THREE.UniformsUtils.clone(THREE.UniformsLib.lights), G, own) as Record<string, THREE.IUniform>; }
