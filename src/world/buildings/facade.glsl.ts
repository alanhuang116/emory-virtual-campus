import { USE_NAMES } from './uses.ts';

/**
 * Windows drawn on plain walls, for buildings without a model of their own (tools/buildings/pack/massing.py). A wall says how wide its bays and how high
 * its storeys are; everything else comes from the style. All edges are box-filtered over the pixel, so a facade 500 m away is a calm even tone;
 * near by, the glass sits back in its reveal (parallax), has frames, muntins, sills and the shadow of the opening, and shows the same rooms as real glass.
 */
type RGB = [number, number, number];
interface Style { /** Metres; a negative width is the pier between two windows. */ w: number; h: number; sill: number; reveal: number; panes: [number, number]; /** Width of the frame and of the muntins. */ frame: number; bar: number; /** Casing round the opening. */ trim: number; trimColour: RGB; frameColour: RGB; /** null = an open hole, as in parking decks. */ use: string | null; /** Bays per room. */ room: number; tinted?: number; /** Height of the string course above the ground floor. */ course?: number }
const WHITE: RGB = [0.575, 0.567, 0.545], CREAM: RGB = [0.545, 0.495, 0.405], BRONZE: RGB = [0.05, 0.043, 0.037], ALU: RGB = [0.42, 0.43, 0.44], STONE: RGB = [0.56, 0.5, 0.41];
/** Same order as in massing.py. */
export const STYLES: Style[] = [
  /* house   */ { w: 0.96, h: 1.45, sill: 0.82, reveal: 0.07, panes: [3, 4], frame: 0.055, bar: 0.02, trim: 0.09, trimColour: WHITE, frameColour: WHITE, use: 'house', room: 2 },
  /* flats   */ { w: 1.65, h: 1.45, sill: 0.8, reveal: 0.08, panes: [2, 2], frame: 0.06, bar: 0.045, trim: 0.05, trimColour: STONE, frameColour: WHITE, use: 'bedroom', room: 1, course: 0.14 },
  /* dorm    */ { w: 1.2, h: 1.7, sill: 0.78, reveal: 0.16, panes: [3, 4], frame: 0.06, bar: 0.024, trim: 0.13, trimColour: CREAM, frameColour: CREAM, use: 'bedroom', room: 1, course: 0.2 },
  /* office  */ { w: 1.5, h: 2.05, sill: 0.88, reveal: 0.2, panes: [2, 3], frame: 0.06, bar: 0.035, trim: 0.12, trimColour: STONE, frameColour: BRONZE, use: 'office', room: 1, course: 0.22 },
  /* lab     */ { w: -0.55, h: 1.95, sill: 0.95, reveal: 0.14, panes: [2, 1], frame: 0.06, bar: 0.05, trim: 0, trimColour: STONE, frameColour: ALU, use: 'lab', room: 2, tinted: 0.5, course: 0.2 },
  /* deck    */ { w: -0.55, h: 1.5, sill: 1.1, reveal: 0.35, panes: [1, 1], frame: 0, bar: 0, trim: 0, trimColour: STONE, frameColour: STONE, use: null, room: 1 },
  /* shop    */ { w: -0.7, h: 2.7, sill: 0.45, reveal: 0.16, panes: [3, 1], frame: 0.07, bar: 0.05, trim: 0, trimColour: STONE, frameColour: BRONZE, use: 'lobby', room: 2, course: 0.3 },
  /* hall    */ { w: 1.35, h: 4.1, sill: 1.3, reveal: 0.3, panes: [2, 6], frame: 0.07, bar: 0.03, trim: 0.16, trimColour: STONE, frameColour: BRONZE, use: 'hall', room: 4, course: 0.26 },
  /* shed    */ { w: 1.5, h: 0.8, sill: 2.35, reveal: 0.1, panes: [3, 1], frame: 0.05, bar: 0.03, trim: 0, trimColour: STONE, frameColour: ALU, use: 'corridor', room: 2 },
  /* tower   */ { w: 1.75, h: 1.75, sill: 0.72, reveal: 0.12, panes: [2, 1], frame: 0.06, bar: 0.05, trim: 0, trimColour: STONE, frameColour: BRONZE, use: 'office', room: 1, tinted: 0.35 },
  /* door    */ { w: -0.02, h: 2.98, sill: 0.02, reveal: 0.03, panes: [1, 1], frame: 0, bar: 0, trim: 0, trimColour: STONE, frameColour: BRONZE, use: 'lobby', room: 1 },
];
/** Four vec4 per style: (width, height, sill, reveal) (panes across, panes up, frame, bar) (casing colour, width) (frame colour, use + bays per room / 10; negative = open). */
export const facadeUniform = (): Float32Array => new Float32Array(STYLES.flatMap((s) => [s.w, s.h, s.sill, s.reveal, ...s.panes, s.frame, s.bar, ...s.trimColour, s.trim, ...s.frameColour, s.use === null ? -1 : USE_NAMES.indexOf(s.use) + s.room / 10]));
const LIST = (f: (s: Style) => number) => `float[ ${STYLES.length} ]( ${STYLES.map((s) => f(s).toFixed(2)).join(', ')} )`;

export const FACADE_VARYINGS = 'flat varying vec4 vBFac;\n'; // width of a bay, height of a storey, first row of windows + 4 | rows << 4, style
export const FACADE_PARS = /* glsl */ `
uniform vec4 uBFacade[ ${STYLES.length * 4} ]; const float bTinted[ ${STYLES.length} ] = ${LIST((s) => s.tinted ?? 0)}, bCourse[ ${STYLES.length} ] = ${LIST((s) => s.course ?? 0)};
float bWin = 0.0, bVoid = 0.0, bRun = 0.5; // share of the pixel that is glass, that is an open hole

/** Share of a pixel of width fw at x that is covered by stripes [a, a + w) repeating every p. */
float bStripe( float x, float fw, float p, float a, float w ) { vec2 e = ( x + vec2( 0.5, - 0.5 ) * fw - a ) / p, i = floor( e ); i = i * w + min( ( e - i ) * p, w ); return ( i.x - i.y ) / fw; }

/** Share of that pixel between a and b. */
float bBand( float x, float fw, float a, float b ) { return clamp( ( min( x + 0.5 * fw, b ) - max( x - 0.5 * fw, a ) ) / fw, 0.0, 1.0 ); }

/** even: the wall is rendered, cast or painted and gets the fine joints that divide such walls. */
void bFacade( inout vec3 col, inout float rough, inout float metal, inout vec3 n, vec3 T, vec3 nW, bool even ) {
	int k0 = int( vBFac.w + 0.5 ), s = k0 * 4; vec4 A = uBFacade[ s ], B = uBFacade[ s + 1 ], C = uBFacade[ s + 2 ], D = uBFacade[ s + 3 ];
	float bay = vBFac.x, st = vBFac.y, first = mod( vBFac.z, 16.0 ) - 4.0, rows = floor( vBFac.z / 16.0 ), low = first * st, w = A.x > 0.0 ? min( A.x, bay - 0.5 ) : bay + A.x, h = min( A.y, st - A.z - 0.3 ), hw = rows > 14.5 ? 1e3 : low + rows * st, course = bCourse[ k0 ];
	vec2 fw = max( fwidth( vBUv.xy ), 1e-4 ), p = vec2( mod( vBUv.x + 4.0, 64.0 ) - 4.0, vBUv.y ), o = vec2( ( bay - w ) * 0.5, A.z );
	vec3 up = cross( n, T );
	if ( course > 0.0 ) {   // a course of stone above the ground floor with its shadow, joints between the bays and at the heads of the windows
		float y = vBUv.y - st - 0.06; if ( even ) col *= 1.0 - 0.34 * max( bStripe( p.x, fw.x, bay, -0.006, 0.012 ), bStripe( p.y, fw.y, st, o.y + h + 1.2 * C.w, 0.012 ) );
		float band = bBand( y, fw.y, - course, 0.0 ), edge = bBand( y, fw.y, - 0.025, 0.0 ); col = mix( col, C.rgb * ( 0.92 + 0.16 * vBEm.z ), band ); rough = mix( rough, 0.62, band ); bAO *= 1.0 - 0.4 * bBand( y, fw.y, - course - 0.05, - course );
		#if NUM_DIR_LIGHTS > 0
			vec3 l0 = directionalLights[ 0 ].direction; bSun *= 1.0 - bBand( y, fw.y, - course - 0.045 * min( max( dot( l0, up ), 0.0 ) / max( dot( l0, n ), 0.08 ), 6.0 ), - course ); n = normalize( n + up * 0.5 * edge );
		#endif
	}
	float range = clamp( ( p.y - low ) / fw.y + 0.5, 0.0, 1.0 ) * clamp( ( hw - p.y ) / fw.y + 0.5, 0.0, 1.0 ), cover = bStripe( p.x, fw.x, bay, o.x, w ) * bStripe( p.y, fw.y, st, o.y, h ) * range;
	if ( C.w > 0.0 ) { float t = bStripe( p.x, fw.x, bay, o.x - C.w, w + 2.0 * C.w ) * bStripe( p.y, fw.y, st, o.y - C.w * 1.2, h + 2.2 * C.w ) * range - cover; col = mix( col, C.rgb * ( 0.9 + 0.2 * vBEm.z ), clamp( t, 0.0, 1.0 ) ); rough = mix( rough, 0.6, t ); }
	vec2 cell = floor( p / vec2( bay, st ) ), f = p - cell * vec2( bay, st ) - o;
	if ( range > 0.5 && f.y < 0.0 && A.z > 0.3 ) {   // what the rain washes off the sill runs down below it, most at both ends
		float len = 0.35 + 0.9 * fract( cell.x * 0.37 + cell.y * 0.71 + vBEm.z ), end = min( abs( f.x + 0.02 ), abs( f.x - w - 0.02 ) ), r = ( 0.35 + 0.65 * smoothstep( 0.16, 0.0, end ) ) * smoothstep( - 0.12, 0.04, min( f.x, w - f.x ) );
		col *= 1.0 - vec3( 0.17, 0.18, 0.195 ) * r * smoothstep( - len, - 0.04, f.y + C.w * 1.2 ) * ( 0.3 + 0.9 * smoothstep( 0.25, 0.75, bRun ) );
	}
	if ( cover < 0.004 ) return;
	vec3 V = normalize( vViewPosition ); vec2 size = vec2( w, h );
	float vis = clamp( 1.7 - 4.5 * max( fw.x / w, fw.y / h ), 0.0, 1.0 ); vec2 g = f - vec2( dot( V, T ), dot( V, up ) ) / max( dot( V, n ), 0.2 ) * A.w * vis;
	// the reveal that parallax uncovers, frame, muntins
	vec2 e = min( g, size - g ), q = clamp( e / fw + 0.5, 0.0, 1.0 ); float glass = mix( 1.0, q.x * q.y, vis ), frame = 1.0 - clamp( ( e.x - B.z ) / fw.x + 0.5, 0.0, 1.0 ) * clamp( ( e.y - B.z ) / fw.y + 0.5, 0.0, 1.0 );
	vec2 pane = size / B.xy, m = abs( mod( g + 0.5 * pane, pane ) - 0.5 * pane ), bar = clamp( ( B.w * 0.5 - m ) / fw + 0.5, 0.0, 1.0 ) * min( vec2( 1.0 ), B.w / fw ); vec2 open = ( 1.0 - 2.0 * B.z / size ) * ( 1.0 - ( B.xy - 1.0 ) * B.w / size );
	frame = mix( 1.0 - open.x * open.y, max( frame, max( bar.x, bar.y ) ), vis );
	#if NUM_DIR_LIGHTS > 0
		vec3 l = directionalLights[ 0 ].direction; vec2 c = g + vec2( dot( l, T ), dot( l, up ) ) / max( dot( l, n ), 0.08 ) * A.w; c = clamp( min( c, size - c ) / ( fw + 0.02 ) + 0.5, 0.0, 1.0 ); bSun *= mix( 1.0, c.x * c.y, cover * glass * vis );
	#endif
	float reveal = cover * ( 1.0 - glass ); vec3 jamb = col * ( g.y > h ? 0.45 : g.y < 0.0 ? 0.95 : 0.7 );
	if ( D.w < 0.0 ) { bVoid = cover * glass; col = mix( mix( col, jamb, reveal ), vec3( 0.012 ), bVoid ); return; }
	bWin = cover * glass * ( 1.0 - frame ); col = mix( mix( col, jamb, reveal ), D.rgb, cover * glass * frame ); rough = mix( rough, 0.45, cover * frame );
	float use = floor( D.w ), per = floor( fract( D.w ) * 10.0 + 0.5 ), k = floor( cell.x / per ), wallId = floor( ( vBUv.x + 4.0 ) / 64.0 ); vec2 pc = floor( g / pane );
	vec4 hs = bCorner( vec4( wallId * 3.7 + cell.x * 4.0 + pc.x, wallId * 7.3 + k, wallId + cell.x * 1.7, 0.0 ), vec4( cell.y * 5.0 + pc.y, cell.y * 3.1 + vBFac.w, cell.y * 9.1, 0.0 ) ); float t1 = hs.x, t2 = fract( t1 * 57.31 ); vec2 local = fract( g / pane ) - 0.5;
	n = normalize( n + ( T * ( ( t1 - 0.5 ) * 0.012 + local.x * ( t2 - 0.4 ) * 0.014 ) + up * ( ( t2 - 0.5 ) * 0.012 + local.y * ( t1 - 0.4 ) * 0.014 ) ) * bWin );
	vec3 dust = vec3( 0.022, 0.021, 0.019 ) * ( 1.0 + 2.2 * smoothstep( - 0.15, - 0.5, local.y ) * ( 0.4 + t2 ) ); col = mix( col, dust, bWin ); rough = mix( rough, 0.05, bWin ); metal *= 1.0 - cover;
	float tinted = bTinted[ k0 ]; gF0 = 0.085 + 0.08 * tinted; gClear = mix( gClear, vec3( 0.34, 0.38, 0.39 ), tinted );
	gUv = vec4( p.x - ( k + 0.5 ) * per * bay, p.y - cell.y * st, max( st - 0.4, 2.3 ), o.y + h ); gRoom = vec2( per * bay, pc.x + 4.0 * pc.y ); gT = normalize( vec3( nW.z, 0.0, - nW.x ) );
	gEm = vec4( 0.0, use, floor( hs.y * 255.0 ), floor( hs.z * 255.0 ) );
}
`;
/** In lights_fragment_maps, in place of the core's mix of sky and bounce. */
export const FACADE_MIRROR = 'vec3 bSky = iblRadiance; iblRadiance = mix( emBounceRadiance( emWorldPos, emVisC ), iblRadiance, emOcc ); if ( bWin > 0.0 ) iblRadiance = mix( iblRadiance, bMirror( bSky, emR, emWorldPos, emGeoN, emVisC ), bWin );';
/** At aomap_fragment, when all light has been gathered. */
export const FACADE_END = /* glsl */ `
	if ( bWin > 0.0 ) {
		vec3 gV = normalize( emWorldPos - cameraPosition ); float gF = gF0 + ( 1.0 - gF0 ) * pow( 1.0 - clamp( - dot( gV, emN ), 0.0, 1.0 ), 4.3 );
		vec3 gE = directLight.color * max( dot( emGeoN, uEmSunDir ), 0.0 ) + irradiance;
		reflectedLight.indirectSpecular = mix( reflectedLight.indirectSpecular, radiance * gF, bWin ); totalEmissiveRadiance += bInside( gV, emGeoN, gE ) * ( ( 1.0 - gF ) * bWin );
	}
	if ( bVoid > 0.0 ) { reflectedLight.indirectSpecular *= 1.0 - bVoid; totalEmissiveRadiance += bVoid * ( irradiance * 0.012 + vec3( 0.05, 0.053, 0.05 ) * uEmNight ); }
`;
