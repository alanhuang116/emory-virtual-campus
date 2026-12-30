import { EM_LENS_VERTEX, EM_PARS } from '../../render/globals.ts';
import { SKY_MIRROR } from './clear.glsl.ts';
import { STYLES } from './facade.glsl.ts';
import { DECODE, SASH_DRAW, SASH_READ } from './format.ts';
import { AMBIENT, evenMean, SUNNY, tintOf } from './opaque.glsl.ts';
import { ID, LAYER } from './table.ts';
import { LAMP_LEVEL, ROOM_TONE, USE_NAMES } from './uses.ts';

/**
 * One short program for everything a building is made of: walls, roofs, patterns, drawn windows and glass. For phones and old laptops (tiers mini and low).
 * Light from the sky, from the ground and from lamps, haze, wetness, mirror image and the rooms behind the windows are worked out at the corners of the triangles with the
 * formulas of the long programs; a pixel only looks up the picture of its material, the map of blotches and the shadow map, and draws joints and windows.
 */
const VARYINGS = /* glsl */ `
varying highp vec4 vBUv;    // u, v; walls: height above ground, rain streaks (negative: snow); drawn windows: w = height at which the pane mirrors; glass: place in the mirror image, height above the head of the window, u from the middle of the room
varying vec4 vBAmb;         // light from everywhere but the sun / PI, share of the sun / PI
varying vec4 vBFog;         // haze between here and the eye: its light, its share
varying vec4 vBMir;         // sky mirrored by the surface; share of light that a pane mirrors, 0 = no pane
varying highp vec4 vBAt;    // world x and z a little in front of the wall, share of the light of the lamps that comes back / PI, height above the ground
varying highp float vBY;    // height in the world
flat varying highp uvec4 vBK; flat varying highp uvec4 vBG;   // the material: colour, layer | 1/size, contrast, bias, saturation; cell, shift, joint | darkness of the joint, tone, dirt, clouds; glass: colour, -9 | width of the room, head of the window; seed of the room, number of the window
flat varying vec4 vBFac;    // width of a bay, height of a storey, first row of windows + 4 | rows << 4, style; without windows: 0, seed, roof; glass: -, 1 frosted + 2 lies flat, use
varying highp vec2 vBPane;  // place in a pane 0…1, for its bars; they are told by vBG: lights across and up, widths of bar and frame | colour, 1 if there are any
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
	varying highp vec3 vBSh0;
	#if NUM_DIR_LIGHT_SHADOWS > 1
		varying highp vec3 vBSh1;
	#endif
	#if NUM_DIR_LIGHT_SHADOWS > 2
		varying highp vec3 vBSh2;
	#endif
	#ifdef EM_MOVERS
		varying highp vec3 vBMv;
	#endif
#endif
`;

export const SIMPLE_VERTEX = /* glsl */ `
${EM_PARS}
${EM_LENS_VERTEX}
${DECODE}
${AMBIENT}
${SUNNY}
${SASH_READ}
${VARYINGS}
uniform highp sampler2D uBSimple;
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
	/** Place in a shadow map, lifted off the surface by as much as its slope demands (bSunShadow in material.ts). */
	vec3 bCast( int k, vec3 p, vec3 n ) {
		highp mat4 S = uEmCascade[ k ]; mat3 M = mat3( S ); vec3 g = M * n, a = vec3( M[ 0 ].x, M[ 1 ].x, M[ 2 ].x ), b = vec3( M[ 0 ].z, M[ 1 ].z, M[ 2 ].z ); float bb = dot( b, b ); vec2 slope = g.xy * ( bb / ( dot( a, a ) * max( - g.z, 0.16 * sqrt( bb ) ) ) );
		vec3 c = ( S * vec4( p, 1.0 ) ).xyz; c.z += uEmCascadeFit[ k ].x * 0.4 - ( abs( slope.x ) + abs( slope.y ) ) / uEmCascadeFit[ k ].z * 0.9; return c;
	}
#endif
${SKY_MIRROR}
${LAMP_LEVEL}void main() {
	vec3 p = bPosition(), n = bNormal(), T = bAxis( n ), sun = uEmSunDir, V = p - cameraPosition; gl_Position = projectionMatrix * ( viewMatrix * vec4( p, 1.0 ) );
	// numbers from 200 on stand for the bars of a window or for a material: a pane has the width of its room in the low byte of z, everything else the high byte of u (|u| < 256 m) or nothing
	float aux = floor( fUv.z / 256.0 ), wide = mod( fUv.z, 256.0 ), kind; bool solid = wide < 0.5 || abs( wide - 127.5 ) < 2.0; vec4 grid; vec3 bar; bool barred = bSash( solid ? 0.0 : fEm.x, floor( aux / 16.0 ), floor( fUv.w / 256.0 ), kind, grid, bar ); if ( solid ) kind = fEm.x; vBPane = vec2( 0.0 );
	int id = int( kind + 0.5 ); vec4 L0 = texelFetch( uBSimple, ivec2( 0, id ), 0 ), L1 = texelFetch( uBSimple, ivec2( 1, id ), 0 ), L2 = texelFetch( uBSimple, ivec2( 2, id ), 0 ), L3 = texelFetch( uBSimple, ivec2( 3, id ), 0 ), L4 = texelFetch( uBSimple, ivec2( 4, id ), 0 ), L5 = texelFetch( uBSimple, ivec2( 5, id ), 0 );
	float d = length( V ), ao = 1.0, w = 0.0; V /= max( d, 1e-4 ); vec3 R = reflect( V, n ), W = n, t = T; float graze = pow( 1.0 - clamp( - dot( V, n ), 0.0, 1.0 ), 4.3 );
	bool glass = L0.w < - 8.5; vec4 fac = vec4( 0.0 ); vec2 uv = vec2( 0.0 ); float high = 100.0, seed = fEm.z / 255.0, tint = ( fEm.y - 128.0 ) / 128.0;
	if ( ! glass ) {
		float U = fUv.x + mod( fUv.z, 256.0 ) * 65536.0, a = mod( aux, 128.0 ) * 0.049087385; ao = mod( fEm.w, 32.0 ) / 31.0; w = floor( fEm.w / 32.0 ); uv = vec2( U / 512.0 - 16384.0, fUv.y / 512.0 - 32.0 );
		t = T * cos( a ) + cross( n, T ) * sin( a ); if ( U + fUv.y < 0.5 ) uv = vec2( dot( p, t ), dot( p, cross( n, t ) ) ); if ( fUv.w > 0.0 ) high = p.y - ( fUv.w / 128.0 - 128.0 );
		if ( w > 6.5 ) {   // massing: a wall with drawn windows, or a roof with a wide tint
			w = 0.0; if ( abs( n.y ) < 0.3 ) { fac = vec4( aux, mod( fUv.w, 256.0 ), floor( fUv.w / 256.0 ) * 32.0, floor( fEm.z / 16.0 ) * 32.0 ) / 32.0; high = uv.y + mod( fEm.w, 32.0 ) * 0.25 - 2.0; ao = 1.0; t = T; seed = mod( fEm.z, 16.0 ) / 15.0; }
			else tint = ( exp2( tint * 1.3 ) - 1.0 ) / 0.22;
		}
		if ( w > 0.5 ) { vec2 f = w < 2.5 ? t.xz : w < 4.5 ? n.xz : cross( n, t ).xz; f *= ( mod( w, 2.0 ) > 0.5 ? 1.0 : - 1.0 ) / max( length( f ), 1e-3 ); W = vec3( f.x, 0.0, f.y ); bShade = smoothstep( - 0.01, 0.06, dot( f, sun.xz ) ); }
	}
	// ---- light, as in opaqueEnd() and bAmbient()
	vec4 vis = emVisCoeffs( p + ( w > 0.5 ? W * 0.6 + n * 0.2 : n * 0.6 ) ); float NL = dot( n, sun ), cloud = emCloudShadow( p ), toSun = emVis( vis, sun ), open = emOpen( vis ) * emNoGlass( p ), flatness = abs( n.y );
	bW3 = w > 0.5 || n.y > - 0.5 ? W : normalize( vec3( vis.y, 1e-4, vis.w ) );
	float lit = max( NL, 0.0 ) * smoothstep( 0.0, 0.09, NL ) * cloud * bShade; float sunny = bSunny( p, emHeight, n, W.xz ); vec3 amb = bAmbient( p, n, vis, sunny ), low = bGround, near = bAmbient( p, bW3, vis, sunny ) + uEmSunColor * ( ( ( n.y < - 0.5 ? 0.6 : 0.3 ) * max( dot( bW3, sun ), 0.0 ) + 0.5 * max( - NL, 0.0 ) * ( 1.0 - flatness ) ) * emShade * smoothstep( 0.25, 0.9, toSun ) );
	vec3 hue = ${tintOf('tint')}, mean = L4.rgb * hue; float white = 1.12 * max( 1.0, 2.0 - 0.38 / max( dot( mean, vec3( 0.2126, 0.7152, 0.0722 ) ), 0.1 ) );
	vBAt = vec4( p.xz + W.xz * uEmSunMapOn.y, 0.31831, p.y - emEnv.a * uEmVisGround.y - uEmVisGround.x ); vBY = p.y;
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
		vBSh0 = bCast( 0, p, n );
		#if NUM_DIR_LIGHT_SHADOWS > 1
			vBSh1 = bCast( 1, p, n );
		#endif
		#if NUM_DIR_LIGHT_SHADOWS > 2
			vBSh2 = bCast( 2, p + n * 0.55, n );
		#endif
		#ifdef EM_MOVERS
			vBMv = ( uEmMoversXf * vec4( p + n * 0.04, 1.0 ) ).xyz; vBMv.z -= 0.00013;
		#endif
	#endif
	{ // emAtmosphere() of the core
		float s = V.y * uEmFog.y, k = uEmFog.x * exp( clamp( - ( cameraPosition.y - uEmFog.z ) * uEmFog.y, - 8.0, 4.0 ) ), od = k * ( abs( s * d ) > 1e-3 ? ( 1.0 - exp( clamp( - s * d, - 40.0, 12.0 ) ) ) / s : d ), g = max( dot( V, sun ), 0.0 ); g *= g; g *= g;
		float share = 1.0 - exp( - od ); vBFog = vec4( ( uEmFogColor + uEmFogSun * uEmFog.w * ( g * 0.35 + g * g * g * 0.65 ) ) * share, share );
	}
	// ---- the mirror image in a pane: trees 17 m away where the view is narrow, 46 m where it is open (bMirror in glass.glsl.ts)
	vec3 air = bSky( R ); float reach = mix( 17.0, 46.0, smoothstep( 0.18, 0.46, emVis( vis, n ) ) ) / max( dot( R, n ), 0.06 ), at = emHeight + R.y * reach;
	if ( glass ) {
		float use = mod( fEm.y, 16.0 ); bool bridge = use > ${(USE_NAMES.indexOf('skyway') - 0.5).toFixed(1)}; vec3 coat = id == ${ID.glass_petrol} ? vec3( 0.34, 0.96, 0.84 ) : bridge ? vec3( 0.62, 0.97, 1.08 ) : id == ${ID.glass_blue} ? vec3( 0.80, 0.97, 1.10 ) : vec3( 1.0 ); if ( bridge ) { L1.x = id == ${ID.glass_petrol} ? 0.20 : 0.30; L0.rgb = id == ${ID.glass_dark} ? vec3( 0.02 ) : id == ${ID.glass_petrol} ? vec3( 0.60, 0.95, 0.80 ) : vec3( 0.55, 0.72, 0.72 ); }   // a glass bridge: bBridge() in glass.glsl.ts
		float F = ( L1.x + ( 1.0 - L1.x ) * graze ) * ( 0.25 + 0.75 * floor( fEm.y / 16.0 ) / 15.0 ), head = mod( fUv.w, 256.0 ) / 16.0;
		vBUv = vec4( dot( p, T ) + dot( R, T ) * reach, at, fUv.y / 512.0 - 32.0 - head, fUv.x / 512.0 - 64.0 ); vBMir = vec4( air * F * coat, F ); vBAmb = vec4( amb, lit ) * 0.31831; if ( bridge ) vBMir.rgb += bSky( vec3( V.x, abs( V.y ) + 0.2, V.z ) ) * L0.rgb * L0.rgb * ( ( 1.0 - F ) * 0.35 );   // and the sky on its other side
		vBK = uvec4( packHalf2x16( L0.rg ), packHalf2x16( L0.ba ), packHalf2x16( vec2( mod( fUv.z, 256.0 ) / 8.0, head ) ), packHalf2x16( fEm.zw ) ); vBFac = vec4( 0.0, L1.y + ( flatness > 0.6 ? 2.0 : 0.0 ), use, 0.0 ); vBPane = vec2( mod( aux, 4.0 ), mod( floor( aux / 4.0 ), 4.0 ) ) / 3.0;
		vBG = uvec4( packHalf2x16( grid.xy ), packHalf2x16( grid.zw ), packHalf2x16( bar.rg ), packHalf2x16( vec2( bar.b, barred ? 1.0 : 0.0 ) ) );
		return;
	}
	// ---- rain, dirt in corners, tiles that shade their valleys
	float wet = uEmWeather.x * mix( 0.45, 1.0, smoothstep( - 0.1, 0.7, n.y ) ) * mix( 0.35, 1.0, open ), rough = L5.x, metal = max( L5.y, 0.0 ), wall = 1.0 - flatness, dirt = L3.z;
	float dark = ( 1.0 - 0.48 * wet * smoothstep( 0.35, 0.9, rough ) * ( 1.0 - metal ) ) * ( 1.0 - 0.38 * dirt * ( 1.0 - smoothstep( 0.15, 0.8, ao ) ) ); rough = mix( rough, mix( 0.22, 0.42, rough ), wet );
	if ( L4.w > 0.5 ) lit *= 1.0 - clamp( 0.2 - log( max( NL, 0.02 ) / max( abs( dot( sun, t ) ), 0.02 ) / 0.98 ) / 8.4, 0.0, 0.6 );
	amb = ( amb * ao + ( near * mean + low * ( ( 1.0 - 0.5 * ao ) * wall ) ) * ( 1.0 - ao ) ) * white;
	// ---- what a rough or polished surface mirrors: three's approximation of the reflection of a whole sky, and matte stuff swallows most of it
	vec4 q = rough * vec4( - 1.0, - 0.0275, - 0.572, 0.022 ) + vec4( 1.0, 0.0425, 1.04, - 0.04 ); float NV = clamp( - dot( V, n ), 0.0, 1.0 ), a4 = min( q.x * q.x, exp2( - 9.28 * NV ) ) * q.x + q.y, matte = mix( 1.0 - 0.65 * smoothstep( 0.55, 0.88, rough ), 1.0, metal ), E = ( 0.04 * ( - 1.04 * a4 + q.z ) + 1.04 * a4 + q.w ) * matte;
	float seen = smoothstep( 0.05, 0.75, emVis( vis, R ) + 0.25 * vis.x ); vec3 image = mix( emBounceRadiance( p, vis ), mix( air, emSkyIrradiance( R ) * 0.31831, smoothstep( 0.2, 0.7, rough ) ), seen );
	vBMir = vec4( image * ( E * mix( 1.0, ao, 0.85 ) ), 0.0 ); vBAmb = vec4( mix( amb * 0.31831, image, metal ), lit * 0.31831 * ( 1.0 - metal ) ) * dark;
	vBAt.z *= ao * white * dark * ( 1.0 - metal ); if ( L5.z > 0.0 ) vBAmb.rgb += vec3( 1.0, 1.03, 0.99 ) * ( L5.z * bLamps() * ( 0.55 + 0.45 * ao ) );   // lamps under the ceiling
	if ( L5.y < 0.0 ) { vBMir.rgb += L0.rgb * 0.5 * mix( - L5.y, 3.2, uEmNight ); vBAmb.rgb *= 0.5; }   // a lamp
	float run = wall * ( 1.9 - 1.2 * ao ) * mix( clamp( 2.5 - 2.5 * ao, 0.0, 1.0 ), 1.0, dirt * dirt ) * dirt, snow = uEmWeather.z * 1.35 * smoothstep( 0.25, 0.85, n.y ) * open;
	if ( L0.w < 0.0 ) uv.x += floor( seed * 32.0 ) * 0.8;
	vBUv = vec4( uv, high, snow > 0.0 ? - snow : run ); vBFac = fac; if ( fac.x > 0.0 ) { float F = 0.085 + 0.915 * graze; vBUv.w = at; vBMir = vec4( air * F, F ); vBFac.w += seed * 0.499; } else vBFac.yz = vec2( seed, wall < 0.4 ? 0.23 : 1.0 );
	vec3 col = L0.rgb * hue;
	vBK = uvec4( packHalf2x16( col.rg ), packHalf2x16( vec2( col.b, L0.w ) ), packHalf2x16( L1.xy ), packHalf2x16( L1.zw ) ); vBG = uvec4( packHalf2x16( L2.xy ), packHalf2x16( L2.zw ), packHalf2x16( L3.xy ), packHalf2x16( L3.zw ) );
}
`;

export const SIMPLE_FRAGMENT = /* glsl */ `
${EM_PARS}
${VARYINGS}
uniform highp sampler2DArray uBAlbedo; uniform highp sampler2DArray uBWalls; uniform sampler2D uBMacro; uniform vec4 uBFacade[ ${STYLES.length * 5} ]; uniform vec4 uBUse[ ${USE_NAMES.length * 2} ];
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
	uniform highp sampler2DShadow directionalShadowMap[ NUM_DIR_LIGHT_SHADOWS ];
	#ifdef EM_MOVERS
		uniform highp sampler2DShadow uEmMovers;
	#endif
#endif
${SASH_DRAW}
/** Mean colour of the room pictures of every use, as one sees them from outside; the long program looks into them. */
const vec3 B_ROOM[ ${USE_NAMES.length} ] = vec3[ ${USE_NAMES.length} ]( ${ROOM_TONE.map((c) => `vec3( ${c.map((v) => v.toFixed(3)).join(', ')} )`).join(', ')} );
${LAMP_LEVEL}vec2 bCorner2( vec2 x, vec2 y ) { vec2 X = fract( x * 0.1031 ), Y = fract( y * 0.1031 ), d = X * ( X + 2.0 * Y + 66.66 ) + 33.33 * Y; return fract( ( X + Y + 2.0 * d ) * ( X + d ) ); }
vec4 bHalf( uvec2 v ) { return vec4( unpackHalf2x16( v.x ), unpackHalf2x16( v.y ) ); }
/** Shares of a pixel of width fw at x that are covered by the stripes [a, a + w) repeating every p. */
vec2 bStripes( float x, float fw, float p, vec2 a, vec2 w ) { vec2 u = ( x + 0.5 * fw - a ) / p, v = ( x - 0.5 * fw - a ) / p, i = floor( u ), j = floor( v ); return ( ( i - j ) * w + min( ( u - i ) * p, w ) - min( ( v - j ) * p, w ) ) / fw; }
/** Trees against the sky, their colour by the season; every tree has its own height and turns in its own time. */
vec3 bMirror( vec2 q, vec4 m ) {
	vec2 y = textureLod( uBMacro, q * 0.0163, 3.5 ).rb; float kind = y.x + 0.5 * y.y - 0.25; vec3 green = vec3( 0.048, 0.088, 0.024 ), fall = mix( green, mix( vec3( 0.19, 0.125, 0.026 ), vec3( 0.16, 0.060, 0.026 ), smoothstep( 0.55, 0.8, kind ) ), smoothstep( 0.25, 0.6, kind ) ), light = ( uEmSunColor * 0.16 + uEmSH[ 0 ] * 1.1 ) * vBMir.w;
	vec3 leaf = ( uEmSeason.x * vec3( 0.075, 0.125, 0.032 ) + uEmSeason.y * green + uEmSeason.z * fall + uEmSeason.w * vec3( 0.075, 0.066, 0.056 ) ) * light * ( 0.16 + 0.5 * m.b );
	return mix( mix( leaf, light * vec3( 0.062, 0.060, 0.053 ), smoothstep( 0.6, - 0.6, q.y ) ), vBMir.rgb, smoothstep( - 0.9, 0.9, q.y - 5.0 - 9.0 * y.x - 4.0 * m.r + 4.0 * ( m.b - 0.5 ) ) );
}

void main() {
	vec4 a = bHalf( vBK.xy ), b = bHalf( vBK.zw ); highp vec2 uv = vBUv.xy; vec2 w = max( fwidth( uv ), 1e-5 ); float wz = max( fwidth( vBUv.z ), 1e-4 ); vec2 wp = max( fwidth( vBPane ), 1e-6 ), wx = vec2( length( dFdx( vBAt.xy ) ) + length( dFdy( vBAt.xy ) ), wz ); vec3 c, glow; bool glass = a.w < - 8.5, front = vBFac.x > 0.0; float seed = front ? fract( vBFac.w ) * 2.0 : glass ? 0.0 : vBFac.y;
	vec4 m = texture( uBMacro, glass ? uv * 0.045 : uv * ( front || vBFac.z > 0.5 ? vec2( 0.078125, - 0.034 ) : vec2( 0.018, - 0.018 ) ) + seed * vec2( 7.37, 3.71 ) );
	if ( glass ) {   // a dark or a lit room, or a blind that hangs down as far as its owner likes: the dice of bInside() in glass.glsl.ts, so the same windows are lit
		float use = vBFac.z, k = floor( vBUv.w / b.x + 0.5 ); int u = int( use + 0.5 ); vec4 U0 = uBUse[ u * 2 ], U1 = uBUse[ u * 2 + 1 ]; vec2 h = bCorner2( vec2( b.z * 1.7 + k * 13.1, b.w * 1.3 + k ), vec2( use * 5.3 + 2.1, b.z * 3.1 + 7.0 ) ); vec4 r = fract( h.xxyy * vec4( 71.7, 389.3, 97.3, 31.7 ) );
		vec3 lamp = ( r.x > 0.82 ? vec3( 1.25, 0.96, 0.62 ) : U1.rgb ) * ( smoothstep( h.x - 0.015, h.x + 0.015, U0.w ) * bLamps() * ( 0.75 + 0.5 * r.y ) ), clear = a.rgb * ( 1.0 - vBMir.w ); if ( u == ${USE_NAMES.indexOf('tube')} && b.z > 191.5 ) lamp *= 0.0;
		float drop = vBFac.y > 0.5 ? - 9.0 : mix( 0.13 * step( 0.05, U1.w ), max( b.y - 0.7, 0.4 ) * mix( 0.18, 1.0, r.z ), step( h.y, U1.w ) ), blind = clamp( ( vBUv.z + drop ) / wz + 0.5, 0.0, 1.0 ); c = mod( vBFac.y, 2.0 ) > 0.5 ? vec3( 0.2 ) : clear * a.rgb * mix( vec3( 0.048 ), vec3( 0.24, 0.235, 0.22 ), blind );
		glow = clear * lamp * mix( B_ROOM[ u ] * mix( 0.6, 1.3, smoothstep( - 2.1, - 0.2, vBUv.z ) ), vec3( 0.25, 0.243, 0.225 ), blind ) + bMirror( uv, m );
		vec4 e = bHalf( vBG.zw ); if ( e.w > 0.5 ) { float s = bBars( vBPane, wp, wx, bHalf( vBG.xy ) ); c = mix( c, e.rgb, s ); glow *= 1.0 - s; }
	} else {
		vec4 g = bHalf( vBG.xy ), k = bHalf( vBG.zw ); float px = 0.62 * max( w.x, w.y ) + 0.38 * min( w.x, w.y ), h = 0.5, joint = 0.0, layer = floor( a.w ); vec3 tone = vec3( 1.0 );
		glow = vBMir.rgb;
		if ( layer < 0.0 ) c = textureLod( uBWalls, vec3( uv * vec2( b.x, - 2.0 * b.x ), - layer - 1.0 ), log2( px * b.x * float( textureSize( uBWalls, 0 ).x ) ) ).rgb;
		else {
			vec2 st = b.x < 0.0 ? uv.yx * - b.x : uv * vec2( b.x, - b.x );
			if ( g.w > 0.0 || k.y > 0.0 ) {   // cells: their tone, their joints; veined slabs each show another piece of the sheet, with the veins rising to the left or to the right
				highp vec2 q = uv / g.xy; float row = floor( q.y ), odd = fract( ( row + seed * 57.0 ) * 0.1031 ); odd *= odd + 33.33; odd = fract( odd * ( odd + odd ) ); q.x += g.z > 0.99 ? odd : g.z * mod( row + ceil( - g.z ), 2.0 ); vec2 ci = floor( q ), e = vec2( q - ci ); e = min( e, 1.0 - e ) * g.xy;
				h = emHash12( ci + seed * 91.7 ); float v = clamp( 1.4 - 2.0 * max( w.x / g.x, w.y / g.y ), 0.0, 1.0 ); tone += ( h - 0.5 + ( fract( h * 41.3 ) - 0.5 ) * vec3( 0.3, 0.0, - 0.35 ) ) * ( k.y * v ) + ( m.a - 0.5 ) * ( k.y * ( 2.0 - 2.0 * v ) ); vec2 cov = clamp( ( g.w * 0.5 - e ) / w + 0.5, 0.0, 1.0 ) * min( vec2( 1.0 ), g.w / w ); joint = max( cov.x, cov.y );
				if ( k.x > 1.5 ) {   // mouth of a fan, u and v from -1 to 1: five blades and a hub in a dark hole, the steel round it
					float R = length( uv ), hole = clamp( ( 0.95 - R ) / w.x + 0.5, 0.0, 1.0 ); tone = vec3( mix( 6.0, R < 0.2 ? 1.6 : 1.0 + sin( 5.0 * atan( uv.y, uv.x ) + 4.0 * R - uEmTime * 7.0 ) * clamp( 1.5 - 8.0 * w.x, 0.0, 1.0 ) * 0.8, hole ) ); joint = 0.0;
				}
				if ( g.x > 0.35 && g.w > 0.0 ) st += fract( h * vec2( 13.1, 91.3 ) ); if ( a.w - layer > 0.1 ) st = vec2( st.x, st.y * 0.8 + st.x * ( h > 0.5 ? 1.0 : - 1.0 ) * ( 0.35 + 0.5 * fract( h * 37.7 ) ) );
			}
			c = textureLod( uBAlbedo, vec3( st, layer ), log2( px * abs( b.x ) * float( textureSize( uBAlbedo, 0 ).x ) ) ).rgb; if ( layer > ${LAYER.boards - 0.5} && layer < ${LAYER.slate + 0.5} ) c = mix( c, ${evenMean('layer')}, smoothstep( 0.03, 0.12, px ) );   // EVEN in opaque.glsl.ts
		}
		c = ( mix( vec3( dot( c, vec3( 0.3, 0.55, 0.15 ) ) ), c, b.w ) * b.y + b.z ) * a.rgb; c = mix( c * tone, k.x < 0.0 ? vec3( 0.468, 0.437, 0.385 ) : vec3( 0.0 ), joint * min( abs( k.x ), 1.0 ) );
		// age: soft clouds, rain runs on walls, splashes at their foot; snow
		c *= 1.0 + ( m.r - 0.5 ) * 2.0 * k.w + ( m.b - 0.5 ) * vec3( 0.8, 0.1, - 0.7 ) * min( k.w, 0.14 );
		if ( ! front ) { if ( vBUv.w < 0.0 ) c = mix( c, vec3( 0.80, 0.83, 0.88 ) * ( 1.0 + ( m.r - 0.5 ) * 0.30 ), ( 0.92 - 0.14 * smoothstep( 0.4, 0.95, m.b ) ) * smoothstep( 0.0, 0.25, - vBUv.w - ( 0.07 + 0.86 * m.b ) * 0.35 * ( 1.0 - uEmWeather.z * 0.6 ) ) ); else c *= 1.0 - vec3( 0.20, 0.215, 0.24 ) * ( smoothstep( 0.50, 0.95, m.g ) * vBUv.w ); }
		c *= 1.0 - vec3( 0.155, 0.17, 0.195 ) * min( min( k.z * 2.0, 1.0 ) * smoothstep( 0.12 + 0.75 * m.b, 0.0, vBUv.z ) * ( 0.4 + 1.2 * m.r ), 1.0 );
		if ( front ) {   // windows drawn on the wall (bFacade in facade.glsl.ts)
			glow *= 0.3; int s = int( vBFac.w ) * 5; vec4 A = uBFacade[ s ], B = uBFacade[ s + 1 ], C = uBFacade[ s + 2 ], D = uBFacade[ s + 3 ], E = uBFacade[ s + 4 ];
			float bay = vBFac.x, st = vBFac.y, first = mod( vBFac.z, 16.0 ) - 4.0, rows = floor( vBFac.z / 16.0 ), low = first * st, ct = C.w; vec2 size = vec2( A.x > 0.0 ? min( A.x, bay - 0.5 ) : bay + A.x, min( A.y, st - A.z - 0.3 ) ), p = vec2( mod( uv.x + 4.0, 64.0 ) - 4.0, uv.y ), o = vec2( ( bay - size.x ) * 0.5, A.z );
			vec2 X = bStripes( p.x, w.x, bay, vec2( o.x, o.x - ct ), vec2( size.x, size.x + 2.0 * ct ) ), Y = bStripes( p.y, w.y, st, vec2( o.y, o.y - 1.2 * ct ), vec2( size.y, size.y + 2.2 * ct ) );
			float y = uv.y - st - 0.06, band = E.x > 0.0 ? clamp( ( min( 0.0, y + 0.5 * w.y ) - max( - E.x, y - 0.5 * w.y ) ) / w.y, 0.0, 1.0 ) : 0.0, range = clamp( ( p.y - low ) / w.y + 0.5, 0.0, 1.0 ) * ( rows > 14.5 ? 1.0 : clamp( ( low + rows * st - p.y ) / w.y + 0.5, 0.0, 1.0 ) ), cover = X.x * Y.x * range;
			c = mix( c, C.rgb * ( 0.9 + 0.2 * seed ), max( band, clamp( X.y * Y.y * range - cover, 0.0, 1.0 ) ) );
			if ( cover > 0.004 ) {
				vec2 cell = floor( p / vec2( bay, st ) ), f = p - cell * vec2( bay, st ) - o, pane = size / B.xy; float vis = clamp( 1.7 - 4.5 * max( w.x / size.x, w.y / size.y ), 0.0, 1.0 );
				vec2 e = min( f, size - f ), r = clamp( ( e - B.z ) / w + 0.5, 0.0, 1.0 ), mm = abs( mod( f + 0.5 * pane, pane ) - 0.5 * pane ), bar = clamp( ( B.w * 0.5 - mm ) / w + 0.5, 0.0, 1.0 ) * min( vec2( 1.0 ), B.w / w ), clear = ( 1.0 - 2.0 * B.z / size ) * ( 1.0 - ( B.xy - 1.0 ) * B.w / size );
				float frame = mix( 1.0 - clear.x * clear.y, max( 1.0 - r.x * r.y, max( bar.x, bar.y ) ), vis );
				if ( D.w < 0.0 ) { c = mix( c, vec3( 0.012 ), cover ); glow = mix( glow, vec3( 0.0125, 0.0133, 0.0125 ) * uEmNight, cover ); }   // an open parking deck
				else {
					int u = int( D.w ) * 2; float id = floor( ( uv.x + 4.0 ) / 64.0 ), per = floor( fract( D.w ) * 10.0 + 0.5 ), room = floor( cell.x / per ), win = cover * ( 1.0 - frame ), h1 = emHash12( vec2( id * 7.3 + room, cell.y * 3.1 + floor( vBFac.w ) ) ), h2 = fract( h1 * 57.31 ), h3 = fract( h1 * 97.3 );
					vec4 U0 = uBUse[ u ], U1 = uBUse[ u + 1 ]; float drop = mix( 0.13, 1.0, h3 ) * size.y * step( h2, U1.w ), blind = clamp( ( f.y - size.y + drop ) / w.y + 0.5, 0.0, 1.0 ) * vis + drop / size.y * ( 1.0 - vis );
					vec3 lamp = U1.rgb * ( step( h1, U0.w ) * bLamps() * ( 0.75 + 0.5 * h3 ) ), clearTo = mix( vec3( 0.88, 0.91, 0.88 ), vec3( 0.34, 0.38, 0.39 ), E.y ) * ( 1.0 - vBMir.w );
					c = mix( mix( c, D.rgb, cover * frame ), clearTo * clearTo * mix( vec3( 0.05 ), vec3( 0.25, 0.244, 0.227 ), blind ), win ); glow = mix( glow, clearTo * lamp * mix( B_ROOM[ u / 2 ], vec3( 0.25, 0.243, 0.225 ), blind ) + bMirror( vec2( uv.x, vBUv.w ), textureLod( uBMacro, vec2( uv.x, vBUv.w ) * 0.045, log2( max( w.x, w.y ) * 0.045 * float( textureSize( uBMacro, 0 ).x ) ) ) ) * ( 0.8 + 0.4 * h3 ), win );
				}
			}
		}
	}
	// ---- sunlight: from the shadow maps round the visitor, as emSunShadow() of the core passes from one to the next; beyond them from the map of the whole campus, as in emSunFar(); shadows of moving things
	float lit = 0.0, rim = 1.0;
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
		#define B_MAP( k, s, at ) if ( rim > 0.0 ) { vec2 d = abs( s.xy - at ), o = abs( s.xy - 0.5 ); float e = s.z < 1.0 && max( o.x, o.y ) < 0.488 ? smoothstep( uEmSunMapOn.z, uEmSunMapOn.w, max( d.x, d.y ) ) : 1.0; if ( e < 1.0 ) { lit += rim * ( 1.0 - e ) * textureLod( directionalShadowMap[ k ], s, 0.0 ); rim *= e; } }
		B_MAP( 0, vBSh0, uEmNear.xy )
		#if NUM_DIR_LIGHT_SHADOWS > 1
			B_MAP( 1, vBSh1, uEmNear.zw )
		#endif
		#if NUM_DIR_LIGHT_SHADOWS > 2
			B_MAP( 2, vBSh2, vec2( 0.5 ) )
		#endif
	#endif
	if ( rim > 0.0 ) {
		vec2 q = ( vBAt.xy - uEmBounceBox.xy ) * uEmBounceBox.zw, e = min( q, 1.0 - q ); vec4 f = textureLod( uEmSunMap, q, 0.0 ); float h = vBAt.w, up = clamp( ( h - f.g * 64.0 + 4.0 ) * 0.8 + 0.5, 0.0, 1.0 ) * mix( mix( f.b, f.a, clamp( ( h - 7.0 ) / 9.0, 0.0, 1.0 ) ), 1.0, clamp( ( h - 16.0 ) / 13.0, 0.0, 1.0 ) );
		lit += rim * mix( 1.0, mix( f.r, up, smoothstep( 0.8, 3.0, h ) ), uEmSunMapOn.x * smoothstep( 0.0, 0.02, min( e.x, e.y ) ) );
	}
	#if defined( EM_MOVERS ) && defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
		{ vec2 d = abs( vBMv.xy - 0.5 ); float e = max( d.x, d.y ); if ( e < 0.49 && vBMv.z < 1.0 ) lit *= mix( textureLod( uEmMovers, vBMv, 0.0 ), 1.0, smoothstep( 0.40, 0.49, e ) ); }
	#endif
	vec3 light = vBAmb.rgb + uEmSunColor * ( vBAmb.w * lit );
	if ( uEmNight > 0.01 ) { vec3 n = normalize( cross( dFdx( vBAt.xwy ), dFdy( vBAt.xwy ) ) ); float foot = vBY - max( vBAt.w, 0.0 ); vec4 g = emLampAt( vBAt.xy, vBY, foot ); vec3 v = emLampUp( g, vec3( - n.x * uEmSunMapOn.y, vBY - foot, - n.z * uEmSunMapOn.y ) ); light += emLampHue( g.w ) * ( ( max( dot( v, n ), 0.0 ) + 0.08 * length( v ) ) * vBAt.z ); }
	gl_FragColor = vec4( ( c * light + glow ) * ( 1.0 - vBFog.w ) + vBFog.rgb, 1.0 );
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}
`;
