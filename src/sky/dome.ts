import * as THREE from 'three';
import { SKY_LOOKUP } from './atmosphere.ts';
import { CLOUD_LOOKUP } from './clouds.ts';
import type { Uniforms } from './pass.ts';

/** Everything beyond the campus: sky, sun, moon, high cirrus, clouds, fog. One GLSL function shared by the visible dome and the light probe. */
export const DOME_GLSL = /* glsl */ `${SKY_LOOKUP}${CLOUD_LOOKUP}
uniform sampler2D tCirrus; uniform vec3 uCloudSun, uCloudSky, uCloudGnd, uCirrusSun, uCirrusSky, uAirTau, uNightZenith, uNightHorizon, uFogC, uFogS;
uniform vec4 uCirrus;      // amount, offset xz, lit phase
uniform vec4 uDiscSun;     // rgb radiance of the sun's disc, a = 1 when drawn
uniform vec3 uDiscLow;     // colour multiplier at the lower limb
uniform vec3 uGlow;        // direction (xz) and strength of the city glow
uniform vec4 uFogSky;      // fog optical depth straight up, sharpness, unused
uniform vec4 uFlash;       // lightning: direction, strength
uniform vec4 uMoon;        // direction; w = 1 when above the horizon
uniform vec3 uMoonDisc, uMoonGlow; // radiance of the sunlit moon; moonlight for the haze around it
uniform vec4 uDeck;        // radiance of haze that lies below a closed cloud deck, share of the sky so covered
float airMass( float y ) { return 1.0 / ( max( y, 0.0 ) + 0.025 * exp( - 11.0 * max( y, 0.0 ) ) ); }
#ifdef DOME_SCREEN
	#define CIRRUS_TEX( u, a, b ) textureGrad( tCirrus, u, a, b )
#else
	#define CIRRUS_TEX( u, a, b ) textureLod( tCirrus, u, 2.0 )
#endif
vec3 dome( vec3 d, float disc, float fog ) {
	float y = max( d.y, 0.0 ), mu = dot( d, uSunVec ), am = airMass( y );
	float glow = uGlow.z * ( 0.55 + 0.45 * dot( normalize( d.xz + 1e-6 ), uGlow.xy ) );
	vec3 L = skyView( d ) + uNightZenith + uNightHorizon * glow * exp( - 7.0 * y );
	vec3 sky = L; vec4 c = cloudAt( d ); bool seen = c.a > 0.004; // nothing shows through dense cloud
	if ( seen && disc > 0.0 && uDiscSun.a > 0.0 ) {
		float r = acos( clamp( mu, - 1.0, 1.0 ) ) / 0.00468;
		if ( r < 1.2 ) { float lim = sqrt( max( 1.0 - r * r, 0.0 ) ), low = clamp( 0.5 - 0.5 * ( d.y - uSunVec.y ) / 0.0047, 0.0, 1.0 ); L += uDiscSun.rgb * mix( vec3( 1.0 ), uDiscLow, low ) * ( 0.35 + 0.65 * lim ) * smoothstep( 1.1, 0.92, r ); }
	}
	if ( seen && uMoon.w > 0.0 ) {
		float cm = dot( d, uMoon.xyz ); L += uMoonGlow * ( 0.06 * hgPhase( cm, 0.8 ) + 0.012 * hgPhase( cm, 0.97 ) );
		if ( disc > 0.0 && cm > 0.99997 ) { // the real phase, tilt included: the lit side faces the sun
			vec3 off = ( d - uMoon.xyz * cm ) / 0.00456; float r = length( off ); vec3 n = off - uMoon.xyz * sqrt( max( 1.0 - r * r, 0.0 ) ), e = normalize( cross( uMoon.xyz, vec3( 0.0, 1.0, 0.0 ) ) ); vec2 q = vec2( dot( n, e ), n.y );
			float sea = exp( - 9.0 * dot( q - vec2( 0.28, 0.25 ), q - vec2( 0.28, 0.25 ) ) ) + exp( - 7.0 * dot( q - vec2( - 0.42, 0.18 ), q - vec2( - 0.42, 0.18 ) ) ) + exp( - 14.0 * dot( q - vec2( 0.5, - 0.05 ), q - vec2( 0.5, - 0.05 ) ) ) + 0.7 * exp( - 12.0 * dot( q - vec2( - 0.2, - 0.25 ), q - vec2( - 0.2, - 0.25 ) ) );
			L += uMoonDisc * ( 0.012 + smoothstep( - 0.04, 0.30, dot( n, uSunVec ) ) ) * ( 1.0 - 0.42 * min( sea, 1.0 ) ) * smoothstep( 1.08, 0.94, r ) * exp( - uAirTau * am );
		}
	}
	// High ice cloud at 9 km: thin, forward scattering, moves on its own.
	vec2 p = d.xz / ( y + 0.05 ) * 9.0, px = vec2( 0.0 ), py = px;
	#ifdef DOME_SCREEN
		px = dFdx( p ); py = dFdy( p );
	#endif
	if ( seen && uCirrus.x > 0.0 && y > 0.01 ) {
		vec4 s = CIRRUS_TEX( p / 27.0 + uCirrus.yz, px / 27.0, py / 27.0 ), m = CIRRUS_TEX( p.yx / 83.0 - uCirrus.yz * 0.4, px.yx / 83.0, py.yx / 83.0 );
		float patchy = smoothstep( 0.92 - uCirrus.x * 0.75, 1.25 - uCirrus.x * 0.6, m.b * 1.2 + s.b * 0.25 ), od = patchy * uCirrus.x * ( 1.5 * s.r + 0.7 * s.g + 0.22 * s.b * s.b ) + 0.05 * uCirrus.x * m.b;
		float al = ( 1.0 - exp( - od * min( am, 5.0 ) * 0.75 ) ) * smoothstep( 0.01, 0.10, y );
		vec3 lit = uCirrusSun * ( 0.10 + 0.5 * hgPhase( mu, 0.75 ) ) + uCirrusSky; vec3 ta = exp( - uAirTau * 1.5 * am );
		L = mix( L, lit * ta + sky * ( 1.0 - ta ), al );
	}
	vec3 ta = exp( - uAirTau * am ); c.a *= 1.0 - uDeck.a * smoothstep( 0.03, 0.012, y );
	vec3 Lc = uCloudSun * c.r + uCloudSky * c.g + uCloudGnd * c.b;
	if ( uFlash.w > 0.0 ) { float f = max( dot( d, uFlash.xyz ), 0.0 ); Lc += uFlash.w * vec3( 0.75, 0.82, 1.0 ) * ( ( pow( f, 14.0 ) + 0.10 * f + 0.02 ) * ( c.g * 2.2 + 0.25 * ( 1.0 - c.a ) ) ); }
	L = L * c.a + Lc * ta + mix( sky, uDeck.rgb, uDeck.a ) * ( 1.0 - ta ) * ( 1.0 - c.a );   // haze in front of the clouds; below a closed deck it gets no sun
	if ( fog > 0.0 && uFogSky.x > 0.0 ) { float s = max( mu, 0.0 ); s *= s; s *= s; L = mix( uFogC + uFogS * ( s * 0.35 + s * s * s * 0.65 ), L, exp( - uFogSky.x / max( d.y, 0.004 ) ) ); }
	return L;
}
`;

export function domeUniforms(shared: Uniforms): Uniforms {
  return {
    ...shared, tCirrus: { value: null }, uCloudSun: { value: new THREE.Color() }, uCloudSky: { value: new THREE.Color() }, uCloudGnd: { value: new THREE.Color() },
    uCirrusSun: { value: new THREE.Color() }, uCirrusSky: { value: new THREE.Color() }, uAirTau: { value: new THREE.Vector3() }, uNightZenith: { value: new THREE.Color(0, 0, 0) }, uNightHorizon: { value: new THREE.Color(0, 0, 0) },
    uFogC: { value: new THREE.Color() }, uFogS: { value: new THREE.Color() }, uCirrus: { value: new THREE.Vector4() }, uDiscSun: { value: new THREE.Vector4() }, uDiscLow: { value: new THREE.Vector3(1, 1, 1) },
    uGlow: { value: new THREE.Vector3(0, 0, 0) }, uFogSky: { value: new THREE.Vector4() }, uFlash: { value: new THREE.Vector4(0, 1, 0, 0) }, uDeck: { value: new THREE.Vector4() }, uMoon: { value: new THREE.Vector4(0, -1, 0, 0) }, uMoonDisc: { value: new THREE.Color(0.2, 0.192, 0.175) }, uMoonGlow: { value: new THREE.Color(0, 0, 0) },
  };
}

/** Full-screen triangle on the far plane, drawn after all opaque geometry so that only visible sky is shaded. */
export function createDome(uniforms: Uniforms): THREE.Mesh {
  const view = { uProjInv: { value: new THREE.Matrix4() }, uCamMat: { value: new THREE.Matrix4() } };
  const mat = new THREE.RawShaderMaterial({
    name: 'sky-dome', glslVersion: THREE.GLSL3, uniforms: { ...uniforms, ...view }, depthTest: true, depthWrite: false, fog: false,
    vertexShader: 'in vec3 position; uniform mat4 uProjInv, uCamMat; out vec3 vDir; void main() { gl_Position = vec4( position.xy, 1.0, 1.0 ); vec4 v = uProjInv * vec4( position.xy, 1.0, 1.0 ); vDir = mat3( uCamMat ) * ( v.xyz / v.w ); }',
    fragmentShader: `#define DOME_SCREEN\nprecision highp float; precision highp sampler2D; in vec3 vDir; out vec4 outColor;\n${DOME_GLSL}\nvoid main() { outColor = vec4( dome( normalize( vDir ), 1.0, 1.0 ), 1.0 ); }`,
  });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
  const m = new THREE.Mesh(g, mat); m.name = 'sky-dome'; m.frustumCulled = false; m.renderOrder = 1000; m.matrixAutoUpdate = false;
  m.onBeforeRender = (_r, _s, cam) => { view.uProjInv.value.copy(cam.projectionMatrixInverse); view.uCamMat.value.copy(cam.matrixWorld); mat.uniformsNeedUpdate = true; };
  return m;
}
