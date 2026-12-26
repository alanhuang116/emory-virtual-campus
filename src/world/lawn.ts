import * as THREE from 'three';

/**
 * Colour and growth of mown lawn, shared by the ground and by the grass blades, so that both read as one surface.
 *
 * `clouds` = vec4( texture( noise, xz / 61.0 ).rg, texture( noise, xz / 7.3 ).rg ), xz in world metres, noise = `terrain.material.textures.noise`.
 * Needs EM_PARS (season weights in uEmSeason, uEmSunDir), the uniforms of `lawnBlades`, and in the shader that includes it a function
 * `vec4 grNoise( vec2 p, float metres )`, the same texture at p / metres.
 * Lawn colour = LAWN_ALBEDO * macro.rgb * lawnTone( xz, clouds ) * lawnView( v );  macro.rgb = `textures.macro` * 2 over the core box.
 */
export const LAWN_ALBEDO = 'vec3( 0.074, 0.110, 0.031 )';

/**
 * Where grass blades are drawn now. uLawnBlades: x radius in metres (0 = none), y how much of the light the blades take from the ground they hide,
 * z height of the camera above the ground, w distance from which on they get fewer more quickly. uLawnStand: area of the blades per square metre next to the camera, and at 1 m if they are one pixel wide.
 */
const nothing = new THREE.DataTexture(new Uint8Array(4), 1, 1); nothing.needsUpdate = true;
/** uLawnDrop, uLawnDropBox: picture of what the trees have dropped (src/world/vegetation/fallen.ts) and its place x0, z0, 1 / size; size 0 = none yet. */
export const lawnBlades = { uLawnBlades: { value: new THREE.Vector4(0, 0.6, 1.65, 0) }, uLawnStand: { value: new THREE.Vector2(0, 0) }, uLawnDrop: { value: nothing as THREE.Texture }, uLawnDropBox: { value: new THREE.Vector4() }, uLawnLoose: { value: new THREE.Vector2(0, 1) } };

/**
 * Where something lies flat on the grass, such as the blankets of people: five numbers each, x, z, turn about the vertical axis (radians, from +z towards +x), half width (along x at turn 0) and half length.
 * Whoever changes them adds 1 to `version`; the map of the blades is then drawn again round every place that is new or gone.
 */
export const lawnPress = { at: new Float32Array(5 * 160), count: 0, version: 0 };
/** The same for mats and blankets among the things of the campus (src/world/props.ts). */
export const lawnLaid = { at: new Float32Array(5 * 96), count: 0, version: 0 };

export const LAWN_GLSL = /* glsl */ `
#ifndef LAWN_GLSL
#define LAWN_GLSL
vec4 grNoise( vec2 p, float metres );
uniform vec4 uLawnBlades, uLawnDropBox; uniform vec2 uLawnStand, uLawnLoose; uniform sampler2D uLawnDrop;
/** Cool-season fescue that stays green in winter (the Quadrangle and the lawns round it); the other lawns turn to straw. */
float lawnCool( vec2 xz ) { vec2 q = ( xz - vec2( -25.0, -15.0 ) ) / vec2( 120.0, 95.0 ); return 1.0 - smoothstep( 0.85, 1.1, dot( q, q ) ); }

/** What grows where, 0 … 1 each: x lighter, coarser grass; y white clover; z thin, dry turf; w broad-leaved weeds. The outlines are as ragged as real ones. */
vec4 lawnKinds( vec2 xz, vec4 clouds, vec4 more ) {
	float wild = 1.0 - 0.7 * lawnCool( xz ), j = ( clouds.w - 0.5 ) * 0.34;
	float a = more.r * 0.55 + ( 1.0 - clouds.y ) * 0.45 + j, b = clouds.y * 0.62 + more.g * 0.38 + j * 0.8, c = ( 1.0 - clouds.x ) * 0.55 + ( 1.0 - more.r ) * 0.45 + j, d = more.g * 0.5 + more.r * 0.5 + j;
	return vec4( smoothstep( 0.52, 0.72, b ) * ( 0.4 + 0.6 * wild ), smoothstep( 0.63, 0.75, a + 0.03 * wild ), smoothstep( 0.62, 0.86, c ) * wild, smoothstep( 0.58, 0.76, d ) * wild );
}
/** A third look at the noise, turned and with another period, so that nothing repeats within sight. */
vec4 lawnMore( vec2 xz ) { return grNoise( mat2( 0.79, 0.61, - 0.61, 0.79 ) * xz, 26.7 ); }

/** Tone of the turf: patches of 0.2 to 15 m, clover, dry spots and the season. Mean 1 in summer. */
vec3 lawnTone( vec2 xz, vec4 clouds ) {
	vec4 more = lawnMore( xz ), k = lawnKinds( xz, clouds, more ); float big = clouds.x * 0.55 + more.r * 0.45;
	vec3 t = mix( vec3( 0.86, 0.92, 0.88 ), vec3( 1.13, 1.07, 1.05 ), smoothstep( 0.20, 0.70, big ) );
	t *= mix( vec3( 1.0 ), vec3( 1.13, 1.08, 0.95 ), k.x ) * mix( vec3( 1.0 ), vec3( 0.84, 0.95, 0.84 ), k.y ) * mix( vec3( 1.0 ), vec3( 1.30, 1.08, 1.30 ), k.z );
	float sleep = ( uEmSeason.w * 0.60 + uEmSeason.z * 0.10 ) * ( 1.0 - 0.75 * lawnCool( xz ) ), p = clouds.x * 0.43 + more.r * 0.27 + clouds.w * 0.35, dry = smoothstep( 0.62 - sleep, 0.95 - sleep * 0.55, p );
	t = mix( t, vec3( 2.05, 1.42, 1.70 ), dry * clamp( sleep * 1.7, 0.0, 1.0 ) );
	t = mix( t, vec3( 3.4, 1.85, 3.2 ), ( uEmSeason.z * 0.07 + uEmSeason.w * 0.13 ) * ( 0.6 + 0.8 * clouds.w ) ); // dead blades among the green ones
	return t * mix( vec3( 1.0 ), vec3( 0.96, 1.10, 0.92 ), uEmSeason.x );
}
/** Which way one looks at it (v = from the camera to the ground): at a flat view only the lit tips are seen, and against the sun they let light through. */
vec3 lawnView( vec3 v ) {
	float low = 1.0 - abs( v.y ), against = max( dot( v.xz, uEmSunDir.xz ), 0.0 );
	return ( 1.0 + 0.38 * low * low ) * mix( vec3( 1.0 ), vec3( 1.26, 1.20, 0.90 ), against * low );
}

/** So many of the blades next to the camera are still drawn at a distance; Turf.share in turf.ts reckons the same for its lists. Those that are left get wider. */
float lawnShare( float d ) { return min( 1.0, pow( 2.4 / d, 1.4 ) ) * min( 1.0, pow( uLawnBlades.w / d, 0.6 ) ) * ( 1.0 - 0.85 * smoothstep( 0.45, 1.0, d / max( uLawnBlades.x, 0.1 ) ) ); }
float lawnWide( float d ) { return 1.0 + 0.35 * smoothstep( uLawnBlades.w, uLawnBlades.w * 3.0, d ); }
/** Share of the ground that blades hide at this distance from the camera. */
float lawnCover( float dist ) {
	float r = dist / max( uLawnBlades.x, 0.1 ); if ( uLawnBlades.x < 1.0 || r > 1.0 ) return 0.0;
	float s = clamp( uLawnBlades.z / dist, 0.03, 1.0 ), area = lawnShare( dist ) * max( uLawnStand.x, uLawnStand.y * dist * lawnWide( dist ) ) * ( 1.0 - smoothstep( 0.75, 1.0, r ) );
	return 1.0 - exp( - area * ( sqrt( 1.0 - s * s ) + 0.7 * s ) / s );
}
/** Factor on the colour of the ground under the blades (dist = metres to the camera): the blades take the light, what is seen between them lies in their shade. */
float lawnUnder( float dist ) { return 1.0 - uLawnBlades.y * lawnCover( dist ); }
/** How bare the lawn is, 0 closed … 1 soil: corners cut by feet and deep shade (wear 0–1), a trace along paving (edge = metres to it). Closed almost everywhere. */
float lawnBare( vec2 xz, float wear, float edge, vec4 clouds ) {
	return smoothstep( 0.55, 1.05, wear * 1.15 + 0.16 * ( 1.0 - smoothstep( 0.0, 0.25, edge ) ) + ( clouds.y - 0.5 ) * 0.5 + ( clouds.w - 0.5 ) * 0.6 );
}
/** Drifts and thin places of fallen leaves, 1 to 6 m wide, as a factor on their amount: mean about 1. */
float lawnDrift( vec4 clouds ) { float p = smoothstep( 0.33, 0.70, clouds.y * 0.48 + clouds.z * 0.34 + ( 1.0 - clouds.x ) * 0.18 ); return 0.12 + 2.7 * p * p; }
/**
 * Wind, feet and tyres carry leaves to the rims of walks and beds and into the gutter: factor on their share. edge = metres to the end of this
 * ground, border = the paving ends at lawn or soil, street = a road or a car park, paved = any paving. The middle of walks stays clear.
 */
float lawnGather( float edge, bool border, bool street, bool paved ) {
	float e = max( edge, 0.0 ); if ( ! paved ) return 1.0 + 0.9 * exp( - e / 0.22 );
	return street ? 0.04 + 3.2 * exp( - e / 0.24 ) : border ? 0.04 + 3.0 * exp( - e / 0.15 ) : 0.08 + 1.4 * exp( - e / 0.15 );
}
float lawnGather( float edge, bool border, bool street ) { return lawnGather( edge, border, street, border || street ); }
/** Share of the lawn covered by fallen leaves (litter 0–1: how many trees shed them here). lawnDrop knows more: which trees. */
float lawnFall( float litter, vec4 clouds ) {
	return min( 1.0 - exp( - litter * ( 0.003 + 0.35 * uEmSeason.z + 0.06 * uEmSeason.w ) * lawnDrift( clouds ) ), 0.88 );
}
/**
 * Leaves on the ground: rgb their mean colour (linear), a the share of the ground they hide. Under a red maple they are red, under pines brown needles.
 * litter 0–1 as baked, forest 0 lawn or paving … 1 woodland floor (there it is what has fallen this autumn, on top of the older layer; out of season some brown ones).
 * In spring there are petals under cherries and dogwoods, in summer under crape myrtles: no leaf has so much blue in it.
 */
vec4 lawnDrop( vec2 xz, float litter, vec4 clouds, float forest ) {
	vec4 m = vec4( 0.62, 0.45, 0.20, litter * ( 0.008 + 0.75 * uEmSeason.z + 0.14 * uEmSeason.w ) / 3.0 ); if ( uLawnDropBox.z > 0.0 ) { vec2 q = ( xz + ( clouds.zw - 0.5 ) * 6.0 - uLawnDropBox.xy ) * uLawnDropBox.z; if ( all( equal( q, clamp( q, 0.0, 1.0 ) ) ) ) m = textureLod( uLawnDrop, q, 0.0 ); }
	float petal = smoothstep( 0.10, 0.18, m.b * m.b ), old = clamp( 1.05 - uEmSeason.z + ( clouds.w - 0.44 ) * 1.6 * uEmSeason.z, 0.0, 1.0 ) * ( 1.0 - petal ); vec3 c = mix( m.rgb * m.rgb, vec3( 0.160, 0.105, 0.062 ), old * 0.85 );
	return vec4( c, min( 1.0 - exp( - ( m.a * 3.0 * mix( 0.32, 1.0, forest ) + forest * litter * 0.22 * ( 1.0 - uEmSeason.z ) ) * lawnDrift( clouds ) ), 0.90 ) );
}
/** Share of leaves that the ground has to draw itself: next to the camera some of them lie there as real ones (uLawnLoose: their share, their distance). */
float lawnFlat( float share, float dist ) { float r = dist / max( uLawnLoose.y, 0.1 ); return max( share - uLawnLoose.x * ( 1.0 + 2.0 * ( 1.0 - smoothstep( 0.23, 0.60, r ) ) ) * ( 1.0 - smoothstep( 0.55, 1.0, r ) ), share * 0.15 ); }
#endif
`;
