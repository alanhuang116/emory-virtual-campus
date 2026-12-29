import * as THREE from 'three';
import type { GameContext, QualitySettings } from '../../core/types.ts';
import { G } from '../../render/globals.ts';
import { plainHeight } from '../cushion.ts';
import { leafGeometry, shadeMaterial, stride } from './clumps.ts';
import { Hold, Pool, type Late } from './pool.ts';
import { LENS_PARS, litUniforms } from './shaders.ts';
import { SWAY_GLSL } from './sway.ts';
import { GROUND_SUN, HASH } from './turf.ts';

/**
 * What grows wild: on the floor of the woods groups of Christmas fern (Polystichum acrostichoides), mats of ivy and the seedlings of the trees, and on some retaining walls ivy (Hedera helix) or
 * Boston ivy (Parthenocissus tricuspidata).  The woods plant themselves round the player (Wild below), the walls are planted by tools/vegetation/climbers.py.  As with the lily turf in the beds
 * (clumps.ts) no leaf is stored: number and seed of the clump give its place, length, bend and colour, and with the distance the leaves become fewer and broader.
 * Only from the quality `medium` on.
 */
const BATCH = 8;
/** Kinds, and marks in the fourth word of a clump: rank (8 bits), size in 1/40 (6), kind (2), batch of leaves (5), direction in which a wall faces (8), then these. */
const FERN = 0, IVY = 1, SEEDLING = 2, WALL = 0x20000000, /** Boston ivy */ RED = 0x40000000, /** on the coping of a wall, not on the ground */ LIE = 0x80000000;
interface Reach { /** leaves of a clump of ivy next to the player, distance up to which they are all drawn, distance from which clumps are left out, last clumps on walls, last clumps in the woods, dark ground below them */ leaves: number; near: number; thin: number; walls: number; woods: number; shade: number }
const NONE: Reach = { leaves: 24, near: 2, thin: 10, walls: 0, woods: 0, shade: 0 };
const REACH: Record<QualitySettings['tier'], Reach> = { mini: NONE, low: NONE, medium: { leaves: 72, near: 2.6, thin: 26, walls: 110, woods: 38, shade: 20 }, high: { leaves: 88, near: 3.4, thin: 40, walls: 170, woods: 60, shade: 28 }, ultra: { leaves: 104, near: 4.2, thin: 60, walls: 240, woods: 90, shade: 40 } };
/** Rows of corners of a leaf in the three lists, and how many batches of leaves they hold. */
const ROWS = [5, 3, 2], ROOM = [5000, 12000, 16000];
/** The leaves of Boston ivy catch the eye in autumn: they become fewer and coarser only so many times farther away. */
const MORE = 1.8;
/** Up to this many times `near` a kind is drawn with its finest leaves. */
const SHARP = [3.4, 2.1, 2.4];
const ease = (a: number, b: number, x: number): number => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
/** How many leaves a clump shows at the distance d: the same rule in the shader below. */
const leaves = (kind: number, d: number, R: Reach, size: number, red: boolean): number => (kind === FERN ? 14 - 6 * ease(8, 19, d) : kind === SEEDLING ? 8 : Math.max(8, Math.min(R.leaves, Math.max(R.leaves * ((red ? R.near * MORE : R.near) / d) ** 0.85, 24 - 16 * ease(24, 50, d))) * Math.min(1, size * size)));

const VERT = /* glsl */ `
#define EM_CORE
#include <common>
uniform vec4 uEye, uSpan, uWin; uniform vec3 uFoot, uHere; uniform vec2 uEnd; uniform int uRows; uniform highp sampler2D tMapA; in uvec4 aInst; out vec4 vCol; out vec3 vLeaf;
${LENS_PARS} ${SWAY_GLSL}
${GROUND_SUN} ${HASH}
void main() {
	vec3 base = uintBitsToFloat( aInst.xyz ); uint f = aInst.w, kind = ( f >> 14 ) & 3u; bool fern = kind == ${FERN}u, young = kind == ${SEEDLING}u, wall = ( f & ${WALL}u ) != 0u, red = ( f & ${RED}u ) != 0u; int verts = uRows * 2 - 1;
	uint place = aInst.x ^ ( aInst.z >> 3 ) ^ ( wall ? aInst.y >> 2 : 0u ); float rank = float( f & 255u ) / 255.0, size = float( ( f >> 8 ) & 63u ) / 40.0; int i = int( ( f >> 16 ) & 31u ) * ${BATCH} + gl_VertexID / verts, corner = gl_VertexID % verts;
	uvec3 h1 = pcg( uvec3( place, i, 977 ) ), h2 = pcg( h1 + 77u ), hc = pcg( uvec3( place, 4242, 7 ) ); vec3 r = LOW( h1 ), q = HIGH( h1 ), k = LOW( h2 ), u = HIGH( h2 ), c = LOW( hc ), g = HIGH( hc ); vCol = vec4( 0.0 ); vLeaf = vec3( 0.0 );
	float d = distance( base + vec3( 0.0, 0.15, 0.0 ), uEye.xyz ), n = fern ? mix( 14.0, 8.0, smoothstep( 8.0, 19.0, d ) ) : young ? 8.0 : clamp( max( uSpan.x * pow( uSpan.y * ( red ? ${MORE} : 1.0 ) / d, 0.85 ), mix( 24.0, 8.0, smoothstep( 24.0, 50.0, d ) ) ), 8.0, uSpan.x ), full = n; if ( ! fern && ! young ) n = max( 8.0, n * min( 1.0, size * size ) );
	float keep = min( 1.0, pow( uSpan.z / d, 1.3 ) ), end = wall ? uEnd.x : uEnd.y, s = ( i < 8 ? 1.0 : clamp( ( n - float( i ) ) / ( 0.25 * n ), 0.0, 1.0 ) ) * clamp( ( keep * 1.25 - rank ) / 0.25, 0.0, 1.0 ) * ( 1.0 - smoothstep( end * 0.8, end, d ) ); bool stem = false; if ( red || young ) { float hold = 1.0 - smoothstep( 0.3 + 0.5 * u.x, 0.4 + 0.6 * u.x, uEmSeason.w ); stem = red && hold < 0.5 && float( i ) < 2.0 + 10.0 * min( 1.0, 0.0044 / ( 1.1 * uEye.w * d ) ); if ( ! stem ) s *= hold; }
	if ( s <= 0.02 ) { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); return; }
	float snow = uEmWeather.z, thin = uEye.w * d, wet = uEmWeather.x, v, wide, amp, inside, look = 0.0; vec3 P, T, S, N, alb, up = vec3( 0.0, 1.0, 0.0 );
	int row = corner >> 1; bool tip = corner == verts - 1; float e = tip ? 0.0 : float( corner & 1 ) * 2.0 - 1.0; vec2 off = base.xz - uFoot.xz; float close = length( off ), press = ( 1.0 - smoothstep( 0.12, 0.42, close ) ) * step( abs( base.y - uFoot.y ), 0.4 );
	if ( ! fern ) {
		// ---- ivy on the ground or on a wall, a seedling: blades with lobes, each on a stalk of its own, that turn their faces to the light
		float yaw = float( ( f >> 21 ) & 255u ) * 0.0245437, lay = r.y; vec2 a = fract( vec2( float( i ) * 0.7548776662, float( i ) * 0.5698402910 ) + c.xy + 0.10 * ( u.xy - 0.5 ) ); a = vec2( cos( 6.2831853 * a.y ), sin( 6.2831853 * a.y ) ) * sqrt( a.x ) * size * 0.27;
		vec3 U = vec3( 1.0, 0.0, 0.0 ), W = vec3( 0.0, 0.0, -1.0 ); if ( wall ) { up = vec3( sin( yaw ), 0.0, cos( yaw ) ); U = vec3( up.z, 0.0, - up.x ); W = vec3( 0.0, 1.0, 0.0 ); }
		float len = ( red ? 0.092 : 0.074 ) * ( 0.68 + 0.64 * k.x ) * sqrt( 72.0 / full ) / sqrt( keep ), lift = ( 0.014 + 0.105 * lay * ( 1.0 - 0.35 * dot( a, a ) / ( size * size * 0.073 ) ) ) * size * ( wall ? 0.75 : 1.0 ); len = max( len * s, 1.3 * thin ); P = base + U * a.x + W * a.y + up * lift;
		if ( young ) { float ph = 6.2831853 * ( float( i ) * 0.61803399 + c.x ); W = vec3( cos( ph ), 0.0, sin( ph ) ); len = max( 0.088 * ( 0.65 + 0.7 * k.x ) * s, 1.3 * thin ); lift = size * ( 0.13 + 0.13 * lay ); P = base + up * lift + W * 0.02; }
		if ( ! wall && uRows > 2 && ( f & ${LIE}u ) == 0u ) { vec2 m = P.xz - uHere.xy; if ( max( abs( m.x ), abs( m.y ) ) < uHere.z ) { float h = textureLod( tMapA, ( P.xz - uWin.xy ) * uWin.z, 0.0 ).x; if ( h > - 100.0 ) P.y += clamp( uWin.w + h - base.y + 0.03, - 0.4, 0.4 ); } P.y -= press * lift * 0.75; }
		if ( uRows == 5 ) { v = tip ? 1.0 : row == 0 ? - 0.05 : row == 1 ? 0.40 : row == 2 ? 0.51 : 0.74; wide = row == 0 ? 0.30 : row == 1 ? 0.55 : row == 2 ? 0.29 : 0.21; if ( young ) { v = tip ? 1.0 : float( row ) * 0.25; wide = row == 0 ? 0.10 : row == 1 ? 0.30 : row == 2 ? 0.33 : 0.21; } }
		else if ( uRows == 3 ) { v = tip ? 1.0 : float( row ) * 0.42; wide = row == 0 ? 0.36 : 0.52; if ( young ) wide *= 0.62; } else { v = tip ? 1.0 : 0.0; wide = young ? 0.32 : 0.52; }
		float psi = wall ? ( r.x - 0.5 ) * 2.3 + ( q.y - 0.5 ) * 0.9 : 6.2831853 * r.x, roll = u.x - 0.5; T = wall ? normalize( U * sin( psi ) - W * cos( psi ) + up * ( 0.05 + 0.70 * q.x ) ) : normalize( U * cos( psi ) + W * sin( psi ) + up * ( q.x - 0.62 ) * 0.85 ); if ( young ) T = normalize( W + up * ( 0.30 - 0.75 * q.x ) );
		S = normalize( cross( T, up ) ); S = normalize( S * cos( roll ) + cross( S, T ) * sin( roll ) ); N = normalize( cross( S, T ) ); if ( dot( N, up ) < 0.0 ) N = - N;
		P += T * ( ( v - 0.35 ) * len ) + S * ( e * wide * len ) - N * ( ( 0.13 * max( v - 0.3, 0.0 ) + 0.16 * abs( e ) * wide ) * len ); N = normalize( N + S * ( e * 0.34 ) + T * ( v - 0.4 ) * 0.25 ); amp = ( wall ? 0.004 : 0.006 ) * ( 0.4 + lay ); inside = ( 1.0 - lay ) * 0.92;
		float tone = 0.62 + 0.80 * k.y; vec3 hue = mix( vec3( 0.84, 0.95, 1.18 ), vec3( 1.28, 1.10, 0.78 ), q.z * 0.6 + g.x * 0.4 ); alb = vec3( 0.030, 0.060, 0.0185 ) * hue * tone * ( 0.85 + 0.30 * g.y );
		if ( u.y > 0.90 - 0.10 * uEmSeason.x && lay > 0.45 ) alb = mix( vec3( 0.075, 0.128, 0.030 ), vec3( 0.050, 0.092, 0.024 ), k.y ); alb = mix( alb, vec3( 0.058, 0.040, 0.026 ) * tone, uEmSeason.w * 0.55 * smoothstep( 0.35, 0.9, u.z ) );
		if ( red ) { vec3 green = vec3( 0.046, 0.088, 0.022 ) * hue * tone, turned = mix( vec3( 0.185, 0.026, 0.018 ), vec3( 0.240, 0.082, 0.020 ), smoothstep( 0.45, 0.95, u.z * 0.6 + g.z * 0.4 ) ) * ( 0.55 + 0.75 * k.y ); alb = mix( green, vec3( 0.078, 0.120, 0.034 ) * tone, uEmSeason.x * 0.6 ); alb = mix( alb, turned, clamp( ( uEmSeason.z * 1.35 - 0.55 * u.y - 0.25 * inside ) * 3.0, 0.0, 1.0 ) ); }
		look = 2.0; if ( u.z < 0.045 && lay < 0.6 ) alb = vec3( 0.150, 0.092, 0.042 ) * tone;
		if ( young ) { alb = mix( vec3( 0.054, 0.104, 0.025 ) * hue, mix( vec3( 0.300, 0.190, 0.040 ), vec3( 0.210, 0.060, 0.022 ), step( 0.55, g.x ) ), smoothstep( 0.25, 0.75, uEmSeason.z - 0.3 * g.y ) ) * ( 0.8 + 0.4 * k.y ); inside *= 0.3; amp = 0.018 * size; look = 3.0; if ( i == 0 ) { P = base + up * ( v * size * 0.26 ) + S * ( e * max( 0.0016, 0.5 * thin ) ); alb = vec3( 0.075, 0.058, 0.034 ); N = normalize( uEye.xyz - P ); look = 0.0; } }
		if ( stem ) { float ps = ( r.x - 0.5 ) * 2.4 + ( c.x - 0.5 ) * 0.7; T = U * sin( ps ) + W * cos( ps ); S = cross( up, T ); v = tip ? 1.0 : float( row ) / float( uRows - 1 ); P = base + ( U * a.x + W * a.y ) * 0.8 + up * 0.010 + T * ( ( v - 0.5 ) * 0.34 * size ) + S * ( e * ( 1.0 - 0.6 * v ) * max( 0.0022, 0.55 * thin ) + ( u.y - 0.5 ) * 0.09 * v * v ); N = up; alb = vec3( 0.088, 0.064, 0.046 ) * ( 0.7 + 0.6 * k.y ); amp = 0.0; inside = 0.1; look = 0.0; } // what Boston ivy leaves on the wall in winter
	} else {
		// ---- Christmas fern: a fountain of leathery fronds, evergreen; in winter the old ones lie flat
		float phi = 6.2831853 * ( float( i ) * 0.61803399 + c.x + ( r.x - 0.5 ) * 0.16 ), out1 = fract( float( i ) * 0.7548777 + c.y ), L0 = size * ( 0.36 + 0.20 * r.y ) * s, th = mix( 0.26, 1.12, out1 ) + ( q.y - 0.5 ) * 0.25 + 0.30 * uEmSeason.w * out1 + press * 0.9, bend = mix( 0.60, 1.05, q.x ) + 0.5 * snow; vec2 way = vec2( cos( phi ), sin( phi ) ); way = normalize( way + off / max( close, 0.02 ) * press * 1.5 );
		if ( uRows == 5 ) { v = tip ? 1.0 : row == 0 ? 0.0 : row == 1 ? 0.30 : row == 2 ? 0.58 : 0.83; wide = row == 0 ? 0.42 : row == 1 ? 1.0 : row == 2 ? 0.90 : 0.50; } else if ( uRows == 3 ) { v = tip ? 1.0 : float( row ) * 0.50; wide = row == 0 ? 0.35 : 0.68; } else { v = tip ? 1.0 : 0.05; wide = 0.75; }
		float a1 = th + bend * v, rad = L0 / bend * ( cos( th ) - cos( a1 ) ), up1 = L0 / bend * ( sin( a1 ) - sin( th ) ); T = vec3( way.x * sin( a1 ), cos( a1 ), way.y * sin( a1 ) ); P = base + vec3( way.x * ( 0.02 + rad ), max( up1, - 0.01 ) - 0.01, way.y * ( 0.02 + rad ) );
		S = vec3( - way.y, 0.0, way.x ); float roll = ( u.x - 0.5 ) * 0.7; S = normalize( S * cos( roll ) + cross( T, S ) * sin( roll ) ); N = normalize( cross( S, T ) ); if ( N.y < 0.0 ) N = - N; float hw = max( 0.046 * size * ( 0.8 + 0.4 * k.x ) * mix( 1.0, 0.75, smoothstep( 6.0, 14.0, d ) ) / sqrt( keep ), thin * 0.6 ) * mix( 0.5, 1.0, s ); P += S * ( e * hw * wide ) - N * abs( e ) * hw * 0.25; N = normalize( N + S * e * 0.35 );
		amp = 0.022 * v * v * size; inside = clamp( 1.0 - ( P.y - base.y ) / ( 0.26 * size ), 0.0, 1.0 ) * ( 1.0 - 0.5 * v ); alb = vec3( 0.044, 0.084, 0.0215 ) * mix( vec3( 0.86, 0.95, 1.15 ), vec3( 1.25, 1.10, 0.8 ), q.z * 0.5 + g.x * 0.5 ) * ( 0.72 + 0.56 * k.y ); alb = mix( alb, vec3( 0.080, 0.130, 0.032 ), uEmSeason.x * 0.55 * step( out1, 0.4 ) );
		if ( out1 > 0.86 && u.z < 0.35 + 0.4 * uEmSeason.w ) alb = vec3( 0.135, 0.082, 0.040 ) * ( 0.7 + 0.5 * k.y ); look = 1.0;
	}
	P += emSway( base, uEmTime ) * amp; gl_Position = projectionMatrix * ( viewMatrix * vec4( P, 1.0 ) ); if ( uRows == 5 ) vLeaf = vec3( fern ? e : e * wide, v, look );
	// ---- light
	vec3 V = normalize( uEye.xyz - P ), L = uEmSunDir; bool under = dot( N, V ) < 0.0; if ( under ) N = - N; vec4 vis = emVisCoeffs( base + up * 0.35 ); float white = min( snow * smoothstep( 0.2, 0.8, emOpen( vis ) ) * ( fern ? 0.25 + 0.75 * v : 0.15 + 0.85 * ( 1.0 - inside ) ) * ( wall ? stem ? 0.15 : 0.40 : 0.95 ), 0.9 );
	 float sun = turfSun( P + L * 0.04 ) * emCloudShadow( base ) * mix( 1.0, exp( - inside * 1.5 / ( 0.35 + max( dot( L, up ), 0.0 ) ) ), 0.92 ), open = mix( 1.0, 0.16, pow( inside, 0.8 ) ), nl = dot( N, L ); alb = mix( alb * ( 1.0 - 0.14 * wet ), vec3( 0.80, 0.83, 0.88 ), white );
	vec3 E = uEmSunColor * sun, sky = emAmbientIrradiance( base + up * 0.2, normalize( N + ( wall ? up * 0.4 + vec3( 0.0, 0.3, 0.0 ) : vec3( 0.0, 0.7, 0.0 ) ) ), vis ) * open + turfLamps( P, base.y, normalize( N + up * 0.7 ) ) * ( 0.3 + 0.7 * open ), H = HALFWAY( L, V );
	vec3 col = alb * RECIPROCAL_PI * ( E * ( max( nl, 0.0 ) * 0.92 + 0.05 + max( - nl, 0.0 ) * vec3( 0.75, 0.78, 0.30 ) * ( 1.0 - white ) ) + sky ); float gloss = mix( 34.0, 70.0, wet ), fr = pow( GRAZING( dot( V, H ) ), 5.0 ), fv = pow( GRAZING( dot( N, V ) ), 5.0 );
	col += ( E * step( 0.0, nl ) * pow( max( dot( N, H ), 0.0 ), gloss ) * ( 0.045 + 0.9 * fr ) * mix( 2.6, 5.0, wet ) * RECIPROCAL_PI + sky * RECIPROCAL_PI * ( 0.030 + 0.16 * fv ) * ( 1.0 + wet ) * max( N.y, 0.15 ) ) * ( fern ? 0.45 : young ? 0.6 : 1.0 ) * ( 1.0 - white );
	vCol = vec4( SANE( emAtmosphere( col, P ) ), 1.0 + amp );
}`;
/** Near by the ribbon of a frond is cut into its leaflets, and the blades of ivy show their pale veins. */
const FRAG = /* glsl */ `in vec4 vCol; in vec3 vLeaf;
void main() {
	vec4 c = vec4( clamp( vCol.rgb, vec3( 0.0 ), vec3( 8.0 ) ), vCol.a ); float x = abs( vLeaf.x ), y = vLeaf.y;
	if ( vLeaf.z > 2.5 ) { float w = fwidth( y ); c.rgb *= mix( 0.96, 1.0 + 0.35 * clamp( 1.6 - w * 14.0, 0.0, 1.0 ), 1.0 - smoothstep( 0.008, 0.02 + w, x ) ); }
	else if ( vLeaf.z > 1.5 ) { float w = fwidth( y ), a = min( x, min( abs( x * 0.588 - y * 0.809 ), abs( x * 0.17 + y * 0.985 ) ) ); c.rgb *= mix( 0.94, 1.0 + 0.75 * clamp( 1.6 - w * 14.0, 0.0, 1.0 ), 1.0 - smoothstep( 0.012, 0.030 + w, a ) ); }
	else if ( vLeaf.z > 0.5 ) { float w = fwidth( y ) * 24.0, f = abs( fract( y * 24.0 + step( 0.0, vLeaf.x ) * 0.5 - x * 0.8 ) - 0.5 ) * 2.0; if ( x > 0.07 && f > 0.86 - 0.35 * x * x && w < 1.5 ) discard; c.rgb *= mix( 1.0, 1.18 - 0.42 * f, clamp( 1.5 - w, 0.0, 1.0 ) ) * ( x < 0.07 ? 0.75 : 1.0 ); }
	gl_FragColor = c;
}`;

/** Plants on walls as tools/vegetation/climbers.py wrote them: place in the cell in 1/32 m, height in cm above -100 m, direction in which the wall faces in 1/256 turn from south to east (for one that lies: 0 on the coping, 1 on the ground), size in 1/40 + 64 for Boston ivy + 128 for one that lies. */
export interface Climbers { x: Uint8Array; z: Uint8Array; y: Uint16Array; yaw: Uint8Array; size: Uint8Array }
/** Some clumps that stand together, in an order in which the first ones are spread evenly: x, y, z and the fourth word of each, and a ball round them. */
interface Patch { data: Uint32Array; pos: Float32Array; n: number; x: number; y: number; z: number; r: number; wall: boolean }
const patch = (n: number, wall: boolean): Patch => { const data = new Uint32Array(n * 4); return { data, pos: new Float32Array(data.buffer), n, x: 0, y: 0, z: 0, r: 0, wall }; };
/** Ball round the clumps of a patch. */
const bound = (p: Patch): Patch => { const a = [1e9, 1e9, 1e9], b = [-1e9, -1e9, -1e9]; for (let i = 0; i < p.n; i++) for (let k = 0; k < 3; k++) { const v = p.pos[i * 4 + k]; if (v < a[k]) a[k] = v; if (v > b[k]) b[k] = v; } p.x = (a[0] + b[0]) / 2; p.y = (a[1] + b[1]) / 2 + 0.15; p.z = (a[2] + b[2]) / 2; p.r = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) / 2 + 0.45; return p; };

const chance = (a: number, b: number, s: number): number => { let n = (Math.imul(a, 374761393) + Math.imul(b, 668265263) + Math.imul(s, 1274126177)) | 0; n = Math.imul(n ^ (n >>> 13), 1274126177); n = Math.imul(n ^ (n >>> 15), 2246822519); return ((n ^ (n >>> 16)) >>> 0) / 4294967296; };
/** Smooth noise 0 … 1 with this wave length in metres. */
const cloud = (x: number, z: number, metres: number, s: number): number => { const u = x / metres, v = z / metres, i = Math.floor(u), j = Math.floor(v), f = ease(0, 1, u - i), g = ease(0, 1, v - j), a = chance(i, j, s), b = chance(i + 1, j, s), c = chance(i, j + 1, s), d = chance(i + 1, j + 1, s); return a + (b - a) * f + (c - a + (a - b - c + d) * f) * g; };
interface Labels { data: Uint8Array; cols: number; rows: number; x0: number; y1: number; res: number }
/** The floor of the woods plants itself round the player, cell by cell, always the same way. It grows wherever the map of the ground shows woodland. */
class Wild {
  static readonly CELL = 8; private static readonly ROOM = 640; readonly patches = new Set<Patch>(); private known = new Map<number, Patch | null>(); private wait: number[] = []; private at = new THREE.Vector2(1e9, 1e9); private n = 0; private x = new Float32Array(Wild.ROOM); private z = new Float32Array(Wild.ROOM); private k = new Uint32Array(Wild.ROOM); private map: Labels | null;
  constructor(private ctx: GameContext) { this.map = (ctx.world as unknown as { surface?: Labels }).surface ?? null; }
  private wood(x: number, z: number): boolean { const m = this.map; if (!m) return this.ctx.world.surfaceAt(x, z) === 'dirt'; const c = Math.floor((x - m.x0) / m.res), r = Math.floor((m.y1 + z) / m.res); return c >= 0 && r >= 0 && c < m.cols && r < m.rows && m.data[r * m.cols + c] === 5; }
  private put(x: number, z: number, size: number, kind: number): void { if (this.n >= Wild.ROOM) return; const i = this.n++; this.x[i] = x; this.z[i] = z; this.k[i] = (Math.min(63, Math.max(1, Math.round(size * 40))) << 8) | (kind << 14); }
  private make(ix: number, iz: number): Patch | null {
    const W = Wild.CELL, x0 = ix * W, z0 = iz * W; let some = false; for (let i = 0; i < 25 && !some; i++) some = this.wood(x0 + (i % 5) * 2, z0 + Math.floor(i / 5) * 2); if (!some) return null; this.n = 0;
    const ivy = (x: number, z: number): number => ease(0.63, 0.71, 0.68 * cloud(x, z, 15, 11) + 0.32 * cloud(x, z, 4.3, 12)), S = 23, F = 8, Y = 6;
    for (let j = 0; j < S * S; j++) { const a = ix * S + (j % S), b = iz * S + Math.floor(j / S), x = ((a + 0.5 + (chance(a, b, 1) - 0.5) * 0.9) * W) / S, z = ((b + 0.5 + (chance(a, b, 2) - 0.5) * 0.9) * W) / S, p = ivy(x, z); if (p > 0 && chance(a, b, 3) < p && this.wood(x, z)) this.put(x, z, (0.72 + 0.40 * p) * (0.88 + 0.3 * chance(a, b, 4)), IVY); }
    for (let j = 0; j < F * F; j++) { const a = ix * F + (j % F), b = iz * F + Math.floor(j / F), x = ((a + chance(a, b, 5)) * W) / F, z = ((b + chance(a, b, 6)) * W) / F, p = ease(0.48, 0.74, 0.6 * cloud(x, z, 10, 13) + 0.4 * cloud(x, z, 3.4, 14)) * 0.62; if (p > 0 && chance(a, b, 7) < p * (1 - 0.75 * ivy(x, z)) && this.wood(x, z) && this.wood(x + 0.45, z) && this.wood(x - 0.45, z) && this.wood(x, z + 0.45) && this.wood(x, z - 0.45)) this.put(x, z, 0.70 + 0.62 * chance(a, b, 8), FERN); }
    for (let j = 0; j < Y * Y; j++) { const a = ix * Y + (j % Y), b = iz * Y + Math.floor(j / Y), x = ((a + chance(a, b, 9)) * W) / Y, z = ((b + chance(a, b, 10)) * W) / Y; if (chance(a, b, 15) < 0.30 * cloud(x, z, 7, 16) && this.wood(x, z)) this.put(x, z, 0.62 + 0.85 * chance(a, b, 17), SEEDLING); }
    const { n, x, z, k } = this; if (!n) return null; const p = patch(n, false), w = this.ctx.world, step = stride(n); for (let j = 0, i = 0; j < n; j++, i = (i + step) % n) { const o = j * 4; p.pos[o] = x[i]; p.pos[o + 1] = plainHeight(w, x[i], z[i]) + 0.03; p.pos[o + 2] = z[i]; p.data[o + 3] = k[i] | Math.floor(((j + 0.5) / n) * 256); } return bound(p);
  }
  /** Plant within `R` metres what has come near and forget what is far. Takes a few tenths of a millisecond at most; true if there is something new. */
  update(x: number, z: number, R: number): boolean {
    const W = Wild.CELL;
    if (Math.abs(x - this.at.x) + Math.abs(z - this.at.y) > 3) {
      this.at.set(x, z); const near: [number, number][] = [], c = Math.ceil((R + 8) / W), i0 = Math.floor(x / W), j0 = Math.floor(z / W);
      for (const [key, p] of this.known) { const dx = (Math.floor(key / 4096) - 2048 + 0.5) * W - x, dz = ((key % 4096) - 2048 + 0.5) * W - z; if (dx * dx + dz * dz > (R + 20) ** 2) { this.known.delete(key); if (p) this.patches.delete(p); } }
      for (let i = i0 - c; i <= i0 + c; i++) for (let j = j0 - c; j <= j0 + c; j++) { const d = Math.hypot((i + 0.5) * W - x, (j + 0.5) * W - z), key = (i + 2048) * 4096 + j + 2048; if (d < R + 6 && !this.known.has(key)) near.push([d, key]); }
      this.wait = near.sort((a, b) => b[0] - a[0]).map((q) => q[1]);
    }
    if (!this.wait.length) return false; const end = performance.now() + 0.3; let fresh = false;
    do { const key = this.wait.pop()!, p = this.make(Math.floor(key / 4096) - 2048, (key % 4096) - 2048); this.known.set(key, p); if (p) { this.patches.add(p); fresh = true; } } while (this.wait.length && performance.now() < end); return fresh;
  }
  clear(): void { this.known.clear(); this.patches.clear(); this.wait.length = 0; this.at.set(1e9, 1e9); }
}

export class Undergrowth {
  private walls: Patch[] = []; private wild: Wild; private pools: Pool[]; private dark: Pool; private meshes: THREE.Mesh[] = []; private held = new Hold(0.35); private e = new THREE.Vector3(); private reach = NONE; /** share of the leaves that Boston ivy still has */ private full = 1; enabled = true; readonly stats = { clumps: 0, tris: 0 };
  private uEye = { value: new THREE.Vector4() }; private uSpan = { value: new THREE.Vector4() }; private uEnd = { value: new THREE.Vector2() }; private uFoot = { value: new THREE.Vector3() }; private uShade = { value: 0 };
  /** `map`: the ground round the player (turf.ts). */
  constructor(private ctx: GameContext, map: { uWin: THREE.IUniform; uHere: THREE.IUniform; maps: { value: THREE.Texture | null }[] }, private late: Late) {
    const own = litUniforms({ uEye: this.uEye, uSpan: this.uSpan, uEnd: this.uEnd, uFoot: this.uFoot, tMapA: map.maps[0], uWin: map.uWin, uHere: map.uHere });
    this.pools = ROWS.map((rows, i) => this.mesh(`wild-${i}`, leafGeometry(rows, ROOM[i]), new THREE.ShaderMaterial({ name: 'wild', vertexShader: VERT, fragmentShader: FRAG, uniforms: { ...own, uRows: { value: rows } }, lights: true, side: THREE.DoubleSide }), -4.02 + i * 0.01));
    this.dark = this.mesh('wild-shade', new Pool(new Uint16Array([0, 1, 2, 2, 1, 3]), 3000, 4), shadeMaterial({ tMapA: map.maps[0], uWin: map.uWin, uHere: map.uHere, uEye: this.uEye, uSpan: this.uSpan, uShade: this.uShade }), -50.9); this.wild = new Wild(ctx); this.setQuality(ctx.quality);
  }
  private mesh(name: string, p: Pool, m: THREE.ShaderMaterial, order: number): Pool { const o = new THREE.Mesh(p.geometry, m); o.name = name; o.frustumCulled = false; o.receiveShadow = true; o.renderOrder = order; o.matrixAutoUpdate = false; o.raycast = () => {}; this.meshes.push(o); this.late.add(o); return p; }
  /** One cell of plants on walls, with its corner at x, z. */
  climb(x: number, z: number, c: Climbers, from: number, n: number): void { if (!n) return; const p = patch(n, true), step = stride(n); for (let j = 0, i = 0; j < n; j++, i = (i + step) % n) { const q = from + i, o = j * 4; p.pos[o] = x + (c.x[q] + 0.5) / 32; p.pos[o + 1] = c.y[q] / 100 - 100; p.pos[o + 2] = z + (c.z[q] + 0.5) / 32; p.data[o + 3] = (Math.floor(((j + 0.5) / n) * 256) | ((c.size[q] & 63) << 8) | (IVY << 14) | (c.size[q] & 128 ? (c.yaw[q] ? 0 : LIE) : (c.yaw[q] << 21) | WALL) | (c.size[q] & 64 ? RED : 0)) >>> 0; } this.walls.push(bound(p)); this.held.drop(); }
  setQuality(q: QualitySettings): void { const r = (this.reach = q.grass.density > 0 ? REACH[q.tier] : NONE); this.uSpan.value.set(r.leaves, r.near, r.thin, r.walls); this.uEnd.value.set(Math.max(1, r.walls), Math.max(1, r.woods)); this.uShade.value = r.shade; this.wild.clear(); this.held.drop(); }

  update(camera: THREE.PerspectiveCamera, foot: THREE.Vector3): void {
    const R = this.reach, [near, mid, far] = this.pools, { dark, held } = this, e = this.e.setFromMatrixPosition(camera.matrixWorld); if (!this.enabled || !R.woods) { for (const p of [...this.pools, dark]) p.geometry.instanceCount = 0; held.drop(); return; }
    this.uEye.value.set(e.x, e.y, e.z, (2 * Math.tan((camera.fov * Math.PI) / 360)) / Math.max(1, this.ctx.renderer.domElement.height)); this.uFoot.value.copy(foot); if (this.wild.update(e.x, e.z, R.woods)) held.drop(); const full = 1 - ease(0.3, 1, G.uEmSeason.value.w); if (Math.abs(full - this.full) > 0.02) { this.full = full; held.drop(); } if (!held.stale(camera)) return;
    const { room } = held, S = R.shade + room, n = [0, 0, 0, 0]; let count = 0; const put = (p: Pool, s: Patch, i: number, o: number, word: number): void => { const a = o * 4, b = i * 4, d = p.data; d[a] = s.data[b]; d[a + 1] = s.data[b + 1]; d[a + 2] = s.data[b + 2]; d[a + 3] = word; };
    const list = (p: Patch): void => {
      const end = p.wall ? R.walls : R.woods, u = p.x - e.x, v = p.y - e.y, w = p.z - e.z, dc = Math.sqrt(u * u + v * v + w * w), d0 = Math.max(0, dc - p.r - room); if (d0 > end || held.side(p.x, p.y, p.z, p.r + room + dc * held.turn) < 0) return; const lim = 1.25 * Math.min(1, (R.thin / Math.max(d0, 0.1)) ** 1.3), { data, pos } = p;
      for (let i = 0; i < p.n && (data[i * 4 + 3] & 255) / 255 < lim; i++) {
        const q = data[i * 4 + 3], kind = (q >> 14) & 3, size = ((q >> 8) & 63) / 40; count++;
        const red = (q & RED) !== 0; if (d0 > 20) { const b = kind === IVY ? Math.ceil(leaves(IVY, d0, R, size, red) / BATCH - 0.01) : 1; for (let j = 0; j < b && n[2] < far.capacity; j++) put(far, p, i, n[2]++, q | (j << 16)); continue; }
        const dx = pos[i * 4] - e.x, dy = pos[i * 4 + 1] + 0.15 - e.y, dz = pos[i * 4 + 2] - e.z, d = Math.max(0.01, Math.sqrt(dx * dx + dy * dy + dz * dz) - room), k = d < R.near * SHARP[kind] * (red ? MORE : 1) ? 0 : d < 20 ? 1 : 2, pool = k ? (k > 1 ? far : mid) : near, b = Math.ceil(leaves(kind, d, R, size, red) / BATCH - 0.01); for (let j = 0; j < b && n[k] < pool.capacity; j++) put(pool, p, i, n[k]++, q | (j << 16));
        if (d < S && kind !== SEEDLING && !(red && full < 0.05) && n[3] < dark.capacity) put(dark, p, i, n[3]++, Math.round((kind === IVY ? 36 : 30) * size) | (Math.round((kind === IVY ? 165 : 150) * (red ? full : 1)) << 8) | (q & WALL ? (((q >> 21) & 255) << 16) | (1 << 24) : 0));
      }
    };
    for (const p of this.walls) list(p); for (const p of this.wild.patches) list(p); this.pools.forEach((p, i) => p.flush(n[i])); dark.flush(n[3]); this.stats.clumps = count; this.stats.tris = n[0] * BATCH * 7 + n[1] * BATCH * 3 + n[2] * BATCH + n[3] * 2;
  }
  dispose(): void { for (const m of this.meshes) { this.ctx.scene.remove(m); m.geometry.dispose(); (m.material as THREE.Material).dispose(); } }
}
