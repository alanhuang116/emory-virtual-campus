import { FACADE_END, FACADE_PARS, FACADE_VARYINGS } from './facade.glsl.ts';
import { ROOM_PARS } from './glass.glsl.ts';
import { COUNT, KIND, LAYER } from './table.ts';
import { LAMP_LEVEL } from './uses.ts';

/**
 * Fragment code of the opaque building material, in four programs, because compiling takes far longer than in proportion to the length:
 *   near     walls and everything with plain joints, marble cut slab by slab
 *   special  roof tiles, rolls of roofing, fans, parking decks, tooled and stained concrete, flagstones, pavers, cloth …: whatever has a pattern of its own (KIND ≥ BARREL)
 *   far      middle and far level of detail: marble from the baked walls; what one sees from the air (tiles, rolls, fans, parking decks, solar panels) by the same code, the other special patterns by their average (rows() in table.ts)
 *   house    the same for stand-ins close to the visitor, whose windows are only drawn on their walls (facade.glsl.ts); farther away the short program draws them. Made when the first one is near
 * What keeps them quick to compile: every block (joints, picture, relief, noise) occurs once and is fed by the branches before it; noise and slabs are looked up, not computed.
 * Costs 2–5 texture fetches, not counting single texels of the slab list; on roofs and machines one more.
 * Roofs are seen from 20 to 300 m by whoever flies the drone. KILN, SHEET, ROLLS, TILES, STALLS, PANELS and FAN below give every tile, sheet and roll a look of its own and put the dirt where water leaves it.
 */
export type Look = 'near' | 'special' | 'far' | 'house';
const afar = (look: Look): boolean => look === 'far' || look === 'house';
/** vBWall: horizontal direction in which the wall behind a jamb, sill or moulding looks, 0 on walls themselves; share of the ground in sight that lies in the sun (SUNNY). */
export const opaqueVaryings = (look: Look | 'water'): string => 'varying highp vec4 vBUv; varying vec4 vBEm; varying vec3 vBT; varying vec3 vBWall;\n' + (look === 'water' ? '' : 'flat varying highp uvec4 vBLook[ 4 ];\n') + (look === 'house' ? FACADE_VARYINGS : '');
/**
 * Vertex stage: the row of the material in the table (tableData() in table.ts), the same at all corners of a triangle and therefore not fetched pixel by pixel.
 */
export const TABLE_PARS = `uniform highp usampler2D uBTable;\n${LAMP_LEVEL}`;
export const tableRead = (look: Look): string => { const y = `int( vBEm.x + 0.5 )${afar(look) ? ` + ${COUNT}` : ''}`; return [0, 1, 2, 3].map((i) => `vBLook[ ${i} ] = texelFetch( uBTable, ivec2( ${i}, ${y} ), 0 );`).join(' ') + ' vec2 bL = unpackHalf2x16( vBLook[ 2 ].w ); if ( bL.y > 0.0 ) vBLook[ 2 ].w = packHalf2x16( vec2( bL.x, bL.y * bLamps() ) );\n'; };   // light of the lamps inside open houses
/** Fragment stage: colour and layer A, 1/size, contrast, bias, saturation B, roughness … C, relief layer, grid, dirt, clouds D; joints g0, g1 and cut g2. */
const TABLE_UNPACK = 'uvec4 k0 = vBLook[ 0 ], k1 = vBLook[ 1 ], k2 = vBLook[ 2 ], k3 = vBLook[ 3 ]; vec4 A = bHalf( k0.xy ), B = bHalf( k1.xy ), C = bHalf( k0.zw ), D = vec4( B.w, unpackHalf2x16( k2.w ).x, unpackHalf2x16( k1.z ) ), g0 = vec4( uintBitsToFloat( k2.xy ), unpackHalf2x16( k2.z ) ), g1 = bHalf( k3.xy ), g2 = bHalf( k3.zw ); B = vec4( uintBitsToFloat( k1.w ), B.xyz );';

const HEAD = /* glsl */ `uniform highp sampler2DArray uBAlbedo; uniform highp sampler2DArray uBNormal; uniform sampler2D uBMacro;
vec4 bHalf( uvec2 v ) { return vec4( unpackHalf2x16( v.x ), unpackHalf2x16( v.y ) ); }
float bAO = 1.0, bLit = 0.0, bGlow = 0.0, bSun = 1.0, bPx = 1.0, bPool = 0.0, bHigh = 0.0, bBare = 0.0, bRow = 1.0, bWhite = 0.0, bLie = - 1.0; // openness, light of lamps under the ceiling, light of a glowing lamp by day, share of sunlight that reaches the point past its own relief, size of the pixel (m), standing water; for snow: how far the point stands out of a thin cover, where none stays, its own pattern (mean 1), and how white it has become
`;
/** After how many cells of this size a wall repeats: only the mosaic has large ones. */
const CELLS_OF = 'highp vec2 bCells( float c ) { return c > 0.15 ? vec2( 54.0, 27.0 ) : vec2( 512.0, 256.0 ); }\n';
/** The slab of a marble wall at uv, from the patterns of layout.py: place on it and its size in metres, and where its look is noted (four texels). c = size of a cell. */
const SLABS = /* glsl */ `uniform highp usampler2D uBLayout;
ivec2 bPiece( highp vec2 uv, float c, int p, out vec2 loc, out vec2 size ) {
	highp vec2 q = uv / c, i = floor( q ); uvec4 t = texelFetch( uBLayout, ivec2( mod( i, bCells( c ) ) ) + ivec2( 0, p * 256 ), 0 );
	loc = ( vec2( t.x & 31u, t.z & 15u ) + vec2( q - i ) ) * c; size = ( vec2( t.y & 31u, t.z >> 4 ) + 1.0 ) * c;
	int s = int( t.x >> 5 | ( t.y >> 5 ) << 3 | t.w << 6 ); return ivec2( ( s & 127 ) * 4, 1792 + ( s >> 7 ) );
}
vec4 bLook( ivec2 a, int k ) { return vec4( texelFetch( uBLayout, a + ivec2( k, 0 ), 0 ) ); }
`;
/** Spanish tiles are one soft wave across the slope; its crowns stand 48 mm above the pans: seen at a slant the rows look scalloped, and the crowns hide part of the pans. */
const BARREL = /* glsl */ `highp vec2 bBarrel( highp vec2 uv, vec3 n, vec3 T, vec3 Bt, vec2 cell, float fw ) {
	vec3 V = normalize( vViewPosition ); vec2 s = vec2( dot( V, T ), dot( V, Bt ) ) * ( clamp( 1.6 - 3.2 * fw / cell.x, 0.0, 1.0 ) / max( dot( V, n ), 0.3 ) ); float k = 6.283185 / cell.x, h = - 0.024 * cos( uv.x * k );
	h = - 0.024 * cos( ( uv.x + s.x * h ) * k ); h = - 0.024 * cos( ( uv.x + s.x * h ) * k ); return uv + s * h;
}
`;

/**
 * What the kiln and the years made of every single tile, shingle or slate: the map of blotches, read five texels apart from one piece to the next, so that neighbours have little in common. Where the pieces get smaller than a
 * pixel its smaller levels give their mean (the factor makes up for what they lose more than single pieces would): a roof stays uneven in the natural way at any distance and does not flicker. Whole batches differ a
 * little, rain leaves runs down the slope, the eaves are the last to dry. Strips of metal are one piece from eaves to ridge. g2: how much single pieces and batches differ, dirt at the eaves, -9.
 */
const KILN = /* glsl */ `
			{ float many = max( w.x / g0.x, w.y / g0.y ), t = fract( h * 57.3 ); bool long1 = g0.y > 40.0; if ( long1 ) many = max( w.x / g0.x, w.y * 3.0 ); vec4 z = textureLod( uBMacro, ( ( ( long1 ? vec2( ci.x, uv.y * 3.0 ) : ci ) + floor( seed * vec2( 397.0, 263.0 ) ) ) * 5.0 + 0.5 ) / 512.0, log2( max( 5.0 * many, 1.0 ) ) ) - 0.5;
			tone *= 1.0 + z.a * g2.x * ( 1.0 + 0.6 * smoothstep( 0.2, 1.0, many ) ) + ( z.b * vec3( 1.3, 1.0, 0.6 ) - z.g * 0.7 ) * g2.y + ( t < 0.035 ? vec3( 0.16, 0.05, 0.0 ) : t > 0.955 ? vec3( - 0.20 ) : vec3( 0.0 ) ) * ( g2.x * 1.6 * v );
			float eaves = smoothstep( 1.1, 0.0, uv.y - 0.9 * z.b - 0.6 * z.g ) * step( - 0.5, uv.y );
			tone *= ( 1.0 - g2.z * vec3( 0.75, 0.9, 1.0 ) * eaves ) * ( 1.0 - g2.z * damp * vec3( 0.85, 0.6, 0.8 ) * smoothstep( 0.42, 0.85, m.b * 0.6 + z.b * 0.7 + 0.25 + 0.2 * eaves ) ); }`;

/**
 * A roof laid from three firings that were mixed by hand: half of the tiles rose red, three in ten pale, two in ten grey brown, neighbours without any order; together they give the colour of the material. Where a tile has less
 * than some four pixels the map of blotches takes over, drawn out to the size of the tiles and read at the level of detail at which it is as uneven as so many tiles in one pixel are: the mixture stays, nothing flickers.
 */
const BLEND = /* glsl */ `
			if ( g2.w < - 9.5 ) { float t = fract( h * 191.7 ), many = max( w.x / g0.x, w.y / g0.y ), z = textureLod( uBMacro, uv / g0.xy * 0.009765625 + seed * vec2( 3.1, 7.7 ), log2( max( 5.0 * many, 1.0 ) ) ).a - 0.5;
				tone *= mix( max( 1.0 + z * min( 3.4 * many, 2.6 ) * vec3( 0.8, 1.05, 0.75 ), 0.5 ), t < 0.5 ? vec3( 0.986, 0.918, 1.004 ) : t < 0.8 ? vec3( 1.170, 1.270, 1.140 ) : vec3( 0.780, 0.800, 0.780 ), clamp( 1.6 - 4.0 * many, 0.0, 1.0 ) ); }`;

/** Painted sheet metal out in the weather: grime runs down from the joints, on some panels much, on others hardly any; rust where the paint has gone; the tops are bleached and have rings of dirt. g2: rust, grime, -, 9. */
const SHEET = /* glsl */ `
			{ bool side1 = wall > 0.3; vec2 zs = side1 ? vec2( 0.61, 0.17 ) : vec2( 0.23, 0.27 ); vec4 z = textureLod( uBMacro, uv * zs + ( seed + h ) * vec2( 3.1, 7.7 ), log2( max( max( w.x * zs.x, w.y * zs.y ) * 512.0, 1.0 ) ) ); float much = 0.15 + 1.5 * h * h, below = smoothstep( 0.2 + 1.2 * z.r, 0.0, ( 1.0 - f.y ) * min( g0.y, 1.5 ) );
			tone *= 1.0 - g2.y * vec3( 0.86, 0.94, 1.0 ) * ( side1 ? smoothstep( 0.40, 0.95, z.g + 0.3 * ( z.b - 0.5 ) ) * ( 0.3 + below ) * much : 0.7 * smoothstep( 0.42, 0.85, m.b * 0.4 + z.r * 0.6 ) ); thin *= abs( g1.x ); J = vec4( 0.105, 0.050, 0.028, 1.0 );
			joint = g2.x * much * ( side1 ? smoothstep( 0.0, 0.18, z.g * 0.45 + z.r * 0.55 + 0.08 * below - 0.64 ) : 0.7 * smoothstep( 0.0, 0.2, z.b * 0.6 + z.r * 0.4 - 0.65 ) ) * ( 0.35 + 0.65 * smoothstep( 0.35, 0.8, z.a ) ); }`;

/**
 * Light and shade on Spanish tiles, for a pixel at f in its tile: the wave and the shadow of its crowns, the butt edges that face down the slope (from below one sees more and more of them the flatter one looks:
 * bright with the sun in front, dark with the sun behind the roof), the shadow they cast on the row below, dirt in the pans. Where a pixel is wider than a tile only the averages are left.
 */
const TILES = /* glsl */ `
			float a = 6.283185 * f.x, seen = clamp( 1.6 - 2.2 * w.x / g0.x, 0.0, 1.0 ), crown = 0.5 - 0.5 * cos( a ) * seen, y = ( 1.0 - f.y ) * g0.y, butt = 0.011 + 0.026 * crown, rows = smoothstep( 0.4, 1.0, w.y / g0.y ); vec3 V = normalize( vViewPosition );
			float face = min( butt * max( - dot( V, Bt ), 0.0 ) / max( dot( V, n ), 0.08 ), 0.6 * g0.y ), thrown = min( butt * max( s3.y, 0.0 ) / max( s3.z, 0.05 ), 0.3 * g0.y ), gap = 0.004 + 0.010 * crown;
			vec3 low = vec3( 0.0, face, face ), high = vec3( face, face + thrown, face + gap ), part = mix( clamp( ( min( high, vec3( y + 0.5 * w.y ) ) - max( low, vec3( y - 0.5 * w.y ) ) ) / w.y, 0.0, 1.0 ), ( high - low ) / g0.y, rows );
			float k = max( s3.z, 0.02 ) / max( abs( s3.x ), 0.02 ), d = fract( s3.x > 0.0 ? 0.5 - f.x : f.x - 0.5 ) * g0.x; bSun = ( 1.0 - part.y ) * ( 1.0 - mix( clamp( 0.5 - 0.7 * k, 0.0, 0.5 ), clamp( ( 0.024 * ( 1.0 + cos( a ) ) - k * d ) / 0.012 + 0.4, 0.0, 1.0 ), seen ) );
			tl = mix( vec2( - g1.z * sin( a ) * seen, 0.0 ), vec2( 0.0, - 3.0 ), part.x ); bHigh = max( crown, 0.35 * part.x ); tone *= ( 0.80 + 0.40 * crown ) * ( 1.0 - abs( g1.x ) * part.z );`;

/**
 * Mouth of a fan, looked into from above: u and v from -1 to 1. Below a guard of rings and spokes five blades turn over a dark shaft; they lie deeper than the guard, so they shift against it, and the rim throws its shadow
 * on them. The seed decides about phase, speed (one in seven stands still) and how light the blades are. Where the wires are finer than a pixel only their average is left, later also that of the blades.
 */
const FAN = /* glsl */ `
			vec3 V = normalize( vViewPosition ); float R = length( uv ), in1 = clamp( ( 0.92 - R ) / px + 0.5, 0.0, 1.0 ), out1 = clamp( ( R - 1.0 ) / px + 0.5, 0.0, 1.0 ); vec4 z = fract( ( seed + 0.013 ) * vec4( 37.7, 17.3, 7.7, 91.1 ) );
			vec2 p = uv - vec2( dot( V, T ), dot( V, Bt ) ) * ( 0.2 / max( dot( V, n ), 0.3 ) ), a = atan( vec2( p.y, uv.y ), vec2( p.x, uv.x ) + 1e-6 ); float r = length( p ), k = clamp( 1.5 - 7.0 * px, 0.0, 1.0 );
			float turn = z.y < 0.14 ? z.x : fract( uEmTime * mix( 0.22, 0.6, z.x ) + z.w ), b = fract( ( a.x * 0.159155 + 0.17 * r - turn ) * 5.0 ) - 0.5, blade = mix( 0.6, clamp( ( 0.31 - abs( b ) ) * 1.2566 * max( r, 0.1 ) / px + 0.5, 0.0, 1.0 ), k ), hub = clamp( ( 0.2 - r ) / px + 0.5, 0.0, 1.0 );
			float x = abs( fract( R / 0.088 ) - 0.5 ) * 0.088, y = abs( fract( a.y * 1.27324 ) - 0.5 ) * 0.7854 * R, wire = max( mix( clamp( ( 0.007 - x ) / px + 0.5, 0.0, 1.0 ) * min( 1.0, 0.014 / px ), 0.15, smoothstep( 0.02, 0.06, px ) ), clamp( ( 0.009 - y ) / px + 0.5, 0.0, 1.0 ) * min( 1.0, 0.018 / px ) );
			float sun = clamp( 5.0 * ( 0.98 - length( p + s3.xy * ( 0.24 / max( s3.z, 0.12 ) ) ) ), 0.0, 1.0 ); vec3 metal1 = vec3( mix( 0.05, 0.26, z.z * z.z ) ) * ( 1.0 + 0.7 * b * k );
			J = vec4( mix( mix( mix( vec3( 0.012 ), metal1, blade ), vec3( 0.10 ), hub ), vec3( 0.30, 0.305, 0.31 ), wire ), 1.0 ); joint = in1; bSun = mix( 1.0, mix( sun, 1.0, wire ), in1 ); bAO *= 1.0 - in1 * ( 1.0 - wire ) * 0.45;
			tone *= 1.0 - 0.3 * out1 * smoothstep( 0.10, 0.0, R - 1.0 ); rough = mix( rough, 0.6, in1 ); metal *= 1.0 - in1; tilt += uv * ( ( R - 0.96 ) * 14.0 * ( 1.0 - in1 ) * ( 1.0 - out1 ) / max( R, 0.1 ) * clamp( 0.05 / px, 0.0, 1.0 ) ) + vec2( - p.y, p.x ) * ( 0.42 * in1 * blade * ( 1.0 - wire ) * ( 1.0 - hub ) * k / max( r, 0.1 ) );`;

/** The same for the middle and far level of detail, where nobody can tell the wires of the guard any more: blades, hub and the shadow of the rim. */
const FAN_AFAR = /* glsl */ `
			vec4 z = fract( ( seed + 0.013 ) * vec4( 37.7, 17.3, 7.7, 91.1 ) ); float R = length( uv ), b = fract( ( atan( uv.y, uv.x + 1e-6 ) * 0.159155 + 0.17 * R - ( z.y < 0.14 ? z.x : fract( uEmTime * mix( 0.22, 0.6, z.x ) + z.w ) ) ) * 5.0 ) - 0.5;
			float blade = R < 0.2 ? 0.45 : mix( 0.6, clamp( ( 0.31 - abs( b ) ) * 1.2566 * R / px + 0.5, 0.0, 1.0 ), clamp( 1.5 - 7.0 * px, 0.0, 1.0 ) ); joint = clamp( ( 0.94 - R ) / px + 0.5, 0.0, 1.0 ); J = vec4( mix( vec3( 0.06 ), vec3( mix( 0.09, 0.27, z.z * z.z ) ), blade ), 1.0 );
			bSun = mix( 1.0, clamp( 5.0 * ( 0.98 - length( uv + s3.xy * ( 0.24 / max( s3.z, 0.12 ) ) ) ), 0.2, 1.0 ), joint ); bAO *= 1.0 - 0.38 * joint; rough = mix( rough, 0.6, joint ); metal *= 1.0 - joint;`;

/**
 * Flat roofs. Rolls lie next to each other across u, their ends staggered, every piece with a tone of its own and with streaks along it. Laps collect dirt, here more, there less, and hold up the water: the border of a
 * stain jumps from roll to roll. The low places are contours of the slow clouds, there water dries ring by ring and stands again in the next rain; dirt also lies at the foot of walls and machines (from the openness); now
 * and then a patch. Gravel has no rolls (g0.x over 100): pale where the wind has raked it, dark where little of it is left; planted (g2.w below 0) it has olive and brown patches one to three metres across and no puddles. g2: share of the patches, strength of the water marks, of the streaks, of raked and bare places.
 * J is the colour of the dirt: a black roof turns grey with it, and so does a white one.
 */
const ROLLS = /* glsl */ `
			bool rolled = g0.x < 100.0; highp float x = uv.x / g0.x; float i = rolled ? floor( x ) : 0.0, o = emHash12( vec2( i, seed * 91.7 ) ); highp float y = uv.y / g0.y + o * 7.0; float k = rolled ? floor( y ) : 0.0; h = emHash12( vec2( i, k ) + seed * 57.3 );
			float level = smoothstep( 0.95, 0.99, 1.0 - wall ), old = 0.65 + 0.7 * fract( seed * 37.7 ), d = 0.008 + 0.09 * px; vec2 f1 = rolled ? vec2( 0.075, 0.037 ) : vec2( 0.055 ); vec4 z = textureLod( uBMacro, uv * f1 + seed * vec2( 5.3, 3.7 ) + ( rolled ? ( h - 0.5 ) * 0.16 : 0.0 ), log2( max( 512.0 * max( w.x * f1.x, w.y * f1.y ), 1.0 ) ) );
			tone = 1.0 + ( ( h - 0.5 ) + ( fract( h * 41.3 ) - 0.5 ) * vec3( 0.25, 0.0, - 0.3 ) ) * ( rolled ? g1.y * clamp( 1.6 - 1.2 * w.x / g0.x, 0.0, 1.0 ) : 0.0 ) + ( ( z.g - 0.5 ) * 0.25 + ( z.b - 0.5 ) * 0.7 ) * g2.z; rough = C.x; tl = vec2( 0.0 ); thin = vec2( 0.0 ); J = vec4( 0.142, 0.133, 0.114, 1.0 );
			float low = m.r + ( z.b - 0.5 ) * 0.10 + ( rolled ? ( o - 0.5 ) * 0.07 : 0.0 ), film = smoothstep( 0.55, 0.95, z.r + 0.3 * ( m.b - 0.5 ) ) * ( 0.02 + 0.15 * g2.y );   // height of the water that stands here longest
			vec3 ring = smoothstep( vec3( 0.022 + d ), vec3( 0.0 ), abs( vec3( low ) - vec3( 0.66, 0.72, 0.77 ) ) ) * min( 1.0, 0.03 / d ); film += level * g2.y * ( 0.24 * smoothstep( 0.62, 0.76, low ) + 0.08 * smoothstep( 0.66 - d, 0.67 + d, low ) + dot( ring, vec3( 0.18, 0.13, 0.10 ) ) );
			if ( rolled ) {
				vec2 a = vec2( float( x - i ), float( y - k ) ) * g0.xy, l = clamp( ( 0.5 * W - min( a, g0.xy - a ) ) / w + 0.5, 0.0, 1.0 ) * min( vec2( 1.0 ), W / w ); float n = clamp( 0.4 + 2.2 * ( z.g - 0.35 ), 0.15, 1.4 );
				tone *= 1.0 - abs( g1.x ) * max( l.x * n, l.y ); film += ( smoothstep( 0.32, 0.0, a.x ) * n + smoothstep( 0.25, 0.0, a.y ) ) * 0.22;
			}
			if ( g2.w > 0.0 ) tone *= 1.0 + g2.w * ( 0.16 * ( z.r - 0.5 ) - 0.20 * smoothstep( 0.0, 0.18 + d, z.b * 0.6 + m.b * 0.4 - 0.70 ) );
			else if ( g2.w < 0.0 ) tone *= 1.0 + ( 2.0 * smoothstep( 0.22, 0.78, z.r + 0.4 * ( z.b - 0.5 ) ) - 1.0 ) * vec3( 0.075, - 0.035, 0.045 ) + ( z.b - 0.5 ) * 0.3 + ( z.a - 0.5 ) * 0.4;
			{ highp vec2 q1 = uv / vec2( 5.3, 4.1 ) + seed * 7.0, c1 = floor( q1 ); float n1 = emHash12( c1 + 17.0 ); if ( n1 < g2.x ) { vec4 r1 = fract( n1 / g2.x * vec4( 7.3, 13.7, 31.1, 57.9 ) ); vec2 s1 = abs( vec2( q1 - c1 - 0.5 ) * vec2( 5.3, 4.1 ) - ( r1.xy - 0.5 ) * 2.4 ) - 0.3 - 0.6 * r1.zw; float in1 = max( s1.x, s1.y );
				tone *= 1.0 + level * ( r1.x - 0.45 ) * 0.36 * clamp( 0.5 - in1 / px, 0.0, 1.0 ); film += level * 0.3 * clamp( ( 0.04 - abs( in1 ) ) / px + 0.5, 0.0, 1.0 ) * min( 1.0, 0.08 / px ); } }
			film += level * 0.6 * smoothstep( 0.80, 0.40, bAO + ( z.b - 0.5 ) * 0.25 ); joint = clamp( film * old * D.z * 2.0, 0.0, 0.85 ); bPool = level * smoothstep( - d, 0.03 + d, low - mix( 0.86, 0.60, uEmWeather.y ) ) * min( uEmWeather.y * 4.0, 1.0 ) * ( rolled ? 1.0 : g2.w < 0.0 ? 0.0 : 0.6 );`;

/**
 * Top deck of a garage: stalls on both sides of a line, a driving lane that tyres have darkened, oil where the engines stand, a joint across every 16.8 m, puddles. From the air the painted lines tell a deck from a roof:
 * where they are finer than a pixel they keep their full share of it (the shared code below lets joints fade faster than that).
 */
const STALLS = /* glsl */ `
			vec4 z = textureLod( uBMacro, uv * 0.23, log2( max( px * 117.8, 1.0 ) ) ); float in1 = clamp( ( 5.2 - e.y ) / w.y + 0.5, 0.0, 1.0 ), x = abs( mod( uv.x + 8.4, 16.8 ) - 8.4 ); vec2 a = max( w, W ); a = 2.0 * a / ( a + W ); thin *= a * a; thin.x *= in1; J = vec4( vec3( 0.6, 0.6, 0.585 ), 0.55 + 0.5 * z.b );
			bool two = f.y > 0.5; float o1 = length( vec2( ( f.x - 0.5 ) * 2.6 + 0.5 * ( r.x - 0.5 ), ( e.y - 1.8 - 1.9 * ( two ? r.y : r.z ) ) * 0.6 ) ) + ( z.b - 0.5 ) * 0.34 + ( z.r - 0.5 ) * 0.5;
			tone *= ( 1.0 - ( 1.0 - in1 ) * ( 0.05 + 0.06 * smoothstep( 1.0, 0.3, abs( e.y - 7.0 ) ) ) ) * ( 1.0 - ( 0.07 + 0.30 * pow( fract( h * ( two ? 37.1 : 83.3 ) ), 3.0 ) ) * smoothstep( 0.8, 0.1, o1 ) ) * ( 1.0 - 0.6 * clamp( ( 0.012 - x ) / w.x + 0.5, 0.0, 1.0 ) * min( 1.0, 0.024 / w.x ) );
			bPool = step( wall, 0.02 ) * smoothstep( 0.0, 0.05, m.r + ( z.b - 0.5 ) * 0.1 - mix( 0.9, 0.66, uEmWeather.y ) ) * min( uEmWeather.y * 4.0, 1.0 );`;

/** Solar panels in aluminium frames: cells and their silver lines close by, the frames as far as 250 m, then their share of the light. */
const PANELS = /* glsl */ `
			vec2 b1 = max( w, 0.07 ), c1 = clamp( ( 0.035 - e ) / w + 0.5, 0.0, 1.0 ) * 0.28 * b1 / ( ( b1 + 0.07 ) * ( b1 + 0.07 ) ), z = ( 0.5 - abs( fract( ( f * g0.xy - 0.047 ) / vec2( 0.1672, 0.1593 ) ) - 0.5 ) ) * 0.1672; float a = mix( 0.1, max( c1.x, c1.y ), clamp( 1.6 - 3.5 * px, 0.0, 1.0 ) );
			tone = mix( vec3( 0.013, 0.018, 0.038 ) * ( 1.0 + 0.5 * h * v ) + 0.04 * clamp( ( 0.002 - min( z.x, z.y ) ) / px + 0.5, 0.0, 1.0 ) * min( 1.0, 0.004 / px ), vec3( 0.46, 0.47, 0.48 ), a ); rough += 0.25 * a; thin = vec2( 0.0 );`;

/** Plain joints: cells of the grid, their tone and tilt; then the lie of the picture, on veined slabs each at its own angle so that the veins rise to the left or to the right, some nearly plain. */
const CELLS = /* glsl */ `
		highp vec2 q = uv / g0.xy; float v = 1.0;
		if ( kind == ${KIND.TRIPLE} ) { highp float y = uv.y - 0.645, r = floor( y / 1.645 ); y -= r * 1.645; float s = min( floor( y / 0.725 ), 2.0 ); q.y = r * 3.0 + s + ( y - s * 0.725 ) / ( s > 1.5 ? 0.195 : 0.725 ); if ( s > 1.5 ) g0.y = 0.195; }   // two high courses and a thin one, which begins at v = 0.45
		if ( A.w == ${LAYER.slate}.0 ) { q += vec2( - 0.1125, 0.0625 ); }
		float row = floor( q.y ), odd = fract( ( row + seed * 57.0 ) * 0.1031 ); if ( A.w == ${LAYER.slate}.0 ) row += step( 7.5, mod( row, 11.0 ) ); /* eleven courses in the picture: two of the same kind meet */ odd *= odd + 33.33; odd = fract( odd * ( odd + odd ) );
		if ( kind == ${KIND.TRIPLE} ) { g0.x *= 0.735 + 0.53 * fract( odd * 17.3 ); q.x = uv.x / g0.x; }
		q.x += g0.z > 0.99 ? odd : g0.z * mod( row + ceil( - g0.z ), 2.0 );   // a negative shift: the first row is the shifted one
		 vec2 ci = floor( q ), f = vec2( q - ci ); e = min( f, 1.0 - f ) * g0.xy;
		h = emHash12( ci + seed * 91.7 ); vec4 r = fract( h * vec4( 41.3, 71.9, 57.3, 7.31 ) ); v = clamp( 1.4 - 2.0 * max( w.x / g0.x, w.y / g0.y ), 0.0, 1.0 );
		tone = 1.0 + ( h - 0.5 + ( r.x - 0.5 ) * vec3( 0.3, 0.0, - 0.35 ) ) * ( g1.y * v ); rough += ( r.y - 0.5 ) * min( g1.y * 1.6, 0.3 ) * v; vec2 tl = ( vec2( h, r.z ) - 0.5 ) * ( 2.0 * g1.z * v );
		if ( kind == ${KIND.LAP} ) { bLie = 0.7; e = vec2( e.x * 2.0, ( 1.0 - f.y ) * g0.y ); tl = vec2( 0.0, g1.z ); thin.x *= 0.35; }
		else if ( kind == ${KIND.RIB} ) { float a = ( f.x - 0.5 ) * g0.x, s = smoothstep( W, 0.0, abs( a ) - w.x ) * min( 1.0, W / w.x ), one = smoothstep( 0.65, 0.25, w.x / g0.x ); tl = vec2( sign( a ) * s * g1.z * one, 0.0 ); tone *= 1.0 - g1.x * mix( W / g0.x, s, one ); thin = vec2( 0.0 );   // one: seams that are still seen one by one
			float t1 = min( 0.04 * abs( s3.x ) / max( s3.z, 0.12 ), 0.45 * g0.x ), b1 = a * sign( s3.x ) + 0.5 * W; bSun *= 1.0 - 0.9 * mix( t1 / g0.x, clamp( ( min( b1 + 0.5 * w.x, 0.0 ) - max( b1 - 0.5 * w.x, - t1 ) ) / w.x, 0.0, 1.0 ), one ); }
		else if ( kind == ${KIND.SLAT} ) { joint = smoothstep( 0.55, 1.0, f.y ) * v + 0.28 * ( 1.0 - v ); tl = vec2( 0.0, g1.z * v ); thin = vec2( 0.0 ); }
		else if ( W > 0.25 * g0.x ) { joint = mix( clamp( ( W * 0.5 - e.x ) / w.x + 0.5, 0.0, 1.0 ), W / g0.x, smoothstep( 0.2, 0.6, w.x / g0.x ) ); thin = vec2( 0.0 ); }   // fins and gratings: as much gap as metal, and that has to stay when both get finer than a pixel
		if ( g2.w < - 8.0 ) {${KILN} } else if ( g2.w > 8.0 ) {${SHEET} }
		tilt += tl; vec2 off = W > 0.0 && g0.x > 0.35 ? fract( h * vec2( 13.1, 91.3 ) ) : vec2( 0.0 );   // panels are not cut from one another's neighbour
		mat2 M = B.x < 0.0 ? mat2( 0.0, B.x, - B.x, 0.0 ) : mat2( B.x, 0.0, 0.0, - B.x );
		if ( g2.w != 0.0 && A.w < ${LAYER.veil}.5 ) {   // marble: every slab lies at its own angle
			bool fine = g2.w < 0.0, few = r.w < fract( g2.z ); float a = ( h > ( fine ? 0.8 : g2.z < 1.0 ? 0.5 : 0.85 ) ? 1.0 : - 1.0 ) * ( 0.32 + 0.45 * fract( h * 37.7 ) ) * abs( g2.w ), cs = cos( a ), sn = sin( a ), mx = g2.x * ( A.w == ${LAYER.veil}.0 && g2.z < 1.0 && r.y > 0.5 ? - 1.0 : 1.0 ); M = mat2( cs * mx, - sn * g2.y, sn * mx, cs * g2.y ) * M;
			if ( fine ) { calm = few ? 0.5 : 0.0; tone *= 1.0 + vec3( 0.06, - 0.05, - 0.10 ) * ( few ? 1.0 : 0.4 * smoothstep( 0.5, 0.7, m.r ) ); } else if ( few ) { if ( A.w == ${LAYER.pink}.0 ) tone *= vec3( 0.60, 0.77, 0.85 ); else layer = ${LAYER.white}.0; }
		}
		st = M * uv + off; sx = M * dx; sy = M * dy;`;

/** Patterns of their own. Each branch sets the distance e to its joints, their width W, strength and colour; what they share follows below. */
const SPECIAL = /* glsl */ `
		if ( kind == ${KIND.BARREL} ) uv = bBarrel( uv, n, T, Bt, g0.xy, w.x ); else if ( kind == ${KIND.SCORE} || kind == ${KIND.DRIP} ) uv.x += ( m.r - 0.5 ) * 0.10;
		highp vec2 q = uv / g0.xy; q.x += g0.z * mod( floor( q.y ), 2.0 ); vec2 ci = floor( q ), f = vec2( q - ci ); e = min( f, 1.0 - f ) * g0.xy; float v = clamp( 1.4 - 2.0 * max( w.x / g0.x, w.y / g0.y ), 0.0, 1.0 );
		float r2 = 0.0; h = emHash12( ci + seed * 91.7 ); if ( kind == ${KIND.FLAGS} || kind == ${KIND.TRIO} ) { vec2 loc, size; ivec2 a = bPiece( uv, g0.x, 1, loc, size ); h = bLook( a, 1 ).w / 255.0; r2 = bLook( a, 3 ).w; e = min( loc, size - loc ); v = clamp( 1.5 - 5.0 * px, 0.0, 1.0 ); }
		vec4 r = fract( h * vec4( 41.3, 71.9, 57.3, 913.7 ) ); bool turn = B.x < 0.0; highp vec2 p1 = uv * 0.23, p2 = p1;
		if ( kind == ${KIND.SCORE} ) { p1 = ( turn ? uv.yx * 2.2 : uv ) * vec2( 0.45, 0.18 ); p2 = vec2( ci.x * 0.137, uv.y * 0.2 ); }
		else if ( kind == ${KIND.TIES} ) p1 = vec2( floor( q.x + 0.5 ) * 0.73, uv.y * 0.09 );
		else if ( kind == ${KIND.PATINA} ) p1 = vec2( uv.x * 0.27 + seed * 9.1, uv.y * 0.11 );
		else if ( kind == ${KIND.DRIP} ) { p1 = vec2( uv.x * 0.6 + seed * 9.1, uv.y * 0.6 ); p2 = vec2( uv.x * 0.43 + seed * 5.7, 0.17 ); }
		float lod = log2( max( px * 230.0, 1.0 ) ); vec4 z1 = vec4( 0.5 ), z2 = z1; if ( kind < ${KIND.FAN} ) { z1 = textureLod( uBMacro, p1, lod ); z2 = textureLod( uBMacro, p2, lod ); }
		tone = 1.0 + ( h - 0.5 + ( r.x - 0.5 ) * vec3( 0.3, 0.0, - 0.35 ) ) * ( g1.y * v ); rough += ( r.y - 0.5 ) * min( g1.y * 1.6, 0.3 ) * v; vec2 tl = ( vec2( h, r.z ) - 0.5 ) * ( 2.0 * g1.z * v );
		if ( kind == ${KIND.TIES} ) {   // cast concrete: holes left by the ties of the formwork, four in a panel or all over the wall; stains along some of the upright joints
			vec2 a = g0.x > 1.25 ? abs( f - 0.5 ) * g0.xy - vec2( 0.35, 0.415 ) : ( fract( vec2( uv / vec2( 0.61, 0.40667 ) ) ) - 0.5 ) * vec2( 0.61, 0.40667 ); thin = sqrt( thin );
			joint = max( smoothstep( 0.0145 + 0.6 * px, 0.0125 - 0.6 * px, length( a ) ) * min( 1.0, 6e-4 / ( px * px ) ), ( g0.x > 1.25 ? 0.32 : 0.13 ) * smoothstep( 0.07, 0.0, e.x ) * smoothstep( 0.44, 0.66, z1.b ) );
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
		} else if ( kind == ${KIND.STALLS} ) {${STALLS}
		} else if ( kind == ${KIND.PANELS} ) {${PANELS}
		} else if ( kind == ${KIND.WEAVE} ) {   // basket weave: two bricks lying, two standing
			bool up = mod( ci.x + ci.y, 2.0 ) > 0.5; vec2 a = up ? f.yx : f; float k = step( 0.5, a.y ); h = emHash12( ci * 2.0 + vec2( k, up ? 31.0 : 7.0 ) + seed * 91.7 ); a.y = fract( a.y * 2.0 ); a = min( a, 1.0 - a ) * vec2( g0.x, 0.5 * g0.x ); e = up ? a.yx : a; tone = vec3( 1.0 + ( h - 0.5 ) * g1.y * v ); thin *= v; rest = 0.05 * ( 1.0 - v );
		} else if ( kind == ${KIND.TRIO} ) {   // cleft flags of three colours that interlock: the same pieces; one joint in three stands open
			tone = mix( vec3( 0.273, 0.262, 0.252 ), ( h < 0.6 ? vec3( 0.205, 0.213, 0.22 ) : h < 0.80 ? vec3( 0.375, 0.35, 0.33 ) : vec3( 0.375, 0.32, 0.27 ) ) * ( 1.0 + ( r.y - 0.5 ) * g1.y ), v ); W *= r.x < 0.36 ? 1.0 : 0.3; thin = min( vec2( 1.0 ), W / w ) * v; tl = ( r.xz - 0.5 ) * ( 2.0 * g1.z * v );
		} else if ( kind == ${KIND.FAN} ) {${FAN}
		} else if ( kind == ${KIND.ROLLS} ) {${ROLLS}
		} else {${TILES}${KILN}${BLEND}
			lichen = smoothstep( 0.42, 0.72, z1.b * 0.6 + m.b * 0.4 + 0.10 * damp ) * ( 0.06 + 0.30 * damp ) * min( D.z * 1.4, 1.0 );   // where the sun does not dry the roof
		}
		tilt += tl; mat2 M = turn ? mat2( 0.0, B.x, - B.x, 0.0 ) : mat2( B.x, 0.0, 0.0, - B.x ); st = M * uv + ( g0.w > 0.0 && g0.x > 0.35 ? fract( h * vec2( 13.1, 91.3 ) ) : vec2( 0.0 ) ); sx = M * dx; sy = M * dy;`;

/**
 * The pictures of boards, bricks, shingles and slates repeat every two metres, and what is uneven in them makes a chequer pattern of a large wall or roof seen from the air. With the distance everything larger than an
 * eighth of the picture is taken out again: what stays are the pieces themselves and, still farther off, the true mean (the smallest levels of the packed pictures are some per cent wrong; bricks turned yellow).
 */
export const evenMean = (layer: string): string => `( ${layer} == ${LAYER.brick}.0 ? vec3( 0.265, 0.145, 0.107 ) : ${layer} == ${LAYER.fleck}.0 ? vec3( 0.622, 0.626, 0.632 ) : vec3( 0.5 ) )`;
/**
 * What a tint does to a colour. From -1 to 1, where every modelled house lies, a lighter piece is a little warmer, too, and a darker one cooler. The roofs of the massing reach much farther, and dark grey shingles became navy blue:
 * there a tint only makes lighter or darker.
 */
export const tintOf = (t: string): string => `( 1.0 + ${t} * mix( vec3( 0.22, 0.20, 0.16 ), vec3( 0.22 ), clamp( abs( ${t} ) * 4.0 - 4.0, 0.0, 1.0 ) ) )`;
const EVEN = /* glsl */ `
		if ( A.w >= ${LAYER.boards}.0 && A.w <= ${LAYER.slate}.0 && px > 0.02 ) { float k = max( px * abs( B.x ), 0.125 ); c *= mix( vec3( 1.0 ), ${evenMean('A.w')} / max( textureGrad( uBAlbedo, vec3( st, layer ), vec2( k, 0.0 ), vec2( 0.0, k ) ).rgb, 0.02 ), smoothstep( 0.02, 0.06, px ) ); }`;

/** Everything the lighting needs, from the vertex attributes. n is the view-space normal, up the world's up axis in view space. */
const surface = (look: Look): string => /* glsl */ `
void bSurface( inout vec3 col, inout float rough, inout float metal, inout vec3 n, vec3 up, vec3 T ) {
	${TABLE_UNPACK}
	highp vec2 uv = vBUv.xy; vec2 dx = dFdx( uv ), dy = dFdy( uv ), w = max( abs( dx ) + abs( dy ), 1e-5 ), tilt = vec2( 0.0 ); vec3 Bt = cross( n, T ); float px = max( w.x, w.y ), seed = floor( vBEm.z * 255.0 + 0.5 ) / 255.0, wall = 1.0 - abs( dot( n, up ) ), damp = smoothstep( 0.25, - 0.45, dot( n, viewMatrix[ 2 ].xyz ) );   // damp: turned to the north, where the sun does not dry it
	vec3 l = ( viewMatrix * vec4( uEmSunDir, 0.0 ) ).xyz, s3 = vec3( dot( l, T ), dot( l, Bt ), dot( l, n ) );
	vec4 m = texture( uBMacro, uv * ( wall < 0.4 ? vec2( 0.018, - 0.018 ) : vec2( 0.078125, - 0.034 ) ) + seed * vec2( 7.37, 3.71 ) ), fd = vec4( 0.0 );   // every 56 m; on walls every 12.8 m, drawn out downwards, because it is water that spreads the dirt there
	bPx = px; bAO = clamp( vBEm.w, 0.0, 1.0 ); bShade = clamp( vBUv.w, 0.0, 1.0 ); rough = C.x; metal = max( C.z, 0.0 ); bGlow = max( - C.z, 0.0 ); bLit = unpackHalf2x16( k2.w ).y;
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
	if ( far < 1.0 ) { c = pow( textureGrad( uBAlbedo, vec3( st, layer ), sx, sy ).rgb, vec3( ex ) ) * F; c = mix( c, vec3( 0.478 ), calm );${EVEN}
	}
	if ( far > 0.0 ) { vec2 k = vec2( 1.0, - 1.0 ) / ( bCells( g0.x ) * g0.x ); c = mix( c, textureGrad( uBWalls, vec3( uv * k, - A.w - 1.0 ), dx * k, dy * k ).rgb, far ); }`
    : afar(look) ? /* glsl */ `if ( stone ) { vec2 k = vec2( 1.0, - 1.0 ) / ( bCells( g0.x ) * g0.x ); uv.x += floor( seed * 32.0 ) * 0.8; c = textureGrad( uBWalls, vec3( uv * k, - A.w - 1.0 ), dx * k, dy * k ).rgb; thin = vec2( 0.0 ); }
	else {${CELLS}
		c = mix( textureGrad( uBAlbedo, vec3( st, layer ), sx, sy ).rgb, vec3( 0.478 ), calm );${EVEN}
		if ( kind == ${KIND.BARREL} ) { tilt -= tl;${TILES}${BLEND} tilt += tl; thin = vec2( 0.0 );
			lichen = smoothstep( 0.40, 0.72, m.b * 0.4 + 0.3 + 0.10 * damp ) * ( 0.06 + 0.30 * damp ) * min( D.z * 1.4, 1.0 );
		} else if ( kind == ${KIND.FAN} ) {${FAN_AFAR}
		} else if ( kind == ${KIND.ROLLS} ) { tilt -= tl; tl = vec2( 0.0 );${ROLLS}
		} else if ( kind == ${KIND.PANELS} ) {${look === 'house' ? ' tone = vec3( 0.062, 0.067, 0.086 );' : PANELS}
		}${look === 'house' ? '' : ` else if ( kind == ${KIND.STALLS} ) {${STALLS}
		}`}
	}`
      : /* glsl */ `{${SPECIAL}
	}
	c = textureGrad( uBAlbedo, vec3( st, layer ), sx, sy ).rgb;`}
	float lum = dot( c, vec3( 0.3, 0.55, 0.15 ) ); c = ( mix( vec3( lum ), c, B.w ) * B.y + B.z ) * A.rgb; rough += C.y * ( ( stone ? 0.62 : 0.5 ) - lum );
	if ( C.w > 0.0 ) { vec4 t = textureGrad( uBNormal, vec3( st, D.x ), sx, sy ) * 2.0 - 1.0; tilt += ( B.x < 0.0 ? t.ar : t.ra ) * C.w; }
	// joints lie a few millimetres back, so the sun reaches only the part of their floor that the edges leave free
	vec2 cov = clamp( ( W * 0.5 - e ) / w + 0.5, 0.0, 1.0 ) * thin, shade = min( abs( s3.xy ) / max( s3.z, 0.06 ) * ratio, 1.0 ) * cov; bSun *= 1.0 - max( shade.x, shade.y ); float j = max( cov.x, cov.y ); bAO *= 1.0 - min( ratio, 0.4 ) * j; rough += 0.3 * j;
	${look === 'near' ? '' : 'c = mix( c, vec3( 0.27, 0.255, 0.20 ), lichen ); '}${look === 'special' ? 'tilt += side * cov; joint = max( joint, j + rest );' : 'joint = max( joint, j );'} c = mix( c * tone, J.rgb, joint * J.a ); bRow = clamp( dot( tone, vec3( 0.3333 ) ), 0.6, 1.4 ) * ( 1.0 - 0.5 * joint * J.a ); if ( kind == ${KIND.FAN} ) bBare = joint;
	float tint = clamp( vBEm.y, - 3.0, 7.0 ); c *= ${tintOf('tint')}; rough += ( m.b - 0.5 ) * ( C.z > 0.0 ? 0.1 : 0.4 ) * min( D.w * 10.0, 1.0 );
	// grain, small stains, patches that are smoother or rougher than the rest
	c *= 1.0 + ( fd.b * 0.24 + fd.r * 0.10 + fd.a * 0.18 ) * mix( 0.2, 1.0, soft ); rough += ( fd.b * 0.45 + fd.a * 0.30 ) * mix( 0.55, 1.0, soft ); tilt += vec2( fd.a + fd.b, fd.a - fd.b ) * mix( 0.018, 0.11, soft );
	// age: soft clouds, rain runs on walls, dirt in corners
	c *= 1.0 + ( m.r - 0.5 ) * 2.0 * D.w + ( m.b - 0.5 ) * vec3( 0.8, 0.1, - 0.7 ) * min( D.w, 0.14 ); float run = smoothstep( 0.50, 0.95, m.g ) * wall * ( 1.9 - 1.2 * bAO ) * mix( clamp( 2.5 - 2.5 * bAO, 0.0, 1.0 ), 1.0, D.z * mix( D.z, 1.0, smoothstep( 5.0, 22.0, vBUv.z ) ) );   // on clean walls only below ledges, and high up, where the weather hits them
	c *= 1.0 - vec3( 0.20, 0.215, 0.24 ) * run * D.z; c *= 1.0 - vec3( 0.34, 0.38, 0.44 ) * ( D.z * ( 1.0 - smoothstep( 0.15, 0.8, bAO + ( m.b - 0.5 ) * 0.5 ) ) );
	float s = wall * min( D.z * 2.0, 1.0 ) * smoothstep( 0.12 + 0.75 * m.b, 0.0, vBUv.z ) * ( 0.4 + 1.2 * m.r ); c *= 1.0 - vec3( 0.155, 0.17, 0.195 ) * min( s, 1.0 );   // rain splashes grit up the foot of a wall
	rough = clamp( rough + 0.25 * ( run + s ) * D.z, 0.06, 1.0 );
	${look === 'house' ? 'if ( vBFac.x > 0.0 ) bFacade( c, rough, metal, tilt, n, T, Bt, s3, w, m.g, A.w >= 0.0 && D.y < 0.5 );\n\t' : ''}col = c; n = normalize( n + T * tilt.x + Bt * tilt.y );
}
`;
/**
 * Vertex stage: share of the ground in sight of p that lies in the sun, from the map of the whole campus (render/sunMap.ts). Four places in front of the wall, each standing for a quarter of the light
 * that comes up from there; for eaves and ceilings four places round about below them. y: height above the ground; w: where the wall looks, level. Without the map: the shadow of the building itself.
 */
export const SUNNY = /* glsl */ `
float bSunny( vec3 p, float y, vec3 n, vec2 w ) {
	y = clamp( y, 0.5, 30.0 ); vec4 X, Z; vec2 l = w / max( length( w ), 1e-3 ); float f = min( dot( l, uEmSunDir.xz ), 0.0 ) / max( uEmSunDir.y, 0.05 ) * ( y + 7.0 );
	if ( n.y < - 0.5 ) { X = vec4( 0.8, - 0.8, 0.0, 0.0 ) * y; Z = X.zwxy; } else { vec4 d = min( vec4( 0.55, 1.25, 2.5, 8.0 ) * y + 0.5, vec4( 30.0 ) ), s = vec4( 0.5, - 0.8, 0.7, - 0.4 ) * min( d, vec4( 10.0 ) ); X = l.x * d - l.y * s; Z = l.y * d + l.x * s; }
	X = ( X + p.x - uEmBounceBox.x ) * uEmBounceBox.z; Z = ( Z + p.z - uEmBounceBox.y ) * uEmBounceBox.w;
	#define B_LIT( i ) textureLod( uEmSunMap, vec2( X.i, Z.i ), 0.0 ).r
	return mix( 0.8 * y / sqrt( y * y + f * f ), 0.25 * ( B_LIT( x ) + B_LIT( y ) + B_LIT( z ) + B_LIT( w ) ), uEmSunMapOn.x );
}
`;
/** emAmbientIrradiance() of the core, but the ground sends back the sun that really falls on it. n: where this face looks; sunny: SUNNY. */
export const AMBIENT = /* glsl */ `
	vec3 bW3 = vec3( 0.0, 1.0, 0.0 );   // where the wall looks that this face belongs to; for eaves and ceilings of arcades: to the side where the sky is
	float bShade = 1.0; vec3 bGround = vec3( 0.0 ); // 0 = this small face belongs to a wall that looks away from the sun; light that the last point asked about gets from the ground
	/** A closed sky keeps a rest of the sunbeam for its soft shadows; no polished pane may make a point of light of it. */
	float bBeam() { return smoothstep( 0.3, 0.7, uEmSunColor.g / max( uEmSH[ 0 ].g, 1e-3 ) ); }
	vec3 bAmbient( vec3 wp, vec3 n, vec4 c, float sunny ) {
		float v = emVis( c, n ), up = clamp( c.x + max( c.z, n.y < - 0.5 ? length( c.yw ) : 0.0 ), 0.0, 1.0 );   // below a roof the ground sees as much sky as the open side lets in
		vec3 e = uEmSunColor * max( uEmSunDir.y, 0.0 ) * emShade * clamp( sunny, 0.0, 1.0 ) + emSkyIrradiance( vec3( 0, 1, 0 ) ) * ( 0.25 + 0.75 * up );
		vec3 g = emBounceAlbedo( wp ); g = mix( vec3( dot( g, vec3( 0.26, 0.60, 0.14 ) ) ), g, 0.55 );   // light goes to and fro between many things before it gets here: less colour than the lawn or the bricks next to it
		bGround = g * e * ( 1.0 - v ); return emSkyIrradiance( n ) * clamp( v / max( 0.5 + 0.5 * n.y, 0.08 ), 0.0, 1.15 ) + bGround;
	}
`;
export const opaquePars = (look: Look): string => opaqueVaryings(look) + HEAD + CELLS_OF + (afar(look) ? '' : SLABS) + (look === 'special' ? BARREL : 'uniform highp sampler2DArray uBWalls;\n') + (look === 'house' ? ROOM_PARS + FACADE_PARS : '') + surface(look);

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
export const OPAQUE_MATTE = 'bW3 = dot( vBWall.xy, vBWall.xy ) > 0.1 ? normalize( vec3( vBWall.x, 0.0, vBWall.y ) ) : emGeoN.y < - 0.5 ? normalize( vec3( emVisC.y, 1e-4, emVisC.w ) ) : emGeoN; float bMatte = mix( 1.0 - 0.65 * smoothstep( 0.55, 0.88, material.roughness ), 1.0, metalnessFactor ); material.specularColor *= bMatte; material.specularColorBlended *= bMatte; material.specularF90 *= bMatte;';
/** The light volume is asked 0.6 m in front of the surface; for the side of a window that would be inside the wall, so small faces ask in front of the wall they belong to. */
export const OPAQUE_VIS = 'emVisCoeffs( emWorldPos + ( dot( vBWall.xy, vBWall.xy ) > 0.1 ? vec3( vBWall.x, 0.0, vBWall.y ) * 0.6 + emGeoN * 0.2 : emGeoN * 0.6 ) )';
/**
 * What a jamb cannot see past is no black hole but the lit wall beside it, of the same stone: one bounce from there fills what the openness takes away; if the sun reaches this place it also shines
 * on what stands opposite. A roof overhead takes the sky, not the light from the ground: under cover walls are warm. Eaves and ceilings live on the light from below.
 */
export const opaqueEnd = (look: Look): string => /* glsl */ `
	vec3 bLow = bGround, bNear = bAmbient( emWorldPos, bW3, emVisC, vBWall.z ) + uEmSunColor * ( ( ( emGeoN.y < - 0.5 ? 0.6 : 0.3 ) * max( dot( bW3, uEmSunDir ), 0.0 ) + 0.5 * max( - dot( emGeoN, uEmSunDir ), 0.0 ) * ( 1.0 - abs( emGeoN.y ) ) ) * emShade * smoothstep( 0.25, 0.9, emVis( emVisC, uEmSunDir ) ) );
	reflectedLight.indirectDiffuse = reflectedLight.indirectDiffuse * bAO + ( bNear * diffuseColor.rgb + bLow * ( 1.0 - 0.5 * bAO ) * ( 1.0 - abs( emGeoN.y ) ) ) * diffuseColor.rgb * RECIPROCAL_PI * ( 1.0 - bAO );
	reflectedLight.indirectDiffuse *= 1.12 * max( 1.0, 2.0 - 0.38 / max( dot( diffuseColor.rgb, vec3( 0.2126, 0.7152, 0.0722 ) ), 0.1 ) );   // whites were taken back for the sun (calm() in table.ts), not for the shade
	reflectedLight.indirectDiffuse += diffuseColor.rgb * vec3( 1.0, 1.03, 0.99 ) * ( bLit * ( 0.55 + 0.45 * bAO ) );
	reflectedLight.indirectSpecular *= mix( 1.0, bAO, 0.85 );
	${look === 'house' ? FACADE_END : ''}`;
/** Replaces the line of the lighting core that starts the sunlight of a pixel. */
export const OPAQUE_SUN = 'float bNL = dot( emGeoN, uEmSunDir ), emSun = emCloudShadow( emWorldPos ) * bSun * bShade * smoothstep( 0.0, 0.09, bNL );';
