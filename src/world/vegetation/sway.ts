/**
 * How plants move: one field over the whole campus, times the amplitude (metres at wind 1) of the point that moves.
 * Leaves, wood and grass blades use it in their vertex shaders; the temporal filter can use the very same function to follow them.
 *
 * A plant writes `1 + amplitude` into the alpha channel of the scene when `sway.motionVectors` is set (the temporal pass sets it when it
 * reads the channel that way). A pixel at world position w has then moved since the last frame by
 *   ( alpha - 1 ) * ( emSway( w, uEmTime ) - emSway( w, time of the last frame ) ).
 * Without that the plants write an alpha a little below 1, which makes the filter forget sooner.
 */
export const sway = { motionVectors: false };

/** Needs `uniform highp float uEmTime` only for the callers; uses `uniform vec4 uEmWind` (direction xz, strength, gustiness). */
export const SWAY_GLSL = /* glsl */ `
vec3 emSway( vec3 p, float t ) {
	vec2 d = uEmWind.xy; float u = dot( p.xz, d ), v = dot( p.xz, vec2( - d.y, d.x ) ), g = 0.5 + 0.5 * sin( u * 0.045 - t * 0.8 + 1.7 * sin( v * 0.031 + t * 0.19 ) ), f = uEmWind.z * ( 0.45 + uEmWind.w * 1.7 * g * g );
	vec3 q = p * vec3( 0.9, 0.7, 0.9 );
	return f * ( vec3( d.x, - 0.10, d.y ) * ( 0.85 + 0.85 * sin( t * 1.5 + u * 0.06 ) ) + vec3( sin( t * 2.1 + q.x + q.y * 0.5 ), 0.8 * sin( t * 1.7 + q.z + q.x * 0.6 ), sin( t * 2.5 + q.z - q.y * 0.4 ) ) );
}
`;
