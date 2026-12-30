import * as THREE from 'three';
import { EM_LENS_VERTEX, EM_PARS, G } from '../../render/globals.ts';
import { lawnBlades, LAWN_ALBEDO, LAWN_GLSL } from '../lawn.ts';
import { PINK } from './noise.ts';

/**
 * One short program for all of the ground, near and far. For phones and old laptops (tiers mini and low): shader.ts has four long ones, which look closer.
 * A visitor waits until it is made, and Direct3D needs about a millisecond for three instructions, so every step stands here only once:
 * tables at the corners of the triangles say what a material is like; a pixel first finds out which stone, slab or texture lies under it, then one look at the detail array,
 * one joint, one roll of the dice, one crack serve all of them. Straight ramps (RAMP) take one instruction, smoothstep five.
 * Light from the sky and the surroundings, haze, clouds and the places in the shadow maps are worked out at the corners too. Rain and snow are only in a second version (GR_WEATHER).
 * Mean colours and patterns are those of shader.ts, so that nothing jumps when the quality changes; attributes and codes are explained there.
 */
const VARYINGS = /* glsl */ `
varying highp vec4 vGw; varying highp vec4 vPat; varying vec4 vMix; varying vec4 vN; // place, shadow of the clouds; place in the pattern, how much a film of water mirrors; as in the mesh; shape of the land, share of the haze
flat varying vec4 vMat; flat varying vec4 vTone; flat varying vec4 vLook; flat varying vec4 vAmp; flat varying vec4 vPar; // kind of surface, bits, seed, how old; mean colour, layer of the detail array; tiles per metre, share of the texture in the colour, light in its lowest places, strength of its relief in the sun; how much clouds of 15 m, 2 m and 30 cm and the map of tones change it; what one kind of surface needs
varying vec4 vSky; varying vec4 vBou; varying vec4 vMir; // light of the open sky / PI, of what stands around, what a film of water mirrors; the light of the haze in the last places
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
	varying highp vec3 vSh0;
	#if NUM_DIR_LIGHT_SHADOWS > 1
		varying highp vec3 vSh1;
	#endif
	#if NUM_DIR_LIGHT_SHADOWS > 2
		varying highp vec3 vSh2;
	#endif
	#ifdef EM_MOVERS
		varying highp vec3 vMv;
	#endif
#endif
// kinds of surface
#define LAWN 0
#define SOFT 1
#define SLAB 2
#define BRICK 3
#define STREET 4
#define SPORT 5
#define FLAGS 6
#define SETTS 7
#define FAR 8
`;

/** Per code (GROUND in material.ts), then bark, flags: mean colour, layer | tiles per metre, share of the texture in the colour, light in its lowest places, relief in the sun | change by clouds of 15 m, 2 m, 30 cm, by the map of tones | kind. */
const TABLE: [string, string, string, string][] = [
  [`${LAWN_ALBEDO}, 0.0`, '0.7143, 1.0, 0.60, 1.5', '0.0', 'LAWN'], ['vec3( 0.318, 0.284, 0.250 ), 3.0', '0.5, 0.8, 0.82, 0.9', '0.50, 0.42, 0.26, 0.8', 'SLAB'], ['vec3( 0.349, 0.153, 0.113 ), 5.0', '1.25, 1.0, 0.88, 0.0', '0.0, 0.0, 0.14, 1.0', 'BRICK'], ['vec3( 0.349, 0.153, 0.113 ), 5.0', '1.25, 1.0, 0.88, 0.0', '0.0, 0.0, 0.14, 1.0', 'BRICK'],
  ['vec3( 0.158, 0.152, 0.143 ), 4.0', '1.25, 1.90, 0.82, 0.9', '0.18, 0.17, 0.31, 1.0', 'STREET'], ['vec3( 0.158, 0.152, 0.143 ), 4.0', '1.25, 1.90, 0.82, 0.9', '0.18, 0.17, 0.31, 1.0', 'STREET'], ['vec3( 0.150, 0.088, 0.046 ), 1.0', '0.8333, 1.0, 0.44, 1.8', '0.0, 0.6, 0.6, 0.0', 'SOFT'], ['vec3( 0.235, 0.215, 0.190 ), 6.0', '0.7143, 1.0, 0.40, 1.8', '0.0, 0.36, 0.0, 0.0', 'SOFT'],
  ['vec3( 0.30, 0.295, 0.285 ), 8.0', '0.5263, 1.0, 0.48, 1.6', '0.0, 0.3, 0.0, 1.0', 'SETTS'], ['vec3( 0.200, 0.218, 0.236 ), 4.0', '1.2, 0.48, 0.86, 0.4', '0.16, 0.14, 0.0, 1.0', 'SPORT'], ['vec3( 0.186, 0.212, 0.226 ), 4.0', '1.2, 0.62, 0.86, 0.3', '0.16, 0.14, 0.0, 1.0', 'SPORT'], ['vec3( 0.335, 0.186, 0.108 ), 2.0', '0.4167, 1.0, 0.66, 1.0', '0.0, 0.36, 0.0, 0.0', 'SOFT'],
  ['vec3( 0.50, 0.43, 0.31 ), 2.0', '0.4167, 1.0, 0.70, 1.0', '0.0, 0.36, 0.0, 0.0', 'SOFT'], ['vec3( 0.045, 0.040, 0.028 ), 2.0', '0.4167, 1.0, 0.70, - 1.0', '0.0, 0.36, 0.0, 0.0', 'SOFT'], ['vec3( 0.318, 0.284, 0.250 ), 3.0', '0.5, 0.5, 0.82, 0.9', '0.50, 0.42, 0.26, 0.8', 'SLAB'], ['vec3( 0.40, 0.345, 0.29 ), 5.0', '1.25, 0.8, 0.88, 0.0', '0.0, 0.0, 0.14, 1.0', 'BRICK'],
  ['vec3( 1.0 ), 0.0', '0.7143, 0.0, 1.0, 0.0', '0.0', 'FAR'], ['vec3( 0.056, 0.038, 0.027 ), 7.0', '0.62, 1.0, 0.38, 1.8', '0.0, 0.6, 0.6, 0.0', 'SOFT'], ['vec3( 0.2 ), 3.0', '0.38, 0.75, 0.82, 0.9', '0.24, 0.32, 0.0, 0.6', 'FLAGS'],
];
const table = (type: string, name: string, k: 0 | 1 | 2 | 3): string => `const ${type} ${name}[ ${TABLE.length} ] = ${type}[ ${TABLE.length} ]( ${TABLE.map((t) => (type === 'int' ? t[k] : `vec4( ${t[k]} )`)).join(', ')} );`;

const VERTEX = /* glsl */ `
${EM_PARS}
${EM_LENS_VERTEX}
attribute vec4 aMat; attribute vec4 aMix;
${VARYINGS}
${table('vec4', 'TONE', 0)}
${table('vec4', 'LOOK', 1)}
${table('vec4', 'AMP', 2)}
${table('int', 'KIND', 3)}
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
	/** Place in a shadow map, lifted off the ground by as much as its slope demands. */
	vec3 gCast( int k, vec3 p, vec3 n ) {
		highp mat4 S = uEmCascade[ k ]; mat3 M = mat3( S ); vec3 g = M * n, a = vec3( M[ 0 ].x, M[ 1 ].x, M[ 2 ].x ), b = vec3( M[ 0 ].z, M[ 1 ].z, M[ 2 ].z ); float bb = dot( b, b ); vec2 slope = g.xy * ( bb / ( dot( a, a ) * max( - g.z, 0.16 * sqrt( bb ) ) ) );
		vec3 c = ( S * vec4( p, 1.0 ) ).xyz; c.z += uEmCascadeFit[ k ].x * 0.4 - ( abs( slope.x ) + abs( slope.y ) ) / uEmCascadeFit[ k ].z * 0.9; return c;
	}
#endif
/** Radiance of the sky in one direction, from the nine numbers that also give its light; near the horizon the colour of the haze helps out. */
vec3 gSky( vec3 d ) {
	vec3 r = uEmSH[ 0 ] * 0.282095 + 0.488603 * ( uEmSH[ 1 ] * d.y + uEmSH[ 2 ] * d.z + uEmSH[ 3 ] * d.x ) + 1.092548 * ( uEmSH[ 4 ] * d.x * d.y + uEmSH[ 5 ] * d.y * d.z + uEmSH[ 7 ] * d.x * d.z ) + uEmSH[ 6 ] * ( 0.946175 * d.z * d.z - 0.315392 ) + uEmSH[ 8 ] * 0.546274 * ( d.x * d.x - d.y * d.y );
	return mix( uEmFogColor, max( r, vec3( 0.0 ) ), smoothstep( 0.0, 0.45, d.y ) );
}
void main() {
	vec4 M = floor( aMat * 255.0 + 0.5 ); int code = int( M.x ), mark = code / 32, flags = int( M.w ); code = min( code - 32 * mark, 16 ); bool face = ( flags & 4 ) != 0, framed = ( flags & 12 ) != 0; int row = code == 6 && M.z > 127.5 ? 17 : code == 8 && M.z > 0.5 && M.z < 4.5 ? 18 : code, kind = KIND[ row ];
	vec3 p = position, n = normalize( normal ), sun = uEmSunDir, V = p - cameraPosition; vec4 mv = viewMatrix * vec4( p, 1.0 );
	gl_Position = projectionMatrix * vec4( mv.xyz * ( mark == 0 ? 1.0 : mark == 7 ? ( M.y > 199.0 ? 0.9984 : 0.9990 ) : mark == 4 ? 0.9990 : flags < 16 || ( flags >> 4 & 7 ) > 4 ? 0.9976 : 0.9980 ), 1.0 ); // markings lie in the plane of the ground: at their true place, but a little nearer in depth
	// ---- what lies here
	vTone = TONE[ row ]; vLook = LOOK[ row ]; vAmp = AMP[ row ]; vMix = aMix; vPar = vec4( 0.0 ); vec2 at = framed || mark > 0 && mark != 4 /* the bricks between the bars of a crossing lie in the net of the world */ ? uv : p.xz; if ( framed && kind != STREET ) vLook.w = 0.0; float seed = M.z;
	if ( kind == LAWN ) { float sport = seed / 255.0, turn = sport > 0.5 ? M.y * 0.01232 : 0.62, f = sport > 0.5 ? 0.62 : 2.1; vPar = vec4( sin( turn ) * f, cos( turn ) * f, sport > 0.5 ? 0.3 : 2.5, mix( 0.03, 0.16, sport ) / f ); } // waves across the bands of the mower, how much they waver, how clearly they show
	else if ( kind == SOFT ) vPar.xyz = row == 17 ? vec3( 0.8 ) : row == 6 ? vec3( 0.43, 0.31, 0.09 ) : vec3( 0.0 ); // here and there its colour is another
	else if ( kind == SLAB ) { // slabs per metre along and across, shift across, how often one is cracked
		bool walk = ( flags & 1 ) != 0; float mid = mod( seed, 2.0 ), span = code == 14 || seed < 8.0 ? 3.0480 : seed < 8.5 ? 0.2032 : ( seed - mid ) * 0.04, old = walk ? float( ( flags >> 4 ) & 3 ) * 0.333 : 0.333; bool net = ! walk && code == 1;
		vPar = vec4( 1.0 / span, net ? 1.0 / span : 0.001, net || mid > 0.5 && code == 1 ? 0.0 : 0.5, code == 14 || face || span < 1.0 ? - 1.0 : 0.30 + 0.5 * old ); vTone.rgb = mix( vTone.rgb, vec3( 0.282, 0.246, 0.214 ), old ); if ( face ) { vTone.rgb *= 0.82; vAmp.y += 0.24; vLook.y = 0.3; }
	} else if ( kind == BRICK ) { // rows in the table of stones: pattern, colours; how much lime sits on it; after how many cells the pattern repeats
		bool run = code == 2, clay = code != 15; int lay = clay && mark == 0 ? ( flags >> 4 ) & 3 : 0; vPar = vec4( run ? 0.0 : 0.25, clay ? 0.75586 : 0.75977, clay ? 0.36 : 0.12, 64.0 ); if ( mark == 4 ) vTone.rgb *= mix( vec3( 1.20, 0.68, 0.53 ), vec3( 0.58, 0.80, 0.74 ), min( M.y / 100.0, 1.0 ) ); if ( ! run && lay == 0 ) at = vec2( at.x + at.y, at.y - at.x ) * 0.70711; at /= 0.1016;
		if ( lay > 0 ) { vPar = vec4( 0.765625 + 0.015625 * float( lay ), lay > 1 ? 0.81445 : 0.77930, 0.36, 4.0 ); vTone.rgb = vec3( ${PINK.join(', ')} ); } // basket weave; bricks on end along a line
	}
	else if ( kind == FLAGS ) { vPar = vec4( 0.5, 0.75977 + seed / 256.0, 0.0, 64.0 ); vTone.rgb = seed < 1.5 ? vec3( 0.229, 0.219, 0.202 ) : seed < 2.5 ? vec3( 0.124, 0.131, 0.135 ) : seed < 3.5 ? vec3( 0.161, 0.170, 0.174 ) : vec3( 0.225, 0.185, 0.150 ); at /= 0.3048; }
	else if ( kind == STREET ) { if ( ( flags & 8 ) == 0 || mark > 0 ) vPar = vec4( 0.294, code == 5 ? 1.0 : 0.0, 0.0, 3.4 ); else { float n = floor( uv.y / 64.0 + 0.5 ), wide = max( seed * 0.02, 2.0 ); at.y -= 64.0 * n; vPar = vec4( 1.0 / wide, n * 0.5, max( M.y, 1.0 ) / 255.0, wide ); } } // lanes per metre, half their number, how much traffic keeps to them, their width
	else if ( kind == SPORT ) vPar.x = code == 9 ? 1.0 : 0.0;
	vMat = vec4( float( kind ), float( ( flags & 7 ) + ( code == 4 || code == 5 || code == 14 ? 8 : 0 ) ), kind == SLAB ? seed : 0.0, mark == 0 || mark == 4 ? 0.0 : float( mark * 16 + ( flags >> 4 ) ) + min( aMat.y, 0.99 ) );
	// ---- light and air
	float d = length( V ); V /= max( d, 1e-4 ); vec4 vis = emVisCoeffs( p + n * 0.6 ); vGw = vec4( p, emCloudShadow( p ) ); vSky.rgb = emSkyIrradiance( n ) * ( 0.31831 / max( 0.5 + 0.5 * n.y, 0.08 ) ); vBou.rgb = emBounceRadiance( p, vis );
	vec3 R = reflect( V, n ); vMir.rgb = mix( vBou.rgb, gSky( vec3( R.x, abs( R.y ), R.z ) ), smoothstep( 0.05, 0.75, emVis( vis, R ) + 0.25 * vis.x ) ); vPat = vec4( at, 0.02 + 0.98 * pow( 1.0 - clamp( - dot( V, n ), 0.0, 1.0 ), 5.0 ), 0.0 );
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
		vSh0 = gCast( 0, p, n );
		#if NUM_DIR_LIGHT_SHADOWS > 1
			vSh1 = gCast( 1, p, n );
		#endif
		#if NUM_DIR_LIGHT_SHADOWS > 2
			vSh2 = gCast( 2, p + n * 0.4, n );
		#endif
		#ifdef EM_MOVERS
			vMv = ( uEmMoversXf * vec4( p + n * 0.03, 1.0 ) ).xyz; vMv.z -= 0.00013;
		#endif
	#endif
	float s = V.y * uEmFog.y, a = uEmFog.x * exp( clamp( - ( cameraPosition.y - uEmFog.z ) * uEmFog.y, - 8.0, 4.0 ) ), od = a * ( abs( s * d ) > 1e-3 ? ( 1.0 - exp( clamp( - s * d, - 40.0, 12.0 ) ) ) / s : d ), g = max( dot( V, sun ), 0.0 ), share = 1.0 - exp( - od ); g *= g; g *= g; // emAtmosphere() of the core
	vec3 haze = ( uEmFogColor + uEmFogSun * uEmFog.w * ( g * 0.35 + g * g * g * 0.65 ) ) * share; vN = vec4( n, share ); vSky.a = haze.r; vBou.a = haze.g; vMir.a = haze.b;
}`;

const FRAGMENT = /* glsl */ `
${EM_PARS}
${LAWN_GLSL}
${VARYINGS}
uniform mediump sampler2DArray uGrColor; uniform sampler2D uGrMacro, uGrNoise, uGrFar, uGrOuter, uGrCrack, uGrPave; uniform vec4 uGrLod; uniform vec3 uGrSun; // texels per tile of the array and per metre of the maps of tones, of the core and of the land around, as powers of 2; way to the sun on the map, metres per metre of height
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
	uniform highp sampler2DShadow directionalShadowMap[ NUM_DIR_LIGHT_SHADOWS ];
	#ifdef EM_MOVERS
		uniform highp sampler2DShadow uEmMovers;
	#endif
#endif
/** From 0 at a to 1 at b in a straight line, as steep as smoothstep on the way; a and b are plain numbers. */
#define RAMP( a, b, x ) clamp( ( x ) * ( 1.3158 / ( ( b ) - ( a ) ) ) - ( ( a ) * 1.3158 / ( ( b ) - ( a ) ) + 0.1579 ), 0.0, 1.0 )
float gLod, gSharp;
vec4 grNoise( vec2 p, float metres ) { return textureLod( uGrNoise, p / metres, gLod + log2( 512.0 / metres ) ); }
/** Colour (relative, mean 1) and height of a layer. */
vec4 gTex( float layer, vec2 p, float s, float bias ) { vec4 c = textureLod( uGrColor, vec3( p * s, layer ), gSharp + uGrLod.x + log2( s ) + bias ); return vec4( c.rgb * 4.5454, c.a ); }
/** Four even numbers 0 … 1 for a cell. */
vec4 gDice( vec2 p ) { vec4 q = fract( vec4( p.xyxy ) * vec4( 0.1031, 0.1030, 0.0973, 0.1099 ) ); q += dot( q, q.wzxy + 33.33 ); return fract( ( q.xxyz + q.yzzw ) * q.zywx ); }
const float HALF_WIDTH[ 8 ] = float[ 8 ]( 9.0, 0.025, 0.05, 0.075, 0.10, 0.15, 0.225, 0.30 );
const vec3 PAINT[ 8 ] = vec3[ 8 ]( vec3( 0.0 ), vec3( 0.58, 0.565, 0.525 ), vec3( 0.52, 0.300, 0.048 ), vec3( 0.52, 0.300, 0.048 ), vec3( 0.0 ), vec3( 0.075, 0.200, 0.120 ), vec3( 0.045, 0.130, 0.290 ), vec3( 0.180, 0.070, 0.048 ) );

void main() {
	vec3 ex = dFdx( vGw.xyz ), ey = dFdy( vGw.xyz ), up = cross( ex, ey ); vec2 w = vGw.xz, map = ( w + vec2( 620.0, 960.0 ) ) / 1440.0, p = vPat.xy, dx = ex.xz, dy = ey.xz; int kind = int( vMat.x ), bits = int( vMat.y ); bool wall = ( bits & 4 ) == 0 && kind != FAR && vMat.w <= 0.0 && up.y * up.y < 0.25 * dot( up, up );
	if ( wall ) { // hems and cut banks are seen from the side, as bare earth, stone or brick: from above their texture would be drawn out to stripes
		vec2 t = normalize( vec2( up.z, - up.x ) ); w = vec2( dot( w, t ), - vGw.y ); dx = vec2( dot( dx, t ), - ex.y ); dy = vec2( dot( dy, t ), - ey.y ); p = w / ( kind == BRICK ? 0.1016 : kind == FLAGS ? 0.3048 : 1.0 ); bits = 4; kind = max( kind, SOFT );
	}
	vec2 fw = fwidth( p ) + 1e-5; float ax = dot( dx, dx ), ay = dot( dy, dy ), foot = sqrt( max( ax, ay ) ) + 1e-6, px = sqrt( foot * sqrt( min( ax, ay ) ) + 1e-10 ); // metres per pixel the long way, and between the long and the short way
	gLod = log2( foot ); gSharp = log2( px ); bool lawn = kind == LAWN, border = ( bits & 2 ) != 0, face = ( bits & 4 ) != 0;
	vec3 V = vGw.xyz - cameraPosition, N = normalize( wall ? up * ( dot( up, V ) > 0.0 ? - 1.0 : 1.0 ) : vN.xyz ); float dist = length( V ), edge = vMix.x * 2.55, litter = vMix.y, wear = vMix.z; V /= dist; bool rim = border && edge < 0.25 && dist < 45.0;
	vec2 q = face ? p + 17.0 : w; vec4 slow = grNoise( q, 61.0 ), fine = grNoise( q, 7.3 ), more = vec4( 0.5 ), g = vec4( 0.0 ), x; vec3 c = wall && kind == SOFT ? vec3( 0.098, 0.059, 0.034 ) : vTone.rgb, tone = vec3( 1.0 ); float h = 0.5, hole = 0.0, dark = 1.0, shade = 1.0, forest = 0.0, track = 0.5, pond = 0.0, worn = 0.8;
	if ( lawn || kind == STREET || kind == FAR ) more = grNoise( mat2( 0.79, 0.61, - 0.61, 0.79 ) * w, 26.7 );
	if ( lawn || rim ) g = gTex( 0.0, w, 0.7143, 0.0 );
	if ( lawn || kind == FAR ) { // lawnTone() of lawn.ts in short: patches of 0.2 to 15 m, clover, dry spots and the season
		vec2 o = w * vec2( 0.008333, 0.010526 ) + vec2( 0.20833, 0.15789 ); float cool = RAMP( 1.1, 0.85, dot( o, o ) ), wild = 1.0 - 0.7 * cool, sleep = ( uEmSeason.w * 0.60 + uEmSeason.z * 0.10 ) * ( 1.0 - 0.75 * cool );
		vec3 k = RAMP( vec3( 0.656, 0.327, - 0.210 ), vec3( 0.856, 0.447, 0.030 ), slow.g * vec3( 0.62, - 0.45, 0.0 ) + slow.r * vec3( 0.0, 0.0, - 0.55 ) + more.g * vec3( 0.38, 0.0, 0.0 ) + more.r * vec3( 0.0, 0.55, - 0.45 ) + fine.g * vec3( 0.272, 0.34, 0.34 ) );
		tone = ( vec3( 0.86, 0.92, 0.88 ) + vec3( 0.27, 0.15, 0.17 ) * RAMP( 0.20, 0.70, slow.r * 0.55 + more.r * 0.45 ) ) * ( 1.0 + k.x * ( 0.4 + 0.6 * wild ) * vec3( 0.13, 0.08, - 0.05 ) - k.y * vec3( 0.16, 0.05, 0.16 ) + k.z * wild * vec3( 0.30, 0.08, 0.30 ) );
		tone = mix( tone, vec3( 2.05, 1.42, 1.70 ), clamp( ( slow.r * 0.43 + more.r * 0.27 + fine.g * 0.35 - 0.66 + sleep ) / ( 0.25 + 0.34 * sleep ), 0.0, 1.0 ) * min( sleep * 1.7, 1.0 ) );
		tone = mix( tone, vec3( 3.4, 1.85, 3.2 ), ( uEmSeason.z * 0.07 + uEmSeason.w * 0.13 ) * ( 0.6 + 0.8 * fine.g ) ) * ( 1.0 + uEmSeason.x * vec3( - 0.04, 0.10, - 0.08 ) );
	}
	if ( kind == FAR ) { // the distance: photo colours without their shadows
		vec2 o = abs( map - 0.5 ); if ( max( o.x, o.y ) < 0.5 ) c = textureLod( uGrFar, map, gLod + uGrLod.z ).rgb; else c = textureLod( uGrOuter, ( w + vec2( 1700.0, 2300.0 ) ) / 3800.0, gLod + uGrLod.w ).rgb;
		float green = clamp( 6.0 - 5.76 * c.r / max( c.g, 1e-3 ), 0.0, 1.0 ), near = RAMP( 1.2, 0.15, foot ); vec3 photo = c; c *= mix( vec3( 1.0 ), tone, green * 0.9 ) * ( 0.90 + 0.2 * fine.g );
		if ( near > 0.0 ) { // beside the border of the detailed ground: the grain of a lawn or of asphalt by the colour of the photograph, with an edge between the two
			vec4 b = gTex( 0.0, w, 0.7143, 0.0 ); float turf = RAMP( 0.43, 0.57, green + ( fine.r - 0.5 ) * 0.45 + ( fine.g - 0.5 ) * 0.25 );
			c = mix( c, mix( mix( photo, vec3( dot( photo, vec3( 0.333 ) ) ), 0.6 ) * gTex( 4.0, w, 1.2, 0.0 ).rgb, mix( c, ${LAWN_ALBEDO} * tone, 0.6 ) * b.rgb * ( 0.55 + 0.9 * b.a ), turf ), near );
		}
	} else {
		vec4 m = textureLod( uGrMacro, map, gLod + uGrLod.y ) * 2.0, dice = vec4( 0.5 ); vec3 turf = ${LAWN_ALBEDO} * m.rgb, fill = vec3( 0.0 ), f = c * ( 1.0 + vAmp.w * ( m.a - 1.0 ) ) * ( 1.0 + dot( vAmp.xyz, vec3( slow.g, fine.rg ) - 0.5 ) );
		float layer = wall && kind == SOFT ? 2.0 : vTone.a, scale = vLook.x, k = 1.0, joint = 0.0, crack = 0.0, bare = 0.0; vec2 at = w + sin( vec2( 3.0, 7.0 ) * floor( dot( vec3( slow.rg, fine.g ), vec3( 2.7, 6.3, 0.6 ) ) ) ) * 3.1; // shifted copies hide the repeat of a layer
		if ( lawn ) {
			vec4 t = gTex( 0.0, mat2( 0.89, 0.46, - 0.46, 0.89 ) * w, 0.121, - 0.7 ); float low = 1.0 - abs( V.y ), far = RAMP( 8.0, 22.0, dist ) * RAMP( 125.0, 85.0, dist ), shady = RAMP( 0.10, 0.36, litter ), b = sin( dot( w, vPar.xy ) - ( slow.r - 0.5 ) * vPar.z ); h = mix( g.a, t.a, 0.35 + 0.4 * far );
			// tufts; bands of the mower; at a flat view only the lit tips are seen, and against the sun they let light through
			c = turf * tone * g.rgb * mix( 1.0, dot( t.rgb, vec3( 0.333 ) ), 0.45 + 0.4 * RAMP( 3.0, 14.0, dist ) ) * ( 0.775 + 0.45 * fine.g + b / sqrt( 0.10 + b * b ) * dot( V.xz, vec2( vPar.y, - vPar.x ) ) * vPar.w * RAMP( 3.0, 12.0, dist ) * RAMP( 0.6, 1.4, edge ) );
			c *= ( 1.0 + far * ( 0.56 * RAMP( 0.25, 0.65, t.a ) - 0.28 ) ) * ( 1.0 + 0.38 * low * low ) * ( 1.0 + vec3( 0.65, 0.40, 0.95 ) * ( RAMP( 6.0, 20.0, dist ) * RAMP( 0.72, 0.90, low ) ) ) * ( 1.0 + max( dot( V.xz, uEmSunDir.xz ), 0.0 ) * low * vec3( 0.26, 0.20, - 0.10 ) + wear * vec3( 0.20, 0.02, 0.05 ) );
			// moss and earth that show through, more of them under trees; the shadow in the crack beside a walk
			c = mix( c, vec3( 0.050, 0.074, 0.020 ) * ( 0.7 + 0.6 * fine.g ), shady * RAMP( 0.58, 0.70, slow.g * 0.45 + fine.r * 0.55 ) * 0.6 );
			c = mix( c, vec3( 0.110, 0.084, 0.046 ), ( RAMP( 0.56, 0.28, h + fine.r * 0.4 ) * 0.42 + shady * RAMP( 0.62, 0.36, fine.g * 0.55 + slow.g * 0.45 ) * 0.4 ) * ( 1.0 - low * 0.8 ) ) * ( 0.62 + 0.38 * RAMP( 0.038, 0.083, edge + fine.g * 0.09 ) );
			#ifdef GR_BLADES
				c *= lawnUnder( dist );
			#endif
			dark = 0.60 + 0.58 * h; forest = RAMP( 0.595, 0.835, litter + slow.g * 0.35 ); bare = RAMP( 1.10, 1.60, wear * 1.15 + 0.16 * RAMP( 0.25, 0.0, edge ) + slow.g * 0.5 + fine.g * 0.6 ); // lawnBare()
			bool leaf = forest > bare * 0.4; layer = leaf ? 10.0 : 2.0; scale = 0.4167; k = 0.0; // what lies on the ground of a wood, or bare soil
			f = leaf ? vec3( 0.130, 0.094, 0.060 ) * ( vec3( 0.80, 0.76, 0.74 ) + 0.38 * slow.g ) * ( 0.65 + 0.7 * fine.g ) : mix( vec3( 0.150, 0.098, 0.060 ), vec3( 0.235, 0.105, 0.052 ), clamp( slow.r * 2.0 - 0.75, 0.0, 0.8 ) ) * ( 0.85 + 0.3 * fine.r );
		} else if ( kind == SOFT ) f *= 1.0 + RAMP( 0.40, 0.75, slow.r ) * vPar.rgb;
		else if ( kind == STREET ) { // wheels polish two tracks a lane, oil drips between them, sand and leaves drift to the kerb, cars at rest lose a drop now and then
			float lv = 3.0, drip = 0.0; bool lane = vPar.z > 0.0 && ! wall; worn = lane ? 1.25 - vPar.z : 0.80; track = 0.0;
			if ( lane ) { float keep = vPar.z * clamp( ( vPar.y * vPar.w - abs( p.y ) ) * 2.0 + 0.8, 0.0, 1.0 ); lv = abs( ( fract( p.y * vPar.x + vPar.y ) - 0.5 ) * vPar.w + slow.r * 0.5 - 0.25 ); track = clamp( 1.1 - 2.2 * abs( lv - 0.80 ), 0.0, 1.0 ) * keep; drip = clamp( 1.1 - 1.8 * lv, 0.0, 1.0 ) * keep * ( 0.4 + 1.2 * slow.g ); p.y += 7.0; }
			else { p = w; if ( vPar.y > 0.0 && dist < 50.0 ) { vec2 b = floor( w / 2.7 ); vec4 r = gDice( b + 7.0 ); drip = step( 0.52, r.z ) * RAMP( 0.44, 0.06, length( w - ( b + 0.3 + 0.4 * r.xy ) * 2.7 ) + ( fine.g - 0.5 ) * 0.5 ) * ( 0.7 + 0.9 * r.y ); } }
			f *= ( 0.915 + 0.17 * more.r ) * ( 1.0 + ( gTex( 4.0, mat2( 0.8, 0.6, - 0.6, 0.8 ) * w, 0.34, 0.0 ).g - 1.0 ) * 1.4 * RAMP( 2.5, 8.0, dist ) ) * ( 1.0 + 0.16 * track - 0.22 * drip ) * ( vMat.w >= 112.0 ? fract( vMat.w ) > 0.78 ? 0.18 : 0.60 + 0.535 * fract( vMat.w ) : 1.0 ); f = mix( f, f * 0.60 + vec3( 0.040, 0.033, 0.024 ), clamp( 1.45 - edge * 2.9 - 0.9 * fine.r, 0.0, 1.0 ) * ( 0.45 + 0.55 * RAMP( 0.35, 0.7, fine.g ) ) );
		} else if ( kind == SPORT ) { // eight lanes round two half circles and straight on through both chutes; six tennis courts in three pairs, blue up to the outer lines
			vec2 a = sqrt( dx * dx + dy * dy ) * 1.2 + 0.003, r = vec2( w.x + 199.5, - w.y - 183.0 ); float white;
			if ( vPar.x > 0.5 ) { float l = length( vec2( max( abs( r.x ) - 45.5, 0.0 ), r.y ) ); vec2 i = vec2( l - 34.5, abs( r.x + 1.5 ) < 76.5 ? r.y - 34.5 : - 9.0 ) / 1.067, o = clamp( ( 0.025 - abs( i - clamp( floor( i + 0.5 ), 0.0, 8.0 ) ) * 1.067 ) / px + 0.55, 0.0, 1.0 ); white = max( o.x, o.y ) * min( 1.0, 0.05 / px ) * 0.85; }
			else {
				r = abs( vec2( w.x + ( w.x < - 190.6 ? 208.04 : w.x < - 156.6 ? 173.03 : 140.155 ), - w.y - 347.35 ) ); r.x = abs( r.x - 7.31 ); bool inside = r.x < 5.485 && r.y < 11.885;
				vec3 v = clamp( ( 0.025 - abs( r.x - vec3( 5.46, 4.09, 0.0 ) ) ) / a.x * 1.3 + 0.5, 0.0, 1.0 ) * min( 1.0, 0.064 / a.x ); vec2 i = clamp( ( vec2( 0.04, 0.025 ) - abs( r.y - vec2( 11.845, 6.375 ) ) ) / a.y * 1.3 + 0.5, 0.0, 1.0 ) * min( vec2( 1.0 ), vec2( 0.102, 0.064 ) / a.y );
				white = inside ? max( max( max( v.x, v.y ), r.y < 6.4 || r.y > 11.74 ? v.z : 0.0 ), max( i.x, r.x < 4.115 ? i.y : 0.0 ) ) : 0.0; if ( inside ) f *= vec3( 0.344, 0.646, 1.106 ); else if ( abs( w.x + 190.88 ) < 0.82 ) f *= vec3( 1.77, 1.49, 1.24 );
				float n = 0.55 * slow.r + 0.45 * fine.r; f *= 1.0 - 0.13 * RAMP( 0.53, 0.60, n ) * RAMP( 0.72, 0.58, n ) + 0.08 * RAMP( 0.62, 0.80, fine.g );
			}
			f = mix( f, vec3( 0.56, 0.57, 0.58 ), white );
		} else if ( kind != SETTS ) { // stones: which one, how far to its joints
			vec2 id, gap, wide = vec2( 0.0026 ); float mean = RAMP( 0.45, 1.7, max( fw.x, fw.y ) * ( kind == SLAB ? max( vPar.x, 1.0 ) : 1.0 ) ), tint = 0.75195, side = 1.0 - clamp( edge / ( 0.04 + 0.25 * fine.r ), 0.0, 1.0 ); bool tar = false;
			if ( kind == SLAB ) { vec2 u = p * vPar.xy + vec2( 0.0, vPar.z ); id = floor( u ); u -= id; gap = ( 0.5 - abs( u - 0.5 ) ) / vPar.xy; tar = vPar.x < 2.0 && fract( ( id.x + floor( u.x + 0.5 ) ) * 0.25 ) < 0.1; if ( tar ) wide.x = 0.0060; at = p.yx; } // every fourth joint is wider and filled with tar board
			else { float unit = kind == BRICK ? 0.1016 : 0.3048, rows = vPar.w < 9.0 ? 4.0 : 64.0; vec2 i = floor( p ); vec4 b = floor( textureLod( uGrPave, vec2( i.x / 64.0, fract( i.y / rows ) * rows / 256.0 + vPar.x ) + vec2( 0.0078, 0.00195 ), 0.0 ) * 255.0 + 0.5 ); id = i - b.xy; at = p - id - b.zw * 0.5; gap = ( b.zw * 0.5 - abs( at ) ) * unit; at *= unit; fw *= unit; tint = vPar.y; wide = vec2( unit * 0.0148 + 0.0005 + ( fine.g - 0.5 ) * 0.003 ); }
			dice = gDice( id + vMat.z ); at += dice.xy * 7.0; vec2 l = clamp( ( wide - gap ) / fw + 0.55, 0.0, 1.0 ) * min( vec2( 1.0 ), 2.0 * wide / fw ); joint = mix( max( l.x, l.y ), 0.045, mean ) * 0.88; float d = min( gap.x, gap.y );
			f *= mix( textureLod( uGrPave, vec2( dice.z, tint ), 0.0 ).rgb * 2.0, vec3( 1.0 ), mean ) * ( 1.0 - side * vec3( 0.22, 0.25, 0.29 ) );
			if ( kind == BRICK ) { // lime and grime; joints full of pale sand here, washed out there
				float s = slow.g * 0.45 + fine.r * 0.55; f += ( vec3( 0.125, 0.112, 0.100 ) - 0.38 * f ) * ( RAMP( 0.60, 0.76, s ) * ( 0.25 + 0.75 * dice.w ) * vPar.z ); f *= 1.0 - 0.16 * RAMP( 0.0, 0.25, fine.r * 0.5 - slow.g * 0.5 ) - 0.2 * clamp( 1.0 - d / 0.008, 0.0, 1.0 );
				fill = mix( vec3( 0.302, 0.240, 0.173 ), vec3( 0.079, 0.059, 0.043 ), RAMP( 0.36, 0.60, s ) ); shade += dot( dice.zw - 0.5, uGrSun.xy ) * 0.05;
			} else { // spilt drinks, dirt along the joints
				f *= 1.0 - RAMP( 0.64, 0.66, fine.r * 0.7 + slow.g * 0.3 + fine.g * 0.05 ) * vec3( 0.14, 0.16, 0.20 ) - ( 0.09 + 0.3 * fine.g ) * clamp( 1.0 - d / ( 0.03 + 0.05 * fine.r ), 0.0, 1.0 ); fill = tar ? vec3( 0.030, 0.028, 0.026 ) : mix( vec3( 0.046, 0.040, 0.030 ), vec3( 0.170, 0.135, 0.095 ), RAMP( 0.56, 0.70, fine.r ) );
			}
			float moss = RAMP( 0.635, 1.175, litter + fine.r * 0.75 ); fill = mix( fill, vec3( 0.060, 0.070, 0.029 ), moss * 0.75 ); f = mix( f, vec3( 0.070, 0.080, 0.032 ), moss * 0.7 * RAMP( 0.14, 0.0, edge ) * RAMP( 0.35, 0.7, fine.g ) );
		}
		if ( kind == STREET && vMat.w <= 0.0 || kind == SLAB && dice.w < vPar.w ) { // cracks, bands of tar over some of them, patches with a sealed rim
			float tile = kind == STREET ? 24.0 : 10.0; vec4 t = textureLod( uGrCrack, p / tile + dice.xy, gSharp + log2( 512.0 / tile ) ); vec2 d = abs( t.rb - 0.5 ) * tile / 75.0; bool tar = t.g > 0.7; float wide = tar ? 0.034 : kind == STREET ? t.g * ( 0.004 + 0.013 * fine.g ) : max( t.g - 0.28, 0.0 ) * ( 0.002 + 0.01 * fine.g ), line = clamp( ( wide - d.x ) / px + 0.55, 0.0, 1.0 ) * min( 1.0, 2.0 * wide / px );
			if ( kind == STREET ) { // the roads that are kept up have few
				float on = clamp( ( slow.r - 0.42 ) * 9.0 + worn * 3.0 - 1.5, 0.0, 1.0 ); line *= clamp( ( 0.5 * ( more.r + slow.r ) - 1.0 + worn ) * 7.0 + 0.5, 0.0, 1.0 ); f *= 1.0 - ( 1.0 - t.a ) * on * clamp( ( t.b - 0.5 ) * 0.32 / px + 0.5, 0.0, 1.0 );
				joint = max( tar ? line * 0.86 : 0.0, clamp( ( 0.026 - d.y ) / px + 0.55, 0.0, 1.0 ) * min( 1.0, 0.052 / px ) * on ); fill = vec3( 0.026, 0.026, 0.027 ) * ( 0.7 + 0.9 * slow.g );
			}
			if ( ! tar ) crack = line;
		}
		if ( ! lawn || forest > 0.01 || bare > 0.02 ) {
			x = gTex( layer, at, scale, 0.0 ); if ( kind == SPORT ) x.rgb = vec3( dot( x.rgb, vec3( 0.333 ) ) ); if ( lawn ) k = layer > 5.0 ? RAMP( 0.2, 0.8, forest + ( x.a - h ) * 0.6 * ( 1.0 - abs( forest * 2.0 - 1.0 ) ) ) : RAMP( 0.0, 0.28, bare * 1.28 - h );
			hole = max( joint, crack ); f = mix( f * ( 1.0 + vLook.y * ( x.rgb - 1.0 ) ), fill, joint ) * ( 1.0 - 0.78 * crack ); c = mix( c, f, k ); h = mix( h, x.a - hole, k ); dark = mix( dark, ( vLook.z + ( 1.14 - vLook.z ) * x.a ) * ( 1.0 - 0.5 * hole ), k );
		}
		if ( vLook.w < 0.0 ) { pond = RAMP( 0.05, 0.40, edge + fine.g * 0.3 - 0.15 ) * RAMP( 0.985, 0.998, N.y ); c = mix( c, vec3( 0.026, 0.034, 0.015 ) * ( 0.8 + 0.4 * slow.r ), pond ); dark = mix( dark, 1.0, pond ); } // ponds, and the creek where it does not fall
		else if ( vLook.w > 0.0 && dist < 18.0 ) { if ( k < 0.5 ) { layer = 0.0; scale = 0.7143; at = w; } shade = clamp( 1.0 + ( h + hole - gTex( layer, at + uGrSun.xy * max( kind == STREET ? 0.005 : 0.011, px * 0.7 ), scale, 0.0 ).a ) * vLook.w * uGrSun.z * RAMP( 18.0, 9.0, dist ), 0.25, 1.6 ); } // stalks, needles and stones have a lit and a dark side
		if ( vMat.w > 0.0 && vMat.w < 112.0 ) { // paint
			int a = int( vMat.w ), n = a >> 4; float age = fract( vMat.w ), wide = HALF_WIDTH[ a & 7 ], s = min( fw.y * 0.6, ( a & 8 ) != 0 ? 0.20 : 0.03 ) + 0.0012, o = abs( vPat.y ); if ( n == 3 ) { o = abs( o - 0.10 ); wide = 0.05; }
			c = mix( c, PAINT[ n ] * ( 0.86 + 0.28 * fine.g ) * ( 0.80 + 0.22 * h ), clamp( ( wide - o ) / s * 0.66 + 0.5, 0.0, 1.0 ) * min( 1.0, 1.2 * wide / s ) * ( n > 5 ? 1.0 : lawn ? 0.88 * RAMP( 0.35, 0.67, h + fine.g * 0.5 ) : RAMP( - 0.34, - 0.04, 0.42 * fine.r + 0.22 * slow.g + 0.36 * h - age - 0.30 * hole ) ) );
		}
		if ( rim ) { // the lawn hangs over the rim of walks and grows into beds
			float over = clamp( ( ( kind == SOFT ? 0.02 + 0.17 * RAMP( 0.30, 0.72, fine.r * 0.65 + fine.g * 0.35 ) : 0.012 + ( fine.g * 0.12 + fine.r * 0.075 - 0.0975 ) * ( 1.0 + RAMP( 0.38, 0.62, slow.g * 0.7 + slow.r * 0.3 ) ) ) + g.a * 0.05 - 0.0225 - edge ) / ( 0.014 + px ), 0.0, 1.0 );
			c = mix( c * ( 1.0 - 0.30 * RAMP( 0.075, 0.025, edge + fine.g * 0.05 ) ), mix( vec3( 0.120, 0.086, 0.052 ), turf * ( 0.72 + 0.56 * slow.r ) * g.rgb, RAMP( 0.42, 0.60, g.a + fine.r * 0.6 ) ), over ); h = mix( h, g.a, over ); dark = mix( dark, 0.55 + 0.6 * g.a, over ); shade = mix( shade, 1.0, over );
		}
		// ---- fallen leaves (lawnDrop, lawnGather of lawn.ts): whole ones with a rim of shade, their mean colour where they are too small to be seen
		vec4 drop = textureLod( uLawnDrop, ( w + ( fine.rg - 0.5 ) * 6.0 - uLawnDropBox.xy ) * uLawnDropBox.z, 0.0 ); float drift = RAMP( 0.15, 0.52, slow.g * 0.48 + fine.r * 0.34 - slow.r * 0.18 ); vec3 heap = kind < SLAB ? vec3( 1.0, 0.9, - 4.545 ) : ( bits & 8 ) != 0 ? vec3( 0.04, 3.2, - 4.167 ) : border ? vec3( 0.04, 3.0, - 6.667 ) : vec3( 0.08, 1.4, - 6.667 );
		float fall = face ? 0.0 : min( ( 1.0 - exp( - ( drop.a * ( 0.96 + 2.04 * forest ) + forest * litter * 0.22 * ( 1.0 - uEmSeason.z ) ) * ( 0.12 + 2.7 * drift * drift ) ) ) * ( heap.x + heap.y * exp( edge * heap.z ) ), 0.88 );
		if ( fall > 0.004 ) {
			vec4 l = gTex( 9.0, mat2( 0.82, 0.57, - 0.57, 0.82 ) * w, 0.4167, - 1.0 ); float share = 0.68 * pow( fall, 1.25 ), even = pow( px / 0.053, 1.3 ), sharp = 1.0 / ( 1.0 + even ), top = 0.31 + sharp * ( 0.66 - 1.95 * share + share * share ), a = mix( clamp( ( l.a - top ) / ( 0.03 + 0.15 * sharp * min( even, 1.0 ) ) + 0.5, 0.0, 1.0 ), share, 0.85 * RAMP( 0.027, 0.10, px ) );
			vec3 own = mix( drop.rgb * drop.rgb, vec3( 0.160, 0.105, 0.062 ), clamp( 1.05 - uEmSeason.z * ( 1.70 - 1.6 * fine.g ), 0.0, 1.0 ) * RAMP( 0.18, 0.10, drop.b * drop.b ) * 0.85 );
			c = mix( c * ( 1.0 - 0.40 * RAMP( 0.0, 0.25, l.a - top + 0.25 ) * sharp ), mix( vec3( dot( l.rgb, vec3( 0.3, 0.5, 0.2 ) ) ), l.rgb, 0.45 + 0.35 * uEmSeason.z ) * own * ( 1.25 - 0.47 * clamp( slow.r * 2.2 + fine.r * 0.8 - 1.0, 0.0, 1.0 ) ), a ); dark = mix( dark, 0.95, a ); shade = mix( shade, 1.0, a ); h = mix( h, 0.85, a );
		}
	}
	// ---- how much sky this place sees (emVisCoeffs, a little above the ground)
	vec2 b = ( vGw.xz - uEmBounceBox.xy ) * uEmBounceBox.zw, e = min( b, 1.0 - b ); float inside = clamp( min( e.x, e.y ) * 50.0, 0.0, 1.0 ), mirror = 0.0; vec4 t = textureLod( uEmVisTex, vec3( b, min( 0.1375 * uEmVisGround.z, 1.0 ) * 0.91667 + 0.04167 ), 0.0 ), vis = mix( vec4( 0.5, 0.0, 0.5, 0.0 ), vec4( t.a, t.rgb - 0.50196 ), inside * uEmVisGround.w );
	#ifdef GR_WEATHER
	{	// rain: wet ground, a film in the low spots of the paving, puddles in the hollows; then it dries from the high spots on
		float open = emOpen( vis ), soft = kind < SLAB || kind == FAR ? 1.0 : 0.0, trod = ( bits & 1 ) != 0 && ! ( kind == BRICK && vPar.w < 9.0 ) ? RAMP( 1.25, 0.35, abs( vPat.y + ( slow.r - 0.5 ) * 1.4 ) + ( fine.r - 0.5 ) * 0.8 ) : kind == STREET ? 0.95 + 0.40 * track - 0.6 * RAMP( 0.9, 0.2, edge ) : kind < SLAB ? wear * 0.6 : ( bits & 8 ) != 0 ? 0.05 : RAMP( 0.30, 0.62, slow.r * 0.7 + fine.r * 0.3 ) * 0.9; h = clamp( h, 0.0, 1.0 );
		if ( uEmWeather.x > 0.003 ) {
			float hollow = kind == FAR ? 0.0 : vMix.w * 0.06375, hold = 0.36 + 0.45 * RAMP( 0.55, 0.0, edge ) + 0.6 * hole + ( 0.5 - h ) * 0.5 + hollow * 25.0 + ( slow.g - 0.5 ) * 1.4 + ( fine.r - 0.5 ) * 0.9 + 0.25 * soft, wet = clamp( ( uEmWeather.x * 1.15 - ( 1.0 - clamp( hold, 0.0, 1.0 ) ) * 0.95 * ( 1.0 - min( uEmWeather.w * 4.0, 1.0 ) ) ) / ( 0.12 + min( foot * 2.0, 0.3 ) ), 0.0, 1.0 ) * 0.95 * mix( 0.35, 1.0, open );
			float pool = uEmWeather.y > 0.01 ? RAMP( 0.0, 0.0045, hollow - mix( 0.040, 0.0015, uEmWeather.y ) + ( fine.g - 0.5 ) * 0.006 + ( 0.5 - h ) * 0.003 ) * RAMP( 0.90, 0.985, N.y ) * ( 1.0 - forest ) * ( 1.0 - 0.25 * soft ) : 0.0, film = max( pool, ( 1.0 - soft ) * uEmWeather.x * RAMP( 0.50, 0.70, fine.g * 0.45 + slow.g * 0.35 + hole * 0.4 + ( 0.5 - h ) * 0.30 + 0.10 * uEmWeather.w ) * RAMP( 0.96, 0.995, N.y ) * 0.85 );
			c *= ( 1.0 - 0.48 * wet * ( 1.0 - film ) ) * ( 1.0 - 0.58 * film ); shade = mix( shade, 1.0, film ); dark = mix( dark, 1.0, film ); mirror = vPat.z * ( film + ( 1.0 - film ) * wet * ( 0.42 - 0.30 * soft ) );
		}
		if ( uEmWeather.z > 0.004 && ! face ) { // snow: thinner where feet and wheels have been, in the low places first, on asphalt and concrete in the high ones
			float a = uEmWeather.z * 1.18 * RAMP( 0.35, 0.90, N.y ) * open, d = a * ( 1.9 - 1.3 * min( trod, 1.2 ) ) - 0.28 - ( fine.r * 0.42 + fine.g * 0.36 + slow.g * 0.22 - 0.5 ) * 1.6 - ( kind == SLAB || kind == STREET ? 1.0 - h : h ) * 0.40, n = min( foot * 2.0, 0.25 ), k = clamp( ( d + 0.05 ) / ( 0.10 + n ), 0.0, 1.0 ), thick = RAMP( 0.0, 0.45, d );
			c = mix( c * ( 1.0 - 0.36 * ( 1.0 - k ) * RAMP( 0.1, 0.5, a ) ), mix( vec3( 0.84, 0.87, 0.92 ), vec3( 0.56, 0.58, 0.62 ), clamp( trod * 1.1 - thick * 0.3, 0.0, 1.0 ) * 0.75 ) * ( 0.94 + 0.12 * fine.g ), k ); dark = mix( dark, 0.8 + 0.2 * thick, k ); shade = mix( shade, 1.0 + dot( fine.ba * 2.0 - 1.0, uGrSun.xy ) * 0.5, k ); mirror *= 1.0 - k;
		}
	}
	#endif
	// ---- sunlight: from the shadow maps round the visitor, beyond them from the map of the whole campus; shadows of moving things
	float lit = 0.0, rest = 1.0;
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
		#define G_MAP( k, s, at ) if ( rest > 0.0 ) { vec2 d = abs( s.xy - at ), o = abs( s.xy - 0.5 ); float e = s.z < 1.0 && max( o.x, o.y ) < 0.488 ? clamp( ( max( d.x, d.y ) - uEmSunMapOn.z ) / ( uEmSunMapOn.w - uEmSunMapOn.z ), 0.0, 1.0 ) : 1.0; if ( e < 1.0 ) { lit += rest * ( 1.0 - e ) * textureLod( directionalShadowMap[ k ], s, 0.0 ); rest *= e; } }
		G_MAP( 0, vSh0, uEmNear.xy )
		#if NUM_DIR_LIGHT_SHADOWS > 1
			G_MAP( 1, vSh1, uEmNear.zw )
		#endif
		#if NUM_DIR_LIGHT_SHADOWS > 2
			G_MAP( 2, vSh2, vec2( 0.5 ) )
		#endif
	#endif
	if ( rest > 0.0 ) lit += rest * mix( 1.0, textureLod( uEmSunMap, b, 0.0 ).r, uEmSunMapOn.x * inside );
	#if defined( EM_MOVERS ) && defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
		{ vec2 d = abs( vMv.xy - 0.5 ); float r = max( d.x, d.y ); if ( r < 0.49 && vMv.z < 1.0 ) lit *= mix( textureLod( uEmMovers, vMv, 0.0 ), 1.0, RAMP( 0.40, 0.49, r ) ); }
	#endif
	float v = emVis( vis, N ); vec3 light = ( vSky.rgb * min( v, 0.575 + 0.575 * N.y ) + vBou.rgb * ( 1.0 - v ) ) * dark + uEmSunColor * ( max( dot( N, uEmSunDir ), 0.0 ) * lit * vGw.w * clamp( shade, 0.2, 1.7 ) * 0.31831 );
	if ( uEmNight > 0.01 ) { vec4 g = emLampMap( vGw.xz ); light += emLampHue( g.w ) * ( max( dot( g.xyz, N ), 0.0 ) * 0.31831 * dark ); }
	mirror = max( mirror, max( vPat.z * pond, min( vPat.z, 0.25 ) * 0.14 * dark ) ); // even dry grass and stone throw back a little of the sky at a flat angle
	gl_FragColor = vec4( ( c * light * ( 1.0 - mirror ) + vMir.rgb * mirror ) * ( 1.0 - vN.w ) + vec3( vSky.a, vBou.a, vMir.a ), 1.0 );
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`;

/** `uniforms`: the textures of GroundMaterial. A mesh without aMat and aMix is the distance (code 16). `weather`: with rain, drying and snow. */
export function simpleGround(uniforms: Record<string, THREE.IUniform>, weather = false): THREE.ShaderMaterial {
  const m = new THREE.ShaderMaterial({ name: 'ground-simple', lights: true, vertexShader: VERTEX, fragmentShader: FRAGMENT, defines: weather ? { GR_WEATHER: 1 } : {}, uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.lights), ...G, ...lawnBlades, ...uniforms } });
  Object.assign(m.defaultAttributeValues, { aMat: [16 / 255, 0, 0, 0], aMix: [1, 0, 0, 0] });
  m.onBeforeCompile = (s) => { if (G.uEmMovers.value) { s.vertexShader = `#define EM_MOVERS\n${s.vertexShader}`; s.fragmentShader = `#define EM_MOVERS\n${s.fragmentShader}`; } }; // small devices: moving things have a shadow map of their own
  return m;
}
