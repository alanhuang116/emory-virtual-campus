import * as THREE from 'three';
import { G } from '../../render/globals.ts';
import { injectCore } from '../../render/shaderCore.ts';
import type { PropLibrary } from './library.ts';

/** Bits of the material table (tools/props/materials.py). */
export const FLAG = { TINT: 1, ATLAS: 2, NIGHT: 4, FLEX: 8, GLASS: 16, MESH: 32, COAT: 64, DUST: 128, LAMP: 256, LINES: 512, CLOTH: 1024, CUT: 2048, LIVERY: 4096, INSIDE: 8192 };
/** Bits 24–31 of an instance's colour word. */
export const INST = { TILT: 1, VANE: 2, LIGHTS: 4, BRAKE: 8, GROUP: 16, METALLIC: 32 };

export interface PropUniforms {
  [k: string]: THREE.IUniform; uPropVert: THREE.IUniform<THREE.Texture>; uPropInst: THREE.IUniform<THREE.Texture | null>; uPropMat: THREE.IUniform<THREE.Texture>;
  uPropDetail: THREE.IUniform<THREE.Texture | null>; uPropSigns: THREE.IUniform<THREE.Texture | null>; uPropCars: THREE.IUniform<THREE.Texture | null>;
  /** x size of a pixel at 1 m, y signal clock (s). */ uPropView: THREE.IUniform<THREE.Vector4>;
}

/** Reads one corner of the library and one instance; leaves position (world), normal (world) and the material rows. */
const PULL = /* glsl */ `
uniform highp usampler2D uPropVert; uniform highp usampler2D uPropInst; uniform highp sampler2D uPropMat; uniform vec4 uPropView;
attribute uvec2 aPiece;
vec3 prP, prN, prL; vec4 prA, prB, prC; vec2 prUv; float prAo, prX; uint prF, prI; vec3 prTint; vec4 prRect; float prSeed;
void propPull() {
	uint vi = ( aPiece.x & 63u ) * 64u + uint( gl_VertexID ); uvec4 v = texelFetch( uPropVert, ivec2( int( vi ), int( aPiece.x >> 6u ) ), 0 );
	vec3 p = vec3( ivec3( int( v.x << 16u ) >> 16, int( v.x ) >> 16, int( v.y << 16u ) >> 16 ) ) * 0.001; int m = int( ( v.y >> 16u ) & 255u );
	prA = texelFetch( uPropMat, ivec2( m, 0 ), 0 ); prB = texelFetch( uPropMat, ivec2( m, 1 ), 0 ); prC = texelFetch( uPropMat, ivec2( m, 2 ), 0 ); prF = uint( prB.w );
	prAo = float( v.y >> 24u ) / 255.0; uint ex = v.w >> 24u; prX = float( ex ) / 255.0;
	vec2 o = vec2( float( v.w & 4095u ), float( ( v.w >> 12u ) & 4095u ) ) / 4095.0 * 2.0 - 1.0; vec3 n = vec3( o, 1.0 - abs( o.x ) - abs( o.y ) );
	if ( n.z < 0.0 ) n.xy = ( 1.0 - abs( n.yx ) ) * vec2( n.x >= 0.0 ? 1.0 : - 1.0, n.y >= 0.0 ? 1.0 : - 1.0 ); n = normalize( n ); prL = p;
	bool atlas = ( prF & 514u ) != 0u; prUv = atlas ? vec2( float( v.z & 65535u ), float( v.z >> 16u ) ) / 65535.0 : vec2( ivec2( int( v.z << 16u ) >> 16, int( v.z ) >> 16 ) ) / 1024.0; prRect = vec4( 0.0 );
	float px = 0.0; bool flex = ( prF & 8u ) != 0u, thin = ex > 0u && ! atlas && ! flex && ( prF & 16u ) == 0u;
	if ( ( aPiece.y & 0x80000000u ) != 0u ) {
		int k = int( aPiece.y & 0xffffu ) * 4; vec4 a = uintBitsToFloat( texelFetch( uPropInst, ivec2( k, 0 ), 0 ) ), b = uintBitsToFloat( texelFetch( uPropInst, ivec2( k + 1, 0 ), 0 ) ), c = uintBitsToFloat( texelFetch( uPropInst, ivec2( k + 2, 0 ), 0 ) ), d = uintBitsToFloat( texelFetch( uPropInst, ivec2( k + 3, 0 ), 0 ) );
		prP = vec3( dot( a, vec4( p, 1.0 ) ), dot( b, vec4( p, 1.0 ) ), dot( c, vec4( p, 1.0 ) ) ); prN = vec3( dot( a.xyz, n ), dot( b.xyz, n ), dot( c.xyz, n ) ); prTint = d.rgb; prI = uint( d.w ); prSeed = 0.37;
	} else {
		int k = int( aPiece.y ) * 2; ivec2 at = ivec2( k & 2047, ( k >> 11 ) + 1 ); uvec4 a = texelFetch( uPropInst, at, 0 ), b = texelFetch( uPropInst, at + ivec2( 1, 0 ), 0 ); vec3 c = uintBitsToFloat( a.xyz ); float h = uintBitsToFloat( a.w );
		vec2 sh = unpackSnorm2x16( b.x ), sc = unpackHalf2x16( b.y ); prTint = vec3( float( b.z & 255u ), float( ( b.z >> 8u ) & 255u ), float( ( b.z >> 16u ) & 255u ) ) / 255.0; prTint *= prTint; prI = b.z >> 24u; prSeed = float( b.w >> 16u ) / 65535.0;
		if ( ( prF & 2u ) != 0u && ex >= 254u ) { prRect = texelFetch( uPropMat, ivec2( int( ex == 255u ? b.w & 255u : ( b.w >> 8u ) & 255u ), 3 ), 0 ); prUv = mix( prRect.xy, prRect.zw, prUv ); }
		if ( ( prI & 2u ) != 0u ) h = atan( uEmWind.x, - uEmWind.y ) - 1.5708;
		p *= sc.xyy; n /= sc.xyy; float w = uEmWind.z * ( 0.55 + 0.45 * sin( uEmTime * 0.7 + prSeed * 40.0 ) ) * mix( 1.0, 0.6 + 0.8 * emNoise( vec2( uEmTime * 0.35, prSeed * 91.0 ) ), uEmWind.w );
		if ( flex && ( prI & 2u ) != 0u ) { // flag: droops in light wind, ripples run toward the fly
			float l = p.x, dr = mix( 1.25, 0.06, smoothstep( 0.03, 0.65, w ) ), fold = sin( l * 5.2 - uEmTime * ( 3.0 + 7.0 * w ) + p.y * 1.3 + prSeed * 9.0 ), amp = ( 0.05 + 0.10 * w ) * prX * ( 1.0 + 1.6 * dr );
			p.x = l * cos( dr ) * ( 1.0 - 0.25 * dr * prX ); p.y -= l * sin( dr ) * 0.85; p.z += amp * fold; n = normalize( n + vec3( - amp * 5.2 * cos( l * 5.2 - uEmTime * ( 3.0 + 7.0 * w ) + p.y * 1.3 + prSeed * 9.0 ) * sign( n.z ), 0.0, 0.0 ) );
		} else if ( flex && atlas ) { float k2 = sin( prL.y * 2.1 - uEmTime * 2.2 + prSeed * 30.0 ); float q = w * sin( clamp( ( prL.y - 1.75 ) / 1.5, 0.0, 1.0 ) * 3.1416 ); p.z += q * ( 0.05 * k2 + 0.05 ) * smoothstep( 0.0, 0.3, prL.x ); n.y -= q * 0.12 * cos( prL.y * 2.1 - uEmTime * 2.2 + prSeed * 30.0 ) * sign( n.z ); n = normalize( n ); }
		else if ( flex ) { vec3 q = p * 9.0 + prSeed * 50.0; p += prX * ( 0.1 + w ) * 0.42 * vec3( sin( uEmTime * 4.1 + q.x + q.y ), 0.35 * sin( uEmTime * 5.3 + q.z ), cos( uEmTime * 3.7 + q.z + q.y ) ); }
		if ( ( prI & 1u ) != 0u || ( prF & 16u ) != 0u && prC.w == 0.0 && prA.w > 0.99 ) { p.y += sh.x * p.x + sh.y * p.z; n = normalize( vec3( n.x - sh.x * n.y, n.y, n.z - sh.y * n.y ) ); }
		float cs = cos( h ), sn = sin( h ); prP = vec3( cs * p.x - sn * p.z, p.y, sn * p.x + cs * p.z ) + c; prN = normalize( vec3( cs * n.x - sn * n.z, n.y, sn * n.x + cs * n.z ) );
	}
	#ifndef PROP_DEPTH
		if ( thin ) { float r = float( ex ) * 0.002, need = distance( cameraPosition, prP ) * uPropView.x * 0.62; prP += prN * max( need - r, 0.0 ); }
	#endif
}
`;
const VARY = /* glsl */ `
varying vec4 vPrA; varying vec4 vPrB; varying vec4 vPrC; varying vec4 vPrU; varying vec4 vPrL; varying float vPrB2;
`;
/** Signal clock shared with the traffic: seconds of green, amber and red for a group. 0 red, 1 amber, 2 green. */
const SIGNAL = /* glsl */ `
float propSignal( float t, float g ) { t = mod( t + g * 30.0, 60.0 ); return t < 25.0 ? 2.0 : t < 29.0 ? 1.0 : 0.0; }
`;

const VERT_NORMAL = /* glsl */ `
	propPull(); vec3 objectNormal = prN;
`;
const VERT_POS = /* glsl */ `
	vec3 transformed = prP; vPrA = vec4( prA.rgb * ( ( prF & 1u ) != 0u ? prTint : vec3( 1.0 ) ), prA.a ); vPrB = vec4( prB.xyz, prAo ); vPrC = prC; vPrU = vec4( prUv, prUv.x, 1.0 - prUv.y ); // KTX2 rows start at the top
	float night = uEmNight;
	if ( ( prF & 4u ) != 0u ) vPrC.w *= night; else if ( ( prF & 256u ) != 0u ) {
		float on = 0.0; int id = int( ( texelFetch( uPropVert, ivec2( int( ( aPiece.x & 63u ) * 64u + uint( gl_VertexID ) ), int( aPiece.x >> 6u ) ), 0 ).y >> 16u ) & 255u );
		if ( id >= PROP_LENS && id < PROP_LENS + 3 ) { float s = propSignal( uPropView.y, ( prI & 16u ) != 0u ? 1.0 : 0.0 ); on = abs( s - float( id - PROP_LENS ) ) < 0.5 ? 1.0 : 0.0; }
		else if ( id == PROP_TAIL || id == PROP_TAILBAR ) on = ( prI & 8u ) != 0u ? 1.0 : ( prI & 4u ) != 0u ? 0.25 : 0.0; else if ( id == PROP_HEAD ) on = ( prI & 4u ) != 0u ? 0.35 + 0.65 * night : 0.0; else on = 1.0;
		vPrC.w *= on;
	} else if ( ( prF & 512u ) != 0u ) vPrC = vec4( ( prI & 8u ) != 0u ? 1.0 : ( prI & 4u ) != 0u ? 0.25 : 0.0, ( prI & 4u ) != 0u ? 0.35 + 0.65 * night : 0.0, 0.0, 0.0 ); else if ( ( prF & 8192u ) != 0u ) vPrC = vec4( vPrA.rgb * vec3( 1.0, 0.92, 0.80 ), night * ( ( prI & 4u ) != 0u ? 1.5 : 0.3 ) * ( 0.25 + 0.75 * prAo ) ); // cabin: the light of its own lamps
	else if ( ( prF & 2u ) == 0u ) vPrC.w = 0.0;
	vPrL = vec4( prL, float( prF ) ); vPrB2 = ( prF & 1u ) != 0u && ( prI & 32u ) != 0u ? 0.55 : 0.0;
`;

const FRAG = /* glsl */ `
#ifdef PROP_SKIN
uniform highp sampler2DArray uPropCars;
#else
uniform highp sampler2D uPropSigns;
#endif
uniform highp sampler2DArray uPropDetail; float prSpec = 1.0, prPane = 1.0; vec3 prKind = vec3( -1.0 ); vec3 prGlow = vec3( 0.0 );
/** What a glossy skin mirrors at eye level: ground, then a ragged dark skyline of trees and houses, then the real sky. This line running along the doors is what makes a car look like a car. */
vec3 propMirror( vec3 sky, vec3 r, float rough, vec3 wp, vec4 vis ) {
	float open = saturate( vis.x + vis.z ), az = atan( r.x, r.z ), w = 0.018 + rough * 0.5, line = 0.05 + 0.30 * ( 1.0 - open ) + 0.11 * emNoise( vec2( az * 5.0, 3.0 ) ) + 0.05 * emNoise( vec2( az * 19.0, 7.0 ) );
	vec3 light = uEmSunColor * max( uEmSunDir.y, 0.0 ) * 0.30 + emSkyIrradiance( vec3( 0, 1, 0 ) ) * 0.6, trees = vec3( 0.050, 0.058, 0.036 ) * light * 0.8, ground = mix( emBounceAlbedo( wp ), vec3( 0.12 ), 0.5 ) * ( light + uEmSunColor * max( uEmSunDir.y, 0.0 ) * 0.35 ) * 0.31831;
	return mix( mix( ground, trees, smoothstep( - 0.03 - w, 0.015 + w, r.y ) ), sky, smoothstep( line - w, line + w, r.y ) );
}
mat3 propFrame( vec3 p, vec3 n, vec2 uv ) { vec3 a = dFdx( p ), b = dFdy( p ); vec2 c = dFdx( uv ), d = dFdy( uv ); vec3 q = cross( b, n ), r = cross( n, a ), t = q * c.x + r * d.x, s = q * c.y + r * d.y; float m = max( dot( t, t ), dot( s, s ) ); m = m == 0.0 ? 0.0 : inversesqrt( m ); return mat3( t * m, s * m, n ); }
`;
const FRAG_COLOR = /* glsl */ `
	uint prF = uint( vPrL.w + 0.5 ); vec4 prD = texture( uPropDetail, vec3( vPrU.xy * vPrB.z, max( vPrB.y, 0.0 ) ) ); if ( vPrB.y < -0.5 ) prD = vec4( 0.5 );
	#ifdef PROP_SKIN
	float prInk = 0.0;
	#else
	float prSd = texture( uPropSigns, vPrU.zw ).r, prFw = max( fwidth( prSd ), 0.004 ), prInk = clamp( ( prSd - 0.5 + min( prFw * 0.3, 0.07 ) ) / prFw + 0.5, 0.0, 1.0 ) * float( ( prF >> 1u ) & 1u );
	#endif
	diffuseColor.rgb = mix( vPrA.rgb, vPrC.rgb, prInk ) * prD.r * 2.0; diffuseColor.a = 1.0;
	if ( ( prF & 4u ) != 0u ) { float e = 1.0 - abs( dot( normalize( vNormal ), normalize( vViewPosition ) ) ); diffuseColor.rgb *= 0.62 + 0.38 * smoothstep( 0.15, 0.95, e ); } // prismatic glass: greyer where one looks through it
	float prDust = float( ( prF >> 7u ) & 1u ) * smoothstep( 0.42, 0.0, vPrL.y ) * ( 0.35 + 0.65 * emNoise( vPrL.xz * 9.0 + vPrL.y * 6.0 ) ); diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.21, 0.17, 0.13 ), prDust * 0.42 );
`;
const FRAG_ROUGH = /* glsl */ `
	float roughnessFactor = clamp( ( prKind.x >= 0.0 ? prKind.x : vPrA.a ) + ( prD.a - 0.5 ) * 2.0 * ( 1.0 - 0.5 * vPrA.a ) + prDust * 0.3, 0.04, 1.0 );
`;
const FRAG_NORMAL = /* glsl */ `
	if ( vPrB.y > -0.5 ) { vec3 t = vec3( prD.gb * 2.0 - 1.0, 0.0 ); t.z = sqrt( max( 0.0, 1.0 - dot( t.xy, t.xy ) ) ); normal = normalize( propFrame( - vViewPosition, normal, vPrU.xy ) * t ); }
`;
const FRAG_GLOW = /* glsl */ `
	#include <emissivemap_fragment>
	if ( ( prF & 512u ) != 0u ) totalEmissiveRadiance += prGlow; else totalEmissiveRadiance += vPrC.rgb * vPrC.w * ( ( prF & 2u ) != 0u ? prInk : 1.0 ) * ( 0.55 + 0.45 * abs( dot( normal, normalize( vViewPosition ) ) ) );
`;
const FRAG_AO = /* glsl */ `
	#include <aomap_fragment>
	{ float o = vPrB.w; reflectedLight.indirectDiffuse *= o; float d = saturate( dot( normal, normalize( vViewPosition ) ) ); reflectedLight.indirectSpecular *= saturate( pow( d + o, exp2( - 16.0 * roughnessFactor - 1.0 ) ) - 1.0 + o ); reflectedLight.directSpecular *= smoothstep( 0.0, 0.35, o ); }
`;

/** Chain-link, nets, glass and the soft patch under each prop: everything that lets the ground show through. */
const FRAG_THIN = /* glsl */ `
	if ( ( prF & 32u ) != 0u ) { // woven mesh: coverage of the wires, right at every distance
		bool link = vPrA.a < 0.7; vec2 q = link ? vec2( vPrU.x + vPrU.y, vPrU.x - vPrU.y ) / 0.075 : vPrU.xy / 0.11; vec2 f = abs( fract( q ) - 0.5 ), w = fwidth( q ), t = vec2( link ? 0.05 : 0.035 );
		vec2 c = clamp( ( t + w * 0.5 - f ) / max( w, 1e-4 ), 0.0, 1.0 ) * min( vec2( 1.0 ), t * 2.0 / max( w, 1e-4 ) + step( w, t * 2.0 ) ); vec2 far = smoothstep( 0.3, 0.9, w ); c = mix( c, t * 2.0, far ); diffuseColor.a = 1.0 - ( 1.0 - c.x ) * ( 1.0 - c.y ); prSpec = diffuseColor.a;
	} else if ( ( prF & 64u ) != 0u ) { float nv = saturate( dot( normal, normalize( vViewPosition ) ) ); diffuseColor.a = mix( 0.42, 0.9, pow( 1.0 - nv, 3.0 ) ) * prPane; prSpec = prPane; }
	else { vec2 q = vPrU.xy; float r = length( q ); diffuseColor = vec4( 0.0, 0.0, 0.0, 0.62 * vPrB.w * pow( smoothstep( 1.0, 0.12, r ), 1.4 ) ); prSpec = 0.0; }
`;
const FRAG_THIN_OUT = /* glsl */ `
	outgoingLight = ( totalDiffuse + totalEmissiveRadiance ) * diffuseColor.a + totalSpecular * prSpec;
	#include <opaque_fragment>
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
const PARS = 'uniform highp float uEmTime; uniform vec4 uEmWind; uniform float uEmNight;\nfloat emHash12( vec2 p ) { vec3 q = fract( vec3( p.xyx ) * 0.1031 ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.x + q.y ) * q.z ); }\nfloat emNoise( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f ); return mix( mix( emHash12( i ), emHash12( i + vec2( 1, 0 ) ), f.x ), mix( emHash12( i + vec2( 0, 1 ) ), emHash12( i + vec2( 1, 1 ) ), f.x ), f.y ); }\n';

/** Vehicle skin from its maps (tools/props/carmaps.py): windows, lamps, black trim, panel gaps, amber and bright parts stay crisp at every distance and level of detail. prKind = roughness, metalness, clear coat. */
const FRAG_SKIN = /* glsl */ `
	if ( ( prF & 512u ) != 0u ) {
		vec4 a = texture( uPropCars, vec3( vPrU.zw, 0.0 ) ), b = texture( uPropCars, vec3( vPrU.zw, 1.0 ) ); float w = clamp( length( fwidth( vPrL.xyz ) ) * 0.62, 2e-4, 0.035 ), t = b.a;
		vec4 c = clamp( 0.5 - ( a - 0.50196 ) * 0.0502 / w, 0.0, 1.0 ); prPane = c.x; // coverage of glass, lamp, black, bright metal; map range +-2.5 cm
		if ( ( prF & 2048u ) != 0u && c.x > 0.5 ) discard; if ( ( prF & 8192u ) != 0u ) prGlow = diffuseColor.rgb * vec3( 1.0, 0.92, 0.80 ) * uEmNight * ( 0.3 + 1.2 * vPrC.y ) * ( 0.25 + 0.75 * vPrB.w );
		if ( ( prF & 64u ) != 0u && ( prF & 16u ) == 0u ) {
			vec2 g = abs( b.rg - 0.50196 ) * 0.0502; float gd = min( g.x, g.y ), gap = clamp( ( 0.0028 + 0.5 * w - gd ) / w, 0.0, 1.0 ) * min( 1.0, 0.0075 / w ) * step( gd, 0.022 ), shine = 1.0 - smoothstep( 0.025, 0.06, t ), rear = step( 0.0, vPrL.z ), on = mix( vPrC.y, vPrC.x, rear );
			vec3 col = diffuseColor.rgb; if ( ( prF & 4096u ) != 0u ) { vec2 l = clamp( 0.5 - ( abs( vPrL.yy - vec2( 1.15, 0.425 ) ) - vec2( 0.019, 0.013 ) ) / w, 0.0, 1.0 ); col = mix( col, vec3( 0.0105, 0.0175, 0.118 ), clamp( 0.5 - ( vPrL.y - 1.14 ) / w, 0.0, 1.0 ) ); col = mix( col, vec3( 0.62, 0.32, 0.018 ), max( l.x, l.y ) ); col = mix( col, vec3( 0.0105, 0.0175, 0.118 ), clamp( 0.5 - ( abs( vPrL.y - 2.475 ) - 0.017 ) / w, 0.0, 1.0 ) ); } // shuttle: white, blue, gold lines
			col = mix( col, vec3( 0.005 ), gap * 0.93 ); prKind = vec3( vPrA.a, vPrB2, 1.0 - gap );
			col = mix( col, vec3( 0.005 + 0.31 * t * t ), c.z ); prKind = mix( prKind, vec3( mix( 0.55, 0.2, shine ), 0.0, shine ), c.z ); // tone 0 = glossy window surround, more = plastic, then bright bars
			col = mix( col, vec3( 0.62 ), c.w ); prKind = mix( prKind, vec3( 0.16, 1.0, 0.0 ), c.w );
			vec3 lens = mix( mix( vec3( 0.015, 0.016, 0.018 ), vec3( 0.62, 0.64, 0.67 ), t ), vec3( 0.40, 0.007, 0.009 ) * ( 0.35 + 0.8 * t ), rear ); lens = mix( lens, vec3( 0.55, 0.17, 0.012 ), clamp( 0.5 - ( b.b - 0.50196 ) * 0.0502 / w, 0.0, 1.0 ) );
			col = mix( col, lens, c.y ); prKind = mix( prKind, vec3( 0.10, 0.35 * t * ( 1.0 - rear ), 1.0 ), c.y ); prGlow = c.y * on * t * t * mix( vec3( 14.0, 12.4, 10.6 ), vec3( 9.0, 0.35, 0.12 ), rear );
			col = mix( col, vec3( 0.010, 0.012, 0.012 ), c.x ); prKind = mix( prKind, vec3( 0.06, 0.0, 1.0 ), c.x ); diffuseColor.rgb = col;
		}
	}
`;
const FRAG_COAT = /* glsl */ `
	#include <lights_physical_fragment>
	{ float ct = ( prKind.x >= 0.0 ? prKind.z : float( ( prF >> 6u ) & 1u ) ) * ( 1.0 - 0.7 * prDust ), k = 1.0 - 0.9 * ct * ( 1.0 - metalnessFactor ); material.clearcoat *= ct; material.specularColor *= k; material.specularColorBlended *= k; material.specularF90 *= k; } // under a clear coat the pigment itself hardly reflects
`;
const FRAG_MIRROR = /* glsl */ `
	#include <lights_fragment_maps>
	{ vec3 v = normalize( emWorldPos - cameraPosition ); if ( material.roughness < 0.35 ) radiance = propMirror( iblRadiance, reflect( v, emN ), material.roughness, emWorldPos, emVisC );
	#ifdef USE_CLEARCOAT
		clearcoatRadiance = propMirror( clearcoatRadiance, reflect( v, normalize( geometryClearcoatNormal * mat3( viewMatrix ) ) ), 0.02, emWorldPos, emVisC );
	#endif
	}
`;

function vertex(shader: Shader, u: PropUniforms, lib: PropLibrary): void {
  Object.assign(shader.uniforms, G, u); const id = (n: string) => lib.mats.indexOf(n);
  let v = `#define PROP_LENS ${id('lensred')}\n#define PROP_TAIL ${id('taillamp')}\n#define PROP_HEAD ${id('headlamp')}\n#define PROP_TAILBAR ${id('tailbar')}\n` + shader.vertexShader; v = swap(v, '#include <common>', '#include <common>\n' + PARS + SIGNAL + PULL + VARY);
  v = swap(v, '#include <beginnormal_vertex>', VERT_NORMAL); v = swap(v, '#include <begin_vertex>', VERT_POS); shader.vertexShader = v;
}
/** Instances already carry world positions, so the draw objects stay at the origin with identity matrices. */
export function propMaterial(lib: PropLibrary, u: PropUniforms, kind: 'solid' | 'thin' | 'vehicle'): THREE.MeshStandardMaterial {
  const m = kind === 'vehicle' ? new THREE.MeshPhysicalMaterial({ roughness: 1, metalness: 1, clearcoat: 1, clearcoatRoughness: 0.03 }) : new THREE.MeshStandardMaterial({ roughness: 1, metalness: 1 }); m.name = `props-${kind}`; m.userData.em = { wet: 1, snow: 1 };
  if (kind === 'thin') { m.transparent = true; m.depthWrite = false; m.premultipliedAlpha = true; }
  m.onBeforeCompile = (s) => {
    injectCore(s, m); vertex(s, u, lib); delete s.uniforms[kind === 'solid' ? 'uPropCars' : 'uPropSigns']; let f = (kind === 'solid' ? '' : '#define PROP_SKIN\n') + s.fragmentShader; f = swap(f, '#include <clipping_planes_pars_fragment>', '#include <clipping_planes_pars_fragment>\n' + VARY + FRAG);
    f = swap(f, '#include <color_fragment>', FRAG_COLOR + (kind === 'solid' ? '' : FRAG_SKIN)); f = swap(f, '#include <roughnessmap_fragment>', FRAG_ROUGH); f = swap(f, '#include <metalnessmap_fragment>', 'float metalnessFactor = ( prKind.x >= 0.0 ? prKind.y : vPrB.x ) * ( 1.0 - prInk ) * ( 1.0 - prDust );'); f = swap(f, '#include <emissivemap_fragment>', FRAG_GLOW); f = swap(f, '#include <aomap_fragment>', FRAG_AO);
    f = swap(f, '#include <normal_fragment_maps>', kind === 'thin' ? FRAG_THIN : FRAG_NORMAL);
    if (kind !== 'solid') f = swap(f, '#include <lights_fragment_maps>', FRAG_MIRROR); if (kind === 'vehicle') f = swap(f, '#include <lights_physical_fragment>', FRAG_COAT);
    if (kind === 'thin') { f = swap(f, '#include <opaque_fragment>', FRAG_THIN_OUT); f = swap(f, '#include <fog_fragment>', FRAG_THIN_FOG); f = swap(f, '#include <premultiplied_alpha_fragment>', ''); }
    s.fragmentShader = f;
  };
  m.customProgramCacheKey = () => `props-${kind}-${THREE.Material.prototype.customProgramCacheKey.call(new THREE.MeshStandardMaterial())}`; return m;
}
export function propDepth(lib: PropLibrary, u: PropUniforms): THREE.MeshDepthMaterial {
  const m = new THREE.MeshDepthMaterial(); m.name = 'props-depth';
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, G, u); let v = s.vertexShader; v = '#define PROP_DEPTH\n' + swap(v, '#include <common>', '#include <common>\n' + PARS + PULL); v = swap(v, '#include <begin_vertex>', 'propPull(); vec3 transformed = prP;'); s.vertexShader = v;
  };
  m.customProgramCacheKey = () => 'props-depth'; return m;
}
