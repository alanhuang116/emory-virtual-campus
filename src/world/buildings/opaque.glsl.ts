import { FACADE_END, FACADE_PARS, FACADE_VARYINGS } from './facade.glsl.ts';
import { ROOM_PARS } from './glass.glsl.ts';
import { COUNT, GRIDS, KIND, LAYER } from './table.ts';

/**
 * Fragment code of the opaque building material, in three programs, because compiling takes far longer than in proportion to the length:
 *   near     walls and everything with plain joints, marble cut slab by slab
 *   special  roof tiles, tooled and stained concrete, flagstones, pavers, cloth …: whatever has a pattern of its own (KIND ≥ BARREL)
 *   far      middle and far level of detail: marble from the baked walls, special patterns by their average (materialUniform), and walls with drawn windows
 * What keeps them quick to compile: every block (joints, picture, relief, noise) occurs once and is fed by the branches before it; noise and slabs are looked up, not computed.
 * Costs 2–5 texture fetches, not counting single texels of the slab list.
 */
export type Look = 'near' | 'special' | 'far';
/** vBWall: horizontal direction in which the wall behind a jamb, sill or moulding looks; 0 on walls themselves. */
export const opaqueVaryings = (look: Look): string => 'varying highp vec4 vBUv; varying vec4 vBEm; varying vec3 vBT; varying vec2 vBWall;\n' + (look === 'far' ? FACADE_VARYINGS : '');

const HEAD = /* glsl */ `uniform highp sampler2DArray uBAlbedo; uniform highp sampler2DArray uBNormal; uniform sampler2D uBMacro;
uniform vec4 uBMat[ ${COUNT * 4} ]; uniform vec4 uBGrid[ ${Object.keys(GRIDS).length * 3} ];
float bAO = 1.0, bGlow = 0.0, bSun = 1.0, bPx = 1.0; // openness, light of a glowing lamp by day, share of sunlight that reaches the point past its own relief, size of the pixel (m)
`;
/** The slab of a marble wall at uv, from the patterns of layout.py: place on it and its size in metres, and where its look is noted (four texels). c = size of a cell. */
const SLABS = /* glsl */ `uniform highp usampler2D uBLayout;
ivec2 bPiece( highp vec2 uv, float c, int p, out vec2 loc, out vec2 size ) {
	highp vec2 q = uv / c, i = floor( q ); ivec2 g = ivec2( i ); uvec4 t = texelFetch( uBLayout, ivec2( g.x & 511, ( g.y & 255 ) + p * 256 ), 0 );
	loc = ( vec2( t.x & 31u, t.z & 15u ) + vec2( q - i ) ) * c; size = ( vec2( t.y & 31u, t.z >> 4 ) + 1.0 ) * c;
	int s = int( t.x >> 5 | ( t.y >> 5 ) << 3 | t.w << 6 ); return ivec2( ( s & 127 ) * 4, 1536 + ( s >> 7 ) );
}
vec4 bLook( ivec2 a, int k ) { return vec4( texelFetch( uBLayout, a + ivec2( k, 0 ), 0 ) ); }
`;
/** Where the line of sight meets the barrel tiles of roof_tile() in layers.py: scalloped edges, and crowns that hide the valleys behind them. */
const BARREL = /* glsl */ `highp vec2 bBarrel( highp vec2 uv, vec3 n, vec3 T, vec3 Bt, vec2 cell, float fw ) {
	float keep = clamp( 1.6 - 3.2 * fw / cell.x, 0.0, 1.0 ); vec3 V = normalize( vViewPosition ); vec2 s = vec2( dot( V, T ), dot( V, Bt ) ) * keep / max( dot( V, n ), 0.22 ); float z = 0.069, over = 0.0, d = 0.0;
	if ( keep > 0.0 ) for ( int i = 0; i < 8; i ++ ) {
		vec2 f = fract( ( uv + s * ( z - 0.03 ) ) / cell ); float q = ( f.x - 0.5 ) * 2.58; d = z - 0.052 * sqrt( max( 0.0, 1.0 - q * q ) ) - 0.017 * ( 1.0 - f.y );
		if ( d < 0.0 ) break; over = d; z -= 0.0095;
	}
	return uv + s * ( z + ( d < 0.0 ? 0.0095 * d / ( d - over ) : 0.0 ) - 0.03 );
}
`;

/** Plain joints: cells of the grid, their tone and tilt; then the lie of the picture, on veined slabs each at its own angle so that the veins rise to the left or to the right, some nearly plain. */
const CELLS = /* glsl */ `
		highp vec2 q = uv / g0.xy; float v = 1.0;
		if ( kind == ${KIND.TRIPLE} ) { highp float y = uv.y - 0.645, r = floor( y / 1.645 ); y -= r * 1.645; float s = min( floor( y / 0.725 ), 2.0 ); q.y = r * 3.0 + s + ( y - s * 0.725 ) / ( s > 1.5 ? 0.195 : 0.725 ); if ( s > 1.5 ) g0.y = 0.195; }   // two high courses and a thin one, which begins at v = 0.45
		float row = floor( q.y ), odd = fract( ( row + seed * 57.0 ) * 0.1031 ); odd *= odd + 33.33; odd = fract( odd * ( odd + odd ) );
		if ( kind == ${KIND.TRIPLE} ) { g0.x *= 0.735 + 0.53 * fract( odd * 17.3 ); q.x = uv.x / g0.x; }
		q.x += g0.z > 0.99 ? odd : g0.z * mod( row + ceil( - g0.z ), 2.0 );   // a negative shift: the first row is the shifted one
		 vec2 ci = floor( q ), f = vec2( q - ci ); e = min( f, 1.0 - f ) * g0.xy;
		h = emHash12( ci + seed * 91.7 ); vec4 r = fract( h * vec4( 41.3, 71.9, 57.3, 7.31 ) ); v = clamp( 1.4 - 2.0 * max( w.x / g0.x, w.y / g0.y ), 0.0, 1.0 );
		tone = 1.0 + ( h - 0.5 + ( r.x - 0.5 ) * vec3( 0.3, 0.0, - 0.35 ) ) * ( g1.y * v ); rough += ( r.y - 0.5 ) * min( g1.y * 1.6, 0.3 ) * v; vec2 tl = ( vec2( h, r.z ) - 0.5 ) * ( 2.0 * g1.z * v );
		if ( kind == ${KIND.LAP} ) { e = vec2( e.x * 2.0, ( 1.0 - f.y ) * g0.y ); tl = vec2( 0.0, g1.z ); thin.x *= 0.35; }
		else if ( kind == ${KIND.RIB} ) { float a = ( f.x - 0.5 ) * g0.x, s = smoothstep( W, 0.0, abs( a ) - w.x ) * min( 1.0, W / w.x ); tl = vec2( sign( a ) * s * g1.z, 0.0 ); tone *= 1.0 - g1.x * s; thin = vec2( 0.0 ); }
		else if ( kind == ${KIND.SLAT} ) { joint = smoothstep( 0.55, 1.0, f.y ) * v + 0.28 * ( 1.0 - v ); tl = vec2( 0.0, g1.z * v ); thin = vec2( 0.0 ); }
		tilt += tl; vec2 off = W > 0.0 && g0.x > 0.35 ? fract( h * vec2( 13.1, 91.3 ) ) : vec2( 0.0 );   // panels are not cut from one another's neighbour
		mat2 M = B.x < 0.0 ? mat2( 0.0, B.x, - B.x, 0.0 ) : mat2( B.x, 0.0, 0.0, - B.x );
		if ( A.w == ${LAYER.flow}.0 ) {
			bool fine = g2.w < 0.0, few = r.w < g2.z; float a = ( h > ( fine ? 0.8 : 0.5 ) ? 1.0 : - 1.0 ) * ( 0.32 + 0.45 * fract( h * 37.7 ) ) * abs( g2.w ), cs = cos( a ), sn = sin( a ); M = mat2( cs * g2.x, - sn * g2.y, sn * g2.x, cs * g2.y ) * M;
			if ( fine ) { calm = few ? 0.5 : 0.0; tone *= 1.0 + vec3( 0.06, - 0.05, - 0.10 ) * ( few ? 1.0 : 0.4 * smoothstep( 0.5, 0.7, m.r ) ); } else if ( few ) layer = ${LAYER.white}.0;
		}
		st = M * uv + off; sx = M * dx; sy = M * dy;`;

/** Patterns of their own. Each branch sets the distance e to its joints, their width W, strength and colour; what they share follows below. */
const SPECIAL = /* glsl */ `
		if ( kind == ${KIND.BARREL} ) uv = bBarrel( uv, n, T, Bt, g0.xy, w.x ); else if ( kind == ${KIND.SCORE} || kind == ${KIND.DRIP} ) uv.x += ( m.r - 0.5 ) * 0.10;
		highp vec2 q = uv / g0.xy; q.x += g0.z * mod( floor( q.y ), 2.0 ); vec2 ci = floor( q ), f = vec2( q - ci ); e = min( f, 1.0 - f ) * g0.xy; float v = clamp( 1.4 - 2.0 * max( w.x / g0.x, w.y / g0.y ), 0.0, 1.0 );
		float r2 = 0.0; h = emHash12( ci + seed * 91.7 ); if ( kind == ${KIND.FLAGS} ) { vec2 loc, size; ivec2 a = bPiece( uv, g0.x, 1, loc, size ); h = bLook( a, 1 ).w / 255.0; r2 = bLook( a, 3 ).w; e = min( loc, size - loc ); v = clamp( 1.5 - 5.0 * px, 0.0, 1.0 ); }
		vec4 r = fract( h * vec4( 41.3, 71.9, 57.3, 913.7 ) ); bool turn = B.x < 0.0; highp vec2 p1 = uv * 0.23, p2 = p1;
		if ( kind == ${KIND.SCORE} ) { p1 = ( turn ? uv.yx * 2.2 : uv ) * vec2( 0.45, 0.18 ); p2 = vec2( ci.x * 0.137, uv.y * 0.2 ); }
		else if ( kind == ${KIND.TIES} ) p1 = vec2( floor( q.x + 0.5 ) * 0.73, uv.y * 0.09 );
		else if ( kind == ${KIND.PATINA} ) p1 = vec2( uv.x * 0.27 + seed * 9.1, uv.y * 0.11 );
		else if ( kind == ${KIND.DRIP} ) { p1 = vec2( uv.x * 0.6 + seed * 9.1, uv.y * 0.6 ); p2 = vec2( uv.x * 0.43 + seed * 5.7, 0.17 ); }
		float lod = log2( max( px * 230.0, 1.0 ) ); vec4 z1 = textureLod( uBMacro, p1, lod ), z2 = textureLod( uBMacro, p2, lod );
		tone = 1.0 + ( h - 0.5 + ( r.x - 0.5 ) * vec3( 0.3, 0.0, - 0.35 ) ) * ( g1.y * v ); rough += ( r.y - 0.5 ) * min( g1.y * 1.6, 0.3 ) * v; vec2 tl = ( vec2( h, r.z ) - 0.5 ) * ( 2.0 * g1.z * v );
		if ( kind == ${KIND.TIES} ) {   // cast concrete: holes left by the ties of the formwork, four in a panel or all over the wall; stains along some of the upright joints
			vec2 a = g0.x > 1.25 ? abs( f - 0.5 ) * g0.xy - vec2( 0.35, 0.415 ) : ( fract( vec2( uv / vec2( 0.61, 0.40667 ) ) ) - 0.5 ) * vec2( 0.61, 0.40667 ); thin = sqrt( thin );
			joint = max( smoothstep( 0.0145 + 0.6 * px, 0.0125 - 0.6 * px, length( a ) ) * min( 1.0, 6e-4 / ( px * px ) ), 0.32 * smoothstep( 0.07, 0.0, e.x ) * smoothstep( 0.44, 0.66, z1.b ) );
		} else if ( kind == ${KIND.COBBLE} ) { e = vec2( 0.03 - length( max( 0.03 - e, 0.0 ) ) ) + ( z1.a - 0.5 ) * 0.004; thin *= v; rest = 0.115 * ( 1.0 - v ); }   // setts with their corners knocked off
		else if ( kind == ${KIND.SCORE} ) {   // concrete tooled by hand: every groove has its own place, width and depth, and fades here and there; from farther away the long strokes of the rain remain
			float d = ( f.x - 0.3 - 0.4 * h ) * g0.x, s = ( z1.g - 0.5 ) * 0.62 - 0.3 * smoothstep( 0.68, 0.9, z1.g ); W *= 0.55 + 0.9 * r.z; thin = vec2( min( 1.0, W / w.x ) * ( 0.4 + 0.6 * r.w ) * smoothstep( 0.28, 0.48, z2.b ) * v, 0.0 );
			e.x = abs( d ); rest = 0.13 * ( 1.0 - v ); side.x = - sign( d ) * g1.z * v; tone = vec3( 1.0 + s * ( turn ? 0.6 : 1.0 ) ); tl = ( r.zw - 0.5 ) * ( 6.67 * g0.w * v );
		} else if ( kind == ${KIND.FOLD} ) { float a = uv.x * 21.0 + 1.6 * sin( uv.x * 5.7 + seed * 40.0 ) + 0.5 * sin( uv.y * 1.3 ); tl = vec2( g1.z * cos( a ) * v, 0.0 ); tone *= 1.0 + 0.10 * sin( a ) * v; }   // hanging cloth
		else if ( kind == ${KIND.FLAGS} )   // flagstones of all sizes: the pieces of the broken marble wall, laid on the ground
			tone = mix( vec3( 1.0 ), mix( vec3( 1.0 ), r2 > 6.5 && h > 0.45 ? vec3( 1.03, 0.86, 0.69 ) : r2 > 5.5 && h > 0.3 ? vec3( 0.68, 0.70, 0.72 ) : r2 > 2.5 ? vec3( 1.0, 0.99, 0.95 ) : vec3( 0.99, 1.02, 1.12 ), min( g1.y * g1.y * 6.25, 1.0 ) ) * ( 1.0 + ( h - 0.5 ) * g1.y ), v );
		else if ( kind == ${KIND.HERRING} ) {   // the ground's pavers in herringbone, after grBrick() in src/world/terrain/shader.ts
			highp vec2 p = vec2( uv.x + uv.y, uv.y - uv.x ) * 6.9597, c0 = floor( p ); vec2 a = vec2( p - c0 ); float k = mod( c0.x - c0.y, 4.0 ), u = k < 2.5 ? 1.0 : 0.0, fade = smoothstep( 0.035, 0.14, px );
			h = emHash12( k > 1.5 ? vec2( c0.x, c0.y - u ) + 57.0 : vec2( c0.x - k, c0.y ) ); r = fract( h * vec4( 57.3, 91.3, 57.3, 91.3 ) ); vec2 z = abs( ( k > 1.5 ? vec2( a.y + u, a.x ) : vec2( a.x + k, a.y ) ) - vec2( 1.0, 0.5 ) ) * 0.1016 - vec2( 0.0972, 0.0464 ) + 0.0012 * r.x;
			tone = mix( ( h < 0.42 ? vec3( 0.262, 0.106, 0.074 ) : h < 0.68 ? vec3( 0.305, 0.130, 0.090 ) : h < 0.90 ? vec3( 0.205, 0.080, 0.059 ) : vec3( 0.128, 0.073, 0.060 ) ) * ( 0.88 + 0.24 * r.x ), vec3( 0.246, 0.102, 0.073 ), fade ); W = 0.0;
			e = vec2( 0.003 - length( max( z, 0.0 ) ) - min( max( z.x, z.y ), 0.0 ) ); thin = vec2( 1.0 - fade ); rest = 0.055 * fade; J = vec4( mix( vec3( 0.270, 0.212, 0.150 ), vec3( 0.066, 0.048, 0.034 ), smoothstep( 0.35, 0.65, m.r ) ), 0.92 );
			tl = ( r.xy - 0.5 ) * ( 0.045 * ( 1.0 - fade ) ); rough += ( r.x - 0.5 ) * 0.3 * ( 1.0 - fade );
		} else if ( kind == ${KIND.PATINA} ) tone = mix( vec3( 0.92 ), vec3( 2.7, 3.2, 2.95 ), 0.8 * smoothstep( 0.56, 0.78, z1.g * 0.7 + z1.b * 0.3 ) );   // old copper: green runs down from the top
		else if ( kind == ${KIND.DRIP} ) {   // the upper edge lets go of black streaks after every rain; each ends where it dried
			float y = abs( uv.y ), b = smoothstep( 0.2, 0.8, z2.b ), len = 0.04 + 0.46 * b * b * ( 0.4 + b ); joint = mix( 0.4, smoothstep( 0.45, 0.62, z1.g ), clamp( 1.5 - 40.0 * w.x, 0.0, 1.0 ) ) * smoothstep( len, len * 0.3, y ) + 0.4 * smoothstep( 0.05, 0.0, y );
		} else if ( kind == ${KIND.STALLS} ) {   // top deck of a garage: stalls on both sides of a line, a driving lane, oil where the engines stand
			float in1 = clamp( ( 5.2 - e.y ) / w.y + 0.5, 0.0, 1.0 ), x = abs( mod( uv.x + 8.4, 16.8 ) - 8.4 ); thin.x *= in1; J = vec4( vec3( 0.6, 0.6, 0.585 ), 0.55 + 0.5 * z1.b );
			tone *= ( 1.0 - 0.10 * ( 1.0 - in1 ) ) * ( 1.0 - 0.42 * smoothstep( 0.60, 0.78, z1.b ) * smoothstep( 0.32, 0.12, abs( f.x - 0.5 ) ) * smoothstep( 4.6, 3.4, e.y ) * smoothstep( 0.4, 1.2, e.y ) ) * ( 1.0 - 0.6 * clamp( ( 0.012 - x ) / w.x + 0.5, 0.0, 1.0 ) * min( 1.0, 0.024 / w.x ) );
		} else if ( kind == ${KIND.PANELS} ) {   // solar panels in aluminium frames
			float d = min( e.x, e.y ), k = clamp( 1.5 - 14.0 * px, 0.0, 1.0 ), a = mix( 0.1, clamp( ( 0.045 - d ) / px + 0.5, 0.0, 1.0 ), k ); vec2 z = ( 0.5 - abs( fract( ( f * g0.xy - 0.047 ) / vec2( 0.1672, 0.1593 ) ) - 0.5 ) ) * 0.1672;
			tone = mix( vec3( 0.013, 0.018, 0.038 ) * ( 1.0 + 0.5 * h * v ) + 0.04 * clamp( ( 0.002 - min( z.x, z.y ) ) / px + 0.5, 0.0, 1.0 ) * min( 1.0, 0.004 / px ), vec3( 0.50, 0.51, 0.52 ), a ); rough += 0.25 * a;
		} else {   // barrel tiles shade their valleys, and each course the top of the one below: horizon of the profile in layers.py, from the side the sun comes from
			float k = max( s3.z, 0.02 ) / max( abs( s3.x ), 0.02 ), x = f.x - floor( f.x + 0.5 ), near = smoothstep( k * 1.3, k * 0.75, 0.98 * exp( 8.4 * ( s3.x > 0.0 ? x : - x ) ) ) * step( abs( x ), 0.3 ), mean = clamp( 0.2 - log( k / 0.98 ) / 8.4, 0.0, 0.6 );
			bSun = 1.0 - mix( mean, near, clamp( 1.5 - 2.5 * w.x / g0.x, 0.0, 1.0 ) ); bSun *= 1.0 - clamp( ( 0.02 * s3.y / max( s3.z, 0.02 ) - ( 1.0 - f.y ) * g0.y ) / ( w.y + 0.006 ) + 0.5, 0.0, 1.0 ) * step( 0.0, s3.y ) * min( 1.0, 0.03 / w.y );
			// here and there a darker tile, lichen where the sun does not dry the roof
			float damp = smoothstep( 0.25, - 0.45, ( n * mat3( viewMatrix ) ).z ); lichen = smoothstep( 0.42, 0.72, z1.b * 0.6 + m.b * 0.4 + 0.10 * damp ) * ( 0.10 + 0.32 * damp ); tone *= 1.0 - 0.30 * step( 0.93, h ) * v;
		}
		tilt += tl; mat2 M = turn ? mat2( 0.0, B.x, - B.x, 0.0 ) : mat2( B.x, 0.0, 0.0, - B.x ); st = M * uv + ( g0.w > 0.0 && g0.x > 0.35 ? fract( h * vec2( 13.1, 91.3 ) ) : vec2( 0.0 ) ); sx = M * dx; sy = M * dy;`;

/** Everything the lighting needs, from the vertex attributes. n is the view-space normal, up the world's up axis in view space. */
const surface = (look: Look): string => /* glsl */ `
void bSurface( inout vec3 col, inout float rough, inout float metal, inout vec3 n, vec3 up, vec3 T ) {
	int id = int( vBEm.x + 0.5 ) * 4; vec4 A = uBMat[ id ], B = uBMat[ id + 1 ], C = uBMat[ id + 2 ], D = uBMat[ id + 3 ]; int g = int( D.y + 0.5 ) * 3; vec4 g0 = uBGrid[ g ], g1 = uBGrid[ g + 1 ], g2 = uBGrid[ g + 2 ];
	highp vec2 uv = vBUv.xy; vec2 dx = dFdx( uv ), dy = dFdy( uv ), w = max( abs( dx ) + abs( dy ), 1e-5 ), tilt = vec2( 0.0 ); vec3 Bt = cross( n, T ); float px = max( w.x, w.y ), seed = floor( vBEm.z * 255.0 + 0.5 ) / 255.0, wall = 1.0 - abs( dot( n, up ) );
	vec3 l = ( viewMatrix * vec4( uEmSunDir, 0.0 ) ).xyz, s3 = vec3( dot( l, T ), dot( l, Bt ), dot( l, n ) );
	vec4 m = texture( uBMacro, uv * vec2( 0.078125, - 0.078125 ) * ( wall < 0.4 ? 0.23 : 1.0 ) + seed * vec2( 7.37, 3.71 ) ), fd = vec4( 0.0 );   // every 12.8 m, on roofs every 56 m
	bPx = px; bAO = vBEm.w; bShade = vBUv.w; rough = C.x; metal = max( C.z, 0.0 ); bGlow = max( - C.z, 0.0 );
	float fine = clamp( 1.5 - 75.0 * px, 0.0, 1.0 ), soft = smoothstep( 0.25, 0.85, C.x );   // close by, up to about twelve metres
	if ( fine > 0.0 ) { vec2 k = vec2( 0.87, - 0.87 ); fd = ( textureGrad( uBMacro, uv * k + seed * 3.1, dx * k, dy * k ) - 0.5 ) * fine; }
	int kind = int( g1.w ); float W = g0.w, ratio = fract( g1.w ) * 2.0, joint = 0.0, h = 0.5, layer = A.w${look === 'near' ? '' : ', lichen = 0.0'}${look === 'special' ? ', rest = 0.0' : ', calm = 0.0'}${look === 'near' ? ', far = 0.0, ex = 1.0' : ''}; bool stone = A.w < 0.0;
	vec4 J = vec4( g1.x < 0.0 ? vec3( 0.468, 0.437, 0.385 ) : vec3( 0.0 ), min( abs( g1.x ), 1.0 ) ); vec2 e = vec2( 1e3 ), thin = min( vec2( 1.0 ), W / w ), st = vec2( 0.0 ), sx = st, sy = st; vec3 tone = vec3( 1.0 ), c = vec3( 0.0 )${look === 'near' ? ', F = tone' : ''}; ${look === 'special' ? 'vec2 side = vec2( 0.0 );' : ''}
	${look === 'near' ? /* glsl */ `if ( stone ) {   // marble wall: near, every slab is cut out of a real-size sheet; far, the same wall comes from a baked map
		uv.x += floor( seed * 32.0 ) * 0.8; far = smoothstep( 0.15, 0.34, sqrt( abs( dx.x * dy.y - dx.y * dy.x ) ) / g0.x );
		if ( far < 1.0 ) {
			vec2 loc, size; ivec2 a = bPiece( uv, g0.x, int( - A.w - 0.5 ), loc, size ); vec4 K0 = bLook( a, 0 ) / 160.0, K1 = bLook( a, 1 ), K2 = ( bLook( a, 2 ) - 128.0 ) / 160.0, K3 = bLook( a, 3 ) / 255.0 - 0.5; float near = 1.0 - far; mat2 M = mat2( K2.xy, K2.zw );
			st = M * loc + K1.xy / 256.0; sx = M * dx; sy = M * dy; layer = K1.z; F = K0.rgb; ex = K0.w; tilt = K3.xy * 0.014 * near; rough += K3.z * 0.22 * near; thin *= near;
			e = min( loc, size - loc ); e -= clamp( 1.6 - 400.0 * px, 0.0, 1.0 ) * max( 0.0, fd.b + 0.5 * fd.a - 0.05 ) * 0.014;   // edges chipped here and there
			tilt += ( step( size * 0.5, loc ) * 2.0 - 1.0 ) * clamp( 1.0 - ( e - W * 0.5 ) / 0.005, 0.0, 1.0 ) * min( vec2( 1.0 ), 0.004 / w ) * near * 0.45;   // rounded arrises catch the light
		}
	} else {${CELLS}
	}
	if ( far < 1.0 ) { c = pow( textureGrad( uBAlbedo, vec3( st, layer ), sx, sy ).rgb, vec3( ex ) ) * F; c = mix( c, vec3( 0.478 ), calm ); }
	if ( far > 0.0 ) { vec2 k = vec2( 1.0, - 1.0 ) / ( vec2( 512.0, 256.0 ) * g0.x ); c = mix( c, textureGrad( uBWalls, vec3( uv * k, - A.w - 1.0 ), dx * k, dy * k ).rgb, far ); }`
    : look === 'far' ? /* glsl */ `if ( stone ) { vec2 k = vec2( 1.0, - 1.0 ) / ( vec2( 512.0, 256.0 ) * g0.x ); uv.x += floor( seed * 32.0 ) * 0.8; c = textureGrad( uBWalls, vec3( uv * k, - A.w - 1.0 ), dx * k, dy * k ).rgb; thin = vec2( 0.0 ); }
	else {${CELLS}
		c = mix( textureGrad( uBAlbedo, vec3( st, layer ), sx, sy ).rgb, vec3( 0.478 ), calm );
		if ( kind == ${KIND.BARREL} ) {   // average of what the tiles do to the sunlight, and of the lichen
			float damp = smoothstep( 0.25, - 0.45, ( n * mat3( viewMatrix ) ).z ); bSun = 1.0 - clamp( 0.2 - log( max( s3.z, 0.02 ) / max( abs( s3.x ), 0.02 ) / 0.98 ) / 8.4, 0.0, 0.6 ); lichen = smoothstep( 0.40, 0.72, m.b * 0.4 + 0.3 + 0.10 * damp ) * ( 0.10 + 0.32 * damp );
		}
	}`
      : /* glsl */ `{${SPECIAL}
	}
	c = textureGrad( uBAlbedo, vec3( st, layer ), sx, sy ).rgb;`}
	float lum = dot( c, vec3( 0.3, 0.55, 0.15 ) ); c = ( mix( vec3( lum ), c, B.w ) * B.y + B.z ) * A.rgb; rough += C.y * ( ( stone ? 0.62 : 0.5 ) - lum );
	if ( C.w > 0.0 ) { vec4 t = textureGrad( uBNormal, vec3( st, D.x ), sx, sy ) * 2.0 - 1.0; tilt += ( B.x < 0.0 ? t.ar : t.ra ) * C.w; }
	// joints lie a few millimetres back, so the sun reaches only the part of their floor that the edges leave free
	vec2 cov = clamp( ( W * 0.5 - e ) / w + 0.5, 0.0, 1.0 ) * thin, shade = min( abs( s3.xy ) / max( s3.z, 0.06 ) * ratio, 1.0 ) * cov; bSun *= 1.0 - max( shade.x, shade.y ); float j = max( cov.x, cov.y ); bAO *= 1.0 - min( ratio, 0.4 ) * j; rough += 0.3 * j;
	${look === 'near' ? '' : 'c = mix( c, vec3( 0.27, 0.255, 0.20 ), lichen ); '}${look === 'special' ? 'tilt += side * cov; joint = max( joint, j + rest );' : 'joint = max( joint, j );'} c = mix( c * tone, J.rgb, joint * J.a );
	c *= 1.0 + vBEm.y * vec3( 0.22, 0.20, 0.16 ); rough += ( m.b - 0.5 ) * ( C.z > 0.0 ? 0.1 : 0.4 );
	// grain, small stains, patches that are smoother or rougher than the rest
	c *= 1.0 + ( fd.b * 0.24 + fd.r * 0.10 + fd.a * 0.18 ) * mix( 0.2, 1.0, soft ); rough += ( fd.b * 0.45 + fd.a * 0.30 ) * mix( 0.55, 1.0, soft ); tilt += vec2( fd.a + fd.b, fd.a - fd.b ) * mix( 0.018, 0.11, soft );
	// age: soft clouds, rain runs on walls, dirt in corners
	c *= 1.0 + ( m.r - 0.5 ) * 2.0 * D.w + ( m.b - 0.5 ) * vec3( 0.8, 0.1, - 0.7 ) * min( D.w, 0.14 ); float run = smoothstep( 0.50, 0.95, m.g ) * wall * ( 1.9 - 1.2 * bAO ) * mix( clamp( 2.5 - 2.5 * bAO, 0.0, 1.0 ), 1.0, D.z * D.z );   // on clean walls only below ledges
	c *= 1.0 - vec3( 0.20, 0.215, 0.24 ) * run * D.z; c *= 1.0 - vec3( 0.34, 0.38, 0.44 ) * ( D.z * ( 1.0 - smoothstep( 0.15, 0.8, bAO + ( m.b - 0.5 ) * 0.5 ) ) );
	float s = wall * min( D.z * 2.0, 1.0 ) * smoothstep( 0.12 + 0.75 * m.b, 0.0, vBUv.z ) * ( 0.4 + 1.2 * m.r ); c *= 1.0 - vec3( 0.155, 0.17, 0.195 ) * min( s, 1.0 );   // rain splashes grit up the foot of a wall
	rough = clamp( rough + 0.25 * ( run + s ) * D.z, 0.06, 1.0 );
	${look === 'far' ? 'if ( vBFac.x > 0.0 ) bFacade( c, rough, metal, tilt, n, T, Bt, s3, w, m.g, A.w >= 0.0 && D.y < 0.5 );\n\t' : ''}col = c; n = normalize( n + T * tilt.x + Bt * tilt.y );
}
`;
export const opaquePars = (look: Look): string => opaqueVaryings(look) + HEAD + (look === 'far' ? '' : SLABS) + (look === 'special' ? BARREL : 'uniform highp sampler2DArray uBWalls;\n') + (look === 'far' ? ROOM_PARS + FACADE_PARS : '') + surface(look);

export const OPAQUE_MAIN = /* glsl */ `
	#ifdef B_PLAIN
		vec3 bT = normalize( dFdx( - vViewPosition ) * dFdy( vBUv.y ) - dFdy( - vViewPosition ) * dFdx( vBUv.y ) );
		bT *= sign( dFdx( vBUv.x ) * dFdy( vBUv.y ) - dFdy( vBUv.x ) * dFdx( vBUv.y ) );
	#else
		vec3 bT = normalize( vBT );
	#endif
	bSurface( diffuseColor.rgb, roughnessFactor, metalnessFactor, normal, viewMatrix[ 1 ].xyz, bT );
	if ( bGlow > 0.0 ) { totalEmissiveRadiance += diffuseColor.rgb * mix( bGlow, 3.2, uEmNight ); diffuseColor.rgb = mix( vec3( 0.7 ), 0.5 * diffuseColor.rgb, min( bGlow, 1.0 ) ); }
`;
/** Clay, brick, stucco and concrete are porous: what a smooth surface would mirror disappears in their pits. Without this every matte wall and roof carries a pale veil of sky. */
export const OPAQUE_MATTE = 'float bMatte = mix( 1.0 - 0.65 * smoothstep( 0.55, 0.88, material.roughness ), 1.0, metalnessFactor ); material.specularColor *= bMatte; material.specularColorBlended *= bMatte; material.specularF90 *= bMatte;';
/** The light volume is asked 0.6 m in front of the surface; for the side of a window that would be inside the wall, so small faces ask in front of the wall they belong to. */
export const OPAQUE_VIS = 'emVisCoeffs( emWorldPos + ( dot( vBWall, vBWall ) > 0.1 ? vec3( vBWall.x, 0.0, vBWall.y ) * 0.6 + emGeoN * 0.2 : emGeoN * 0.6 ) )';
/** What a jamb cannot see past is no black hole but the lit wall beside it, of the same stone: one bounce from there fills what the openness takes away. A roof overhead takes the sky, not the light from the ground: under cover walls are warm. */
export const opaqueEnd = (look: Look): string => /* glsl */ `
	vec3 bW3 = dot( vBWall, vBWall ) > 0.1 ? normalize( vec3( vBWall.x, 0.0, vBWall.y ) ) : emGeoN;
	vec3 bLow = bGround, bNear = bAmbient( emWorldPos, bW3, emVisC ) + uEmSunColor * max( dot( bW3, uEmSunDir ), 0.0 ) * emShade * 0.3 * smoothstep( 0.25, 0.9, emVis( emVisC, uEmSunDir ) );
	reflectedLight.indirectDiffuse = reflectedLight.indirectDiffuse * bAO + ( bNear * diffuseColor.rgb + bLow * ( 1.0 - 0.5 * bAO ) * ( 1.0 - abs( emGeoN.y ) ) ) * diffuseColor.rgb * RECIPROCAL_PI * ( 1.0 - bAO );
	reflectedLight.indirectSpecular *= mix( 1.0, bAO, 0.85 );
	${look === 'far' ? FACADE_END : ''}`;
/** Replaces the line of the lighting core that starts the sunlight of a pixel. */
export const OPAQUE_SUN = 'float bNL = dot( emGeoN, uEmSunDir ), emSun = emCloudShadow( emWorldPos ) * bSun * bShade * smoothstep( 0.0, 0.09, bNL );';
