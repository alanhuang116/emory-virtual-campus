import { EM_RIPPLES } from '../../sky/precipitation.ts';
import { LAWN_ALBEDO, LAWN_GLSL } from '../lawn.ts';

/**
 * Surface shader of the ground.  One function per kind of surface; each leaves its result in the gr* globals.
 * Four programs are made of it (GroundSet), so that they compile side by side in about a second instead of one in seven: soft ground, paving, streets with sports surfaces, and the distance.
 * What keeps them quick to compile: explicit gradients everywhere, one call of the relief march per program, no early returns, and rain and snow only in a second set of programs (GR_WEATHER),
 * which are made when the weather turns: they are a good third of the code.
 *
 * Attributes: aMat = (material code, paving direction, seed, flags), aMix = (metres to the edge / 2.55, litter, wear, hollow depth), uv = paving metres along and across.
 * On lawn (code 0) the direction is that of the mowing bands (half turns) and the seed is the weight of sports turf; on concrete the seed holds the joint spacing.
 * On streets and lots (4, 5) uv = metres along and across the street, direction = how much traffic keeps to its lanes there (0 at junctions), seed = lane width in 2 cm (even), odd = one lane in the middle,
 * and the edge distance is that to the kerb.  On beds (6) the seed tells pine straw (0) from bark (255).
 * Flags: 1 coordinates follow a walk, 2 the edge meets lawn or soil, 4 upright kerb face, 8 has paving coordinates; on walks 16 * (0 new … 3 old) + 64 * (0 closed … 3 worn down to the stones).
 * Markings (tools/ground/markings.py) are thin pieces laid on the ground: code = 32 * kind + code of the surface below, uv = metres along and across the line, upper four flag bits = half its width in 2.5 cm (0 = filled shape), direction byte = age.
 * Kinds: 1 white, 2 yellow, 3 double yellow, 4 another paving inside the street, 5 green lane, 6 blue sports coating, 7 plate with domes for blind people.
 * Layers of the texture arrays (tools/ground/textures.py): colour relative to the layer mean, alpha = relief height; normals as (x, y) in r and a.
 */
export const GROUND_VERT_PARS = /* glsl */ `
attribute vec4 aMat; attribute vec4 aMix; varying vec4 vMat; varying vec4 vMix; varying vec2 vPat; varying vec3 vGw;`;
/** Markings lie in the plane of the ground: they are drawn at their true place on the screen, but a little nearer in depth. */
export const GROUND_VERT_PULL = /* glsl */ `
if ( aMat.x > 31.5 ) gl_Position = projectionMatrix * vec4( mvPosition.xyz * ( aMat.x > 127.5 && aMat.x < 159.5 ? 0.9990 : 0.9980 ), 1.0 );`;

/** 0 soft ground (lawn, woodland, beds, soil, gravel), 1 paving (concrete, brick, setts, kerbs), 2 streets and sports surfaces, 3 the coarse distance. Which code belongs to which: `setOf` in build.ts. */
export type GroundSet = 0 | 1 | 2 | 3;

const PARS = /* glsl */ `
varying vec4 vMat; varying vec4 vMix; varying vec2 vPat; varying vec3 vGw;
uniform sampler2D uGrNoise; uniform float uGrDebug, uGrFrame;
// result of the surface functions; grWave = strength of soft bumps of 0.5-4 m and of 6-50 cm; grGloss = share of the mirror light that a porous surface keeps while it is dry (at a flat angle a plain rough surface would look like plastic)
vec3 grC = vec3( 0.2 ), grTilt = vec3( 0.0 ); float grH = 0.5, grRough = 0.92, grCavity = 1.0, grShade = 1.0, grSoft = 0.0, grSnow = 1.0, grWet = 1.0, grPool = 0.0, grCrack = 0.0, grGloss = 0.55; vec2 grWave = vec2( 0.0 );
vec2 grW, grDx, grDy; float grFoot, grLod; vec4 grSlow, grFine, grClouds;
${LAWN_GLSL}
vec4 grNoise( vec2 p, float metres ) { return textureLod( uGrNoise, p / metres, max( grLod + log2( 512.0 / metres ), 0.0 ) ); }
void grHere() { grW = vGw.xz; grDx = dFdx( grW ); grDy = dFdy( grW ); grFoot = sqrt( max( dot( grDx, grDx ), dot( grDy, grDy ) ) ) + 1e-6; grLod = log2( grFoot ); grSlow = grNoise( grW, 61.0 ); grFine = grNoise( grW, 7.3 ); grClouds = vec4( grSlow.rg, grFine.rg ); }
`;

const FAR = /* glsl */ `
uniform sampler2D uGrFar, uGrOuter;
/** The distance: photo colours without their shadows. */
void ground( inout vec3 albedo, vec3 N ) {
	grHere(); vec2 q = vec2( grW.x + 620.0, grW.y + 960.0 ) / 1440.0, e = min( q, 1.0 - q ); vec3 a = texture2D( uGrOuter, vec2( grW.x + 1700.0, grW.y + 2300.0 ) / 3800.0 ).rgb, b = texture2D( uGrFar, q ).rgb, c = mix( a, b, step( 0.0, min( e.x, e.y ) ) );
	c *= mix( vec3( 1.0 ), lawnTone( grW, grClouds ), clamp( ( c.g - c.r * 0.96 ) / max( c.g, 1e-3 ) * 6.0, 0.0, 1.0 ) * 0.9 ); grRough = 0.95; grGloss = 0.40; float hi = max( c.r, max( c.g, c.b ) ); grSnow = mix( 0.5, 1.0, smoothstep( 0.10, 0.28, ( hi - min( c.r, min( c.g, c.b ) ) ) / max( hi, 1e-3 ) ) ); albedo = c * ( 0.90 + 0.2 * grFine.g );
}
vec3 grDebug( vec3 c ) { return c; }`;

const NEAR = /* glsl */ `
uniform mediump sampler2DArray uGrColor, uGrNormal; uniform sampler2D uGrMacro;
#define L_LAWN 0.0
#define L_STRAW 1.0
#define L_SOIL 2.0
#define L_CONCRETE 3.0
#define L_ASPHALT 4.0
#define L_CLAY 5.0
#define L_GRAVEL 6.0
#define L_BARK 7.0
#define L_SETTS 8.0
#define L_SCATTER 9.0
#define L_LITTER 10.0
#define L_AGGREGATE 11.0
// where we are; grEye, grSun = horizontal way per metre of depth along the line of sight, and per metre of rise towards the sun (east, south); grGrad = from the edge inwards, metres of edge distance per metre
vec2 grPx, grPy, grEye, grSun, grGrad; vec3 grView, grLawnRatio; float grEdge, grLitter, grWear, grDist, grAng, grSide, grDither, grLum, grTrod = 0.0; int grCode, grFlags, grKind; // grTrod = how much of the snow feet and wheels have cleared
${EM_RIPPLES}
/** Colour (relative, mean 1) and height of a layer; dx, dy = change of p per pixel, s = tiles per metre. */
vec4 grTex( float k, vec2 p, vec2 dx, vec2 dy, float s ) { vec4 c = textureGrad( uGrColor, vec3( p * s, k ), dx * s, dy * s ); return vec4( c.rgb * 4.5454, c.a ); }
vec2 grBump( float k, vec2 p, vec2 dx, vec2 dy, float s ) { vec4 n = textureGrad( uGrNormal, vec3( p * s, k ), dx * s, dy * s ); return vec2( n.r, n.a ) * 2.0 - 1.0; }
float grTop( float k, vec2 p, vec2 dx, vec2 dy ) { return textureGrad( uGrColor, vec3( p, k ), dx, dy ).a; }
/** Four even numbers 0 … 1 for a cell. */
vec4 grDice( vec2 p ) { vec4 q = fract( vec4( p.xyxy ) * vec4( 0.1031, 0.1030, 0.0973, 0.1099 ) ); q += dot( q, q.wzxy + 33.33 ); return fract( ( q.xxyz + q.yzzw ) * q.zywx ); }

/** Fallen leaves: whole leaves with their shadow near the feet, their mean colour far away. fall = share of the ground they hide, tone = their colour. */
void grLeaves( float fall, vec3 tone ) {
	const mat2 R = mat2( 0.82, 0.57, - 0.57, 0.82 ); vec2 p = R * grW, dx = R * grDx, dy = R * grDy; vec4 l = grTex( L_SCATTER, p, dx, dy, 0.4167 );
	float blur = clamp( grFoot * 9.0, 0.03, 0.75 ), a = smoothstep( 1.0 - fall - blur * 0.5, 1.0 - fall + blur * 0.5, l.a ); a = mix( a, 1.0 - exp( - 2.6 * fall ), smoothstep( 0.35, 0.75, blur ) );
	if ( grDist < 10.0 ) { float b = grTop( L_SCATTER, ( p + R * ( uEmSunDir.xz / max( uEmSunDir.y, 0.22 ) * 0.013 ) ) * 0.4167, dx * 0.4167, dy * 0.4167 ); grShade *= 1.0 - 0.62 * smoothstep( 1.0 - fall - 0.02, 1.0 - fall + 0.05, b ) * ( 1.0 - a ) * ( 1.0 - smoothstep( 6.0, 10.0, grDist ) ); grCavity *= 1.0 - 0.25 * smoothstep( 0.75 - fall, 1.0 - fall, l.a ) * ( 1.0 - a ) * step( 0.02, fall ); }
	if ( a > 0.004 ) {
		vec2 t = grBump( L_SCATTER, p, dx, dy, 0.4167 ); float m = dot( l.rgb, vec3( 0.3, 0.5, 0.2 ) ); vec3 c = mix( vec3( m ), l.rgb, 0.45 + 0.35 * uEmSeason.z ) * tone * mix( 1.25, 0.78, clamp( grSlow.r * 2.2 - 0.6 + ( grFine.r - 0.5 ) * 0.8, 0.0, 1.0 ) );
		grC = mix( grC, c, a ); grTilt = mix( grTilt, vec3( 0.82 * t.x + 0.57 * t.y, 0.0, - 0.57 * t.x + 0.82 * t.y ) * 1.4, a ); grCavity = mix( grCavity, 0.95, a ); grRough = mix( grRough, 0.70, a ); grH = mix( grH, 0.85, a );
	}
}
/** Rain: a film of water in the low spots of the paving, puddles in the real hollows of the ground, deepest first, with rings of drops on them. */
void grWater( float hollow, float up, float forest ) {
	float rest = clamp( grH, 0.0, 1.0 ), level = smoothstep( 0.90, 0.985, up ) * ( 1.0 - forest ), fill = mix( 0.040, 0.0015, uEmWeather.y ), pool = uEmWeather.y > 0.01 ? smoothstep( 0.0, 0.0045, hollow - fill + ( grFine.g - 0.5 ) * 0.006 + ( 0.5 - rest ) * 0.003 * ( 1.0 - grSoft * 0.5 ) ) * level : 0.0; if ( grSoft > 0.5 ) pool *= 0.75;
	float film = grSoft > 0.5 ? 0.0 : uEmWeather.x * smoothstep( 0.50, 0.70, grFine.g * 0.45 + grSlow.g * 0.35 + grCrack * 0.4 + ( 0.5 - rest ) * 0.30 + 0.10 * uEmWeather.w ) * smoothstep( 0.96, 0.995, up ) * 0.85, w = max( pool, film );
	if ( w > 0.0 ) {
		grPool = w; grWet *= 1.0 - w; grC *= mix( 1.0, 0.42, w ); grC = mix( grC, vec3( 0.040, 0.032, 0.022 ), pool * grSoft * 0.4 ); grRough = mix( grRough, mix( 0.16, 0.04, pool ), w ); grTilt *= 1.0 - mix( 0.80, 0.96, pool ) * w; grCavity = mix( grCavity, 1.0, w ); grShade = mix( grShade, 1.0, w );
		if ( uEmWeather.w > 0.02 && grDist < 26.0 ) { vec2 r = emRipples( grW ); grTilt += vec3( r.x, 0.0, r.y ) * w * mix( 0.35, 1.0, pool ) * ( 1.0 - smoothstep( 12.0, 26.0, grDist ) ); }
	}
}
/** While it rains everything is wet; afterwards the middle and the high spots dry first, joints, hollows and borders last. */
void grDry( float hollow ) {
	float hold = 0.36 + 0.45 * ( 1.0 - smoothstep( 0.0, 0.55, grEdge ) ) + 0.6 * grCrack + ( 0.5 - clamp( grH, 0.0, 1.0 ) ) * 0.5 + hollow * 25.0 + ( grSlow.g - 0.5 ) * 1.4 + ( grFine.r - 0.5 ) * 0.9; if ( grSoft > 0.5 ) hold += 0.25;
	grWet = smoothstep( 0.0, 0.12 + min( grFoot * 2.0, 0.3 ), uEmWeather.x * 1.15 - ( 1.0 - clamp( hold, 0.0, 1.0 ) ) * 0.95 * ( 1.0 - min( uEmWeather.w * 4.0, 1.0 ) ) ) * 0.95 / max( uEmWeather.x, 0.05 );
}
/** Thin snow follows the grain of what it falls on: in brick, soil and turf it fills the low places first, on asphalt and concrete it melts there first.  Feet print it, wheels clear it, bare ground beside it is wet. */
void grWinter( float up ) {
	float foot = sqrt( grFoot * min( length( grDx ), length( grDy ) ) ), l = max( log2( foot * 512.0 / 7.3 ), 0.0 ); vec4 f = textureLod( uGrNoise, grW / 7.3, l ), f2 = textureLod( uGrNoise, grW / 1.9, l + 1.94 ); // finer than elsewhere, or its border would smear at a flat view
	float open = emOpen( emVisCoeffs( vGw + vec3( 0.0, 0.6, 0.0 ) ) ), n = f.r * 0.36 + f.g * 0.26 + f2.g * 0.18 + grSlow.g * 0.20, h = clamp( grH, 0.0, 1.0 ), step_ = 0.0, a = uEmWeather.z * 1.18 * smoothstep( 0.35, 0.90, up ) * open;
	if ( ( grFlags & 1 ) != 0 && grDist < 24.0 ) for ( int i = 0; i < 3; i ++ ) { // three people have gone along the walk
		float k = float( i ), u = vPat.x + k * 0.23, s = floor( u / 0.37 ); vec2 e = vec2( ( u - ( s + 0.5 ) * 0.37 ) / 0.145, ( vPat.y - ( k - 1.0 ) * 0.40 - ( grSlow.r - 0.5 ) * 0.8 - ( mod( s, 2.0 ) - 0.5 ) * 0.19 ) / ( 0.052 - 0.010 * smoothstep( 0.0, 0.05, u - ( s + 0.5 ) * 0.37 ) ) ); step_ = max( step_, 1.0 - smoothstep( 0.80, 1.05, length( e ) + ( grFine.g - 0.5 ) * 0.4 ) );
	}
	bool top = grCode == 1 || grCode == 4 || grCode == 5; float d = a * mix( 1.9, 0.60, grTrod ) - 0.28 - ( n - 0.5 ) * 1.6 - ( top ? 1.0 - h : h ) * 0.40 - step_ * 0.55 * smoothstep( 0.9, 0.3, grTrod ), soft = 0.03 + min( foot * 4.0, 0.30 ), k = smoothstep( - soft, soft, d ), thick = smoothstep( 0.0, 0.45, d ), pack = clamp( max( grTrod * 1.1 - thick * 0.3, step_ ), 0.0, 1.0 ), damp = ( 1.0 - k ) * smoothstep( 0.1, 0.5, a );
	vec3 c = mix( vec3( 0.84, 0.87, 0.92 ), vec3( 0.56, 0.58, 0.62 ), pack * 0.75 ); if ( grCode == 4 || grCode == 5 ) c = mix( c, vec3( 0.34, 0.33, 0.32 ), 0.4 * grTrod );
	grC = mix( grC * ( 1.0 - 0.36 * damp ), c * ( 0.94 + 0.12 * grFine.g ), k ); grRough = mix( mix( grRough, 0.5, damp * 0.6 ), 0.78, k ); grTilt = mix( grTilt, - vec3( grFine.b * 2.0 - 1.0, 0.0, grFine.a * 2.0 - 1.0 ) * mix( 0.25, 0.50, pack ), k );
	grCavity = mix( grCavity, 1.0 - 0.20 * ( 1.0 - thick ) - 0.22 * step_, k ); grShade = mix( grShade, 1.0, k ); grGloss = mix( grGloss, 0.7, k ); grPool *= 1.0 - k; grWet *= 1.0 - k; grSnow = 0.0;
}
void grStart() {
	grHere(); grPx = dFdx( vPat ); grPy = dFdy( vPat ); grSide = length( vec2( grPx.y, grPy.y ) );
	grCode = int( vMat.x + 0.5 ); grKind = grCode / 32; grCode -= 32 * grKind; grFlags = int( vMat.w + 0.5 ); grView = vGw - cameraPosition; grDist = length( grView ); grView /= grDist; grEdge = vMix.x * 2.55; grLitter = vMix.y; grWear = vMix.z; grAng = vMat.y * 0.0245437;
	grDither = fract( 52.9829189 * fract( dot( gl_FragCoord.xy + 5.588238 * mod( uGrFrame, 64.0 ), vec2( 0.06711056, 0.00583715 ) ) ) ); grEye = grView.xz / max( - grView.y, 0.20 ); grSun = uEmSunDir.xz / max( uEmSunDir.y, 0.10 );
	vec4 m = texture2D( uGrMacro, vec2( grW.x + 620.0, grW.y + 960.0 ) / 1440.0 ) * 2.0; grLawnRatio = m.rgb; grLum = m.a;
	float det = grDx.x * grDy.y - grDx.y * grDy.x; vec2 e = vec2( dFdx( vMix.x ), dFdy( vMix.x ) ) * 2.55; grGrad = abs( det ) < 1e-14 ? vec2( 0.0 ) : vec2( e.x * grDy.y - e.y * grDx.y, e.y * grDx.x - e.x * grDy.x ) / det;
}
/** Leaves, soft bumps and water on top of any surface, then what trodden and cleared ways do to snow. */
void grFinish( vec3 N, float forest ) {
	vec4 drop = lawnDrop( grW, grLitter, grClouds, forest ); float fall = ( grFlags & 4 ) != 0 ? 0.0 : clamp( lawnFlat( drop.a * lawnGather( grEdge, ( grFlags & 2 ) != 0, grCode == 4 || grCode == 5 || grCode == 14, grCode != 0 && grCode != 6 ), grDist ), 0.0, 0.88 ); if ( fall > 0.004 ) grLeaves( fall, drop.rgb );
	vec2 hill = ( grSlow.ba * 2.0 - 1.0 ) * grWave.x + ( grFine.ba * 2.0 - 1.0 ) * grWave.y; grTilt -= vec3( hill.x, 0.0, hill.y ); grRough = clamp( mix( grRough, max( grRough, 0.80 ), smoothstep( 0.02, 0.10, grFoot ) * 0.6 ), 0.05, 1.0 ); // what is too fine to be seen makes the distance rougher
	#ifdef GR_WEATHER
	if ( ( grFlags & 4 ) == 0 ) { if ( uEmWeather.x > 0.01 ) { grDry( vMix.w * 0.06375 ); grWater( vMix.w * 0.06375, N.y, forest ); } if ( uEmWeather.z > 0.004 ) grWinter( N.y ); }
	#endif
}
vec3 grDebug( vec3 c ) {
	#ifdef GR_DEBUG
	if ( uGrDebug == 1.0 ) { vec2 q = abs( fract( vPat / vec2( 0.2032, 0.1016 ) ) - 0.5 ); return c * ( max( q.x, q.y ) > 0.45 ? 0.5 : 1.0 ); }
	if ( uGrDebug == 2.0 ) return vMix.xyz; if ( uGrDebug == 3.0 ) return vec3( vMix.w * 4.0 ); if ( uGrDebug == 4.0 ) return grLawnRatio * 0.4; if ( uGrDebug == 5.0 ) return grTilt * 0.5 + 0.5; if ( uGrDebug == 6.0 ) return vec3( grRough * grRough ); if ( uGrDebug == 7.0 ) return vec3( fract( vPat * 0.1 ), vMat.y / 255.0 ); if ( uGrDebug == 8.0 ) return vec3( grShade * grCavity * 0.5 );
	#endif
	return c;
}
`;

const RELIEF = /* glsl */ `
/** Depth near the eye: relief of layer k, deep = metres from its highest to its lowest point, n steps (0 = stay on top). Returns the shift of the texture in metres; the light that is kept off goes to grShade. */
vec2 grDig( float k, vec2 p, vec2 dx, vec2 dy, float s, float deep, vec2 eye, vec2 sun, int n ) {
	float f = n > 0 ? 1.0 - smoothstep( 4.5, 8.0, grDist ) : 0.0, l = ( 1.0 - smoothstep( 6.0, 12.0, grDist ) ) * smoothstep( 1.0, 3.0, length( sun ) * deep / grFoot ), z = 0.5; vec2 o = vec2( 0.0 ); dx *= s; dy *= s; p *= s;
	if ( f > 0.0 ) { // along the line of sight from the top of the relief until it goes under
		vec2 way = eye * deep * f * s; float st = 1.0 / float( n ), t = st * ( 0.3 + 0.7 * grDither ), a = 0.0, da = 0.0, db = 0.0;
		for ( int i = 0; i < 6; i ++ ) { db = grTop( k, p + way * ( t - 0.4 ), dx, dy ) - 1.0 + t; if ( db >= 0.0 || i >= n ) break; a = t; da = - db; t += st; }
		t = min( mix( a, t, da / max( da + max( db, 0.0 ), 1e-4 ) ), 1.0 ); z = 1.0 - t; o = way * ( t - 0.4 );
	} else if ( l > 0.0 ) z = grTop( k, p, dx, dy );
	if ( l > 0.0 ) { vec2 way = sun * deep * s; float q = 0.0; for ( int i = 0; i < 3; i ++ ) { float t = ( 1.0 - z ) * ( 0.12 + 0.3 * ( float( i ) + grDither ) ); q = max( q, ( grTop( k, p + o + way * t, dx, dy ) - z - t ) * 5.0 ); } grShade *= 1.0 - 0.85 * l * clamp( q, 0.0, 1.0 ); }
	return o / s;
}`;
/** Texture lookup without a visible repeat, with or without the relief march. */
const WILD = (dig: boolean): string => /* glsl */ `
/** A layer without its repeat: shifted copies change every few metres, following a cloud value. shift = what has to be added to grW to read the same place again. */
vec4 grWild( float k, float s, float cloud, float deep, int n, out vec2 shift ) {
	float l = cloud * 9.0, i = floor( l ), f = l - i; vec2 a = sin( vec2( 3.0, 7.0 ) * ( f < 0.5 ? i : i + 1.0 ) ) * 3.1, b = sin( vec2( 3.0, 7.0 ) * ( f < 0.5 ? i + 1.0 : i ) ) * 3.1, o = ${dig ? 'grDig( k, grW + a, grDx, grDy, s, deep, grEye, grSun, n )' : 'vec2( 0.0 )'};
	shift = a + o; vec4 x = grTex( k, grW + shift, grDx, grDy, s ); f = abs( f - 0.5 ); if ( f < 0.16 ) { vec4 y = grTex( k, grW + b + o, grDx, grDy, s ); x = mix( x, y, 0.5 - 0.5 * smoothstep( 0.0, 0.14, f + 0.12 * ( x.a - y.a ) ) ); } return x;
}`;
const LINES = /* glsl */ `
uniform sampler2D uGrZig;
/** Course of a crack, -0.5 … 0.5: straight bits between random corners, large and small. */
float grZig( float x, float seed ) { return textureLod( uGrZig, vec2( x / 64.0, ( floor( fract( seed * 0.13717 ) * 128.0 ) + 0.5 ) / 128.0 ), 0.0 ).r - 0.5; }
/** Share of a pixel that a line of half width w covers whose middle is d metres away; px = metres per pixel across it. */
float grLine( float d, float w, float px ) { return ( 1.0 - smoothstep( w - px * 0.5, w + px * 0.7, d ) ) * min( 1.0, 2.0 * w / px ); }`;
const OVERGROW = /* glsl */ `
/** Edge of a slab: rounded rim, soil washed onto it, grass that hangs over by a few centimetres. */
void grOvergrow() {
	float rim = ( 1.0 - smoothstep( 0.0, 0.012 + grFoot, grEdge ) ) * min( 1.0, 0.02 / grFoot ); grTilt -= vec3( grGrad.x, 0.0, grGrad.y ) * 0.55 * rim; grC *= 1.0 - 0.30 * ( 1.0 - smoothstep( 0.0, 0.05, grEdge + ( grFine.g - 0.5 ) * 0.05 ) );
	if ( grEdge < 0.12 ) {
		vec4 g = grTex( L_LAWN, grW, grDx, grDy, 0.7143 ); float over = smoothstep( 0.0, 0.012 + grFoot, ( grFine.g - 0.44 ) * 0.17 + ( grFine.r - 0.5 ) * 0.10 + ( g.a - 0.4 ) * 0.035 - grEdge );
		vec3 c = mix( vec3( 0.120, 0.086, 0.052 ), ${LAWN_ALBEDO} * grLawnRatio * ( 0.72 + 0.56 * grSlow.r ) * g.rgb, smoothstep( 0.12, 0.30, g.a + ( grFine.r - 0.5 ) * 0.6 ) );
		grC = mix( grC, c, over ); grH = mix( grH, g.a, over ); grCavity = mix( grCavity, 0.55 + 0.6 * g.a, over ); grSoft = max( grSoft, over ); grRough = mix( grRough, 0.95, over );
	}
}`;

// ================================================================ lawn, woodland floor, beds, bare ground, gravel
const SOFT = /* glsl */ `${RELIEF}${WILD(true)}
vec3 grSoil( float red ) { return mix( vec3( 0.150, 0.098, 0.060 ), vec3( 0.235, 0.105, 0.052 ), red ); }
const float LIP = 0.024; // walks stand this much above the soil beside them
/** Turf from 14 to 120 m.  At so flat a view one sees the tallest tufts of a long strip, not its mean: the line of sight runs through their height field, then the way to the sun. */
void grTurf( inout vec3 c, inout float h, inout vec2 t ) {
	float far = smoothstep( 14.0, 26.0, grDist ) * ( 1.0 - smoothstep( 85.0, 125.0, grDist ) );
	if ( far > 0.0 ) {
		const float S = 0.171, DEEP = 0.050; float w = min( length( grDx ), length( grDy ) ) * 1.2 * S, st = 0.125, a = 0.0, da = 0.0, db = 0.0, d = st * ( 0.3 + 0.7 * grDither ); vec2 dx = vec2( w, 0.0 ), dy = vec2( 0.0, w ), p = grW * S, way = grView.xz / max( - grView.y, 0.013 ) * DEEP * S;
		for ( int i = 0; i < 8; i ++ ) { db = grTop( L_LAWN, p + way * d, dx, dy ) - 1.0 + d; if ( db >= 0.0 ) break; a = d; da = - db; d += st; } d = min( mix( a, d, da / max( da + max( db, 0.0 ), 1e-4 ) ), 1.0 );
		float z = 1.0 - d; p += way * d; vec4 g = textureGrad( uGrColor, vec3( p, L_LAWN ), dx, dy ); float lit = 1.0 - 0.75 * clamp( ( grTop( L_LAWN, p + grSun * DEEP * S * d * 0.5, dx, dy ) - z - d * 0.5 ) * 5.0, 0.0, 1.0 ) * smoothstep( 0.9, 0.3, uEmSunDir.y );
		c *= mix( vec3( 1.0 ), mix( vec3( 1.0 ), g.rgb * 4.5454, 0.45 ) * ( 0.62 + 0.62 * z ), far ); h = mix( h, z, far ); grShade *= mix( 1.0, lit, far ); t *= 1.0 - far;
	}
}
void grGround( float forest ) {
	bool lawn = grCode == 0, bed = grCode == 6, slab = false; vec2 t = vec2( 0.0 ); vec3 c = vec3( 0.0 ), v = grView, tone = vec3( 1.0 ); vec4 g = vec4( 1.0, 1.0, 1.0, 0.5 ); float bare = 1.0, h = 0.5, gap = 1.0; grSoft = 1.0; grRough = 0.95; grGloss = 0.40; grWave = vec2( 0.10, 0.20 );
	if ( lawn || bed ) { tone = ${LAWN_ALBEDO} * lawnTone( grW, grClouds ) * grLawnRatio; g = grTex( L_LAWN, grW, grDx * 0.8, grDy * 0.8, 0.7143 ); }
	if ( lawn && grEdge < 0.20 && grDist < 40.0 ) { // looking towards a walk, one sees the upright side of the slab before its top
		float worn = smoothstep( 0.50, 0.66, grFine.r * 0.55 + grSlow.g * 0.30 + grWear * 0.8 + grClouds.w * 0.15 ), lip = LIP * mix( 0.15, 1.0, worn ), run = - dot( v.xz, grGrad ) / max( - v.y, 0.03 ), down = grEdge / max( run, 1e-4 ); slab = run > 0.0 && down < lip; down /= lip;
		if ( slab ) { bool over = ( grFine.g - 0.5 ) * 1.6 + ( g.a - 0.45 ) * 0.9 > down - 0.35; grC = over ? tone * ( 0.35 + 0.9 * g.a ) : mix( vec3( 0.200, 0.170, 0.135 ), vec3( 0.085, 0.066, 0.046 ), smoothstep( 0.1, 0.9, down + ( grFine.g - 0.5 ) ) ); grTilt = over ? vec3( 0.0 ) : vec3( grGrad.x, 0.0, grGrad.y ) * 2.0; grCavity = over ? 0.75 : mix( 0.85, 0.45, down ); grSoft = 0.0; grWave = vec2( 0.0 ); }
		gap = mix( mix( 0.78, 0.42, worn ), 1.0, smoothstep( 0.0, 0.045, grEdge - lip * max( run, 0.0 ) + ( grFine.g - 0.42 ) * 0.09 ) );
	}
	if ( ! slab ) {
		if ( lawn && forest < 0.99 ) {
			bare = lawnBare( grW, grWear, grEdge, grClouds ); const mat2 R = mat2( 0.89, 0.46, - 0.46, 0.89 ); vec4 g2 = grTex( L_LAWN, R * grW, R * grDx * 0.7, R * grDy * 0.7, 0.121 ); t = grBump( L_LAWN, grW, grDx, grDy, 0.7143 ); // blades, and tufts of 10 to 30 cm from the same scan
			h = mix( g.a, g2.a, 0.35 ); float tuft = dot( g2.rgb, vec3( 0.333 ) ), cool = lawnCool( grW ), low = 1.0 - abs( v.y );
			// mowing: blades lie one way in every second band, so a band looks lighter from one side and darker from the other; on common lawns only traces of it are left
			float sport = vMat.z / 255.0, ang = sport > 0.5 ? vMat.y * 0.01232 : 0.62; vec2 d = vec2( cos( ang ), - sin( ang ) ), n = vec2( d.y, - d.x ); float s = sin( dot( grW, n ) * ( sport > 0.5 ? 0.62 : 2.1 ) + ( grSlow.r - 0.5 ) * ( sport > 0.5 ? 0.3 : 2.5 ) ), band = s / sqrt( 0.10 + s * s );
			float sheen = - band * dot( v.xz, d ) * mix( 0.07 * smoothstep( 0.42, 0.66, grSlow.g * 0.6 + grFine.r * 0.4 ), 0.16, sport ) * smoothstep( 3.0, 12.0, grDist ) * smoothstep( 0.6, 1.4, grEdge );
			c = tone * g.rgb * mix( 1.0, tuft, mix( 0.45, 0.85, smoothstep( 3.0, 14.0, grDist ) ) ) * ( 1.0 + sheen + ( grFine.g - 0.5 ) * 0.45 ) * lawnView( v ); c = mix( c, c * vec3( 1.20, 1.02, 1.05 ), grWear );
			// under trees: thin turf that lets the earth through, and moss in the lowest light
			float shady = smoothstep( 0.10, 0.36, grLitter ), thin = shady * ( 1.0 - cool * 0.5 ) * smoothstep( 0.62, 0.36, grFine.g * 0.55 + grSlow.g * 0.45 ), moss = shady * smoothstep( 0.58, 0.70, grSlow.g * 0.45 + grFine.r * 0.55 ); c = mix( c, vec3( 0.050, 0.074, 0.020 ) * ( 0.7 + 0.6 * grFine.g ), moss * 0.6 );
			float thatch = ( 1.0 - smoothstep( 0.08, 0.36, h + ( grFine.r - 0.5 ) * 0.4 ) ) * mix( 0.5, 0.25, cool ) + thin * 0.4; c = mix( c, vec3( 0.110, 0.084, 0.046 ), thatch * ( 1.0 - low * 0.8 ) ) * lawnUnder( grDist ); grTurf( c, h, t );
			grCavity = 0.60 + 0.58 * h; grWave = mix( vec2( 0.16, 0.22 ), vec2( 0.07, 0.10 ), sport );
		}
		if ( ! lawn || forest > 0.01 || bare > 0.02 ) { // one loose material: straw, bark, gravel, leaves of the wood, or bare soil
			bool leaf = lawn && forest > bare * 0.4, bark = bed && vMat.z > 127.5, stones = grCode == 7; float clump = grFine.r + grFine.g - 1.0; vec2 sh;
			vec4 how = bark ? vec4( L_BARK, 0.62, 0.028, 0.38 ) : bed ? vec4( L_STRAW, 0.8333, 0.034, 0.44 ) : stones ? vec4( L_GRAVEL, 0.7143, 0.016, 0.34 ) : leaf ? vec4( L_LITTER, 0.4167, 0.012, 0.50 ) : vec4( L_SOIL, 0.4167, 0.010, 0.66 ); // layer, tiles per metre, depth, light in its lowest places
			vec4 x = grWild( how.x, how.y, grSlow.g * 0.7 + grSlow.r * 0.3, how.z, ! lawn ? 6 : leaf && forest > 0.5 ? 4 : 0, sh ); vec2 b = grBump( how.x, grW + sh, grDx, grDy, how.y ); vec3 f; float k = 1.0, dull = 0.84;
			if ( bark ) { f = x.rgb * mix( vec3( 0.056, 0.038, 0.027 ), vec3( 0.100, 0.070, 0.048 ), smoothstep( 0.35, 0.75, grSlow.r ) ) * ( 1.0 + clump * 0.6 ); dull = 0.80; }
			else if ( bed ) { f = x.rgb * mix( vec3( 0.150, 0.088, 0.046 ), vec3( 0.215, 0.115, 0.050 ), smoothstep( 0.45, 0.75, grSlow.r ) ) * ( 1.0 + clump * 0.6 ); dull = 0.70; }
			else if ( stones ) { f = x.rgb * vec3( 0.235, 0.215, 0.190 ) * ( 0.8 + 0.4 * grSlow.r ); dull = 0.72; }
			else if ( leaf ) { // leaves of several years, needles, twigs, humus, moss
				f = x.rgb * vec3( 0.135, 0.088, 0.054 ) * mix( vec3( 0.80, 0.76, 0.74 ), vec3( 1.20, 1.16, 1.10 ), grSlow.g ) * ( 1.0 + ( grFine.g - 0.5 ) * 0.7 ); f = mix( f, grSoil( 0.25 ) * ( 0.55 + 0.5 * x.a ) * ( 0.8 + 0.5 * grFine.g ), smoothstep( 0.60, 0.76, grSlow.r * 0.55 + grFine.r * 0.45 ) * ( 1.0 - x.a * 0.8 ) );
				f = mix( f, vec3( 0.052, 0.078, 0.022 ) * ( 0.6 + 0.9 * grFine.g ), smoothstep( 0.62, 0.74, grFine.r * 0.55 + grSlow.r * 0.45 ) * ( 1.0 - smoothstep( 0.35, 0.7, x.a ) ) * 0.8 ); f = mix( f, grSoil( 0.3 ) * ( 0.80 + 0.35 * x.a ) * ( 0.85 + 0.3 * grFine.r ), smoothstep( 0.0, 0.30, 1.0 - grEdge / 0.45 + ( grFine.g - 0.5 ) * 0.8 - x.a * 0.9 ) ); // feet and rain sweep the leaves off the border of a path
				k = smoothstep( 0.2, 0.8, forest + ( x.a - h ) * 0.6 * ( 1.0 - abs( forest * 2.0 - 1.0 ) ) ); dull = 0.74;
			} else { f = ( grCode == 11 ? vec3( 0.335, 0.186, 0.108 ) : grCode == 12 ? vec3( 0.50, 0.43, 0.31 ) : grCode == 13 ? vec3( 0.045, 0.040, 0.028 ) : grSoil( clamp( 0.25 + ( grSlow.r - 0.5 ) * 2.0, 0.0, 0.8 ) ) ) * x.rgb * ( 0.85 + 0.3 * grFine.r ); if ( lawn ) k = smoothstep( - 0.14, 0.14, bare * 1.28 - 0.14 - h ); }
			c = mix( c, f, k ); t = mix( t, b, k ); h = mix( h, x.a, k ); grCavity = mix( grCavity, how.w + ( 1.14 - how.w ) * x.a, k ); grRough = mix( grRough, mix( 0.97, dull, x.a * x.a ), k ); grWave = mix( grWave, bed ? vec2( 0.12, 0.34 ) : stones ? vec2( 0.05, 0.14 ) : vec2( 0.16, 0.26 ), k ); if ( stones ) grSoft = 0.6;
		}
		if ( bed && ( grFlags & 2 ) != 0 ) { // the lawn grows over the rim in tongues of 2 to 15 cm, with crumbs of earth before them
			float w = 0.02 + 0.17 * smoothstep( 0.30, 0.72, grFine.r * 0.65 + grFine.g * 0.35 ), over = smoothstep( 0.0, 0.02 + grFoot, w - grEdge + ( g.a - 0.5 ) * 0.05 ), crumbs = 1.0 - smoothstep( 0.0, 0.11, grEdge - w + ( h - 0.5 ) * 0.10 );
			c = mix( c, grSoil( 0.2 ) * ( 0.65 + 0.5 * h ), crumbs * 0.75 ); c = mix( c, tone * g.rgb * lawnUnder( grDist ), over ); h = mix( h, g.a, over ); grCavity = mix( grCavity, 0.60 + 0.58 * g.a, over ); t *= 1.0 - over;
		}
		c = mix( vec3( 0.085, 0.064, 0.042 ), c, smoothstep( 0.30, 0.75, gap + ( h - 0.5 ) * 0.5 ) ); grCavity *= gap; grC = c; grH = h; grTilt = vec3( t.x, 0.0, t.y ) * 0.9;
	}
}
const float HALF_WIDTH[ 8 ] = float[ 8 ]( 0.0, 0.025, 0.05, 0.075, 0.10, 0.15, 0.225, 0.30 );
void ground( inout vec3 albedo, vec3 N ) {
	grStart(); float forest = grCode == 0 ? smoothstep( 0.42, 0.66, grLitter + ( grSlow.g - 0.5 ) * 0.35 ) : 0.0; grGround( forest );
	if ( grKind == 1 ) { int w = grFlags >> 4; float h = HALF_WIDTH[ w & 7 ], a = min( grSide * 0.6, w > 7 ? 0.20 : 0.03 ) + 0.0012, m = h > 0.0 ? ( 1.0 - smoothstep( h - a, h + a, abs( vPat.y ) ) ) * min( 1.0, 1.2 * h / a ) : 1.0; grC = mix( grC, vec3( 0.56, 0.58, 0.52 ), m * 0.88 * smoothstep( 0.10, 0.42, grH + ( grFine.g - 0.5 ) * 0.5 ) ); } // chalk lines of a playing field
	grTrod = grWear * 0.6; grFinish( N, forest ); albedo = max( grC, 0.0 );
}`;

// ================================================================ concrete slabs and kerbs, brick, setts
const PAVING = /* glsl */ `${RELIEF}${LINES}${OVERGROW}
/** World (x east, z south) to paving (along, across) and back: the same turn both ways. */
vec2 grTurn( vec2 w ) { float c = cos( grAng ), s = sin( grAng ); return vec2( w.x * c - w.y * s, - w.x * s - w.y * c ); }
void grConcrete( vec2 p, bool framed ) {
	bool kerb = grCode == 14, walk = ( grFlags & 1 ) != 0, face = ( grFlags & 4 ) != 0; float code = floor( vMat.z + 0.5 ), mid = mod( code, 2.0 ), px = max( length( grPx ), length( grPy ) ); // joints: spacing by the width of the walk (build.ts), wide walks also have one along the middle, plazas a square net, kerb stones 3.05 m
	if ( face ) { grSlow = grNoise( p + 17.0, 61.0 ); grFine = grNoise( p + 3.0, 7.3 ); } // of the face itself, or its stains would be stripes from top to bottom
	float span = kerb || code < 8.0 ? 3.0480 : ( code - mid ) * 0.04, u = p.x / span, iu = floor( u ), du = ( 0.5 - abs( u - iu - 0.5 ) ) * span, iv = 0.0, dv = 9.0; vec2 m = vec2( ( u - iu - 0.5 ) * span, p.y ); // m = place on the slab from its middle
	if ( ! walk && ! kerb ) { float q = p.y / span; iv = floor( q ); dv = ( 0.5 - abs( q - iv - 0.5 ) ) * span; m.y = ( q - iv - 0.5 ) * span; } else if ( mid > 0.5 && ! kerb ) { iv = step( 0.0, p.y ); dv = abs( p.y ); m.y = p.y - ( iv * 2.0 - 1.0 ) * 1.2; }
	vec4 r = grDice( vec2( iu, iv ) + code ); float d = min( du, dv ), aa = max( dv < du ? length( vec2( grPx.y, grPy.y ) ) : length( vec2( grPx.x, grPy.x ) ), 1e-4 ), near = 1.0 - smoothstep( 0.0025, 0.009, aa );
	int var = walk ? grFlags >> 4 : 5; float old = float( var & 3 ) * 0.333, open = float( var >> 2 ) * 0.333; bool fresh = ! kerb && r.w > 0.965; // here and there a slab has been renewed
	vec2 q = ( face ? p : p.yx ) + r.xy * 7.0, qx = face ? grPx : grPx.yx, qy = face ? grPy : grPy.yx; // broom strokes run across the walk
	float worn = fresh || face ? 0.0 : smoothstep( 0.60, 0.44, grFine.r * 0.50 + grSlow.g * 0.22 + r.z * 0.28 + 0.16 - open * 0.42 - 0.06 * old ); // skin gone, sand and gravel show
	vec4 s = mix( grTex( L_CONCRETE, q, qx, qy, 0.5 ), grTex( L_AGGREGATE, q, qx, qy, 0.62 ) * vec4( 1.0, 0.975, 0.93, 1.0 ), worn ); if ( face ) s.rgb = mix( vec3( 1.0 ), s.rgb, 0.3 ); vec2 t = worn > 0.5 ? grBump( L_AGGREGATE, q, qx, qy, 0.62 ) : grBump( L_CONCRETE, q, qx, qy, 0.5 ); t *= 0.75 + 0.5 * abs( worn - 0.5 );
	vec3 c = mix( vec3( 0.318, 0.284, 0.250 ), vec3( 0.282, 0.246, 0.214 ), old ) * mix( 1.0, grLum, 0.8 ) * s.rgb * ( fresh ? vec3( 1.16, 1.19, 1.23 ) : mix( 0.93, 1.06, r.x ) * mix( vec3( 1.015, 0.995, 0.97 ), vec3( 0.99, 1.00, 1.015 ), r.y ) );
	c *= 1.0 + ( grSlow.g - 0.5 ) * 0.50 + ( grFine.r - 0.5 ) * 0.42 + ( grFine.g - 0.5 ) * 0.26; // clouds of dirt, 5 cm to 3 m
	float spill = smoothstep( 0.615, 0.635, grFine.r * 0.7 + grSlow.g * 0.3 + ( grFine.g - 0.5 ) * 0.05 ), side = 1.0 - smoothstep( 0.0, 0.03 + 0.24 * grFine.r, grEdge ), rust = ( 1.0 - smoothstep( 0.006, 0.018 + 0.045 * grFine.g, grEdge ) ) * smoothstep( 0.40, 0.62, grFine.g + 0.25 * grLitter ); c *= mix( vec3( 1.0 ), vec3( 0.80, 0.77, 0.71 ), spill * 0.7 ); c = mix( c, c * vec3( 0.70, 0.64, 0.55 ), side * 0.6 ); c = mix( c, vec3( 0.205, 0.128, 0.070 ) * s.rgb, rust * 0.55 ); // stains, dirty borders, what the rain has left along them
	if ( walk && px < 0.06 ) { // carts and shoes
		float w = p.y - grZig( p.x * 0.21, 3.1 ) * 0.5, tyre = exp( - pow2( ( abs( w ) - 0.52 ) / 0.075 ) ) * smoothstep( 0.52, 0.66, grSlow.r + ( grFine.r - 0.5 ) * 0.5 ); vec2 z = grW / 0.53, i = floor( z ); vec4 k = grDice( i + 8.1 ); vec2 o = ( fract( z ) - 0.5 ) * 0.53, a = vec2( cos( k.y * 6.3 ), sin( k.y * 6.3 ) ); float x = dot( o, a ), y = dot( o, vec2( - a.y, a.x ) ) + x * x * 1.6, scuff = step( k.x, 0.22 ) * ( 1.0 - smoothstep( 0.010, 0.024, abs( y ) ) ) * ( 1.0 - smoothstep( 0.05, 0.15, abs( x ) ) ) * smoothstep( 0.40, 0.62, s.a + grFine.g - 0.4 ); c *= 1.0 - 0.13 * tyre - 0.30 * scuff;
		vec2 g = ( fract( z + 0.37 ) - 0.2 - 0.6 * k.zw ) * 0.53; float gum = step( k.x, 0.93 ) * step( 0.70, k.x ) * near * ( 1.0 - smoothstep( 0.7, 1.0, ( length( g ) + ( grFine.g - 0.5 ) * 0.010 ) / ( 0.007 + 0.009 * k.y ) ) ); c = mix( c, vec3( 0.085, 0.082, 0.078 ), gum * 0.75 );
	}
	if ( grLitter > 0.12 && grDist < 14.0 ) { float l = grTop( L_SCATTER, ( grW + 0.71 ) * 0.4167, grDx * 0.4167, grDy * 0.4167 ); c *= mix( vec3( 1.0 ), vec3( 0.76, 0.67, 0.54 ), smoothstep( 0.83, 0.87, l ) * smoothstep( 0.12, 0.4, grLitter ) * 0.75 ); } // brown prints of leaves that lay there in the rain
	float crack = 0.0; if ( ! face && ! kerb && px < 0.06 ) { // from joint to joint or across a corner of a slab, and on old walks right across the way
		bool over = r.x < 0.6; float g = over ? 1.5708 + ( r.y - 0.5 ) * 0.5 : 0.55 + r.y * 0.6; vec2 a = vec2( cos( g ), sin( g ) ); float x = dot( m, a ), y = dot( m, vec2( - a.y, a.x ) ) - ( r.w - 0.45 ) * span * ( over ? 0.5 : 0.8 ) - grZig( x * 1.6, r.x * 91.0 ) * 0.24, w = mix( 0.0007, 0.0030, grFine.g ); if ( ! fresh && r.z < 0.12 + 0.20 * old ) crack = grLine( abs( y ), w, px );
		if ( walk && old > 0.3 ) { float cell = floor( p.x / 7.3 ), at = fract( sin( cell * 12.9898 + code ) * 43758.5453 ); if ( at < 0.25 + 0.5 * old ) crack = max( crack, grLine( abs( p.x - ( cell + 0.15 + 0.7 * fract( at * 71.7 ) ) * 7.3 - grZig( p.y * 0.8, cell ) * 0.9 ), w * 1.3, px ) ); }
	}
	bool wide = mod( floor( u + 0.5 ), 4.0 ) < 0.5 && du < dv; float half_ = wide ? 0.0060 : 0.0026, chip = smoothstep( 0.62, 0.74, grFine.g + ( r.z - 0.5 ) * 0.1 ) * 0.009; // every fourth joint is an expansion joint filled with tar board; edges are chipped
	float j = ( 1.0 - smoothstep( half_ - aa * 0.5, half_ + aa, d ) ) * min( 1.0, 2.0 * half_ / aa ), broken = smoothstep( 0.0, 0.003, chip + half_ - d ) * ( 1.0 - j ) * near, dirt = ( 1.0 - smoothstep( 0.0, 0.03 + 0.05 * grFine.r, d ) ) * 0.30, moss = smoothstep( 0.24, 0.80, grLitter + ( grFine.r - 0.5 ) * 0.7 );
	c *= 1.0 - dirt * ( 0.3 + grFine.g ); c = mix( c, c * vec3( 0.80, 0.74, 0.66 ), broken ); c = mix( c, wide ? vec3( 0.030, 0.028, 0.026 ) : mix( vec3( 0.046, 0.040, 0.030 ), vec3( 0.170, 0.135, 0.095 ), smoothstep( 0.56, 0.70, grFine.r ) ), j * 0.86 ); c *= 1.0 - 0.75 * crack;
	c = mix( c, vec3( 0.070, 0.080, 0.032 ), moss * 0.7 * max( max( j, crack ) * ( wide ? 0.3 : 1.0 ), ( 1.0 - smoothstep( 0.0, 0.14, grEdge ) ) * smoothstep( 0.35, 0.7, grFine.g ) ) );
	float trod = walk ? smoothstep( 0.10, 0.70, grEdge ) * ( 0.35 + grFine.r ) : 0.55; grCrack = max( j, crack ); grRough = mix( mix( 0.94, 0.64, clamp( trod, 0.0, 1.0 ) * ( fresh ? 0.3 : 1.0 ) ) + ( 0.5 - s.a ) * 0.22 + 0.2 * max( side, broken ), 0.97, grCrack );
	grH = s.a - 1.9 * j - 1.4 * crack - 0.5 * broken; grCavity = ( 1.0 - 0.7 * grCrack ) * ( 0.80 + 0.28 * s.a ); grShade *= 1.0 - 0.5 * grCrack; grWave = kerb ? vec2( 0.0 ) : vec2( 0.010, 0.016 );
	t *= 0.9; if ( ! face ) t = t.yx; if ( ! kerb ) t += ( r.xy - 0.5 ) * 0.014; float roll = clamp( 1.0 - ( d - half_ ) / 0.007, 0.0, 1.0 ) * near * ( 1.0 - j ); t += ( du < dv ? vec2( sign( m.x ), 0.0 ) : vec2( 0.0, sign( m.y ) ) ) * roll * roll * 0.55; // the edges of a slab are tooled round
	if ( framed ) t = grTurn( t ); grTilt = face ? vec3( 0.0 ) : vec3( t.x, 0.0, t.y ); grC = face ? c * ( 0.72 + 0.2 * grFine.r ) : c;
}

// brick pavers, 4 x 8 inches
const float BW = 0.1016; const vec3 CLAY_MEAN = vec3( 0.246, 0.102, 0.073 ), PAVER = vec3( 0.40, 0.345, 0.29 );
/** Which brick covers p: its number, the position from its middle (long side first) and whether it lies crosswise. */
void grBond( vec2 p, bool herr, out vec2 id, out vec2 o, out bool turned ) {
	turned = false; if ( ! herr ) { float r = floor( p.y / BW ), x = p.x / ( 2.0 * BW ) + 0.5 * mod( r, 2.0 ), c = floor( x ); id = vec2( c, r ); o = vec2( ( x - c ) * 2.0 * BW - BW, p.y - r * BW - BW * 0.5 ); }
	else { vec2 c = floor( p / BW ), f = p - c * BW; float k = mod( c.x - c.y, 4.0 ), up = k < 2.5 ? 1.0 : 0.0; turned = k > 1.5; id = turned ? vec2( c.x, c.y - up ) + 57.0 : vec2( c.x - k, c.y ); o = ( turned ? vec2( f.y + up * BW, f.x ) : vec2( f.x + k * BW, f.y ) ) - vec2( BW, BW * 0.5 ); }
}
vec3 grClay( vec4 r ) { return ( r.x < 0.42 ? vec3( 0.262, 0.106, 0.074 ) : r.x < 0.68 ? vec3( 0.305, 0.130, 0.090 ) : r.x < 0.90 ? vec3( 0.205, 0.080, 0.059 ) : vec3( 0.128, 0.073, 0.060 ) ) * ( 0.88 + 0.24 * r.y ); }
void grBrick( vec2 p, bool framed ) {
	bool herr = grCode != 2, clay = grCode != 15, turned, turned0 = false; const mat2 H = mat2( 0.70711, - 0.70711, 0.70711, 0.70711 ); vec2 dx = grPx, dy = grPy, eye = framed ? grTurn( grEye ) : grEye, sun = framed ? grTurn( grSun ) : grSun; if ( herr ) { p = H * p; dx = H * dx; dy = H * dy; eye = H * eye; sun = H * sun; }
	vec2 major = dot( dx, dx ) > dot( dy, dy ) ? dx : dy, id, o, o0 = vec2( 0.0 ), z0 = vec2( - 1.0 ); float hi = length( major ), lo = min( length( dx ), length( dy ) ), joint = 0.0, s0 = - 1.0, near = 1.0 - smoothstep( 0.0015, 0.0050, lo ), ragged = ( grFine.g - 0.5 ) * 0.0034 * near; vec3 c = vec3( 0.0 ); vec4 r, r0 = vec4( 0.5 );
	int n = hi > 0.010 ? 4 : 1; float f = 1.0 / float( n ), aa = max( lo, hi * f ) * 0.6 + 0.0003; // up to four samples along the long axis of the pixel
	for ( int i = 0; i < 4; i ++ ) {
		if ( i >= n ) break; grBond( p + major * ( ( float( i ) + 0.5 ) * f - 0.5 ), herr, id, o, turned ); r = grDice( id ); o += ( r.xy - 0.5 ) * 0.0020 + ( r.z - 0.5 ) * 0.014 * vec2( - o.y, o.x ); // none lies quite true, so that no two joints are alike
		vec2 z = abs( o ) - vec2( BW, BW * 0.5 ) + 0.0044 + 0.0012 * r.w + ragged; float s = length( max( z, 0.0 ) ) + min( max( z.x, z.y ), 0.0 ) - 0.003; joint += smoothstep( - aa, aa, s ); c += clay ? grClay( r ) : PAVER * ( 0.86 + 0.28 * r.x ); if ( i == n / 2 ) { o0 = o; r0 = r; z0 = z; s0 = s; turned0 = turned; }
	}
	c *= f; joint *= f; float fade = smoothstep( 0.35, 1.4, hi * f / BW ); c = mix( c, clay ? CLAY_MEAN : PAVER, fade ); joint = mix( joint, 0.055, fade );
	vec2 l = o0 + r0.zw * vec2( 5.0, 3.0 ); if ( turned0 ) { dx = dx.yx; dy = dy.yx; } vec4 s = grTex( L_CLAY, l, dx, dy, 1.25 ); vec2 t = grBump( L_CLAY, l, dx, dy, 1.25 ) * 0.8; c *= mix( vec3( 1.0 ), s.rgb, clay ? 1.0 : 0.8 ) * grLum;
	bool end = z0.x > z0.y; float roll = clamp( 1.0 + s0 / ( 0.0045 + 0.004 * r0.y ), 0.0, 1.0 ); t += ( r0.zw - 0.5 ) * 0.045 + ( end ? vec2( sign( o0.x ), 0.0 ) : vec2( 0.0, sign( o0.y ) ) ) * roll * roll * 0.75 * near * ( 1.0 - joint ); if ( turned0 ) t = t.yx; if ( herr ) t = vec2( t.x - t.y, t.x + t.y ) * 0.70711; // rounded edges; every brick lies a little differently
	float bloom = smoothstep( 0.60, 0.76, grSlow.g * 0.45 + grFine.r * 0.55 ) * ( 0.25 + 0.75 * r0.z ) * ( clay ? 1.0 : 0.3 ), grime = smoothstep( 0.50, 0.75, grFine.r * 0.5 + ( 1.0 - grSlow.g ) * 0.5 ), side = 1.0 - smoothstep( 0.0, 0.06 + 0.25 * grFine.r, grEdge );
	c = mix( c, c * 0.62 + vec3( 0.125, 0.112, 0.100 ), bloom * 0.42 * smoothstep( 0.2, 0.7, s.a + grFine.g - 0.4 ) ); c *= ( 1.0 - 0.16 * grime ) * ( 1.0 + ( grFine.g - 0.5 ) * 0.14 ) * ( 1.0 - 0.22 * roll * near ); c = mix( c, c * vec3( 0.62, 0.60, 0.56 ), side * 0.7 );
	// joints: here full of pale sand, there washed out; how much of their bottom the sun reaches and how much of it one sees depends on the way they run
	bool alongX = end != turned0; float hollow = smoothstep( 0.36, 0.60, grSlow.g * 0.45 + grFine.r * 0.40 + r0.w * 0.15 ), deep = mix( 0.0007, 0.0055, hollow ), lit = 1.0 - 0.8 * clamp( deep * abs( alongX ? sun.x : sun.y ) / 0.0042, 0.0, 1.0 ), hid = clamp( deep * abs( alongX ? eye.x : eye.y ) / 0.0042, 0.0, 1.0 ), moss = smoothstep( 0.28, 0.80, grLitter + ( grFine.r - 0.5 ) * 0.8 );
	vec3 fill = mix( mix( vec3( 0.270, 0.212, 0.150 ), vec3( 0.066, 0.048, 0.034 ), hollow ), vec3( 0.050, 0.060, 0.026 ), moss * 0.85 ); c = mix( c, mix( fill, c * 0.5, hid * 0.8 ), joint * 0.92 );
	grC = c; grCrack = joint; grH = 0.5 + s.a * 0.4 - 1.5 * joint; grRough = mix( mix( 0.60, 0.92, r0.y ) + ( 0.5 - s.a ) * 0.25 + 0.12 * grime, 0.97, joint ); grCavity = ( 1.0 - joint * mix( 0.15, 0.62, hollow ) ) * ( 0.86 + 0.18 * s.a ); grShade *= 1.0 - joint * ( 1.0 - lit ); grWave = vec2( 0.045, 0.030 ); if ( framed ) t = grTurn( t ); grTilt = vec3( t.x, 0.0, t.y );
}
void grSetts( vec2 p, bool framed ) { p += grDig( L_SETTS, p, grPx, grPy, 0.5263, 0.012, framed ? grTurn( grEye ) : grEye, framed ? grTurn( grSun ) : grSun, 5 ); vec4 s = grTex( L_SETTS, p, grPx, grPy, 0.5263 ); vec2 t = grBump( L_SETTS, p, grPx, grPy, 0.5263 ); grC = s.rgb * vec3( 0.30, 0.295, 0.285 ) * grLum * ( 1.0 + ( grFine.r - 0.5 ) * 0.3 ); grH = s.a; grCavity = 0.42 + 0.64 * smoothstep( 0.0, 0.45, s.a ); grRough = mix( 0.96, 0.62, smoothstep( 0.2, 0.8, s.a ) ); if ( framed ) t = grTurn( t ); grTilt = vec3( t.x, 0.0, t.y ); grWave = vec2( 0.03, 0.03 ); }
/** Cast plate with a square grid of low domes, 6 cm apart, where a walk meets the street. */
void grPlate() {
	vec2 q = fract( vPat / 0.06 ) - 0.5; float r = length( q ) * 0.06, near = 1.0 - smoothstep( 0.004, 0.02, grSide ), dome = 1.0 - smoothstep( 0.0125, 0.0145, r ); grC = mix( vec3( 0.150, 0.052, 0.036 ), vec3( 0.215, 0.085, 0.060 ), dome * near ) * ( 0.8 + 0.4 * grFine.g ) * ( 1.0 - 0.35 * near * ( 1.0 - smoothstep( 0.0125, 0.0185, r ) ) * ( 1.0 - dome ) );
	vec2 t = grTurn( q / max( length( q ), 1e-3 ) * smoothstep( 0.004, 0.012, r ) * dome * near * 0.9 ); grTilt = vec3( t.x, 0.0, t.y ); grRough = 0.6; grCavity = 1.0; grH = 0.6;
}
void ground( inout vec3 albedo, vec3 N ) {
	grStart(); bool framed = ( grFlags & 12 ) != 0; vec2 p = framed ? vPat : grW; if ( ! framed ) { grPx = grDx; grPy = grDy; }
	if ( grKind == 7 ) grPlate(); else if ( grCode == 1 || grCode == 14 ) grConcrete( p, framed ); else if ( grCode == 8 ) grSetts( p, framed ); else grBrick( p, framed );
	if ( ( grFlags & 2 ) != 0 && grEdge < 0.25 && grDist < 60.0 ) grOvergrow();
	grTrod = grCode == 14 ? 0.05 : ( grFlags & 1 ) != 0 ? smoothstep( 1.25, 0.35, abs( vPat.y + ( grSlow.r - 0.5 ) * 1.4 ) + ( grFine.r - 0.5 ) * 0.8 ) : smoothstep( 0.30, 0.62, grSlow.r * 0.7 + grFine.r * 0.3 ) * 0.9; grFinish( N, 0.0 ); albedo = max( grC, 0.0 );
}`;

// ================================================================ asphalt, sports surfaces and what is painted on them
const STREET = /* glsl */ `${WILD(false)}${LINES}${OVERGROW}
/** Net of cracks round cells of size 1: distance to the nearest border between two cells. */
float grNet( vec2 p ) { vec2 c = floor( p ), f = p - c; float a = 8.0, b = 8.0; for ( int i = 0; i < 9; i ++ ) { vec2 g = vec2( i % 3 - 1, i / 3 - 1 ); float h = emHash12( c + g ); g += 0.12 + 0.76 * vec2( h, fract( h * 57.3 ) ) - f; h = dot( g, g ); if ( h < a ) { b = a; a = h; } else b = min( b, h ); } return ( sqrt( b ) - sqrt( a ) ) * 0.5; }
void grSport() {
	vec4 s = grTex( L_ASPHALT, grW, grDx, grDy, 1.2 ); vec2 t = grBump( L_ASPHALT, grW, grDx, grDy, 1.2 ); bool court = grCode == 10; grC = ( court ? vec3( 0.205, 0.215, 0.245 ) : vec3( 0.170, 0.195, 0.250 ) ) * grLum * mix( vec3( 1.0 ), vec3( dot( s.rgb, vec3( 0.333 ) ) ), court ? 0.14 : 0.34 ) * ( 1.0 + ( grFine.r - 0.5 ) * 0.14 + ( grSlow.g - 0.5 ) * 0.16 ); grRough = ( court ? 0.82 : 0.94 ) + ( 0.5 - s.a ) * 0.12; grGloss = court ? 0.45 : 0.20; grH = s.a; grCavity = 0.88 + 0.16 * s.a; grTilt = vec3( t.x, 0.0, t.y ) * 0.4; grWave = vec2( 0.010, 0.008 );
	if ( ! court ) { // eight lanes of 1.067 m round two half circles and straight on through both chutes (tools/ground/edits.py, TRACK)
		vec2 q = vec2( grW.x + 199.5, - grW.y - 183.0 ), n = vec2( sign( q.x ) * max( abs( q.x ) - 45.5, 0.0 ), q.y ); float l = max( length( n ), 1e-3 ); n = vec2( n.x, - n.y ) / l; vec2 k = vec2( l - 34.5, q.x > - 78.0 && q.x < 75.0 ? q.y - 34.5 : - 9.0 ) / 1.067, a = vec2( length( vec2( dot( grDx, n ), dot( grDy, n ) ) ), length( vec2( grDx.y, grDy.y ) ) ) * 0.6 + 0.0015;
		vec2 m = ( 1.0 - smoothstep( 0.025 - a, 0.025 + a, abs( k - floor( clamp( k, - 0.4, 8.4 ) + 0.5 ) ) * 1.067 ) ) * min( vec2( 1.0 ), 0.032 / a ); grC = mix( grC, vec3( 0.56, 0.57, 0.58 ), max( m.x, m.y ) * 0.85 );
	}
}
void grAsphalt() {
	vec4 big = grNoise( grW, 23.0 ); vec2 sh; vec4 s = grWild( L_ASPHALT, 0.5263, big.r * 0.6 + grSlow.g * 0.4, 0.0, 0, sh ); vec2 t = grBump( L_ASPHALT, grW + sh, grDx, grDy, 0.5263 ); float fine = 1.0 - 0.45 * smoothstep( 0.010, 0.060, grFoot );
	// lanes: wheels polish two tracks, oil drips between them, sand and leaves drift to the kerb, every lane was laid on its own
	float code = floor( vMat.z + 0.5 ), one = mod( code, 2.0 ), wide = ( code - one ) * 0.02, keep = vMat.y / 255.0, u = vPat.x, v = vPat.y, px = max( length( grPx ), length( grPy ) ), ax = length( vec2( grPx.x, grPy.x ) ), ay = length( vec2( grPx.y, grPy.y ) ); if ( wide < 1.0 || grKind > 0 ) { wide = 3.4; keep = 0.0; u = grW.x; v = grW.y; } float lane = v / wide + one * 0.5, il = floor( lane ), lv = ( lane - il - 0.5 ) * wide;
	float wander = ( grSlow.r - 0.5 ) * 0.5, track = exp( - pow2( ( abs( lv + wander ) - 0.80 ) / 0.33 ) ) * keep, drip = exp( - pow2( ( lv + wander ) / 0.40 ) ) * keep, dust = 1.0 - smoothstep( 0.0, 0.40 + 0.7 * grFine.r, grEdge - 0.35 ), tone = 1.0 + ( emHash12( vec2( il, floor( u / 73.0 ) ) + 3.0 ) - 0.5 ) * 0.14 * keep;
	vec3 c = vec3( 0.158, 0.152, 0.143 ) * grLum * mix( vec3( 1.0 ), s.rgb, 0.92 * fine ) * tone * ( 1.0 + ( big.r - 0.5 ) * 0.22 + ( grSlow.g - 0.5 ) * 0.24 + ( grFine.r - 0.5 ) * 0.20 + ( grFine.g - 0.5 ) * 0.12 ) * ( 1.0 + 0.11 * track - 0.17 * drip * ( 0.4 + 1.2 * grSlow.g ) );
	c = mix( c, c * 0.72 + vec3( 0.050, 0.041, 0.030 ), dust * ( 0.35 + 0.65 * smoothstep( 0.35, 0.7, grFine.g ) ) ); grRough = 0.93 + ( 0.45 - s.a ) * 0.34 - 0.13 * track + 0.10 * dust; float h = s.a, crack = 0.0, seal = 0.0;
	if ( grDist < 60.0 ) {
		// a cut from kerb to kerb for a pipe, or a square patch, filled with younger asphalt and sealed along its rim
		{ float cell = 37.0, i = floor( u / cell ); vec4 a = grDice( vec2( i, 5.3 ) ); bool cut = a.x < 0.16; vec2 hs = cut ? vec2( 0.35 + 0.3 * a.y, 30.0 ) : vec2( 0.7 + 2.6 * a.y, 0.6 + 1.1 * a.z ), o = vec2( u - ( i + 0.25 + 0.5 * a.w ) * cell, cut ? v : v - ( a.z - 0.5 ) * 6.0 ); o += ( grFine.rg - 0.5 ) * 0.05; vec2 e = hs - abs( o ); float d = min( e.x, e.y ), on = step( a.x, 0.62 ), in_ = smoothstep( - px, px, d ) * on, rim = grLine( abs( d ), 0.028 + 0.030 * grFine.g, px ) * on; c = mix( c, c * mix( vec3( 0.56, 0.57, 0.59 ), vec3( 0.80 ), a.y ), in_ ); grRough -= 0.03 * in_; seal = rim * step( 0.35, a.w ); crack = rim * 0.5; }
		// long cracks where two lanes meet, broken off and wandering; every second stretch has been sealed
		{ float line = floor( v / wide + one * 0.5 + 0.5 ), at = ( line - one * 0.5 ) * wide, st = floor( u / 8.7 ), a = emHash12( vec2( st, line + 11.0 ) ), d = abs( v - at - grZig( u * 0.42, line + 2.0 ) * 0.34 ), ends = smoothstep( 0.0, 0.8, 4.35 - abs( u - ( st + 0.5 ) * 8.7 ) ) * step( 0.05, keep ); if ( a < 0.24 ) seal = max( seal, grLine( d, 0.022 + 0.022 * grFine.g, ay ) * ends ); else if ( a < 0.62 ) crack = max( crack, grLine( d, 0.0015 + 0.0060 * grFine.g, ay ) * ends ); }
		// across the street every 8 to 25 m, through one lane or all, with a short branch
		{ float cell = 13.0, i = floor( u / cell ); vec4 a = grDice( vec2( i, 23.7 ) ); float at = ( i + 0.2 + 0.6 * a.y ) * cell, z = grZig( v * 0.55, i ) * 0.9, d = abs( u - at - z ), side = ( a.z < 0.4 ? 1.0 : smoothstep( - 0.3, 0.5, a.z < 0.7 ? v : - v ) ) * step( a.x, 0.72 ), w = v - ( a.w - 0.5 ) * 4.0; if ( a.x < 0.20 ) seal = max( seal, grLine( d, 0.020 + 0.020 * grFine.g, ax ) * side ); else crack = max( crack, grLine( d, 0.0012 + 0.0060 * grFine.g, ax ) * side );
			d = abs( u - at - z - w * ( a.w < 0.5 ? 0.9 : - 1.1 ) - grZig( v * 1.4, i + 40.0 ) * 0.3 ); crack = max( crack, grLine( d * 0.7, 0.0010 + 0.0040 * grFine.g, px ) * step( 0.0, w ) * ( 1.0 - smoothstep( 0.6, 1.6, w ) ) * side ); }
		// old lots and edges break up into plates
		float tired = smoothstep( 0.60, 0.74, big.r * 0.45 + grSlow.g * 0.35 + ( grCode == 5 ? 0.16 : 0.06 ) + 0.10 * track + 0.10 * dust + ( 1.0 - big.g ) * 0.10 );
		if ( tired > 0.01 && grDist < 34.0 ) { float z = grCode == 5 ? 1.35 : 0.62, d = grNet( ( grW + ( grFine.rg - 0.5 ) * 0.9 + ( grFine.gr - 0.5 ) * 0.4 ) / z ) * z; crack = max( crack, grLine( d, ( 0.0008 + 0.0050 * grFine.g ) * tired, px ) * smoothstep( 0.1, 0.6, tired ) ); }
	}
	float edge = smoothstep( 0.05, 0.6, crack ) * ( 1.0 - crack ); c *= 1.0 - 0.80 * crack - 0.10 * edge; c = mix( c, vec3( 0.026, 0.026, 0.027 ) * ( 0.7 + 0.9 * grSlow.g ) + 0.012 * s.a, seal * 0.86 ); h = mix( h - 1.2 * crack, 0.72, seal ); grRough = mix( mix( grRough, 0.98, crack ), 0.50 + 0.16 * s.a, seal ); t *= 1.0 - 0.8 * seal;
	grC = c; grH = h; grCrack = crack; grCavity = ( 0.70 + 0.40 * s.a ) * ( 1.0 - 0.6 * crack ); grCavity = mix( grCavity, 1.0, seal ); grTrod = 0.95 + 0.40 * track - 0.6 * ( 1.0 - smoothstep( 0.2, 0.9, grEdge ) ); grTilt = vec3( t.x, 0.0, t.y ) * 1.15; grWave = vec2( 0.020, 0.014 );
}
const float HALF_WIDTH[ 8 ] = float[ 8 ]( 0.0, 0.025, 0.05, 0.075, 0.10, 0.15, 0.225, 0.30 );
/** Paint on the surface that is already in the gr* globals. */
void grPaint() {
	int w = grFlags >> 4; float h = HALF_WIDTH[ w & 7 ], age = vMat.y / 255.0, a = min( grSide * 0.6, w > 7 ? 0.20 : 0.03 ) + 0.0012, x = abs( vPat.y ), m = 1.0; bool pair = grKind == 3; if ( pair || h > 0.0 ) { if ( pair ) { x = abs( x - 0.10 ); h = 0.05; } m = ( 1.0 - smoothstep( h - a, h + a, x ) ) * min( 1.0, 1.2 * h / a ); }
	float keep = smoothstep( 0.16, 0.46, 0.42 * grFine.r + 0.22 * grSlow.g + 0.36 * clamp( grH, 0.0, 1.0 ) + 0.5 - age - 0.30 * grCrack ); if ( grKind > 4 ) keep = grKind == 6 ? 1.0 : mix( 1.0, keep, 0.5 );
	vec3 c = grKind == 1 ? vec3( 0.58, 0.565, 0.525 ) : grKind < 4 ? vec3( 0.52, 0.300, 0.048 ) : grKind == 5 ? vec3( 0.075, 0.200, 0.120 ) : mix( vec3( 0.045, 0.130, 0.290 ), vec3( 0.030, 0.070, 0.135 ), age );
	m *= keep; grC = mix( grC, c * ( 0.86 + 0.28 * grFine.g ) * ( 0.80 + 0.22 * grH ), m ); grRough = mix( grRough, 0.66, m ); grTilt *= 1.0 - 0.45 * m; grCavity = mix( grCavity, 1.0, m * 0.6 );
}
void ground( inout vec3 albedo, vec3 N ) {
	grStart(); if ( grCode > 5 ) grSport(); else grAsphalt(); if ( grKind > 0 ) grPaint(); if ( ( grFlags & 2 ) != 0 && grEdge < 0.25 && grDist < 60.0 ) grOvergrow();
	grFinish( N, 0.0 ); albedo = max( grC, 0.0 );
}`;

/** Declarations and the function `ground` of one program. */
export const groundPars = (set: GroundSet): string => PARS + (set === 3 ? FAR : NEAR + [SOFT, PAVING, STREET][set]);
