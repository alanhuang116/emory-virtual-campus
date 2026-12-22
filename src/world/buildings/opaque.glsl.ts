import { FACADE_END, FACADE_PARS, FACADE_VARYINGS } from './facade.glsl.ts';
import { ROOM_PARS } from './glass.glsl.ts';
import { COUNT, GRIDS, GRID_ID, LAYER } from './table.ts';

/** Fragment code of the opaque building material. Costs 1–4 texture fetches: macro + (slab layout + marble sheet | distant wall) or (layer + relief). */
/** vBWall: horizontal direction in which the wall behind a jamb, sill or moulding looks; 0 on walls themselves. */
export const OPAQUE_VARYINGS = 'varying highp vec4 vBUv; varying vec4 vBEm; varying vec3 vBT; varying vec2 vBWall;\n' + FACADE_VARYINGS;
export const OPAQUE_PARS = /* glsl */ `
${OPAQUE_VARYINGS}uniform highp sampler2DArray uBAlbedo; uniform highp sampler2DArray uBNormal; uniform highp sampler2DArray uBWalls; uniform sampler2D uBMacro; uniform highp usampler2D uBLayout;
uniform vec4 uBMat[ ${COUNT * 4} ]; uniform vec4 uBGrid[ ${Object.keys(GRIDS).length * 2} ];
float bAO = 1.0, bGlow = 0.0, bSun = 1.0; // openness, glowing lamp, share of sunlight that reaches the point past its own relief
${ROOM_PARS}${FACADE_PARS}
/** Joints lie a few millimetres back, so the sun reaches only the part of their floor that the edges leave free. cov: shares of the pixel taken by upright and by level joints of width W and depth deep. */
void bGroove( vec2 cov, float W, float deep, vec2 sun ) { vec2 dark = min( abs( sun ) * deep / W, 1.0 ); bSun *= 1.0 - max( cov.x * dark.x, cov.y * dark.y ); bAO *= 1.0 - 0.4 * max( cov.x, cov.y ); }
/** Sheet and colour of one slab; mirror kind() and slab() in tools/buildings/textures/layout.py. */
int bKind( int cls, int r2, int p ) { return p == 4 ? ( cls == 2 ? ${LAYER.peach} : cls == 1 && r2 < 3 ? ${LAYER.dark} : cls ) : p == 2 ? ${LAYER.flow} : p == 3 || cls == 3 ? ( r2 < ( p == 3 ? 2 : 3 ) ? ${LAYER.peach} : ${LAYER.pink} ) : cls == 0 && r2 > 5 ? ${LAYER.gold} : cls; }
vec3 bSlab( vec3 c, float r1, float r2, int k, int p ) {
	const float amp[ 7 ] = float[ 7 ]( 0.55, 0.80, 0.45, 0.60, 0.80, 0.40, 0.50 ); float b = r2 / 7.0;
	return pow( c, vec3( exp2( ( r1 / 255.0 - 0.5 ) * amp[ k ] * ( p == 0 ? 0.8 : p == 4 ? 0.6 : 1.0 ) ) ) ) * ( p != 4 ? vec3( 1.0 ) : k == 1 || k == 2 ? vec3( 0.86 ) : k == 3 ? vec3( 1.12, 1.06, 1.16 ) : vec3( 1.0, 1.0, 1.04 ) ) * ( k == 3 || k == 6 ? mix( vec3( 1.01, 0.99, 0.97 ), vec3( 1.0, 0.955, 0.88 ), b ) : mix( vec3( 0.985, 1.0, 1.02 ), vec3( 1.005, 0.997, 0.97 ), b ) );
}
/** The block at uv, from the wall patterns of layout.py: its texel, the place on it and its size in metres. c = size of a cell. */
uvec4 bPiece( highp vec2 uv, float c, int p, out vec2 loc, out vec2 size ) {
	highp vec2 q = uv / c, qi = floor( q ); ivec2 ci = ivec2( qi ); uvec4 t = texelFetch( uBLayout, ivec2( ci.x & 511, ( ci.y & 255 ) + p * 256 ), 0 );
	loc = ( vec2( t.x & 31u, t.z & 15u ) + vec2( q - qi ) ) * c; size = vec2( float( t.y & 31u ) + 1.0, float( t.z >> 4 ) + 1.0 ) * c; return t;
}
/** Marble wall: near, every slab is cut out of a real-size sheet; far, the same wall comes from a baked map. */
vec3 bMarble( highp vec2 uv, vec2 dx, vec2 dy, int p, float seed, vec2 sun, inout float rough, inout vec2 tilt ) {
	float c = p == 2 || p == 3 ? 0.1 : 0.05, fw = sqrt( abs( dx.x * dy.y - dx.y * dy.x ) ) / c;
	uv.x += floor( seed * 32.0 ) * 0.8;
	float far = smoothstep( 0.15, 0.34, fw ); vec3 col = vec3( 0.0 );
	if ( far < 1.0 ) {
		vec2 loc, size; uvec4 t = bPiece( uv, c, p, loc, size );
		int r1 = int( t.w ), r2 = int( t.y >> 5 ), k = bKind( int( ( t.x >> 5 ) & 3u ), r2, p ); float s = ( p == 2 ? 0.5 : p == 3 ? 0.7 : 1.0 ) / 1.28;
		vec2 o = vec2( ( r1 * 97 + r2 * 41 ) & 255, ( r1 * 57 + r2 * 113 ) & 255 ) / 256.0, m = vec2( ( t.x >> 7 ) == 1u ? - s : s, - s );
		float g = ( float( ( r1 * 13 + r2 ) & 15 ) / 7.5 - 1.0 ) * ( p == 2 ? 0.9 : p == 3 ? 0.35 : 1.0 ), cs = cos( g ), sn = sin( g ); mat2 turn = mat2( cs, - sn, sn, cs );
		col = bSlab( textureGrad( uBAlbedo, vec3( ( turn * loc ) * m + vec2( o.x, - o.y ), k ), ( turn * dx ) * m, ( turn * dy ) * m ).rgb, float( r1 ), float( r2 ), k, p );
		float jw = p == 1 ? 0.005 : 0.003; vec2 w = abs( dx ) + abs( dy ), e = min( loc, size - loc ); float near = 1.0 - far, close = clamp( 1.6 - 400.0 * max( w.x, w.y ), 0.0, 1.0 );
		if ( close > 0.0 ) e -= close * max( 0.0, bNoise( uv * 41.0 + float( r1 ) ) - 0.55 ) * 0.008;   // edges chipped here and there
		vec2 cov = clamp( ( jw * 0.5 - e ) / w + 0.5, 0.0, 1.0 ) * min( vec2( 1.0 ), jw / w ); float j = max( cov.x, cov.y ); bGroove( cov * near, jw, p == 1 ? 0.002 : 0.004, sun ); col = p == 1 ? mix( col, vec3( 0.50, 0.455, 0.385 ), j ) : col * ( 1.0 - j * 0.35 );
		tilt += ( vec2( ( r1 * 73 + r2 * 19 ) & 255, ( r1 * 151 + r2 * 83 ) & 255 ) / 255.0 - 0.5 ) * 0.014 * near; rough += ( float( ( r1 * 41 + r2 * 7 ) & 255 ) / 255.0 - 0.5 ) * 0.22 * near + j * 0.3;
		vec2 ease = clamp( 1.0 - ( e - jw * 0.5 ) / 0.005, 0.0, 1.0 ) * min( vec2( 1.0 ), 0.004 / w ) * near; tilt += ( step( size * 0.5, loc ) * 2.0 - 1.0 ) * ease * 0.45;   // rounded arrises catch the light
	}
	if ( far > 0.0 ) { vec2 k = vec2( 1.0, - 1.0 ) / ( vec2( 512.0, 256.0 ) * c ); col = mix( col, textureGrad( uBWalls, vec3( uv * k, p ), dx * k, dy * k ).rgb, far ); }
	return col;
}
/** Where the line of sight meets the barrel tiles of roof_tile() in layers.py: scalloped edges, and crowns that hide the valleys behind them. */
highp vec2 bBarrel( highp vec2 uv, vec3 n, vec3 T, vec3 Bt, vec2 cell, float fw ) {
	float keep = clamp( 1.6 - 3.2 * fw / cell.x, 0.0, 1.0 ); if ( keep <= 0.0 ) return uv;
	vec3 V = normalize( vViewPosition ); vec2 s = vec2( dot( V, T ), dot( V, Bt ) ) * keep / max( dot( V, n ), 0.22 ); float z = 0.069, over = 0.0, d = 0.0;
	for ( int i = 0; i < 8; i ++ ) {
		vec2 f = fract( ( uv + s * ( z - 0.03 ) ) / cell ); float q = ( f.x - 0.5 ) * 2.58; d = z - 0.052 * sqrt( max( 0.0, 1.0 - q * q ) ) - 0.017 * ( 1.0 - f.y );
		if ( d < 0.0 ) break; over = d; z -= 0.0095;
	}
	return uv + s * ( z + ( d < 0.0 ? 0.0095 * d / ( d - over ) : 0.0 ) - 0.03 );
}
/** Everything the lighting needs, from the vertex attributes. n is the view-space normal, up the world's up axis in view space. */
void bSurface( inout vec3 col, inout float rough, inout float metal, inout vec3 n, vec3 up, vec3 T ) {
	int id = int( vBEm.x + 0.5 ) * 4; vec4 A = uBMat[ id ], B = uBMat[ id + 1 ], C = uBMat[ id + 2 ], D = uBMat[ id + 3 ];
	highp vec2 uv = vBUv.xy; vec2 dx = dFdx( uv ), dy = dFdy( uv ), tilt = vec2( 0.0 ); float seed = vBEm.z, wall = 1.0 - abs( dot( n, up ) ); vec3 Bt = cross( n, T );
	float px = max( abs( dx.x ) + abs( dy.x ), abs( dx.y ) + abs( dy.y ) ); vec3 l = ( viewMatrix * vec4( uEmSunDir, 0.0 ) ).xyz; vec2 sun = vec2( dot( l, T ), dot( l, Bt ) ) / max( dot( l, n ), 0.06 );
	vec4 m = texture( uBMacro, uv * vec2( 0.078125, - 0.078125 ) * ( abs( dot( n, up ) ) > 0.6 ? 0.23 : 1.0 ) + seed * vec2( 7.37, 3.71 ) );   // every 12.8 m, on roofs every 56 m
	bAO = vBEm.w; bRun = m.g; bShade = vBUv.w; rough = C.x; metal = C.z; vec3 c;
	if ( A.w < 0.0 && A.w > - 9.0 ) {
		c = bMarble( uv, dx, dy, int( - A.w - 0.5 ), seed, sun, rough, tilt ); rough += C.y * ( 0.62 - c.g ); c *= A.rgb;
	} else if ( A.w < - 9.0 ) { c = A.rgb; bGlow = 1.0; }
	else {
		vec2 k = vec2( abs( B.x ), - abs( B.x ) ), w = abs( dx ) + abs( dy ); vec2 off = vec2( 0.0 ); bool turn = B.x < 0.0; int g = int( D.y + 0.5 ) * 2; vec4 g0 = uBGrid[ g ], g1 = uBGrid[ g + 1 ]; vec3 cellTone = vec3( 1.0 ); float joint = 0.0, h = 0.5, layer = A.w, calm = 0.0;
		if ( g > 0 ) {
			if ( g1.w > 4.5 ) uv.x += ( m.r - 0.5 ) * 0.10; else if ( g1.w > 3.5 ) uv = bBarrel( uv, n, T, Bt, g0.xy, w.x );
			highp vec2 q = uv / g0.xy; int kind = int( g1.w + 0.5 );
			if ( kind == 9 ) { highp float r = floor( uv.y / 1.63 ), y = uv.y - r * 1.63, s = min( floor( y / 0.73 ), 2.0 ); r = r * 3.0 + s; g0.x = mix( 1.25, 2.15, emHash12( vec2( r, 7.7 ) ) ); if ( s > 1.5 ) g0.y = 0.17; q = vec2( uv.x / g0.x, r + ( y - s * 0.73 ) / g0.y ); kind = 0; }   // two high courses and a thin one
			float row = floor( q.y ); q.x += g0.z > 0.99 ? emHash12( vec2( row, seed * 57.0 ) ) : g0.z * mod( row, 2.0 ); vec2 ci = floor( q ), f = vec2( q - ci ), e = min( f, 1.0 - f ) * g0.xy;
			h = emHash12( ci + seed * 91.7 ); float vis = clamp( 1.4 - 2.0 * max( w.x / g0.x, w.y / g0.y ), 0.0, 1.0 ); cellTone += ( h - 0.5 + ( fract( h * 41.3 ) - 0.5 ) * vec3( 0.3, 0.0, - 0.35 ) ) * g1.y * vis; rough += ( fract( h * 71.9 ) - 0.5 ) * min( g1.y * 1.6, 0.3 ) * vis;
			if ( kind < 2 ) {
				vec2 cov = clamp( ( g0.w * 0.5 - ( kind == 1 ? vec2( e.x * 2.0, ( 1.0 - f.y ) * g0.y ) : e ) ) / w + 0.5, 0.0, 1.0 ) * min( vec2( 1.0 ), g0.w / w ); joint = max( kind == 1 ? cov.x * 0.35 : cov.x, cov.y ); if ( kind == 0 ) bGroove( cov, max( g0.w, 0.001 ), 0.8 * g0.w, sun );
				tilt += kind == 1 ? vec2( 0.0, g1.z ) : ( vec2( h, fract( h * 57.3 ) ) - 0.5 ) * 2.0 * g1.z * vis;
			} else if ( kind == 2 ) { float a = ( f.x - 0.5 ) * g0.x, r = smoothstep( g0.w, 0.0, abs( a ) - w.x ) * min( 1.0, g0.w / w.x ); tilt.x += sign( a ) * r * g1.z; cellTone *= 1.0 - g1.x * r; }
			else if ( kind == 3 ) { joint = smoothstep( 0.55, 1.0, f.y ) * vis + 0.28 * ( 1.0 - vis ); tilt.y += g1.z * vis; }
			else if ( kind == 5 ) {   // concrete tooled by hand: every groove has its own place, width and depth, and fades here and there; from farther away bundles of them remain, and the long strokes of the rain
				float r1 = fract( h * 57.3 ), r2 = fract( h * 913.7 ), d = ( f.x - 0.3 - 0.4 * h ) * g0.x, W = g0.w * ( 0.55 + 0.9 * r1 ), deep = ( 0.4 + 0.6 * r2 ) * smoothstep( 0.1, 0.45, bNoise( vec2( uv.y * 2.3, ci.x * 7.7 ) ) );
				float r = clamp( ( W * 0.5 - abs( d ) ) / w.x + 0.5, 0.0, 1.0 ) * min( 1.0, W / w.x ), tone = 0.0; joint = mix( 0.13, r * deep, vis ); vec4 fr = vec4( 95.0, 37.0, 13.0, 3.1 ), q4 = clamp( 1.5 - 1.6 * w.x * fr, 0.0, 1.0 ), z = bNoise4( uv.x * fr + vec4( 0.0, 0.0, 40.0, 80.0 ), uv.y * vec4( 2.1, 0.9, 0.36, 0.17 ) );
				tone = dot( q4 * ( z - 0.5 ), vec4( 0.30, 0.38, 0.20, 0.10 ) ) - 0.30 * q4.z * smoothstep( 0.74, 0.92, z.z ) * smoothstep( 0.35, 0.7, z.w ); cellTone = vec3( 1.0 + tone ); tilt.x -= sign( d ) * r * deep * g1.z * vis; tilt += ( vec2( r1, r2 ) - 0.5 ) * 0.05 * vis;
				bGroove( vec2( r * deep, 0.0 ), W, 0.007, sun );
			}
			else if ( kind == 8 ) { float a = uv.x * 21.0 + 1.6 * sin( uv.x * 5.7 + seed * 40.0 ) + 0.5 * sin( uv.y * 1.3 ); tilt.x += g1.z * cos( a ) * vis; cellTone *= 1.0 + 0.10 * sin( a ) * vis; }   // hanging cloth
			else if ( kind == 7 ) {   // flagstones of all sizes: the pieces of the broken marble wall, laid on the ground
				vec2 loc, size; uvec4 s = bPiece( uv, g0.x, 1, loc, size ); h = float( s.w ) / 255.0; float r2 = float( s.y >> 5 ), k = clamp( 1.5 - 5.0 * px, 0.0, 1.0 ); vec2 e = min( loc, size - loc ), cov = clamp( ( g0.w * 0.5 - e ) / w + 0.5, 0.0, 1.0 ) * min( vec2( 1.0 ), g0.w / w );
				joint = max( cov.x, cov.y ); cellTone = mix( vec3( 1.0 ), ( r2 > 6.5 && h > 0.45 ? vec3( 1.03, 0.86, 0.69 ) : r2 > 5.5 && h > 0.3 ? vec3( 0.68, 0.70, 0.72 ) : r2 > 2.5 ? vec3( 1.0, 0.99, 0.95 ) : vec3( 0.99, 1.02, 1.12 ) ) * ( 1.0 + ( h - 0.5 ) * g1.y ), k );
				tilt += ( vec2( h, fract( h * 57.3 ) ) - 0.5 ) * 2.0 * g1.z * k; rough += ( fract( h * 71.9 ) - 0.5 ) * 0.3 * k; bGroove( cov, g0.w, 0.003, sun );
			}
			else if ( kind == 10 ) {   // the ground's pavers in herringbone, after grBrick() in src/world/terrain/shader.ts
				highp vec2 p = vec2( uv.x + uv.y, uv.y - uv.x ) * 6.9597, c = floor( p ); vec2 a = vec2( p - c ); float k = mod( c.x - c.y, 4.0 ), up = k < 2.5 ? 1.0 : 0.0, fade = smoothstep( 0.035, 0.14, px ), aa = px * 0.6 + 0.0003;
				h = emHash12( k > 1.5 ? vec2( c.x, c.y - up ) + 57.0 : vec2( c.x - k, c.y ) ); float r = fract( h * 57.3 ); vec2 z = abs( ( k > 1.5 ? vec2( a.y + up, a.x ) : vec2( a.x + k, a.y ) ) - vec2( 1.0, 0.5 ) ) * 0.1016 - vec2( 0.0972, 0.0464 ) + 0.0012 * r; float j = smoothstep( - aa, aa, length( max( z, 0.0 ) ) + min( max( z.x, z.y ), 0.0 ) - 0.003 );
				cellTone = mix( ( h < 0.42 ? vec3( 0.262, 0.106, 0.074 ) : h < 0.68 ? vec3( 0.305, 0.130, 0.090 ) : h < 0.90 ? vec3( 0.205, 0.080, 0.059 ) : vec3( 0.128, 0.073, 0.060 ) ) * ( 0.88 + 0.24 * r ), vec3( 0.246, 0.102, 0.073 ), fade );
				cellTone = mix( cellTone, mix( vec3( 0.270, 0.212, 0.150 ), vec3( 0.066, 0.048, 0.034 ), smoothstep( 0.35, 0.65, m.r ) ), mix( j, 0.055, fade ) * 0.92 ); tilt += ( vec2( r, fract( h * 91.3 ) ) - 0.5 ) * 0.045 * ( 1.0 - fade ); rough += ( r - 0.5 ) * 0.3 * ( 1.0 - fade ) + 0.15 * j; bGroove( vec2( j * ( 1.0 - fade ) ), 0.004, 0.002, sun );
			}
			else if ( kind == 6 ) {   // the upper edge lets go of black streaks after every rain; each ends where it dried
				float y = abs( uv.y ), a = bNoise( vec2( uv.x * 31.0 + seed * 91.0, y * 3.0 ) ), b = bNoise( vec2( uv.x * 4.3 + seed * 57.0, 1.7 ) ), len = 0.04 + 0.46 * b * b * ( 0.4 + a );
				joint = mix( 0.4, smoothstep( 0.42, 0.68, a ), clamp( 1.5 - 40.0 * w.x, 0.0, 1.0 ) ) * smoothstep( len, len * 0.3, y ) + 0.4 * smoothstep( 0.05, 0.0, y );
			}
			else {   // barrel tiles shade their valleys, and each course the top of the one below: horizon of the profile in layers.py, from the side the sun comes from
				float lx = dot( l, T ), ly = dot( l, Bt ), lz = max( dot( l, n ), 0.02 ), k = lz / max( abs( lx ), 0.02 ), x = f.x - floor( f.x + 0.5 );
				float near = smoothstep( k * 1.3, k * 0.75, 0.98 * exp( 8.4 * ( lx > 0.0 ? x : - x ) ) ) * step( abs( x ), 0.3 ), mean = clamp( 0.2 - log( k / 0.98 ) / 8.4, 0.0, 0.6 ), v = clamp( 1.5 - 2.5 * w.x / g0.x, 0.0, 1.0 );
				bSun = 1.0 - mix( mean, near, v ); bSun *= 1.0 - clamp( ( 0.02 * ly / lz - ( 1.0 - f.y ) * g0.y ) / ( w.y + 0.006 ) + 0.5, 0.0, 1.0 ) * step( 0.0, ly ) * min( 1.0, 0.03 / w.y );
			}
			if ( g0.w > 0.0 && g0.x > 0.35 ) off = vec2( fract( h * 13.1 ), fract( h * 91.3 ) );           // panels are not cut from one another's neighbour
		}
		highp vec2 st = ( turn ? uv.yx : uv ) * k + off; vec2 sx = ( turn ? dx.yx : dx ) * k, sy = ( turn ? dy.yx : dy ) * k;
		if ( A.w == ${LAYER.flow}.0 ) {   // large slabs, each cut at its own angle so that the veins rise to the left or to the right, some nearly plain
			bool fine = D.y == ${GRID_ID.streaks}.0; float r = fract( h * 7.31 ), plain = D.y == ${GRID_ID.courses}.0 ? 0.6 : D.y == ${GRID_ID.cuts}.0 ? 0.0 : 0.35, a = ( h > ( fine ? 0.8 : 0.5 ) ? 1.0 : - 1.0 ) * ( 0.32 + 0.45 * fract( h * 37.7 ) ), cs = cos( a ), sn = sin( a ); mat2 turned = mat2( cs, - sn, sn, cs ); st = turned * st; sx = turned * sx; sy = turned * sy;
			if ( fine ) { vec2 z = vec2( 0.55, 2.3 ); st *= z; sx *= z; sy *= z; calm = r < 0.2 ? 0.5 : 0.0; cellTone *= mix( vec3( 1.0 ), vec3( 1.06, 0.95, 0.90 ), r < 0.2 ? 1.0 : 0.4 * smoothstep( 0.5, 0.7, m.r ) ); } else if ( r < plain ) layer = ${LAYER.white}.0;
		}
		c = textureGrad( uBAlbedo, vec3( st, layer ), sx, sy ).rgb; c = mix( c, vec3( 0.478 ), calm ); float lum = dot( c, vec3( 0.3, 0.55, 0.15 ) );
		c = ( mix( vec3( lum ), c, B.w ) * B.y + B.z ) * A.rgb; rough += C.y * ( 0.5 - lum );
		if ( C.w > 0.0 ) { vec4 t = textureGrad( uBNormal, vec3( st, D.x ), sx, sy ); tilt += ( ( turn ? vec2( t.a, t.r ) : vec2( t.r, t.a ) ) * 2.0 - 1.0 ) * C.w; }
		if ( D.y == ${GRID_ID.brick}.0 ) { highp vec2 q = uv / g0.xy; q.x += 0.5 * mod( floor( q.y ) + 1.0, 2.0 ); vec2 e = ( 0.5 - abs( fract( q ) - 0.5 ) ) * g0.xy; bGroove( clamp( ( 0.0042 - e ) / w + 0.5, 0.0, 1.0 ) * min( vec2( 1.0 ), 0.0084 / w ), 0.0095, 0.005, sun ); }
		if ( D.y == ${GRID_ID.tile}.0 ) {   // here and there a darker tile, lichen where the sun does not dry the roof
			vec3 nW = n * mat3( viewMatrix ); float damp = smoothstep( 0.25, - 0.45, nW.z ), spots = smoothstep( 0.42, 0.75, bNoise( uv * 2.3 ) * 0.6 + m.b * 0.4 + 0.10 * damp );
			c = mix( c, vec3( 0.27, 0.255, 0.20 ), spots * ( 0.10 + 0.32 * damp ) ); cellTone *= 1.0 - 0.30 * step( 0.93, h ) * clamp( 1.4 - 2.0 * w.x / g0.x, 0.0, 1.0 );
		}
		c *= cellTone; if ( g1.x >= 0.0 ) c *= 1.0 - joint * g1.x; else c = mix( c, vec3( 0.46 ), joint * min( - g1.x, 1.0 ) );
	}
	float t = vBEm.y; c *= 1.0 + t * vec3( 0.22, 0.20, 0.16 );
	// close by, up to about twelve metres: grain, small stains, patches that are smoother or rougher than the rest
	float fine = clamp( 1.5 - 75.0 * px, 0.0, 1.0 ), soft = smoothstep( 0.25, 0.85, C.x ); rough += ( m.b - 0.5 ) * ( C.z > 0.0 ? 0.1 : 0.4 );
	if ( fine > 0.0 && bGlow == 0.0 ) {
		vec2 k2 = vec2( 0.87, - 0.87 ); vec4 f = ( textureGrad( uBMacro, uv * k2 + seed * 3.1, dx * k2, dy * k2 ) - 0.5 ) * fine;
		c *= 1.0 + ( f.b * 0.24 + f.r * 0.10 + f.a * 0.18 ) * mix( 0.2, 1.0, soft ); rough += ( f.b * 0.45 + f.a * 0.30 ) * mix( 0.55, 1.0, soft ); tilt += vec2( f.a, f.g ) * mix( 0.025, 0.15, soft );
	}
	// age: soft clouds, rain runs on walls, dirt in corners
	c *= 1.0 + ( ( m.r - 0.5 ) * 2.0 + ( m.b - 0.5 ) * vec3( 0.8, 0.1, - 0.7 ) ) * D.w; float run = smoothstep( 0.50, 0.95, m.g ) * wall * ( 1.9 - 1.2 * bAO ) * mix( clamp( 2.5 - 2.5 * bAO, 0.0, 1.0 ), 1.0, D.z * D.z );   // on clean walls only below ledges
	c *= 1.0 - vec3( 0.20, 0.215, 0.24 ) * run * D.z; c *= mix( vec3( 1.0 ), mix( vec3( 0.66, 0.62, 0.56 ), vec3( 1.0 ), smoothstep( 0.15, 0.8, bAO + ( m.b - 0.5 ) * 0.5 ) ), D.z );
	float s = wall * min( D.z * 2.0, 1.0 ) * smoothstep( 0.12 + 0.75 * m.b, 0.0, vBUv.z ) * ( 0.4 + 1.2 * m.r ); c *= 1.0 - vec3( 0.155, 0.17, 0.195 ) * min( s, 1.0 );   // rain splashes grit up the foot of a wall
	rough = clamp( rough + 0.25 * ( run + s ) * D.z, 0.06, 1.0 );
	col = c; vec3 flat0 = n; n = normalize( n + T * tilt.x + Bt * tilt.y );
	#ifndef B_PLAIN
		if ( vBFac.x > 0.0 ) { vec3 nf = flat0; bFacade( col, rough, metal, nf, T, normalize( flat0 * mat3( viewMatrix ) ), A.w >= 0.0 && D.y < 0.5 ); n = normalize( ( n - flat0 ) * ( 1.0 - bWin ) + nf ); }
	#endif
}
`;

export const OPAQUE_MAIN = /* glsl */ `
	#ifdef B_PLAIN
		vec3 bT = normalize( dFdx( - vViewPosition ) * dFdy( vBUv.y ) - dFdy( - vViewPosition ) * dFdx( vBUv.y ) );
		bT *= sign( dFdx( vBUv.x ) * dFdy( vBUv.y ) - dFdy( vBUv.x ) * dFdx( vBUv.y ) );
	#else
		vec3 bT = normalize( vBT );
	#endif
	bSurface( diffuseColor.rgb, roughnessFactor, metalnessFactor, normal, viewMatrix[ 1 ].xyz, bT );
	if ( bGlow > 0.0 ) { totalEmissiveRadiance += diffuseColor.rgb * mix( 0.25, 3.2, uEmNight ); diffuseColor.rgb = vec3( 0.7 ); }
`;
/** Clay, brick, stucco and concrete are porous: what a smooth surface would mirror disappears in their pits. Without this every matte wall and roof carries a pale veil of sky. */
export const OPAQUE_MATTE = 'float bMatte = mix( 1.0 - 0.65 * smoothstep( 0.55, 0.88, material.roughness ), 1.0, metalnessFactor ); material.specularColor *= bMatte; material.specularColorBlended *= bMatte; material.specularF90 *= bMatte;';
/** The light volume is asked 0.6 m in front of the surface; for the side of a window that would be inside the wall, so small faces ask in front of the wall they belong to. */
export const OPAQUE_VIS = 'emVisCoeffs( emWorldPos + ( dot( vBWall, vBWall ) > 0.1 ? vec3( vBWall.x, 0.0, vBWall.y ) * 0.6 + emGeoN * 0.2 : emGeoN * 0.6 ) )';
/** What a jamb cannot see past is no black hole but the lit wall beside it, of the same stone: one bounce from there fills what the openness takes away. A roof overhead takes the sky, not the light from the ground: under cover walls are warm. */
export const OPAQUE_AO = /* glsl */ `
	vec3 bW3 = dot( vBWall, vBWall ) > 0.1 ? normalize( vec3( vBWall.x, 0.0, vBWall.y ) ) : emGeoN;
	vec3 bLow = bGround, bNear = bAmbient( emWorldPos, bW3, emVisC ) + uEmSunColor * max( dot( bW3, uEmSunDir ), 0.0 ) * emShade * 0.3 * smoothstep( 0.25, 0.9, emVis( emVisC, uEmSunDir ) );
	reflectedLight.indirectDiffuse = reflectedLight.indirectDiffuse * bAO + ( bNear * diffuseColor.rgb + bLow * ( 1.0 - 0.5 * bAO ) * ( 1.0 - abs( emGeoN.y ) ) ) * diffuseColor.rgb * RECIPROCAL_PI * ( 1.0 - bAO );
	reflectedLight.indirectSpecular *= mix( 1.0, bAO, 0.85 );
	${FACADE_END}`;
/** Replaces the line of the lighting core that starts the sunlight of a pixel. */
export const OPAQUE_SUN = 'float bNL = dot( emGeoN, uEmSunDir ), emSun = emCloudShadow( emWorldPos ) * bSun * bShade * smoothstep( 0.0, 0.09, bNL );';
