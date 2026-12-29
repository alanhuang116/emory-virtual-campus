import * as THREE from 'three';
import { EM_LENS, EM_PARS, EM_SHARED, G } from '../../../render/globals.ts';
import { DEPTH_GLSL, GRADE_GLSL, LOOK_GLSL, type Over } from '../../../render/post.ts';
import { colorTarget, compileAhead, passMaterial, type Passes } from '../../../sky/pass.ts';
import { filmColours } from './optics.ts';

/**
 * How bubbles look. They are drawn over the finished picture, at the full size of the screen and with the depth of the same frame: nothing of them goes through the temporal filter, which would smear what is clear and moves.
 *
 * Every bubble is a pair of mirrors that lets nearly everything through. The front one is bulged towards the eye, the back one away from it, so that each shows the whole surroundings, the second one upside down. What they show is
 * the campus itself: a small picture all round (`tRound`) into which each frame puts what the lens sees at the moment, over the sky as it is and the ground as the light map knows it. How much a mirror sends back, and in which
 * colour, depends on the thickness of its film (optics.ts); a film drains, swirls, turns pale at the top and black before it breaks.
 */

/** Numbers of one bubble, in groups of four: middle and radius (m); axis along which it is drawn out and how much; mean thickness of the film (share of THICKEST), how much thinner it is at the top, how strongly it swirls, a number of
 *  its own; direction and cosine of the hole in it (above 1: none); how pointed it is towards its axis, radians it has turned, share of it that is frozen, what it is: 0 a bubble, 1 a drop. */
export const STRIDE = 20;

const ROUND_GLSL = /* glsl */ `
vec3 facing( vec2 u ) { float a = ( u.x - 0.5 ) * 6.2831853, e = ( u.y - 0.5 ) * 3.14159265, c = cos( e ); return vec3( sin( a ) * c, sin( e ), - cos( a ) * c ); }
vec2 place( vec3 d ) { return vec2( atan( d.x, - d.z ) * 0.15915494 + 0.5, asin( clamp( d.y, - 1.0, 1.0 ) ) * 0.31830989 + 0.5 ); }`;

const VERT = /* glsl */ `precision highp float; precision highp int; precision highp sampler2D; precision highp sampler3D;
${EM_SHARED}${EM_LENS}${EM_PARS}${LOOK_GLSL}
in vec2 position; in vec4 aBall, aForm, aFilm, aHole, aMore; uniform highp mat4 uSee; uniform highp vec4 uB[ 5 ];
#define uEye uB[ 0 ].xyz
#define uPix uB[ 0 ].w // size of a pixel at one metre
out vec3 vRay; flat out vec4 vBall, vForm, vFilm, vHole, vMore, vSun, vGain; flat out vec3 vHaze, vClear, vLamp;
void main() {
	vec3 C = aBall.xyz; float r = aBall.w, R = r * ( 1.02 + abs( aForm.w ) + abs( aMore.x ) ); vec3 to = uEye - C; float far = length( to );
	if ( aMore.w > 0.5 ) R = max( R, 0.75 * uPix * far ); else if ( aHole.w < 0.0 ) { C += aHole.xyz * ( aHole.w * r ); R *= sqrt( max( 1.0 - aHole.w * aHole.w, 0.0 ) ); } // less than half a ball: as large as what is left of it
	vec3 e = uEye - C; float d = length( e ); vec3 z = e / d, x = normalize( cross( vec3( 0.0, 1.0, 1e-4 ), z ) ), y = cross( z, x ); float s = R * d / sqrt( max( d * d - R * R, d * d * 0.04 ) ) + 1.5 * uPix * d;
	vec3 at = C + ( x * position.x + y * position.y ) * s; vRay = at - uEye; gl_Position = uSee * vec4( at, 1.0 );
	vBall = vec4( to, r ); vForm = aForm; vFilm = aFilm; vHole = aHole; vMore = aMore; float exposure, saturation; vec3 gain = look( exposure, saturation ); vGain = vec4( gain, saturation );
	vec3 c = aBall.xyz; vec4 open = emVisCoeffs( c ); vSun = vec4( uEmSunColor * ( emCloudShadow( c ) * emSunFar( c, vec3( 0.0, 1.0, 0.0 ) ) ), exposure ); vHaze = emAtmosphere( vec3( 0.0 ), c ); vClear = emAtmosphere( vec3( 1.0 ), c ) - vHaze; vHaze *= exposure; vLamp = emLampIrradiance( c );
}`;

const FRAG = /* glsl */ `precision highp float; precision highp int; precision highp sampler2D;
#define N_V 4
${DEPTH_GLSL} ${EM_SHARED} uniform sampler2D tColor, tRound, tFilm; uniform highp vec4 uF[ 8 ]; uniform highp vec4 uB[ 5 ];
#define uPix uB[ 0 ].w
#define uOut uB[ 1 ].xy // 1 / size of the screen
#define uUsed uB[ 1 ].zw // share of the picture that is used
#define uAhead uB[ 2 ].xyz // where the lens looks
#define uLean uB[ 2 ].w // the picture is kept pressed into 0 … 1
#define uNow uB[ 3 ].x // seconds
#define uFine uB[ 3 ].y // logarithm of the texels to a radian
#define uSpot uB[ 3 ].z // smallest radius of the image of the sun, in pixels
#define uCurl uB[ 3 ].w // how fine the swirls are
#define uMan uB[ 4 ] // his feet, seen from the eye, and how much of him the mirrors show
#define uContrast uF[ 3 ].w
in vec3 vRay; flat in vec4 vBall, vForm, vFilm, vHole, vMore, vSun, vGain; flat in vec3 vHaze, vClear, vLamp; out vec4 outColor;
#define vSaturation vGain.w
${GRADE_GLSL}${ROUND_GLSL}
vec3 shown( vec3 c, float shade ) { c = grade( c * vGain.rgb ) * shade; return mix( c * 12.92, 1.055 * pow( max( c, vec3( 0.0 ) ), vec3( 1.0 / 2.4 ) ) - 0.055, step( vec3( 0.0031308 ), c ) ); }
/** Radius in a direction, as a share of the mean one: drawn out along the axis (or pressed flat), and pointed towards one end of it. */
float shape( vec3 n ) { float m = dot( n, vForm.xyz ); return 1.0 + vForm.w * ( 1.5 * m * m - 0.5 ) + vMore.x * ( 2.5 * m * m - 1.5 ) * m; }
vec3 upright( vec3 n ) { float m = dot( n, vForm.xyz ); return normalize( n - ( vForm.xyz - m * n ) * ( ( vForm.w * 3.0 * m + vMore.x * ( 7.5 * m * m - 1.5 ) ) / shape( n ) ) ); }
/** Thickness of the film at a place of the ball, as a share of what the table holds. Gravity lays it in bands; what the breath has stirred goes on turning in it for a while. */
float thick( vec3 n ) {
	float a = vMore.y + uNow * 0.05 * n.y, c = cos( a ), s = sin( a ); vec3 p = vec3( n.x * c - n.z * s, n.y * 2.1, n.x * s + n.z * c ) * uCurl + vFilm.w; float t = uNow * 0.16 + vFilm.w;
	p += 0.90 * sin( p.yzx * 1.3 + vec3( t, 1.7 - t * 0.8, 4.1 + t * 0.6 ) );
#ifndef PLAIN
	p += 0.55 * sin( p.yzx * 2.1 + vec3( 2.3 - t, 0.9 + t, 3.3 - t * 0.7 ) ); p += 0.32 * sin( p.yzx * 3.7 + vec3( 5.2 + t, 2.9 - t, 1.1 + t * 1.3 ) );
#endif
	float w = 0.55 * sin( p.x + p.y ) + 0.3 * sin( p.z * 1.7 ) + 0.15 * sin( p.y * 3.1 + p.x ); return vFilm.x * exp( - vFilm.y * ( n.y * 0.5 + 0.1 ) ) * ( 1.0 + vFilm.z * w );
}
/** How much of the film is there: 0 in the hole. */
float whole( vec3 n, float px ) { if ( vHole.w > 1.0 ) return 1.0; float s = max( px * sqrt( max( 1.0 - vHole.w * vHole.w, 0.0 ) ), 1e-4 ); return 1.0 - smoothstep( vHole.w - s, vHole.w + s, dot( n, vHole.xyz ) ); }
/** The image of the sun or of a lamp in a mirror: where the mirrored ray meets it, spread over the pixels it falls on so that as much light arrives as really would, however small the bubble. N looks out of the ball, c is v · N; X and Y: one pixel across and up; wide: how large the light is, radians. */
float glint( vec3 v, vec3 N, float c, vec3 R, vec3 L, vec3 X, vec3 Y, float wide ) {
	if ( dot( R, L ) < 0.3 ) return 0.0; vec3 a = X - v * ( dot( X, N ) / c ), b = Y - v * ( dot( Y, N ) / c ), e = L - R; a = 2.0 * ( dot( v, a ) * N + c * a ); b = 2.0 * ( dot( v, b ) * N + c * b ); // so far the mirrored ray turns from one pixel to the next
	float aa = dot( a, a ), bb = dot( b, b ), ab = dot( a, b ), det = max( aa * bb - ab * ab, 1e-16 ), ea = - dot( e, a ), eb = - dot( e, b ); vec2 d = vec2( bb * ea - ab * eb, aa * eb - ab * ea ) / det;
	float turn = sqrt( det ), s = max( uSpot, wide / sqrt( turn ) ), q = dot( d, d ) / ( 2.0 * s * s ); return ( exp( - q ) + 0.0016 * exp( - q / 20.0 ) ) / ( 6.2832 * s * s * turn );
}
/** How much of what comes from direction d whoever blows hides with his own body: he sees himself in it, dark before the bright sky. */
float hidden( vec3 d, float turn, vec3 him ) {
	if ( uMan.w <= 0.0 ) return 0.0; float t = dot( him.xz, d.xz ) / max( dot( d.xz, d.xz ), 1e-4 ); if ( t <= 0.0 ) return 0.0;
	vec2 e = d.xz * t - him.xz; float up = d.y * t - him.y, wide = up > 1.42 ? 0.09 * sqrt( max( 0.0, 1.0 - pow( ( up - 1.6 ) / 0.15, 2.0 ) ) ) : 0.2 - 0.05 * smoothstep( 1.1, 0.2, up ), s = 0.02 + 0.5 * turn * t; return uMan.w * smoothstep( wide + s, wide - s, length( e ) ) * smoothstep( -0.02, 0.1, up ) * smoothstep( 1.77, 1.73, up );
}
/** What stands in direction d. */
vec3 mirrored( vec3 d, float turn, float hid ) { return textureLod( tRound, place( d ), max( 0.0, uFine + log2( turn ) ) ).rgb * ( 1.0 - 0.86 * hid ); }
/** By night, the lamps next to the visitor: every one stands in both mirrors as a globe that is too bright to look at, in fog and rain with the light round it, as post.ts draws that. P: from the lens to this place on the film. */
vec3 lamps( vec3 P, vec3 v, vec3 N, float c, vec3 R, vec3 X, vec3 Y ) {
	vec3 sum = vec3( 0.0 ); int many = int( uEmLampSet.x ); if ( many < 1 ) return sum; P += uB[ 0 ].xyz; float air = 0.0796 * max( 0.0022 * uEmWeather.w - uEmHaze.x, 0.0 );
	for ( int i = 0; i < many; i ++ ) {
		vec4 at = uEmLampAt[ i ], lit = uEmLampLit[ i ]; vec3 d = at.xyz - P; float q = dot( d, d ), r = inversesqrt( max( q, 0.04 ) ), w = min( q * at.w, 1.0 ); w = 1.0 - w * w; // the same light as in emLamps
		float e = lit.x * w * w / ( q + 0.6 + 0.6 / ( q + 1.0 ) ) * mix( fract( lit.y ), 1.0, clamp( d.y * r * 3.0 + 0.7, 0.0, 1.0 ) ), a = dot( d, R ), h = sqrt( max( q - a * a, 0.04 ) );
		sum += ( lit.y < 1.0 ? vec3( 1.0 ) : vec3( 0.93, 1.12, 1.55 ) ) * ( e * glint( v, N, c, R, d * r, X, Y, 0.11 * r ) + lit.x * air * ( 1.5 + atan( a / h ) ) / h );
	}
	return sum * uEmLampNow;
}
/** A place on the edge of the film, one pixel wide: there the liquid collects. */
float seam( vec3 n, float px ) { if ( vHole.w > 1.0 ) return 0.0; return exp( - pow( ( dot( n, vHole.xyz ) - vHole.w ) / max( px * sqrt( max( 1.0 - vHole.w * vHole.w, 0.0 ) ), 1e-4 ), 2.0 ) ); }
/** Ice that grows up from the bottom in ferns: how much of it is here. Stems where two crystals meet, and barbs that run off to both sides of them; between those it stays clear. */
float frost( vec3 n ) { if ( vMore.z <= 0.0 ) return 0.0; vec3 p = n * 5.0 + vFilm.w; p += 0.8 * sin( p.zxy * 1.7 ); float f = abs( sin( p.x * 1.9 + sin( p.y * 2.3 ) ) * sin( p.z * 2.1 + sin( p.x * 1.6 ) ) ), barb = abs( sin( dot( p, vec3( 7.0, 5.0, - 6.0 ) ) + 17.0 * f ) ); barb *= barb; return smoothstep( - 0.12, 0.10, mix( - 1.25, 1.25, vMore.z ) - n.y + 0.5 * ( f - 0.4 ) ) * ( 0.10 + 0.55 * pow( 1.0 - f, 9.0 ) + 0.34 * barb * barb * ( 1.0 - 0.55 * f ) ); }
void main() {
	vec2 uv = gl_FragCoord.xy * uOut; vec3 v = normalize( vRay ), o = vBall.xyz; float r = vBall.w, tc = - dot( o, v ), deep = dot( v, uAhead ), px = uPix * tc * deep;
	vec3 q = o + v * tc, him = uMan.xyz + o; float l = length( q ); vec3 nq = q / max( l, 1e-6 ); bool drop = vMore.w > 0.5; float thin = 1.0; if ( drop && r < 0.75 * px ) { thin = r / ( 0.75 * px ); thin *= thin; r = 0.75 * px; } float rq = r * shape( nq ), cover = clamp( 0.5 + ( rq - l ) / px, 0.0, 1.0 ), h = sqrt( max( rq * rq - l * l, 0.0 ) );
	vec3 P1 = q - v * h, P2 = q + v * h, n1 = normalize( P1 ), n2 = normalize( P2 ), N1 = upright( n1 ), N2 = upright( n2 );
	for ( int i = 0; i < 2; i ++ ) { P1 += v * ( ( length( P1 ) - r * shape( n1 ) ) / max( - dot( N1, v ), 0.3 ) ); n1 = normalize( P1 ); N1 = upright( n1 ); P2 -= v * ( ( length( P2 ) - r * shape( n2 ) ) / max( dot( N2, v ), 0.3 ) ); n2 = normalize( P2 ); N2 = upright( n2 ); }
	float least = 0.6 * sqrt( min( 2.0 * px / r, 1.0 ) ), c1 = max( - dot( N1, v ), least ), c2 = max( dot( N2, v ), least ); vec3 R1 = reflect( v, N1 ), R2 = reflect( v, N2 ), X = normalize( cross( v, vec3( 0.0, 1.0, 1e-4 ) ) ) * ( px / r ), Y = cross( X, v ); float g1 = glint( v, N1, - c1, R1, uEmSunDir, X, Y, 0.0047 ), g2 = glint( v, N2, c2, R2, uEmSunDir, X, Y, 0.0047 );
	// What stands before it hides it, each of its two walls by itself; between the four nearest depths, because they belong to a coarser picture that trembles.
	vec2 at = ( uv * 2.0 - uProj.zw ) * 0.5 * uSize.xy - 0.5; ivec2 i0 = ivec2( floor( at ) ); vec2 f = at - vec2( i0 ); vec4 z = vec4( dist( i0 ), dist( i0 + ivec2( 1, 0 ) ), dist( i0 + ivec2( 0, 1 ) ), dist( i0 + ivec2( 1, 1 ) ) ), w4 = vec4( ( 1.0 - f.x ) * ( 1.0 - f.y ), f.x * ( 1.0 - f.y ), ( 1.0 - f.x ) * f.y, f.x * f.y );
	float d1 = ( tc + dot( P1 - q, v ) ) * deep, d2 = ( tc + dot( P2 - q, v ) ) * deep, a1 = dot( w4, clamp( ( z - d1 ) * 400.0 + 0.5, 0.0, 1.0 ) ), a2 = dot( w4, clamp( ( z - d2 ) * 400.0 + 0.5, 0.0, 1.0 ) ); if ( cover <= 0.0 || a1 <= 0.0 ) discard;
	float e = px / r; a1 *= cover; a2 *= cover; vec3 F1, F2, T1, T, E1, E2;
	if ( drop ) { // a tiny lens: what is behind it stands on its head in it
		float x = min( l / r, 0.98 ), d = 2.0 * ( asin( x ) - asin( x / 1.33 ) ); vec3 R = v * cos( d ) - nq * sin( d ), s = uEmSunDir - R; a1 *= thin; F1 = vec3( a1 ); F2 = vec3( 0.0 ); T1 = T = 1.0 - F1; E2 = F2; E1 = mirrored( R, 0.3, hidden( R, 0.3, him ) ) * 0.94 + vSun.rgb * ( 0.03 * min( g1, 60.0 ) + 5.0 * exp( - 22.0 * dot( s, s ) ) ) + vLamp * 0.8;
	} else {
		float s1 = seam( n1, e / c1 ), s2 = seam( n2, e / c2 ); a1 *= whole( n1, e / c1 ); a2 *= whole( n2, e / c2 ); F1 = mix( textureLod( tFilm, vec2( thick( n1 ), c1 ), 0.0 ).rgb, vec3( 0.5 ), 0.7 * s1 ) * a1; F2 = mix( textureLod( tFilm, vec2( thick( n2 ), c2 ), 0.0 ).rgb, vec3( 0.5 ), 0.7 * s2 ) * a2; T1 = 1.0 - F1; T = T1 * ( 1.0 - F2 );
		float t1 = 2.0 * e / sqrt( c1 ), t2 = 2.0 * e / sqrt( c2 ), m1 = hidden( R1, t1, him ), m2 = hidden( R2, t2, him ); E1 = mirrored( R1, t1, m1 ) + ( vSun.rgb * g1 + lamps( P1 - o, v, N1, - c1, R1, X, Y ) ) * ( 1.0 - m1 ); E2 = mirrored( R2, t2, m2 ) + ( vSun.rgb * g2 + lamps( P2 - o, v, N2, c2, R2, X, Y ) ) * ( 1.0 - m2 );
		if ( vMore.z > 0.0 ) { float f1 = frost( n1 ) * a1 * 0.8, f2 = frost( n2 ) * a2 * 0.8; vec3 w1 = mirrored( N1, 1.4, hidden( N1, 1.4, him ) ) * 0.75 + vSun.rgb * ( 0.10 + 0.2 * abs( dot( N1, uEmSunDir ) ) ) + vLamp * 0.2, w2 = mirrored( N2, 1.4, hidden( N2, 1.4, him ) ) * 0.75 + vSun.rgb * ( 0.10 + 0.2 * abs( dot( N2, uEmSunDir ) ) ) + vLamp * 0.2; E1 = ( F1 * E1 * ( 1.0 - f1 ) + w1 * f1 ) / max( F1 + f1, vec3( 1e-3 ) ); E2 = ( F2 * E2 * ( 1.0 - f2 ) + w2 * f2 ) / max( F2 + f2, vec3( 1e-3 ) ); F1 = min( F1 + f1, vec3( 1.0 ) ); F2 = min( F2 + f2, vec3( 1.0 ) ); T1 = 1.0 - F1; T = T1 * ( 1.0 - F2 ); }
	}
	vec3 back = textureLod( tColor, uv * uUsed, 0.0 ).rgb; if ( uLean > 0.5 ) { back *= back; back /= max( 1.0 - max( back.r, max( back.g, back.b ) ), 2e-3 ); } else back *= vSun.w;
	vec3 come = back * T + vHaze * ( 1.0 - T ) + vClear * vSun.w * ( F1 * E1 + T1 * T1 * F2 * E2 );
	// The picture lies there already, sharpened and with its glow, and perhaps with other bubbles in it: it is dimmed (a) and what is new is added.
	vec2 m = uv - 0.5; float shade = ( 1.0 - uF[ 4 ].w * smoothstep( 0.12, 0.75, dot( m, m ) * 1.6 ) ) * uF[ 1 ].w; vec3 was = shown( back, shade ), is = shown( come, shade ), k = is / max( was, vec3( 1e-3 ) ); float a = clamp( min( k.r, min( k.g, k.b ) ), 0.0, 1.0 );
	outColor = vec4( is - was * a + ( fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) ) - 0.5 ) / 255.0 * cover, a );
}`;

/** What stands round about and has not been seen yet: the sky as it is, a rim of trees and houses as high as the light map says, the ground with its colours and shadows. */
const FILL = /* glsl */ `${EM_SHARED}${EM_LENS}${EM_PARS} uniform samplerCube tSky; uniform vec4 uAt, uTo; ${ROUND_GLSL}
void main() {
	vec3 d = facing( gl_FragCoord.xy * uTo.xy ), at = uAt.xyz; vec4 open = emVisCoeffs( at ); float cloud = emCloudShadow( at ), high = emHeight; vec3 level = normalize( vec3( d.x, 0.0, d.z ) + vec3( 1e-5, 0.0, 0.0 ) ), things = emBounceRadiance( at, open );
	float a = atan( d.x, - d.z ), rim = clamp( 1.0 - 2.0 * emVis( open, level ), 0.09, 0.75 ) * ( 0.86 + 0.14 * sin( a * 7.0 + 1.0 ) * sin( a * 17.0 ) + 0.07 * sin( a * 41.0 ) );
	vec3 col = textureLod( tSky, normalize( vec3( d.x, max( d.y, 0.0 ), d.z ) ), 0.0 ).rgb, wood = things * vec3( 0.52, 0.60, 0.40 ) * ( 0.75 + 0.5 * smoothstep( 0.0, rim, d.y ) ); col = mix( wood, col, smoothstep( rim - 0.03, rim + 0.03, d.y ) );
	if ( d.y < 0.03 ) { vec3 p = at + d * min( max( high, 1.0 ) / max( - d.y, 0.01 ), 90.0 ); vec4 o = emVisCoeffs( p ); col = mix( emBounceAlbedo( p ) * ( uEmGroundSun * ( emCloudShadow( p ) * emSunFar( vec3( p.x, p.y + 0.1, p.z ), vec3( 0.0, 1.0, 0.0 ) ) ) + uEmGroundSky * emOpen( o ) ) + emLampIrradiance( p ) * 0.05, col, smoothstep( - 0.03, 0.03, d.y ) ); }
	outColor = vec4( col, uTo.w );
}`;
/** What the lens sees now, put into the picture all round. The visitor himself and what he holds stay out of it, and the sun and the nearest lamps, whose images are worked out exactly. */
const SEEN = /* glsl */ `#define N_V 4
${DEPTH_GLSL} ${EM_SHARED} uniform sampler2D tColor; uniform highp mat4 uSee; uniform highp vec4 uW[ 4 ]; flat in float vExposure;
#define uTo uW[ 0 ] // 1 / size of the picture, lean, share of what is new
#define uUsed uW[ 1 ].xy
#define uFar uW[ 1 ].z
#define uHim uW[ 2 ] // where he stands, and how near anything may be
#define uEye uW[ 3 ].xyz
${ROUND_GLSL}
void main() {
	vec3 d = facing( gl_FragCoord.xy * uTo.xy ); vec4 p = uSee * vec4( d, 0.0 ); if ( p.w <= 0.0 ) discard; vec2 n = p.xy / p.w; float edge = max( abs( n.x ), abs( n.y ) ); if ( edge >= 1.0 ) discard;
	vec2 uv = n * 0.5 + 0.5; float raw = farness( ivec2( uv * uSize.xy ) ), far = 1.0 / max( raw * uZ.x + uZ.y, 1e-6 ); if ( abs( raw - uFar ) < 1e-6 ) { if ( dot( d, uEmSunDir ) > 0.996 ) discard; }
	else { vec3 o = uEye + d * ( far / p.w ) - uHim.xyz; if ( far < uHim.w || ( dot( o.xz, o.xz ) < 0.5 && o.y > 0.12 && o.y < 2.3 ) ) discard; o += uHim.xyz; int many = int( uEmLampSet.x ); for ( int i = 0; i < many; i ++ ) { vec3 l = uEmLampAt[ i ].xyz - o; if ( dot( l, l ) < ( fract( uEmLampLit[ i ].y ) > 0.6 ? 0.04 : 0.16 ) ) discard; } }
	vec3 c = textureLod( tColor, uv * uUsed, 0.0 ).rgb; if ( uTo.z > 0.5 ) { c *= c; c /= max( 1.0 - max( c.r, max( c.g, c.b ) ), 2e-3 ) * vExposure; } outColor = vec4( min( c, vec3( 24.0 ) ), uTo.w * smoothstep( 1.0, 0.86, edge ) );
}`;
const SEEN_VERT = `precision highp float; precision highp int; precision highp sampler2D; in vec3 position; ${LOOK_GLSL} flat out float vExposure; void main() { gl_Position = vec4( position.xy, 0.0, 1.0 ); float s; look( vExposure, s ); }`;

const tex = (): THREE.IUniform => ({ value: null });

export class Look implements Over {
  readonly data: Float32Array; /** So many of them are drawn, from the farthest to the nearest. */ count = 0; /** Where the picture all round is taken, and where he stands. */ readonly at = new THREE.Vector3(); readonly him = new THREE.Vector3(); /** Seconds, for what flows in the films. */ now = 0; /** How fine the swirls are. */ curl = 1.5; /** The sky all round, as the scene mirrors it. */ sky: (() => THREE.Texture | null) | null = null;
  private mesh: THREE.Mesh; private mat: THREE.RawShaderMaterial; private fill: THREE.RawShaderMaterial; private seen: THREE.RawShaderMaterial; private round: THREE.WebGLRenderTarget; private buffer: THREE.InstancedInterleavedBuffer; private cam = new THREE.Camera();
  private b = new Float32Array(20); /** 0 … 1: how much of him the mirrors show; his feet are at `him`. */ man = 0; private w = new Float32Array(16); private see = new THREE.Matrix4(); private frame = 0; private known = false; private colours: THREE.DataTexture | null = null; /** What goes to the card: one object for good. */ private part = { start: 0, count: 0 };

  constructor(private renderer: THREE.WebGLRenderer, readonly most: number, wide: number, private every: number, plain = false) {
    this.data = new Float32Array(most * STRIDE); const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 1, -1, 1, 1, -1, 1]), 2)); g.setIndex([0, 1, 2, 0, 2, 3]); this.buffer = new THREE.InstancedInterleavedBuffer(this.data, STRIDE); this.buffer.setUsage(THREE.DynamicDrawUsage);
    ['aBall', 'aForm', 'aFilm', 'aHole', 'aMore'].forEach((n, i) => g.setAttribute(n, new THREE.InterleavedBufferAttribute(this.buffer, 4, i * 4))); g.instanceCount = 0; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5);
    this.mat = new THREE.RawShaderMaterial({ name: 'bubbles', glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: FRAG, defines: plain ? { PLAIN: 1 } : {}, uniforms: { ...G, uSee: { value: this.see }, uB: { value: this.b }, uF: tex(), tEye: tex(), uV: tex(), tDepth: tex(), tColor: tex(), tRound: tex(), tFilm: tex() }, transparent: true, depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.SrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
    const ease = { transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor } as const;
    this.fill = passMaterial('bubbles-round', FILL, { ...G, tSky: tex(), uAt: { value: new THREE.Vector4() }, uTo: { value: new THREE.Vector4() } }, ease); this.seen = passMaterial('bubbles-seen', SEEN, { uSee: { value: this.see }, uW: { value: this.w }, uV: tex(), uF: tex(), tEye: tex(), tDepth: tex(), tColor: tex() }, { ...ease, vertexShader: SEEN_VERT });
    this.round = colorTarget(wide, wide / 2, { wrapS: THREE.RepeatWrapping, minFilter: THREE.LinearMipmapLinearFilter, generateMipmaps: true }); this.mesh = new THREE.Mesh(g, this.mat); this.mesh.frustumCulled = false; this.mesh.matrixAutoUpdate = false;
  }
  /** Everything that takes time, before the first bubble. */
  async ready(): Promise<void> { const [t] = await Promise.all([filmColours(), compileAhead(this.renderer, [this.mat, this.fill, this.seen])]); this.colours = this.mat.uniforms.tFilm.value = t; }
  /** Somewhere else, or in another light: what was seen before does not count any more. */
  forget(): void { this.known = false; }

  draw(passes: Passes, o: Parameters<Over['draw']>[1]): void {
    const { b, w, renderer: r, mesh } = this, cam = o.camera, e = cam.matrixWorld.elements, u = this.mat.uniforms, lean = o.lean ? 1 : 0; this.see.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); this.frame++; const g = mesh.geometry as THREE.InstancedBufferGeometry;
    if (this.count && this.known && this.colours) {
      b[0] = e[12]; b[1] = e[13]; b[2] = e[14]; b[3] = 2 / (cam.projectionMatrix.elements[5] * o.h); b[4] = 1 / o.w; b[5] = 1 / o.h; b[6] = o.used[0]; b[7] = o.used[1]; const l = Math.hypot(e[8], e[9], e[10]) || 1; b[8] = -e[8] / l; b[9] = -e[9] / l; b[10] = -e[10] / l; b[11] = lean; b[12] = this.now; b[13] = Math.log2(this.round.width / 6.2831853); b[14] = Math.max(0.72, o.h / 1500); b[15] = this.curl; b[16] = this.him.x - e[12]; b[17] = this.him.y - e[13]; b[18] = this.him.z - e[14]; b[19] = this.man;
      u.uF.value = o.look.uF; u.tEye.value = o.look.tEye; u.uV.value = o.lens; u.tDepth.value = o.depth; u.tColor.value = o.color; u.tRound.value = this.round.texture; g.instanceCount = this.count; this.part.count = this.count * STRIDE; if (!this.buffer.updateRanges.length) this.buffer.updateRanges.push(this.part); this.buffer.needsUpdate = true;
      const auto = r.autoClear; r.autoClear = false; r.setRenderTarget(null); r.render(mesh, this.cam); r.autoClear = auto;
    }
    // The picture is finished; now it is looked at for the next ones. In this order a phone need not fetch the finished picture from memory again.
    if (this.known && this.frame % this.every !== 0) return; const W = this.round.width, H = this.round.height, env = this.sky?.(); if (!env) return;
    if (!this.known || this.frame % (this.every * 40) === 0) { const f = this.fill.uniforms; f.tSky.value = env; (f.uAt.value as THREE.Vector4).set(this.at.x, this.at.y, this.at.z, 1); (f.uTo.value as THREE.Vector4).set(1 / W, 1 / H, 0, this.known ? 0.08 : 1); passes.next(this.fill, this.round, W, H, true); }
    const s = this.seen.uniforms; w[0] = 1 / W; w[1] = 1 / H; w[2] = lean; w[3] = this.known ? 0.35 : 1; w[4] = o.used[0]; w[5] = o.used[1]; w[6] = o.far; w[8] = this.him.x; w[9] = this.him.y; w[10] = this.him.z; w[11] = 0.9; w[12] = e[12]; w[13] = e[13]; w[14] = e[14];
    s.uV.value = o.lens; s.uF.value = o.look.uF; s.tEye.value = o.look.tEye; s.tDepth.value = o.depth; s.tColor.value = o.color; passes.next(this.seen, this.round, W, H, true); r.setRenderTarget(null); this.known = true;
  }
  dispose(): void { this.mat.dispose(); this.fill.dispose(); this.seen.dispose(); this.round.dispose(); this.colours?.dispose(); this.mesh.geometry.dispose(); }
}
