import { PICTURE, USE_NAMES } from './uses.ts';
import { ID } from './table.ts';

/**
 * Glass: what a pane mirrors (sky from the environment map, a line of trees standing opposite, the ground), a film of dust, blinds or curtains,
 * and a room behind it, found by following the view ray into a box and looking the point up in a rendered picture (tools/buildings/textures/rooms.py).
 * Texture fetches of its own: macro, trees, room.
 */
export const GLASS_VARYINGS = 'varying highp vec4 vBUv; varying vec3 vBPane; varying vec3 vBT; flat varying vec4 vBEm; flat varying vec2 vBRoom;\n';
/** Shared by the glass and by the drawn windows of the opaque material (facade.glsl.ts). The g… globals describe the window at this pixel. */
export const ROOM_PARS = /* glsl */ `
uniform highp sampler2DArray uBRooms; uniform vec4 uBUse[ ${USE_NAMES.length * 2} ];
float gF0 = 0.085, gStained = 0.0, gFrost = 0.0; vec3 gClear = vec3( 0.88, 0.91, 0.88 ), gLead = vec3( 0.0 );
vec4 gUv;      // metres: u from the middle of the room, v above its floor, height of the ceiling, height of the window head
vec4 gEm;      // -, use, seed of the room, number of the window
vec2 gRoom;    // width of the room, number of the pane
vec3 gT;       // direction of u, world space

/** The value noise of the lighting core, its four corners in one go; half the instructions, which is half the time the shader takes to compile. */
float bNoise( vec2 p ) {
	vec2 i = floor( p ), f = p - i; f *= f * ( 3.0 - 2.0 * f ); vec4 X = fract( ( i.x + vec4( 0.0, 1.0, 0.0, 1.0 ) ) * 0.1031 ), Y = fract( ( i.y + vec4( 0.0, 0.0, 1.0, 1.0 ) ) * 0.1031 ), d = X * ( X + 2.0 * Y + 66.66 ) + 33.33 * Y;
	vec4 h = fract( ( X + Y + 2.0 * d ) * ( X + d ) ); h.xy = mix( h.xy, h.zw, f.y ); return mix( h.x, h.y, f.x );
}
vec4 bCorner( vec4 x, vec4 y ) { vec4 X = fract( x * 0.1031 ), Y = fract( y * 0.1031 ), d = X * ( X + 2.0 * Y + 66.66 ) + 33.33 * Y; return fract( ( X + Y + 2.0 * d ) * ( X + d ) ); }
/** Four of them at once, at the places ( x, y ). */
vec4 bNoise4( vec4 x, vec4 y ) {
	vec4 i = floor( x ), j = floor( y ), f = x - i, g = y - j; f *= f * ( 3.0 - 2.0 * f ); g *= g * ( 3.0 - 2.0 * g );
	return mix( mix( bCorner( i, j ), bCorner( i + 1.0, j ), f ), mix( bCorner( i, j + 1.0 ), bCorner( i + 1.0, j + 1.0 ), f ), g );
}
/** Mirror image: trees standing opposite, 17 m away where the view is narrow and 46 m where it is open; ground below, sky above. */
vec3 bMirror( vec3 sky, vec3 R, vec3 wp, vec3 N, vec4 vis ) {
	float open = smoothstep( 0.18, 0.46, emVis( vis, N ) ), k = mix( 17.0, 46.0, open ) / max( dot( R, N ), 0.06 ); vec2 q = vec2( dot( wp, gT ) + dot( R, gT ) * k, emHeight + R.y * k );
	float near = clamp( 1.5 - dot( vViewPosition, vViewPosition ) / 900.0, 0.0, 1.0 ); vec4 z = bNoise4( vec4( q.x * 7.1, q.x * 3.1, q.x * 0.13, q.x * 0.35 ), vec4( q.y * 7.1, q.y * 3.1, 3.7, q.y * 0.35 ) );
	float speck = mix( 0.5, z.x, near ); q += ( z.yx - 0.5 ) * vec2( 0.42, 0.30 ) * near;   // single leaves, finer than the picture
	vec2 t = texture( uBRooms, vec3( q.x / 48.0, 1.0 - clamp( q.y, 0.1, 23.9 ) / 24.0, ${PICTURE.trees}.0 ) ).rg;
	float bare = uEmSeason.w, solid = smoothstep( mix( 0.12, 0.62, bare ), mix( 0.40, 0.90, bare ), t.r + ( speck - 0.5 ) * 0.22 * near ) * step( q.y, 23.8 );
	float kind = z.z + 0.5 * z.w - 0.25; vec3 green = vec3( 0.048, 0.088, 0.024 ), fall = mix( green, mix( vec3( 0.19, 0.125, 0.026 ), vec3( 0.16, 0.060, 0.026 ), smoothstep( 0.55, 0.8, kind ) ), smoothstep( 0.25, 0.6, kind ) );
	vec3 leaf = uEmSeason.x * vec3( 0.075, 0.125, 0.032 ) + uEmSeason.y * green + uEmSeason.z * fall + bare * vec3( 0.075, 0.066, 0.056 );
	vec3 light = uEmSunColor * ( 0.12 + 0.75 * max( - dot( uEmSunDir, N ), 0.0 ) ) + emSkyIrradiance( vec3( 0.0, 1.0, 0.0 ) ) * 0.6;
	vec3 tree = leaf * ( 0.12 + 2.2 * t.g * ( 1.0 + ( speck - 0.5 ) * near ) ) * light * 0.31831, ground = emBounceRadiance( wp, vis );
	return mix( mix( sky, tree, solid ), ground, smoothstep( 0.6, - 0.6, q.y ) );
}
/** Light coming out of the window: the room, or the blind in front of it. e = irradiance on the outside of the pane. */
vec3 bInside( vec3 V, vec3 N, vec3 e ) {
	vec3 B = cross( N, gT ), d = vec3( dot( V, gT ), dot( V, B ), max( - dot( V, N ), 0.03 ) ); int u = int( gEm.y + 0.5 ) * 2; vec4 U0 = uBUse[ u ], U1 = uBUse[ u + 1 ];
	float W = gRoom.x, k = floor( gUv.x / W + 0.5 ), H = gUv.z; vec4 hs = bCorner( vec4( gEm.z * 1.7 + k * 13.1, gEm.w * 1.3 + k, 0.0, 0.0 ), vec4( gEm.y * 5.3 + 2.1, gEm.z * 3.1 + 7.0, 0.0, 0.0 ) ); float h = hs.x, hb = fract( h * 71.7 ), hc = fract( h * 389.3 );
	float lit = smoothstep( h - 0.015, h + 0.015, U0.w ) * mix( 0.045, 0.2, uEmNight ); vec3 lamp = ( hb > 0.82 ? vec3( 1.25, 0.96, 0.62 ) : U1.rgb ) * lit * ( 0.75 + 0.5 * hc );
	if ( gStained > 0.0 ) return gLead * ( lamp * 1.1 + e * 0.004 );
	if ( gFrost > 0.0 ) return lamp * 0.22;
	if ( abs( N.y ) > 0.6 ) return lamp * 0.35 + e * 0.012;
	vec3 p = vec3( ( gUv.x - k * W ) * 2.0 / W, gUv.y * 2.0 / H - 1.0, 0.0 ), q = d * vec3( 2.0 / W, 2.0 / H, 1.0 / U0.z ); vec2 s = vec2( q.x < 0.0 ? - 1.0 : 1.0, q.y < 0.0 ? - 1.0 : 1.0 ); q.xy = s * max( abs( q.xy ), 1e-4 );
	vec2 w2 = ( s - p.xy ) / q.xy; p += q * max( min( min( w2.x, w2.y ), 1.0 / q.z ), 0.0 ); vec2 w = p.xy / ( 1.0 + p.z ); if ( hb > 0.5 ) w.x = - w.x;
	vec3 x = texture( uBRooms, vec3( w * vec2( 0.5, - 0.5 ) + 0.5, U0.x + floor( hc * U0.y * 0.999 ) ) ).rgb, L = x / max( 1.0 - max( x.r, max( x.g, x.b ) ), 0.06 );
	vec3 room = L * lamp + min( L, 0.7 ) * e * 0.020 * ( 1.35 - p.z );
	float hw = hs.y, full = max( gUv.w - 0.7, 0.4 ), low = step( hw, U1.w ), drop = mix( 0.13 * step( 0.05, U1.w ), full * mix( 0.18, 1.0, fract( hw * 97.3 ) ), low );
	float yb = gUv.y + d.y / d.z * 0.06, a = yb - ( gUv.w - drop ), cover = clamp( a / ( fwidth( a ) + 1e-4 ) + 0.5, 0.0, 1.0 ) * step( 0.02, drop );
	float ph = yb / 0.027, sl = fract( ph ), vis = clamp( 1.4 - 2.2 * fwidth( ph ), 0.0, 1.0 ); vec3 cloth = vec3( 0.74, 0.72, 0.665 ); float tone = mix( 0.80, 0.60 + 0.42 * sl, vis ), through = 0.05 + 0.65 * vis * smoothstep( 0.10, 0.0, sl );
	if ( ( u == ${USE_NAMES.indexOf('bedroom') * 2} || u == ${USE_NAMES.indexOf('house') * 2} ) && fract( hw * 31.7 ) > 0.72 ) {   // curtains
		cloth = mix( vec3( 0.62, 0.55, 0.44 ), vec3( 0.24, 0.28, 0.38 ), step( 0.6, hc ) ); tone = 0.74 + 0.26 * sin( gUv.x * 41.0 + 2.2 * sin( gUv.x * 13.0 ) ) * clamp( 1.3 - 12.0 * fwidth( gUv.x ), 0.0, 1.0 ); through = 0.02; cover = step( 0.3, hc ) * low;
	}
	vec3 blind = cloth * tone * ( e * 0.27 + lamp * 0.42 );
	return mix( room, mix( blind, room, through ), cover ) * gClear;
}
`;
export const GLASS_PARS = /* glsl */ `
${GLASS_VARYINGS}uniform sampler2D uBMacro;
${ROOM_PARS}
/** Dust, lead and unevenness of the pane, before lighting. up = cross( normal, tangent ), all in view space. */
void bPane( inout vec3 albedo, inout float rough, inout vec3 n, vec3 T, vec3 Up ) {
	float h1 = emHash12( vec2( vBRoom.y * 3.1 + vBEm.w, vBEm.z + 0.7 ) ), h2 = fract( h1 * 57.31 ), h3 = fract( h1 * 913.7 );
	vec4 m = texture( uBMacro, vBUv.xy * vec2( 0.21, 0.27 ) + vec2( h1, h2 ) ); vec2 e = abs( vBPane.xy - 0.5 ) * 2.0, wave = ( m.rb - 0.5 ) * 0.022;
	rough = 0.04; float dust = 0.010 + 0.05 * max( m.b - 0.35, 0.0 ) + 0.03 * pow( max( e.x, e.y ), 9.0 ) + 0.045 * smoothstep( 0.22, 0.0, vBPane.y ) * ( 0.3 + m.g );
	if ( vBEm.x > ${(ID.stained_glass - 0.5).toFixed(1)} ) {
		gStained = 1.0; gLead = texture( uBRooms, vec3( vBUv.x / 1.5 + 0.5, - vBUv.y / 3.0, ${PICTURE.stained}.0 ) ).rgb; float lead = 1.0 - smoothstep( 0.004, 0.03, max( gLead.r, max( gLead.g, gLead.b ) ) );
		albedo = mix( gLead * 0.10 + 0.012, vec3( 0.115, 0.118, 0.12 ), lead ); rough = mix( 0.14, 0.62, lead ); wave = ( m.gb - 0.5 ) * 0.16; gF0 = mix( 0.06, 0.03, lead );
	} else if ( vBEm.x > ${(ID.glass_frosted - 0.5).toFixed(1)} ) { gFrost = 1.0; albedo = vec3( 0.44, 0.47, 0.46 ); rough = 0.42; gF0 = 0.05; }
	else {
		albedo = vec3( 0.92, 0.87, 0.78 ) * dust;
		if ( vBEm.x > ${(ID.glass_dark - 0.5).toFixed(1)} ) { gF0 = 0.19; gClear = vec3( 0.20, 0.23, 0.25 ); wave *= 0.35; }
		else if ( vBEm.x > ${(ID.glass_curtain - 0.5).toFixed(1)} ) { gF0 = 0.125; gClear = vec3( 0.66, 0.74, 0.72 ); wave *= 0.35; }
	}
	wave += ( vec2( h1, h2 ) - 0.5 ) * 0.012 + ( vBPane.xy - 0.5 ) * ( h3 - 0.35 ) * 0.016;
	if ( uEmWeather.w > 0.01 ) { vec4 r = texture( uBMacro, vBUv.xy * vec2( 1.1, 0.45 ) + vec2( h2, uEmTime * 0.05 ) ); wave += ( r.ag - 0.5 ) * 0.10 * uEmWeather.w; rough += 0.10 * uEmWeather.w; }
	n = normalize( n + T * wave.x + Up * wave.y );
}
`;

export const GLASS_NORMAL = /* glsl */ `
	{ gUv = vBUv; gEm = vBEm; gRoom = vBRoom; gT = vBT; vec3 bT = ( viewMatrix * vec4( vBT, 0.0 ) ).xyz; bPane( diffuseColor.rgb, roughnessFactor, normal, bT, cross( nonPerturbedNormal, bT ) ); }
`;
/** Replaces the line of the lighting core that starts the sunlight of a pixel. */
export const GLASS_SUN = 'float bNL = dot( emGeoN, uEmSunDir ), emSun = emCloudShadow( emWorldPos ) * smoothstep( 0.0, 0.09, bNL );';
/** Replaces the core's mix of sky and bounce in lights_fragment_maps. */
export const GLASS_MIRROR = 'iblRadiance = bMirror( iblRadiance, emR, emWorldPos, emGeoN, emVisC );';
/** Runs at aomap_fragment, when all light has been gathered. */
export const GLASS_END = /* glsl */ `
	{
		vec3 gV = normalize( emWorldPos - cameraPosition ); float gF = gF0 + ( 1.0 - gF0 ) * pow( 1.0 - clamp( - dot( gV, emN ), 0.0, 1.0 ), 4.3 ), gAO = 0.25 + 0.75 * vBPane.z;
		vec3 gE = directLight.color * max( dot( emGeoN, uEmSunDir ), 0.0 ) + irradiance;
		reflectedLight.indirectSpecular = radiance * gF * gAO; reflectedLight.directSpecular = min( reflectedLight.directSpecular * 2.0, vec3( 24.0 ) );
		totalEmissiveRadiance += bInside( gV, emGeoN, gE ) * ( 1.0 - gF );
	}
`;
