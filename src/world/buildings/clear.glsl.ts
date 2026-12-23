import { EM_LENS, EM_LENS_VERTEX, EM_PARS, EM_SHARED } from '../../render/globals.ts';
import { DECODE } from './format.ts';

/** Radiance of the sky in one direction, from the nine numbers that also give its light. They cannot show how bright the horizon is: near it the colour of the haze helps out. */
export const SKY_MIRROR = /* glsl */ `
vec3 bSky( vec3 d ) {
	vec3 r = uEmSH[ 0 ] * 0.282095 + 0.488603 * ( uEmSH[ 1 ] * d.y + uEmSH[ 2 ] * d.z + uEmSH[ 3 ] * d.x ) + 1.092548 * ( uEmSH[ 4 ] * d.x * d.y + uEmSH[ 5 ] * d.y * d.z + uEmSH[ 7 ] * d.x * d.z ) + uEmSH[ 6 ] * ( 0.946175 * d.z * d.z - 0.315392 ) + uEmSH[ 8 ] * 0.546274 * ( d.x * d.x - d.y * d.y );
	return mix( uEmFogColor, max( r, vec3( 0.0 ) ), smoothstep( 0.0, 0.45, d.y ) );
}
`;
const VARYINGS = /* glsl */ `
varying highp vec3 vBV;   // from the eye to the pane
varying vec4 vBN;         // normal; share of it that is white: ceramic print, snow
varying vec4 vBVis;       // how much of the sky can be seen from here (emVisCoeffs)
varying vec3 vBLow;       // light from what hides the sky
varying vec4 vBFront;     // light on the side of the normal, strength of the sun's own image: none in the shade and under a closed sky
varying vec4 vBBack;      // light on the other side, share that goes through
`;
/**
 * Panes without a room behind them: canopies, rails, bus shelters, the sides of footbridges. One short program for every class of device, drawn after everything solid, one sheet per pane, seen
 * from both sides. No refraction, no order among the panes: what is behind is dimmed, and the mirror image of the sky, some dust and a glint of the sun lie on top.
 * Tint of the vertices: 128 clear, down to 0 grey glass, up to 255 printed white. plain: for viewers that hand over plain attributes.
 */
export const CLEAR_VERTEX = (plain: boolean): string => /* glsl */ `
${EM_PARS}
${EM_LENS_VERTEX}
${plain ? 'attribute vec4 em;\n#define fEm ( em * 255.0 )\nvec3 bPosition() { return position; }\nvec3 bNormal() { return normal; }' : DECODE}
${VARYINGS}
void main() {
	vec3 p = bPosition(), n = bNormal(); gl_Position = projectionMatrix * ( viewMatrix * vec4( p, 1.0 ) ); vBV = p - cameraPosition;
	vBVis = emVisCoeffs( p ); float tint = fEm.y / 128.0 - 1.0, sun = emSunFar( p, vec3( 0.0 ) ) * emCloudShadow( p ), glint = ${plain ? '0.0' : 'smoothstep( 0.3, 0.7, uEmSunColor.g / max( uEmSH[ 0 ].g, 1e-3 ) )'}, NL = dot( n, uEmSunDir ), snow = smoothstep( 0.0, 0.25, uEmWeather.z * 1.35 * smoothstep( 0.25, 0.85, abs( n.y ) ) * emOpen( vBVis ) - 0.15 );
	vBN = vec4( n, max( clamp( tint, 0.0, 1.0 ), snow * 0.9 ) ); vBLow = emBounceRadiance( p, vBVis ); vec3 lamp = emLampIrradiance( p ) * 0.5;
	vBFront = vec4( emAmbientIrradiance( p, n, vBVis ) + uEmSunColor * ( max( NL, 0.0 ) * sun ) + lamp, sun * glint ); vBBack = vec4( emAmbientIrradiance( p, - n, vBVis ) + uEmSunColor * ( max( - NL, 0.0 ) * sun ) + lamp, 0.92 * ( 1.0 + 0.9 * min( tint, 0.0 ) ) );
}
`;
export const CLEAR_FRAGMENT = /* glsl */ `
${EM_SHARED}${EM_LENS}${EM_PARS}
${VARYINGS}
${SKY_MIRROR}
uniform highp float uBReach;
void main() {
	highp float d = length( vBV ); vec3 V = vBV / max( d, 1e-4 ), N = normalize( vBN.xyz ); bool front = dot( V, N ) < 0.0; if ( ! front ) N = - N; vec4 here = front ? vBFront : vBBack, there = front ? vBBack : vBFront;
	float F = 0.085 + 0.915 * pow( 1.0 - clamp( - dot( V, N ), 0.0, 1.0 ), 4.3 ), white = vBN.w, through = vBBack.w * ( 1.0 - F ) * ( 1.0 - white ); vec3 R = reflect( V, N );
	vec3 image = mix( vBLow, bSky( R ), smoothstep( 0.05, 0.75, clamp( vBVis.x + dot( vBVis.yzw, R ), 0.0, 1.0 ) + 0.9 * vBVis.x - 0.325 ) );   // a canopy that leans against a house mirrors its wall
	highp float g = max( dot( R, uEmSunDir ), 0.0 ), glint = ( 70.0 * pow( g, 900.0 ) + 0.10 * pow( g, 12.0 ) ) * vBFront.w * F * ( 1.0 - white );
	vec3 c = image * ( F * ( 1.0 - 0.8 * white ) ) + ( here.rgb + 0.4 * there.rgb ) * ( mix( 0.016, 0.70, white ) * 0.31831 ) + uEmSunColor * min( glint, 8.0 );
	float a = 1.0 - through * ( 1.0 - min( glint, 1.0 ) ), near = clamp( 5.0 - 5.0 * d / uBReach, 0.0, 1.0 );   // the last fifth of the way it fades
	gl_FragColor = vec4( emAtmosphere( c / max( a, 0.02 ), vBV + cameraPosition ), a * near );
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}
`;
