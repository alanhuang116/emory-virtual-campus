import * as THREE from 'three';

/** Shadow-only geometry: invisible to the player camera, drawn into the far shadow cascades instead of the detailed mesh. */
export const LAYER_SHADOW_PROXY = 9;

function solid(r: number, g: number, b: number, a = 255): THREE.DataTexture {
  const t = new THREE.DataTexture(new Uint8Array([r, g, b, a]), 1, 1); t.needsUpdate = true; return t;
}
export const openSky = new THREE.Data3DTexture(new Uint8Array([128, 255, 128, 128]), 1, 1, 1);
openSky.format = THREE.RGBAFormat; openSky.minFilter = openSky.magFilter = THREE.LinearFilter; openSky.needsUpdate = true;

/**
 * One set of uniform objects shared by every material in the game.  Assign to `.value`; never replace the objects.
 * Radiometric scale: sun illuminance at noon on a clear day ≈ 5, so a white diffuse wall lands near 1.5 before exposure.
 */
export const G = {
  uEmTime: { value: 0 },
  /** xz = unit direction the wind blows toward, z = mean strength 0–1, w = gustiness 0–1. Packed as (dirX, dirZ, strength, gust). */
  uEmWind: { value: new THREE.Vector4(0.8, 0.6, 0.25, 0.4) },
  /** x wetness, y puddles, z snow cover, w rain intensity; all 0–1. */
  uEmWeather: { value: new THREE.Vector4(0, 0, 0, 0) },
  /** Weights for spring, summer, autumn, winter; sum 1. */
  uEmSeason: { value: new THREE.Vector4(0, 1, 0, 0) },
  /** Toward the shadow-casting light, and its colour × intensity as seen at ground level. */
  uEmSunDir: { value: new THREE.Vector3(0.4, 0.8, 0.3).normalize() },
  uEmSunColor: { value: new THREE.Color(5, 4.8, 4.4) },
  /** 0 day … 1 night: lamps, windows. */
  uEmNight: { value: 0 },
  /** Sky radiance (upper hemisphere only, lower = 0) as 9 SH coefficients in three's LightProbe convention. */
  uEmSH: { value: Array.from({ length: 9 }, () => new THREE.Vector3()) },
  /** rgb = sqrt of the mean albedo around a point, a = ground height for the visibility volume. World rectangle in uEmBounceBox (minX, minZ, 1/sizeX, 1/sizeZ). */
  uEmBounceTex: { value: solid(118, 126, 98) as THREE.Texture },
  uEmBounceBox: { value: new THREE.Vector4(0, 0, 0, 0) },
  /** Baked sky visibility over the rectangle uEmBounceBox, layers following the ground (see emVisCoeffs and tools/geo/build_light.py). */
  uEmVisTex: { value: openSky as THREE.Data3DTexture },
  /** ground offset, ground scale (for uEmBounceTex.a), 1/log2(1+hMax/h0), 1 when a baked volume is loaded. */
  uEmVisGround: { value: new THREE.Vector4(0, 0, 0, 0) },
  /** Cloud transmittance seen by the sun, tiled. (1/tileMetres, offsetX, offsetZ, strength). */
  uEmCloudTex: { value: solid(255, 255, 255) as THREE.Texture },
  uEmCloudXf: { value: new THREE.Vector4(1 / 2400, 0, 0, 0) },
  /** Height fog: density at base height, falloff per metre, base height, sun-lobe strength. */
  uEmFog: { value: new THREE.Vector4(0.00035, 0.012, 0, 0.4) },
  uEmFogColor: { value: new THREE.Color(0.55, 0.68, 0.85) },
  uEmFogSun: { value: new THREE.Color(1.0, 0.85, 0.6) },
  /** Baked lamp light on the ground plane: r = sqrt(irradiance), 0–1. Same box convention as uEmBounceBox. */
  uEmLampTex: { value: solid(0, 0, 0) as THREE.Texture },
  uEmLampBox: { value: new THREE.Vector4(0, 0, 0, 0) },
  uEmLampColor: { value: new THREE.Color(1.0, 0.72, 0.42) },
  /** World to the unit box (±1) around what travels with the lens: the visitor, a bicycle, the cabin somebody sits in. The default holds nothing. */
  uEmCarried: { value: new THREE.Matrix4().set(0, 0, 0, 2, 0, 0, 0, 2, 0, 0, 0, 2, 0, 0, 0, 1) },
  /** 1: no rain falls inside that box. */
  uEmDry: { value: 0 },
} satisfies Record<string, { value: unknown }>;

export type GlobalUniforms = typeof G;

/** Uniform declarations + helper functions. Include this in any hand-written ShaderMaterial (and spread `G` into its uniforms). */
export const EM_PARS = /* glsl */ `
#ifndef EM_PARS_INCLUDED
#define EM_PARS_INCLUDED
uniform highp float uEmTime; uniform vec4 uEmWind; uniform vec4 uEmWeather; uniform vec4 uEmSeason;
uniform vec3 uEmSunDir; uniform vec3 uEmSunColor; uniform float uEmNight;
uniform vec3 uEmSH[ 9 ];
uniform sampler2D uEmBounceTex; uniform vec4 uEmBounceBox;
uniform highp sampler3D uEmVisTex; uniform vec4 uEmVisGround;
uniform sampler2D uEmCloudTex; uniform vec4 uEmCloudXf;
uniform vec4 uEmFog; uniform vec3 uEmFogColor; uniform vec3 uEmFogSun;
uniform sampler2D uEmLampTex; uniform vec4 uEmLampBox; uniform vec3 uEmLampColor;

float emHash12( vec2 p ) { vec3 q = fract( vec3( p.xyx ) * 0.1031 ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.x + q.y ) * q.z ); }
float emNoise( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f );
	return mix( mix( emHash12( i ), emHash12( i + vec2( 1, 0 ) ), f.x ), mix( emHash12( i + vec2( 0, 1 ) ), emHash12( i + vec2( 1, 1 ) ), f.x ), f.y ); }

/** Cosine-weighted sky visibility: V(n) = x + dot( yzw, n ). Open field = 0.5 + 0.5 n.y. Call it before the bounce and lamp functions below. */
vec4 emEnv = vec4( 0.46, 0.49, 0.38, 0.0 ); float emHeight = 0.0, emShade = 1.0; // surroundings, height above ground and cloud shadow of the last point asked about
vec4 emVisCoeffs( vec3 wp ) {
	const vec4 open = vec4( 0.5, 0.0, 0.5, 0.0 );
	vec2 q = ( wp.xz - uEmBounceBox.xy ) * uEmBounceBox.zw, e = min( q, 1.0 - q );
	emEnv = textureLod( uEmBounceTex, q, 0.0 );
	float edge = smoothstep( 0.0, 0.02, min( e.x, e.y ) );
	if ( uEmVisGround.w < 0.5 || edge <= 0.0 ) return open;
	float h = max( wp.y - ( emEnv.a * uEmVisGround.y + uEmVisGround.x ), 0.0 ); emHeight = h;
	vec4 t = textureLod( uEmVisTex, vec3( q, ( min( log2( 1.0 + h / 6.0 ) * uEmVisGround.z, 1.0 ) * 11.0 + 0.5 ) / 12.0 ), 0.0 );
	return mix( open, vec4( t.a, ( t.rgb * 255.0 - 128.0 ) / 255.0 ), edge );
}
float emVis( vec4 c, vec3 n ) { return clamp( c.x + dot( c.yzw, n ), 0.0, 1.0 ); }
/** How exposed a point is to falling rain or snow, 0 sheltered … 1 open. */
float emOpen( vec4 c ) { return smoothstep( 0.25, 0.8, c.x + c.z ); }

vec3 emSkyIrradiance( vec3 n ) {
	vec3 r = uEmSH[ 0 ] * 0.886227 + uEmSH[ 1 ] * 1.023328 * n.y + uEmSH[ 2 ] * 1.023328 * n.z + uEmSH[ 3 ] * 1.023328 * n.x
		+ uEmSH[ 4 ] * 0.858086 * n.x * n.y + uEmSH[ 5 ] * 0.858086 * n.y * n.z + uEmSH[ 6 ] * ( 0.743125 * n.z * n.z - 0.247708 )
		+ uEmSH[ 7 ] * 0.858086 * n.x * n.z + uEmSH[ 8 ] * 0.429043 * ( n.x * n.x - n.y * n.y );
	return max( r, vec3( 0.0 ) );
}
vec3 emBounceAlbedo( vec3 wp ) { return mix( emEnv.rgb * emEnv.rgb, vec3( 0.70, 0.72, 0.76 ), 0.7 * uEmWeather.z ); }
/** Radiance leaving the surroundings that hide the sky at this point (sunlit ground, walls). */
vec3 emBounceRadiance( vec3 wp, vec4 c ) {
	float open = clamp( c.x + c.z, 0.0, 1.0 );
	vec3 e = uEmSunColor * max( uEmSunDir.y, 0.0 ) * emShade * ( 0.25 + 0.55 * open ) * open + emSkyIrradiance( vec3( 0, 1, 0 ) ) * ( 0.25 + 0.75 * open );
	return emBounceAlbedo( wp ) * e * 0.31831;
}
/** Diffuse irradiance from sky + surroundings for world normal n. Multiply by albedo / PI. */
vec3 emAmbientIrradiance( vec3 wp, vec3 n, vec4 c ) {
	float v = emVis( c, n ), vo = 0.5 + 0.5 * n.y;
	return emSkyIrradiance( n ) * clamp( v / max( vo, 0.08 ), 0.0, 1.15 ) + emBounceRadiance( wp, c ) * 3.14159 * ( 1.0 - v );
}
vec3 emLampIrradiance( vec3 wp ) {
	if ( uEmNight < 0.01 ) return vec3( 0.0 );
	float l = textureLod( uEmLampTex, ( wp.xz - uEmLampBox.xy ) * uEmLampBox.zw, 0.0 ).r; return uEmLampColor * l * l * uEmNight * exp( - max( emHeight - 3.0, 0.0 ) * 0.3 );
}
float emCloudShadow( vec3 wp ) {
	if ( uEmCloudXf.w <= 0.0 ) return 1.0;
	vec2 p = wp.xz + uEmSunDir.xz / max( uEmSunDir.y, 0.12 ) * ( 900.0 - wp.y );
	return emShade = mix( 1.0, textureLod( uEmCloudTex, p * uEmCloudXf.x + uEmCloudXf.yz, 0.0 ).r, uEmCloudXf.w );
}
/** Aerial perspective. Apply to linear HDR radiance, last. */
vec3 emAtmosphere( vec3 col, vec3 wp ) {
	vec3 v = wp - cameraPosition; float d = length( v ); vec3 dir = v / max( d, 1e-4 );
	float t = dir.y * uEmFog.y, a = uEmFog.x * exp( clamp( - ( cameraPosition.y - uEmFog.z ) * uEmFog.y, - 8.0, 4.0 ) );
	float od = a * ( abs( t * d ) > 1e-3 ? ( 1.0 - exp( clamp( - t * d, - 40.0, 12.0 ) ) ) / t : d );
	float s = max( dot( dir, uEmSunDir ), 0.0 ); s = s * s; s *= s;
	vec3 ins = uEmFogColor + uEmFogSun * uEmFog.w * ( s * 0.35 + s * s * s * 0.65 );
	return mix( ins, col, exp( - od ) );
}
/** Rain darkens and polishes, snow settles on what faces up. nW is the world geometric normal. */
void emWeatherSurface( inout vec3 albedo, inout float rough, inout float metal, vec3 wp, vec3 nW, vec4 vis, float wetScale, float snowScale ) {
	float open = emOpen( vis );
	float wet = uEmWeather.x * wetScale * mix( 0.45, 1.0, smoothstep( - 0.1, 0.7, nW.y ) ) * mix( 0.35, 1.0, open );
	if ( wet > 0.001 ) {
		float porous = smoothstep( 0.35, 0.9, rough ) * ( 1.0 - metal );
		albedo *= mix( 1.0, 0.52, wet * porous );
		rough = mix( rough, mix( 0.22, 0.42, rough ), wet );
	}
	float s = uEmWeather.z * snowScale;
	if ( s > 0.001 ) {
		float n = emNoise( wp.xz * 1.7 ) * 0.6 + emNoise( wp.xz * 7.3 ) * 0.4;
		float k = smoothstep( 0.0, 0.25, s * 1.35 * smoothstep( 0.25, 0.85, nW.y ) * open - n * 0.35 * ( 1.0 - s * 0.6 ) );
		albedo = mix( albedo, vec3( 0.86, 0.89, 0.94 ), k ); rough = mix( rough, 0.72, k ); metal *= 1.0 - k;
	}
}
#endif
`;
