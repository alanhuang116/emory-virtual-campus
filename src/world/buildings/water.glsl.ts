import { ID } from './table.ts';
import { PICTURE } from './uses.ts';

/**
 * Water of a fountain, a program of its own (blended, both sides). u and v in metres.
 *   water_pool: level water; the tint says how restless it is: 0 calm, 128 ripples, from about 190 on foam.
 *   water_fall: broken white water, u across, v upward; it runs down and has holes; the tint says how closed it is: 0 single threads, 255 a white sheet.
 * Texture fetches of its own: three.
 */
export const WATER_PARS = /* glsl */ `
varying highp vec4 vBUv; varying vec4 vBEm; varying vec3 vBT; varying vec3 vBWall;
uniform sampler2D uBMacro; uniform highp sampler2DArray uBRooms;
float wFall = 0.0, wFoam = 0.0;
/** Colour, cover, roughness and waves, before lighting. */
void bWater( inout vec4 c, inout float rough, inout vec3 n, vec3 T, vec3 Up ) {
	vec2 q = vBUv.xy; float t = uEmTime, much = clamp( vBEm.y * 0.5 + 0.5, 0.0, 1.0 ), px = max( length( dFdx( q ) ), length( dFdy( q ) ) ), near = clamp( 1.3 - 14.0 * px, 0.0, 1.0 ); wFall = step( ${(ID.water_fall - 0.5).toFixed(1)}, vBEm.x );
	if ( wFall > 0.5 ) {
		float r = 1.0 - abs( dot( n, normalize( vViewPosition ) ) ); vec4 o = texture( uBMacro, vec2( q.x * 0.7 + vBEm.z * 7.3, q.y * 0.45 + t * 0.8 ) ); q.x += ( o.r - 0.5 ) * 0.07;   // threads waver
		vec4 a = texture( uBMacro, vec2( q.x * 2.3 + vBEm.z * 5.1, q.y * 0.55 + t * 0.93 ) ), b = texture( uBMacro, vec2( q.x * 5.3 - vBEm.z * 3.1, q.y * 0.95 + t * 1.9 ) );   // threads at 1.7 m/s, drops at 2 m/s
		float w = 0.5 + ( a.g - 0.5 ) * 0.85 + ( ( b.g - 0.5 ) * 0.5 + ( b.b - 0.5 ) * 0.75 ) * mix( 0.5, 1.0, near ) + ( o.b - 0.5 ) * 0.25, e = 0.15 + 0.2 * ( 1.0 - near ), s = 1.0 - 0.98 * much + 0.6 * r * r * r;
		c.a = smoothstep( s - e, s + e, w ); if ( c.a < 0.04 ) discard;   // thin water is clear, thick water white
		c.rgb = mix( vec3( 0.12, 0.155, 0.17 ), vec3( 0.96, 0.97, 0.98 ), smoothstep( 0.24, 0.80, w + ( b.g - 0.5 ) * 0.4 * near + much * 0.12 ) ); rough = 0.16; n = normalize( n + ( T * ( ( a.g - 0.5 ) * 0.9 + ( b.g - 0.5 ) * near ) + Up * ( b.b - 0.5 ) * 0.6 * near ) * 1.7 );
	} else {
		vec4 a = texture( uBMacro, q * 0.43 + vec2( 0.031, 0.022 ) * t ), b = texture( uBMacro, q.yx * mix( 1.25, 1.7, uEmWeather.w ) - vec2( 0.11, 0.075 ) * t );
		float k = 0.028 + 0.17 * much * much + 0.05 * uEmWeather.w; vec2 wave = ( a.rb - 0.5 ) * k + ( b.br - 0.5 ) * k * 1.6 * near;
		wFoam = smoothstep( 0.72, 1.05, much + ( b.b - 0.5 ) * 0.55 + ( a.b - 0.5 ) * 0.35 ); c = vec4( mix( vec3( 0.021, 0.029, 0.027 ) * ( 0.8 + 0.4 * a.r ), vec3( 0.62, 0.65, 0.66 ), wFoam * 0.85 ), 1.0 );
		rough = mix( 0.05 + k * 1.2 * ( 1.0 - near ), 0.6, wFoam ); n = normalize( n + ( T * wave.x + Up * wave.y ) * ( 1.0 + wFoam ) );
	}
}
/** Trees on the horizon, 46 m away on all sides, in front of the sky of the environment map. */
vec3 bHorizon( vec3 sky, vec3 R ) {
	float l = max( length( R.xz ), 0.02 ), h = abs( R.y ) / l * 45.84 + 1.2; if ( h > 23.8 ) return sky;
	vec2 t = textureLod( uBRooms, vec3( atan( R.z, R.x ) * 0.95493, 1.0 - h / 24.0, ${PICTURE.trees}.0 ), 2.0 ).rg; float bare = uEmSeason.w, solid = smoothstep( mix( 0.12, 0.62, bare ), mix( 0.40, 0.90, bare ), t.r );
	vec3 leaf = uEmSeason.x * vec3( 0.075, 0.125, 0.032 ) + uEmSeason.y * vec3( 0.048, 0.088, 0.024 ) + uEmSeason.z * vec3( 0.105, 0.085, 0.025 ) + bare * vec3( 0.075, 0.066, 0.056 );
	vec3 light = uEmSunColor * ( 0.10 + 0.55 * max( - dot( R.xz, uEmSunDir.xz ) / l, 0.0 ) ) + emSkyIrradiance( vec3( 0.0, 1.0, 0.0 ) ) * 0.6; return mix( sky, leaf * ( 0.12 + 2.2 * t.g ) * light * 0.31831, solid );
}
`;
/** Falling water trembles. */
export const WATER_MOVE = 'if ( fEm.x > ' + (ID.water_fall - 0.5).toFixed(1) + ' ) transformed += bN * 0.011 * ( sin( uEmTime * 9.0 + vBUv.y * 15.0 + vBUv.x * 6.0 ) + sin( uEmTime * 6.1 - vBUv.y * 9.0 + fEm.z ) );\n';
export const WATER_MAIN = /* glsl */ `
	{
		#ifdef B_PLAIN
			vec3 bT = normalize( dFdx( - vViewPosition ) * dFdy( vBUv.y ) - dFdy( - vViewPosition ) * dFdx( vBUv.y ) ); bT *= sign( dFdx( vBUv.x ) * dFdy( vBUv.y ) - dFdy( vBUv.x ) * dFdx( vBUv.y ) );
		#else
			vec3 bT = normalize( vBT );
		#endif
		bWater( diffuseColor, roughnessFactor, normal, bT, cross( nonPerturbedNormal, bT ) );
	}
`;
/** Replaces the core's mix of sky and bounce in lights_fragment_maps. */
export const WATER_MIRROR = 'iblRadiance = mix( emBounceRadiance( emWorldPos, emVisC ), bHorizon( iblRadiance, emR ), emOcc );';
/** Runs at aomap_fragment, when all light has been gathered. Foam passes light on: it is as bright on the far side. */
export const WATER_END = /* glsl */ `
	{
		vec3 wV = normalize( cameraPosition - emWorldPos );
		if ( wFall > 0.5 ) {
			float d = dot( emGeoN, uEmSunDir ); reflectedLight.directDiffuse = diffuseColor.rgb * RECIPROCAL_PI * directLight.color * ( 0.34 + 0.36 * max( d, 0.0 ) + 0.20 * max( - d, 0.0 ) + 0.5 * pow( max( - dot( wV, uEmSunDir ), 0.0 ), 3.0 ) );
			reflectedLight.indirectSpecular *= 0.4;
		} else {
			float F = 0.02 + 0.98 * pow( 1.0 - clamp( dot( wV, emN ), 0.0, 1.0 ), 5.0 ); reflectedLight.indirectSpecular = radiance * F * ( 1.0 - wFoam ); reflectedLight.directSpecular = min( reflectedLight.directSpecular * ( 0.5 * bBeam() ), vec3( 24.0 ) );
			reflectedLight.directDiffuse *= 1.0 - F; reflectedLight.indirectDiffuse *= 1.0 - F;
		}
	}
`;
