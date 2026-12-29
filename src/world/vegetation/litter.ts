import * as THREE from 'three';
import type { GameContext, QualitySettings } from '../../core/types.ts';
import { G } from '../../render/globals.ts';
import { lawnBlades } from '../lawn.ts';
import { NOISE } from './close.ts';
import type { Kit } from './data.ts';
import type { FallenMap } from './fallen.ts';
import { corners, Hold, type Late } from './pool.ts';
import { GUARD, LENS_PARS, litUniforms } from './shaders.ts';
import { groundOf, litterTile, Squares } from './squares.ts';
import { GROUND_SUN, HASH, type GroundWindow } from './turf.ts';

/**
 * Loose things on the ground round the player: pine straw and shredded bark in the beds, twigs, curled leaves in the colour of the tree that
 * dropped them, and leaves on their way down.  Like the grass (turf.ts) none of them is stored: square and number give place, size and colour.
 * What lies where comes from the ground window of the grass and from the map of fallen leaves; the ground texture goes on with the same mean colour.
 */
const BATCH = 32, enum_ = { bed: 0, strew: 1, leaf: 2, fall: 3 } as const;
/** Radius of the needles and chips, of the curled leaves, of the flat ones; pieces per square metre next to the player. */
interface Reach { strip: number; near: number; leaf: number; straw: number; leaves: number; fall: number }
const REACH: Record<QualitySettings['tier'], Reach | null> = {
  mini: null, low: { strip: 0, near: 2.5, leaf: 9, straw: 0, leaves: 28, fall: 18 }, medium: { strip: 9, near: 4.5, leaf: 15, straw: 640, leaves: 32, fall: 30 }, high: { strip: 13, near: 6.5, leaf: 20, straw: 832, leaves: 36, fall: 40 }, ultra: { strip: 18, near: 9, leaf: 28, straw: 1024, leaves: 40, fall: 50 },
};
/** Ground hidden by one leaf, square metres. */
const LEAF = 0.0046;

const HEAD = /* glsl */ `
#define EM_CORE
#include <common>
precision highp sampler2DArray; uniform highp sampler2D tMapA, tTile; uniform sampler2D tMapB, tMapC, tMapD, tMapE, tKind, uLawnDrop; uniform vec4 uWin, uEye, uFull, uLawnDropBox; uniform vec3 uHere; uniform float uTurfHigh; in ivec4 aCell; in vec4 aCorner; // number in the batch, across - 1 … 1, along 0 … 1, 1 where it can bend
${LENS_PARS} ${GROUND_SUN} ${HASH}
vec4 mapA( vec2 at ) { return textureLod( tMapA, ( at - uWin.xy ) * uWin.z, 0.0 ); }
/** How far apart the heights of the four texels round a point are: much where a wall or a step runs through between them, or where the ground ends. Nothing can lie there. */
float rift( vec2 at ) { uvec2 n = uvec2( textureSize( tMapA, 0 ) ), t = uvec2( ( fract( ( at - uWin.xy ) * uWin.z ) + 1.0 ) * vec2( n ) - 0.5 ); vec4 h = vec4( texelFetch( tMapA, ivec2( t % n ), 0 ).x, texelFetch( tMapA, ivec2( ( t + uvec2( 1u, 0u ) ) % n ), 0 ).x, texelFetch( tMapA, ivec2( ( t + uvec2( 0u, 1u ) ) % n ), 0 ).x, texelFetch( tMapA, ivec2( ( t + 1u ) % n ), 0 ).x ); return max( max( h.x, h.y ), max( h.z, h.w ) ) - min( min( h.x, h.y ), min( h.z, h.w ) ); }
/** Upright direction of the ground at a point, from the heights 12 cm around it. */
vec3 groundUp( vec2 at, float h ) { const float e = 0.12; vec4 a = vec4( mapA( at + vec2( e, 0.0 ) ).x, mapA( at - vec2( e, 0.0 ) ).x, mapA( at + vec2( 0.0, e ) ).x, mapA( at - vec2( 0.0, e ) ).x ); a = mix( a, vec4( h ), greaterThan( abs( a - h ), vec4( 0.2 ) ) ); vec2 g = ( a.xz - a.yw ) / ( 2.0 * e ); return normalize( vec3( - clamp( g.x, - 0.7, 0.7 ), 1.0, - clamp( g.y, - 0.7, 0.7 ) ) ); }
/** Light of the sky on something small that lies there: open = how much of the sky it sees. */
vec3 skyOn( vec3 p, vec3 n, float open ) { return emAmbientIrradiance( p, n, vec4( 0.5 * open, 0.0, 0.5 * open, 0.0 ) ) + turfLamps( p, p.y, n ); }
#define GONE { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); return; }
`;

/** Needles, shreds of bark and twigs: narrow strips of 2 × 3 points, lit like little rods or plates. */
const STRIP_VERT = /* glsl */ `
${HEAD} out vec4 vCol;
void main() {
	int j = aCell.w * ${BATCH} + int( aCorner.x ), tuft = j / 3, nth = j % 3; bool bed = aCell.z == ${enum_.bed}; float t = aCorner.z, e = aCorner.y; vCol = vec4( 0.0 );
	uvec3 a = pcg( uvec3( aCell.x + 65536, aCell.y + 65536, 12000 + tuft + aCell.z * 5000 ) ), b = pcg( uvec3( aCell.x + 65536, aCell.y + 65536, 32000 + j + aCell.z * 5000 ) ); vec3 r = LOW( a ), q = HIGH( a ), k = LOW( b ), u = HIGH( b ); float w1 = fract( u.x * 7.0 + k.z * 3.0 );
	// what this place asks for: a tuft of three needles, a shred of bark, a twig
	vec2 home = vec2( aCell.xy ) + r.xy, m = ( home - uWin.xy ) * uWin.z; vec4 me = textureLod( tMapE, m, 0.0 ), mc = textureLod( tMapC, m, 0.0 ), mk = textureLod( tKind, ( home - uLawnDropBox.xy ) * uLawnDropBox.z, 0.0 ); float pick = r.z, far = distance( vec3( home.x, uWin.w + mapA( home ).x, home.y ), uEye.xyz );
	float soft = clamp( ( me.x + me.y ) * 1.4 - 0.2, 0.0, 1.0 ), straw = bed ? me.x : mk.x * min( mc.z * 2.2, 1.0 ) * ( 1.0 - soft ), thick = min( 1.0, pow( 2.6 / far, 1.15 ) ), room = float( j ) / uFull.x; bool needle, chip = false, twig = false, tassel = ! bed && nth != 1 && uEmSeason.x > 0.3 && k.z * 3.7 < 1.1 * mk.y * smoothstep( 0.3, 0.8, uEmSeason.x );
	if ( bed ) { chip = me.y > me.x; needle = ! chip; if ( me.x + me.y < 0.35 + 0.5 * ( pick - 0.5 ) || room > thick * ( chip ? 0.75 : 1.0 ) ) GONE }
	else if ( tassel ) { needle = false; if ( room > thick * 0.22 ) GONE } else { twig = nth == 2 && pick < ( 0.02 + 0.10 * me.z ) * ( 1.0 - 0.7 * me.w ) + 0.05 * min( mc.z, 0.4 ); needle = ! twig; if ( twig ? far > uFull.y : ( pick > straw * 1.3 || room > thick * 0.22 ) ) GONE }
	float fade = 1.0 - smoothstep( uFull.y * ( 0.55 + 0.3 * k.x ), uFull.y * ( 0.70 + 0.3 * k.x ), far ), snow = uEmWeather.z; fade *= 1.0 - smoothstep( 0.10, 0.45, snow ); if ( fade <= 0.02 ) GONE
	if ( ! needle ) { home = vec2( aCell.xy ) + k.xy; q = vec3( u.xy, q.z ); if ( chip && textureLod( tMapE, ( home - uWin.xy ) * uWin.z, 0.0 ).y < 0.3 + 0.4 * u.z ) GONE }
	// ---- shape
	bool stick = chip && w1 < 0.05; // tassel: the spent catkins of the oaks, soft yellow-brown strings
	float yaw = q.x * TAU2 + ( needle ? ( float( nth ) - 1.0 ) * 0.10 + ( k.x - 0.5 ) * 0.10 : 0.0 ), len = needle ? 0.12 + 0.09 * q.y : stick ? 0.10 + 0.12 * u.z : chip ? 0.024 + 0.085 * u.z * u.z : tassel ? 0.030 + 0.040 * u.z : 0.08 + 0.26 * u.z * u.z, hw = needle ? 0.00075 : stick ? 0.0021 : chip ? 0.0026 + 0.0060 * k.z * k.z : tassel ? 0.0017 : 0.0016 + 0.0024 * k.z, layer = q.z; vec2 way = vec2( cos( yaw ), sin( yaw ) ), at = home + ( needle ? ( u.xy - 0.5 ) * 0.02 + ( vec2( q.z, r.z ) - 0.5 ) * ( bed ? 0.10 + 0.24 * step( 0.75, q.y ) : 0.1 ) : vec2( 0.0 ) ) + way * len * ( t - 0.5 );
	float bow = ( k.y - 0.5 ) * ( needle ? 0.16 : chip ? 0.10 : tassel ? 1.3 : 0.26 ); at += vec2( - way.y, way.x ) * bow * len * ( 1.0 - 4.0 * ( t - 0.5 ) * ( t - 0.5 ) );
	if ( rift( home ) > 0.15 ) GONE vec4 ma = mapA( at ); { float h = mapA( home ).x; if ( abs( ma.x - h ) > 0.15 ) ma.x = h; } float stand = uTurfHigh * mc.x * 2.5 * ma.y, tilt = ( needle ? 0.10 + 0.55 * k.z * k.z * k.z : chip ? 0.10 + 0.5 * u.x * u.x : 0.05 ) * ( bed ? 1.0 : 0.6 ), y = bed ? 0.002 + 0.020 * layer : stand * ( 0.25 + 0.55 * layer ) + 0.0015; vec3 up = groundUp( at, ma.x ), p = vec3( at.x, uWin.w + ma.x + y + tilt * len * ( nth == 1 ? 1.0 - t : t ), at.y );
	vec3 V = uEye.xyz - p; float d = length( V ), thin = uEye.w * d; V /= d; vec3 T = normalize( vec3( way.x, ( nth == 1 ? - tilt : tilt ) - dot( up.xz, way ), way.y ) ), S, n; float wide = max( hw, thin * ( needle ? 0.42 : 0.5 ) ) * mix( 0.5, 1.0, fade );
	if ( chip ) { S = normalize( vec3( - way.y, ( u.y - 0.5 ) * 1.1, way.x ) ); n = normalize( cross( S, T ) ); if ( n.y < 0.0 ) n = - n; n = normalize( n + S * e * 0.55 + T * ( t - 0.5 ) * 0.5 ); wide *= t == 0.5 ? 1.0 : 0.62; } else { S = normalize( cross( T, V ) + 1e-5 ); n = normalize( V + up * 0.35 + S * e * 0.8 ); }
	vec3 P = p + S * ( e * wide ); gl_Position = projectionMatrix * ( viewMatrix * vec4( P, 1.0 ) );
	// ---- colour and light
	vec3 L = uEmSunDir, alb = needle ? mix( vec3( 0.128, 0.072, 0.037 ), vec3( 0.205, 0.108, 0.050 ), k.x ) * ( 0.50 + 0.95 * k.y ) : stick ? vec3( 0.235, 0.185, 0.135 ) * ( 0.7 + 0.5 * k.y ) : chip ? mix( vec3( 0.042, 0.026, 0.018 ), vec3( 0.135, 0.092, 0.064 ), k.x * k.x ) * ( 0.6 + 0.8 * k.y ) : tassel ? mix( vec3( 0.235, 0.165, 0.070 ), vec3( 0.330, 0.270, 0.105 ), k.x ) * ( 0.7 + 0.5 * k.y ) : mix( vec3( 0.105, 0.082, 0.062 ), vec3( 0.205, 0.180, 0.150 ), k.x );
	if ( needle && k.y > 0.965 ) alb = vec3( 0.290, 0.190, 0.100 ); float wet = uEmWeather.x * smoothstep( 0.3, 0.8, ma.w ); alb *= 1.0 - 0.38 * wet;
	float deep = bed ? mix( 0.42, 1.0, layer ) : mix( 0.55, 1.0, layer * 0.7 + 0.3 * ( 1.0 - ma.y ) ), sun = turfSun( p + L * 0.02 ) * emCloudShadow( p ) * mix( deep, 1.0, 0.35 ), tl = dot( T, L ), lit = chip ? max( dot( n, L ), 0.0 ) : max( dot( n, L ) * 0.75 + 0.25 * sqrt( max( 1.0 - tl * tl, 0.0 ) ), 0.0 ); vec3 H = HALFWAY( L, V ); float th = chip ? dot( n, H ) : dot( T, H ), gloss = pow( chip ? max( th, 0.0 ) : sqrt( max( 1.0 - th * th, 0.0 ) ), mix( 40.0, 90.0, wet ) ) * ( needle ? 0.055 : 0.03 ) * mix( 1.0, 3.5, wet );
	vec3 E = uEmSunColor * sun, sky = skyOn( p, up, ma.w ) * deep; vCol = vec4( emAtmosphere( alb * RECIPROCAL_PI * ( E * lit + sky ) + E * gloss * step( 0.0, L.y ) + sky * RECIPROCAL_PI * 0.03 * ( 1.0 + 2.0 * wet ), P ), 1.0 );
}`;
// with several samples a pixel, a pixel at the edge of a blade asks for its colour beside the blade, where it can be anything: hence the limits here and in the other small things on the ground
const STRIP_FRAG = 'in vec4 vCol; void main() { gl_FragColor = vec4( clamp( vCol.rgb, vec3( 0.0 ), vec3( 8.0 ) ), vCol.a ); }';

/** Shapes of the loose leaves: first tile of layer 40, half width and half height of what the tile holds, length in metres. */
const LEAVES: [string, number, number, number][] = [['s_oak', 0.46, 0.86, 0.135], ['s_oak2', 0.40, 0.86, 0.125], ['s_maple', 0.76, 0.86, 0.095], ['s_maple2', 0.78, 0.86, 0.100], ['s_tulip_0', 0.80, 0.94, 0.130], ['s_tulip_2', 0.79, 0.94, 0.125], ['s_gum_0', 0.90, 0.94, 0.120], ['s_gum_2', 0.89, 0.94, 0.115], ['s_willow', 0.22, 0.86, 0.095], ['s_beech', 0.46, 0.86, 0.085]];

/** Right in front of the eye (metres from it, `high` and `ultra`) a leaf has many points, a picture of its own from the finest scans and light for every pixel. FINE: how the pictures of LEAVES lie in that atlas of 4 x 3: how much of the tile, how far down. */
const CLOSE: Partial<Record<QualitySettings['tier'], number>> = { high: 0.9, ultra: 1.3 }, FINE = [0, 0, 0, 0, 0, 0, 0.1167, 0.0886, 0, 0].map((down) => new THREE.Vector2(1.1358, down));
/** Leaves, bent along and across. SHADE draws what they darken on hard ground instead, CLOSE leaves the light to LEAF_CLOSE. */
const LEAF_VERT = (shade = false, close = false): string => /* glsl */ `
${HEAD} uniform vec4 uShape[ ${LEAVES.length} ]; uniform vec4 uReach; out vec3 vUv; out vec3 vHaze; ${close ? `uniform vec2 uFine[ ${LEAVES.length} ]; out vec4 vHow; out vec3 vN, vS, vT, vP, vTone, vSun, vSky; out float vAir;` : shade ? '' : 'out vec3 vTint, vLight; out float vPer;'} out float vStay;
void main() {
	int j = aCell.w * ${BATCH} + int( aCorner.x ); bool down = aCell.z == ${enum_.fall}; float s = aCorner.y, t = aCorner.z;
	uvec3 a = pcg( uvec3( aCell.x + 65536, aCell.y + 65536, 60000 + j + aCell.z * 4096 ) ), b = pcg( a + 77u ), c0 = pcg( b + 31u ); vec3 r = LOW( a ), q = HIGH( a ), k = LOW( b ), u = HIGH( b ), w = LOW( c0 ), z = HIGH( c0 ); vUv = vHaze = vec3( 0.0 ); vStay = 1.0; ${close ? 'vHow = vec4( 0.0 ); vN = vS = vT = vP = vTone = vSun = vSky = vec3( 0.0 ); vAir = 1.0;' : shade ? '' : 'vTint = vLight = vec3( 0.0 ); vPer = 1.0;'}
	vec2 at = ( vec2( aCell.xy ) + r.xy ) * ( down ? ${'12.0'} : 1.0 ), m = ( at - uWin.xy ) * uWin.z, o = ( at - uLawnDropBox.xy ) * uLawnDropBox.z; vec4 ma = textureLod( tMapA, m, 0.0 ), mc = textureLod( tMapC, m, 0.0 ), me = textureLod( tMapE, m, 0.0 ), md = textureLod( uLawnDrop, o, 0.0 ), mk = textureLod( tKind, o, 0.0 ); float d = distance( vec3( at.x, uWin.w + ma.x, at.y ), uEye.xyz );
	// ---- how many: as many as the ground asks for, more at the feet of walls and trunks
	if ( ma.w < 0.002 ) GONE float share = mc.z * ( 1.0 - 0.85 * mk.x ), want = - log( 1.0 - min( share, 0.95 ) ) / ${LEAF}, room = uFull.z * ( 1.0 + 2.0 * ( 1.0 - smoothstep( 0.23, 0.60, d / uReach.y ) ) ), size = down ? 1.0 : clamp( ( room - float( j ) - r.z ) / ( 0.2 * room ), 0.0, 1.0 ); size *= 1.0 - smoothstep( uReach.y * ( 0.60 + 0.25 * k.x ), uReach.y * ( 0.72 + 0.28 * k.x ), d ); size *= 1.0 - smoothstep( 0.15, 0.5, uEmWeather.z );
	if ( down ) { want = md.a * 3.0 * ( uEmSeason.z * 44.0 + uEmSeason.w * 1.5 + uEmSeason.x * 1.0 + uEmSeason.y * 1.5 ) * ( 0.25 + 1.5 * uEmWind.z ) * ( 1.0 - 0.8 * mk.x ); size = 1.2 - 1.2 * smoothstep( uReach.z * 0.7, uReach.z, d ); }
	if ( float( j ) + r.z > want || size <= 0.02 || ( down ? max( abs( at.x - uHere.x ), abs( at.y - uHere.y ) ) > uHere.z : rift( at ) > 0.15 ) ) GONE
	${shade ? 'if ( me.w < 0.5 && me.x + me.y < 0.5 || ma.y > 0.3 ) GONE' : ''}
	bool petal = md.b * md.b > 0.10 + 0.08 * z.x; ${shade ? 'if ( petal ) GONE' : ''} // of cherry, crape myrtle or, larger, of dogwood
	// ---- which leaf: one kind of lobed and one of small leaves under the same trees
	float sum = max( mk.y + mk.z + mk.w, 1e-3 ), g = q.x * sum, spot = fract( sin( dot( floor( at / 11.0 ), vec2( 12.9898, 78.233 ) ) ) * 43758.5453 ); int id = g < mk.y ? ( q.y < 0.5 ? 0 : 1 ) : g < mk.y + mk.z ? ( spot < 0.5 ? 2 : spot < 0.78 ? 4 : 6 ) + ( q.y < 0.5 ? 0 : 1 ) : spot < 0.55 ? 8 : 9; vec4 shape = uShape[ id ]; float len = petal ? ( down ? 0.022 : 0.15 ) : shape.w * ( 0.62 + 0.62 * k.y ), old = clamp( mix( 1.05, 0.35, uEmSeason.z ) + ( q.z - 0.5 ) * mix( 0.5, 1.0, uEmSeason.z ), 0.0, 1.0 );
	// ---- how it lies: on the tips of the grass, slanting; on stone nearly flat; the wind turns those that fall over and over
	vec3 up = down ? vec3( 0.0, 1.0, 0.0 ) : groundUp( at, ma.x ); float yaw = k.z * TAU2, psi = u.x * TAU2, lawn = smoothstep( 0.2, 0.6, ma.y ), tilt = petal ? 0.10 * lawn * u.y : mix( 0.03 + 0.22 * u.y * u.y, 0.12 + 0.95 * u.y * u.y, lawn ), over = u.z < 0.44 ? - 1.0 : 1.0; vec3 p = vec3( at.x, uWin.w + ma.x + uTurfHigh * mc.x * 2.5 * lawn * ( 0.35 + 0.55 * w.x ) + ( me.x + me.y ) * 0.012 + 0.0015, at.y );
	vec3 A, B, N; float amp = 0.0; if ( ! down && ! petal ) { float puff = 0.5 + 0.5 * sin( dot( at, uEmWind.xy ) * 0.7 - uEmTime * 0.8 + z.x * 2.0 ); tilt += lawn * min( uEmWind.z, 0.5 ) * ( 0.15 + uEmWind.w * puff * puff ) * ( 0.12 + u.y * u.y ) * 0.25 * ( sin( uEmTime * ( 2.1 + 1.7 * z.x ) + z.y * TAU2 ) + 0.55 * sin( uEmTime * ( 5.3 + 2.9 * z.z ) + z.x * 40.0 ) ) * ( 1.0 - 0.7 * uEmWeather.x ); }
	if ( down ) {
		float high = 5.0 + 7.0 * w.x, speed = 0.75 + 0.6 * w.y, rest = 1.5, T0 = high / speed + rest, f = fract( uEmTime / T0 + w.z ) * T0, fallen = min( f * speed, high ), air = smoothstep( 0.0, 0.25, high - fallen ); size *= smoothstep( 0.0, 0.5, f ) * ( 1.0 - smoothstep( T0 - 0.5, T0, f ) ); float left = ( high - fallen ) / speed, ph = f * ( 1.6 + 1.7 * z.x ) + z.y * TAU2; // the paths end at their place, so they begin upwind of it
		p.y += high - fallen; p.xz -= uEmWind.xy * uEmWind.z * 2.4 * left; p.xz += vec2( cos( ph ), sin( ph ) ) * ( 0.25 + 0.45 * z.z ) * air; p.y += 0.10 * sin( ph * 2.0 ) * air; vec3 ax = normalize( vec3( z.x - 0.5, ( z.y - 0.5 ) * 0.6, z.z - 0.5 ) ); float turn = f * ( 1.4 + 3.2 * z.y ) * air + psi, cs = cos( turn ), sn = sin( turn );
		A = vec3( cos( yaw ), 0.0, sin( yaw ) ); A = A * cs + cross( ax, A ) * sn + ax * dot( ax, A ) * ( 1.0 - cs ); N = normalize( cross( A, ax + 0.01 ) ); B = cross( N, A ); vStay = mix( 1.0, 0.88, air ); if ( size <= 0.02 ) GONE
	} else { N = normalize( up + vec3( cos( psi ), 0.0, sin( psi ) ) * tilt ); A = vec3( cos( yaw ), 0.0, sin( yaw ) ); A = normalize( A - N * dot( N, A ) ); B = cross( N, A ); N *= over; }
	float BENT = petal ? 0.0 : aCorner.w; float W = len * 0.5 * ( petal ? 1.0 : shape.y / shape.z ), bow = mix( 0.06, 0.95, w.y * w.y ) * ( 0.5 + 0.7 * old ), c1 = bow * sign( w.z - 0.18 ) * BENT, c2 = ( w.z - 0.35 ) * 0.34 * BENT, c3 = ( w.x - 0.5 ) * 0.8 * BENT, l = t - 0.5, sq = s * s; W *= 1.0 - 0.28 * bow; len *= 1.0 - 0.10 * bow;
	float hang = c1 * W * sq + c2 * len * 4.0 * l * l + c3 * W * s * l, low = min( 0.0, min( c1 * W + min( c2, 0.0 ) * len, min( c2, 0.0 ) * len ) ) - abs( c3 ) * W * 0.25; if ( over < 0.0 ) low = - max( 0.0, max( c1, 0.0 ) * W + max( c2, 0.0 ) * len ) - abs( c3 ) * W * 0.25;
	${close ? `float wa = BENT * W * ( 0.05 + 0.11 * old ), ph1 = l * 13.0 + w.y * 9.0, wb = BENT * W * 0.040, ph2 = s * 4.4 + l * 8.0 + w.x * 9.0; hang += wa * sq * s * sin( ph1 ) + wb * sin( ph2 );` : ''}
	vec3 P = p + ( A * len * l + B * W * s + N * hang ) * size; if ( ! down ) P -= up * low * size * 0.92;
	vec3 dl = A * len + N * ( c2 * len * 8.0 * l + c3 * W * s ), ds = B * W + N * ( 2.0 * c1 * W * s + c3 * W * l ), n; ${close ? 'dl += N * ( 13.0 * wa * sq * s * cos( ph1 ) + 8.0 * wb * cos( ph2 ) ); ds += N * ( 3.0 * wa * sq * sin( ph1 ) + 4.4 * wb * cos( ph2 ) );' : ''} n = normalize( cross( dl, ds ) ); vec4 tl = texelFetch( tTile, ivec2( 0, int( uShape[ id ].x ) ), 0 ), ti = texelFetch( tTile, ivec2( 1, int( uShape[ id ].x ) ), 0 );
	vUv = vec3( tl.xy + tl.z * ( 0.5 + 0.5 * vec2( s * shape.y, - ( t * 2.0 - 1.0 ) * shape.z ) ), tl.w ); if ( petal ) vUv = vec3( vec2( s, t * 2.0 - 1.0 ) * 0.5 + 0.5 + floor( vec2( w.x, w.y ) * 60.0 ), down ? - 1.0 : mk.z > mk.w ? - 3.0 : - 6.0 ); vec3 L = uEmSunDir; float sun = turfSun( p + L * 0.03 ) * emCloudShadow( p );
	${shade ? `// ---- the shadow lies on the ground, away from the sun, and is softer the higher the leaf
	float high = max( dot( P - p, up ), 0.0 ) + 0.004 + 0.45 * bow * W; vec3 F = P - up * ( high - 0.004 ) - ( L.y > 0.02 ? vec3( L.x, 0.0, L.z ) / max( L.y, 0.25 ) * high * step( 0.02, sun ) : vec3( 0.0 ) ); F = p + ( F - p ) * 1.12 + up * 0.0025; gl_Position = projectionMatrix * ( viewMatrix * vec4( F, 1.0 ) ); gl_Position.z -= 0.00002 * gl_Position.w;
	vec3 E = uEmSunColor * sun * max( dot( up, L ), 0.0 ), sky = skyOn( p, up, ma.w ); vHaze = mix( vec3( 1.0 ), sky * 0.66 / max( E + sky, vec3( 1e-6 ) ), size * ( 1.0 - smoothstep( uReach.y * 0.35, uReach.y * 0.62, d ) ) );` : `// ---- light
	vec3 V = normalize( uEye.xyz - P ); bool under = dot( n, V ) < 0.0; if ( under ) n = - n; under = under != ( over < 0.0 ); gl_Position = projectionMatrix * ( viewMatrix * vec4( P, 1.0 ) );
	vec3 tone = md.a > 0.004 ? md.rgb * md.rgb : vec3( 0.20, 0.13, 0.07 ), dry = vec3( 0.215, 0.140, 0.082 ); tone = mix( tone * mix( vec3( 1.18, 0.86, 0.80 ), vec3( 0.92, 1.22, 1.0 ), q.y ), dry, smoothstep( 0.35, 0.90, old ) * 0.94 ) * ( 0.58 + 0.66 * u.y ); ${close ? '' : 'if ( under ) tone = mix( tone, vec3( dot( tone, vec3( 0.3, 0.55, 0.15 ) ) ) * vec3( 1.20, 1.05, 0.84 ), 0.50 ) * 1.12;'} float wet = uEmWeather.x * smoothstep( 0.3, 0.8, ma.w ); ${close ? '' : 'vTint = petal ? md.rgb * md.rgb * ( 0.92 + 0.16 * u.y ) * ( 1.0 - 0.20 * wet ) : tone * ( 1.0 - 0.40 * wet ) / max( ti.y, 0.05 ); vPer = 1.0 / max( ti.y, 0.05 );'}
	float nl = dot( n, L ), open = mix( 0.72, 1.0, clamp( n.y * 0.5 + 0.5, 0.0, 1.0 ) ), inside = 1.0 - 0.30 * abs( c1 ) * ( 1.0 - sq ) * step( 0.0, c1 * ( under ? - 1.0 : 1.0 ) ); vec3 E = uEmSunColor * sun, sky = skyOn( p, normalize( up + n * 0.6 ), ma.w ), Hh = HALFWAY( L, V ), haze = emAtmosphere( vec3( 0.0 ), P ), clear = emAtmosphere( vec3( 1.0 ), P ) - haze;
	${close ? `vTone = petal ? md.rgb * md.rgb * ( 0.92 + 0.16 * u.y ) * ( 1.0 - 0.20 * wet ) : tone * ( 1.0 - 0.40 * wet ); vHaze = haze; vAir = dot( clear, vec3( 0.3333 ) ); vN = under != ( over < 0.0 ) ? - n : n; vS = normalize( ds ); vT = normalize( dl ); vP = P - cameraPosition; vSun = E; vSky = sky; vHow = vec4( over, old, dot( P - vec3( at.x, uWin.w + ma.x, at.y ), up ), uTurfHigh * mc.x * 2.5 * lawn );
	if ( ! petal ) { vec2 pic = 0.5 + 0.5 * uFine[ id ].x * ( vec2( s * shape.y, - ( t * 2.0 - 1.0 ) * shape.z ) - vec2( 0.0, uFine[ id ].y ) ); vUv = vec3( ( vec2( float( id % 4 ), float( id / 4 ) ) + pic ) / vec2( 4.0, 3.0 ), 0.0 ); }` : `
	vLight = RECIPROCAL_PI * ( E * ( max( nl, 0.0 ) + max( - nl, 0.0 ) * vec3( 0.52, 0.40, 0.20 ) ) + sky * open * inside ) * clear; vHaze = haze + clear * ( E * step( 0.0, nl ) * pow( max( dot( n, Hh ), 0.0 ), mix( 18.0, 70.0, wet ) ) * mix( 0.010, 0.10, wet ) + sky * RECIPROCAL_PI * 0.035 * ( 1.0 + 2.0 * wet ) );`}`}
}`;
/** Petals: how many cells along the edge of the patch, one petal in some of them. Leaves its place in the petal and a shade of its own, or nothing is drawn. */
const PETALS = /* glsl */ `
float petalAt( vec2 uv, float n ) {
	vec2 p = uv * n, i = floor( p ), f = p - i - 0.5; if ( n < 1.5 ) i = vec2( 7.0 ); vec3 q = fract( vec3( i.xyx ) * 0.1031 ); q += dot( q, q.yzx + 33.33 ); vec3 h = fract( ( q.xxy + q.yzz ) * q.zyx ); if ( h.x > ( n < 1.5 ? 1.0 : 0.42 ) ) return - 1.0;
	float a = h.y * 6.2831853, c = cos( a ), s = sin( a ); f -= ( h.zy - 0.5 ) * 0.34; f = vec2( c * f.x + s * f.y, c * f.y - s * f.x ) / ( vec2( 0.26, 0.33 ) * ( 0.70 + 0.32 * fract( h.x * 17.0 ) ) ); float r = length( f ) + 0.32 * max( 0.0, f.y - 0.55 ) * ( 1.0 - smoothstep( 0.0, 0.35, abs( f.x ) ) ); return r > 1.0 ? - 1.0 : 0.80 + 0.26 * h.z - 0.18 * r * r;
}`;
/** A leaf from a hand's breadth away: relief and veins from the scan, the light that shines through between the veins, streaks of shade from the blades that stand towards the sun. */
const LEAF_CLOSE = /* glsl */ `
#define EM_CORE
#include <common>
${GUARD} ${LENS_PARS} uniform sampler2D tFine, tFineN; in vec3 vUv, vHaze, vN, vS, vT, vP, vTone, vSun, vSky; in vec4 vHow; in float vAir, vStay;
${NOISE} ${PETALS}
void main() {
	vec3 V = - normalize( vP ), L = uEmSunDir, N = normalize( vN ), S = normalize( vS ), T = normalize( vT ), alb = vTone, tr; float face = vHow.x > 0.0 ? 1.0 : - 1.0; if ( dot( N, V ) < 0.0 ) { N = - N; face = - face; } vec3 n = N; if ( face < 0.0 ) alb = mix( alb, vec3( dot( alb, vec3( 0.3, 0.55, 0.15 ) ) ) * vec3( 1.20, 1.05, 0.84 ), 0.50 ) * 1.12; float old = vHow.y, wet = uEmWeather.x, gloss = 1.0;
	if ( vUv.z < - 0.5 ) { float k = petalAt( vUv.xy, - vUv.z ); if ( k < 0.0 ) discard; alb *= k; tr = vec3( 0.95, 0.80, 0.80 ); }
	else {
		vec4 c = texture( tFine, vUv.xy ); float w = max( fwidth( c.a ), 0.02 ); if ( c.a < 0.5 - 0.25 * smoothstep( 0.3, 1.0, w ) ) discard; vec3 g = texture( tFineN, vUv.xy ).xyz * 2.0 - 1.0, rel = c.rgb / 0.22; float lum = dot( rel, vec3( 0.2126, 0.7152, 0.0722 ) ), vein = clamp( g.z, 0.0, 1.0 ), grain = n31( vec3( vUv.xy * vec2( 4096.0, 3072.0 ) * 0.30, 2.0 ) ) * 0.6 + n31( vec3( vUv.xy * vec2( 4096.0, 3072.0 ) * 0.11, 7.0 ) ) * 0.4;
		n = normalize( N + ( S * g.x + T * g.y ) * face * 0.95 ); if ( dot( n, V ) < 0.02 ) n = normalize( n + V * ( 0.02 - dot( n, V ) ) ); alb *= mix( vec3( lum ), rel, face > 0.0 ? 0.62 : 0.35 ) * ( 0.88 + 0.24 * grain ); if ( face < 0.0 ) alb = mix( alb, alb * 1.25 + 0.012, vein );
		tr = mix( vec3( 1.55, 1.12, 0.46 ), vec3( 0.92, 0.58, 0.26 ), old ) * mix( vec3( 1.0 ), vTone / max( vTone.r, 0.02 ), 0.30 ) * ( 1.10 - 0.72 * vein + 0.30 * clamp( - g.z, 0.0, 1.0 ) ) * ( 0.78 + 0.44 * grain );
	}
	float deep = vHow.w > 0.004 ? clamp( 1.0 - vHow.z / vHow.w, 0.0, 1.0 ) : 0.0, mean = exp( - deep * 1.35 / ( 0.32 + L.y ) ), through = deep > 0.01 ? mix( flecks( vP + cameraPosition, vHow.z, mean ), 1.0, smoothstep( 0.85, 1.0, mean ) ) : 1.0, open = mix( 1.0, 0.36, deep ), nl = dot( n, L ), ng = dot( N, L );
	vec3 E = vSun * through, H = HALFWAY( L, V ), o = alb * RECIPROCAL_PI * ( E * ( max( nl, 0.0 ) + max( - ng * 0.65 - nl * 0.35, 0.0 ) * tr ) + vSky * open * ( 0.80 + 0.20 * n.y ) );
	o += E * step( 0.0, nl ) * pow( max( dot( n, H ), 0.0 ), mix( 20.0, 80.0, wet ) ) * ( 0.04 + 0.96 * pow( GRAZING( dot( V, H ) ), 5.0 ) ) * mix( 0.07, 1.4, wet ) * gloss + vSky * RECIPROCAL_PI * open * ( 0.018 + 0.05 * pow( GRAZING( dot( n, V ) ), 5.0 ) ) * ( 1.0 + 3.0 * wet ) * gloss;
	gl_FragColor = vec4( SANE( o * vAir + vHaze ), vStay );
}`;
const LEAF_FRAG = /* glsl */ `
precision highp sampler2DArray; uniform sampler2DArray tLeaf; in vec3 vUv, vTint, vLight, vHaze; in float vStay, vPer;
/** Petals: vUv.z = - how many cells along the edge of the patch, one petal in some of them. */
void petals() {
	float n = - vUv.z; vec2 p = vUv.xy * n, i = floor( p ), f = p - i - 0.5; if ( n < 1.5 ) i = vec2( 7.0 ); vec3 q = fract( vec3( i.xyx ) * 0.1031 ); q += dot( q, q.yzx + 33.33 ); vec3 h = fract( ( q.xxy + q.yzz ) * q.zyx ); if ( h.x > ( n < 1.5 ? 1.0 : 0.42 ) ) discard;
	float a = h.y * 6.2831853, c = cos( a ), s = sin( a ); f -= ( h.zy - 0.5 ) * 0.34; f = vec2( c * f.x + s * f.y, c * f.y - s * f.x ) / ( vec2( 0.26, 0.33 ) * ( 0.70 + 0.32 * fract( h.x * 17.0 ) ) ); float r = length( f ) + 0.32 * max( 0.0, f.y - 0.55 ) * ( 1.0 - smoothstep( 0.0, 0.35, abs( f.x ) ) ); if ( r > 1.0 ) discard;
	gl_FragColor = vec4( clamp( vTint * ( 0.80 + 0.26 * h.z - 0.18 * r * r ) * vLight + vHaze, vec3( 0.0 ), vec3( 8.0 ) ), vStay );
}
void main() {
	if ( vUv.z < - 0.5 ) { petals(); return; }
	vec4 c = texture( tLeaf, vUv ); vec2 g = fwidth( vUv.xy ) * 512.0; float soft = clamp( max( g.x, g.y ) * 0.5, 0.0, 1.0 ); if ( c.a < mix( 0.5, 0.33, soft ) ) discard;
	float l = dot( c.rgb, vec3( 0.2126, 0.7152, 0.0722 ) ); vec3 tone = vTint * mix( vec3( 1.06, 0.85, 0.80 ), vec3( 0.94, 1.15, 1.20 ), smoothstep( 0.45, 1.55, l * vPer ) ); /* veins, and between them; dark along the edge */
	gl_FragColor = vec4( clamp( tone * mix( l, 0.16, 0.04 ) * mix( 1.0, 0.70 + 0.30 * smoothstep( 0.5, 0.98, c.a ), 1.0 - soft ) * vLight + vHaze, vec3( 0.0 ), vec3( 8.0 ) ), vStay );
}`;
const SHADE_FRAG = /* glsl */ `
precision highp sampler2DArray; uniform sampler2DArray tLeaf; in vec3 vUv, vHaze; in float vStay;
void main() { gl_FragColor = vec4( mix( vec3( 1.0 ), vHaze, smoothstep( 0.05, 0.85, texture( tLeaf, vUv, 1.6 ).a ) ), 1.0 ); }`;

const smooth = (x: number): number => x * x * (3 - 2 * x);

class Pieces {
  readonly mesh: THREE.Mesh; readonly geometry = new THREE.InstancedBufferGeometry(); private data: Int16Array; private attr: THREE.InstancedBufferAttribute; n = 0; readonly tris: number;
  constructor(name: string, cols: number, rows: number, readonly capacity: number, material: THREE.Material, order: number) {
    const v = cols * rows, one: number[] = []; for (let r = 0; r < rows - 1; r++) for (let c = 0; c < cols - 1; c++) { const o = r * cols + c; one.push(o, o + 1, o + cols, o + cols, o + 1, o + cols + 1); } const ix = new Uint16Array(BATCH * one.length); for (let i = 0; i < BATCH; i++) ix.set(one.map((q) => q + i * v), i * one.length); this.tris = one.length / 3; corners(this.geometry, 'aCorner', 4, BATCH * v, (i) => { const c = i % v; return [Math.floor(i / v), ((c % cols) / (cols - 1)) * 2 - 1, Math.floor(c / cols) / (rows - 1), rows > 2 ? 1 : 0]; });
    this.data = new Int16Array(capacity * 4); this.attr = new THREE.InstancedBufferAttribute(this.data, 4); this.attr.gpuType = THREE.IntType; this.attr.setUsage(THREE.DynamicDrawUsage); this.geometry.setIndex(new THREE.BufferAttribute(ix, 1)); this.geometry.setAttribute('aCell', this.attr); this.geometry.instanceCount = 0; this.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
    this.mesh = new THREE.Mesh(this.geometry, material); const m = this.mesh; m.name = name; m.frustumCulled = false; m.receiveShadow = true; m.renderOrder = order; m.matrixAutoUpdate = false; m.raycast = () => {};
  }
  put(x: number, z: number, kind: number, b: number): void { if (this.n >= this.capacity) return; const o = this.n++ * 4, d = this.data; d[o] = x; d[o + 1] = z; d[o + 2] = kind; d[o + 3] = b; }
  flush(): void { this.geometry.instanceCount = this.n; this.mesh.visible = this.n > 0; if (!this.n) return; this.attr.clearUpdateRanges(); this.attr.addUpdateRange(0, this.n * 4); this.attr.needsUpdate = true; }
}

export class Litter {
  private strips: Pieces; private near: Pieces; private flat: Pieces; private shade: Pieces; private all: Pieces[]; private uEye = { value: new THREE.Vector4() }; private uFull = { value: new THREE.Vector4(1, 1, 0, 0) }; private uReach = { value: new THREE.Vector4() }; /** what may lie in the squares near by, see litterTile */ private mask: Squares; private reach: Reach | null = null;
  private held = new Hold(0.2, 0.028); private asked = [false, false]; private amount = -1; private e = new THREE.Vector3(); enabled = true; readonly stats = { pieces: 0, tris: 0 }; /** the leaves right in front of the eye, from when their pictures are there; up to where */ private close: Pieces | null = null; private closeR = 0; private asks = false; private fine: () => Pieces; private pictures: () => Promise<void>;

  /** `trees` = x, z, crown radius of the trees in the core area. */
  constructor(private ctx: GameContext, kit: Kit, private map: GroundWindow, fallen: FallenMap, high: number, private trees: Float32Array, private late: Late) {
    const [a, b, c, d, e] = map.maps, tile = (n: string): number => kit.tileIndex(n), own = { tMapA: a, tMapB: b, tMapC: c, tMapD: d, tMapE: e, tKind: fallen.uKind, tTile: { value: kit.tile }, tLeaf: kit.pictures.tLeaf, uWin: map.uWin, uHere: map.uHere, uEye: this.uEye, uFull: this.uFull, uReach: this.uReach, uTurfHigh: { value: high }, uShape: { value: LEAVES.map(([n, w, h, l]) => new THREE.Vector4(tile(n), w, h, l)) }, ...lawnBlades };
    const mat = (name: string, vertexShader: string, fragmentShader: string, o: THREE.ShaderMaterialParameters = {}) => new THREE.ShaderMaterial({ name, vertexShader: vertexShader.replaceAll('TAU2', '6.2831853'), fragmentShader, uniforms: litUniforms(own), lights: true, side: THREE.DoubleSide, ...o });
    const leaf = mat('litter-leaf', LEAF_VERT(), LEAF_FRAG); this.strips = new Pieces('litter-strip', 2, 3, 9000, mat('litter-strip', STRIP_VERT, STRIP_FRAG), -3.8); this.near = new Pieces('litter-leaf', 3, 4, 900, leaf, -3.9); this.flat = new Pieces('litter-leaf-far', 2, 2, 3000, leaf, -3.7);
    this.shade = new Pieces('litter-shade', 2, 2, 1200, mat('litter-shade', LEAF_VERT(true), SHADE_FRAG, { transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.DstColorFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }), -50); this.all = [this.strips, this.near, this.flat, this.shade];
    const pics = { tFine: { value: null as THREE.Texture | null }, tFineN: { value: null as THREE.Texture | null }, uFine: { value: FINE } };
    this.fine = () => { const m = mat('litter-close', LEAF_VERT(false, true), LEAF_CLOSE); Object.assign(m.uniforms, pics); return new Pieces('litter-close', 9, 13, 220, m, -3.95); };
    this.pictures = async () => { const get = (n: string, srgb: boolean) => ctx.assets.texture(`vegetation/leaves-fine${n}.webp`, { srgb, flipY: false }), [a, b] = await Promise.all([get('', true), get('-n', false)]); a.anisotropy = b.anisotropy = 8; pics.tFine.value = a; pics.tFineN.value = b; };
    this.mask = this.squares(null); this.setQuality(ctx.quality);
  }
  private squares(rings: Float32Array | null): Squares { const g = groundOf(this.ctx.world); return new Squares((i, j) => litterTile(g, this.trees, rings, i, j)); }
  /** The mulch rings round trunks: x, z, radius each. */
  rings(r: Float32Array): void { this.mask = this.squares(r); this.held.drop(); }
  /** Leaves belong to the first picture where there is grass. At `low` they come later, and so does everything that lies closer to the eye than they do. */
  private equip(q: QualitySettings): void {
    const { late, ctx } = this, [leaf, rest] = this.asked, first = [this.near.mesh, this.flat.mesh]; if (q.grass.density > 0) { for (const m of first) if (!m.parent) ctx.scene.add(m); if (!rest) for (const p of [this.strips, this.shade]) late.add(p.mesh); this.asked = [true, true]; } else if (this.reach && !leaf) { for (const m of first) late.add(m); this.asked = [true, rest]; }
  }
  /** The finest leaves come when all else is there; at `high` not before somebody bends down to the ground. */
  private async near1(): Promise<void> { if (this.asks) return; this.asks = true; try { await this.pictures(); } catch { return; } const c = this.fine(); this.late.add(c.mesh, false, () => { this.close = c; this.all.push(c); this.held.drop(); }); }
  setQuality(q: QualitySettings): void { this.closeR = CLOSE[q.tier] ?? 0; if (q.tier === 'ultra' && q.grass.density > 0) void this.near1(); this.reach = q.grass.density > 0 || q.tier === 'low' ? REACH[q.tier] : null; this.equip(q); const r = this.reach; if (r) { this.uFull.value.set(r.straw, r.strip, r.leaves, 0); this.uReach.value.set(r.near, r.leaf, r.fall, 0); lawnBlades.uLawnLoose.value.set(r.leaves * LEAF * 0.8, r.leaf); } this.held.drop(); if (!r) this.hide(); }
  private hide(): void { for (const p of this.all) { p.n = 0; p.flush(); } lawnBlades.uLawnLoose.value.x = 0; this.held.drop(); }

  /** `floor` = height of the ground below the camera. */
  update(camera: THREE.PerspectiveCamera, floor: number): void {
    const R = this.reach, e = this.e.setFromMatrixPosition(camera.matrixWorld), up = e.y - floor; if (!R || !this.enabled || up > R.leaf) { if (this.near.n + this.strips.n + this.flat.n) this.hide(); return; }
    if (this.closeR && !this.asks && up < 1.1) void this.near1(); this.uEye.value.set(e.x, e.y, e.z, (2 * Math.tan((camera.fov * Math.PI) / 360)) / Math.max(1, this.ctx.renderer.domElement.height)); if (lawnBlades.uLawnLoose.value.x === 0) this.setQuality(this.ctx.quality);
    const { held } = this, { room } = held, s = G.uEmSeason.value, amount = Math.min(1, s.z * 1.4 + s.w * 0.7 + s.x * 0.35 + s.y * 0.25); if (Math.abs(amount - this.amount) > 0.01) { this.amount = amount; held.drop(); } if (!held.stale(camera)) return; for (const p of this.all) p.n = 0;
    const w = this.ctx.world, far = R.leaf + room;
    for (let j = Math.floor(e.z - far), j1 = Math.floor(e.z + far); j <= j1; j++) for (let i = Math.floor(e.x - far), i1 = Math.floor(e.x + far); i <= i1; i++) {
      if (i < -620 || i > 819 || j < -960 || j > 479) continue; const c = i + 620, r = j + 960, bits = this.mask.at(c >> 5, r >> 5)[((r & 31) << 5) + (c & 31)]; if (!bits) continue; const dx = Math.max(i - e.x, 0, e.x - i - 1), dz = Math.max(j - e.z, 0, e.z - j - 1), flat = Math.sqrt(dx * dx + dz * dz); if (flat > far) continue;
      const y = flat < 5 ? floor : w.groundHeight(i + 0.5, j + 0.5), h = Math.max(0, e.y - y); if (Math.abs(y - e.y) > 12 || held.side(i + 0.5, y, j + 0.5, (flat < 5 ? 1.2 : 0.95) + room + (flat + 2) * held.turn) < 0) continue; const d = Math.max(0, Math.sqrt(flat * flat + h * h) - room);
      if (d < R.strip) { const thick = Math.min(1, (2.6 / Math.max(d, 0.1)) ** 1.15); if (bits & 1) for (let b = Math.ceil((R.straw * thick) / BATCH); b-- > 0; ) this.strips.put(i, j, enum_.bed, b); if (bits & 6) for (let b = Math.ceil((R.straw * thick * 0.22) / BATCH); b-- > 0; ) this.strips.put(i, j, enum_.strew, b); }
      if (bits & 6 && amount > 0.02) { const m = this.close && d < this.closeR ? this.close : d < R.near ? this.near : this.flat, q = d / R.leaf, n = Math.ceil((R.leaves * amount * (q < 0.23 ? 3 : q < 0.6 ? 1 + 2 * (1 - smooth((q - 0.23) / 0.37)) : 1)) / BATCH); for (let b = 0; b < n; b++) { m.put(i, j, enum_.leaf, b); if (R.straw && d < R.leaf * 0.62) this.shade.put(i, j, enum_.leaf, b); } }
    }
    if (s.z + s.w * 0.4 + s.x * 0.3 > 0.05) for (let j = Math.floor((e.z - R.fall) / 12), j1 = Math.floor((e.z + R.fall) / 12); j <= j1; j++) for (let i = Math.floor((e.x - R.fall) / 12), i1 = Math.floor((e.x + R.fall) / 12); i <= i1; i++) { const x = i * 12 + 6, z = j * 12 + 6; if (Math.hypot(x - e.x, z - e.z) > R.fall + 6 + room) continue; if (held.side(x, w.groundHeight(x, z) + 6, z, 15 + room + R.fall * held.turn) >= 0) this.near.put(i, j, enum_.fall, 0); }
    const t = this.stats; t.pieces = t.tris = 0; for (const p of this.all) { p.flush(); t.pieces += p.n * BATCH; t.tris += p.n * BATCH * p.tris; }
  }
  dispose(): void { this.hide(); for (const p of this.all) { this.ctx.scene.remove(p.mesh); p.geometry.dispose(); (p.mesh.material as THREE.Material).dispose(); } }
}
