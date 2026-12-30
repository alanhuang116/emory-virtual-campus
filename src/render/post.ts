import * as THREE from 'three';
import type { QualitySettings } from '../core/types.ts';
import { colorTarget, compileAhead, Passes, passMaterial } from '../sky/pass.ts';
import { sway, SWAY_GLSL } from '../world/vegetation/sway.ts';
import { EM_SHARED, G } from './globals.ts';
import { AIR, LampAir } from './lamps.ts';
import { rehearsal } from './share.ts';

/**
 * From linear HDR to the screen in as few full-resolution passes as possible (bandwidth is what hurts integrated graphics):
 *
 *   scene (jittered, often smaller than the screen) → ambient occlusion at half size → temporal resolve (anti-aliasing, enlarges to the size of the screen, denoises the occlusion, steadies foliage)
 *   → glow in three small passes → one final pass: sharpen, glow, exposure, white balance, film curve, grade, dither.
 *
 * `LEAN` (mini, low, medium): what is kept of a frame has 4 bytes a pixel
 * instead of 8 (ten bits a channel, square root of a compressed colour), the occlusion is worked out in every second frame, and the eyes look at the scene less often. Mini (without `DEEP`) has no occlusion, keeps a frame as small as it was drawn and looks at five pixels instead of nine.
 *
 * Numbers go to the shaders as one array for each pass: every single uniform would be a call of its own.
 *
 * Things that are drawn without depth and move fast (rain, snow) should lower the target's alpha by their own opacity
 * (`blendSrcAlpha: Zero, blendDstAlpha: OneMinusSrcAlpha`); the temporal pass then trusts the new frame there and leaves no trails.
 * Plants write 1 + how far the wind moves them (metres): the temporal pass follows every leaf with the same function that moves it, so crowns stay crisp in wind.
 */

/** Filled by the sky system every frame. While `exposure` is 0 nobody meters the light and `PostChain.exposure` applies. */
export const daylight = {
  /** Scale from scene radiance to the film curve. */
  exposure: 0,
  /** Mean brightness the picture should settle at (after exposure) before eye adaptation starts to act. */
  key: 0.13,
  /** How far the eyes may open in dark places, how much of the way they go (1: shade looks as bright as sunshine), and how bright a view full of sky may become. */
  reach: 4, follow: 0.8, skyKey: 0.70, /** 0 by day, 1 at night. */ night: 0,
  /** White balance multipliers; `shade` is the balance for places without sun, which a view mostly in shade moves towards, as a camera would. */
  balance: new THREE.Color(1, 1, 1), shade: new THREE.Color(1, 1, 1),
  /** Eyes see less colour at night. */
  saturation: 1,
  /** Brightness of lightning at this moment: the meter looks away, and the temporal filter forgets faster. */
  flash: 0,
  /** Light shafts: direction to the sun, their colour (already scaled), 0 = off. */
  sunDir: new THREE.Vector3(0, 1, 0), shaftColor: new THREE.Color(0, 0, 0), shafts: 0,
};

const COMMON = /* glsl */ `
uniform sampler2D tDepth; uniform highp vec4 uV[ N_V ];
#define uSize uV[ 0 ] // internal size in use (w, h) and 1 / allocated size
#define uProj uV[ 1 ] // 1/P00, 1/P11, P20, P21
#define uZ uV[ 2 ].xy // depth → 1/distance
float farness( ivec2 p ) { return texelFetch( tDepth, clamp( p, ivec2( 0 ), ivec2( uSize.xy ) - 1 ), 0 ).r; }
float dist( ivec2 p ) { return 1.0 / max( farness( p ) * uZ.x + uZ.y, 1e-6 ); }
vec3 viewPos( vec2 px, float d ) { return vec3( ( px / uSize.xy * 2.0 - 1.0 + uProj.zw ) * uProj.xy, - 1.0 ) * d; }
float ign( vec2 p ) { return fract( 52.9829189 * fract( dot( p, vec2( 0.06711056, 0.00583715 ) ) ) ); }
`;

/** For passes of others that look at the depth of a frame: the first three of `uV` as they are given to `Over.draw`. */
export { COMMON as DEPTH_GLSL };
/** Something that is drawn over the finished picture, with the depth of the same frame. */
export interface Over { draw(passes: Passes, o: { depth: THREE.Texture; /** The same picture before its grading; what share of it is used. */ color: THREE.Texture; used: readonly [number, number]; /** `uV` for DEPTH_GLSL. */ lens: Float32Array; camera: THREE.PerspectiveCamera; w: number; h: number; /** Its colours are pressed into 0 … 1. */ lean: boolean; exposure: number; /** The depth where there is nothing. */ far: number; /** What the last pass does to a colour, for LOOK_GLSL and GRADE_GLSL: its numbers and what the eyes have come to. */ look: { uF: Float32Array; tEye: THREE.Texture } }): void }

/** Distances at half size, for the occlusion: it looks at many places, and small pictures are quick to look at. A number of 16 bits (below zero for grass and leaves) and what it leaves out. */
const NEAR_FRAG = /* glsl */ `#define N_V 4
${COMMON} uniform sampler2D tColor;
void main() { ivec2 p = ivec2( gl_FragCoord.xy ) * 2; float d = min( dist( p ), 6e4 ), a = unpackHalf2x16( packHalf2x16( vec2( d ) ) ).x; outColor = vec4( texelFetch( tColor, p, 0 ).a > 1.0005 ? - a : a, d - a, 0.0, 1.0 ); }`;
/**
 * How much of the sky a place sees past what stands within a metre or so: in a few planes through the line of sight, turned a little further from pixel to pixel and from frame to frame, the highest thing on either side
 * (after Jimenez and others, Practical Real-Time Strategies for Accurate Indirect Occlusion, 2016). People, hedges, benches and kerbs get their ground this way. The light comes from above, so every surface looks half way up; and
 * grass and leaves take nothing away within a hand's breadth: lawns have their own shade already.
 */
const AO_FRAG = /* glsl */ `uniform sampler2D tNear; uniform highp vec4 uV[ 4 ];
#define uSize ( uV[ 0 ].xy * 0.5 )
#define uProj uV[ 1 ]
vec2 near( ivec2 p ) { vec2 d = texelFetch( tNear, clamp( p, ivec2( 0 ), ivec2( uSize ) - 1 ), 0 ).rg; return vec2( abs( d.r ) + d.g, d.r < 0.0 ? 0.11 : 0.015 ); }
float dist( ivec2 p ) { return near( p ).x; }
vec3 viewPos( vec2 px, float d ) { return vec3( ( px / uSize * 2.0 - 1.0 + uProj.zw ) * uProj.xy, - 1.0 ) * d; }
float ign( vec2 p ) { return fract( 52.9829189 * fract( dot( p, vec2( 0.06711056, 0.00583715 ) ) ) ); }
#define uRadius uV[ 3 ].x
#define uPixels uV[ 3 ].y
#define uPhase uV[ 3 ].z
#define uPlanes int( uV[ 3 ].w )
#define uUp vec3( 0.0, uV[ 2 ].zw ) // the way up, seen from the lens, which never tilts sideways
#define STEPS 2
/** From P to what is seen at p, lowered a little. */
vec3 towards( ivec2 p, vec3 P ) { vec2 d = near( p ); vec3 v = viewPos( vec2( p ) + 0.5, d.x ) - P; return v - uUp * clamp( dot( v, uUp ), 0.0, d.y ); }
/** Light between two horizons, h.x on one side and h.y on the other, for a surface that looks along g; all of them angles from the line of sight. */
float open( vec2 h, float g, vec2 e ) { return dot( vec2( e.x ) + 2.0 * h * e.y - cos( 2.0 * h - g ), vec2( 0.25 ) ); }
void main() {
	ivec2 p = ivec2( gl_FragCoord.xy ); float d = dist( p ); if ( d > 160.0 ) { outColor = vec4( 1.0, min( d, 6e4 ), 0.0, 1.0 ); return; }
	vec3 P = viewPos( vec2( p ) + 0.5, d ), V = normalize( - P ); float l = dist( p - ivec2( 1, 0 ) ), r = dist( p + ivec2( 1, 0 ) ), b = dist( p - ivec2( 0, 1 ) ), t = dist( p + ivec2( 0, 1 ) );
	vec3 dx = abs( l - d ) < abs( r - d ) ? P - viewPos( vec2( p ) + vec2( - 0.5, 0.5 ), l ) : viewPos( vec2( p ) + vec2( 1.5, 0.5 ), r ) - P, dy = abs( b - d ) < abs( t - d ) ? P - viewPos( vec2( p ) + vec2( 0.5, - 0.5 ), b ) : viewPos( vec2( p ) + vec2( 0.5, 1.5 ), t ) - P;
	vec3 N = normalize( cross( dx, dy ) ), n = normalize( N + uUp * 0.95 ); float rad = clamp( uRadius * uPixels / d, 2.0, 45.0 ), R = rad * d / uPixels, turn = fract( ign( gl_FragCoord.xy ) + uPhase ), far = fract( ign( gl_FragCoord.yx + 17.0 ) + uPhase * 5.0 ), sum = 0.0, all = 0.0;
	for ( int i = 0; i < uPlanes; i ++ ) {
		float a = ( turn + float( i ) ) * 3.14159265 / float( uPlanes ); vec2 w = vec2( cos( a ), sin( a ) ); vec3 D = vec3( w, 0.0 ), T = normalize( D - V * dot( D, V ) ), X = cross( T, V ), m = n - X * dot( n, X );
		float k = max( length( m ), 1e-4 ), g = atan( dot( m, T ), dot( m, V ) ), own = atan( dot( N, T ), dot( N, V ) ); vec2 turned = vec2( cos( g ), sin( g ) ), edge = vec2( min( own, g ) + 1.5708, max( own, g ) - 1.5708 ), low = cos( edge ), h = low; // the surface itself is the lowest horizon
		for ( int e = 0; e < STEPS; e ++ ) {
			float o = ( float( e ) + far ) / float( STEPS ); ivec2 u = ivec2( round( w * ( 1.0 + rad * o * o ) ) ), A = p + u, B = p - u;
			vec3 v = towards( A, P ), q = towards( B, P ); vec2 L = max( vec2( length( v ), length( q ) ), vec2( 1e-4 ) ), c = vec2( dot( v, V ), dot( q, V ) ) / L - 0.03, s = vec2( dot( v, N ), dot( q, N ) ) / L;
			h = max( h, mix( c, low, clamp( max( L * L / ( R * R ), 1.3 - 12.0 * s ), 0.0, 1.0 ) ) ); // whole pixels lie a little beside the line: what hardly stands out of the surface is the surface itself
		}
		h = acos( clamp( h, - 1.0, 1.0 ) ); sum += k * open( vec2( min( h.x, edge.x ), max( - h.y, edge.y ) ), g, turned ); all += k * open( edge, g, turned );
	}
	outColor = vec4( mix( clamp( sum / max( all, 1e-4 ), 0.0, 1.0 ), 1.0, smoothstep( 90.0, 160.0, d ) ), d, 0.0, 1.0 );
}`;
const AO_BLUR_FRAG = /* glsl */ `uniform sampler2D tAo; uniform vec4 uV[ 4 ];
#define uSize uV[ 0 ]
void main() {
	ivec2 p = ivec2( gl_FragCoord.xy ), m = ivec2( uSize.xy * 0.5 ) - 1; vec2 c = texelFetch( tAo, p, 0 ).rg; float s = 0.0, w = 0.0;
	for ( int y = - 1; y <= 2; y ++ ) for ( int x = - 1; x <= 2; x ++ ) { vec2 a = texelFetch( tAo, clamp( p + ivec2( x, y ), ivec2( 0 ), m ), 0 ).rg; float k = max( 0.0, 1.0 - abs( a.g - c.g ) / ( 0.05 + 0.03 * c.g ) ) + 1e-4; s += a.r * k; w += k; }
	outColor = vec4( s / w, c.g, 0.0, 1.0 );
}`;

const RESOLVE_FRAG = /* glsl */ `#define N_V 21
${COMMON}
#define uAo uV[ 2 ].z
#define uBlend uV[ 2 ].w
#define uPrev uV[ 3 ] // how much of what is bright here is lit by the sun; 1: the occlusion is that of the last frame (at mini, where there is none: size of the last frame); 0: there was no last frame, 1 … 2: how fast the visitor walks; -1 or 1: which way depth grows towards the lens
#define uTimeBefore uV[ 4 ].x
#define uGrain uV[ 4 ].y
#define uShift uV[ 4 ].zw // by how many pixels this frame was drawn beside its place
#define uReproj mat4( uV[ 5 ], uV[ 6 ], uV[ 7 ], uV[ 8 ] )
#define uWorld mat4( uV[ 9 ], uV[ 10 ], uV[ 11 ], uV[ 12 ] )
#define uBefore mat4( uV[ 13 ], uV[ 14 ], uV[ 15 ], uV[ 16 ] )
#define uCarry mat4( uV[ 17 ], uV[ 18 ], uV[ 19 ], uV[ 20 ] )
${EM_SHARED} ${SWAY_GLSL}
uniform sampler2D tColor, tHist, tAo; flat in float vExposure;
vec3 toY( vec3 c ) { return vec3( dot( c, vec3( 0.25, 0.5, 0.25 ) ), c.r * 0.5 - c.b * 0.5, dot( c, vec3( - 0.25, 0.5, - 0.25 ) ) ); }
vec3 fromY( vec3 c ) { return vec3( c.x + c.y - c.z, c.x + c.z, c.x - c.y - c.z ); }
/** Exposed and pressed into 0 … 1, and back. What is kept of a frame is linear light, or, in ten bits, the square root of the pressed colour. */
vec3 squash( vec3 c ) { c *= vExposure; return c / ( 1.0 + max( c.r, max( c.g, c.b ) ) ); }
vec3 expand( vec3 c ) { return c / ( vExposure * max( 1.0 - max( c.r, max( c.g, c.b ) ), 2e-3 ) ); }
#ifdef LEAN
	#define KEEP( c ) sqrt( c ) + ( ign( gl_FragCoord.xy + uGrain ) - 0.5 ) / 1023.0
	#define KEPT( c ) ( c ) * ( c )
#else
	#define KEEP( c ) expand( c )
	#define KEPT( c ) squash( c )
#endif
#if defined( LEAN ) && ! defined( DEEP )
	#define KEPT_SIZE uSize.xy // the smallest devices keep a frame as small as they draw it, and the final pass enlarges: every look at a picture counts there
	#define WAS_SIZE uPrev.xy
	#define WHOLE true
	#define AROUND 4
	#define LOOSE 2.0 // how far, in standard deviations, the history may differ from the pixels round about while the picture stands still; five of them say less than nine
	#define NEXT( i ) ( i < 2 ? ivec2( i * 2 - 1, 0 ) : ivec2( 0, i * 2 - 5 ) )
#else
	#define KEPT_SIZE ( 1.0 / uSize.zw ) // everybody else keeps it as large as it is shown
	#define WAS_SIZE ( 1.0 / uSize.zw )
	#define WHOLE ( uSize.x * uSize.z > 0.99 ) // is it drawn as large as it is kept?
	#define AROUND 8
	#define LOOSE ( WHOLE ? 1.35 : 1.7 ) // the spline sees less of a spread than nine equal shares
	#define NEXT( i ) ( i < 4 ? ivec2( i & 1, i >> 1 ) * 2 - 1 : ( i < 6 ? ivec2( i * 2 - 9, 0 ) : ivec2( 0, i * 2 - 13 ) ) )
#endif
/** Catmull–Rom from five bilinear taps: keeps the history sharp. */
vec3 history( vec2 uv ) {
	vec2 p = uv * WAS_SIZE, c = floor( p - 0.5 ) + 0.5, f = p - c, w0 = f * ( - 0.5 + f * ( 1.0 - 0.5 * f ) ), w1 = 1.0 + f * f * ( - 2.5 + 1.5 * f ), w2 = f * ( 0.5 + f * ( 2.0 - 1.5 * f ) ), w3 = f * f * ( - 0.5 + 0.5 * f ), w = w1 + w2, o = w2 / w; vec2 t = uSize.zw, m = ( WAS_SIZE - 0.5 ) * t;
	vec2 a = ( c - 1.0 ) * t, b = min( ( c + o ) * t, m ), d = min( ( c + 2.0 ) * t, m ); a = max( a, 0.5 * t );
	vec4 s = vec4( textureLod( tHist, vec2( b.x, a.y ), 0.0 ).rgb, 1.0 ) * w.x * w0.y + vec4( textureLod( tHist, vec2( a.x, b.y ), 0.0 ).rgb, 1.0 ) * w0.x * w.y + vec4( textureLod( tHist, b, 0.0 ).rgb, 1.0 ) * w.x * w.y + vec4( textureLod( tHist, vec2( d.x, b.y ), 0.0 ).rgb, 1.0 ) * w3.x * w.y + vec4( textureLod( tHist, vec2( b.x, d.y ), 0.0 ).rgb, 1.0 ) * w.x * w3.y;
	return max( s.rgb / s.a, vec3( 0.0 ) );
}
#define FRAME( at ) squash( textureLod( tColor, clamp( at, vec2( 0.5 ), uSize.xy - 0.5 ) * uSize.zw, 0.0 ).rgb * ao ) // this frame alone, smoothly enlarged
void main() {
	// The scene may be drawn smaller than it is shown. As every frame lies a little beside the last one, each pixel of the screen finds a sample of its own in one frame or the other: what lies outside of it hardly counts.
	vec2 to = gl_FragCoord.xy / KEPT_SIZE, at0 = to * uSize.xy - uShift, off = clamp( 3.0 - 4.0 * abs( fract( at0 ) - 0.5 ) * KEPT_SIZE / uSize.xy, 0.1, 1.0 );
	ivec2 hi = ivec2( uSize.xy ) - 1, p = clamp( ivec2( floor( at0 ) ), ivec2( 0 ), hi ); vec4 mid = texelFetch( tColor, p, 0 ); float dm = farness( p );
	#if defined( LEAN ) && ! defined( DEEP )
		#define ao 1.0
		#define DOUBT 0.0
	#else
	float ao = 1.0;
	#define DOUBT ( 0.02 + 0.6 * ( 1.0 - ao ) ) // the occlusion looks along other lines in every frame: as far as that goes, what is kept may differ from this frame, or the pattern of the lines stays on plain walls
	float D = 1.0 / max( dm * uZ.x + uZ.y, 1e-6 );
	if ( uAo > 0.0 && D < 160.0 ) {
		vec2 h = ( vec2( p ) + 0.5 ) * 0.5; float d = D; if ( uPrev.y > 0.5 ) { vec4 z = uReproj * vec4( h * 4.0 / uSize.xy - 1.0, dm, 1.0 ); h = ( z.xy / z.w * 0.25 + 0.25 ) * uSize.xy; d = z.w * D; } // it was made for the last frame: where was this place then?
		vec2 a = textureLod( tAo, h / vec2( textureSize( tAo, 0 ) ), 0.0 ).rg; ao = a.r;
		if ( abs( a.g - d ) > 0.05 * d ) { // on an edge: only what lies at the same distance counts
			h -= 0.25; ivec2 b = ivec2( floor( h ) ), m = ivec2( uSize.xy * 0.5 ) - 1; vec2 f = h - vec2( b ); float s = 0.0, w = 0.0;
			for ( int i = 0; i < 4; i ++ ) { ivec2 o = ivec2( i & 1, i >> 1 ); vec2 a = texelFetch( tAo, clamp( b + o, ivec2( 0 ), m ), 0 ).rg, k = mix( 1.0 - f, f, vec2( o ) ); float q = k.x * k.y / ( 0.02 + abs( a.g - d ) / d ); s += a.r * q; w += q; }
			ao = s / max( w, 1e-5 );
		}
		// Occlusion hides skylight, not sunlight: surfaces that are bright in this exposure are mostly lit by the sun.
		float L = dot( mid.rgb, vec3( 0.2126, 0.7152, 0.0722 ) ) * vExposure; ao = max( 0.15, mix( 1.0, min( 1.0, ao + 0.02 + 0.1 * clamp( mid.a * 200.0 - 200.0, 0.0, 1.0 ) ), uAo * ( 1.0 - uPrev.x * smoothstep( 0.12, 0.6, L ) ) ) ); // plants shade themselves in their own way already
	}
	#endif
	mid.rgb = squash( mid.rgb * ao );
	#if defined( LEAN ) && ! defined( DEEP )
		#define SHARE( o ) 0.2
	#else
		// All nine count the same at full size. In a smaller frame they count by their distance from this pixel of the screen (a quadratic spline), or the coarse pixels would show in everything that moves.
		vec2 lie = fract( at0 ) - 0.5, near = 0.75 - lie * lie, less = 0.5 * ( 0.5 - lie ) * ( 0.5 - lie ), more = 0.5 * ( 0.5 + lie ) * ( 0.5 + lie ); if ( WHOLE ) near = less = more = vec2( 1.0 / 3.0 );
		#define SIDE( o, a ) ( ( o ) < 0 ? less.a : ( o ) > 0 ? more.a : near.a )
		#define SHARE( o ) ( SIDE( ( o ).x, x ) * SIDE( ( o ).y, y ) )
	#endif
	vec3 c = toY( mid.rgb ), m1 = c * SHARE( ivec2( 0 ) ), m2 = c * m1; ivec2 best = p; float bd = dm, sw = mid.a; vec2 rise = vec2( 0.0 ); // which way it gets brighter
	for ( int i = 0; i < AROUND; i ++ ) { ivec2 next = NEXT( i ), q = clamp( p + next, ivec2( 0 ), hi ); vec4 t = texelFetch( tColor, q, 0 ); vec3 s = toY( squash( t.rgb * ao ) ), part = s * SHARE( next ); m1 += part; m2 += s * part; if ( i < 4 ) { rise += s.x * vec2( next ); float e = texelFetch( tDepth, q, 0 ).r; if ( ( e - bd ) * uPrev.w > 0.0 ) { bd = e; best = q; sw = t.a; } } }
	vec3 sd = sqrt( max( m2 - m1 * m1, vec3( 0.0 ) ) );
	vec2 bu = ( vec2( best ) + 0.5 ) / uSize.xy; vec4 r = uReproj * vec4( bu * 2.0 - 1.0, bd, 1.0 );
	sw -= 1.0; float limbs = 0.0; vec4 g = uWorld * vec4( bu * 2.0 - 1.0, bd, 1.0 ); vec3 at = g.xyz / g.w, box = abs( ( uEmCarried * vec4( at, 1.0 ) ).xyz );
	if ( sw > 0.0005 ) r -= uBefore * vec4( sw * ( emSway( at, uEmTime ) - emSway( at, uTimeBefore ) ) * g.w, 0.0 );
	else if ( max( box.x, max( box.y, box.z ) ) < 1.0 ) { r = uBefore * ( uCarry * g ); limbs = uPrev.z - 1.0; } // what travels with the lens was there before, too, but for arms and legs
	vec2 uv = to + ( r.xy / r.w * 0.5 + 0.5 - bu );
	float move = length( ( uv - to ) * KEPT_SIZE ), calm = sw > 0.0005 ? clamp( sd.x * 5.0 - 0.25, 0.0, 1.0 ) * clamp( 1.0 - move, 0.0, 1.0 ) : 0.0; // leaves against the sky, in a picture that stands still: trust the past, or they flicker
	float k = uBlend * mix( 0.75, 1.6, clamp( move * 0.25, 0.0, 1.0 ) ) * off.x * off.y * ( 1.0 - 0.65 * calm ); k = max( k, smoothstep( 0.004, 0.07, 1.0 - mid.a ) * 0.92 );
	if ( uPrev.z < 0.5 || any( lessThan( uv, vec2( 0.0 ) ) ) || any( greaterThan( uv, vec2( 1.0 ) ) ) ) { if ( ! WHOLE ) mid.rgb = FRAME( at0 ); outColor = vec4( KEEP( mid.rgb ), 1.0 ); return; }
	vec3 old = history( uv ), h = toY( KEPT( old ) ), e = sd * mix( LOOSE * ( 1.0 + 0.4 * calm ), 1.0, clamp( move * 0.5, 0.0, 1.0 ) ) + abs( m1 ) * DOUBT + 1e-5, q = ( h - m1 ) / e; float o = max( abs( q.x ), max( abs( q.y ), abs( q.z ) ) ); if ( o > 1.0 ) h = m1 + ( h - m1 ) / o;
	float away = WHOLE ? 0.0 : clamp( o - 1.2, 0.0, 1.0 );
	if ( max( away, limbs ) > 0.0 ) { // nothing of the past fits, somebody walks by: this frame has to do, smoothed along the edge that runs through here (after Lottes, FXAA)
		vec2 d = vec2( rise.y, - rise.x ); d = clamp( d / ( min( abs( d.x ), abs( d.y ) ) + max( m1.x * 0.12, 0.004 ) ), - 6.0, 6.0 ); vec3 a = toY( FRAME( at0 - d / 6.0 ) + FRAME( at0 + d / 6.0 ) ) * 0.5, b = a * 0.5 + toY( FRAME( at0 - d * 0.5 ) + FRAME( at0 + d * 0.5 ) ) * 0.25;
		if ( abs( b.x - m1.x ) > sd.x * 1.5 ) b = a; c = mix( c, mix( b, m1, 0.25 ), max( away, limbs ) ); k = max( k, max( away * 0.7, limbs * 0.5 ) );
	}
	outColor = vec4( KEEP( max( fromY( mix( h, c, clamp( k, 0.0, 1.0 ) ) ), vec3( 0.0 ) ) ), 1.0 );
}`;

const GLOW = /* glsl */ `uniform sampler2D tSrc; uniform vec4 uB[ 2 ];
#define uTo uB[ 0 ] // 1 / target size; brightest value that is let through, or the share of the middle; 1: the picture is kept in ten bits
#define uFrom uB[ 1 ] // for the brightness round about nothing counts for more than x; distance between the looks zw
`;
/**
 * Light that spreads in the lens, in three passes: an eighth of the size (16 looks, every pixel counts), wide and soft across at a sixteenth, then up and down, with the eighth as its bright middle.
 * The fourth channel goes along without that middle: how bright it is round about, where a lamp by itself hardly counts. The final pass asks for it by night.
 */
const GLEAM_FRAG = /* glsl */ `${GLOW}
void main() {
	vec4 s = vec4( 0.0 ); vec2 u = gl_FragCoord.xy * uTo.xy;
	for ( int i = 0; i < 16; i ++ ) { vec3 c = textureLod( tSrc, u + ( vec2( i & 3, i >> 2 ) * 2.0 - 3.0 ) * uFrom.zw, 0.0 ).rgb; if ( uTo.w > 0.5 ) { c *= c; c /= max( 1.0 - max( c.r, max( c.g, c.b ) ), 2e-3 ); } s += vec4( min( c, vec3( uTo.z ) ), min( dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ), uFrom.x ) ); }
	outColor = s / 16.0;
}`;
/**
 * Lamps in fog and rain: the light that the air throws towards the eyes, added up along the way of a look as far as the next surface. For one lamp in even air that sum is an angle divided by the distance between the lamp and that way.
 * It goes into the bright middle of the glow before that is spread, as light does that is thrown about more than once.
 */
const HALO_FRAG = /* glsl */ `#define N_V 4
${COMMON} uniform vec4 uL[ ${AIR} ], uAir[ 3 ]; // place of a lamp before the lens and its power, below zero for white light; 1 / target size, number of lamps; their colours
#ifdef LEAN
	flat in float vExposure; // the picture that is kept has the exposure in it already
#else
	#define vExposure 1.0
#endif
void main() {
	vec2 px = gl_FragCoord.xy * uAir[ 0 ].xy * uSize.xy; ivec2 p = ivec2( px ); vec3 r = vec3( ( px / uSize.xy * 2.0 - 1.0 + uProj.zw ) * uProj.xy, - 1.0 ), sum = vec3( 0.0 ); float far = length( r ); r /= far;
	vec4 d = min( vec4( dist( p + ivec2( - 2, - 1 ) ), dist( p + ivec2( 1, - 2 ) ), dist( p + ivec2( 2, 1 ) ), dist( p + ivec2( - 1, 2 ) ) ), vec4( 400.0 ) ) * far; int many = int( uAir[ 0 ].z );
	for ( int i = 0; i < many; i ++ ) { vec4 l = uL[ i ]; float a = dot( l.xyz, r ), h = sqrt( max( dot( l.xyz, l.xyz ) - a * a, 0.04 ) ); sum += ( l.w < 0.0 ? uAir[ 2 ].rgb : uAir[ 1 ].rgb ) * ( abs( l.w ) * ( dot( atan( ( d - a ) / h ), vec4( 0.25 ) ) + atan( a / h ) ) / h ); }
	outColor = vec4( sum * vExposure, 0.0 );
}`;
const SPREAD_FRAG = /* glsl */ `${GLOW} uniform sampler2D tCore;
void main() { // from one look to the next it is as far as a look is wide: with gaps in between a lamp would fall apart into spots
	vec2 u = gl_FragCoord.xy * uTo.xy; vec4 s = textureLod( tSrc, u, 0.0 ) * 0.164;
	for ( int i = 1; i < 6; i ++ ) { float x = float( i ); s += ( textureLod( tSrc, u + uFrom.zw * x, 0.0 ) + textureLod( tSrc, u - uFrom.zw * x, 0.0 ) ) * ( 0.164 * exp( - 0.08 * x * x ) ); }
	if ( uTo.z > 0.0 ) s.rgb = mix( s.rgb, textureLod( tCore, u, 0.0 ).rgb, uTo.z ); outColor = s;
}`;

/** Coarse picture for eye adaptation: Σ log₂ luminance and number of samples, for things on the ground (xy) and for open sky (zw). */
const METER_FRAG = /* glsl */ `#define N_V 4
${COMMON} uniform sampler2D tColor;
#define uFar uV[ 3 ].x
#define uTo uV[ 3 ].yz // size of the picture that is looked at, compared with the size of the depth
void main() {
	vec2 cell = uSize.xy / vec2( 32.0, 18.0 ); vec4 s = vec4( 0.0 );
	for ( int i = 0; i < 12; i ++ ) { vec2 o = fract( vec2( 0.75487767, 0.56984029 ) * ( float( i ) + 0.5 ) ); ivec2 p = ivec2( ( floor( gl_FragCoord.xy ) + o ) * cell ); vec3 c = texelFetch( tColor, ivec2( ( vec2( p ) + 0.5 ) * uTo ), 0 ).rgb; vec2 v = vec2( clamp( log2( dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ) + 1e-5 ), - 14.0, 6.0 ), 1.0 ); if ( abs( farness( p ) - uFar ) < 1e-6 ) s.zw += v; else s.xy += v; }
	outColor = s;
}`;

/** How far eyes have come after so many seconds. They need longer to open than to close, and never change faster than by 1.25 stops a second: a run through the shade of trees must not flicker. */
const TOWARDS = 'float towards( vec2 e, float seconds ) { float d = log2( e.g / e.r ), most = 1.25 * seconds; return e.r * exp2( clamp( d * ( 1.0 - exp( - seconds / ( d > 0.0 ? 1.4 : 0.7 ) ) ), - most, most ) ); }';
/**
 * Eyes adapt, but only part of the way: shade stays shade. Everything stays on the graphics unit: one texel holds how far they were when they looked last (r) and where they are going (g);
 * the vertex shaders of the passes work out the way since then. Reading it back would make the page wait for the graphics unit, for a whole frame on a slow one, several times a second.
 */
const EYE_FRAG = /* glsl */ `${TOWARDS} uniform sampler2D tWas, tMeter; uniform vec4 uE[ 2 ];
#define uAim uE[ 0 ] // key, reach, sky key, exposure without adaptation
#define uGo uE[ 1 ] // seconds since the last look; 1: be there at once; how much of the way the eyes go
void main() {
	vec2 was = texelFetch( tWas, ivec2( 0 ), 0 ).rg; if ( ! ( was.r > 0.05 && was.r < 20.0 && was.g > 0.05 && was.g < 20.0 ) ) was = vec2( 1.0 );
	was.r = towards( was, uGo.x ); float s = 0.0, n = 0.0, z = 0.0, m = 0.0, h = 0.0, l = 0.0, night = clamp( ( uAim.y - 4.0 ) / 2.4, 0.0, 1.0 );
	for ( int y = 0; y < 18; y ++ ) for ( int x = 0; x < 32; x ++ ) { vec4 b = texelFetch( tMeter, ivec2( x, y ), 0 ); float e = ( float( x ) - 15.5 ) / 16.0, g = ( float( y ) - 6.5 ) / 12.0, k = exp( - 1.6 * e * e - 1.3 * g * g ), q = exp( - 1.2 * e * e ); s += b.x * k; n += b.y * k; z += b.z * q; m += b.w * q; if ( b.y > 0.0 ) { float v = exp2( b.x / b.y ); h += b.y * k * v * v * v * v * v * v; l += b.y * k * min( v * uAim.w, 1.6 ); } }
	float dark = n > 20.0 ? uAim.x / ( exp2( s / n ) * uAim.w ) : 1.0, ground = n > 20.0 ? min( uAim.y, max( 0.72 - 0.22 * night, pow( dark, uGo.w ) * pow( max( 1.0, dark / 5.0 ), 0.4 * night ) ) ) : 1.0; // in the woods at night they open further still
	// From under a tree a wall in the sun would turn white: the brightest things on the ground (a mean of the sixth power) hold the exposure back. By day only, at night they are lamps.
	if ( n > 20.0 ) ground = max( min( ground, 0.72 ), ground * exp2( - 0.75 * clamp( ( 5.37 - uAim.y ) / 1.37, 0.0, 1.0 ) * max( 0.0, log2( pow( h / n, 1.0 / 6.0 ) * uAim.w * ground / 0.75 ) ) ) );
	// At night a wall under a lamp keeps its stones and its colour, and what lies in the dark beside it gets darker: when much of the view is lit the eyes close to that light. A lamp by itself is too small to count.
	if ( n > 20.0 ) ground *= exp2( - 0.85 * night * max( 0.0, log2( l / n * ground / 0.16 ) ) );
	// A bright sky that fills the view pulls the exposure down, so that sunsets keep their colours and overcast skies their clouds.
	float over = m > 1.0 ? max( 0.0, log2( exp2( z / m ) * uAim.w / uAim.z ) ) : 0.0, share = min( 1.0, m / max( n * 0.9 + m, 1.0 ) / 0.5 ), want = ground * max( 0.36, exp2( - 0.62 * over * share ) ); if ( want > 0.05 && want < 20.0 ) was.g = want;
	outColor = vec4( uGo.y > 0.5 ? was.g : was.r, was.g, 0.0, 1.0 );
}`;
/** The last look and the seconds since; the second number is 1 when somebody meters the light. */
const EYE = `${TOWARDS} uniform sampler2D tEye; float eye( vec4 go ) { vec2 e = texelFetch( tEye, ivec2( 0 ), 0 ).rg; return go.y > 0.5 && e.r > 0.05 && e.r < 20.0 && e.g > 0.05 ? clamp( towards( e, go.x ), 0.05, 20.0 ) : 1.0; }`, HEAD = 'precision highp float; precision highp int; precision highp sampler2D; in vec3 position;';
const RESOLVE_VERT = `${HEAD} ${EYE} uniform highp vec4 uV[ 21 ]; uniform vec4 uEye; flat out float vExposure; void main() { gl_Position = vec4( position.xy, 0.0, 1.0 ); vExposure = uEye.w * eye( uEye ); }`;
const HALO_VERT = `${HEAD} ${EYE} uniform vec4 uEye; flat out float vExposure; void main() { gl_Position = vec4( position.xy, 0.0, 1.0 ); vExposure = uEye.w * eye( uEye ); }`;
/** In places without sun the white balance moves towards the one for shade, as a camera would; eyes that are wide open see less colour. `look()`, for a vertex shader, gives the balance, the exposure with the eyes in it, and the saturation. */
export const LOOK_GLSL = `${EYE} uniform highp vec4 uF[ 8 ]; vec3 look( out float exposure, out float saturation ) { float a = eye( uF[ 7 ] ); exposure = uF[ 7 ].w * a; saturation = uF[ 6 ].w * ( 1.0 - 0.3 * clamp( ( a - 1.3 ) / 2.4, 0.0, 1.0 ) * uF[ 5 ].w ); return mix( uF[ 5 ].rgb, uF[ 6 ].rgb, 0.65 * clamp( log2( a ) / 0.9, 0.0, 1.0 ) ); }`;
const FINAL_VERT = `${HEAD} ${LOOK_GLSL} flat out vec3 vGain; flat out float vSaturation;
void main() { gl_Position = vec4( position.xy, 0.0, 1.0 ); float exposure; vGain = look( exposure, vSaturation );
#ifndef LEAN
	vGain *= exposure;
#endif
}`;

/** Open sky around the sun, smeared away from it: beams between trunks and leaves. */
const SHAFT_FRAG = /* glsl */ `uniform sampler2D tSrc, tDepth; uniform vec2 uSun; uniform vec4 uTo, uFrom; uniform float uFar, uStep, uAspect; uniform int uFirst;
void main() {
	// The sun is a disc in a bright haze and no point: the edge of a roof throws a shaft whose border grows softer the further it comes. So the ten looks go to ten places beside each other, and the second pass closes the gaps between them.
	vec2 u = gl_FragCoord.xy * uTo.xy, v = ( uSun - u ) * uStep, a = ( uSun - u ) * vec2( uAspect, 1.0 ), n = vec2( - a.y / uAspect, a.x ) / max( length( a ), 1e-3 ); float s = 0.0, w = 0.0, j = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) );
	for ( int i = 0; i < 10; i ++ ) { float t = ( float( i ) + ( uFirst == 1 ? j : 0.0 ) ) / 10.0; vec2 q = u + v * t + n * ( ( fract( float( i ) * 0.618034 + 0.25 ) * 2.0 - 1.0 ) * ( uFirst == 1 ? 0.09 * t : 0.01 ) ); float k = 1.0 - float( i ) * 0.045, o = 0.0;
		if ( all( greaterThan( q, vec2( 0.0 ) ) ) && all( lessThan( q, vec2( 1.0 ) ) ) ) { if ( uFirst == 1 ) { vec2 e = ( q - uSun ) * vec2( uAspect, 1.0 ); o = step( abs( textureLod( tDepth, q * uFrom.xy, 0.0 ).r - uFar ), 1e-6 ) * exp( - dot( e, e ) * 9.0 ); } else o = textureLod( tSrc, q * uFrom.xy, 0.0 ).r; }
		s += o * k; w += k; }
	outColor = vec4( s / w );
}`;

/** From light to the colours of the picture, before sRGB. Needs `uContrast` and `vSaturation`. */
export const GRADE_GLSL = /* glsl */ `/** Camera-like response, after Uchimura's curve for Gran Turismo: gentle toe, straight middle, soft shoulder to white. */
vec3 film( vec3 x ) {
	const float m = 0.20, l = 0.26, c = 1.18, P = 1.0; float a = uContrast, l0 = ( P - m ) * l / a, S0 = m + l0, S1 = m + a * l0, C2 = a * P / ( P - S1 );
	vec3 w0 = 1.0 - smoothstep( vec3( 0.0 ), vec3( m ), x ), w2 = step( vec3( S0 ), x ), T = m * pow( x / m, vec3( c ) ), S = P - ( P - S1 ) * exp( - C2 * ( x - S0 ) / P ), L = m + a * ( x - m ); return T * w0 + L * ( 1.0 - w0 - w2 ) + S * w2;
}
vec3 grade( vec3 c ) {
	// A little crosstalk before the curve, as in film dyes, lets strong colours bleach towards white instead of turning neon.
	const mat3 A = mat3( 0.945, 0.0275, 0.0275, 0.040, 0.930, 0.030, 0.015, 0.0425, 0.9425 ), B = mat3( 1.05995, - 0.02997, - 0.02997, - 0.04511, 1.07811, - 0.03300, - 0.01483, - 0.04814, 1.06297 );
	c = film( max( A * c, vec3( 0.0 ) ) ); c = max( B * c, vec3( 0.0 ) );
	float y = dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ); return max( y + ( c - y ) * vSaturation, vec3( 0.0 ) );
}`;
const FINAL_FRAG = /* glsl */ `uniform sampler2D tColor, tBloom, tShaft; uniform highp vec4 uF[ 8 ]; flat in vec3 vGain; flat in float vSaturation;
#define uUsed uF[ 0 ].xy // used fraction of what was drawn
#define uTexel uF[ 0 ].zw
#define uOut uF[ 1 ].xy // 1 / size of the screen
#define uFrame uF[ 1 ].z
#define uFade uF[ 1 ].w
#define uShaftUsed uF[ 2 ] // used fraction, last valid coordinate
#define uBloom uF[ 3 ].x
#define uHold uF[ 3 ].y // by night: how far what the lamps light up is held back
#define uSharpen uF[ 3 ].z
#define uContrast uF[ 3 ].w
#define uShaft uF[ 4 ].rgb
#define uVignette uF[ 4 ].w
${GRADE_GLSL}
void main() {
	vec2 uv = gl_FragCoord.xy * uOut, t = uTexel, hi = uUsed - t * 0.5, u = min( uv * uUsed, hi ); vec3 c = textureLod( tColor, u, 0.0 ).rgb;
	vec3 n = textureLod( tColor, min( u + vec2( 0.0, t.y ), hi ), 0.0 ).rgb, s = textureLod( tColor, u - vec2( 0.0, t.y ), 0.0 ).rgb, e = textureLod( tColor, min( u + vec2( t.x, 0.0 ), hi ), 0.0 ).rgb, w = textureLod( tColor, u - vec2( t.x, 0.0 ), 0.0 ).rgb;
	vec3 lo = min( c, min( min( n, s ), min( e, w ) ) ), up = max( c, max( max( n, s ), max( e, w ) ) ); c = clamp( c + ( c * 4.0 - n - s - e - w ) * uSharpen, lo, up );
	#ifdef LEAN
		c *= c; c /= max( 1.0 - max( c.r, max( c.g, c.b ) ), 2e-3 );
		#ifdef DEEP
			vec4 b = vec4( 0.0 ); if ( uBloom > 0.0 ) { b = textureLod( tBloom, uv, 0.0 ); c = mix( c, b.rgb, uBloom ); }
		#endif
		#define GAIN 1.0
	#else
		vec4 b = vec4( 0.0 ); if ( uBloom > 0.0 ) { b = textureLod( tBloom, uv, 0.0 ); c = mix( c, b.rgb, uBloom ); }
		if ( uShaft.r + uShaft.g + uShaft.b > 0.0 ) c += uShaft * textureLod( tShaft, min( uv * uShaftUsed.xy, uShaftUsed.zw ), 0.0 ).r;
		#define GAIN vGain.g
	#endif
	// By night the eyes are open for what lies in the dark, and from across the lawn a wall under a lamp would be white. So an area of light is held back as a whole, by the brightness round about: its stones keep their veins, a lit window its room, and there is still more light near the lamp than far from it.
	// What is dark itself in front of it stays as it is. Eyes lose the colours in the dark, but not where it is light. The smallest devices know nothing of the round about: there what is bright gives way by itself, all but the globes of the lamps.
	if ( uHold > 0.0 ) {
		float y = max( dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ), 1e-6 );
		#if defined( LEAN ) && ! defined( DEEP )
			float l = y, k = 1.0, soft = 0.7 / ( 1.0 + y * y * 0.0016 ); const float colour = 0.9;
		#else
			float v = y * GAIN, l = clamp( b.a * GAIN, min( v * 0.5, 2.5 ), v * 4.0 ) /* the globe of a lamp shines all the same */, o = max( l - 0.22, 0.0 ) / 0.53, k = mix( 1.0, min( 1.0, ( 0.22 + 0.53 * o / ( 1.0 + o ) ) / l ), uHold ); const float soft = 0.2, colour = 0.6;
		#endif
		c = max( y + ( c - y ) * ( 1.0 + colour * ( uF[ 6 ].w / vSaturation - 1.0 ) * clamp( ( l - 0.2 ) * 2.5, 0.0, 1.0 ) * uHold ), vec3( 0.0 ) ) * k; c /= 1.0 + soft * uHold * max( GAIN * max( c.r, max( c.g, c.b ) ) - 0.15, 0.0 );
	}
	c = grade( c * vGain ); vec2 q = uv - 0.5; c *= 1.0 - uVignette * smoothstep( 0.12, 0.75, dot( q, q ) * 1.6 ); c *= uFade;
	c = mix( c * 12.92, 1.055 * pow( max( c, vec3( 0.0 ) ), vec3( 1.0 / 2.4 ) ) - 0.055, step( vec3( 0.0031308 ), c ) );
	// Triangular dither, one step wide, keeps skies free of bands.
	vec3 r = fract( vec3( 52.9829189, 41.3131, 63.217 ) * fract( dot( gl_FragCoord.xy + uFrame * 5.588238, vec2( 0.06711056, 0.00583715 ) ) ) + vec3( 0.0, 0.33, 0.67 ) ); r = r * 2.0 - 1.0; r = sign( r ) * ( 1.0 - sqrt( 1.0 - abs( r ) ) );
	outColor = vec4( c + r / 255.0, 1.0 );
}`;

const halton = (i: number, b: number): number => { let f = 1, r = 0; for (; i > 0; i = Math.floor(i / b)) r += (f /= b) * (i % b); return r; }, HALTON = Array.from({ length: 24 }, (_, i) => [halton(i + 1, 2) - 0.5, halton(i + 1, 3) - 0.5]);
const v4 = () => ({ value: new THREE.Vector4() }), tex = () => ({ value: null as THREE.Texture | null });
type Set = ReturnType<typeof materials>;
/** The passes of a tier: 0 high and ultra, 1 the smallest devices, 2 low and medium: what is kept of a frame has ten bits a channel, as with 1, but there is occlusion and glow. */
function materials(kind: 0 | 1 | 2, n: { V: Float32Array; A: Float32Array; F: Float32Array; B: Float32Array; E: Float32Array; L: Float32Array; R: Float32Array; eye: THREE.Vector4 }) {
  const lean = kind > 0, o = lean ? { defines: kind === 2 ? { LEAN: 1, DEEP: 1 } : { LEAN: 1 } } : {}, ao = (): THREE.RawShaderMaterial => passMaterial('post-ao', AO_FRAG, { tNear: tex(), uV: { value: n.A } }), blur = (): THREE.RawShaderMaterial => passMaterial('post-ao-blur', AO_BLUR_FRAG, { tAo: tex(), uV: { value: n.A } }), V = { value: n.V }, A = { value: n.A }, E = { value: n.E }, B = { value: n.B }, uEye = { value: n.eye };
  return {
    resolve: passMaterial('post-resolve', RESOLVE_FRAG, { tDepth: tex(), tColor: tex(), tHist: tex(), ...(kind === 1 ? {} : { tAo: tex() }), uV: V, uEye, tEye: tex() }, { vertexShader: RESOLVE_VERT, ...o }),
    meter: passMaterial('post-meter', METER_FRAG, { tDepth: tex(), tColor: tex(), uV: A }), eye: passMaterial('post-eye', EYE_FRAG, { tWas: tex(), tMeter: tex(), uE: E }),
    final: passMaterial('post-final', FINAL_FRAG, { tColor: tex(), ...(kind === 1 ? {} : { tBloom: tex() }), ...(lean ? {} : { tShaft: tex() }), uF: { value: n.F }, tEye: tex() }, { vertexShader: FINAL_VERT, ...o }),
    deep: kind === 1 ? null : { near: passMaterial('post-near', NEAR_FRAG, { tDepth: tex(), tColor: tex(), uV: A }), ao: ao(), blur: blur() }, glow: kind === 1 ? null : { gleam: passMaterial('post-gleam', GLEAM_FRAG, { tSrc: tex(), uB: B }), spread: passMaterial('post-spread', SPREAD_FRAG, { tSrc: tex(), tCore: tex(), uB: B }), halo: passMaterial('post-halo', HALO_FRAG, { tDepth: tex(), uV: A, uL: { value: n.L }, uAir: { value: n.R }, ...(lean ? { uEye, tEye: tex() } : {}) }, { ...(lean ? { vertexShader: HALO_VERT, ...o } : {}), blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true }) },
    more: lean ? null : {
      shaft: passMaterial('post-shafts', SHAFT_FRAG, { tSrc: tex(), tDepth: tex(), uSun: { value: new THREE.Vector2() }, uTo: v4(), uFrom: v4(), uFar: { value: 1 }, uStep: { value: 1 }, uAspect: { value: 1 }, uFirst: { value: 1 } }),
    },
  };
}
const all = (m: Set): THREE.Material[] => [m.resolve, m.meter, m.eye, m.final, ...Object.values({ ...m.deep, ...m.glow, ...m.more } as Record<string, THREE.Material>)];

export class PostChain {
  /** Used until a sky system meters the light (see `daylight`). */
  manualExposure = 0.62;
  /** Internal resolution as a fraction of the size given to setSize(). Free to change every frame: nothing is reallocated. */
  scale = 1;
  /** Look. Judged against daylight photographs of the campus; change with care. */
  readonly look = { contrast: 1.04, saturation: 1.08, bloom: 0.035, vignette: 0.16, sharpen: 0.16, ao: 1.5 };
  /** Resolves when the shaders of the chain are compiled; rendering before that works but blocks. */
  ready: Promise<void> = Promise.resolve();
  /** 1 = normal, 0 = black. For cuts and loading. */
  fade = 1; /** Drawn last. */ over: Over | null = null;

  private passes: Passes; private q: QualitySettings; private w = 1; private h = 1; private frame = 0; private valid = false; private hist = 0;
  private sceneRT!: THREE.WebGLRenderTarget; private resolved: THREE.WebGLRenderTarget[] = []; private aoRT: THREE.WebGLRenderTarget[] = []; private bloom: THREE.WebGLRenderTarget[] = []; private shaft: THREE.WebGLRenderTarget[] = [];
  private meterRT = colorTarget(32, 18, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); private eyes = [0, 1].map(() => colorTarget(1, 1, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter })); private eye = 0; /** Seconds since the eyes looked last. */ private since = 0; private flash = 0; private cut = 2;
  /** Numbers for the shaders, see the names in front of each of them: temporal pass, everything that looks at the lens, final pass, glow, eyes. */
  private n = { V: new Float32Array(84), A: new Float32Array(16), F: new Float32Array(32), B: new Float32Array(8), E: new Float32Array(8), L: new Float32Array(AIR * 4), R: new Float32Array(12), eye: new THREE.Vector4() }; /** Lamps in fog and rain. */ private air = new LampAir();
  /** The frame for which the occlusion was made last, and the size of its picture. */ private deep = { frame: -9, w: 0, h: 0 };
  private sets: (Set | null)[] = [null, null, null]; private m!: Set; private lean = false;
  private proj = new THREE.Matrix4(); private inv = new THREE.Matrix4(); private now = new THREE.Matrix4(); private before = new THREE.Matrix4(); private x = new THREE.Matrix4(); /** Where the box around the visitor was in the last frame. */ private carried = new THREE.Matrix4().multiplyScalar(0); private was = new THREE.Vector2(); private timeBefore = 0; /** Where the visitor stood, and how fast he goes: 0 … 1. */ private stood = new THREE.Vector3(); private stride = 0; private p = new THREE.Vector3(); private far = new THREE.Vector3();

  constructor(private renderer: THREE.WebGLRenderer, private scene: THREE.Scene, private camera: THREE.PerspectiveCamera, q: QualitySettings) {
    renderer.toneMapping = THREE.NoToneMapping; this.passes = new Passes(renderer); this.q = q; sway.motionVectors = true; this.choose(); this.allocate();
  }
  /** Takes the passes that belong to the tier. */
  private choose(): void { const t = this.q.tier, i = (this.lean = t !== 'high' && t !== 'ultra') ? (t === 'mini' ? 1 : 2) : 0; if (!this.sets[i]) { this.sets[i] = materials(i, this.n); this.ready = compileAhead(this.renderer, all(this.sets[i])); } this.m = this.sets[i]; }
  /** The exposure before the eyes adapt. Setting it matters only while no sky system is running. */
  get exposure(): number { return daylight.exposure > 0 ? daylight.exposure : this.manualExposure; }
  set exposure(v: number) { this.manualExposure = v; }

  setQuality(q: QualitySettings): void { this.q = q; this.choose(); this.allocate(); }
  setSize(w: number, h: number): void { if (w === this.w && h === this.h) return; this.w = w; this.h = h; this.allocate(); }
  /** Forget the previous frame (after a cut or a teleport). */
  reset(): void { this.valid = false; this.cut = 2; }

  private allocate(): void {
    const { w, h, q, lean } = this, near = { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter } as const; for (const t of [this.sceneRT, ...this.resolved, ...this.aoRT, ...this.bloom, ...this.shaft]) if (t) { t.depthTexture?.dispose(); t.dispose(); }
    this.sceneRT = colorTarget(w, h, { depthBuffer: true, samples: Math.min(q.msaa, this.renderer.capabilities.maxSamples) }); const d = new THREE.DepthTexture(w, h); d.minFilter = d.magFilter = THREE.NearestFilter; this.sceneRT.depthTexture = d;
    this.resolved = [0, 1].map(() => colorTarget(w, h, lean ? { type: 'UNSIGNED_INT_2_10_10_10_REV' as unknown as THREE.TextureDataType, internalFormat: 'RGB10_A2' } : {})); const hw = Math.max(1, Math.ceil(w / 2)), hh = Math.max(1, Math.ceil(h / 2)); // three.js has no name for ten bits a channel, and takes that of WebGL
    this.aoRT = this.m.deep ? [0, 1, 2].map(() => colorTarget(hw, hh, { format: THREE.RGFormat })) : []; this.bloom = this.m.glow ? [2, 1, 2].map((k) => colorTarget(Math.ceil(w / 16) * k, Math.ceil(h / 16) * k)) : [];
    this.shaft = q.tier === 'high' || q.tier === 'ultra' ? [0, 1].map(() => colorTarget(Math.ceil(w / 4), Math.ceil(h / 4), { type: THREE.UnsignedByteType, format: THREE.RedFormat })) : []; this.valid = false;
  }

  render(dt: number): void {
    const { renderer: r, camera: cam, q, lean, look, m, passes } = this, { V, A, F, eye } = this.n, s = Math.min(1, Math.max(0.35, this.scale)), w = Math.max(2, Math.round(this.w * s)), h = Math.max(2, Math.round(this.h * s)); this.frame++; this.since += Math.min(dt, 0.1);
    const reversed = (r.capabilities as unknown as { reversedDepthBuffer?: boolean }).reversedDepthBuffer === true, far = reversed ? 0 : 1, P = cam.projectionMatrix.elements;
    // Scene, with the projection shifted by a fraction of a pixel. What is kept of it is as large as the screen (kw, kh), at mini as small as it is drawn.
    this.proj.copy(cam.projectionMatrix); this.inv.copy(cam.projectionMatrixInverse); const j = HALTON[this.frame % (s > 0.95 || !m.deep ? 8 : s > 0.7 ? 16 : 24)], kw = m.deep ? this.w : w, kh = m.deep ? this.h : h; P[8] += (j[0] * 2) / w; P[9] += (j[1] * 2) / h; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
    const t = this.sceneRT; t.viewport.set(0, 0, w, h); r.setRenderTarget(t); r.render(this.scene, cam);
    V[0] = w; V[1] = h; V[2] = 1 / this.w; V[3] = 1 / this.h; V[4] = 1 / P[0]; V[5] = 1 / P[5]; V[6] = P[8]; V[7] = P[9]; if (reversed) { V[8] = 1 / P[14]; V[9] = P[10] / P[14]; } else { V[8] = 2 / P[14]; V[9] = (P[10] - 1) / P[14]; } for (let i = 0; i < 12; i++) A[i] = V[i];
    cam.projectionMatrix.copy(this.proj); cam.projectionMatrixInverse.copy(this.inv); this.now.multiplyMatrices(this.proj, cam.matrixWorldInverse);
    const x = this.exposure, metered = daylight.exposure > 0, depth = t.depthTexture;

    // Low, medium and the light makes have it in every second frame only; in between it moves along with the lens.
    const twice = this.aoRT.length > 0 && (lean || !!q.light) && this.valid && this.deep.frame === this.frame - 1 && this.deep.w === w && this.deep.h === h && !rehearsal.on;
    if (this.aoRT.length && !twice) {
      this.deep.frame = this.frame; this.deep.w = w; this.deep.h = h; const { near, ao, blur } = m.deep!; const up = cam.matrixWorldInverse.elements, tall = Math.hypot(up[5], up[6]) || 1; A[10] = up[5] / tall; A[11] = up[6] / tall; A[12] = 1.4; A[13] = (P[5] * h) / 4; A[14] = (this.frame * 0.618034) % 1; A[15] = q.ao === 'full' ? 4 : 2; const [half, raw, soft] = this.aoRT; near.uniforms.tDepth.value = depth; near.uniforms.tColor.value = t.texture; passes.next(near, half, w / 2, h / 2); ao.uniforms.tNear.value = half.texture; passes.next(ao, raw, w / 2, h / 2); blur.uniforms.tAo.value = raw.texture; passes.next(blur, soft, w / 2, h / 2);
    }
    if (lean) this.adapt(t, far, 1, 1); // the eyes look at the scene itself

    // Temporal pass: where was this pixel in the last frame (without the shift)?
    const a = this.resolved[this.hist], b = this.resolved[(this.hist ^= 1)], u = m.resolve.uniforms, X = this.x; // a = last frame, b = this frame
    u.tDepth.value = depth; u.tColor.value = t.texture; u.tHist.value = a.texture; if (m.deep) u.tAo.value = this.aoRT[2].texture; u.tEye.value = this.eyes[this.eye].texture; this.way(eye, x, metered);
    V[10] = this.aoRT.length ? look.ao : 0; V[11] = 0.1 + 0.8 * Math.min(1, Math.abs(daylight.flash - this.flash) * 3); this.flash = daylight.flash; const g = G.uEmGroundSun.value, k = G.uEmGroundSky.value, sun = g.x + g.y + g.z, sky = k.x + k.y + k.z; V[12] = 0.75 * Math.min(1, Math.max(0, (sun / Math.max(1e-6, sun + sky) - 0.15) * 3)); V[13] = twice ? 1 : 0; if (!m.deep) { V[12] = this.was.x; V[13] = this.was.y; this.was.set(w, h); } V[14] = this.valid ? 1 : 0; V[15] = reversed ? 1 : -1; V[16] = this.timeBefore; V[17] = (this.frame % 64) * 5.588238; V[18] = j[0]; V[19] = j[1];
    X.copy(this.now).invert(); if (!reversed) X.multiply(DEPTH_TO_NDC); X.toArray(V, 36); X.premultiply(this.before).toArray(V, 20); this.before.toArray(V, 52); const box = G.uEmCarried.value, was = this.carried; if (this.valid && was.determinant() !== 0) X.copy(was).invert().multiply(box); else X.identity(); X.toArray(V, 68); was.copy(box);
    const old = this.p.copy(this.stood); if (box.determinant() !== 0) this.stood.set(0, 0, 0).applyMatrix4(X.copy(box).invert()); this.stride = Math.max(Math.min(1, old.distanceTo(this.stood) / 0.008), this.stride * 0.85); if (this.valid) V[14] = 1 + (this.stride > 0.02 ? this.stride : 0);
    passes.next(m.resolve, b, kw, kh); this.valid = true; this.before.copy(this.now); this.timeBefore = G.uEmTime.value;

    F.fill(0, 8, 20); if (m.glow && (q.bloom || daylight.night > 0.01 || rehearsal.on)) this.gleam(b, lean ? 60 : 60 / x, lean ? 3 : 1.2 / x); F[13] = Math.min(1, Math.max(0, daylight.night - 0.05) * 3) * (1 - Math.min(1, daylight.flash * 2)); /* lightning may dazzle */ if (!lean) {
      if (this.shaft.length && (daylight.shafts > 0.001 || rehearsal.on)) this.shafts(w, h, far); this.adapt(b, far, this.w / w, this.h / h);
    }
    const f = m.final.uniforms; f.tColor.value = b.texture; f.tEye.value = this.eyes[this.eye].texture; F[0] = kw / this.w; F[1] = kh / this.h; F[2] = F[4] = 1 / this.w; F[3] = F[5] = 1 / this.h; F[6] = this.frame % 64; F[7] = this.fade; F[14] = look.sharpen * (s < 1 ? 1.4 : 1); F[15] = look.contrast; F[19] = look.vignette;
    daylight.balance.toArray(F, 20); F[23] = daylight.night; daylight.shade.toArray(F, 24); F[27] = look.saturation * daylight.saturation; this.way(eye, x, metered).toArray(F, 28); passes.next(m.final, null); this.over?.draw(passes, { depth: depth!, color: b.texture, used: [kw / this.w, kh / this.h], lens: A, camera: cam, w: this.w, h: this.h, lean, exposure: x, far, look: { uF: F, tEye: f.tEye.value as THREE.Texture } });
  }
  /** For eye() in the shaders: seconds since the last look, whether anybody meters the light, exposure without the eyes. */
  private way(v: THREE.Vector4, exposure: number, on: boolean): THREE.Vector4 { return v.set(this.since * this.haste, on ? 1 : 0, 0, exposure); }
  /** Between a lit wall and the woods it is three stops and more, by day hardly one: by night the eyes hurry, so that they are there after about a second as well. */
  private get haste(): number { return 1 + daylight.night; }

  /** Light that spreads in the lens. Tiers without bloom have it by night only, round the lamps. `most`: nothing counts for more than this, and `wide`: for the brightness round about. */
  private gleam(src: THREE.WebGLRenderTarget, most: number, wide: number): void {
    const { gleam, spread, halo } = this.m.glow!, { B, F } = this.n, [core, across, along] = this.bloom, go = (to: THREE.WebGLRenderTarget, from: THREE.WebGLRenderTarget, x: number, y: number, k: number): void => { B[0] = 1 / to.width; B[1] = 1 / to.height; B[2] = k; B[6] = x; B[7] = y; spread.uniforms.tSrc.value = from.texture; spread.uniforms.tCore.value = core.texture; this.passes.next(spread, to, to.width, to.height); };
    B[0] = 1 / core.width; B[1] = 1 / core.height; B[2] = most; B[3] = this.lean ? 1 : 0; B[4] = wide; B[6] = 1 / src.width; B[7] = 1 / src.height; gleam.uniforms.tSrc.value = src.texture; this.passes.next(gleam, core, core.width, core.height);
    F[12] = this.look.bloom * (this.q.bloom ? 1 : daylight.night); const thick = -G.uEmHaze.value.x + 0.0022 * G.uEmWeather.value.w; /* the drops that fall through the light */ if (this.air.update(this.camera, thick, this.cut > 0) || rehearsal.on) { const { L, R } = this.n, c = G.uEmLampNow.value, k = (thick * HAZY) / F[12]; L.set(this.air.at); R[0] = 1 / core.width; R[1] = 1 / core.height; R[2] = this.air.count; R[4] = c.x * k; R[5] = c.y * k; R[6] = c.z * k; R[8] = R[4] * 0.93; R[9] = R[5] * 1.12; R[10] = R[6] * 1.55; halo.uniforms.tDepth.value = this.sceneRT.depthTexture; if (this.lean) halo.uniforms.tEye.value = this.eyes[this.eye].texture; this.passes.next(halo, core, core.width, core.height, true); }
    go(across, core, 1 / across.width, 0, 0); go(along, across, 0, 1 / across.height, 0.5); this.m.final.uniforms.tBloom.value = along.texture;
  }
  private shafts(w: number, h: number, far: number): void {
    const p = this.p.copy(daylight.sunDir).multiplyScalar(1000).add(this.camera.position).applyMatrix4(this.now), facing = this.camera.getWorldDirection(this.far).dot(daylight.sunDir); if ((facing < 0.25 || Math.abs(p.x) > 1.6 || Math.abs(p.y) > 1.7) && !rehearsal.on) return;
    const mat = this.m.more!.shaft, u = mat.uniforms, F = this.n.F, tw = Math.ceil(w / 4), th = Math.ceil(h / 4), k = daylight.shafts * Math.min(1, (facing - 0.25) * 2.5), c = daylight.shaftColor; u.tDepth.value = this.sceneRT.depthTexture; u.uSun.value.set(p.x * 0.5 + 0.5, p.y * 0.5 + 0.5); u.uTo.value.set(1 / tw, 1 / th, 0, 0); u.uFar.value = far; u.uAspect.value = w / h;
    u.uFirst.value = 1; u.uStep.value = 0.9; u.uFrom.value.set(w / this.w, h / this.h, 0, 0); this.passes.next(mat, this.shaft[0], tw, th); u.uFirst.value = 0; u.uStep.value = 0.09; u.tSrc.value = this.shaft[0].texture; u.uFrom.value.set(tw / this.shaft[0].width, th / this.shaft[0].height, 0, 0); this.passes.next(mat, this.shaft[1], tw, th); u.tSrc.value = null;
    this.m.final.uniforms.tShaft.value = this.shaft[1].texture; const [a, b] = [tw / this.shaft[1].width, th / this.shaft[1].height]; F[8] = a; F[9] = b; F[10] = a - 0.5 / this.shaft[1].width; F[11] = b - 0.5 / this.shaft[1].height; F[16] = c.r * k; F[17] = c.g * k; F[18] = c.b * k;
  }
  /** Measures the light every sixth frame (small devices: every 15th) and tells the eyes where to go; after a cut they are there at once. */
  private adapt(src: THREE.WebGLRenderTarget, far: number, kx: number, ky: number): void {
    if (daylight.exposure <= 0 || daylight.flash >= 0.01 || (this.frame % (this.lean ? 15 : 6) !== 0 && this.cut <= 0)) return; const { A, E } = this.n, m = this.m, u = m.eye.uniforms, v = m.meter.uniforms; A[12] = far; A[13] = kx; A[14] = ky; v.tColor.value = src.texture; v.tDepth.value = this.sceneRT.depthTexture; this.passes.next(m.meter, this.meterRT, 32, 18); u.tMeter.value = this.meterRT.texture;
    E[0] = daylight.key; E[1] = daylight.reach; E[2] = daylight.skyKey; E[3] = daylight.exposure; E[4] = this.since * this.haste; E[5] = this.cut > 0 ? 1 : 0; E[7] = daylight.follow; if (this.cut > 0) this.cut--;
    u.tWas.value = this.eyes[this.eye].texture; this.eye ^= 1; this.passes.next(m.eye, this.eyes[this.eye], 1, 1); this.since = 0;
  }
}
/** What the air throws towards the eyes of the light that it takes: alike to all sides. */
const HAZY = 1 / (4 * Math.PI);
const DEPTH_TO_NDC = new THREE.Matrix4().set(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 2, -1, 0, 0, 0, 1);
