import { EM_RIPPLES } from '../../sky/precipitation.ts';
import { LAWN_ALBEDO, LAWN_GLSL } from '../lawn.ts';
import { PINK } from './noise.ts';

/**
 * Surface shader of the ground.  One function per kind of surface; each leaves its result in the gr* globals.
 * Four programs are made of it (GroundSet), so that they compile side by side in about a second instead of one in seven: soft ground, paving, streets with sports surfaces, and the distance.
 * What keeps them quick to compile: explicit gradients everywhere, one call of the relief march per program, no early returns, and rain and snow only in a second set of programs (GR_WEATHER),
 * which are made when the weather turns: they are a good third of the code.
 *
 * Attributes: aMat = (material code, paving direction, seed, flags), whole numbers sent as fractions of 255 (Direct3D makes a program a second time for numbers that it cannot read as they are), aMix = (metres to the edge / 2.55, litter, wear, hollow depth), uv = paving metres along and across.
 * On lawn (code 0) the direction is that of the mowing bands (half turns) and the seed is the weight of sports turf; on concrete the seed holds the joint spacing.
 * On streets and lots (4, 5) uv = metres along and across the street, direction = how much traffic keeps to its lanes there (0 at junctions), seed = lane width in 2 cm (even), odd = one lane in the middle,
 * and the edge distance is that to the kerb.  On beds (6) the seed tells pine straw (0) from bark (255).
 * On setts (8) the seed tells granite setts (0) from large flags: 1 sandstone in three colours, 2 dark slate, 3 bluestone, 4 flagstones in many colours.
 * Flags: 1 coordinates follow a walk, 2 the edge meets lawn or soil, 4 upright kerb face, 8 has paving coordinates; on walks 16 * (0 new … 3 old) + 64 * (0 closed … 3 worn down to the stones), on bricks 16 basket weave, 32 set on end along a line.
 * Markings (tools/ground/markings.py) are thin pieces laid on the ground: code = 32 * kind + code of the surface below, uv = metres along and across the line, upper four flag bits = half its width in 2.5 cm (0 = filled shape), direction byte = age.
 * Kinds: 1 white, 2 yellow, 3 double yellow, 4 another paving inside the street, 5 green lane, 6 blue sports coating, 7 plate with domes for blind people.
 * Layers of the texture arrays (tools/ground/textures.py): colour relative to the layer mean, alpha = relief height; normals as (x, y) in r and a.
 */
export const GROUND_VERT_PARS = /* glsl */ `
attribute vec4 aMat; attribute vec4 aMix; varying vec4 vMat; varying vec4 vMix; varying vec2 vPat; varying vec3 vGw;
#define MAT floor( aMat * 255.0 + 0.5 )`;
/** The distance has nothing but places and normals. */
export const GROUND_FAR_VERT_PARS = '\nvarying vec3 vGw;';
/** Markings lie in the plane of the ground: they are drawn at their true place on the screen, but a little nearer in depth. */
export const GROUND_VERT_PULL = /* glsl */ `
if ( MAT.x > 31.5 ) gl_Position = projectionMatrix * vec4( mvPosition.xyz * ( MAT.x > 223.5 ? ( MAT.y > 199.0 ? 0.9984 : 0.9990 ) : MAT.x > 127.5 && MAT.x < 159.5 ? 0.9990 : MAT.w < 15.5 || mod( floor( MAT.w / 16.0 ), 8.0 ) > 4.5 ? 0.9976 : 0.9980 ), 1.0 );`;

/** 0 soft ground (lawn, woodland, beds, soil, gravel), 1 paving (concrete, brick, setts, kerbs), 2 streets and sports surfaces, 3 the coarse distance. Which code belongs to which: `setOf` in tools/ground/bake.ts. */
export type GroundSet = 0 | 1 | 2 | 3;

const PARS = /* glsl */ `
varying vec3 vGw;
uniform sampler2D uGrNoise; uniform float uGrDebug, uGrFrame;
// result of the surface functions; grWave = strength of soft bumps of 0.5-4 m and of 6-50 cm; grGloss = share of the mirror light that a porous surface keeps while it is dry (at a flat angle a plain rough surface would look like plastic)
vec3 grC = vec3( 0.2 ), grTilt = vec3( 0.0 ); float grH = 0.5, grRough = 0.92, grCavity = 1.0, grShade = 1.0, grSoft = 0.0, grSnow = 1.0, grWet = 1.0, grPool = 0.0, grCrack = 0.0, grGloss = 0.55; vec2 grWave = vec2( 0.0 );
vec2 grW, grDx, grDy; float grFoot, grLod; vec4 grSlow, grFine, grClouds;
${LAWN_GLSL}
vec4 grNoise( vec2 p, float metres ) { return textureLod( uGrNoise, p / metres, max( grLod + log2( 512.0 / metres ), 0.0 ) ); }
void grHere() { grW = vGw.xz; grDx = dFdx( grW ); grDy = dFdy( grW ); grFoot = sqrt( max( dot( grDx, grDx ), dot( grDy, grDy ) ) ) + 1e-6; grLod = log2( grFoot ); grSlow = grNoise( grW, 61.0 ); grFine = grNoise( grW, 7.3 ); grClouds = vec4( grSlow.rg, grFine.rg ); }
`;

const FAR = /* glsl */ `
uniform mediump sampler2DArray uGrColor, uGrNormal; uniform sampler2D uGrFar, uGrOuter;
/** The distance: photo colours without their shadows. Beside the border of the detailed ground one can stand on it as well, and the photograph is only a blur there: by its colour the grain of a lawn or of asphalt lies over it, with an edge between the two. */
void ground( inout vec3 albedo, vec3 N ) {
	grHere(); vec2 q = vec2( grW.x + 620.0, grW.y + 960.0 ) / 1440.0, e = min( q, 1.0 - q ); vec3 a = texture2D( uGrOuter, vec2( grW.x + 1700.0, grW.y + 2300.0 ) / 3800.0 ).rgb, b = texture2D( uGrFar, q ).rgb, c = mix( a, b, step( 0.0, min( e.x, e.y ) ) );
	float green = clamp( ( c.g - c.r * 0.96 ) / max( c.g, 1e-3 ) * 6.0, 0.0, 1.0 ), near = 1.0 - smoothstep( 0.15, 1.2, grFoot ); vec3 turf = lawnTone( grW, grClouds ), photo = c; c *= mix( vec3( 1.0 ), turf, green * 0.9 ); grRough = 0.95; grGloss = 0.40; float hi = max( c.r, max( c.g, c.b ) ); grSnow = mix( 0.5, 1.0, smoothstep( 0.10, 0.28, ( hi - min( c.r, min( c.g, c.b ) ) ) / max( hi, 1e-3 ) ) ); albedo = c * ( 0.90 + 0.2 * grFine.g );
	if ( near > 0.0 ) {
		float lawn = smoothstep( 0.43, 0.57, green + ( grFine.r - 0.5 ) * 0.45 + ( grFine.g - 0.5 ) * 0.25 ); vec4 g = textureGrad( uGrColor, vec3( grW * 0.7143, 0.0 ), grDx * 0.7143, grDy * 0.7143 ), s = textureGrad( uGrColor, vec3( grW * 1.2, 4.0 ), grDx * 1.2, grDy * 1.2 ), n = mix( textureGrad( uGrNormal, vec3( grW * 1.2, 4.0 ), grDx * 1.2, grDy * 1.2 ), textureGrad( uGrNormal, vec3( grW * 0.7143, 0.0 ), grDx * 0.7143, grDy * 0.7143 ), lawn );
		vec3 hard = mix( photo, vec3( dot( photo, vec3( 0.333 ) ) ), 0.6 ) * s.rgb, soft = mix( c, ${LAWN_ALBEDO} * turf, 0.6 ) * g.rgb * ( 0.55 + 0.9 * g.a ); albedo = mix( albedo, mix( hard, soft, lawn ) * 4.5454 * ( 0.85 + 0.3 * grFine.g ), near ); grTilt = vec3( n.r * 2.0 - 1.0, 0.0, n.a * 2.0 - 1.0 ) * 0.8 * near;
	}
}
vec3 grDebug( vec3 c ) { return c; }`;

const NEAR = /* glsl */ `
varying vec4 vMat; varying vec4 vMix; varying vec2 vPat;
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
vec2 grPx, grPy, grEye, grSun, grGrad; vec3 grView, grLawnRatio; float grEdge, grLitter, grWear, grDist, grAng, grSide, grDither, grLum, grTrod = 0.0; int grCode, grFlags, grKind; bool grWall = false; vec3 grFace; // grWall = a hem or a cut bank, grFace = its direction; grTrod = how much of the snow feet and wheels have cleared
${EM_RIPPLES}
/** Colour (relative, mean 1) and height of a layer; dx, dy = change of p per pixel, s = tiles per metre. */
vec4 grTex( float k, vec2 p, vec2 dx, vec2 dy, float s ) { vec4 c = textureGrad( uGrColor, vec3( p * s, k ), dx * s, dy * s ); return vec4( c.rgb * 4.5454, c.a ); }
vec2 grBump( float k, vec2 p, vec2 dx, vec2 dy, float s ) { vec4 n = textureGrad( uGrNormal, vec3( p * s, k ), dx * s, dy * s ); return vec2( n.r, n.a ) * 2.0 - 1.0; }
float grTop( float k, vec2 p, vec2 dx, vec2 dy ) { return textureGrad( uGrColor, vec3( p, k ), dx, dy ).a; }
/** Four even numbers 0 … 1 for a cell. */
vec4 grDice( vec2 p ) { vec4 q = fract( vec4( p.xyxy ) * vec4( 0.1031, 0.1030, 0.0973, 0.1099 ) ); q += dot( q, q.wzxy + 33.33 ); return fract( ( q.xxyz + q.yzzw ) * q.zywx ); }

/** Fallen leaves: whole leaves with their shadow near the feet, their mean colour far away. fall = share of the ground they hide, tone = their colour. */
void grLeaves( float fall, vec3 tone ) {
	vec2 p = grW * 0.4167, dx = grDx * 0.4167, dy = grDy * 0.4167; vec4 l = textureGrad( uGrColor, vec3( p, L_SCATTER ), dx, dy );
	// share: what the texture really hides close by when it is cut at 1 - fall (measured). The heights draw together with every smaller mip level, so the cut follows them; where single leaves can no longer be seen, their mean takes over.
	float share = 0.68 * fall * sqrt( sqrt( fall ) ), even = exp2( 1.3 * grLod + 6.456 ), sharp = 1.0 / ( 1.0 + even ), top = 0.31 + sharp * ( 0.66 - 1.95 * share + share * share ), a = mix( clamp( ( l.a - top ) / ( 0.030 + 0.152 * sharp * min( even, 1.0 ) ) + 0.5, 0.0, 1.0 ), share, 0.85 * RAMP( 0.012, 0.050, grFoot ) );
	if ( grDist < 10.0 ) { vec2 s = clamp( vec2( ( grTop( L_SCATTER, p + uEmSunDir.xz * ( 0.0054 / max( uEmSunDir.y, 0.22 ) ), dx, dy ) - top ) * 18.8 + 0.22, ( l.a - top ) * 5.26 + 1.16 ), 0.0, 1.0 ) * ( 1.0 - a ); grShade *= 1.0 - 0.62 * s.x * clamp( 2.5 - 0.25 * grDist, 0.0, 1.0 ); grCavity *= 1.0 - 0.25 * s.y; }
	vec4 n = textureGrad( uGrNormal, vec3( p, L_SCATTER ), dx, dy ); vec3 c = mix( vec3( dot( l.rgb, vec3( 0.3, 0.5, 0.2 ) ) ), l.rgb, 0.45 + 0.35 * uEmSeason.z ) * tone * mix( 5.68, 3.55, clamp( grSlow.r * 2.2 - 1.0 + grFine.r * 0.8, 0.0, 1.0 ) );
	grC = mix( grC, c, a ); grTilt = mix( grTilt, vec3( n.r, 0.5, n.a ) * 2.8 - 1.4, a ); vec3 o = mix( vec3( grCavity, grRough, grH ), vec3( 0.95, 0.70, 0.85 ), a ); grCavity = o.x; grRough = o.y; grH = o.z;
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
/** Thin snow follows the grain of what it falls on: in brick, soil and turf it fills the low places first, on asphalt and concrete it melts there first.  Feet press it down along the ways, wheels clear it, bare ground beside it is wet.  Single prints: src/world/prints.ts. */
void grWinter( float up ) {
	float foot = sqrt( grFoot * min( length( grDx ), length( grDy ) ) ), l = max( log2( foot * 512.0 / 7.3 ), 0.0 ); vec4 f = textureLod( uGrNoise, grW / 7.3, l ), f2 = textureLod( uGrNoise, grW / 1.9, l + 1.94 ); // finer than elsewhere, or its border would smear at a flat view
	float open = emOpen( emVisCoeffs( vGw + vec3( 0.0, 0.6, 0.0 ) ) ), n = f.r * 0.36 + f.g * 0.26 + f2.g * 0.18 + grSlow.g * 0.20, h = clamp( grH, 0.0, 1.0 ), a = uEmWeather.z * 1.18 * smoothstep( 0.35, 0.90, up ) * open;
	bool top = grCode == 1 || grCode == 4 || grCode == 5; float d = a * mix( 1.9, 0.60, grTrod ) - 0.28 - ( n - 0.5 ) * 1.6 - ( top ? 1.0 - h : h ) * 0.40, soft = 0.03 + min( foot * 4.0, 0.30 ), k = smoothstep( - soft, soft, d ), thick = smoothstep( 0.0, 0.45, d ), pack = clamp( grTrod * 1.1 - thick * 0.3, 0.0, 1.0 ), damp = ( 1.0 - k ) * smoothstep( 0.1, 0.5, a );
	vec3 c = mix( vec3( 0.84, 0.87, 0.92 ), vec3( 0.56, 0.58, 0.62 ), pack * 0.75 ); if ( grCode == 4 || grCode == 5 ) c = mix( c, vec3( 0.34, 0.33, 0.32 ), 0.4 * grTrod );
	grC = mix( grC * ( 1.0 - 0.36 * damp ), c * ( 0.94 + 0.12 * grFine.g ), k ); grRough = mix( mix( grRough, 0.5, damp * 0.6 ), 0.78, k ); grTilt = mix( grTilt, - vec3( grFine.b * 2.0 - 1.0, 0.0, grFine.a * 2.0 - 1.0 ) * mix( 0.25, 0.50, pack ), k );
	grCavity = mix( grCavity, 1.0 - 0.20 * ( 1.0 - thick ), k ); grShade = mix( grShade, 1.0, k ); grGloss = mix( grGloss, 0.7, k ); grPool *= 1.0 - k; grWet *= 1.0 - k; grSnow = 0.0;
}
void grStart() {
	grHere(); grPx = dFdx( vPat ); grPy = dFdy( vPat ); grSide = length( vec2( grPx.y, grPy.y ) );
	grCode = int( vMat.x + 0.5 ); grKind = grCode / 32; grCode -= 32 * grKind; grFlags = int( vMat.w + 0.5 ); grView = vGw - cameraPosition; grDist = length( grView ); grView /= grDist; grEdge = vMix.x * 2.55; grLitter = vMix.y; grWear = vMix.z; grAng = vMat.y * 0.0245437;
	grDither = fract( 52.9829189 * fract( dot( gl_FragCoord.xy + 5.588238 * mod( uGrFrame, 64.0 ), vec2( 0.06711056, 0.00583715 ) ) ) ); grEye = grView.xz / max( - grView.y, 0.20 ); grSun = uEmSunDir.xz / max( uEmSunDir.y, 0.10 );
	vec4 m = texture2D( uGrMacro, vec2( grW.x + 620.0, grW.y + 960.0 ) / 1440.0 ) * 2.0; grLawnRatio = m.rgb; grLum = m.a;
	float det = grDx.x * grDy.y - grDx.y * grDy.x; vec2 e = vec2( dFdx( vMix.x ), dFdy( vMix.x ) ) * 2.55; grGrad = abs( det ) < 1e-14 ? vec2( 0.0 ) : vec2( e.x * grDy.y - e.y * grDx.y, e.y * grDx.x - e.x * grDy.x ) / det;
	// a steep face without coordinates of its own is seen from its side, as bare earth, kerb stone or brick: from above its texture would be drawn out to stripes like planks
	vec3 a = dFdx( vGw ), b = dFdy( vGw ), up = cross( a, b );
	if ( ( grFlags & 4 ) == 0 && grKind == 0 && up.y * up.y < 0.25 * dot( up, up ) ) {
		vec2 t = normalize( vec2( up.z, - up.x ) ); grWall = true; grFace = normalize( up ) * ( dot( up, grView ) > 0.0 ? - 1.0 : 1.0 ); grW = vec2( dot( vGw.xz, t ), - vGw.y ); grDx = vec2( dot( a.xz, t ), - a.y ); grDy = vec2( dot( b.xz, t ), - b.y );
		grFoot = sqrt( max( dot( grDx, grDx ), dot( grDy, grDy ) ) ) + 1e-6; grLod = log2( grFoot ); grSlow = grNoise( grW + 17.0, 61.0 ); grFine = grNoise( grW + 17.0, 7.3 ); grEdge = 1.0; grFlags = 4; if ( grCode == 0 || grCode == 6 ) grCode = 16; else if ( grCode == 1 ) grCode = 14;
	}
}
/** Leaves, soft bumps and water on top of any surface, then what trodden and cleared ways do to snow. */
void grFinish( vec3 N, float forest ) {
	if ( grWall ) { grTilt = grFace - N; grRough = 0.95; } else {
	vec4 drop = lawnDrop( grW, grLitter, grClouds, forest ); float fall = ( grFlags & 4 ) != 0 ? 0.0 : clamp( lawnFlat( drop.a * lawnGather( grEdge, ( grFlags & 2 ) != 0, grCode == 4 || grCode == 5 || grCode == 14, grCode != 0 && grCode != 6 ), grDist ), 0.0, 0.88 ); if ( fall > 0.004 ) grLeaves( fall, drop.rgb );
	vec2 hill = ( grSlow.ba * 2.0 - 1.0 ) * grWave.x + ( grFine.ba * 2.0 - 1.0 ) * grWave.y; grTilt -= vec3( hill.x, 0.0, hill.y ); grRough = clamp( mix( grRough, max( grRough, 0.80 ), smoothstep( 0.02, 0.10, grFoot ) * 0.6 ), 0.05, 1.0 ); // what is too fine to be seen makes the distance rougher
	#ifdef GR_WEATHER
	if ( ( grFlags & 4 ) == 0 ) { if ( uEmWeather.x > 0.01 ) { grDry( vMix.w * 0.06375 ); grWater( vMix.w * 0.06375, N.y, forest ); } if ( uEmWeather.z > 0.004 ) grWinter( N.y ); }
	#endif
	}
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
const OVERGROW = /* glsl */ `
/** Edge of a slab: rounded rim, soil washed onto it, grass that hangs over by a few centimetres. */
void grOvergrow() {
	float rim = ( 1.0 - smoothstep( 0.0, 0.012 + grFoot, grEdge ) ) * min( 1.0, 0.02 / grFoot ); grTilt -= vec3( grGrad.x, 0.0, grGrad.y ) * 0.55 * rim; grC *= 1.0 - 0.30 * ( 1.0 - smoothstep( 0.0, 0.05, grEdge + ( grFine.g - 0.5 ) * 0.05 ) );
	float wild = smoothstep( 0.38, 0.62, grSlow.g * 0.7 + grSlow.r * 0.3 );
	// the shadow of the turf beside it: height of the ray to the sun where it crosses the rim, against the height of the grass there
	float toward = - dot( grGrad, uEmSunDir.xz ), way = grEdge / max( toward, 1e-3 ), tall = 0.025 + 0.075 * smoothstep( 0.25, 0.75, textureLod( uGrNoise, ( grW + uEmSunDir.xz * min( way, 0.6 ) ) / 7.3, 0.0 ).g ); grShade *= 1.0 - 0.85 * step( 0.0, toward ) * ( 1.0 - smoothstep( tall * 0.35, tall * 1.10, way * uEmSunDir.y ) ) * ( 1.0 - smoothstep( 0.16, 0.25, grEdge ) );
	if ( grEdge < 0.18 ) {
		vec4 g = grTex( L_LAWN, grW, grDx, grDy, 0.7143 ); float over = smoothstep( 0.0, 0.012 + grFoot, 0.012 + ( grFine.g - 0.5 ) * mix( 0.12, 0.24, wild ) + ( grFine.r - 0.5 ) * mix( 0.07, 0.16, wild ) + ( g.a - 0.4 ) * 0.05 - grEdge );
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
	bool lawn = grCode == 0, bed = grCode == 6, slab = false; vec2 t = vec2( 0.0 ); vec3 c = vec3( 0.0 ), v = grView, tone = vec3( 1.0 ); vec4 g = vec4( 1.0, 1.0, 1.0, 0.5 ); float bare = 1.0, h = 0.5, gap = 1.0, under = lawnUnder( grDist ); grSoft = 1.0; grRough = 0.95; grGloss = 0.40; grWave = vec2( 0.10, 0.20 );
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
			float thatch = ( 1.0 - smoothstep( 0.08, 0.36, h + ( grFine.r - 0.5 ) * 0.4 ) ) * mix( 0.5, 0.25, cool ) + thin * 0.4; c = mix( c, vec3( 0.110, 0.084, 0.046 ), thatch * ( 1.0 - low * 0.8 ) ) * under * ( 1.0 + vec3( 0.50, 0.32, 0.65 ) * ( smoothstep( 0.60, 0.98, grDist / max( uLawnBlades.x, 1.0 ) ) * smoothstep( 0.72, 0.90, low ) * step( 1.0, uLawnBlades.x ) ) ); grTurf( c, h, t ); // where the blades end the ground takes over their light tips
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
				f = x.rgb * vec3( 0.130, 0.094, 0.060 ) * mix( vec3( 0.80, 0.76, 0.74 ), vec3( 1.20, 1.16, 1.10 ), grSlow.g ) * ( 1.0 + ( grFine.g - 0.5 ) * 0.7 ); f = mix( f, grSoil( 0.25 ) * ( 0.55 + 0.5 * x.a ) * ( 0.8 + 0.5 * grFine.g ), smoothstep( 0.60, 0.76, grSlow.r * 0.55 + grFine.r * 0.45 ) * ( 1.0 - x.a * 0.8 ) );
				f = mix( f, vec3( 0.052, 0.078, 0.022 ) * ( 0.6 + 0.9 * grFine.g ), smoothstep( 0.62, 0.74, grFine.r * 0.55 + grSlow.r * 0.45 ) * ( 1.0 - smoothstep( 0.35, 0.7, x.a ) ) * 0.8 ); f = mix( f, grSoil( 0.3 ) * ( 0.80 + 0.35 * x.a ) * ( 0.85 + 0.3 * grFine.r ), smoothstep( 0.0, 0.30, 1.0 - grEdge / 0.45 + ( grFine.g - 0.5 ) * 0.8 - x.a * 0.9 ) ); // feet and rain sweep the leaves off the border of a path
				k = smoothstep( 0.2, 0.8, forest + ( x.a - h ) * 0.6 * ( 1.0 - abs( forest * 2.0 - 1.0 ) ) ); dull = 0.74;
			} else { f = ( grCode == 11 ? vec3( 0.335, 0.186, 0.108 ) : grCode == 12 ? vec3( 0.50, 0.43, 0.31 ) : grCode == 13 ? vec3( 0.045, 0.040, 0.028 ) : ( grWall ? 0.55 : 1.0 ) * grSoil( clamp( 0.25 + ( grSlow.r - 0.5 ) * 2.0, 0.0, 0.8 ) ) ) * x.rgb * ( 0.85 + 0.3 * grFine.r ); if ( lawn ) k = smoothstep( - 0.14, 0.14, bare * 1.28 - 0.14 - h ); }
			c = mix( c, f, k ); t = mix( t, b, k ); h = mix( h, x.a, k ); grCavity = mix( grCavity, how.w + ( 1.14 - how.w ) * x.a, k ); grRough = mix( grRough, mix( 0.97, dull, x.a * x.a ), k ); grWave = mix( grWave, bed ? vec2( 0.12, 0.34 ) : stones ? vec2( 0.05, 0.14 ) : vec2( 0.16, 0.26 ), k ); if ( stones ) grSoft = 0.6;
		}
		if ( bed && ( grFlags & 2 ) != 0 ) { // the lawn grows over the rim in tongues of 2 to 15 cm, with crumbs of earth before them
			float w = 0.02 + 0.17 * smoothstep( 0.30, 0.72, grFine.r * 0.65 + grFine.g * 0.35 ), over = smoothstep( 0.0, 0.02 + grFoot, w - grEdge + ( g.a - 0.5 ) * 0.05 ), crumbs = 1.0 - smoothstep( 0.0, 0.11, grEdge - w + ( h - 0.5 ) * 0.10 );
			c = mix( c, grSoil( 0.2 ) * ( 0.65 + 0.5 * h ), crumbs * 0.75 ); c = mix( c, tone * g.rgb * under, over ); h = mix( h, g.a, over ); grCavity = mix( grCavity, 0.60 + 0.58 * g.a, over ); t *= 1.0 - over;
		}
		c = mix( vec3( 0.085, 0.064, 0.042 ), c, smoothstep( 0.30, 0.75, gap + ( h - 0.5 ) * 0.5 ) ); grCavity *= gap; grC = c; grH = h; grTilt = vec3( t.x, 0.0, t.y ) * 0.9;
	}
}
const float HALF_WIDTH[ 8 ] = float[ 8 ]( 0.0, 0.025, 0.05, 0.075, 0.10, 0.15, 0.225, 0.30 );
void ground( inout vec3 albedo, vec3 N ) {
	grStart(); float forest = grCode == 0 ? smoothstep( 0.42, 0.66, grLitter + ( grSlow.g - 0.5 ) * 0.35 ) : 0.0; grGround( forest );
	if ( grKind == 1 ) { int w = grFlags >> 4; float h = HALF_WIDTH[ w & 7 ], a = min( grSide * 0.6, w > 7 ? 0.20 : 0.03 ) + 0.0012, m = h > 0.0 ? ( 1.0 - smoothstep( h - a, h + a, abs( vPat.y ) ) ) * min( 1.0, 1.2 * h / a ) : 1.0; grC = mix( grC, vec3( 0.56, 0.58, 0.52 ), m * 0.88 * smoothstep( 0.10, 0.42, grH + ( grFine.g - 0.5 ) * 0.5 ) ); } // chalk lines of a playing field
	if ( grCode == 13 ) { // ponds, and the creek where it does not fall: green water under the sky, wet earth along the bank
		float w = RAMP( 0.05, 0.40, grEdge + grFine.g * 0.3 - 0.15 ) * RAMP( 0.985, 0.998, N.y ); vec4 n = grNoise( grW + uEmTime * vec2( 0.06, 0.04 ), 2.3 ); grC = mix( grC, vec3( 0.026, 0.034, 0.015 ) * ( 0.8 + 0.4 * grSlow.r ), w ); grTilt = mix( grTilt, vec3( n.b - 0.5, 0.0, n.a - 0.5 ) * 0.06, w ); vec3 o = mix( vec3( grRough, grCavity, grGloss ), vec3( 0.06, 1.0, 1.0 ), w ); grRough = o.x; grCavity = o.y; grGloss = o.z; grWave *= 1.0 - w;
	}
	grTrod = grWear * 0.6; grFinish( N, forest ); albedo = max( grC, 0.0 );
}`;


// ================================================================ concrete slabs and kerbs, brick, setts
const PAVING = /* glsl */ `${OVERGROW}
uniform mediump sampler2DArray uGrStones; // 0 cracks, 1 table of stones
/** World (x east, z south) to paving (along, across) and back: the same turn both ways. */
vec2 grTurn( vec2 w ) { float c = cos( grAng ), s = sin( grAng ); return vec2( w.x * c - w.y * s, - w.x * s - w.y * c ); }
const float BW = 0.1016; // bricks are 4 x 8 inches
/** Slabs of concrete, kerb stones, bricks, large flags and setts. First it finds out which stone covers p, how far its joints are and what it is made of; then one roll of the dice, one texture, one joint and one crack serve all of them. */
void grStones( vec2 p, bool framed ) {
	bool kerb = grCode == 14, slab = grCode == 1 || kerb, flag = grCode == 8, setts = flag && ( vMat.z < 0.5 || vMat.z > 4.5 ), brick = ! slab && ! flag, clay = brick && grCode != 15, walk = ( grFlags & 1 ) != 0, face = ( grFlags & 4 ) != 0, tar = false; int lay = clay && grKind == 0 ? ( grFlags >> 4 ) & 3 : 0; bool herr = brick && grCode != 2 && lay == 0; // 1 basket weave, 2 bricks on end along a line
	vec2 dx = grPx, dy = grPy, id = vec2( 0.0 ), at = p, gap = vec2( 9.0 ), wide = vec2( 0.0026 ); float seed = slab ? floor( vMat.z + 0.5 ) : 0.0; bool small = grCode == 1 && seed > 7.5 && seed < 8.5; float unit = small ? 0.2032 : 1.0, row = 0.75195, old = walk ? float( ( grFlags >> 4 ) & 3 ) * 0.333 : 0.333, open = walk ? float( grFlags >> 6 ) * 0.333 : 0.333;
	if ( face ) { grSlow = grNoise( p + 17.0, 61.0 ); grFine = grNoise( p + 17.0, 7.3 ); } // of the face itself, or its stains would be stripes from top to bottom
	if ( herr ) { const mat2 H = mat2( 0.70711, - 0.70711, 0.70711, 0.70711 ); p = H * p; dx = H * dx; dy = H * dy; } vec2 fw = abs( dx ) + abs( dy ) + 1e-5;
	if ( slab ) { // joints: spacing by the width of the walk (build.ts), wide walks also have one along the middle, plazas a square net, square pavers 0.20 m, kerb stones 3.05 m; every fourth joint is an expansion joint filled with tar board
		float mid = mod( seed, 2.0 ), span = kerb || seed < 8.0 ? 3.0480 : small ? 0.2032 : ( seed - mid ) * 0.04; bool net = ! walk && ! kerb; vec2 s = vec2( span, net ? span : 1000.0 ), u = p / s; if ( ! net && ( mid < 0.5 || kerb ) ) u.y += 0.5;
		id = floor( u ); u -= id; at = ( u - 0.5 ) * s; gap = s * 0.5 - abs( at ); tar = ! small && fract( ( id.x + floor( u.x + 0.5 ) ) * 0.25 ) < 0.1; if ( tar ) wide.x = 0.0060; if ( small ) wide = vec2( 0.0036 );
	} else if ( ! setts ) { // the table of stones
		unit = flag ? 0.3048 : BW; vec2 i = floor( p / unit ); vec4 b = floor( textureLod( uGrStones, vec3( ( lay > 0 ? fract( i / vec2( 64.0, 4.0 ) ) * vec2( 0.125, 0.0078125 ) + vec2( 0.0, 0.3828125 + 0.0078125 * float( lay ) ) : fract( i / 64.0 ) * 0.125 + vec2( 0.0, flag ? 0.25 : herr ? 0.125 : 0.0 ) ) + 0.000977, 1.0 ), 0.0 ) * 255.0 + 0.5 );
		id = i - b.xy; at = p - ( id + b.zw * 0.5 ) * unit; gap = b.zw * 0.5 * unit - abs( at ); wide = vec2( unit * 0.0148 + 0.0005 + ( grFine.g - 0.5 ) * 0.003 ); row = flag ? 0.75977 + vMat.z / 256.0 : lay > 0 ? lay > 1 ? 0.81445 : 0.77930 : clay ? 0.75586 : 0.75977;
	}
	vec4 r = grDice( id + seed ); float mean = RAMP( 0.80, 3.0, max( fw.x, fw.y ) / unit ), d = min( gap.x, gap.y ), near = RAMP( 0.009, 0.0025, min( fw.x, fw.y ) ), side = 1.0 - clamp( grEdge / ( 0.04 + 0.25 * grFine.r ), 0.0, 1.0 ), moss = RAMP( 0.635, 1.175, grLitter + grFine.r * 0.75 );
	vec2 l = clamp( ( wide - gap ) / fw + 0.55, 0.0, 1.0 ) * min( vec2( 1.0 ), 2.0 * wide / fw ); float joint = setts ? 0.0 : mix( max( l.x, l.y ), 0.045, mean ), crack = 0.0;
	// the surface: broom strokes across the walk where the skin of the concrete is whole, sand and gravel where it is gone; fired clay; cut stone
	bool fresh = slab && ! kerb && r.z > 0.965, worn = slab && ! small && ! fresh && ! face && grFine.r * 0.50 + grSlow.g * 0.22 + r.w * 0.28 - open * 0.42 - 0.06 * old < 0.36, swap = slab && ! face; vec3 how = brick ? vec3( L_CLAY, 1.25, 0.8 ) : setts ? vec3( L_SETTS, 0.5263, 1.0 ) : flag ? vec3( L_CONCRETE, 0.38, 1.3 ) : worn ? vec3( L_AGGREGATE, 0.62, 0.9 ) : vec3( L_CONCRETE, 0.5, 0.9 );
	vec2 q = at; if ( swap ) { q = at.yx; dx = dx.yx; dy = dy.yx; } if ( ! setts ) q += r.xy * 7.0; vec4 x = grTex( how.x, q, dx, dy, how.y ); vec2 t = grBump( how.x, q, dx, dy, how.y ) * how.z; if ( swap ) t = t.yx; if ( face ) x.rgb = 0.7 + 0.3 * x.rgb;
	vec3 amp = slab ? vec3( 0.50, 0.42, 0.26 ) : flag ? vec3( 0.24, 0.32, 0.0 ) : vec3( 0.0, 0.0, 0.14 ), c = slab ? mix( vec3( 0.318, 0.284, 0.250 ), vec3( 0.282, 0.246, 0.214 ), old ) : brick ? lay > 0 ? vec3( ${PINK.join(', ')} ) : clay ? vec3( 0.349, 0.153, 0.113 ) : vec3( 0.40, 0.345, 0.29 ) : setts ? vec3( 0.30, 0.295, 0.285 ) : vMat.z < 1.5 ? vec3( 0.229, 0.219, 0.202 ) : vMat.z < 2.5 ? vec3( 0.124, 0.131, 0.135 ) : vMat.z < 3.5 ? vec3( 0.161, 0.170, 0.174 ) : vec3( 0.225, 0.185, 0.150 ), fill;
	if ( grKind == 4 ) c *= mix( vec3( 1.20, 0.68, 0.53 ), vec3( 0.58, 0.80, 0.74 ), min( vMat.y / 100.0, 1.0 ) ); // between the bars of a crossing: red as long as it is new, brown after years of wheels
	c *= mix( 1.0, grLum, brick ? 1.0 : 0.8 ) * x.rgb * ( 1.0 + dot( amp, vec3( grSlow.g, grFine.rg ) - 0.5 ) ) * ( 1.0 - side * vec3( 0.22, 0.25, 0.29 ) ); if ( ! setts ) c *= mix( textureLod( uGrStones, vec3( ( floor( r.z * 63.99 ) + 0.5 ) / 512.0, row * 0.5, 1.0 ), 0.0 ).rgb * 2.0, vec3( 1.0 ), mean ); // every stone has a colour of its own; dirty borders
	float rough = mix( 0.62, 0.90, r.y ), keep = 1.0, lie = brick ? 0.045 : small ? 0.034 : 0.016; if ( small ) c *= 0.90 + 0.12 * r.w; /* no two pavers out of the same mould weather alike */
	if ( slab ) {
		c *= 1.0 - RAMP( 0.64, 0.66, grFine.r * 0.7 + grSlow.g * 0.3 + grFine.g * 0.05 ) * vec3( 0.14, 0.16, 0.20 ); c = mix( c, vec3( 0.205, 0.128, 0.070 ), RAMP( 0.40, 0.62, grFine.g + 0.25 * grLitter ) * clamp( 1.0 - ( grEdge - 0.006 ) / ( 0.012 + 0.045 * grFine.g ), 0.0, 1.0 ) * 0.5 ); // what was spilt; what the rain has left along the border
		if ( walk && near > 0.0 ) { vec2 z = grW / 0.53, i = floor( z ); vec4 k = grDice( i + 8.1 ); vec2 g = ( z - i - 0.2 - 0.6 * k.zw ) * 0.53; c *= 1.0 - 0.7 * near * step( 0.70, k.x ) * clamp( 3.3 - 3.3 * ( length( g ) + ( grFine.g - 0.5 ) * 0.010 ) / ( 0.007 + 0.009 * k.y ), 0.0, 1.0 ); } // chewing gum
		if ( grLitter > 0.12 && grDist < 14.0 ) c *= 1.0 - RAMP( 0.83, 0.87, grTop( L_SCATTER, ( grW + 0.71 ) * 0.4167, grDx * 0.4167, grDy * 0.4167 ) ) * RAMP( 0.12, 0.4, grLitter ) * vec3( 0.18, 0.25, 0.34 ); // brown prints of leaves that lay there in the rain
		if ( ! face && ! kerb && ! small && r.w < 0.30 + 0.5 * old ) { vec4 k = textureLod( uGrStones, vec3( p / 10.0 + r.xy, 0.0 ), grLod + 5.68 ); float w = max( k.g < 0.7 ? k.g - 0.28 : 0.0, 0.0 ) * ( 0.002 + 0.01 * grFine.g ), s = length( fw ) * 0.7; crack = clamp( ( w - abs( k.r - 0.5 ) * 0.1333 ) / s + 0.55, 0.0, 1.0 ) * min( 1.0, 2.0 * w / s ); }
		fill = tar ? vec3( 0.030, 0.028, 0.026 ) : mix( vec3( 0.046, 0.040, 0.030 ), vec3( 0.170, 0.135, 0.095 ), RAMP( 0.56, 0.70, grFine.r ) ); rough = 0.94 - ( fresh ? 0.09 : 0.30 ) * clamp( walk ? RAMP( 0.10, 0.70, grEdge ) * ( 0.35 + grFine.r ) : 0.55, 0.0, 1.0 ) + 0.2 * side; if ( kerb ) lie = 0.0;
	} else { // lime and grime; joints full of pale sand here, washed out there
		float s = grSlow.g * 0.45 + grFine.r * 0.55, grime = RAMP( 0.0, 0.25, grFine.r * 0.5 - grSlow.g * 0.5 ), hollow = flag ? vMat.z > 3.5 ? 0.1 : 0.9 : RAMP( 0.36, 0.60, s ); c += ( vec3( 0.125, 0.112, 0.100 ) - 0.38 * c ) * ( RAMP( 0.60, 0.76, s ) * ( 0.25 + 0.75 * r.w ) * ( clay ? 0.40 : 0.12 ) ); c *= 1.0 - 0.16 * grime;
		fill = mix( vec3( 0.302, 0.240, 0.173 ), vec3( 0.070, 0.055, 0.041 ), hollow ); rough += 0.12 * grime; keep = 0.5 + 0.5 * hollow;
	}
	fill = mix( fill, vec3( 0.055, 0.065, 0.027 ), moss * 0.8 ); c = mix( c, vec3( 0.070, 0.080, 0.032 ), moss * 0.7 * RAMP( 0.14, 0.0, grEdge ) * RAMP( 0.35, 0.7, grFine.g ) ); c *= 1.0 - ( 0.09 + 0.2 * grFine.g ) * clamp( 1.0 - d / ( brick ? 0.008 : small ? 0.014 : 0.03 + 0.05 * grFine.r ), 0.0, 1.0 );
	float hole = max( joint, crack ), roll = clamp( 1.0 - ( d - wide.y ) / 0.007, 0.0, 1.0 ) * near * ( 1.0 - joint ); if ( setts ) hole = 1.0 - RAMP( 0.0, 0.45, x.a );
	c = mix( c, fill, joint * 0.9 ) * ( 1.0 - 0.75 * crack ); if ( face ) c *= 0.72 + 0.2 * grFine.r;
	t += ( r.xy - 0.5 ) * lie * ( setts ? 0.0 : 1.0 ) + ( gap.x < gap.y ? vec2( sign( at.x ), 0.0 ) : vec2( 0.0, sign( at.y ) ) ) * roll * roll * 0.65; if ( herr ) t = vec2( t.x - t.y, t.x + t.y ) * 0.70711; if ( framed ) t = grTurn( t ); // every stone lies a little differently, and its edges are round
	grC = c; grTilt = face ? vec3( 0.0 ) : vec3( t.x, 0.0, t.y ); grCrack = hole; grRough = mix( rough + ( 0.5 - x.a ) * 0.23, 0.97, hole ); grH = x.a - 1.6 * joint - 1.4 * crack; grCavity = ( 1.0 - 0.62 * hole * keep ) * ( 0.83 + 0.24 * x.a ); grShade *= 1.0 - 0.5 * hole * keep; grWave = kerb ? vec2( 0.0 ) : brick ? vec2( 0.045, 0.030 ) : vec2( 0.012, 0.018 );
}
void ground( inout vec3 albedo, vec3 N ) {
	grStart(); bool framed = ! grWall && ( grFlags & 12 ) != 0; vec2 p = framed ? vPat : grW; if ( ! framed ) { grPx = grDx; grPy = grDy; } grStones( p, framed );
	if ( ( grFlags & 2 ) != 0 && grEdge < 0.25 && grDist < 60.0 ) grOvergrow();
	grTrod = grCode == 14 ? 0.05 : ( grFlags & 1 ) != 0 && ( grCode == 1 || grCode == 8 || grCode == 15 || ( grFlags & 32 ) == 0 ) ? RAMP( 1.25, 0.35, abs( vPat.y + ( grSlow.r - 0.5 ) * 1.4 ) + ( grFine.r - 0.5 ) * 0.8 ) : RAMP( 0.30, 0.62, grSlow.r * 0.7 + grFine.r * 0.3 ) * 0.9; grFinish( N, 0.0 ); albedo = max( grC, 0.0 );
}`;

// ================================================================ asphalt, sports surfaces and what is painted on them
const STREET = /* glsl */ `${WILD(false)}${OVERGROW}
uniform mediump sampler2DArray uGrStones;
/** The running track and the hard courts beside it: rubber granules, and acrylic paint with sand in it. */
void grSport() {
	bool court = grCode == 10; vec4 s = grTex( L_ASPHALT, grW, grDx, grDy, 1.2 ); vec2 t = grBump( L_ASPHALT, grW, grDx, grDy, 1.2 ), a = vec2( length( vec2( grDx.x, grDy.x ) ), length( vec2( grDx.y, grDy.y ) ) ) * 1.2 + 0.003; vec3 how = vec3( 0.48, 0.94, 0.20 ), c = vec3( 0.200, 0.218, 0.236 ); float crack = 0.0, line;
	if ( court ) { // six tennis courts in three pairs as in the aerial photo: blue up to the outer lines, grey around them, a strip of concrete between the second and the third
		vec2 q = abs( vec2( grW.x + ( grW.x < - 190.6 ? 208.04 : grW.x < - 156.6 ? 173.03 : 140.155 ), - grW.y - 347.35 ) ); q.x = abs( q.x - 7.31 ); bool inside = q.x < 5.485 && q.y < 11.885;
		vec3 v = clamp( ( 0.025 - abs( q.x - vec3( 5.46, 4.09, 0.0 ) ) ) / a.x * 1.3 + 0.5, 0.0, 1.0 ) * min( 1.0, 0.064 / a.x ); vec2 h = clamp( ( vec2( 0.04, 0.025 ) - abs( q.y - vec2( 11.845, 6.375 ) ) ) / a.y * 1.3 + 0.5, 0.0, 1.0 ) * min( vec2( 1.0 ), vec2( 0.102, 0.064 ) / a.y );
		line = inside ? max( max( max( v.x, v.y ), q.y < 6.4 || q.y > 11.74 ? v.z : 0.0 ), max( h.x, q.x < 4.115 ? h.y : 0.0 ) ) : 0.0; how = vec3( 0.62, 0.84, 0.34 );
		c = inside ? vec3( 0.064, 0.137, 0.250 ) : abs( grW.x + 190.88 ) < 0.82 ? vec3( 0.330, 0.315, 0.280 ) : vec3( 0.186, 0.212, 0.226 );
		float n = 0.55 * grSlow.r + 0.45 * grFine.r, dry = RAMP( 0.53, 0.60, n ); c *= 1.0 - 0.13 * dry * RAMP( 0.72, 0.58, n ) + 0.10 * RAMP( 0.62, 0.80, grFine.g ) * ( inside ? 1.0 : 0.4 ); // where puddles dry they leave a rim of dirt, and shoes rub the colour pale
		if ( grDist < 40.0 ) { vec4 k = textureGrad( uGrStones, vec3( grW / 24.0 + 0.5, 0.0 ), grDx / 24.0, grDy / 24.0 ); float px = sqrt( length( grDx ) * length( grDy ) ), w = 0.0022 * min( k.g * 1.6, 1.0 ); crack = clamp( ( w - abs( k.r - 0.5 ) * 0.32 ) / px + 0.55, 0.0, 1.0 ) * min( 1.0, 2.0 * w / px ); }
	} else { // eight lanes of 1.067 m round two half circles and straight on through both chutes (tools/ground/edits.py, TRACK)
		vec2 q = vec2( grW.x + 199.5, - grW.y - 183.0 ), n = vec2( sign( q.x ) * max( abs( q.x ) - 45.5, 0.0 ), q.y ); float l = max( length( n ), 1e-3 ); n = vec2( n.x, - n.y ) / l; vec2 k = vec2( l - 34.5, abs( q.x + 1.5 ) < 76.5 ? q.y - 34.5 : - 9.0 ) / 1.067; a.x = length( vec2( dot( grDx, n ), dot( grDy, n ) ) ) * 1.2 + 0.003;
		k = clamp( ( 0.025 - abs( k - floor( clamp( k, - 0.4, 8.4 ) + 0.5 ) ) * 1.067 ) / a * 1.3 + 0.5, 0.0, 1.0 ) * min( vec2( 1.0 ), 0.064 / a ); line = max( k.x, k.y ) * 0.85; c *= 1.0 - 0.10 * RAMP( 0.45, 0.70, 0.5 * grSlow.r + 0.5 * grFine.r );
	}
	grC = mix( c * ( grLum * ( 1.0 + how.x * ( dot( s.rgb, vec3( 0.333 ) ) - 1.0 ) ) * ( 0.80 + grFine.r * 0.14 + grFine.g * 0.10 + grSlow.g * 0.16 ) ) * ( 1.0 - 0.7 * crack ), vec3( 0.56, 0.57, 0.58 ) * ( 0.88 + 0.16 * s.a ), line * ( 1.0 - 0.6 * crack ) );
	grRough = how.y + 0.06 - s.a * 0.12; grGloss = how.z; grH = s.a; grCavity = 0.84 + 0.22 * s.a; grTilt = vec3( t.x, 0.0, t.y ) * 0.55; grWave = vec2( 0.010, 0.008 );
}
void grAsphalt() {
	bool lane = ( grFlags & 8 ) != 0 && grKind == 0, lot = grCode == 5; vec4 big = grNoise( grW, 23.0 ); vec2 sh; vec4 s = grWild( L_ASPHALT, 1.25, big.r * 0.6 + grSlow.g * 0.4, 0.0, 0, sh ); const mat2 TURN = mat2( 0.80, 0.60, - 0.60, 0.80 ); vec2 t = grBump( L_ASPHALT, TURN * ( grW + sh ), TURN * grDx, TURN * grDy, 2.3 ) * TURN;
	// wheels polish two tracks a lane, oil drips between them, sand and leaves drift to the kerb
	float n = floor( vPat.y / 64.0 + 0.5 ), v = vPat.y - 64.0 * n, wide = max( vMat.z * 0.02, 2.0 ), worn = lane ? 1.25 - vMat.y / 255.0 : 0.80, keep = lane ? ( 1.25 - worn ) * clamp( ( n * wide * 0.5 - abs( v ) ) * 2.0 + 0.8, 0.0, 1.0 ) : 0.0; vec2 p = lane ? vec2( vPat.x, v + 7.0 ) : grW;
	float lv = ( fract( v / wide + n * 0.5 ) - 0.5 ) * wide + ( grSlow.r - 0.5 ) * 0.5, track = exp( - pow2( ( abs( lv ) - 0.80 ) / 0.33 ) ) * keep, drip = exp( - pow2( lv / 0.40 ) ) * keep * ( 0.4 + 1.2 * grSlow.g ), dust = clamp( 1.45 - grEdge * 2.9 - 0.9 * grFine.r, 0.0, 1.0 );
	if ( lot && ! lane && grDist < 50.0 ) { vec2 c = floor( grW / 2.7 ); float a = emHash12( c + 7.0 ), b = emHash12( c + 31.0 ); drip = step( 0.52, fract( a * 7.3 ) ) * RAMP( 0.44, 0.06, length( grW - ( c + 0.3 + 0.4 * vec2( a, b ) ) * 2.7 ) + ( grFine.g - 0.5 ) * 0.5 ) * ( 0.7 + 0.9 * b ); } // where cars stand, they lose a drop now and then
	vec3 grain = max( mix( vec3( 1.0 ), s.rgb, 1.80 - 0.90 * RAMP( 0.010, 0.060, grFoot ) ), 0.2 ) * ( 1.0 + ( grTex( L_ASPHALT, TURN * grW, TURN * grDx, TURN * grDy, 0.34 ).g - 1.0 ) * 1.4 * RAMP( 2.5, 8.0, grDist ) ); // farther off the coarser clumps take over
	vec3 c = vec3( 0.158, 0.152, 0.143 ) * grLum * grain * ( ( 0.585 + big.r * 0.17 + grSlow.g * 0.18 + grFine.r * 0.17 + grFine.g * 0.31 ) * ( 1.0 + 0.16 * track - 0.22 * drip ) );
	c = mix( c, c * 0.60 + vec3( 0.040, 0.033, 0.024 ), dust * ( 0.45 + 0.55 * RAMP( 0.35, 0.7, grFine.g ) ) ); grRough = 1.075 - s.a * 0.32 - 0.20 * track + 0.08 * dust - 0.08 * drip; float crack = 0.0, seal = 0.0;
	if ( grDist < 90.0 && grKind == 0 ) { // cracks, bands of tar over some of them, patches with a sealed rim; car parks and drives have more of everything than the roads that are kept up
		float tile = lot && ! lane ? 17.0 : 24.0, px = sqrt( length( grDx ) * length( grDy ) ), at = 0.5 * ( big.r + grSlow.r ); vec4 k = textureGrad( uGrStones, vec3( p / tile + 0.5, 0.0 ), grDx / tile, grDy / tile ); vec2 d = abs( k.rb - 0.5 ) * tile / 75.0; bool tar = k.g > 0.7; float w = tar ? 0.022 + 0.024 * grFine.g : k.g * ( 0.004 + 0.013 * grFine.g );
		d = clamp( ( vec2( w, 0.026 ) - d ) / px + 0.55, 0.0, 1.0 ) * min( vec2( 1.0 ), 2.0 * vec2( w, 0.026 ) / px ); float some = clamp( ( at - 1.0 + worn ) * 7.0 + 0.5, 0.0, 1.0 ), on = clamp( ( grSlow.r - 0.42 ) * 9.0 + worn * 3.0 - 1.5, 0.0, 1.0 );
		c *= 1.0 - ( 1.0 - k.a ) * on * clamp( ( k.b - 0.5 ) * 0.32 / px + 0.5, 0.0, 1.0 ); seal = max( tar ? d.x * some : 0.0, d.y * on ); crack = tar ? 0.0 : d.x * some;
	}
	if ( grKind == 7 ) { if ( vMat.y > 199.0 ) seal = 0.95; else c *= 0.60 + vMat.y * 0.0021; } // mended pieces of another year with their seams (markings.py)
	c *= 1.0 - 0.80 * crack; c = mix( c, vec3( 0.026, 0.026, 0.027 ) * ( 0.7 + 0.9 * grSlow.g ) + 0.012 * s.a, seal * 0.86 ); grRough = mix( mix( grRough, 0.98, crack ), 0.42 + 0.18 * s.a, seal );
	grC = c; grH = mix( s.a - 1.2 * crack, 0.72, seal ); grCrack = crack; grCavity = mix( ( 0.80 + 0.26 * s.a ) * ( 1.0 - 0.6 * crack ), 1.0, seal ); grTrod = 0.35 + 0.40 * track + 0.6 * RAMP( 0.2, 0.9, grEdge ); grTilt = vec3( t.x, 0.0, t.y ) * ( 0.85 - 0.25 * track - 0.65 * seal ); grWave = vec2( 0.020, 0.014 );
}
const float HALF_WIDTH[ 8 ] = float[ 8 ]( 0.0, 0.025, 0.05, 0.075, 0.10, 0.15, 0.225, 0.30 );
/** Paint on the surface that is already in the gr* globals. */
void grPaint() {
	int w = grFlags >> 4; float h = HALF_WIDTH[ w & 7 ], age = vMat.y / 255.0, a = min( grSide * 0.6, w > 7 ? 0.20 : 0.03 ) + 0.0012, x = abs( vPat.y ), m = 1.0; if ( grKind == 3 ) { x = abs( x - 0.10 ); h = 0.05; } if ( h > 0.0 ) m = clamp( ( h - x ) / a * 0.66 + 0.5, 0.0, 1.0 ) * min( 1.0, 1.2 * h / a );
	float keep = RAMP( 0.16, 0.46, 0.42 * grFine.r + 0.22 * grSlow.g + 0.36 * clamp( grH, 0.0, 1.0 ) + 0.5 - age - 0.30 * grCrack ); if ( grKind > 4 ) keep = grKind == 6 ? 1.0 : 0.5 + 0.5 * keep;
	vec3 c = grKind == 1 ? vec3( 0.58, 0.565, 0.525 ) : grKind < 4 ? vec3( 0.52, 0.300, 0.048 ) : grKind == 5 ? vec3( 0.075, 0.200, 0.120 ) : mix( vec3( 0.045, 0.130, 0.290 ), vec3( 0.030, 0.070, 0.135 ), age );
	m *= keep; grC = mix( grC, c * ( ( 0.86 + 0.28 * grFine.g ) * ( 0.80 + 0.22 * grH ) ), m ); grRough = mix( grRough, 0.66, m ); grTilt *= 1.0 - 0.45 * m; grCavity = mix( grCavity, 1.0, m * 0.6 );
}
void ground( inout vec3 albedo, vec3 N ) {
	grStart(); if ( grCode > 5 ) grSport(); else grAsphalt(); if ( grKind > 0 && grKind < 7 ) grPaint(); if ( ( grFlags & 2 ) != 0 && grEdge < 0.25 && grDist < 60.0 ) grOvergrow();
	grFinish( N, 0.0 ); albedo = max( grC, 0.0 );
}`;

/** Straight ramps, as steep as smoothstep on the way: one instruction where it takes five. Direct3D's compiler needs a millisecond for two or three instructions, and there are a hundred of them here. */
const RAMP = /* glsl */ `
#define RAMP( a, b, x ) clamp( ( x ) * ( 1.3158 / ( ( b ) - ( a ) ) ) - ( ( a ) * 1.3158 / ( ( b ) - ( a ) ) + 0.1579 ), 0.0, 1.0 )
`;
const straight = (s: string): string => s.replace(/\bsmoothstep\( (-? ?\d+\.\d+), (-? ?\d+\.\d+), /g, 'RAMP( $1, $2, ');
/** Declarations and the function `ground` of one program. */
export const groundPars = (set: GroundSet): string => RAMP + straight(PARS + (set === 3 ? FAR : NEAR + [SOFT, PAVING, STREET][set]));
