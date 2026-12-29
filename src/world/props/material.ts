import * as THREE from 'three';
import { EM_SHARED, G } from '../../render/globals.ts';
import { injectCore } from '../../render/shaderCore.ts';
import type { PropLibrary } from './library.ts';

/** Bits of the material table (tools/props/materials.py). */
export const FLAG = { TINT: 1, ATLAS: 2, NIGHT: 4, FLEX: 8, GLASS: 16, MESH: 32, COAT: 64, DUST: 128, LAMP: 256, LINES: 512, CLOTH: 1024, CUT: 2048, LIVERY: 4096, INSIDE: 8192, BEAM: 16384, CHALK: 32768 };
/** Bits 24–31 of an instance's colour word. */
export const INST = { TILT: 1, VANE: 2, LIGHTS: 4, BRAKE: 8, GROUP: 16, METALLIC: 32, LEFT: 64, RIGHT: 128, /** Something in somebody's hands: neither snow nor rain lies on it. (Both sides at once, which no vehicle signals.) */ HELD: 192 };
/** How far the road rises above the plane of the vehicle 12.5 m and 25 m ahead of its bumper (m), as bits 8–23 to add to those of a mover: the light of its lamps lies on the road. */
export function roadBits(near: number, far: number): number { return ((Math.max(-127, Math.min(127, Math.round(near / 0.02))) & 255) << 8) | ((Math.max(-127, Math.min(127, Math.round(far / 0.04))) & 255) << 16); }

export interface PropUniforms {
  [k: string]: THREE.IUniform; uPropVert: THREE.IUniform<THREE.Texture>; uPropInst: THREE.IUniform<THREE.Texture | null>; uPropMat: THREE.IUniform<THREE.Texture>;
  uPropDetail: THREE.IUniform<THREE.Texture | null>; uPropSigns: THREE.IUniform<THREE.Texture | null>; uPropCars: THREE.IUniform<THREE.Texture | null>;
  /** x size of a pixel at 1 m, y signal clock (s), z strength of coloured lamps: at one brightness in every light, or the eye that has adapted to the dark sees them white. */ uPropView: THREE.IUniform<THREE.Vector4>;
}

/** Strength of the wind at a thing, and how a flag hangs in it: it droops in light wind, ripples run toward the fly. */
const WIND = '#define PROP_WIND ( uEmWind.z * ( 0.55 + 0.45 * sin( uEmTime * 0.7 + prSeed * 40.0 ) ) * ( 1.0 + 0.4 * uEmWind.w * sin( uEmTime * 0.83 + prSeed * 91.0 + 1.6 * sin( uEmTime * 0.31 ) ) ) )\n';
const HANG = 'float l = p.x, dr = mix( 1.25, 0.06, smoothstep( 0.03, 0.65, w ) ), ph = l * 5.2 - uEmTime * ( 3.0 + 7.0 * w ) + p.y * 1.3 + prSeed * 9.0, amp = ( 0.05 + 0.10 * w ) * prX * ( 1.0 + 1.6 * dr ); p.x = l * cos( dr ) * ( 1.0 - 0.25 * dr * prX ); p.y -= l * sin( dr ) * 0.85; p.z += amp * sin( ph );';
/**
 * Reads one corner of the library and one instance; leaves position (world), normal (world) and the material rows. Direct3D prepares every line of it for every program, so each has only what its things need:
 * PROP_CLEAR for what lets the ground show through, PROP_SKIN for vehicles; cloth, lettering and lamps on posts are in the others.
 */
const PULL = /* glsl */ `
uniform highp usampler2D uPropVert; uniform highp usampler2D uPropInst; uniform highp sampler2D uPropMat; uniform vec4 uPropView;
attribute uvec2 aPiece;
vec3 prP, prN, prL; vec4 prA, prB, prC; vec2 prUv; float prAo, prX, prSeed; uint prF, prI; vec3 prTint; int prM;
void propPull() {
	uvec4 v = texelFetch( uPropVert, ivec2( int( ( aPiece.x & 63u ) * 64u + uint( gl_VertexID ) ), int( aPiece.x >> 6u ) ), 0 );
	vec3 p = vec3( ivec3( int( v.x << 16u ) >> 16, int( v.x ) >> 16, int( v.y << 16u ) >> 16 ) ) * 0.001; prL = p; prM = int( ( v.y >> 16u ) & 255u );
	prA = texelFetch( uPropMat, ivec2( prM, 0 ), 0 ); prB = texelFetch( uPropMat, ivec2( prM, 1 ), 0 ); prC = texelFetch( uPropMat, ivec2( prM, 2 ), 0 ); prF = uint( prB.w );
	prAo = float( v.y >> 24u ) / 255.0; uint ex = v.w >> 24u; prX = float( ex ) / 255.0;
	vec3 n = vec3( vec2( float( v.w & 4095u ), float( ( v.w >> 12u ) & 4095u ) ) / 2047.5 - 1.0, 0.0 ); n.z = 1.0 - abs( n.x ) - abs( n.y ); { float t = max( - n.z, 0.0 ); n.x += n.x >= 0.0 ? - t : t; n.y += n.y >= 0.0 ? - t : t; }
	prUv = ( prF & 514u ) != 0u ? vec2( float( v.z & 65535u ), float( v.z >> 16u ) ) / 65535.0 : vec2( ivec2( int( v.z << 16u ) >> 16, int( v.z ) >> 16 ) ) / 1024.0;
	if ( ( aPiece.y & 0x80000000u ) != 0u ) {
		int k = int( aPiece.y & 0xffffu ) * 4; ivec2 at = ivec2( k & 2047, k >> 11 ); vec4 a = uintBitsToFloat( texelFetch( uPropInst, at, 0 ) ), b = uintBitsToFloat( texelFetch( uPropInst, at + ivec2( 1, 0 ), 0 ) ), c = uintBitsToFloat( texelFetch( uPropInst, at + ivec2( 2, 0 ), 0 ) ), d = uintBitsToFloat( texelFetch( uPropInst, at + ivec2( 3, 0 ), 0 ) );
		prI = uint( d.w ); prTint = d.rgb; prSeed = 0.37;
		#ifdef PROP_CLEAR
			if ( ( prF & 16384u ) != 0u ) { float u = prUv.y / 12.5; p.y += 0.02 * u * ( ( 2.0 - u ) * float( int( prI << 16u ) >> 24 ) + ( u - 1.0 ) * float( int( prI << 8u ) >> 24 ) ); } // light on the road follows its rises and dips
		#endif
		vec4 q = vec4( p, 1.0 ); prP = vec3( dot( a, q ), dot( b, q ), dot( c, q ) ); prN = n * mat3( a.xyz, b.xyz, c.xyz );
	} else {
		int k = int( aPiece.y ) * 2; ivec2 at = ivec2( k & 2047, ( k >> 11 ) + 2 ); uvec4 a = texelFetch( uPropInst, at, 0 ), b = texelFetch( uPropInst, at + ivec2( 1, 0 ), 0 ); float h = uintBitsToFloat( a.w );
		vec3 sc = unpackHalf2x16( b.y ).xyy; sc.xz = sc.x < 0.0 ? - sc.xx : sc.xz; prTint = vec3( float( b.z & 255u ), float( ( b.z >> 8u ) & 255u ), float( ( b.z >> 16u ) & 255u ) ) / 255.0; prTint *= prTint; prI = b.z >> 24u; prSeed = float( b.w >> 16u ) / 65535.0; p *= sc; n /= sc;
		#if ! defined( PROP_CLEAR ) && ! defined( PROP_SKIN )
			if ( ( prF & 2u ) != 0u && ex >= 254u ) { vec4 r = texelFetch( uPropMat, ivec2( int( ex == 255u ? b.w & 255u : ( b.w >> 8u ) & 255u ), 3 ), 0 ); prUv = mix( r.xy, r.zw, prUv ); }
			if ( ( prI & 2u ) != 0u ) h = atan( uEmWind.x, - uEmWind.y ) - 1.5708;
			if ( ( prF & 8u ) != 0u ) {
				float w = PROP_WIND;
				if ( ( prI & 2u ) != 0u ) { FLAG_HANG n.x -= amp * 5.2 * cos( ph ) * sign( n.z ); }
				else if ( ( prF & 2u ) != 0u ) { float ph = prL.y * 2.1 - uEmTime * 2.2 + prSeed * 30.0, q = w * sin( clamp( ( prL.y - 1.75 ) / 1.5, 0.0, 1.0 ) * 3.1416 ); p.z += q * ( 0.05 * sin( ph ) + 0.05 ) * smoothstep( 0.0, 0.3, prL.x ); n.y -= q * 0.12 * cos( ph ) * sign( n.z ); }
				else { vec3 q = p * 9.0 + prSeed * 50.0; p += prX * ( 0.1 + w ) * 0.42 * vec3( 1.0, 0.35, 1.0 ) * sin( uEmTime * vec3( 4.1, 5.3, 3.7 ) + vec3( q.x + q.y, q.z, q.z + q.y + 1.5708 ) ); }
			}
			if ( ( prI & 1u ) != 0u ) {
		#elif defined( PROP_CLEAR )
			if ( ( prI & 1u ) != 0u || prC.w == 0.0 && prA.w > 0.99 ) {
		#else
			if ( ( prI & 1u ) != 0u ) {
		#endif
			vec2 sh = unpackSnorm2x16( b.x ); p.y += dot( sh, p.xz ); n.xz -= sh * n.y; }
		mat2 t = mat2( cos( h ), sin( h ), - sin( h ), cos( h ) ); prP = vec3( t * p.xz, p.y ).xzy + uintBitsToFloat( a.xyz ); prN = vec3( t * n.xz, n.y ).xzy;
	}
	prN = normalize( prN );
	#ifdef PROP_CLEAR
		if ( ( prF & 32768u ) != 0u ) prP += ( cameraPosition - prP ) * 0.011; // paint and inlays are flat, the ground under them is not quite: along the line of sight they clear 18 mm of it for somebody who stands
	#else
		vec3 e = cameraPosition - prP; float l = length( e ); if ( ( prF & 522u ) == 0u && ex > 0u ) prP += prN * max( l * uPropView.x * 0.62 - prX * 0.51, 0.0 ); // thin rods never get thinner than a pixel
		#ifndef PROP_SKIN
			if ( ( prF & 2u ) != 0u ) prP += e * min( l * 1.5e-6, 4e-4 ); // lettering lies a millimetre before its board: nearer to the eye by three steps of the depth buffer, so that the two do not flicker from afar
		#endif
	#endif
}
`.replace('FLAG_HANG', () => HANG);
/** The same for shadow maps, which only ask where a corner is: three reads instead of six. */
const PLACE = /* glsl */ `
uniform highp usampler2D uPropVert; uniform highp usampler2D uPropInst; uniform highp sampler2D uPropMat;
attribute uvec2 aPiece;
vec3 propPlace() {
	uint vi = ( aPiece.x & 63u ) * 64u + uint( gl_VertexID ); uvec4 v = texelFetch( uPropVert, ivec2( int( vi ), int( aPiece.x >> 6u ) ), 0 );
	vec3 p = vec3( ivec3( int( v.x << 16u ) >> 16, int( v.x ) >> 16, int( v.y << 16u ) >> 16 ) ) * 0.001;
	vec3 to; if ( ( aPiece.y & 0x80000000u ) != 0u ) { int k = int( aPiece.y & 0xffffu ) * 4; ivec2 at = ivec2( k & 2047, k >> 11 ); vec4 q = vec4( p, 1.0 ); to = vec3( dot( uintBitsToFloat( texelFetch( uPropInst, at, 0 ) ), q ), dot( uintBitsToFloat( texelFetch( uPropInst, at + ivec2( 1, 0 ), 0 ) ), q ), dot( uintBitsToFloat( texelFetch( uPropInst, at + ivec2( 2, 0 ), 0 ) ), q ) ); }
	else { int k = int( aPiece.y ) * 2; ivec2 at = ivec2( k & 2047, ( k >> 11 ) + 2 ); uvec4 a = texelFetch( uPropInst, at, 0 ), b = texelFetch( uPropInst, at + ivec2( 1, 0 ), 0 ); float h = uintBitsToFloat( a.w ); uint i = b.z >> 24u; vec3 sc = unpackHalf2x16( b.y ).xyy; p *= vec3( abs( sc.x ), sc.y, sc.x < 0.0 ? - sc.x : sc.z );
	if ( ( i & 2u ) != 0u ) {
		h = atan( uEmWind.x, - uEmWind.y ) - 1.5708;
		if ( ( uint( texelFetch( uPropMat, ivec2( int( ( v.y >> 16u ) & 255u ), 1 ), 0 ).w ) & 8u ) != 0u ) { float prSeed = float( b.w >> 16u ) / 65535.0, prX = float( v.w >> 24u ) / 255.0, w = PROP_WIND; FLAG_HANG }
	}
	if ( ( i & 1u ) != 0u ) { vec2 sh = unpackSnorm2x16( b.x ); p.y += sh.x * p.x + sh.y * p.z; }
	float cs = cos( h ), sn = sin( h ); to = vec3( cs * p.x - sn * p.z, p.y, sn * p.x + cs * p.z ) + uintBitsToFloat( a.xyz ); }
	return to;
}
`.replace('FLAG_HANG', () => HANG);
const VARY = /* glsl */ `
varying vec4 vPrA; varying vec4 vPrB; varying vec4 vPrC; varying vec4 vPrU; varying vec4 vPrL; varying float vPrB2;
`;
const VERT_NORMAL = /* glsl */ `
	propPull(); vec3 objectNormal = prN;
`;
const VERT_POS = /* glsl */ `
	vec3 transformed = prP; vPrA = prA; vPrB = vec4( prB.xyz, prAo ); vPrC = prC; vPrU = vec4( prUv, prUv.x, 1.0 - prUv.y ); vPrL = vec4( prL, float( prF ) ); vPrB2 = 0.0; // KTX2 rows start at the top
	#ifdef PROP_CLEAR
		if ( ( aPiece.y & 0x80000000u ) != 0u || ( prI & 192u ) == 192u ) vPrB2 = 1.0; // whoever drives has wiped the panes, and nothing lies on what one holds
		if ( ( prF & 16384u ) != 0u && ( ( prI & 4u ) == 0u || uEmNight < 0.04 ) ) transformed = vec3( 0.0, - 9e3, 0.0 ); // lamps are off: a quad without area
	#else
		if ( ( prF & 257u ) == 257u ) vPrC.rgb *= prTint; // a lamp whose strength the game sets
		if ( ( prF & 1u ) != 0u ) { vPrA.rgb *= prTint; vPrB2 = ( prI & 32u ) != 0u ? 0.55 : 0.0; }
		if ( prM == PROP_CABIN || prM == PROP_CABINTAN || prM == PROP_CABINSKIN || ( prI & 192u ) == 192u ) vPrB2 = - 1.0; // behind closed windows, or held by somebody
		float night = uEmNight, lamps = ( prI & 4u ) != 0u ? 1.0 : 0.0, brake = ( prI & 8u ) != 0u ? 1.0 : 0.25 * lamps, on = ( prF & 258u ) != 0u ? 1.0 : 0.0; // letters and screens as the table says, all else dark
		if ( prM == PROP_TAIL || prM == PROP_TAILBAR ) on = brake * ( 1.0 - 0.72 * night ); else if ( prM == PROP_HEAD ) on = lamps * ( 0.35 + 0.65 * night );
		#ifndef PROP_SKIN
			else if ( ( prF & 4u ) != 0u ) on = night * ( prC.r < 0.05 * prC.b ? uPropView.z : 1.0 );
			else if ( prM >= PROP_LENS && prM < PROP_LENS + 3 ) { float t = mod( uPropView.y + ( ( prI & 16u ) != 0u ? 30.0 : 0.0 ), 60.0 ); on = int( t < 25.0 ? 2.0 : t < 29.0 ? 1.0 : 0.0 ) == prM - PROP_LENS ? uPropView.z : 0.0; } // coloured light keeps its colour, day and night; the clock is that of the traffic: 0 red, 1 amber, 2 green
		#endif
		vPrC.w *= on;
		if ( ( prF & 512u ) != 0u ) vPrC = vec4( brake, lamps * ( 0.35 + 0.65 * night ), prN.y, ( ( prI & 64u ) != 0u ? - 1.0 : ( prI & 128u ) != 0u ? 1.0 : 0.0 ) * ( fract( uEmTime * 1.4 + float( aPiece.y & 0xffffu ) * 0.173 ) < 0.5 ? 1.0 : 0.5 ) ); // w: which side signals, 1 lit and 0.5 dark
		#ifndef PROP_SKIN
			else if ( ( prF & 8192u ) != 0u ) vPrC = vec4( vPrA.rgb * vec3( 1.0, 0.92, 0.80 ), night * ( 0.02 + 0.15 * lamps ) * ( 0.68 + 0.32 * prN.y ) * ( 0.15 + 0.85 * prAo ) ); // cabin: the light of its own lamps
		#endif
	#endif
`;

const FRAG = /* glsl */ `
#if defined( PROP_SKIN ) || defined( PROP_LITE )
uniform highp sampler2DArray uPropCars;
#endif
#ifndef PROP_SKIN
uniform highp sampler2D uPropSigns;
#endif
uniform highp sampler2DArray uPropDetail; float prSpec = 1.0; vec3 prKind = vec3( -1.0 ), prGlow = vec3( 0.0 );
/** What a glossy skin mirrors at eye level: ground, then a ragged dark skyline of trees and houses, then the real sky. This line running along the doors is what makes a car look like a car. */
vec3 propMirror( vec3 sky, vec3 r, float rough, vec3 wp, vec4 vis ) {
	float w = 0.018 + rough * 0.5, line = 0.35 - 0.30 * saturate( vis.x + vis.z );
	#ifdef PROP_LITE
		line += 0.08;
	#else
		line += 0.08 + 0.055 * sin( r.x * 7.0 + 1.7 * sin( r.z * 4.0 ) ) + 0.025 * sin( r.z * 23.0 + r.x * 17.0 );
	#endif
	vec3 light = 0.9425 * uEmGroundSun + 1.885 * uEmGroundSky;
	return mix( mix( mix( emBounceAlbedo( wp ), vec3( 0.12 ), 0.5 ) * ( light * 0.31831 + 0.35 * uEmGroundSun ), vec3( 0.040, 0.0464, 0.0288 ) * light, smoothstep( - 0.03 - w, 0.015 + w, r.y ) ), sky, smoothstep( line - w, line + w, r.y ) );
}
mat3 propFrame( vec3 a, vec3 b, vec3 n, vec2 c, vec2 d ) { vec3 q = cross( b, n ), r = cross( n, a ), t = q * c.x + r * d.x, s = q * c.y + r * d.y; float m = max( dot( t, t ), dot( s, s ) ); m = m == 0.0 ? 0.0 : inversesqrt( m ); return mat3( t * m, s * m, n ); }
`;
const FRAG_COLOR = /* glsl */ `
	uint prF = uint( vPrL.w + 0.5 ); vec2 prUx = dFdx( vPrU.xy ), prUy = dFdy( vPrU.xy ); vec3 prLw = fwidth( vPrL.xyz );
	#ifdef PROP_CLEAR
	vec2 prAt = ( prF & 32768u ) != 0u ? vPrL.xz * 240.0 : ( prF & 16384u ) != 0u ? ( cameraPosition - vViewPosition * mat3( viewMatrix ) ).xz * 47.0 : vPrU.xy * vec2( 2.3, 0.8 ) + 3.0; float prNoise = emNoise( prAt ); // one noise for all: grain of paving, road in the light of a car, faded cloth
	diffuseColor = vec4( vPrA.rgb, 1.0 );
	#else
	vec4 prD = texture( uPropDetail, vec3( vPrU.xy * vPrB.z, max( vPrB.y, 0.0 ) ) ); if ( vPrB.y < -0.5 ) prD = vec4( 0.5 );
	#ifdef PROP_SKIN
	const float prInk = 0.0;
	#else
	vec2 prT = ( abs( prUx ) + abs( prUy ) ) * vec2( 164.0, 82.0 ); // change of the distance field from pixel to pixel, had it no letters: where they are smaller than a pixel they turn grey instead of flickering
	float prSd = texture( uPropSigns, vPrU.zw ).r, prFw = clamp( max( fwidth( prSd ), max( prT.x, prT.y ) ), 0.004, 1.0 ), prInk = mix( clamp( ( prSd - 0.5 + min( prFw * 0.3, 0.07 ) ) / prFw + 0.5, 0.0, 1.0 ), prSd * sqrt( prSd ), smoothstep( 0.25, 0.75, prFw ) ) * float( ( prF >> 1u ) & 1u ); // from afar: the share of ink that belongs to a mean distance (fitted to the atlas)
	#endif
	diffuseColor.rgb = clamp( mix( vPrA.rgb, vPrC.rgb, prInk ), 0.0, 1.0 ) * prD.r * 2.0; diffuseColor.a = 1.0;
	#ifndef PROP_SKIN
	if ( ( prF & 4u ) != 0u ) diffuseColor.rgb *= 0.62 + 0.38 * smoothstep( 0.15, 0.95, 1.0 - abs( dot( normalize( vNormal ), normalize( vViewPosition ) ) ) ); // prismatic glass: greyer where one looks through it
	#endif
	float prDust = float( ( prF >> 7u ) & 1u ) * smoothstep( 0.42, 0.0, vPrL.y );
	#ifdef PROP_LITE
		prDust *= 0.6;
	#else
		prDust *= 0.35 + 0.65 * emNoise( vPrL.xz * 9.0 + vPrL.y * 6.0 );
	#endif
	diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.21, 0.17, 0.13 ), prDust * 0.42 );
	#endif
`;
const FRAG_ROUGH = /* glsl */ `
	#ifdef PROP_CLEAR
	float roughnessFactor = clamp( vPrA.a, 0.04, 1.0 );
	#else
	float roughnessFactor = clamp( ( prKind.x >= 0.0 ? prKind.x : vPrA.a ) + ( prD.a - 0.5 ) * 2.0 * ( 1.0 - 0.5 * vPrA.a ) + prDust * 0.3, 0.04, 1.0 );
	#endif
`;
const FRAG_NORMAL = /* glsl */ `
	vec3 prVx = dFdx( vViewPosition ), prVy = dFdy( vViewPosition );
	if ( vPrB.y > -0.5 ) { vec3 t = vec3( prD.gb * 2.0 - 1.0, 0.0 ); t.z = sqrt( max( 0.0, 1.0 - dot( t.xy, t.xy ) ) ); normal = normalize( propFrame( - prVx, - prVy, normal, prUx, prUy ) * t ); }
`;
const FRAG_GLOW = /* glsl */ `
	#include <emissivemap_fragment>
	if ( ( prF & 512u ) != 0u ) totalEmissiveRadiance += prGlow; else totalEmissiveRadiance += vPrC.rgb * vPrC.w * ( ( prF & 2u ) != 0u ? prInk : 1.0 ) * ( 0.55 + 0.45 * abs( dot( normal, normalize( vViewPosition ) ) ) );
`;
/** Cloth with the sun behind it glows in its own colour, parasols from below and flags: the shadow map is asked on the side where the light arrives, and the light of the surroundings is taken for a surface that is turned a little toward both sides. */
const FRAG_SUN = /* glsl */ `
	vec3 prFrom = emWorldPos, prLift = emGeoN; float prBack = 0.0, prTurn = 1.0;
	if ( ( prF & 1024u ) != 0u ) { prBack = saturate( - dot( emN, uEmSunDir ) ); prTurn = 0.6129; if ( prBack > 0.0 ) { prFrom += uEmSunDir * 0.2; prLift = vec3( 0.0 ); } }
	#define emSunShadow( a, b ) emSunShadow( prFrom, prLift )
	#include <lights_fragment_begin>
	#undef emSunShadow
`;
const FRAG_ROUND = /* glsl */ `
	#define emAmbientIrradiance( a, b, c ) emAmbientIrradiance( a, prTurn * b, c )
	#include <lights_fragment_maps>
	#undef emAmbientIrradiance
	irradiance *= prTurn < 1.0 ? 1.24 : 1.0;
`;
const FRAG_AO = /* glsl */ `
	#include <aomap_fragment>
	#if defined( PROP_CLOTH ) && NUM_DIR_LIGHTS > 0
	reflectedLight.directDiffuse += uEmSunColor * ( emSun * prBack * 0.36 * RECIPROCAL_PI ) * diffuseColor.rgb;
	#endif
	{ float o = clamp( vPrB.w, 0.0, 1.0 ); reflectedLight.indirectDiffuse *= o; float d = saturate( dot( normal, normalize( vViewPosition ) ) ); reflectedLight.indirectSpecular *= saturate( pow( d + o, exp2( - 16.0 * roughnessFactor - 1.0 ) ) - 1.0 + o ); reflectedLight.directSpecular *= smoothstep( 0.0, 0.35, o ); }
`;

/** The pool of light in front of a car at night, added to the road without a light source (tools/props/build_lib.py beam_quad): the last word about its pixels, for a way out in the middle costs the compiler a second copy of all that follows. */
const FRAG_BEAM = /* glsl */ `
	if ( ( prF & 16384u ) != 0u ) {
		float a = vPrU.y, x = vPrU.x, w = 0.42 + 0.17 * a, k = exp( - ( x - 0.62 ) * ( x - 0.62 ) / ( w * w ) ) + exp( - ( x + 0.62 ) * ( x + 0.62 ) / ( w * w ) );
		k *= 0.5 * smoothstep( 0.2, 2.4, a ) / ( 1.0 + a * a / 90.0 ) * ( 1.0 - smoothstep( 15.0, 26.0, a ) ) * ( 1.0 - smoothstep( 0.7, 1.0, abs( x ) / ( 1.63 + 0.245 * a ) ) ) * ( 1.0 + ( 0.5 * prNoise - 0.25 ) / ( 1.0 + dot( vViewPosition, vViewPosition ) * 0.01 ) );
		outgoingLight = vec3( 0.0225, 0.0210, 0.0185 ) * k * uEmNight; diffuseColor.a = 0.0;
	}
`;

/** Chain-link, nets, glass, chalk and paint on the paving, and the soft patch under each prop: everything that lets the ground show through. */
const FRAG_THIN = /* glsl */ `
	if ( ( prF & 32u ) != 0u ) { // woven mesh: coverage of the wires, right at every distance
		bool cloth = vPrA.a > 0.95, link = cloth || vPrA.a < 0.7; mat2 m = link ? mat2( 13.3333, 13.3333, 13.3333, - 13.3333 ) : mat2( 9.0909, 0.0, 0.0, 9.0909 ); vec2 f = abs( fract( m * vPrU.xy ) - 0.5 ), w = abs( m * prUx ) + abs( m * prUy ), t = vec2( link ? 0.05 : 0.035 );
		vec2 c = clamp( ( t + w * 0.5 - f ) / max( w, 1e-4 ), 0.0, 1.0 ) * min( vec2( 1.0 ), t * 2.0 / max( w, 1e-4 ) + step( w, t * 2.0 ) ); c = mix( c, t * 2.0, smoothstep( 0.3, 0.9, w ) ); prSpec = diffuseColor.a = 1.0 - ( 1.0 - c.x ) * ( 1.0 - c.y );
		if ( cloth ) { diffuseColor.rgb *= mix( 0.6 + 0.8 * prNoise, 0.7, prSpec ); diffuseColor.a = mix( 0.85, 1.0, prSpec ); } // a windscreen behind the mesh, faded in patches, lets a little through
	}
	if ( ( prF & 64u ) != 0u ) { // glass; the coverage and the tint of the panes of a vehicle lie in its maps
		float car = float( ( prF >> 9u ) & 1u ); vec2 x = vec2( prUx.x, - prUx.y ), y = vec2( prUy.x, - prUy.y ); prSpec = mix( 1.0, clamp( 0.5 - ( textureGrad( uPropCars, vec3( vPrU.zw, 0.0 ), x, y ).r - 0.50196 ) * 0.0502 / clamp( length( prLw ) * 0.62, 2e-4, 0.035 ), 0.0, 1.0 ), car ); float tone = car * textureGrad( uPropCars, vec3( vPrU.zw, 1.0 ), x, y ).a;
		diffuseColor.a = mix( mix( 0.46, 0.88, smoothstep( 0.10, 0.20, tone ) ), 0.95, pow( 1.0 - saturate( dot( normal, normalize( vViewPosition ) ) ), 3.0 ) ) * prSpec;
	}
	if ( ( prF & 32768u ) != 0u ) { // a mark on the paving: x = -1 to 1 across the stroke; vPrB.z = how much of the grain of the paving stays free of it
		float k = vPrB.z, g = mix( 0.62 * prNoise + 0.38 * emNoise( vPrL.xz * 63.0 + 5.0 ), 0.5, smoothstep( 0.002, 0.010, max( prLw.x, prLw.z ) ) );
		diffuseColor.a = ( 1.0 - smoothstep( 1.0 - 0.55 * k, 1.02, abs( vPrU.x ) + ( g - 0.5 ) * 0.9 * k ) ) * mix( 1.0, smoothstep( 0.30, 0.62, g ), k ); prSpec = diffuseColor.a;
	}
	if ( ( prF & 49248u ) == 0u ) { // how much of the sky a thing hides from the ground, tools/props/build_lib.py contact()
		vec2 hs = abs( vPrU.xy ), e = abs( vPrL.xz ) - hs; float s = length( max( e, 0.0 ) ) + min( max( e.x, e.y ), 0.0 ), c = sqrt( hs.x * hs.y ), h = s > 0.0 ? 1.0 : vPrU.x < 0.0 ? 0.42 : 0.2, o = 0.5 - 0.5 * s / sqrt( s * s + h * h );
		if ( s > 0.0 ) o *= 0.63662 * atan( c, s ) * ( 1.0 - smoothstep( 0.55, 1.0, s / clamp( 2.2 * c, 0.25, 1.0 ) ) ); diffuseColor = vec4( vec3( 0.5 ), o * vPrB.w ); prSpec = 0.0;
	}
`;
const FRAG_THIN_OUT = /* glsl */ `
	outgoingLight = ( totalDiffuse + totalEmissiveRadiance ) * diffuseColor.a + totalSpecular * prSpec;
	if ( ( prF & 32880u ) == 16u ) { // the patch takes away light of the sky, never that of the sun
		outgoingLight = vec3( 0.0 );
		#if defined( PROP_LITE ) && NUM_DIR_LIGHTS > 0
			diffuseColor.a *= mix( 0.9, 0.24, smoothstep( 0.02, 0.3, uEmSunDir.y ) * ( 1.0 - 0.8 * uEmNight ) * emSun );
		#else
			const vec3 y = vec3( 0.25, 0.65, 0.10 ); float i = dot( reflectedLight.indirectDiffuse, y ) / max( vPrB.w, 0.02 ); diffuseColor.a *= i / max( i + dot( reflectedLight.directDiffuse, y ), 1e-6 );
		#endif
	}
`;
const FRAG_THIN_FOG = /* glsl */ `
	#ifdef EM_CORE
		{ vec3 a = emAtmosphere( vec3( 0.0 ), emWorldPos ); gl_FragColor.rgb = emAtmosphere( gl_FragColor.rgb, emWorldPos ) - a * ( 1.0 - gl_FragColor.a ); }
	#endif
`;

export function propUniforms(lib: PropLibrary): PropUniforms {
  return { uPropVert: { value: lib.vert }, uPropInst: { value: null }, uPropMat: { value: lib.mat }, uPropDetail: { value: null }, uPropSigns: { value: null }, uPropCars: { value: null }, uPropView: { value: new THREE.Vector4(0.0016, 0, 0, 0) } };
}

type Shader = THREE.WebGLProgramParametersWithUniforms;
function swap(s: string, from: string, to: string): string { if (!s.includes(from)) throw new Error(`props: "${from}" missing from the three.js shader`); return s.replace(from, to); }

/** Vehicle skin from its maps (tools/props/carmaps.py): windows, lamps, black trim, panel gaps, amber and bright parts stay crisp at every distance and level of detail. prKind = roughness, metalness, clear coat. */
const FRAG_SKIN = /* glsl */ `
	if ( ( prF & 32u ) != 0u ) { // wheel from afar: arms and holes drawn on a plain disc, tools/props/vehicles.py wheel()
		float s = floor( vPrU.x * 0.25 + 0.5 ), w = max( length( abs( prUx ) + abs( prUy ) ) * 0.7, 1e-3 ), k = s > 4.5 ? 0.628318 : s == 2.0 ? 1.047197 : 1.256637; vec3 c = s < 0.5 ? vec3( 0.166, 0.085, 0.025 ) : s < 1.5 ? vec3( 0.0, 0.20, 0.055 ) : s < 2.5 ? vec3( 0.0, 0.18, 0.0 ) : s < 3.5 ? vec3( 0.70, 0.075, 0.0 ) : vec3( 0.755, 0.095, 0.0 );
		vec2 q = vec2( vPrU.x - 4.0 * s, vPrU.y ); float r = length( q ), a = abs( fract( atan( q.y, q.x ) / k + 0.5 ) - 0.5 ) * k; q = r * vec2( cos( a ), sin( a ) );
		float d = s < 2.5 ? abs( q.y - r * c.x ) - c.y + r * c.z : s == 4.0 ? - max( q.y - 0.035, abs( r - 0.63 ) - 0.21 ) : c.y - length( q - vec2( c.x, 0.0 ) ); d = min( d, min( r - 0.27, 0.90 - r ) );
		float m = mix( clamp( 0.5 - d / w, 0.0, 1.0 ), 0.55, smoothstep( 0.12, 0.45, w ) ); diffuseColor.rgb *= mix( 0.05, 0.64, m ); prKind = vec3( mix( 0.8, vPrA.a + 0.06, m ), vPrB.x * m, 0.0 );
	}
	#ifdef PROP_LITE
	if ( ( prF & 512u ) != 0u ) // among the few pixels of all things that are no vehicle the maps are worth a branch
	#endif
	{
		vec2 x = vec2( prUx.x, - prUx.y ), y = vec2( prUy.x, - prUy.y ); vec4 a = textureGrad( uPropCars, vec3( vPrU.zw, 0.0 ), x, y ), b = textureGrad( uPropCars, vec3( vPrU.zw, 1.0 ), x, y ); float w = clamp( length( prLw ) * 0.62, 2e-4, 0.035 );
		vec4 c = clamp( 0.5 - ( a - 0.50196 ) * 0.0502 / w, 0.0, 1.0 ); float t = b.a * smoothstep( 0.008, 0.016, ( a.r - 0.50196 ) * 0.0502 ); // coverage of glass, lamp, black, bright metal; map range +-2.5 cm; the tone inside a pane is its tint
		#ifndef PROP_LITE
			if ( ( prF & 2560u ) == 2560u && c.x > 0.5 ) discard; // the closest models only; without this word a telephone can leave out hidden pixels early
		#endif
		if ( ( prF & 8704u ) == 8704u ) prGlow = diffuseColor.rgb * vec3( 1.0, 0.92, 0.80 ) * uEmNight * ( 0.02 + 0.15 * vPrC.y ) * ( 0.68 + 0.32 * vPrC.z ) * ( 0.15 + 0.85 * vPrB.w );
		if ( ( prF & 576u ) == 576u ) {
			vec2 g = abs( b.rg - 0.50196 ) * 0.0502, l = clamp( 0.5 - ( abs( vPrL.yy - vec2( 1.15, 0.425 ) ) - vec2( 0.019, 0.013 ) ) / w, 0.0, 1.0 ); float bus = float( ( prF >> 12u ) & 1u ), gd = min( g.x, g.y ), gap = clamp( ( 0.0028 + 0.5 * w - gd ) / w, 0.0, 1.0 ) * min( 1.0, 0.0075 / w ) * step( gd, 0.022 ), shine = 1.0 - smoothstep( 0.025, 0.06, t ), rear = step( 0.0, vPrL.z ), on = mix( vPrC.y, vPrC.x, rear ), am = clamp( 0.5 - ( b.b - 0.50196 ) * 0.0502 / w, 0.0, 1.0 ), turn = step( 0.01, vPrL.x * vPrC.w ) * step( vPrL.y, 2.5 ), lit = step( 0.75, abs( vPrC.w ) );
			vec3 col = mix( mix( mix( diffuseColor.rgb, vec3( 0.0105, 0.0175, 0.118 ), bus * clamp( 0.5 - ( vPrL.y - 1.14 ) / w, 0.0, 1.0 ) ), vec3( 0.62, 0.32, 0.018 ), bus * max( l.x, l.y ) ), vec3( 0.0105, 0.0175, 0.118 ), bus * clamp( 0.5 - ( abs( vPrL.y - 2.475 ) - 0.017 ) / w, 0.0, 1.0 ) ); // shuttle: white, blue, gold lines
			col = mix( col, vec3( 0.005 ), gap * 0.93 ); prKind = vec3( vPrA.a, max( vPrB2, 0.0 ), 1.0 - gap );
			col = mix( col, vec3( 0.005 + 0.31 * t * t ), c.z ); prKind = mix( prKind, vec3( mix( 0.55, 0.2, shine ), 0.0, shine ), c.z ); // tone 0 = glossy window surround, more = plastic, then bright bars
			col = mix( col, vec3( 0.62 ), c.w ); prKind = mix( prKind, vec3( 0.16, 1.0, 0.0 ), c.w );
			vec3 lens = mix( mix( vec3( 0.015, 0.016, 0.018 ), vec3( 0.62, 0.64, 0.67 ), t ), vec3( 0.30, 0.005, 0.007 ) * ( 0.10 + 1.15 * t ), rear ); lens = mix( lens, vec3( 0.55, 0.17, 0.012 ), am ); on = mix( on, mix( vPrC.y * 0.3, 1.0, lit ), turn * rear * ( 1.0 - bus ) ); // cars wink with the red lamp, the bus has amber ones
			col = mix( col, lens, c.y ); prKind = mix( prKind, vec3( 0.10, 0.35 * t * ( 1.0 - rear ), 1.0 ), c.y ); prGlow = c.y * mix( on * t * t * mix( vec3( 14.0, 12.4, 10.6 ), vec3( 5.0, 0.13, 0.045 ) * ( 1.0 - 0.72 * uEmNight ), rear ), max( vPrC.y * 0.14, turn * lit ) * vec3( 4.6, 0.95, 0.01 ) * ( 1.0 - 0.6 * uEmNight ), am );
			diffuseColor.rgb = mix( col, vec3( 0.010, 0.012, 0.012 ), c.x ); prKind = mix( prKind, vec3( 0.06, 0.0, 1.0 ), c.x );
			prGlow += bus * c.x * step( 0.01, vPrC.y ) * uEmNight * vec3( 1.0, 0.92, 0.80 ) * mix( 0.012 + 0.022 * smoothstep( 0.30, 0.34, abs( fract( vPrL.z * 1.28 ) - 0.5 ) ), 0.075, smoothstep( 1.60, 2.15, vPrL.y ) ) * mix( 0.12, 1.0, smoothstep( - 5.25, - 4.95, vPrL.z ) ); // a shuttle at night: lit ceiling, dark backs of the seats
		}
	}
`;
/** Without a clear coat the paint itself is as smooth as the varnish on it. */
const FRAG_VARNISH = 'if ( prKind.x >= 0.0 ) prKind.x = mix( prKind.x, 0.14, prKind.z * 0.75 );\n';
const FRAG_COAT = /* glsl */ `
	#include <lights_physical_fragment>
	{ float ct = ( prKind.x >= 0.0 ? prKind.z : float( ( prF >> 6u ) & 1u ) ) * ( 1.0 - 0.7 * prDust ), k = 1.0 - 0.9 * ct * ( 1.0 - metalnessFactor ); material.clearcoat *= ct; material.specularColor *= k; material.specularColorBlended *= k; material.specularF90 *= k; } // under a clear coat the pigment itself hardly reflects
`;
/** After the light of the surroundings. */
const FRAG_MIRROR = 'if ( material.roughness < 0.35 && prKind.x >= PROP_GLOSS ) radiance = propMirror( iblRadiance, reflect( normalize( emWorldPos - cameraPosition ), emN ), material.roughness, emWorldPos, emVisC );\n';
/** Under a clear coat: the sky is read once, for the coat where there is one and for the bare surface elsewhere. What the pigment under the coat mirrors is blurred, the light of the surroundings stands for it. */
const FRAG_LACQUER = /* glsl */ `
	float prCoat = material.clearcoat; vec3 prSky = getIBLRadiance( geometryViewDir, geometryNormal, mix( material.roughness, material.clearcoatRoughness, prCoat ) );
	#define getIBLRadiance( v, n, r ) prSky
	#include <lights_fragment_maps>
	#undef getIBLRadiance
	if ( prCoat > 0.0 || material.roughness < 0.35 ) clearcoatRadiance = propMirror( mix( iblRadiance, prSky, prCoat ), reflect( normalize( emWorldPos - cameraPosition ), emN ), mix( material.roughness, 0.02, prCoat ), emWorldPos, emVisC );
	radiance = mix( material.roughness < 0.35 ? clearcoatRadiance : radiance, max( irradiance - emLampE, 0.0 ) * RECIPROCAL_PI, prCoat );
`;

/** The soft patch under a thing lies on ground that is never quite flat: it is tested as if it were a little nearer to the eye. */
const VERT_SHADE = /* glsl */ `
	#include <project_vertex>
	if ( ( prF & 112u ) == 16u ) { float l = length( mvPosition.xyz ); vec4 q = projectionMatrix * vec4( mvPosition.xyz * ( 1.0 - ( prF == 16u ? min( 0.45, 0.02 + 0.035 * l ) / l : ( prF & 32768u ) != 0u ? ( 0.02 + 0.016 * l ) / l : 0.06 ) ), 1.0 ); gl_Position.z = q.z / q.w * gl_Position.w; }
`;
function vertex(shader: Shader, u: PropUniforms, lib: PropLibrary, only: string): void {
  Object.assign(shader.uniforms, G, u); const id = (n: string) => lib.mats.indexOf(n);
  let v = `${only}#define PROP_LENS ${id('lensred')}\n#define PROP_TAIL ${id('taillamp')}\n#define PROP_HEAD ${id('headlamp')}\n#define PROP_TAILBAR ${id('tailbar')}\n#define PROP_CABIN ${id('cabin')}\n#define PROP_CABINTAN ${id('cabintan')}\n#define PROP_CABINSKIN ${id('cabinskin')}\n` + shader.vertexShader; v = swap(v, '#include <common>', '#include <common>\n' + EM_SHARED + WIND + PULL + VARY);
  v = swap(v, '#include <beginnormal_vertex>', VERT_NORMAL); v = swap(v, '#include <begin_vertex>', VERT_POS); shader.vertexShader = v;
}
/**
 * Instances already carry world positions, so the draw objects stay at the origin with identity matrices.
 * solid, vehicle, thin: from `medium` upwards. lite: everything solid, vehicles too, in one call; film: everything that lets the ground show through. Both for the small tiers.
 */
export function propMaterial(lib: PropLibrary, u: PropUniforms, kind: 'solid' | 'thin' | 'vehicle' | 'lite' | 'film'): THREE.MeshStandardMaterial {
  const m = kind === 'vehicle' ? new THREE.MeshPhysicalMaterial({ roughness: 1, metalness: 1, clearcoat: 1, clearcoatRoughness: 0.03 }) : new THREE.MeshStandardMaterial({ roughness: 1, metalness: 1 }); m.name = `props-${kind}`;
  const clear = kind === 'thin' || kind === 'film', small = kind === 'lite' || kind === 'film', skin = kind !== 'solid', cloth = kind === 'solid' || kind === 'lite'; if (clear) { m.transparent = true; m.depthWrite = false; m.premultipliedAlpha = true; }
  // Cars and bicycles take their snow along. Neither rain nor snow falls into a cabin, and hardly any where the thing itself hides the sky.
  const out = '( 1.0 - float( ( prF >> 13u ) & 1u ) )' + (clear ? '' : ' * step( - 0.5, vPrB2 )'); m.userData.em = { wet: out, snow: `${out} * smoothstep( 0.12, 0.45, vPrB.w )${clear ? ' * ( 1.0 - vPrB2 )' : ''}`, snowAt: 'vPrL.xyz' };
  m.onBeforeCompile = (s) => {
    injectCore(s, m); vertex(s, u, lib, clear ? '#define PROP_CLEAR\n' : kind === 'vehicle' ? '#define PROP_SKIN\n' : ''); if (clear) s.vertexShader = swap(s.vertexShader, '#include <project_vertex>', VERT_SHADE); if (kind !== 'lite') delete s.uniforms[skin ? 'uPropSigns' : 'uPropCars'];
    let f = (kind === 'lite' ? '' : skin ? '#define PROP_SKIN\n' : '') + (small ? '#define PROP_LITE\n' : '') + (clear ? '#define PROP_CLEAR\n' : '') + (cloth ? '#define PROP_CLOTH\n' : '') + `#define PROP_GLOSS ${kind === 'lite' ? '0.0' : '- 2.0'}\n` + s.fragmentShader; f = swap(f, '#include <clipping_planes_pars_fragment>', '#include <clipping_planes_pars_fragment>\n' + VARY + FRAG);
    f = swap(f, '#include <color_fragment>', FRAG_COLOR + (skin && !clear ? FRAG_SKIN : '') + (kind === 'lite' ? FRAG_VARNISH : '')); f = swap(f, '#include <roughnessmap_fragment>', FRAG_ROUGH); f = swap(f, '#include <metalnessmap_fragment>', clear ? 'float metalnessFactor = vPrB.x;' : 'float metalnessFactor = ( prKind.x >= 0.0 ? prKind.y : vPrB.x ) * ( 1.0 - prInk ) * ( 1.0 - prDust );'); f = swap(f, '#include <aomap_fragment>', FRAG_AO);
    f = swap(f, '#include <normal_fragment_maps>', clear ? FRAG_THIN : kind === 'solid' ? FRAG_NORMAL : ''); if (!clear) f = swap(f, '#include <emissivemap_fragment>', FRAG_GLOW); if (cloth) f = swap(f, '#include <lights_fragment_begin>', FRAG_SUN);
    f = swap(f, '#include <lights_fragment_maps>', kind === 'vehicle' ? FRAG_LACQUER : (cloth ? FRAG_ROUND : '#include <lights_fragment_maps>\n') + (skin ? FRAG_MIRROR : '')); if (kind === 'vehicle') f = swap(f, '#include <lights_physical_fragment>', FRAG_COAT);
    if (clear) { f = swap(f, '#include <opaque_fragment>', FRAG_THIN_OUT + FRAG_BEAM + '#include <opaque_fragment>'); f = swap(f, '#include <fog_fragment>', FRAG_THIN_FOG); f = swap(f, '#include <premultiplied_alpha_fragment>', ''); }
    s.fragmentShader = f;
  };
  m.customProgramCacheKey = () => `props-${kind}-${THREE.Material.prototype.customProgramCacheKey.call(new THREE.MeshStandardMaterial())}`; return m;
}
export function propDepth(lib: PropLibrary, u: PropUniforms): THREE.MeshDepthMaterial {
  const m = new THREE.MeshDepthMaterial(); m.name = 'props-depth';
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, G, u); let v = s.vertexShader; v = swap(v, '#include <common>', '#include <common>\n' + EM_SHARED + WIND + PLACE); v = swap(v, '#include <begin_vertex>', 'vec3 transformed = propPlace();'); s.vertexShader = v;
  };
  m.customProgramCacheKey = () => 'props-depth'; return m;
}
