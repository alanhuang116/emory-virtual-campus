import { GUARD, LENS_PARS } from './shaders.ts';

/**
 * The lawn seen from very near: what turf.ts draws for the squares right in front of the eye at `high` and `ultra`.  The same blades, clover leaves and flowers stand on the same spots as in the meshes for the
 * distance; here each of them has more points, and what gives it away as a drawing from a hand's breadth is worked out for every pixel: the fold along the midrib, veins, the light that comes through, the shade
 * of the neighbours, cut tips, leaflets with their pale mark, single florets.  With the distance (uClose) all of it passes into the plain blade, so that the border is not seen.
 */
/** Rows of points along a blade. The first three also make the stalk of a leaf or flower, the other five carry its picture. */
export const ROWS = 8;
/** Kinds of pictures, `vUv.z`. */
export const KIND = { blade: 0, weed: 1, clover: 2, head: 3, gold: 4, stalk: 5 } as const;
/** Between the vertex and the fragment shader. vUv: across and along, kind, a number of its own | vHow: how deep in the turf, open sky, which side is seen (+1 the upper), 0 stalk 1 picture | vAlb: colour, height above the ground. */
export const CLOSE_PASS = (io: 'in' | 'out'): string => `${io} vec4 vUv, vHow, vAlb; ${io} vec3 vN, vS, vP, vSun, vSky; ${io} float vAir;`;

export const NOISE = /* glsl */ `
float h31( vec3 p ) { p = fract( p * vec3( 0.1031, 0.1030, 0.0973 ) ); p += dot( p, p.yzx + 33.33 ); return fract( ( p.x + p.y ) * p.z ); }
float n31( vec3 p ) { vec3 i = floor( p ), f = p - i; f = f * f * ( 3.0 - 2.0 * f );
	vec4 a = vec4( h31( i ), h31( i + vec3( 1, 0, 0 ) ), h31( i + vec3( 0, 1, 0 ) ), h31( i + vec3( 1, 1, 0 ) ) ), b = vec4( h31( i + vec3( 0, 0, 1 ) ), h31( i + vec3( 1, 0, 1 ) ), h31( i + vec3( 0, 1, 1 ) ), h31( i + vec3( 1, 1, 1 ) ) );
	a = mix( a, b, f.z ); vec2 c = mix( a.xz, a.yw, f.x ); return mix( c.x, c.y, f.y ); }
/** Shade of the blades that stand towards the sun: streaks as wide as a blade that stay the same along a ray. mean = how much light comes through on the average. */
float flecks( vec3 p, float y, float mean ) {
	vec3 L = uEmSunDir; float l = max( length( L.xz ), 0.05 ); vec2 a = L.xz / l; float t = dot( p.xz, a ), s = dot( p.xz, vec2( a.y, - a.x ) ), b = y - t * min( L.y / l, 3.0 );
	float n = n31( vec3( ( s + 0.34 * b ) / 0.0050, b / 0.052, t / 0.070 ) ) * 0.46 + n31( vec3( ( s - 0.27 * b ) / 0.0041, b / 0.046 + 7.0, t / 0.060 + 3.0 ) ) * 0.40 + n31( vec3( s / 0.0017, b / 0.020, t / 0.050 + 9.0 ) ) * 0.14, c = clamp( ( n - 0.5 ) * 2.0 + 0.5, 0.0, 1.0 ), q = 1.0 - mean;
	return mix( 0.10, 1.0, smoothstep( q - 0.13, q + 0.13, c ) );
}
`;

export const CLOSE_FRAG = /* glsl */ `
#define EM_CORE
#include <common>
${GUARD} ${LENS_PARS} uniform vec3 uGain; uniform vec4 uClose; in vec4 vCol; ${CLOSE_PASS('in')}
${NOISE}
/** One leaflet of clover, its foot at 0 and its tip at 1 along y: how far inside its outline, below 0 outside. */
float leaflet( vec2 q ) { float a = abs( q.x ), u = q.y, w = 0.47 * smoothstep( - 0.02, 0.62, u ) * sqrt( max( 1.0 - pow( clamp( ( u - 0.56 ) / 0.46, 0.0, 1.0 ), 2.2 ), 0.0 ) ), notch = 0.075 * exp( - a * a * 110.0 ); return min( w - a, 1.0 - notch - u ); }
void main() {
	float kind = floor( vUv.z + 0.5 ), seed = vUv.w, d = length( vP ), near1 = 1.0 - smoothstep( uClose.x * 0.72, uClose.x, d ), snow = uEmWeather.z, wet = uEmWeather.x * smoothstep( 0.3, 0.8, vHow.y );
	vec3 V = - vP / max( d, 1e-4 ), L = uEmSunDir, N = normalize( vN ), S = normalize( vS ), B = cross( N, S ), n = N, alb = vAlb.rgb, tr = vec3( 1.22, 1.20, 0.50 ); float gloss = 1.0, gain = uGain.x, wrap = 0.10, rim = 0.0, own = 1.0, open1 = 1.0;
	vec2 c = vUv.xy;
	if ( kind > 1.5 && kind < 4.5 ) {
		if ( vHow.w < 0.985 ) discard; // the piece between the end of the stalk and the picture
		if ( kind < 2.5 ) { // ---- a clover leaf: three leaflets
			float a = atan( c.x, c.y ) + 0.5, k = floor( a / 2.0943951 + 0.5 ); a = k * 2.0943951 - 0.5; vec2 dir = vec2( sin( a ), cos( a ) ), q = vec2( c.x * dir.y - c.y * dir.x, dot( c, dir ) ); float at = leaflet( q ), px = max( fwidth( at ), 1e-4 ); if ( at < 0.0 ) discard;
			float u = q.y, w = abs( q.x ), mid = exp( - w * w * 2600.0 ), mark = smoothstep( 0.065, 0.0, abs( u - 0.40 - 0.62 * w ) ) * smoothstep( 0.44, 0.30, w ) * step( 0.24, fract( seed * 7.3 ) ), vein = sin( ( u - 0.75 * w ) * 62.0 ) * ( 1.0 - smoothstep( 0.02, 0.05, px ) );
			n = normalize( N + ( S * dir.y - B * dir.x ) * sign( q.x ) * ( 0.20 + 0.045 * vein ) + ( S * dir.x + B * dir.y ) * ( 0.22 * u - 0.06 ) ); if ( dot( n, V ) < 0.0 ) n = - n;
			alb *= ( 0.96 + 0.045 * vein ) * mix( 0.86, 1.10, u ); alb = mix( alb, alb * 1.55 + vec3( 0.030, 0.040, 0.026 ), mark * 0.75 ); alb = mix( alb, alb * 1.30 + 0.010, mid * 0.7 ); alb *= mix( 0.72, 1.0, smoothstep( 0.02, 0.20, length( c ) ) ); tr *= vec3( 0.86, 0.92, 0.80 ) * ( 1.0 - 0.35 * mid ) * ( 1.0 - 0.08 * vein ) * ( 1.0 + 0.55 * smoothstep( 0.05, 0.0, at ) ); gloss = 0.22;
			} else if ( kind < 3.5 ) { // ---- a head of white clover: narrow florets that stand out on all sides, each a slender body met by the line of sight; the oldest hang down round the stalk
				float r2 = dot( c, c ), px = fwidth( c.x ), zb = - 9.0, tone = 0.5, at = 0.6, hung = 0.0, crease = 1.0, young = 0.0; if ( r2 > 1.0 ) discard; vec3 up = vec3( S.y, B.y, N.y ), nb = vec3( c, sqrt( max( 1.0 - r2, 0.0 ) ) ), pos = nb * 0.8;
				if ( px < 0.16 ) {
					vec3 ax = normalize( up + 0.42 * ( vec3( h31( vec3( seed * 91.0, 1.3, 2.0 ) ), h31( vec3( seed * 91.0, 3.1, 2.0 ) ), h31( vec3( seed * 91.0, 5.7, 2.0 ) ) ) - 0.5 ) ), e1 = normalize( cross( ax, vec3( 0.31, 0.22, 0.93 ) ) ), e2 = cross( ax, e1 ); vec2 g = vec2( cos( seed * 40.0 ), sin( seed * 40.0 ) ); float old = 0.99 - 0.30 * fract( seed * 5.0 ), bud = 0.20 * fract( seed * 3.0 );
					float core = 0.42 * 0.42 - r2; if ( core > 0.0 ) { zb = sqrt( core ); nb = vec3( c, zb ) / 0.42; pos = nb * 0.42; at = 0.0; }
					for ( int k = 0; k < 58; k ++ ) {
						g = vec2( g.x * - 0.7373688 - g.y * 0.6754903, g.x * 0.6754903 - g.y * 0.7373688 ); float f = ( float( k ) + 0.5 ) / 58.0, h = h31( vec3( float( k ) * 1.37, seed * 97.0, 4.0 ) ), h2 = fract( h * 37.0 ), h3 = fract( h * 91.0 ), c1 = clamp( 1.0 - 1.50 * f + ( h - 0.5 ) * 0.16, - 1.0, 1.0 ), s1 = sqrt( 1.0 - c1 * c1 ), hang = smoothstep( old - 0.03, old + 0.03, f + ( h2 - 0.5 ) * 0.10 ), small = step( f, bud );
						vec3 out1 = e1 * g.x + e2 * g.y, a1 = normalize( ax * mix( c1 + 0.10, - 1.25, hang ) + out1 * mix( s1, 0.62, hang ) + ( vec3( h2, h3, h ) - 0.5 ) * 0.22 ); float tip = ( 0.84 + 0.15 * h2 ) * mix( 1.0, 0.70, small ) * mix( 1.0, 0.80, hang ), hl = ( tip - 0.24 ) * 0.5, w = mix( 0.100 + 0.034 * h3, 0.070, max( small, hang ) ); vec3 mid = a1 * ( 0.24 + hl ) + ( out1 * 0.16 - ax * 0.10 ) * hang;
						vec2 o = c - mid.xy; float l2 = dot( o, a1.xy ), iw = 1.0 / ( w * w ), K = 1.0 / ( hl * hl ) - iw, A = iw + a1.z * a1.z * K, Bq = a1.z * K * l2, C = dot( o, o ) * iw + K * l2 * l2 - 1.0, D = Bq * Bq - A * C; if ( D < 0.0 ) continue; float t = ( sqrt( D ) - Bq ) / A, z1 = mid.z + t; if ( z1 <= zb ) continue;
						zb = z1; vec3 q = vec3( o, t ); float v1 = dot( q, a1 ); nb = normalize( q * iw + a1 * ( K * v1 ) ); pos = vec3( c, z1 ); at = 0.5 + 0.5 * v1 / hl; tone = h3; hung = hang; young = small; crease = smoothstep( 0.02, 0.16, abs( dot( nb, normalize( cross( a1, ax ) + 1e-4 ) ) ) );
					}
					if ( zb < - 8.0 ) discard;
				} else if ( r2 > 0.80 ) discard;
				n = normalize( S * nb.x + B * nb.y + N * nb.z ); vec3 white = mix( vec3( 0.82, 0.81, 0.765 ), vec3( 0.80, 0.655, 0.640 ), step( 0.45, fract( seed * 3.3 ) ) * tone * smoothstep( 0.45, 1.0, at ) );
				alb = mix( vec3( 0.300, 0.370, 0.150 ), white, smoothstep( 0.02, 0.46, at ) ); alb = mix( alb, vec3( 0.52, 0.60, 0.34 ), young * 0.75 ); alb = mix( alb, vec3( 0.300, 0.190, 0.105 ) * ( 0.7 + 0.7 * tone ), hung * 0.9 ); alb *= ( 0.86 + 0.22 * tone ) * mix( 0.80, 1.0, crease );
				vec3 l1 = vec3( dot( S, L ), dot( B, L ), dot( N, L ) ); float pl = dot( pos, l1 ), far1 = sqrt( max( pl * pl - dot( pos, pos ) + 0.90, 0.0 ) ) - pl; own = exp( - 1.05 * max( far1 - 0.10, 0.0 ) ); open1 = mix( 0.30, 1.0, smoothstep( 0.20, 0.92, length( pos ) ) );
				tr = vec3( 1.10, 1.00, 0.76 ) * mix( 1.0, 0.45, hung ); wrap = 0.10; rim = 1.0 - max( nb.z, 0.0 ); gloss = 0.25; gain = 0.80 * mix( 0.62 / 0.80, 1.0, near1 );
		} else { // ---- a dandelion: three layers of narrow petals, the inner ones on top
			float r = length( c ), a = atan( c.y, c.x ), inside = 0.0, sh = 1.0, one = 0.0; for ( int k = 0; k < 4; k ++ ) { float f = float( k ), R = 0.40 + 0.20 * f, m = 13.0 + 9.0 * f, q = a / 6.2831853 * m + f * 0.37 + seed * 11.0, cf = fract( q ) - 0.5; one = h31( vec3( floor( q - floor( q / m ) * m ), f, seed * 71.0 ) ); float tip = R * ( 0.86 + 0.14 * one ) - 0.030 * abs( cf ) - 0.012 * abs( sin( cf * 15.7 ) ); if ( r < tip && abs( cf ) < 0.47 ) { inside = 1.0; sh = ( 0.60 + 0.40 * smoothstep( tip - 0.24, tip, r ) ) * ( 1.0 - 0.55 * abs( cf ) ) * ( 0.94 + 0.06 * sin( cf * 37.0 ) ); n = normalize( N + ( S * cos( a ) + B * sin( a ) ) * ( 0.75 - 0.95 * r ) + ( B * cos( a ) - S * sin( a ) ) * cf * 0.7 ); break; } }
			if ( inside < 0.5 ) discard; if ( dot( n, V ) < 0.0 ) n = - n; alb = mix( vec3( 0.74, 0.355, 0.012 ), vec3( 0.80, 0.525, 0.026 ), smoothstep( 0.10, 0.55, r ) ) * ( 0.80 + 0.30 * one ) * sh; tr = vec3( 1.05, 0.90, 0.35 ); wrap = 0.14; gloss = 0.3; gain = 0.80;
		}
	} else if ( kind > 4.5 ) { // ---- a stalk
		if ( vHow.w > 0.015 ) discard; n = normalize( N + S * c.x * 1.6 ); alb = mix( vec3( 0.090, 0.128, 0.040 ), vec3( 0.118, 0.160, 0.055 ), c.y ) * ( 0.8 + 0.4 * seed ); tr *= 0.7; wrap = 0.12;
	} else { // ---- a blade of grass, or a leaf of a weed
		float e = c.x, v = c.y, a = abs( e ), w = fwidth( e ), fine = near1 * ( 1.0 - smoothstep( 0.05, 0.16, w ) ), some = near1 * ( 1.0 - smoothstep( 0.25, 0.6, w ) ), rib = exp( - e * e * ( kind > 0.5 ? 60.0 : 140.0 ) ), stripe = cos( e * 34.0 + seed * 6.0 ), face = vHow.z, cut = step( fract( seed * 23.0 ), 0.66 );
		if ( kind > 0.5 ) { float tooth = fract( v * 5.5 + 0.12 * sign( e ) ), lobe = mix( 0.55, 1.0, smoothstep( 0.0, 0.85, tooth ) ) * mix( 1.0, 0.0, smoothstep( 0.86, 1.02, v ) ); if ( near1 > 0.0 && a > mix( 1.0, lobe, near1 ) ) discard; }
		else if ( near1 > 0.0 && cut > 0.5 && v > 1.0 - near1 * ( 0.040 * n31( vec3( e * 2.2 + seed * 50.0, seed * 9.0, 0.5 ) ) + 0.022 * n31( vec3( e * 9.0 + seed * 50.0, seed * 9.0, 4.5 ) ) ) ) discard;
		n = normalize( N + S * ( ( - face * sign( e ) * smoothstep( 0.02, 0.22, a ) * 0.36 ) * near1 + ( face > 0.0 ? 0.17 : 0.07 ) * sin( e * 34.0 + seed * 6.0 ) * fine ) );
		alb *= 1.0 + ( face > 0.0 ? 0.11 : 0.06 ) * stripe * fine; alb = mix( alb, alb * 1.28 + vec3( 0.014, 0.018, 0.008 ), rib * 0.6 * some ); float spot = smoothstep( 0.80, 0.90, n31( vec3( e * 2.2, v * 34.0, seed * 91.0 ) ) ) * step( 0.55, fract( seed * 41.0 ) ); alb = mix( alb, vec3( 0.135, 0.088, 0.036 ), spot * 0.55 * some );
		alb = mix( alb, vec3( 0.330, 0.262, 0.140 ), cut * ( 1.0 - step( 0.5, kind ) ) * smoothstep( 0.925, 0.985, v + 0.075 * ( n31( vec3( e * 5.0 + seed * 70.0, 3.0, 1.0 ) ) - 0.45 ) ) * 0.72 * near1 ); tr *= ( 1.0 - 0.42 * rib * some ) * ( 1.0 - 0.13 * stripe * fine ); tr *= mix( vec3( 1.10, 1.02, 0.80 ), vec3( 0.74, 1.00, 1.20 ), fract( seed * 67.0 ) ); tr += vec3( 0.85, 0.95, 0.60 ) * smoothstep( 0.86, 0.99, a ) * some;
	}
	// ---- light, as in turf.ts, but from every point of it
	float deep = clamp( vHow.x, 0.0, 1.0 ), through = exp( - deep * 1.35 / ( 0.32 + L.y ) ), nl = dot( n, L ); through = mix( through, flecks( vP + cameraPosition, vAlb.w, through ), near1 * step( 0.01, L.y ) ) * own;
	float lit = max( nl, 0.0 ) * 0.86 + wrap, thro = max( - nl, 0.0 ) * 0.92 + 0.05 + rim * rim * 0.60 * max( - dot( V, L ), 0.0 ); vec3 E = vSun * through;
	vec3 o = alb * RECIPROCAL_PI * ( E * ( lit + thro * tr * ( 1.0 - 0.8 * snow ) ) + vSky * vHow.y * open1 * 1.05 ) * gain, H = HALFWAY( L, V );
	float shine = pow( max( dot( n, H ), 0.0 ), mix( 26.0, 70.0, wet ) ) * ( 0.05 + 0.95 * pow( GRAZING( dot( V, H ) ), 5.0 ) ) * mix( 1.0, 3.2, wet ) * smoothstep( 0.10, 0.6, kind > 1.5 ? 1.0 : c.y ) * gloss; o += E * shine * 0.9 + vSky * RECIPROCAL_PI * vHow.y * ( 0.018 + 0.10 * pow( GRAZING( dot( n, V ) ), 5.0 ) ) * ( 1.0 + 1.5 * wet ) * gloss;
	gl_FragColor = vec4( SANE( o * vAir + vCol.rgb ), vCol.a );
}`;

/** Drops of dew and rain: small balls of water on tips and edges. One sees the world through them upside down, the sky below and the lawn above. */
export const DEW_FRAG = /* glsl */ `
#define EM_CORE
#include <common>
${GUARD} ${LENS_PARS} in vec4 vCol; ${CLOSE_PASS('in')}
vec3 world( vec3 r, vec3 sky, vec3 lawn ) { float h = smoothstep( - 0.10, 0.16, r.y ); float s = max( dot( r, uEmSunDir ), 0.0 ), g = 3.5 * pow( s, 6.0 ) + 14.0 * pow( s, 40.0 ); return mix( lawn * ( 1.0 + 2.2 * s * s ), sky * ( mix( 1.25, 0.85, clamp( r.y, 0.0, 1.0 ) ) + g * vHow.x ), h ); }
void main() {
	vec2 c = vUv.xy; float r2 = dot( c, c ); if ( r2 > 1.0 ) discard; float d = length( vP ), z = sqrt( 1.0 - r2 ); vec3 V = - vP / max( d, 1e-4 ), X = normalize( vS ), Y = normalize( cross( V, X ) ), N = X * c.x + Y * c.y + V * z, I = - V, L = uEmSunDir;
	vec3 a = refract( I, N, 0.75 ), q = N - a * 2.0 * dot( N, a ), b = refract( a, - normalize( q ), 1.333 ); if ( dot( b, b ) < 0.5 ) b = a; vec3 m = reflect( I, N ), sky = vSky * RECIPROCAL_PI, lawn = vAlb.rgb * RECIPROCAL_PI * ( vSun * max( L.y, 0.0 ) + vSky ) * 1.4; float F = 0.02 + 0.98 * pow( 1.0 - z, 5.0 );
	vec3 o = world( b, sky, lawn ) * ( 1.0 - F ) * mix( 1.0, 0.55, r2 * r2 ) + world( m, sky, lawn ) * F; o += vSun * ( ( 1.0 - F ) * pow( max( dot( b, L ), 0.0 ), 260.0 ) * 14.0 + F * 4.0 * pow( max( dot( m, L ), 0.0 ), 900.0 ) * 60.0 ) * vHow.x;
	gl_FragColor = vec4( SANE( ( o * vAir + vCol.rgb ) ), vCol.a );
}`;
