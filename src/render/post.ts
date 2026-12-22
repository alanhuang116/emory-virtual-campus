import * as THREE from 'three';
import type { QualitySettings } from '../core/types.ts';
import { colorTarget, compileAhead, Passes, passMaterial } from '../sky/pass.ts';
import { sway, SWAY_GLSL } from '../world/vegetation/sway.ts';
import { G } from './globals.ts';

/**
 * From linear HDR to the screen in as few full-resolution passes as possible (bandwidth is what hurts integrated graphics):
 *
 *   scene (jittered) → ambient occlusion at half size → temporal resolve (anti-aliasing, denoises the occlusion, steadies foliage)
 *   → bloom pyramid from half size down → one final pass: sharpen, bloom, exposure, white balance, film curve, grade, dither.
 *
 * Things that are drawn without depth and move fast (rain, snow) should lower the target's alpha by their own opacity
 * (`blendSrcAlpha: Zero, blendDstAlpha: OneMinusSrcAlpha`); the temporal pass then trusts the new frame there and leaves no trails.
 * Plants write 1 + how far the wind moves them (metres): the temporal pass follows every leaf with the same function that moves it, so crowns stay crisp in wind.
 */

/** Filled by the sky system every frame. While `exposure` is 0 nobody meters the light and `PostChain.exposure` applies. */
export const daylight = {
  /** Scale from scene radiance to the film curve. */
  exposure: 0,
  /** Mean brightness the picture should settle at (after exposure) before eye adaptation starts to act. */
  key: 0.13,
  /** How far the eyes may open in dark places, and how bright a view full of sky may become. */
  reach: 2.6, skyKey: 0.70,
  /** White balance multipliers; `shade` is the balance for places without sun, which a view mostly in shade moves towards, as a camera would. */
  balance: new THREE.Color(1, 1, 1), shade: new THREE.Color(1, 1, 1),
  /** Eyes see less colour at night. */
  saturation: 1,
  /** Brightness of lightning at this moment: the meter looks away, and the temporal filter forgets faster. */
  flash: 0,
  /** Light shafts: direction to the sun, their colour (already scaled), 0 = off. */
  sunDir: new THREE.Vector3(0, 1, 0), shaftColor: new THREE.Color(0, 0, 0), shafts: 0,
};

const COMMON = /* glsl */ `
uniform sampler2D tDepth; uniform vec4 uSize;   // internal size in use (w, h) and 1 / allocated size
uniform vec4 uProj; uniform vec2 uZ;            // 1/P00, 1/P11, P20, P21 and depth → 1/distance
float farness( ivec2 p ) { return texelFetch( tDepth, clamp( p, ivec2( 0 ), ivec2( uSize.xy ) - 1 ), 0 ).r; }
float dist( ivec2 p ) { return 1.0 / max( farness( p ) * uZ.x + uZ.y, 1e-6 ); }
vec3 viewPos( vec2 px, float d ) { return vec3( ( px / uSize.xy * 2.0 - 1.0 + uProj.zw ) * uProj.xy, - 1.0 ) * d; }
float ign( vec2 p ) { return fract( 52.9829189 * fract( dot( p, vec2( 0.06711056, 0.00583715 ) ) ) ); }
`;

const AO_FRAG = /* glsl */ `${COMMON} uniform float uRadius, uPixels, uPhase; uniform int uN;
void main() {
	ivec2 p = ivec2( gl_FragCoord.xy ) * 2; float d = dist( p ); if ( d > 160.0 ) { outColor = vec4( 1.0, min( d, 6e4 ), 0.0, 1.0 ); return; }
	vec3 P = viewPos( vec2( p ) + 0.5, d ); float l = dist( p - ivec2( 1, 0 ) ), r = dist( p + ivec2( 1, 0 ) ), b = dist( p - ivec2( 0, 1 ) ), t = dist( p + ivec2( 0, 1 ) );
	vec3 dx = abs( l - d ) < abs( r - d ) ? P - viewPos( vec2( p ) + vec2( - 0.5, 0.5 ), l ) : viewPos( vec2( p ) + vec2( 1.5, 0.5 ), r ) - P, dy = abs( b - d ) < abs( t - d ) ? P - viewPos( vec2( p ) + vec2( 0.5, - 0.5 ), b ) : viewPos( vec2( p ) + vec2( 0.5, 1.5 ), t ) - P;
	vec3 n = normalize( cross( dx, dy ) ); float rad = clamp( uRadius * uPixels / d, 3.0, 110.0 ), R = rad * d / uPixels, phi = ( ign( gl_FragCoord.xy ) + uPhase ) * 6.2831853, s = 0.0, w = 0.0;
	for ( int i = 0; i < uN; i ++ ) {
		float f = ( float( i ) + 0.35 + 0.6 * fract( uPhase * 7.0 + ign( gl_FragCoord.yx + 17.0 ) ) ) / float( uN ), a = phi + float( i ) * 2.39996323; ivec2 q = p + ivec2( vec2( cos( a ), sin( a ) ) * rad * f );
		if ( any( lessThan( q, ivec2( 0 ) ) ) || any( greaterThanEqual( q, ivec2( uSize.xy ) ) ) ) continue;
		vec3 v = viewPos( vec2( q ) + 0.5, dist( q ) ) - P; float L = length( v ); w += 1.0;
		s += clamp( dot( v, n ) / max( L, 1e-4 ) - 0.06 - 0.0008 * d / max( L, 0.02 ), 0.0, 1.0 ) * clamp( 1.0 - L * L / ( R * R * 1.4 ), 0.0, 1.0 );
	}
	outColor = vec4( mix( clamp( 1.0 - 1.9 * s / max( w, 1.0 ), 0.0, 1.0 ), 1.0, smoothstep( 90.0, 160.0, d ) ), d, 0.0, 1.0 );
}`;
const AO_BLUR_FRAG = /* glsl */ `uniform sampler2D tAo; uniform vec4 uSize;
void main() {
	ivec2 p = ivec2( gl_FragCoord.xy ), m = ivec2( uSize.xy * 0.5 ) - 1; vec2 c = texelFetch( tAo, p, 0 ).rg; float s = 0.0, w = 0.0;
	for ( int y = - 1; y <= 2; y ++ ) for ( int x = - 1; x <= 2; x ++ ) { vec2 a = texelFetch( tAo, clamp( p + ivec2( x, y ), ivec2( 0 ), m ), 0 ).rg; float k = max( 0.0, 1.0 - abs( a.g - c.g ) / ( 0.05 + 0.03 * c.g ) ) + 1e-4; s += a.r * k; w += k; }
	outColor = vec4( s / w, c.g, 0.0, 1.0 );
}`;

const RESOLVE_FRAG = /* glsl */ `${COMMON}
uniform highp float uEmTime, uTimeBefore; uniform vec4 uEmWind; uniform highp mat4 uWorld, uBefore; ${SWAY_GLSL}
uniform sampler2D tColor, tHist, tAo; uniform mat4 uReproj; uniform highp mat4 uEmCarried, uCarry; uniform vec4 uPrev; uniform float uBlend, uAo, uNear; flat in float vExposure;
vec3 toY( vec3 c ) { return vec3( dot( c, vec3( 0.25, 0.5, 0.25 ) ), c.r * 0.5 - c.b * 0.5, dot( c, vec3( - 0.25, 0.5, - 0.25 ) ) ); }
vec3 fromY( vec3 c ) { return vec3( c.x + c.y - c.z, c.x + c.z, c.x - c.y - c.z ); }
vec3 squash( vec3 c ) { return c / ( 1.0 + vExposure * max( c.r, max( c.g, c.b ) ) ); }
vec3 expand( vec3 c ) { return c / max( 1.0 - vExposure * max( c.r, max( c.g, c.b ) ), 2e-3 ); }
/** Catmull–Rom from five bilinear taps: keeps the history sharp. */
vec3 history( vec2 uv ) {
	vec2 p = uv * uPrev.xy, c = floor( p - 0.5 ) + 0.5, f = p - c, w0 = f * ( - 0.5 + f * ( 1.0 - 0.5 * f ) ), w1 = 1.0 + f * f * ( - 2.5 + 1.5 * f ), w2 = f * ( 0.5 + f * ( 2.0 - 1.5 * f ) ), w3 = f * f * ( - 0.5 + 0.5 * f ), w = w1 + w2, o = w2 / w; vec2 t = uSize.zw, m = ( uPrev.xy - 0.5 ) * t;
	vec2 a = ( c - 1.0 ) * t, b = min( ( c + o ) * t, m ), d = min( ( c + 2.0 ) * t, m ); a = max( a, 0.5 * t );
	vec4 s = vec4( textureLod( tHist, vec2( b.x, a.y ), 0.0 ).rgb, 1.0 ) * w.x * w0.y + vec4( textureLod( tHist, vec2( a.x, b.y ), 0.0 ).rgb, 1.0 ) * w0.x * w.y + vec4( textureLod( tHist, b, 0.0 ).rgb, 1.0 ) * w.x * w.y + vec4( textureLod( tHist, vec2( d.x, b.y ), 0.0 ).rgb, 1.0 ) * w3.x * w.y + vec4( textureLod( tHist, vec2( b.x, d.y ), 0.0 ).rgb, 1.0 ) * w.x * w3.y;
	return max( s.rgb / s.a, vec3( 0.0 ) );
}
void main() {
	ivec2 p = ivec2( gl_FragCoord.xy ), hi = ivec2( uSize.xy ) - 1; vec4 mid = texelFetch( tColor, p, 0 ); float dm = farness( p ), ao = 1.0;
	if ( uAo > 0.0 && dist( p ) < 160.0 ) { // depth-aware upsampling of the half-size occlusion
		vec2 h = vec2( p ) * 0.5; ivec2 b = ivec2( floor( h ) ); vec2 f = fract( h ); float D = dist( p ), s = 0.0, w = 0.0; ivec2 m = ivec2( uSize.xy * 0.5 ) - 1;
		for ( int i = 0; i < 4; i ++ ) { ivec2 o = ivec2( i & 1, i >> 1 ); vec2 a = texelFetch( tAo, clamp( b + o, ivec2( 0 ), m ), 0 ).rg, k = mix( 1.0 - f, f, vec2( o ) ); float q = k.x * k.y / ( 0.02 + abs( a.g - D ) / D ); s += a.r * q; w += q; }
		ao = s / max( w, 1e-5 );
		// Occlusion hides skylight, not sunlight: surfaces that are bright in this exposure are mostly lit by the sun.
		float L = dot( mid.rgb, vec3( 0.2126, 0.7152, 0.0722 ) ) * vExposure; ao = mix( 1.0, ao, uAo * ( 1.0 - 0.75 * smoothstep( 0.12, 0.6, L ) ) );
	}
	mid.rgb = squash( mid.rgb * ao );
	vec3 c = toY( mid.rgb ), m1 = c, m2 = c * c; ivec2 best = p; float bd = dm;
	for ( int i = 0; i < 8; i ++ ) { ivec2 o = i < 4 ? ivec2( i & 1, i >> 1 ) * 2 - 1 : ( i < 6 ? ivec2( i * 2 - 9, 0 ) : ivec2( 0, i * 2 - 13 ) ), q = clamp( p + o, ivec2( 0 ), hi ); vec3 s = toY( squash( texelFetch( tColor, q, 0 ).rgb * ao ) ); m1 += s; m2 += s * s; if ( i < 4 ) { float e = texelFetch( tDepth, q, 0 ).r; if ( ( e - bd ) * uNear > 0.0 ) { bd = e; best = q; } } }
	m1 /= 9.0; vec3 sd = sqrt( max( m2 / 9.0 - m1 * m1, vec3( 0.0 ) ) );
	vec2 bu = ( vec2( best ) + 0.5 ) / uSize.xy; vec4 r = uReproj * vec4( bu * 2.0 - 1.0, bd, 1.0 );
	float sw = texelFetch( tColor, best, 0 ).a - 1.0; vec4 g = uWorld * vec4( bu * 2.0 - 1.0, bd, 1.0 ); vec3 at = g.xyz / g.w, box = abs( ( uEmCarried * vec4( at, 1.0 ) ).xyz );
	if ( sw > 0.0005 ) r -= uBefore * vec4( sw * ( emSway( at, uEmTime ) - emSway( at, uTimeBefore ) ) * g.w, 0.0 );
	else if ( max( box.x, max( box.y, box.z ) ) < 1.0 ) r = uBefore * ( uCarry * g ); // what travels with the lens was there before, too
	vec2 uv = gl_FragCoord.xy / uSize.xy + ( r.xy / r.w * 0.5 + 0.5 - bu ) ;
	float move = length( ( uv - gl_FragCoord.xy / uSize.xy ) * uSize.xy ), k = uBlend * mix( 0.75, 1.6, clamp( move * 0.25, 0.0, 1.0 ) ); k = max( k, smoothstep( 0.004, 0.07, 1.0 - mid.a ) * 0.92 );
	if ( uPrev.z < 0.5 || any( lessThan( uv, vec2( 0.0 ) ) ) || any( greaterThan( uv, vec2( 1.0 ) ) ) ) { outColor = vec4( expand( mid.rgb ), 1.0 ); return; }
	vec3 h = toY( squash( history( uv ) ) ), e = sd * mix( 1.35, 1.0, clamp( move * 0.5, 0.0, 1.0 ) ) + 1e-5, q = ( h - m1 ) / e; float o = max( abs( q.x ), max( abs( q.y ), abs( q.z ) ) ); if ( o > 1.0 ) h = m1 + ( h - m1 ) / o;
	outColor = vec4( expand( max( fromY( mix( h, c, clamp( k, 0.0, 1.0 ) ) ), vec3( 0.0 ) ) ), 1.0 );
}`;

const DOWN_FRAG = /* glsl */ `uniform sampler2D tSrc; uniform vec4 uTo; uniform vec4 uFrom; uniform float uClampTo;  // uTo: 1/target size in use; uFrom: used fraction xy, texel zw
vec3 t( vec2 u ) { return min( textureLod( tSrc, clamp( u, vec2( 0.0 ), uFrom.xy - uFrom.zw * 0.5 ), 0.0 ).rgb, vec3( uClampTo ) ); }
void main() {
	vec2 u = gl_FragCoord.xy * uTo.xy * uFrom.xy, d = uFrom.zw;
	vec3 s = t( u ) * 0.125 + ( t( u + d * vec2( - 1, - 1 ) ) + t( u + d * vec2( 1, - 1 ) ) + t( u + d * vec2( - 1, 1 ) ) + t( u + d ) ) * 0.125;
	s += ( t( u + d * vec2( - 2, 0 ) ) + t( u + d * vec2( 2, 0 ) ) + t( u + d * vec2( 0, - 2 ) ) + t( u + d * vec2( 0, 2 ) ) ) * 0.0625 + ( t( u - d * 2.0 ) + t( u + d * 2.0 ) + t( u + d * vec2( - 2, 2 ) ) + t( u + d * vec2( 2, - 2 ) ) ) * 0.03125;
	outColor = vec4( s, 1.0 );
}`;
const UP_FRAG = /* glsl */ `uniform sampler2D tSrc; uniform vec4 uTo; uniform vec4 uFrom; uniform float uGain;
vec3 t( vec2 u ) { return textureLod( tSrc, clamp( u, vec2( 0.0 ), uFrom.xy - uFrom.zw * 0.5 ), 0.0 ).rgb; }
void main() {
	vec2 u = gl_FragCoord.xy * uTo.xy * uFrom.xy, d = uFrom.zw;
	vec3 s = t( u ) * 4.0 + ( t( u + vec2( d.x, 0 ) ) + t( u - vec2( d.x, 0 ) ) + t( u + vec2( 0, d.y ) ) + t( u - vec2( 0, d.y ) ) ) * 2.0 + t( u + d ) + t( u - d ) + t( u + vec2( d.x, - d.y ) ) + t( u + vec2( - d.x, d.y ) );
	outColor = vec4( s / 16.0 * uGain, 1.0 );
}`;

/** Coarse picture for eye adaptation: Σ log₂ luminance and number of samples, for things on the ground (xy) and for open sky (zw). */
const METER_FRAG = /* glsl */ `${COMMON} uniform sampler2D tColor; uniform float uFar;
void main() {
	vec2 cell = uSize.xy / vec2( 32.0, 18.0 ); vec4 s = vec4( 0.0 );
	for ( int i = 0; i < 12; i ++ ) { vec2 o = fract( vec2( 0.75487767, 0.56984029 ) * ( float( i ) + 0.5 ) ); ivec2 p = ivec2( ( floor( gl_FragCoord.xy ) + o ) * cell ); vec3 c = texelFetch( tColor, p, 0 ).rgb; vec2 v = vec2( clamp( log2( dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ) + 1e-5 ), - 14.0, 6.0 ), 1.0 ); if ( abs( farness( p ) - uFar ) < 1e-6 ) s.zw += v; else s.xy += v; }
	outColor = s;
}`;

/**
 * Eyes adapt, but only part of the way: shade stays shade. Everything stays on the graphics unit: one texel holds the adaptation (r) and where it is going (g).
 * Reading it back would make the page wait for the graphics unit, for a whole frame on a slow one, several times a second.
 */
const EYE_FRAG = /* glsl */ `uniform sampler2D tMeter, tWas; uniform vec4 uAim; uniform vec3 uGo;   // uAim: key, reach, sky key, exposure without adaptation; uGo: share of the way when it gets brighter and darker, new measurement
void main() {
	vec2 was = texelFetch( tWas, ivec2( 0 ), 0 ).rg; if ( ! ( was.r > 0.05 && was.r < 20.0 && was.g > 0.05 && was.g < 20.0 ) ) was = vec2( 1.0 );
	if ( uGo.z > 0.5 ) {
		float s = 0.0, n = 0.0, z = 0.0, m = 0.0, h = 0.0;
		for ( int y = 0; y < 18; y ++ ) for ( int x = 0; x < 32; x ++ ) { vec4 b = texelFetch( tMeter, ivec2( x, y ), 0 ); float e = ( float( x ) - 15.5 ) / 16.0, g = ( float( y ) - 6.5 ) / 12.0, k = exp( - 1.6 * e * e - 1.3 * g * g ), q = exp( - 1.2 * e * e ); s += b.x * k; n += b.y * k; z += b.z * q; m += b.w * q; if ( b.y > 0.0 ) h += b.y * k * exp2( 6.0 * b.x / b.y ); }
		float ground = n > 20.0 ? min( uAim.y, max( 0.72, pow( uAim.x / ( exp2( s / n ) * uAim.w ), 0.6 ) ) ) : 1.0;
		// From under a tree a wall in the sun would turn white: the brightest things on the ground (a mean of the sixth power) hold the exposure back. By day only, at night they are lamps.
		if ( n > 20.0 ) ground = max( min( ground, 0.72 ), ground * exp2( - 0.75 * clamp( ( 3.2 - uAim.y ) / 0.6, 0.0, 1.0 ) * max( 0.0, log2( pow( h / n, 1.0 / 6.0 ) * uAim.w * ground / 0.75 ) ) ) );
		// A bright sky that fills the view pulls the exposure down, so that sunsets keep their colours and overcast skies their clouds.
		float over = m > 1.0 ? max( 0.0, log2( exp2( z / m ) * uAim.w / uAim.z ) ) : 0.0, share = min( 1.0, m / max( n * 0.9 + m, 1.0 ) / 0.5 ), want = ground * max( 0.36, exp2( - 0.62 * over * share ) ); if ( want > 0.05 && want < 20.0 ) was.g = want;
	}
	outColor = vec4( was.r * pow( was.g / was.r, was.g > was.r ? uGo.x : uGo.y ), was.g, 0.0, 1.0 );
}`;
const EYE = 'uniform sampler2D tEye; uniform float uEye; float eye() { return uEye > 0.5 ? clamp( texelFetch( tEye, ivec2( 0 ), 0 ).r, 0.05, 20.0 ) : 1.0; }', HEAD = 'precision highp float; precision highp int; precision highp sampler2D; in vec3 position;';
const RESOLVE_VERT = `${HEAD} ${EYE} uniform float uExposure; flat out float vExposure; void main() { gl_Position = vec4( position.xy, 0.0, 1.0 ); vExposure = uExposure * eye(); }`;
/** In places without sun the white balance moves towards the one for shade, as a camera would; eyes that are wide open see less colour. */
const FINAL_VERT = `${HEAD} ${EYE} uniform float uExposure, uSaturation, uReach; uniform vec3 uBalance, uShade; flat out vec3 vGain; flat out float vSaturation;
void main() { gl_Position = vec4( position.xy, 0.0, 1.0 ); float a = eye(); vGain = mix( uBalance, uShade, 0.65 * clamp( log2( a ) / 0.9, 0.0, 1.0 ) ) * uExposure * a; vSaturation = uSaturation * ( 1.0 - 0.3 * clamp( ( a - 1.3 ) / 2.4, 0.0, 1.0 ) * max( 0.0, uReach - 2.1 ) / 2.6 ); }`;

/** Open sky around the sun, smeared away from it: beams between trunks and leaves. */
const SHAFT_FRAG = /* glsl */ `uniform sampler2D tSrc, tDepth; uniform vec2 uSun; uniform vec4 uTo, uFrom; uniform float uFar, uStep, uAspect; uniform int uFirst;
void main() {
	vec2 u = gl_FragCoord.xy * uTo.xy, v = ( uSun - u ) * uStep; float s = 0.0, w = 0.0, j = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) );
	for ( int i = 0; i < 10; i ++ ) { vec2 q = u + v * ( ( float( i ) + ( uFirst == 1 ? j : 0.0 ) ) / 10.0 ); float k = 1.0 - float( i ) * 0.045, o = 0.0;
		if ( all( greaterThan( q, vec2( 0.0 ) ) ) && all( lessThan( q, vec2( 1.0 ) ) ) ) { if ( uFirst == 1 ) { vec2 e = ( q - uSun ) * vec2( uAspect, 1.0 ); o = step( abs( textureLod( tDepth, q * uFrom.xy, 0.0 ).r - uFar ), 1e-6 ) * exp( - dot( e, e ) * 9.0 ); } else o = textureLod( tSrc, q * uFrom.xy, 0.0 ).r; }
		s += o * k; w += k; }
	outColor = vec4( s / w );
}`;

const FINAL_FRAG = /* glsl */ `uniform sampler2D tColor, tBloom, tShaft; uniform vec4 uSize, uOut, uBloomUsed; uniform vec2 uUsed;   // uBloomUsed: used fraction, last valid coordinate
uniform float uBloom, uBloomNorm, uSharpen, uContrast, uVignette, uFrame, uFade; uniform vec3 uShaft; flat in vec3 vGain; flat in float vSaturation;
/** Camera-like response, after Uchimura's curve for Gran Turismo: gentle toe, straight middle, soft shoulder to white. */
vec3 film( vec3 x ) {
	const float m = 0.20, l = 0.26, c = 1.18, P = 1.0; float a = uContrast, l0 = ( P - m ) * l / a, S0 = m + l0, S1 = m + a * l0, C2 = a * P / ( P - S1 );
	vec3 w0 = 1.0 - smoothstep( vec3( 0.0 ), vec3( m ), x ), w2 = step( vec3( S0 ), x ), T = m * pow( x / m, vec3( c ) ), S = P - ( P - S1 ) * exp( - C2 * ( x - S0 ) / P ), L = m + a * ( x - m ); return T * w0 + L * ( 1.0 - w0 - w2 ) + S * w2;
}
vec3 grade( vec3 c ) {
	// A little crosstalk before the curve, as in film dyes, lets strong colours bleach towards white instead of turning neon.
	const mat3 A = mat3( 0.945, 0.0275, 0.0275, 0.040, 0.930, 0.030, 0.015, 0.0425, 0.9425 ), B = mat3( 1.05995, - 0.02997, - 0.02997, - 0.04511, 1.07811, - 0.03300, - 0.01483, - 0.04814, 1.06297 );
	c = film( max( A * c, vec3( 0.0 ) ) ); c = max( B * c, vec3( 0.0 ) );
	float y = dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ); return max( y + ( c - y ) * vSaturation, vec3( 0.0 ) );
}
void main() {
	vec2 uv = gl_FragCoord.xy * uOut.zw, t = uSize.zw, hi = uUsed - t * 0.5, u = min( uv * uUsed, hi ), ub = uv * uBloomUsed.xy; vec3 c = textureLod( tColor, u, 0.0 ).rgb;
	vec3 n = textureLod( tColor, min( u + vec2( 0.0, t.y ), hi ), 0.0 ).rgb, s = textureLod( tColor, u - vec2( 0.0, t.y ), 0.0 ).rgb, e = textureLod( tColor, min( u + vec2( t.x, 0.0 ), hi ), 0.0 ).rgb, w = textureLod( tColor, u - vec2( t.x, 0.0 ), 0.0 ).rgb;
	vec3 lo = min( c, min( min( n, s ), min( e, w ) ) ), up = max( c, max( max( n, s ), max( e, w ) ) ); c = clamp( c + ( c * 4.0 - n - s - e - w ) * uSharpen, lo, up );
	if ( uBloom > 0.0 ) c = mix( c, textureLod( tBloom, min( ub, uBloomUsed.zw ), 0.0 ).rgb * uBloomNorm, uBloom );
	if ( uShaft.r + uShaft.g + uShaft.b > 0.0 ) c += uShaft * textureLod( tShaft, min( ub, uBloomUsed.zw * 2.0 - uBloomUsed.xy ), 0.0 ).r;
	c = grade( c * vGain ); vec2 q = uv - 0.5; c *= 1.0 - uVignette * smoothstep( 0.12, 0.75, dot( q, q ) * 1.6 ); c *= uFade;
	c = mix( c * 12.92, 1.055 * pow( max( c, vec3( 0.0 ) ), vec3( 1.0 / 2.4 ) ) - 0.055, step( vec3( 0.0031308 ), c ) );
	// Triangular dither, one step wide, keeps skies free of bands.
	vec3 r = fract( vec3( 52.9829189, 41.3131, 63.217 ) * fract( dot( gl_FragCoord.xy + uFrame * 5.588238, vec2( 0.06711056, 0.00583715 ) ) ) + vec3( 0.0, 0.33, 0.67 ) ); r = r * 2.0 - 1.0; r = sign( r ) * ( 1.0 - sqrt( 1.0 - abs( r ) ) );
	outColor = vec4( c + r / 255.0, 1.0 );
}`;

const HALTON = [[0.5, 0.333], [0.25, 0.667], [0.75, 0.111], [0.125, 0.444], [0.625, 0.778], [0.375, 0.222], [0.875, 0.556], [0.0625, 0.889]].map(([x, y]) => [x - 0.5, y - 0.5]);
const v4 = () => ({ value: new THREE.Vector4() });

export class PostChain {
  /** Used until a sky system meters the light (see `daylight`). */
  manualExposure = 0.62;
  /** Internal resolution as a fraction of the size given to setSize(). Free to change every frame: nothing is reallocated. */
  scale = 1;
  /** Look. Judged against daylight photographs of the campus; change with care. */
  readonly look = { contrast: 1.04, saturation: 1.08, bloom: 0.035, vignette: 0.16, sharpen: 0.16, ao: 0.85 };
  /** Resolves when the shaders of the chain are compiled; rendering before that works but blocks. */
  readonly ready: Promise<void>;
  /** 1 = normal, 0 = black. For cuts and loading. */
  fade = 1;

  private passes: Passes; private q: QualitySettings; private w = 1; private h = 1; private frame = 0; private valid = false; private hist = 0;
  private sceneRT!: THREE.WebGLRenderTarget; private resolved: THREE.WebGLRenderTarget[] = []; private aoRT: THREE.WebGLRenderTarget[] = []; private bloom: THREE.WebGLRenderTarget[] = []; private shaft: THREE.WebGLRenderTarget[] = [];
  private meterRT = colorTarget(32, 18, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); private eyes = [0, 1].map(() => colorTarget(1, 1, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter })); private eye = 0; private flash = 0; private cut = 2;
  private common = { tDepth: { value: null as THREE.Texture | null }, uSize: v4(), uProj: v4(), uZ: { value: new THREE.Vector2() } };
  private mAo; private mBlur; private mResolve; private mDown; private mUp; private mMeter; private mEye; private mShaft; private mFinal;
  private proj = new THREE.Matrix4(); private inv = new THREE.Matrix4(); private now = new THREE.Matrix4(); private before = new THREE.Matrix4(); /** Where the box around the visitor was in the last frame. */ private carried = new THREE.Matrix4().multiplyScalar(0); private prevSize = new THREE.Vector2(); private p = new THREE.Vector3(); private far = new THREE.Vector3();

  constructor(private renderer: THREE.WebGLRenderer, private scene: THREE.Scene, private camera: THREE.PerspectiveCamera, q: QualitySettings) {
    renderer.toneMapping = THREE.NoToneMapping; this.passes = new Passes(renderer); this.q = q; const c = this.common, t = () => ({ value: null as THREE.Texture | null }), f = (v = 0) => ({ value: v });
    this.mAo = passMaterial('post-ao', AO_FRAG, { ...c, uRadius: f(1.3), uPixels: f(1), uPhase: f(), uN: f(8) }); this.mBlur = passMaterial('post-ao-blur', AO_BLUR_FRAG, { tAo: t(), uSize: c.uSize });
    this.mResolve = passMaterial('post-resolve', RESOLVE_FRAG, { ...c, tColor: t(), tHist: t(), tAo: t(), uReproj: { value: new THREE.Matrix4() }, uPrev: v4(), uBlend: f(0.1), uExposure: f(1), uAo: f(1), uNear: f(-1), uEmTime: G.uEmTime, uEmWind: G.uEmWind, uTimeBefore: f(), uWorld: { value: new THREE.Matrix4() }, uBefore: { value: this.before }, uEmCarried: G.uEmCarried, uCarry: { value: new THREE.Matrix4() }, tEye: t(), uEye: f() }, { vertexShader: RESOLVE_VERT }); sway.motionVectors = true;
    this.mDown = passMaterial('post-down', DOWN_FRAG, { tSrc: t(), uTo: v4(), uFrom: v4(), uClampTo: f(1e4) }); this.mUp = passMaterial('post-up', UP_FRAG, { tSrc: t(), uTo: v4(), uFrom: v4(), uGain: f(1) }, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true });
    this.mMeter = passMaterial('post-meter', METER_FRAG, { ...c, tColor: t(), uFar: f(1) }); this.mEye = passMaterial('post-eye', EYE_FRAG, { tMeter: { value: this.meterRT.texture }, tWas: t(), uAim: v4(), uGo: { value: new THREE.Vector3() } }); this.mShaft = passMaterial('post-shafts', SHAFT_FRAG, { tSrc: t(), tDepth: c.tDepth, uSun: { value: new THREE.Vector2() }, uTo: v4(), uFrom: v4(), uFar: f(1), uStep: f(1), uAspect: f(1), uFirst: f(1) });
    this.mFinal = passMaterial('post-final', FINAL_FRAG, { tColor: t(), tBloom: t(), tShaft: t(), uSize: c.uSize, uOut: v4(), uUsed: { value: new THREE.Vector2(1, 1) }, uBloomUsed: { value: new THREE.Vector4(1, 1, 1, 1) }, uExposure: f(1), uBloom: f(), uBloomNorm: f(1), uSharpen: f(), uSaturation: f(1), uContrast: f(1), uVignette: f(), uFrame: f(), uFade: f(1), uBalance: { value: new THREE.Color(1, 1, 1) }, uShade: { value: new THREE.Color(1, 1, 1) }, uReach: f(2), tEye: t(), uEye: f(), uShaft: { value: new THREE.Color(0, 0, 0) } }, { vertexShader: FINAL_VERT });
    this.allocate(); this.ready = compileAhead(renderer, [this.mAo, this.mBlur, this.mResolve, this.mDown, this.mUp, this.mMeter, this.mEye, this.mShaft, this.mFinal]);
  }
  /** The exposure before the eyes adapt. Setting it matters only while no sky system is running. */
  get exposure(): number { return daylight.exposure > 0 ? daylight.exposure : this.manualExposure; }
  set exposure(v: number) { this.manualExposure = v; }

  setQuality(q: QualitySettings): void { this.q = q; this.allocate(); }
  setSize(w: number, h: number): void { if (w === this.w && h === this.h) return; this.w = w; this.h = h; this.allocate(); }
  /** Forget the previous frame (after a cut or a teleport). */
  reset(): void { this.valid = false; this.cut = 2; }

  private allocate(): void {
    const { w, h, q } = this; for (const t of [this.sceneRT, ...this.resolved, ...this.aoRT, ...this.bloom, ...this.shaft]) if (t) { t.depthTexture?.dispose(); t.dispose(); }
    this.sceneRT = colorTarget(w, h, { depthBuffer: true, samples: Math.min(q.msaa, this.renderer.capabilities.maxSamples), minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); const d = new THREE.DepthTexture(w, h); d.minFilter = d.magFilter = THREE.NearestFilter; this.sceneRT.depthTexture = d; this.common.tDepth.value = d;
    this.resolved = [0, 1].map(() => colorTarget(w, h)); const hw = Math.max(1, Math.ceil(w / 2)), hh = Math.max(1, Math.ceil(h / 2));
    this.aoRT = q.ao === 'off' ? [] : [0, 1].map(() => colorTarget(hw, hh, { format: THREE.RGFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter })); this.bloom = [];
    if (q.bloom) for (let i = 1; i <= 6; i++) { const a = Math.ceil(w / 2 ** i), b = Math.ceil(h / 2 ** i); if (b < 6) break; this.bloom.push(colorTarget(a, b)); }
    this.shaft = q.tier === 'high' || q.tier === 'ultra' ? [0, 1].map(() => colorTarget(Math.ceil(w / 4), Math.ceil(h / 4), { type: THREE.UnsignedByteType, format: THREE.RedFormat })) : []; this.valid = false;
  }

  render(dt: number): void {
    const { renderer: r, camera: cam, q } = this, s = Math.min(1, Math.max(0.35, this.scale)), w = Math.max(2, Math.round(this.w * s)), h = Math.max(2, Math.round(this.h * s)), c = this.common, look = this.look; this.frame++;
    const reversed = (r.capabilities as unknown as { reversedDepthBuffer?: boolean }).reversedDepthBuffer === true, far = reversed ? 0 : 1, P = cam.projectionMatrix.elements;
    // Scene, with the projection shifted by a fraction of a pixel.
    this.proj.copy(cam.projectionMatrix); this.inv.copy(cam.projectionMatrixInverse); const j = HALTON[this.frame % 8]; P[8] += (j[0] * 2) / w; P[9] += (j[1] * 2) / h; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
    const t = this.sceneRT; t.viewport.set(0, 0, w, h); t.scissor.set(0, 0, w, h); t.scissorTest = s < 1; r.setRenderTarget(t); r.render(this.scene, cam);
    c.uSize.value.set(w, h, 1 / this.w, 1 / this.h); c.uProj.value.set(1 / P[0], 1 / P[5], P[8], P[9]); if (reversed) c.uZ.value.set(1 / P[14], P[10] / P[14]); else c.uZ.value.set(2 / P[14], (P[10] - 1) / P[14]);
    cam.projectionMatrix.copy(this.proj); cam.projectionMatrixInverse.copy(this.inv); this.now.multiplyMatrices(this.proj, cam.matrixWorldInverse);
    const ju = this.mResolve.uniforms.uReproj.value as THREE.Matrix4; ju.copy(this.now).invert(); if (!reversed) ju.multiply(DEPTH_TO_NDC); this.mResolve.uniforms.uWorld.value.copy(ju); ju.premultiply(this.before); // where was this pixel last frame? (without jitter)
    const x = this.exposure;

    if (this.aoRT.length) {
      const u = this.mAo.uniforms; u.uPixels.value = (P[5] * h) / 2; u.uPhase.value = (this.frame % 8) / 8; u.uN.value = q.ao === 'full' ? 14 : 8; this.sub(this.mAo, this.aoRT[0], w / 2, h / 2); this.mBlur.uniforms.tAo.value = this.aoRT[0].texture; this.sub(this.mBlur, this.aoRT[1], w / 2, h / 2);
    }
    const a = this.resolved[this.hist], b = this.resolved[(this.hist ^= 1)], m = this.mResolve.uniforms; // a = last frame, b = this frame
    m.tColor.value = t.texture; m.tHist.value = a.texture; m.tAo.value = this.aoRT[1]?.texture ?? null; m.uAo.value = this.aoRT.length ? look.ao : 0; m.uPrev.value.set(this.prevSize.x, this.prevSize.y, this.valid ? 1 : 0, 0); m.uExposure.value = x; m.tEye.value = this.eyes[this.eye].texture; m.uEye.value = daylight.exposure > 0 ? 1 : 0; m.uNear.value = reversed ? 1 : -1; m.uBlend.value = 0.1 + 0.8 * Math.min(1, Math.abs(daylight.flash - this.flash) * 3); this.flash = daylight.flash;
    const box = G.uEmCarried.value, was = this.carried; if (this.valid && was.determinant() !== 0) m.uCarry.value.copy(was).invert().multiply(box); else m.uCarry.value.identity(); was.copy(box);
    this.sub(this.mResolve, b, w, h); this.valid = true; this.prevSize.set(w, h); this.before.copy(this.now); m.uTimeBefore.value = G.uEmTime.value;

    const f = this.mFinal.uniforms; f.uBloom.value = 0; const used = USED.set(w / this.w, h / this.h);
    if (this.bloom.length) {
      let src = b, sw = w, sh = h; const d = this.mDown.uniforms, up = this.mUp.uniforms, n = this.bloom.length, dims: number[][] = DIMS; d.uClampTo.value = 60 / x;
      for (let i = 0; i < n; i++) { const tw = Math.max(1, Math.round(w / 2 ** (i + 1))), th = Math.max(1, Math.round(h / 2 ** (i + 1))), o = this.bloom[i]; dims[i][0] = tw; dims[i][1] = th; d.tSrc.value = src.texture; d.uTo.value.set(1 / tw, 1 / th, 0, 0); d.uFrom.value.set(sw / src.width, sh / src.height, 1 / src.width, 1 / src.height); this.sub(this.mDown, o, tw, th); src = o; sw = tw; sh = th; }
      for (let i = n - 1; i > 0; i--) { const o = this.bloom[i - 1], [tw, th] = dims[i - 1]; up.tSrc.value = this.bloom[i].texture; up.uTo.value.set(1 / tw, 1 / th, 0, 0); up.uFrom.value.set(dims[i][0] / this.bloom[i].width, dims[i][1] / this.bloom[i].height, 1 / this.bloom[i].width, 1 / this.bloom[i].height); up.uGain.value = 1; this.sub(this.mUp, o, tw, th); }
      f.tBloom.value = this.bloom[0].texture; const bx = dims[0][0] / this.bloom[0].width, by = dims[0][1] / this.bloom[0].height; f.uBloomUsed.value.set(bx, by, bx - 0.5 / this.bloom[0].width, by - 0.5 / this.bloom[0].height); f.uBloom.value = look.bloom; f.uBloomNorm.value = 1 / n;
    }
    (f.uShaft.value as THREE.Color).setRGB(0, 0, 0); if (this.shaft.length && daylight.shafts > 0.001) this.shafts(w, h, far, f);
    this.adapt(b, far, dt);
    f.tColor.value = b.texture; f.uOut.value.set(this.w, this.h, 1 / this.w, 1 / this.h); f.uUsed.value.copy(used); f.uExposure.value = x; f.uSharpen.value = look.sharpen * (s < 1 ? 1.4 : 1); f.uSaturation.value = look.saturation * daylight.saturation; f.uReach.value = daylight.reach; f.tEye.value = this.eyes[this.eye].texture; f.uEye.value = daylight.exposure > 0 ? 1 : 0; f.uContrast.value = look.contrast; f.uVignette.value = look.vignette; f.uFrame.value = this.frame % 64; f.uFade.value = this.fade; (f.uBalance.value as THREE.Color).copy(daylight.balance); (f.uShade.value as THREE.Color).copy(daylight.shade);
    r.setRenderTarget(null); this.passes.draw(this.mFinal, null);
  }
  private sub(m: THREE.Material, t: THREE.WebGLRenderTarget, w: number, h: number): void { RECT[2] = Math.ceil(w); RECT[3] = Math.ceil(h); this.passes.draw(m, t, 0, 0, RECT); }

  private shafts(w: number, h: number, far: number, f: Record<string, THREE.IUniform>): void {
    const p = this.p.copy(daylight.sunDir).multiplyScalar(1000).add(this.camera.position).applyMatrix4(this.now), facing = this.camera.getWorldDirection(this.far).dot(daylight.sunDir); if (facing < 0.25 || Math.abs(p.x) > 1.6 || Math.abs(p.y) > 1.7) return;
    const u = this.mShaft.uniforms, tw = Math.ceil(w / 4), th = Math.ceil(h / 4); u.uSun.value.set(p.x * 0.5 + 0.5, p.y * 0.5 + 0.5); u.uTo.value.set(1 / tw, 1 / th, 0, 0); u.uFar.value = far; u.uAspect.value = w / h;
    u.uFirst.value = 1; u.uStep.value = 0.9; u.uFrom.value.set(w / this.w, h / this.h, 0, 0); this.sub(this.mShaft, this.shaft[0], tw, th); u.uFirst.value = 0; u.uStep.value = 0.09; u.tSrc.value = this.shaft[0].texture; u.uFrom.value.set(tw / this.shaft[0].width, th / this.shaft[0].height, 0, 0); this.sub(this.mShaft, this.shaft[1], tw, th); u.tSrc.value = null;
    f.tShaft.value = this.shaft[1].texture; (f.uShaft.value as THREE.Color).copy(daylight.shaftColor).multiplyScalar(daylight.shafts * Math.min(1, (facing - 0.25) * 2.5));
  }
  /** Measures the light every sixth frame and lets the eyes follow; after a cut they have adapted already. */
  private adapt(src: THREE.WebGLRenderTarget, far: number, dt: number): void {
    if (daylight.exposure <= 0) return; const fresh = (this.frame % 6 === 0 || this.cut > 0) && daylight.flash < 0.01, now = fresh && this.cut > 0, u = this.mEye.uniforms; if (now) this.cut--;
    if (fresh) { const v = this.mMeter.uniforms; v.tColor.value = src.texture; v.uFar.value = far; this.passes.draw(this.mMeter, this.meterRT); }
    dt = Math.min(dt, 0.1); u.uAim.value.set(daylight.key, daylight.reach, daylight.skyKey, daylight.exposure); u.uGo.value.set(now ? 1 : 1 - Math.exp(-dt / 1.1), now ? 1 : 1 - Math.exp(-dt / 0.55), fresh ? 1 : 0);
    u.tWas.value = this.eyes[this.eye].texture; this.eye ^= 1; this.passes.draw(this.mEye, this.eyes[this.eye]);
  }
}
const RECT: [number, number, number, number] = [0, 0, 1, 1], DIMS = Array.from({ length: 6 }, () => [1, 1]), USED = new THREE.Vector2(), DEPTH_TO_NDC = new THREE.Matrix4().set(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 2, -1, 0, 0, 0, 1);
