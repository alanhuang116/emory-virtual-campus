import { SASH_DRAW } from './format.ts';
import { LAMP_LEVEL, PICTURE, USE_NAMES } from './uses.ts';
import { ID } from './table.ts';

/**
 * Glass: what a pane mirrors (sky from the environment map, a line of trees standing opposite, the ground), a film of dust, blinds or curtains,
 * and a room behind it, found by following the view ray into a box and looking the point up in a rendered picture (tools/buildings/textures/rooms.py).
 * Texture fetches of its own: macro, trees, room.
 */
/** vBSash: the bars that are drawn on a pane, two halves in each number: lights across and up, widths of bar and frame, colour, 1 if there are any. */
export const GLASS_VARYINGS = 'varying highp vec4 vBUv; varying vec3 vBPane; varying vec4 vBT;   /* w: SUNNY */ flat varying vec4 vBEm; flat varying vec2 vBRoom; flat varying highp uvec4 vBSash;\n';
/** Shared by the glass and by the drawn windows of the opaque material (facade.glsl.ts). The g… globals describe the window at this pixel. Needs uBMacro. */
export const ROOM_PARS = /* glsl */ `
uniform highp sampler2DArray uBRooms; uniform vec4 uBUse[ ${USE_NAMES.length * 2} ];
float gF0 = 0.085, gFar = 1.0, gStained = 0.0, gFrost = 0.0; vec3 gClear = vec3( 0.88, 0.91, 0.88 ), gLead = vec3( 0.0 ), gTint = vec3( 1.0 );
vec4 gUv;      // metres: u from the middle of the room, v above its floor, height of the ceiling, height of the window head
vec4 gEm;      // -, use, seed of the room, number of the window
vec2 gRoom;    // width of the room, number of the pane
vec2 gFw;      // size of the pixel along u and v, metres
vec3 gT;       // direction of u, world space

vec4 bCorner( vec4 x, vec4 y ) { vec4 X = fract( x * 0.1031 ), Y = fract( y * 0.1031 ), d = X * ( X + 2.0 * Y + 66.66 ) + 33.33 * Y; return fract( ( X + Y + 2.0 * d ) * ( X + d ) ); }
/** Mirror image: trees standing opposite, 17 m away where the view is narrow and 46 m where it is open, more trees in the distance behind them; ground below, sky above. */
vec3 bMirror( vec3 sky, vec3 R, vec3 wp, vec3 N, vec4 vis ) {
	float open = smoothstep( 0.18, 0.46, emVis( vis, N ) ), bare = uEmSeason.w, k = mix( 17.0, 46.0, open ) * gFar / max( dot( R, N ), 0.06 ); vec2 q = vec2( dot( wp, gT ) + dot( R, gT ) * k, emHeight + R.y * k );
	float near = clamp( 1.5 - dot( vViewPosition, vViewPosition ) / 900.0, 0.0, 1.0 ); vec2 fx = vec2( gFw.x * ( 1.0 + k / length( vViewPosition ) ), 0.0 ), fy = fx.yx; vec4 z = ( textureGrad( uBMacro, vec2( q.x + 0.31 * q.y, q.y - 0.31 * q.x ) * 0.37, fx * 0.37, fy * 0.37 ) - 0.5 ) * near; vec2 y = textureLod( uBMacro, q * 0.0163, 3.5 ).rb;   // single leaves, finer than the picture; which tree
	q += z.br * vec2( 0.30, 0.22 ); fx.x = max( fx.x, 0.55 * near * ( 1.0 - bare ) ); vec2 t = textureGrad( uBRooms, vec3( q.x / 48.0, 1.0 - clamp( q.y, 0.1, 23.9 ) / 24.0, ${PICTURE.trees}.0 ), fx / 48.0, fx.yx / 24.0 ).rg;   // close by the picture only says how dense the leaves are
	float cut = ( z.b * 1.15 + z.a * 0.30 + z.r * 0.35 ) * smoothstep( 0.0, 0.25, t.r ) /* leaves only where there is a tree, no dark specks in the sky beside it */, solid = smoothstep( mix( 0.16, 0.62, bare ), mix( 0.38, 0.90, bare ), t.r + cut * mix( 1.0, 0.3, bare ) ) * step( q.y, 23.8 );
	float kind = y.x + 0.5 * y.y - 0.25; vec3 green = vec3( 0.048, 0.088, 0.024 ), fall = mix( green, mix( vec3( 0.19, 0.125, 0.026 ), vec3( 0.16, 0.060, 0.026 ), smoothstep( 0.55, 0.8, kind ) ), smoothstep( 0.25, 0.6, kind ) );
	vec3 leaf = uEmSeason.x * vec3( 0.075, 0.125, 0.032 ) + uEmSeason.y * green + uEmSeason.z * fall + bare * vec3( 0.075, 0.066, 0.056 );
	vec3 light = uEmSunColor * ( 0.12 + 0.62 * max( - dot( uEmSunDir, N ), 0.0 ) ) + emSkyIrradiance( vec3( 0.0, 1.0, 0.0 ) ) * 0.6;
	leaf *= light * 0.31831; vec3 tree = leaf * ( 0.12 + 2.2 * t.g * ( 1.0 + 1.6 * z.b + 0.8 * z.a ) ), ground = emBounceRadiance( wp, vis );
	sky = mix( leaf * ( 0.62 + 0.5 * z.b + 0.6 * z.r ) + sky * 0.07, sky, smoothstep( - 0.7, 0.7, q.y - 3.5 - 7.0 * y.x + z.b * 1.5 + z.r * 2.0 ) );
	return mix( mix( sky, tree, solid ), ground, smoothstep( 0.6, - 0.6, q.y ) );
}
${LAMP_LEVEL}/** Light coming out of the window: the room, or the blind in front of it. e = irradiance on the outside of the pane. */
vec3 bInside( vec3 V, vec3 N, vec3 e ) {
	vec3 d = vec3( dot( V, gT ), dot( V, cross( N, gT ) ), max( - dot( V, N ), 0.03 ) ); int u = int( gEm.y + 0.5 ) * 2; vec4 U0 = uBUse[ u ], U1 = uBUse[ u + 1 ]; float W = gRoom.x, k = floor( gUv.x / W + 0.5 );
	vec2 h = bCorner( vec4( gEm.z * 1.7 + k * 13.1, gEm.w * 1.3 + k, 0.0, 0.0 ), vec4( gEm.y * 5.3 + 2.1, gEm.z * 3.1 + 7.0, 0.0, 0.0 ) ).xy; vec4 r = fract( h.xxyy * vec4( 71.7, 389.3, 97.3, 31.7 ) );   // light in the room, blind; colour of the lamps, which picture, how far the blind is down, curtains instead
	vec3 lamp = ( r.x > 0.82 ? vec3( 1.25, 0.96, 0.62 ) : U1.rgb ) * ( smoothstep( h.x - 0.015, h.x + 0.015, U0.w ) * bLamps() * ( 0.75 + 0.5 * r.y ) );
	vec3 p = vec3( ( gUv.x - k * W ) * 2.0 / W, gUv.y * 2.0 / gUv.z - 1.0, 0.0 ), q = d / vec3( 0.5 * W, 0.5 * gUv.z, U0.z ); vec2 s = vec2( q.x < 0.0 ? - 1.0 : 1.0, q.y < 0.0 ? - 1.0 : 1.0 ); q.xy = s * max( abs( q.xy ), 1e-4 );
	vec2 w = ( s - p.xy ) / q.xy; p += q * max( min( min( w.x, w.y ), 1.0 / q.z ), 0.0 ); w = p.xy / ( 1.0 + p.z ); if ( r.x > 0.5 ) w.x = - w.x;
	vec3 x = textureGrad( uBRooms, vec3( w * vec2( 0.5, - 0.5 ) + 0.5, U0.x + floor( r.y * U0.y * 0.999 ) ), vec2( 0.7 * gFw.x / W, 0.0 ), vec2( 0.0, 0.7 * gFw.y / gUv.z ) ).rgb, L = x / max( 1.0 - max( x.r, max( x.g, x.b ) ), 0.06 );
	vec3 room = L * lamp + min( L, 0.7 ) * e * gClear * ( 0.020 * ( 1.35 - p.z ) );
	float yb = gUv.y + d.y / d.z * 0.06, low = step( h.y, U1.w ), drop = mix( 0.13 * step( 0.05, U1.w ), max( gUv.w - 0.7, 0.4 ) * mix( 0.18, 1.0, r.z ), low ), cover = clamp( ( yb - gUv.w + drop ) / gFw.y + 0.5, 0.0, 1.0 ) * step( 0.02, drop );
	float sl = fract( yb / 0.027 ), vis = clamp( 1.4 - 81.0 * gFw.y, 0.0, 1.0 ), tone = mix( 0.80, 0.60 + 0.42 * sl, vis ), through = 0.05 + 0.65 * vis * smoothstep( 0.10, 0.0, sl ); vec3 cloth = vec3( 0.74, 0.72, 0.665 );
	if ( r.w > 0.72 && ( u == ${USE_NAMES.indexOf('bedroom') * 2} || u == ${USE_NAMES.indexOf('house') * 2} ) ) {   // curtains
		cloth = r.y > 0.6 ? vec3( 0.24, 0.28, 0.38 ) : vec3( 0.62, 0.55, 0.44 ); tone = 0.74 + 0.26 * sin( gUv.x * 41.0 + 2.2 * sin( gUv.x * 13.0 ) ) * clamp( 1.3 - 12.0 * gFw.x, 0.0, 1.0 ); through = 0.02; cover = step( 0.3, r.y ) * low;
	}
	room = mix( room, cloth * tone * ( e * gClear * 0.13 + lamp * 0.42 ), cover * ( 1.0 - through ) ) * gClear;   // behind two panes, slats half open: in the sun a white blind is grey beside the wall
	#ifdef B_GLASS
		if ( abs( N.y ) > 0.6 ) room = lamp * 0.35 + e * 0.012; if ( gFrost > 0.0 ) room = lamp * 0.22; if ( gStained > 0.0 ) room = gLead * ( lamp * 1.1 + e * 0.004 );
	#endif
	return room;
}
`;
export const GLASS_PARS = /* glsl */ `
${GLASS_VARYINGS}uniform sampler2D uBMacro; float gBar = 0.0;   // share of the pixel that is bar or frame, not glass
${SASH_DRAW}${ROOM_PARS}
/** Share of a pixel px wide that a stripe of width w covers whose middle is x away. */
float bStripe( float x, float w, float px ) { vec2 c = clamp( vec2( x + 0.5 * px, x - 0.5 * px ), - 0.5 * w, 0.5 * w ); return ( c.x - c.y ) / px; }
/** What stands behind a footbridge, seen through both of its glass fronts: a row of trees 24 m beyond it, simpler than bMirror(), which takes long to compile. at: from the pane to where the view leaves the bridge. */
vec3 bBeyond( vec3 sky, vec3 V, vec3 at ) {
	float y = emHeight + at.y + V.y * 24.0; vec4 m = textureLod( uBMacro, vec2( dot( at, gT ) + dot( V, gT ) * 24.0, y ) * 0.045, 2.0 );
	vec3 leaf = ( uEmSeason.x * vec3( 0.075, 0.125, 0.032 ) + uEmSeason.y * vec3( 0.048, 0.088, 0.024 ) + uEmSeason.z * vec3( 0.11, 0.095, 0.026 ) + uEmSeason.w * vec3( 0.075, 0.066, 0.056 ) ) * ( uEmSunColor * 0.16 + uEmSH[ 0 ] * 1.1 );
	return mix( leaf * ( 0.16 + 0.5 * m.b ), sky, smoothstep( - 0.9, 0.9, y - 5.0 - 13.0 * m.r + 4.0 * ( m.b - 0.5 ) ) );
}
/**
 * Behind the glass of a footbridge (uses skyway, gallery, tube; measured and seen on the bridge over Clifton Road). One room = one field of the truss, whose tubes stand 0.6 m behind both glass
 * fronts and rise toward the middle of the field. Ceiling with a row of lamps along both edges where the truss comes down, floor, and beyond them the glass of the other side with what stands
 * behind the bridge (skyway) or the wall of the house (gallery). Seed + 128: lamps close under the ceiling; seed + 64: a white partition, 1.8 m high, runs along the middle. A tube with a seed above 191 gets no light from lamps.
 * e = irradiance on the outside of the pane.
 */
vec3 bBridge( vec3 V, vec3 N, vec3 e ) {
	int u = int( gEm.y + 0.5 ), f = int( gEm.z + 0.5 ); vec3 lamp = uBUse[ u * 2 + 1 ].rgb * mix( 0.045, 0.2, uEmNight ), lit = lamp * 0.85, day = ( emSkyIrradiance( vec3( 0.0, 1.0, 0.0 ) ) * 0.30 + uEmSunColor * ( max( uEmSunDir.y, 0.0 ) * emShade * 0.12 ) ) * 0.31831, paint = vec3( 0.62, 0.63, 0.57 );
	if ( gClear.x < 0.1 ) return e * 0.004 + lit * 0.004;   // dark glass in front of a floor or of the space above a ceiling
	if ( u == ${USE_NAMES.indexOf('tube')} ) { float a = clamp( gUv.y - 10.0, - 1.0, 1.0 ), r = sqrt( 1.0 - a * a ); return paint * gClear * ( e * gClear * 0.2 * clamp( 0.75 * r + 0.65 * a, 0.08, 1.0 ) + day * ( 0.25 + 0.15 * r ) + lit * ( f > 191 ? 0.0 : f > 127 ? 0.22 : 0.15 + 0.6 * r ) ); }
	vec3 d = vec3( dot( V, gT ), dot( V, cross( N, gT ) ), max( - dot( V, N ), 0.03 ) ); vec2 s = d.xy / d.z, px = gFw * ( 1.0 + 5.0 / length( vViewPosition ) ), q = gUv.xy + s * 2.4; float D = uBUse[ u * 2 ].z, W = gRoom.x - 0.7, H = gUv.z, h = H - ( f > 127 ? 0.12 : 0.92 ), up = s.y < 0.0 ? min( s.y, - 0.02 ) : s.y + 0.08, t = ( up > 0.0 ? h - gUv.y : - gUv.y ) / up;
	vec3 roof = 0.06 * ( day + lit ), c = up < 0.0 ? vec3( 0.20, 0.19, 0.18 ) * ( day + lit + e * 0.05 ) : t < 0.6 || t > D - 0.5 ? roof : vec3( 0.55, 0.56, 0.54 ) * ( day * 0.45 + lit * ( 0.55 + 0.6 / ( 1.0 + 9.0 * min( t - 0.6, D - 0.5 - t ) ) ) );
	if ( t > 2.4 && ( f & 64 ) > 0 && q.y < 1.8 ) c = vec3( 0.74, 0.74, 0.70 ) * ( e * 0.12 * ( 1.0 - 0.5 * bStripe( ( fract( q.x / 1.17 ) - 0.5 ) * 1.17, 0.22, px.x ) ) + day * 0.6 + lit * ( 0.62 + 0.16 * q.y ) );
	else if ( t > D ) {
		q = gUv.xy + s * D; if ( u == ${USE_NAMES.indexOf('gallery')} ) c = vec3( 0.66, 0.63, 0.55 ) * ( e * 0.02 + day * 0.3 + lit * ( 0.36 + 0.11 * q.y ) ) * ( 1.0 - 0.45 * bStripe( ( fract( q.x / W + 0.21 ) - 0.5 ) * W, 1.7, px.x ) * step( q.y, 2.35 ) ); else {
			vec3 sky = mix( uEmFogColor, emSkyIrradiance( normalize( vec3( V.x, abs( V.y ) + 0.2, V.z ) ) ) * 0.31831, smoothstep( 0.0, 0.5, V.y ) );
			c = mix( bBeyond( sky, V, V * ( D / d.z ) ) * gClear, 0.4 * ( day + lit ), max( bStripe( ( fract( q.x / 1.17 ) - 0.5 ) * 1.17, 0.13, px.x ), bStripe( q.y - 0.9, 0.05, px.y ) ) );
			q -= s * 0.6; float k = abs( fract( q.x / W ) * 2.0 - 1.0 ), w = 2.0 * h / W; c = mix( c, paint * ( day * 0.5 + lit * 0.7 ), bStripe( h * k - q.y, 0.25 * sqrt( 1.0 + w * w ), px.y ) );
		}
	}
	if ( up > 0.0 && t > 0.0 && t < D ) c = mix( c, lamp * 20.0, bStripe( min( abs( t - 0.6 ), abs( t - D + 0.5 ) ), 0.09 + 0.05 / up, px.y / up ) * bStripe( ( fract( ( gUv.x + s.x * t ) / W ) - 0.5 ) * W, W - 2.3, px.x ) );
	return c * gClear;
}
/** Dust, lead and unevenness of the pane, before lighting. up = cross( normal, tangent ), all in view space. */
void bPane( inout vec3 albedo, inout float rough, inout vec3 n, vec3 T, vec3 Up ) {
	float h1 = emHash12( vec2( vBRoom.y * 3.1 + vBEm.w, vBEm.z + 0.7 ) ), h2 = fract( h1 * 57.31 ), h3 = fract( h1 * 913.7 );
	vec4 m = texture( uBMacro, vBUv.xy * vec2( 0.21, 0.27 ) + vec2( h1, h2 ) ); vec2 e = min( abs( vBPane.xy - 0.5 ) * 2.0, 1.0 ), wave = ( m.rb - 0.5 ) * 0.022;
	rough = 0.04; float dust = 0.005 + 0.028 * max( m.b - 0.35, 0.0 ) + 0.02 * pow( max( e.x, e.y ), 9.0 ) + 0.03 * smoothstep( 0.22, 0.0, vBPane.y ) * ( 0.3 + m.g );
	bool teal = vBEm.x > ${(ID.glass_teal - 0.5).toFixed(1)}; if ( ! teal && vBEm.x > ${(ID.stained_glass - 0.5).toFixed(1)} ) {
		gStained = 1.0; gLead = texture( uBRooms, vec3( vBUv.x / 1.5 + 0.5, - vBUv.y / 3.0, ${PICTURE.stained}.0 ) ).rgb; float lead = 1.0 - smoothstep( 0.004, 0.03, max( gLead.r, max( gLead.g, gLead.b ) ) );
		albedo = mix( gLead * 0.10 + 0.012, vec3( 0.115, 0.118, 0.12 ), lead ); rough = mix( 0.14, 0.62, lead ); wave = ( m.gb - 0.5 ) * 0.16; gF0 = mix( 0.06, 0.03, lead );
	} else if ( ! teal && vBEm.x > ${(ID.glass_frosted - 0.5).toFixed(1)} ) { gFrost = 1.0; albedo = vec3( 0.20, 0.215, 0.21 ); rough = 0.42; gF0 = 0.05; }
	else {
		albedo = vec3( 0.92, 0.87, 0.78 ) * dust;
		if ( vBEm.x > ${(ID.glass_petrol - 0.5).toFixed(1)} ) { gF0 = 0.20; gClear = vec3( 0.40, 0.54, 0.47 ); gTint = vec3( 0.34, 0.96, 0.84 ); wave *= 0.35; } else if ( vBEm.x > ${(ID.glass_blue - 0.5).toFixed(1)} ) { gF0 = 0.28; gClear = vec3( 0.34, 0.48, 0.52 ); gTint = vec3( 0.80, 0.97, 1.10 ); wave *= 0.35; } else if ( teal ) { gF0 = 0.14; gClear = vec3( 0.30, 0.55, 0.52 ); wave *= 0.35; } else if ( vBEm.x > ${(ID.glass_dark - 0.5).toFixed(1)} ) { gF0 = 0.19; gClear = vec3( 0.14, 0.158, 0.17 ); wave *= 0.35; }
		else if ( vBEm.x > ${(ID.glass_curtain - 0.5).toFixed(1)} ) { gF0 = 0.125; gClear = vec3( 0.66, 0.74, 0.72 ); wave *= 0.35; }
		if ( vBEm.y > ${(USE_NAMES.indexOf('skyway') - 0.5).toFixed(1)} ) { gFar = 3.5; albedo *= 0.4; if ( vBEm.x > ${(ID.glass_petrol - 0.5).toFixed(1)} ) gClear = vec3( 0.60, 0.95, 0.80 ); else { gF0 = 0.30; gClear = ! teal && vBEm.x > ${(ID.glass_dark - 0.5).toFixed(1)} ? vec3( 0.02 ) : vec3( 0.55, 0.72, 0.72 ); gTint = vec3( 0.62, 0.97, 1.08 ); } }
	}
	wave += ( vec2( h1, h2 ) - 0.5 ) * 0.012 + ( clamp( vBPane.xy, 0.0, 1.0 ) - 0.5 ) * ( h3 - 0.35 ) * 0.016;
	if ( uEmWeather.w > 0.01 ) { vec4 r = texture( uBMacro, vBUv.xy * vec2( 1.1, 0.45 ) + vec2( h2, uEmTime * 0.05 ) ); wave += ( r.ag - 0.5 ) * 0.10 * uEmWeather.w; rough += 0.10 * uEmWeather.w; }
	n = normalize( n + T * wave.x + Up * wave.y );
}
`;

export const GLASS_NORMAL = /* glsl */ `
	{ gUv = vBUv; gEm = vBEm; gRoom = vBRoom; gT = vBT.xyz; gFw = max( fwidth( vBUv.xy ), 1e-4 ); vec3 bT = ( viewMatrix * vec4( vBT.xyz, 0.0 ) ).xyz; bPane( diffuseColor.rgb, roughnessFactor, normal, bT, cross( nonPerturbedNormal, bT ) );
		vec2 bW = max( fwidth( vBPane.xy ), 1e-6 ), bC = unpackHalf2x16( vBSash.w ); if ( bC.y > 0.5 ) { gBar = bBars( vBPane.xy, bW, gFw, vec4( unpackHalf2x16( vBSash.x ), unpackHalf2x16( vBSash.y ) ) ); diffuseColor.rgb = mix( diffuseColor.rgb, vec3( unpackHalf2x16( vBSash.z ), bC.x ), gBar ); roughnessFactor = mix( roughnessFactor, 0.55, gBar ); normal = normalize( mix( normal, nonPerturbedNormal, gBar ) ); } }
`;
/** Replaces the line of the lighting core that starts the sunlight of a pixel. */
export const GLASS_SUN = 'float bNL = dot( emGeoN, uEmSunDir ), emSun = emCloudShadow( emWorldPos ) * smoothstep( 0.0, 0.09, bNL );';
/** Replaces the core's mix of sky and bounce in lights_fragment_maps. */
export const GLASS_MIRROR = 'iblRadiance = bMirror( iblRadiance, emR, emWorldPos, emGeoN, emVisC );';
/** Runs at aomap_fragment, when all light has been gathered. */
export const GLASS_END = /* glsl */ `
	{
		vec3 gV = normalize( emWorldPos - cameraPosition ); float gF = gF0 + ( 1.0 - gF0 ) * pow( 1.0 - clamp( - dot( gV, emN ), 0.0, 1.0 ), 4.3 ), gAO = 0.25 + 0.75 * clamp( vBPane.z, 0.0, 1.0 );
		vec3 gE = directLight.color * max( dot( emGeoN, uEmSunDir ), 0.0 ) + irradiance;
		reflectedLight.indirectSpecular = radiance * gTint * ( gF * gAO * ( 1.0 - gBar ) ); reflectedLight.directSpecular = min( reflectedLight.directSpecular * ( ( 2.0 - gBar ) * bBeam() ), vec3( 24.0 ) );
		totalEmissiveRadiance += ( vBEm.y > ${(USE_NAMES.indexOf('skyway') - 0.5).toFixed(1)} ? bBridge( gV, emGeoN, gE ) : bInside( gV, emGeoN, gE ) ) * ( ( 1.0 - gF ) * ( 1.0 - gBar ) );
	}
`;
