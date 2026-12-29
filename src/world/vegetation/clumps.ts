import * as THREE from 'three';
import type { GameContext, QualitySettings } from '../../core/types.ts';
import { EM_LENS, EM_SHARED } from '../../render/globals.ts';
import { plainHeight } from '../cushion.ts';
import { corners, Hold, Pool, type Late } from './pool.ts';
import { LENS_PARS, litUniforms } from './shaders.ts';
import { SWAY_GLSL } from './sway.ts';
import { GROUND_SUN, HASH } from './turf.ts';

/**
 * Lily turf in the beds along the walls, the broad one in clumps (Liriope muscari) and the finer creeping one (Liriope spicata).  The places are planted (tools/vegetation/shrubs.py), the leaves are not stored:
 * number and seed give direction, length, bend and colour.  Near the eye a clump has dozens of arching strap leaves; with the distance they become fewer
 * and broader (the same ones, so nothing pops), then the clumps themselves are thinned the same way.
 * The soft dark ground below them and below the shrubs is drawn here as well.
 *
 * Flower beds are a third kind in the same program: rounded cushions of short broad leaves with flower heads on top.  They are replanted with the seasons (begonias and yellow and white cushions in summer and
 * autumn, pansies from winter on, red tulips above them in spring); the bed gives each cushion its part of the pattern: 0 the middle, 1 yellow, 2 white, 3 the silver line, 4 a whole bed of pink petunias, 5 painted nettles (coleus), all leaves, dark red with lime green.
 * Where a device draws only triangles, one triangle near the eye holds three or six small flowers or leaves, or a tulip on its stem (cut out in the fragment shader).
 */
const BATCH = 8, MIN = 8;
interface Reach { /** leaves of a clump next to the player, distance up to which they are all drawn, distance from which clumps are left out, last clumps */ leaves: number; near: number; thin: number; end: number; shade: number; /** room for batches of leaves with nine points, five points and three points; small devices draw all of them with three, in one go */ room: [number, number, number] }
const REACH: Record<QualitySettings['tier'], Reach> = { mini: { leaves: 12, near: 1.6, thin: 9, end: 36, shade: 0, room: [0, 0, 2000] }, low: { leaves: 24, near: 2.5, thin: 14, end: 60, shade: 0, room: [0, 0, 5000] }, medium: { leaves: 72, near: 2.6, thin: 30, end: 150, shade: 24, room: [4000, 9000, 14000] }, high: { leaves: 88, near: 3.4, thin: 45, end: 220, shade: 32, room: [4000, 9000, 14000] }, ultra: { leaves: 104, near: 4.2, thin: 70, end: 300, shade: 45, room: [4000, 9000, 14000] } };

const LEAF_VERT = /* glsl */ `
#define EM_CORE
#include <common>
uniform vec4 uEye, uSpan; uniform vec3 uFoot; in uvec4 aInst; in vec4 aCorner; in vec2 aForm; out vec4 vCol; out vec2 vBud; flat out vec4 vOne, vFar; flat out vec3 vLoc, vSunT, vSkyT; // number in the batch, place along the leaf, side, width | pixels that it must be wide, 1 where flowers show single buds
${LENS_PARS} ${SWAY_GLSL}
${GROUND_SUN} ${HASH}
void main() {
	vec3 base = uintBitsToFloat( aInst.xyz ); uint f = aInst.w, place = aInst.x ^ ( aInst.z >> 3 ); float rank = float( f & 255u ) / 255.0, size = float( ( f >> 8 ) & 63u ) / 40.0; bool slim = ( ( f >> 14 ) & 1u ) != 0u, bed = ( ( f >> 20 ) & 1u ) != 0u, spike = false; int i = int( ( f >> 15 ) & 31u ) * ${BATCH} + int( aCorner.x );
	uvec3 h1 = pcg( uvec3( place, i, 977 ) ), h2 = pcg( h1 + 77u ), hc = pcg( uvec3( place, 4242, 7 ) ); vec3 r = LOW( h1 ), q = HIGH( h1 ), k = LOW( h2 ), u = HIGH( h2 ), c = LOW( hc ), g = HIGH( hc ), cup = vec3( 0.0 ); vCol = vOne = vFar = vec4( 0.0 ); vLoc = vSunT = vSkyT = vec3( 0.0 ); vBud = vec2( 0.0 );
	float d = distance( base + vec3( 0.0, 0.15, 0.0 ), uEye.xyz ), n = clamp( uSpan.x * pow( uSpan.y / d, 1.1 ), ${MIN}.0, uSpan.x ), keep = min( 1.0, pow( uSpan.z / d, 1.3 ) );
	float s = clamp( ( n - float( i ) ) / ( 0.25 * n ), 0.0, 1.0 ) * clamp( ( keep * 1.25 - rank ) / 0.25, 0.0, 1.0 ) * ( 1.0 - smoothstep( uSpan.w * 0.8, uSpan.w, d ) ); if ( n <= ${MIN}.01 ) s = clamp( ( keep * 1.25 - rank ) / 0.25, 0.0, 1.0 ) * ( 1.0 - smoothstep( uSpan.w * 0.8, uSpan.w, d ) );
	if ( s <= 0.02 ) { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); return; }
	vec3 P, S, T, V, alb, own = vec3( 0.0 ); float v = aCorner.y, e = aCorner.z, wide = aCorner.w, snow = uEmWeather.z, thin = uEye.w * d, y, high, amp;
	if ( bed ) {
	// ---- flower beds: a dome of leaves and heads, each on its own place of an even pattern
	uint part = ( f >> 11 ) & 7u; bool warm = uEmSeason.y + uEmSeason.z > 0.5, nettle = part == 5u && warm, silver = part == 3u && ! warm || nettle, pink = part == 4u && warm, red = ( part == 0u || part > 2u ) && ! pink; size = 0.80 + 0.06 * float( ( f >> 8 ) & 7u );
	vec2 off = base.xz - uFoot.xz; float press = ( 1.0 - smoothstep( 0.15, 0.40, length( off ) ) ) * step( abs( base.y - uFoot.y ), 0.4 ), grow = sqrt( 72.0 / ( n * keep ) ), turn = 6.2831853 * ( float( i ) * 0.8191725 + c.x ), o2 = fract( float( i ) * 0.6710436 + c.y ), ro = sqrt( o2 );
	vec2 way = vec2( cos( turn ), sin( turn ) ); float dome = ( 1.0 - 0.60 * o2 ) * ( 0.92 + 0.16 * r.x ), R = ( warm && red ? 0.225 : 0.205 ) * size; high = size * ( nettle ? 0.42 : silver ? 0.20 : ! warm ? 0.15 : red ? 0.47 : pink ? 0.24 : 0.29 ) * ( 1.0 - 0.6 * press ); amp = 0.004;
	vec3 at = vec3( way.x * ro * R, high * dome, way.y * ro * R ), N0 = normalize( vec3( way.x * ro, 1.25, way.y * ro ) + 0.6 * ( q - 0.5 ) ); vBud = vec2( 0.0 );
	if ( uEmSeason.x > 0.5 && part == 0u && i % 12 == 5 && i < 96 ) { // a tulip: stem and cup in one strip, from afar only the cup
		s = min( 1.0, s * 1.8 ); spike = true; float tall = size * ( 0.36 + 0.10 * r.y ), wideC = min( grow, 1.8 ), cupH = 0.072 * wideC, h; vec2 m = aForm.y > 0.5 ? v < 0.1 ? vec2( 0.0, 0.15 ) : v < 0.4 ? vec2( 0.02, 0.17 ) : v < 0.7 ? vec2( 0.22, 0.85 ) : v < 0.9 ? vec2( 0.66, 1.0 ) : vec2( 1.0, 0.0 ) : aForm.x < 0.5 ? v < 0.1 ? vec2( 0.02, 0.45 ) : v < 0.8 ? vec2( 0.55, 1.0 ) : vec2( 1.0, 0.0 ) : v < 0.5 ? vec2( 1.0, 1.1 ) : vec2( - 0.2, 0.0 );
		bool cut = aForm.x > 0.55 && 0.022 > thin * 1.5; if ( cut ) m = v < 0.5 ? vec2( 1.0, 1.4 / wideC ) : vec2( 1.0 - tall / cupH, 0.0 ); h = v < 0.1 && aForm.y > 0.5 ? 0.0 : tall - cupH * ( 1.0 - m.x ); S = normalize( vec3( uEye.z - base.z, 0.0, base.x - uEye.x ) + 1e-4 ); T = vec3( 0.0, 1.0, 0.0 ); P = base + vec3( at.x, h * s, at.z ) + S * ( e * m.y * max( 0.022 * wideC, thin * 0.7 ) * s );
		alb = aForm.y > 0.5 && v < 0.4 ? vec3( 0.075, 0.130, 0.035 ) : mix( vec3( 0.56, 0.018, 0.012 ), vec3( 0.62, 0.050, 0.014 ), k.y ) * ( 0.62 + 0.55 * ( aForm.x > 0.55 ? 0.7 : m.x ) ); if ( cut ) vBud = vec2( 16.0 + e, v < 0.5 ? 0.0 : 1.0 );
			if ( aForm.y > 0.5 ) { // near by the strip is a frame, wide where the leaves are, and the flower is worked out for every pixel in it
				float R0 = 0.0225 * wideC, low = tall - cupH, x = v < 0.4 ? 0.054 : v < 0.9 ? 1.12 * R0 : 0.0; h = v < 0.1 ? 0.0 : v < 0.4 ? low * 0.74 : v < 0.7 ? low - 0.006 : low + ( v < 0.9 ? 0.72 : 1.45 ) * cupH; P = base + vec3( at.x, h * s, at.z ) + S * ( e * x * s ); vBud = vec2( 16.0 + e * x / 0.03, ( h - low ) / cupH ); vOne = vec4( k.x, R0 / 0.03, low / cupH, cupH ); cup = base + vec3( at.x, tall * s, at.z );
			}
		own = ( r - 0.5 ) * 2.4; amp = 0.028 * min( h * h / ( tall * tall ), 1.3 );
	} else if ( ! silver && fract( float( i ) * 0.5497005 + c.z ) < ( warm ? 0.54 : 0.46 ) ) { // a flower head: a polygon with the corners that the strip has, nine, five or three
		spike = true; vec2 m = aForm.y > 0.5 ? v < 0.1 ? vec2( 0.342, - 0.940 ) : v < 0.4 ? vec2( 0.866, - 0.5 ) : v < 0.7 ? vec2( 0.985, 0.174 ) : v < 0.9 ? vec2( 0.643, 0.766 ) : vec2( 0.0, 1.0 ) : aForm.x < 0.5 ? v < 0.1 ? vec2( 0.588, - 0.809 ) : v < 0.8 ? vec2( 0.951, 0.309 ) : vec2( 0.0, 1.0 ) : v < 0.5 ? vec2( 1.30, - 0.75 ) : vec2( 0.0, 1.5 ); float many = grow < 1.25 ? 1.0 : grow < 1.85 ? 2.0 : 3.0, cell = many < 1.5 ? 1.0 : many < 2.5 ? 0.634 : 0.464;
		float a = 6.2831853 * r.z, rh = max( ( warm ? red || pink ? 0.0255 : 0.0215 : 0.0265 ) * ( 0.8 + 0.4 * k.x ) * grow, thin * 0.7 ) * s; bool cut = aForm.x > 0.55 && rh * cell > thin * 1.5; if ( cut ) m = v < 0.5 ? vec2( 1.732, - 1.0 ) : vec2( 0.0, 2.0 ); m.x *= e; S = normalize( cross( N0, vec3( cos( a ), 0.0, sin( a ) ) ) ); T = cross( N0, S ); P = base + at + N0 * ( 0.010 + 0.018 * r.y + 0.25 * rh * min( dot( m, m ), 1.0 ) ) + ( S * m.x + T * m.y ) * rh;
		alb = pink ? mix( vec3( 0.560, 0.085, 0.270 ), vec3( 0.680, 0.250, 0.430 ), g.x ) : warm ? red ? mix( vec3( 0.470, 0.016, 0.034 ), vec3( 0.560, 0.075, 0.130 ), part == 3u ? 0.9 : step( 0.70, g.x ) ) : part == 1u ? vec3( 0.640, 0.430, 0.022 ) : vec3( 0.640, 0.600, 0.450 ) : red ? mix( vec3( 0.080, 0.040, 0.270 ), vec3( 0.200, 0.140, 0.420 ), step( 0.74, k.z ) ) : part == 1u ? vec3( 0.720, 0.460, 0.020 ) : vec3( 0.700, 0.690, 0.650 );
		alb *= ( 0.78 + 0.40 * k.y ) * ( 0.90 + 0.20 * g.y ); if ( aForm.y > 0.5 || cut ) vBud = vec2( warm ? 4.0 : 8.0, cut ? 8.0 * many : 0.0 ) + m;
	} else { // a leaf
		float L1 = size * ( nettle ? 0.105 : silver ? 0.090 : warm ? 0.074 : 0.060 ) * ( 0.75 + 0.5 * r.y ) * grow, th = 0.40 + 0.75 * ro + 0.6 * ( q.y - 0.5 ), roll = ( u.x - 0.5 ) * 1.5; vec2 to = normalize( way + 1.1 * ( vec2( q.x, q.z ) - 0.5 ) ); vec3 flat1 = vec3( - to.y, 0.0, to.x ), D = vec3( to.x * sin( th ), cos( th ), to.y * sin( th ) );
		float many = grow < 1.85 ? 2.0 : 3.0; if ( aForm.x > 0.55 && L1 * 0.2 > thin * 1.5 ) { L1 *= 1.3; vBud = vec2( 12.0 + ( v < 0.5 ? 1.732 * e : 0.0 ), 8.0 * many + ( v < 0.5 ? - 1.0 : 2.0 ) ); }
		S = normalize( flat1 * cos( roll ) + cross( D, flat1 ) * sin( roll ) ); T = normalize( D - vec3( 0.0, 0.56 * v, 0.0 ) ); P = base + at * vec3( 0.92, 1.0, 0.92 ) - vec3( 0.0, 0.55 * L1, 0.0 ) + ( D * v - vec3( 0.0, 0.28 * v * v, 0.0 ) ) * L1 * s + S * ( e * wide * max( L1 * ( silver && ! nettle ? 0.24 : 0.46 ), thin * aForm.x ) * s ); P.y = max( P.y, base.y );
		alb = nettle ? mix( vec3( 0.120, 0.014, 0.020 ), vec3( 0.135, 0.180, 0.026 ), smoothstep( 0.50, 0.75, k.z + 0.35 * ( 1.0 - v ) ) ) : silver ? vec3( 0.300, 0.345, 0.330 ) : warm ? part == 1u ? vec3( 0.170, 0.185, 0.026 ) : part == 2u || pink ? vec3( 0.075, 0.120, 0.036 ) : mix( vec3( 0.045, 0.076, 0.024 ), vec3( 0.082, 0.042, 0.026 ), step( 0.45, k.z ) ) : vec3( 0.040, 0.082, 0.022 ); alb *= ( 0.62 + 0.76 * k.y ) * ( 0.85 + 0.30 * g.y );
	}
	high = max( high * mix( 1.0, dome, 0.85 ), 0.02 ); y = P.y - base.y; V = normalize( uEye.xyz - P );
	} else {
	// ---- which leaf: evenly round the clump, the inner ones upright, the outer ones arching to the ground; in summer some clumps carry spikes of lavender flowers
	float bloom = smoothstep( 0.4, 0.9, uEmSeason.y ), phi = 6.2831853 * ( float( i ) * 0.61803399 + c.x + ( r.x - 0.5 ) * 0.30 ), out1 = fract( float( i ) * 0.7548777 + c.y ); spike = i < 11 && i % 4 == 2 && c.z + 0.10 * float( i / 4 ) < ( slim ? 0.20 : 0.42 ) * bloom;
	vec2 way = vec2( cos( phi ), sin( phi ) ); float L0 = size * ( slim ? 0.23 + 0.12 * r.y : 0.31 + 0.17 * r.y ), th = mix( 0.06, 0.86, out1 ) + ( q.y - 0.5 ) * 0.30, bend = mix( 0.45, 1.85, out1 ) * ( 0.70 + 0.65 * q.x ) + 0.5 * snow; if ( spike ) { L0 = size * ( slim ? 0.27 : 0.36 ) * ( 0.85 + 0.35 * r.y ); th = 0.04 + 0.24 * q.y; bend = 0.20; }
	if ( spike ) wide = v < 0.5 ? 0.30 : v < 0.75 ? 1.0 : 0.85;
	vec2 off = base.xz - uFoot.xz; float close = length( off ), press = ( 1.0 - smoothstep( 0.12, 0.42, close ) ) * step( abs( base.y - uFoot.y ), 0.4 ); th += press * 0.9; way = normalize( way + off / max( close, 0.02 ) * press * 1.5 );
	// ---- an arc: the angle from the vertical grows evenly along the leaf
	bend = max( bend, 0.05 ); float a1 = th + bend * v, rad = L0 / bend * ( cos( th ) - cos( a1 ) ), up1 = L0 / bend * ( sin( a1 ) - sin( th ) ), root = ( slim ? 0.13 : 0.060 ) * sqrt( r.z );
	high = size * ( slim ? 0.20 : 0.28 ); T = vec3( way.x * sin( a1 ), cos( a1 ), way.y * sin( a1 ) ); P = base + vec3( way.x * ( root + rad * s ), max( up1 * s, - 0.02 ) + 0.006 * k.z - 0.015 * ( 1.0 - v ), way.y * ( root + rad * s ) ); y = P.y - base.y; V = normalize( uEye.xyz - P );
	float roll = ( u.x - 0.5 ) * 0.9; vec3 flat1 = vec3( - way.y, 0.0, way.x ); S = normalize( flat1 * cos( roll ) + cross( T, flat1 ) * sin( roll ) ); vec3 side = normalize( cross( T, V ) + 1e-4 ); if ( dot( S, side ) < 0.0 ) side = - side; S = normalize( mix( S, side, 0.15 + 0.60 * smoothstep( 2.0, 9.0, d ) ) );
	float hw = ( slim ? 0.0027 : 0.0045 ) * ( 0.75 + 0.5 * k.x ) * pow( uSpan.x / n, 0.72 ) / sqrt( keep ); hw = max( hw, thin * aForm.x ) * mix( 0.5, 1.0, s ); if ( spike ) hw = max( slim ? 0.0042 : 0.0056, thin * 0.6 );
	P += S * ( e * hw * wide ); amp = 0.016 * v * v * size;

	// ---- colour: dark blue-green, new leaves lighter, pale at the foot, dry tips late in the year, a few dead leaves at the bottom
	vec3 deep1 = slim ? vec3( 0.037, 0.072, 0.022 ) : vec3( 0.033, 0.070, 0.023 ), tone1 = deep1 * mix( vec3( 0.86, 0.96, 1.16 ), vec3( 1.26, 1.10, 0.78 ), q.z * 0.6 + g.x * 0.4 ) * ( 0.66 + 0.72 * k.y ) * ( 0.82 + 0.36 * g.y ); alb = tone1; if ( k.y > 0.9 ) alb *= vec3( 1.35, 1.25, 1.0 );
	alb = mix( vec3( 0.090, 0.110, 0.045 ), alb, smoothstep( 0.0, 0.22, v ) ); float worn = 0.10 + 0.45 * uEmSeason.w + 0.12 * uEmSeason.z + 0.15 * uEmSeason.x; alb = mix( alb, vec3( 0.210, 0.150, 0.070 ), step( u.y, worn ) * smoothstep( 0.70, 1.0, v ) * 0.85 ); if ( out1 > 0.9 && u.z < 0.55 ) alb = vec3( 0.185, 0.128, 0.066 ) * ( 0.6 + 0.6 * k.y );
	if ( spike ) alb = mix( vec3( 0.072, 0.070, 0.052 ), mix( vec3( 0.29, 0.22, 0.42 ), vec3( 0.20, 0.13, 0.33 ), v * v ) * ( 0.8 + 0.4 * g.z ), smoothstep( 0.48, 0.64, v ) );
	vBud = vec2( e, spike ? v * aForm.y : 0.0 );
	}
	P += emSway( base + own, uEmTime ) * amp; gl_Position = projectionMatrix * ( viewMatrix * vec4( P, 1.0 ) );
	// ---- light
	vec3 L = uEmSunDir, N = normalize( cross( S, T ) ); if ( N.y < 0.0 && ! spike ) N = - N; N = normalize( N + S * ( e * 0.42 ) ); bool under = dot( N, V ) < 0.0; if ( under ) N = - N; float inside = clamp( 1.0 - y / high, 0.0, 1.0 ), wet = uEmWeather.x, white = min( snow * ( 0.25 + 0.75 * v ) * 0.95, 0.9 );
	vec4 vis = emVisCoeffs( base + vec3( 0.0, 0.35, 0.0 ) ); float sun = turfSun( P + L * 0.04 ) * emCloudShadow( base ) * mix( 1.0, exp( - inside * 1.5 / ( 0.35 + L.y ) ), 0.92 ), open = mix( 1.0, 0.16, pow( inside, 0.8 ) ), nl = dot( N, L ); alb = mix( alb * ( 1.0 - 0.14 * wet ), vec3( 0.80, 0.83, 0.88 ), white );
	vec3 E = uEmSunColor * sun, sky = emAmbientIrradiance( base + vec3( 0.0, 0.2, 0.0 ), normalize( N + vec3( 0.0, 0.7, 0.0 ) ), vis ) * open + turfLamps( P, base.y, normalize( N + vec3( 0.0, 0.7, 0.0 ) ) ) * ( 0.3 + 0.7 * open ), H = HALFWAY( L, V );
	vec3 col = alb * RECIPROCAL_PI * ( E * ( max( nl, 0.0 ) * 0.92 + 0.05 + max( - nl, 0.0 ) * vec3( 0.75, 0.78, 0.30 ) * ( 1.0 - white ) ) + sky ); float gloss = mix( 34.0, 70.0, wet ), fr = pow( GRAZING( dot( V, H ) ), 5.0 ), fv = pow( GRAZING( dot( N, V ) ), 5.0 );
	col += ( E * step( 0.0, nl ) * pow( max( dot( N, H ), 0.0 ), gloss ) * ( 0.045 + 0.9 * fr ) * mix( 2.6, 5.0, wet ) * RECIPROCAL_PI + sky * RECIPROCAL_PI * ( 0.030 + 0.16 * fv ) * ( 1.0 + wet ) * max( N.y, 0.15 ) ) * ( spike ? 0.2 : 1.0 ) * ( 1.0 - white );
	vCol = vec4( SANE( emAtmosphere( col, P ) ), 1.0 + amp );
	if ( vOne.w > 0.0 ) { vec3 q0 = cup + L * 0.06, q1 = S * 0.07, q2 = cross( L, S ) * 0.07, q3 = ( q1 + q2 ) * 1.5, q4 = ( q1 - q2 ) * 1.5; vSunT = uEmSunColor * ( ( turfSun( q0 ) + turfSun( q0 + q1 ) + turfSun( q0 - q1 ) + turfSun( q0 + q2 ) + turfSun( q0 - q2 ) + turfSun( q0 + q3 ) + turfSun( q0 - q3 ) + turfSun( q0 + q4 ) + turfSun( q0 - q4 ) ) * 0.1111 * emCloudShadow( base ) ); vSkyT = emAmbientIrradiance( cup, vec3( 0.0, 1.0, 0.0 ), vis ) + turfLamps( cup, base.y, vec3( 0.0, 1.0, 0.0 ) ); vec3 Z = cross( S, vec3( 0.0, 1.0, 0.0 ) ), haze = emAtmosphere( vec3( 0.0 ), cup ); vLoc = vec3( dot( L, S ), L.y, dot( L, Z ) ); vFar = vec4( haze, dot( emAtmosphere( vec3( 1.0 ), cup ) - haze, vec3( 0.3333 ) ) ); }
}`;
/** A tulip in a frame that faces the eye: six petals round an egg, three outer ones over the gaps of the three inner ones; at the top, where it stands open, one looks at the inside of those at the back. Light shines through as many petals as lie behind each other. Below it the stem and two or three folded leaves. */
const TULIP = /* glsl */ `
flat in vec4 vOne, vFar; flat in vec3 vLoc, vSunT, vSkyT;
float h1( float n ) { return fract( sin( n * 91.17 ) * 43758.5453 ); }
float round6( float a ) { return mod( a + 3.1415927, 6.2831853 ) - 3.1415927; }
void tulip() {
	float seed = vOne.x * 100.0, y = vBud.y, xm = ( vBud.x - 16.0 ) * 0.03, R0 = vOne.y * 0.03, cupH = vOne.w, tall = vOne.z * cupH, h = max( tall + y * cupH, 0.0 ), occ = 1.0, thro = 0.0, gloss = 1.0; vec3 L = vLoc, n = vec3( 0.0 ), alb = vec3( 0.0 ), tr = vec3( 1.0 ); bool hit = false;
	if ( y > 0.0 ) {
		float open = h1( seed + 3.0 ), t = min( y, 1.05 ), sl, r, x = xm / R0, turn = h1( seed + 5.0 ) * 2.0944; if ( t < 0.36 ) { float u = 1.0 - t / 0.36, q = sqrt( max( 1.0 - u * u, 0.0 ) ); r = 0.20 + 0.80 * q; sl = - min( 2.2 * u / max( q, 0.12 ), 6.0 ); } else { float u = ( t - 0.36 ) / 0.64, k = 0.55 - 0.36 * open; r = 1.0 - k * pow( u, 1.7 ); sl = k * 2.65 * pow( u, 0.7 ); }
		if ( abs( x ) < r ) {
			float th = asin( x / r ), many = 0.0, best = 99.0, side = 0.0, id = 0.0, gap = 9.0;
			for ( int k = 0; k < 6; k ++ ) {
				float f = float( k ), inner = k > 2 ? 1.0 : 0.0, at = turn + ( f + inner * 0.5 ) * 2.0943951, top = 0.92 + 0.08 * h1( seed + f ) + 0.02 * inner, w = 1.17 * sqrt( max( 1.0 - pow( max( t - 0.34, 0.0 ) / ( top - 0.34 ), 2.4 ), 0.0 ) ), a = round6( th - at ), b = round6( 3.1415927 - th - at ); if ( w <= 0.001 ) continue;
				w *= 1.0 + 0.03 * sin( t * 21.0 + f * 9.0 + seed ); if ( abs( a ) < w ) { many += 1.0; float rank = inner * 2.0 + abs( a ) / w; if ( rank < best ) { best = rank; side = a / w; id = f; } } else if ( k < 3 ) gap = min( gap, abs( a ) - w );
				if ( abs( b ) < w ) { many += 1.0; float rank = 12.0 - inner * 2.0 + abs( b ) / w; if ( rank < best ) { best = rank; side = b / w; id = f; } }
			}
			if ( best < 98.0 ) {
				hit = true; bool back = best > 9.0; float bow = th + ( back ? 0.0 : side * 0.32 ), rib = exp( - side * side * 160.0 ), line = sin( side * 41.0 + id * 5.0 + 3.0 * sin( t * 5.0 + id ) ), rim = smoothstep( 0.80, 1.0, abs( side ) ); n = normalize( vec3( sin( bow ), sl * R0 / cupH, cos( bow ) ) ); if ( back ) n = vec3( - n.x, - n.y, n.z );
				float warm = h1( seed + 7.0 ); alb = mix( vec3( 0.50, 0.016, 0.014 ), vec3( 0.60, 0.050, 0.014 ), warm ) * ( 0.80 + 0.28 * t ) * ( 1.0 + 0.055 * line ) * ( 1.0 - 0.16 * rib ); alb = mix( alb, vec3( 0.62, 0.150, 0.030 ), rim * 0.35 ); alb = mix( vec3( 0.300, 0.300, 0.060 ), alb, smoothstep( 0.0, 0.17, t + 0.02 * line ) );
				occ = back ? mix( 0.22, 0.85, smoothstep( 0.45, 1.0, t ) ) : id > 2.5 ? 0.52 + 0.48 * smoothstep( 0.0, 0.34, gap ) : 1.0; occ *= mix( 0.62, 1.0, smoothstep( 0.0, 0.35, t ) ); thro = pow( 0.60, max( many - 1.0, 0.0 ) ) * ( 1.0 + 0.45 * rim ) * ( 1.0 - 0.25 * rib ); tr = vec3( 1.60, 3.40, 1.70 );
			}
		}
	}
	if ( ! hit && y < 0.03 ) {
		float q = clamp( h / tall, 0.0, 1.0 ), xs = xm - sin( 3.1416 * q ) * 0.007 * ( h1( seed + 11.0 ) - 0.5 ) * 2.0, rs = 0.0031;
		for ( int i = 0; i < 4; i ++ ) { // two leaves, the stem, sometimes a leaf before it
			if ( i == 2 ) { if ( abs( xs ) < rs ) { hit = true; float u = xs / rs; n = vec3( u, 0.05, sqrt( 1.0 - u * u ) ); alb = vec3( 0.115, 0.185, 0.062 ); tr = vec3( 0.9, 1.2, 0.5 ); thro = 0.45; gloss = 1.0; } continue; }
			float f = float( i ) + 20.0, a = h1( seed + f ), b = h1( seed + f * 1.7 ), sd = i == 0 ? 1.0 : i == 1 ? - 1.0 : a < 0.5 ? 1.0 : - 1.0, Hl = tall * ( 0.50 + 0.22 * a ), v = h / Hl; if ( v >= 1.0 || i == 3 && b > 0.55 ) continue;
			float w = ( 0.0095 + 0.0055 * b ) * pow( max( sin( 3.1416 * pow( v, 0.60 ) ), 0.0 ), 0.75 ), xc = sd * ( 0.003 + ( i == 3 ? 0.010 : 0.026 ) * pow( v, 1.5 ) ) + 0.0016 * sin( v * 13.0 + a * 9.0 ), u = ( xm - xc ) / max( w, 1e-4 ); if ( abs( u ) > 1.0 ) continue;
			hit = true; n = normalize( vec3( sd * 0.25 - 0.62 * sign( u ) * smoothstep( 0.0, 0.25, abs( u ) ), 0.30 - 0.5 * v, 0.80 ) ); alb = vec3( 0.066, 0.118, 0.056 ) * ( 0.80 + 0.45 * b ) * ( 1.0 + 0.10 * sin( u * 24.0 ) ) * mix( 1.25, 1.0, smoothstep( 0.0, 0.12, abs( u ) ) ); tr = vec3( 2.30, 2.90, 0.80 ); thro = 0.85 - 0.25 * exp( - u * u * 60.0 ); gloss = 1.6;
		}
		occ = mix( 0.22, 1.0, smoothstep( 0.02, 0.26, h ) ); thro *= occ;
	}
	if ( ! hit ) discard; float nl = dot( n, L ); vec3 H = normalize( L + vec3( 0.0, 0.0, 1.0 ) );
	vec3 o = alb * 0.31831 * ( vSunT * mix( occ, 1.0, 0.5 ) * ( max( nl, 0.0 ) * 0.92 + 0.03 + ( max( - nl, 0.0 ) + 0.06 ) * thro * tr ) + vSkyT * occ * ( 0.62 + 0.38 * n.y ) ) + ( vSunT * step( 0.0, nl ) * pow( max( dot( n, H ), 0.0 ), 22.0 ) * 0.035 + vSkyT * 0.31831 * occ * 0.030 ) * gloss;
	gl_FragColor = vec4( max( o * vFar.w + vFar.rgb, vec3( 0.0 ) ), vCol.a );
}`;
/** The flowers sit round the stalk in little whorls: near by the ribbon of the spike is cut into buds with dark gaps.
 * In the beds near by: 1 four petals round yellow stamens, 2 a pansy with its dark face, 3 round leaves (each alone, or three or six in one triangle), 4 a tulip. */
const LEAF_FRAG = `in vec4 vCol; in vec2 vBud; ${TULIP} void main() { if ( vOne.w > 0.0 ) { tulip(); return; } vec4 c = vec4( clamp( vCol.rgb, vec3( 0.0 ), vec3( 8.0 ) ), vCol.a ); float what = floor( vBud.x * 0.25 + 0.5 );
	if ( what > 3.5 ) { vec2 q = vec2( vBud.x - 16.0, vBud.y ), m = vec2( q.x / 0.74, q.y / 0.09 - 1.0 ); if ( dot( m, m ) > 1.0 ) { if ( q.y < 0.1 || abs( q.x ) > 0.13 ) discard; c.rgb = max( c.r, c.g ) * vec3( 0.16, 0.27, 0.08 ); } else c.rgb *= 0.80 + 0.35 * abs( m.x ); }
	else if ( what > 0.5 ) { float many = floor( vBud.y * 0.125 + 0.5 ); vec2 q = vBud - vec2( what * 4.0, many * 8.0 );
		if ( many > 1.5 ) { float w = many > 2.5 ? 0.464 : 0.634; vec2 p = q - vec2( 0.0, 2.0 - 2.0 * w ); vec3 h = vec3( p.x - p.y * 0.57735, p.y * 1.1547, - p.x - p.y * 0.57735 ) * ( 0.5 / w ), o = floor( h + 0.5 ), g = abs( o - h );
			if ( g.x > g.y && g.x > g.z ) o.x = - o.y - o.z; else if ( g.y > g.z ) o.y = - o.x - o.z; else o.z = - o.x - o.y; if ( min( min( o.x, o.z ), o.y + many - 1.0 ) < - 0.5 ) discard; q = p / w - vec2( o.x * 2.0 + o.y, o.y * 1.7320508 ); c.rgb *= 0.84 + 0.32 * fract( o.x * 0.37 - o.y * 0.61 ); }
		float r = length( q ), l = max( c.r, max( c.g, c.b ) );
		if ( what > 2.5 ) { if ( r > 0.97 ) discard; c.rgb *= ( 0.80 + 0.28 * r ) * ( 1.0 + 0.22 * smoothstep( 0.12, 0.04, abs( q.x ) ) ); }
		else { bool pansy = what > 1.5; float a = atan( q.y, q.x ), o = 0.79 + 0.21 * abs( cos( a * ( pansy ? 2.5 : 2.0 ) ) ); if ( r > o ) discard;
			c.rgb *= mix( 0.74, 1.14, r / o ); if ( pansy ) c.rgb *= 1.0 - 0.72 * smoothstep( 0.58, 0.26, r ) * step( q.y, 0.2 ); c.rgb = mix( c.rgb, l * vec3( 1.0, 0.70, 0.10 ), smoothstep( pansy ? 0.17 : 0.27, pansy ? 0.10 : 0.17, r ) ); } }
	else if ( vBud.y > 0.58 ) { float k = vBud.y * 34.0 + step( 0.0, vBud.x ) * 0.5, f = abs( fract( k ) - 0.5 ) * 2.0, w = 0.35 + 0.65 * ( 1.0 - f * f ); if ( abs( vBud.x ) > w ) discard; c.rgb *= mix( 0.55, 1.35, 1.0 - f ) * ( 1.0 - 0.35 * abs( vBud.x ) ); } gl_FragColor = c; }`;

/** Where plants stand close together little light reaches the ground: a soft dark disc that follows it, or lies on the wall that they climb. Where the ground breaks off beside them, at the top of a wall or on the rim of a planter, there is none: it would hang over the edge. */
const SHADE_VERT = /* glsl */ `
#include <common>
${EM_SHARED}${EM_LENS}
uniform highp sampler2D tMapA; uniform vec4 uWin, uEye, uSpan; uniform vec3 uHere; uniform float uShade; in uvec4 aInst; out vec3 vAt;
/** How far the ground, as it is drawn, lies above y there; 0 where nobody knows. */
float rise( vec2 at, float y ) { vec4 a = textureLod( tMapA, ( at - uWin.xy ) * uWin.z, 0.0 ); return a.w < 0.002 || a.x < - 100.0 ? 0.0 : uWin.w + a.x - y; }
void main() {
	vec3 base = uintBitsToFloat( aInst.xyz ); vec2 e = vec2( gl_VertexID & 1, ( gl_VertexID >> 1 ) & 1 ) * 2.0 - 1.0; float R = float( aInst.w & 255u ) / 100.0, d = distance( base, uEye.xyz );
	vAt = vec3( e, ( 1.0 - smoothstep( uShade * 0.6, uShade, d ) ) * float( ( aInst.w >> 8 ) & 255u ) / 255.0 );
	if ( ( aInst.w >> 24 ) != 0u && vAt.z > 0.01 ) { float yaw = float( ( aInst.w >> 16 ) & 255u ) * 0.0245437; gl_Position = projectionMatrix * ( viewMatrix * vec4( base + vec3( cos( yaw ) * e.x * R + sin( yaw ) * 0.012, e.y * R, cos( yaw ) * 0.012 - sin( yaw ) * e.x * R ), 1.0 ) ); gl_Position.z -= 0.00003 * gl_Position.w; return; }
	// all four corners come to the same answer: does the ground bend under the disc, or does it break?
	vec2 at = base.xz + e * R, far = abs( base.xz - uHere.xy ) + R; float mid = 2.0 * rise( base.xz, base.y ), bend = max( abs( rise( base.xz - R, base.y ) + rise( base.xz + R, base.y ) - mid ), abs( rise( base.xz + vec2( R, - R ), base.y ) + rise( base.xz + vec2( - R, R ), base.y ) - mid ) ) / ( 0.10 + 0.45 * R ); vAt.z *= clamp( 2.6 - 1.6 * bend, 0.0, 1.0 );
	if ( vAt.z <= 0.01 || max( far.x, far.y ) > uHere.z || textureLod( tMapA, ( base.xz - uWin.xy ) * uWin.z, 0.0 ).w < 0.002 ) { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); return; }
	gl_Position = projectionMatrix * ( viewMatrix * vec4( at.x, base.y + clamp( rise( at, base.y ), - 0.6, 0.6 ) + 0.006, at.y, 1.0 ) ); gl_Position.z -= 0.00003 * gl_Position.w;
}`;
const SHADE_FRAG = 'in vec3 vAt; void main() { float r = length( vAt.xy ); gl_FragColor = vec4( vec3( 1.0 - vAt.z * ( 1.0 - smoothstep( 0.35, 1.0, r ) ) ), 1.0 ); }';

export const shadeMaterial = (uniforms: Record<string, THREE.IUniform>): THREE.ShaderMaterial => new THREE.ShaderMaterial({ name: 'cover-shade', vertexShader: SHADE_VERT, fragmentShader: SHADE_FRAG, uniforms, side: THREE.DoubleSide, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.DstColorFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });

/** Leaves in groups of eight, each a strip with so many rows of corners that ends in a point. */
export const leafGeometry = (rows: number, capacity: number): Pool => {
  const one: number[] = [], v = rows * 2 - 1; for (let r = 0; r < rows - 1; r++) { const o = r * 2; one.push(o, o + 1, o + 2); if (r < rows - 2) one.push(o + 2, o + 1, o + 3); } const ix = new Uint16Array(BATCH * one.length); for (let i = 0; i < BATCH; i++) ix.set(one.map((q) => q + i * v), i * one.length); const p = new Pool(ix, capacity, 4), n = BATCH * v;
  corners(p.geometry, 'aCorner', 4, n, (i) => { const c = i % v, k = c >> 1, top = c === v - 1; return [Math.floor(i / v), top ? 1 : rows > 4 ? [0, 0.32, 0.60, 0.84][k] : rows > 2 ? k * 0.56 : 0.05, top ? 0 : (c & 1) * 2 - 1, rows > 4 ? [0.62, 0.96, 1, 0.70, 0.70][k] : rows > 2 ? (k ? 1.10 : 0.75) : 1.55]; }); corners(p.geometry, 'aForm', 2, n, () => [rows > 2 ? 0.48 : 0.62, rows > 4 ? 1 : 0]); return p;
};
/** Clumps as they lie in shrubs.bin.gz: place in the cell in 1/32 m, kind + 4 · size in 1/40; of a flower bed 2 + 4 · size (0 to 7) + 32 · part of the pattern. */
export interface Cover { x: Uint8Array; z: Uint8Array; kind: Uint8Array }
/** Whatever else darkens the ground below it: place in the cell in 1/32 m, radius in cm. */
export interface Dark { x: Uint8Array; z: Uint8Array; r: Uint8Array }
/** Cells of 8 m, 180 to a row from the north-west corner of the core area. Clumps and discs lie in their lists cell after cell: `a` and `b` say where those of a cell begin and have one entry more for the end. */
interface Plot { key: Uint16Array; a: Uint32Array; b: Uint32Array; cover: Cover | null; dark: Dark; /** cells by blocks of 48 m */ blocks: Map<number, number[]>; seen: (Seen | undefined)[] }
/** What is looked up when a cell is first seen: heights of its clumps and discs in cm above y0, middle and radius of a ball round them. */
interface Seen { y0: number; h: Int16Array; y: number; r: number }
const ROW = 180, SIDE = 8, BLOCK = 6;
/** A step through n things that comes to every one of them and leaves each part of the walk spread evenly over all. */
export const stride = (n: number): number => { const gcd = (a: number, b: number): number => (b ? gcd(b, a % b) : a); let s = Math.max(1, Math.round(n * 0.618)); while (gcd(s, n) !== 1) s++; return s; };

export class Clumps {
  private plots: Plot[] = []; private pools: (Pool | null)[] = [null, null, null]; private dark: Pool | null = null; private meshes: THREE.Mesh[] = []; private held = new Hold(0.35); private e = new THREE.Vector3(); private map: { uWin: THREE.IUniform; uHere: THREE.IUniform; maps: { value: THREE.Texture | null }[] } | null = null; private posts: Float32Array | null = null;
  private uEye = { value: new THREE.Vector4() }; private uSpan = { value: new THREE.Vector4() }; private uFoot = { value: new THREE.Vector3() }; private uShade = { value: 0 }; private reach!: Reach; private own = litUniforms({ uEye: this.uEye, uSpan: this.uSpan, uFoot: this.uFoot }); private leaf = new THREE.ShaderMaterial({ name: 'cover', vertexShader: LEAF_VERT, fragmentShader: LEAF_FRAG, uniforms: this.own, lights: true, side: THREE.DoubleSide }); enabled = true; readonly stats = { clumps: 0, tris: 0 };
  constructor(private ctx: GameContext, private late: Late) { this.setQuality(ctx.quality); }
  private mesh(name: string, p: Pool, m: THREE.ShaderMaterial, order: number): Pool { const o = new THREE.Mesh(p.geometry, m); o.name = name; o.frustumCulled = false; o.receiveShadow = true; o.renderOrder = order; o.matrixAutoUpdate = false; o.raycast = () => {}; this.meshes.push(o); this.late.add(o, m === this.leaf); return p; }
  /** Meshes of the present quality, those that are not there yet. */
  private equip(): void {
    const R = this.reach; R.room.forEach((room, i) => { const rows = [5, 3, 2][i]; if (!room) return; const p = (this.pools[i] ??= this.mesh(`cover-${i}`, leafGeometry(rows, room), this.leaf, -4.05 + i * 0.01)); p.need(room); });
    const map = this.map; if (!map || !this.uShade.value || this.dark) return; const uniforms = { tMapA: map.maps[0], uWin: map.uWin, uHere: map.uHere, uEye: this.uEye, uSpan: this.uSpan, uShade: this.uShade };
    this.dark = this.mesh('cover-shade', new Pool(new Uint16Array([0, 1, 2, 2, 1, 3]), 3000, 4), shadeMaterial(uniforms), -51);
    if (this.posts) this.feet(this.posts);
  }
  /** The map of the ground round the player (turf.ts), from which the dark discs take the height of the ground. */
  standOn(map: NonNullable<Clumps['map']>): void { this.map = map; this.equip(); this.held.drop(); }
  /** Cells with so many clumps and discs each. The lists stay where they are and are not copied. */
  sow(key: Uint16Array, clumps: Uint16Array | null, discs: Uint16Array, cover: Cover | null, dark: Dark): void {
    const n = key.length, a = new Uint32Array(n + 1), b = new Uint32Array(n + 1), blocks = new Map<number, number[]>(); for (let i = 0; i < n; i++) { a[i + 1] = a[i] + (clumps ? clumps[i] : 0); b[i + 1] = b[i] + discs[i]; const k = Math.floor((key[i] % ROW) / BLOCK) + Math.floor(key[i] / ROW / BLOCK) * 64, l = blocks.get(k); if (l) l.push(i); else blocks.set(k, [i]); }
    this.plots.push({ key, a, b, cover, dark, blocks, seen: new Array(n) }); this.held.drop();
  }
  /** Trunks: x, z, radius each. The ground is darker at their feet. */
  trunks(posts: Float32Array): void { this.posts = posts; if (this.dark) this.feet(posts); }
  private feet(p: Float32Array): void {
    const n = p.length / 3, at = new Map<number, number[]>(), dark = { x: new Uint8Array(n), z: new Uint8Array(n), r: new Uint8Array(n) }; for (let i = 0; i < n; i++) { const k = Math.floor((p[i * 3] + 620) / SIDE) + Math.floor((p[i * 3 + 1] + 960) / SIDE) * ROW, l = at.get(k); if (l) l.push(i); else at.set(k, [i]); }
    const key = Uint16Array.from([...at.keys()].sort((a, b) => a - b)), many = new Uint16Array(key.length); let o = 0; key.forEach((k, c) => { const l = at.get(k)!; many[c] = l.length; for (const i of l) { dark.x[o] = (p[i * 3] + 620 - (k % ROW) * SIDE) * 32; dark.z[o] = (p[i * 3 + 1] + 960 - Math.floor(k / ROW) * SIDE) * 32; dark.r[o++] = Math.min(255, p[i * 3 + 2] * 190 + 18); } });
    this.posts = null; this.sow(key, null, many, null, dark);
  }
  /** Make new lists of what is drawn. */
  show(): void { this.held.drop(); }
  setQuality(q: QualitySettings): void { const r = (this.reach = REACH[q.tier]); this.uSpan.value.set(r.leaves, r.near, r.thin, r.end); this.uShade.value = q.grass.density > 0 ? r.shade : 0; this.held.drop(); this.equip(); }
  private look(p: Plot, c: number): Seen {
    const w = this.ctx.world, x0 = -620 + (p.key[c] % ROW) * SIDE, z0 = -960 + Math.floor(p.key[c] / ROW) * SIDE, a = p.a[c], n = p.a[c + 1] - a, b = p.b[c], m = p.b[c + 1] - b, h = new Int16Array(n + m), y0 = plainHeight(w, x0 + 4, z0 + 4); let lo = 1e9, hi = -1e9;
    for (let i = 0; i < n + m; i++) { const s = i < n ? p.cover! : p.dark, q = i < n ? a + i : b + i - n, y = Math.round((plainHeight(w, x0 + (s.x[q] + 0.5) / 32, z0 + (s.z[q] + 0.5) / 32) - y0 + (i < n ? 0.03 : 0)) * 100); h[i] = y; if (y < lo) lo = y; if (y > hi) hi = y; }
    return (p.seen[c] = { y0, h, y: y0 + (lo + hi) / 200 + 0.15, r: Math.hypot(5.66, (hi - lo) / 200) + 0.5 });
  }

  update(camera: THREE.PerspectiveCamera, foot: THREE.Vector3): void {
    const R = this.reach, e = this.e.setFromMatrixPosition(camera.matrixWorld); if (!this.enabled) { for (const p of [...this.pools, this.dark]) if (p) p.geometry.instanceCount = 0; this.held.drop(); return; }
    this.uEye.value.set(e.x, e.y, e.z, (2 * Math.tan((camera.fov * Math.PI) / 360)) / Math.max(1, this.ctx.renderer.domElement.height)); this.uFoot.value.copy(foot); const { held } = this, { room } = held; if (!held.stale(camera)) return;
    const pools = this.pools, last = pools[2]!, one = !R.room[0], { dark } = this, S = dark && this.uShade.value ? this.uShade.value + room : 0, n = [0, 0, 0, 0], end = R.end + room; let count = 0, X = 0, Y = 0, Z = 0, word = 0;
    const put = (p: Pool, i: number, w: number): void => { const d = p.data, f = p.floats, a = i * 4; f[a] = X; f[a + 1] = Y; f[a + 2] = Z; d[a + 3] = w; }, B = BLOCK * SIDE, reach = end + 6, i0 = Math.floor((e.x - reach + 620) / B), i1 = Math.floor((e.x + reach + 620) / B), j0 = Math.floor((e.z - reach + 960) / B), j1 = Math.floor((e.z + reach + 960) / B);
    for (const p of this.plots) for (let j = Math.max(0, j0); j <= j1; j++) for (let i = Math.max(0, i0); i <= Math.min(63, i1); i++) for (const c of p.blocks.get(j * 64 + i) ?? []) {
      const a = p.a[c], many = p.a[c + 1] - a; if (!many && !S) continue; const x0 = -620 + (p.key[c] % ROW) * SIDE, z0 = -960 + Math.floor(p.key[c] / ROW) * SIDE, u = x0 + 4 - e.x, w = z0 + 4 - e.z, flat = u * u + w * w; if (flat > reach * reach || (!many && flat > (S + 7) ** 2)) continue;
      const s = p.seen[c] ?? this.look(p, c), v = s.y - e.y, dc = Math.sqrt(flat + v * v), d0 = Math.max(0, dc - s.r - room); if (d0 > R.end || held.side(x0 + 4, s.y, z0 + 4, s.r + room + dc * held.turn) < 0) continue;
      const lim = 1.25 * Math.min(1, (R.thin / Math.max(d0, 0.1)) ** 1.3), step = many ? stride(many) : 0, h = s.h; // the clumps of a cell in an order in which the first ones are spread evenly over it: far cells show only those
      for (let k = 0, i = 0; k < many; k++, i = (i + step) % many) {
        const rank = Math.floor(((k + 0.5) / many) * 256); if (rank / 255 >= lim) break; const q = a + i, kind = p.cover!.kind[q]; X = x0 + (p.cover!.x[q] + 0.5) / 32; Z = z0 + (p.cover!.z[q] + 0.5) / 32; Y = s.y0 + h[i] / 100; word = rank | ((kind >> 2) << 8) | (kind & 2 ? 1 << 20 : (kind & 1) << 14); count++;
        if (d0 > 20) { if (n[2] < last.capacity) put(last, n[2]++, word); continue; }
        const dx = X - e.x, dy = Y + 0.15 - e.y, dz = Z - e.z, d = Math.max(0, Math.sqrt(dx * dx + dy * dy + dz * dz) - room), l = one || d >= 20 ? 2 : d < R.near * 1.15 ? 0 : 1, pool = pools[l]!, leaves = Math.min(R.leaves, Math.max(MIN, R.leaves * (R.near / Math.max(d, 0.01)) ** 1.1)), b = l > 1 && !one ? 1 : Math.ceil(leaves / BATCH - 0.01); for (let j = 0; j < b && n[l] < pool.capacity; j++) put(pool, n[l]++, word | (j << 15));
        if (d < S && n[3] < dark!.capacity) put(dark!, n[3]++, (kind & 2 ? 26 : Math.round((kind & 1 ? 34 : 40) * ((kind >> 2) / 40))) | (150 << 8));
      }
      if (d0 < S) for (let i = p.b[c], z = p.b[c + 1], o = many - i; i < z && n[3] < dark!.capacity; i++) { X = x0 + (p.dark.x[i] + 0.5) / 32; Z = z0 + (p.dark.z[i] + 0.5) / 32; Y = s.y0 + h[o + i] / 100; put(dark!, n[3]++, Math.min(255, Math.round(p.dark.r[i] * 1.15)) | (150 << 8)); }
    }
    pools.forEach((p, i) => p?.flush(n[i])); dark?.flush(n[3]); this.stats.clumps = count; this.stats.tris = n[0] * BATCH * 7 + n[1] * BATCH * 3 + n[2] * BATCH + n[3] * 2;
  }
  dispose(): void { for (const m of this.meshes) { this.ctx.scene.remove(m); m.geometry.dispose(); (m.material as THREE.Material).dispose(); } }
}
