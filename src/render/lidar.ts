import * as THREE from 'three';
import { compileAhead, passMaterial, type Passes } from '../sky/pass.ts';
import { EM_SHARED, G } from './globals.ts';
import { DEPTH_GLSL, type Over, type PostChain } from './post.ts';

/** Metres after which the light has come everywhere: behind the last hills on the horizon. */
const FAR = 4200;

/**
 * The campus as a laser sees it that flies over it: points, coloured by how high they lie over the ground, as in the survey of 2018 from which its ground, its roofs and its trees were taken.
 * Every point hangs in the world, one in each cell of a grid that lies in the nearest of the three planes; the cells grow with the distance, so that on the glass the points keep their distance from each other. Leaves have no plane: there the cells are cubes.
 * Drawn over the finished picture, in one pass and only while something of it is to be seen.
 */
const FRAG = /* glsl */ `#define N_V 4
${DEPTH_GLSL} ${EM_SHARED} uniform sampler2D tColor, uEmBounceTex; uniform highp mat4 uCam; uniform highp vec4 uL[ 3 ];
#define uOut uL[ 0 ].xy // 1 / size of the screen
#define uFocal uL[ 0 ].z // pixels for a metre at a metre
#define uDot uL[ 0 ].w // half the size of a point in pixels
#define uFrom uL[ 1 ].xy // where the light has set out, how far it has come, and how far reality has come back
#define uFront uL[ 1 ].z
#define uBack uL[ 1 ].w
#define uExposure uL[ 2 ].x // 0: the picture is kept as a square root of what is pressed into 0 … 1 already
#define uFar uL[ 2 ].y
const vec3 ICE = vec3( 0.62, 0.90, 1.0 );
vec3 rnd( vec3 p ) { p = fract( p * vec3( 0.1031, 0.1030, 0.0973 ) ); p += dot( p, p.yxz + 33.33 ); return fract( ( p.xxy + p.yxx ) * p.zyx ); }
float ground( vec2 p ) { return textureLod( uEmBounceTex, ( p - uEmBounceBox.xy ) * uEmBounceBox.zw, 0.0 ).a * uEmVisGround.y + uEmVisGround.x; }
/** How bright the finished picture is there: what comes back of the light, more from a pale wall than from a dark road. It stands still, while the depth trembles by a fraction of a pixel. */
float back( vec2 uv ) { float l = dot( textureLod( tColor, min( uv * uL[ 2 ].zw, uL[ 2 ].zw ), 0.0 ).rgb, vec3( 0.25, 0.6, 0.15 ) ); if ( uExposure > 0.0 ) { l *= uExposure; l = sqrt( l / ( 1.0 + l ) ); } return l; }
/** How much of this pixel, which lies at "eye" on a glass one metre away, the point covers that lies in the cell of size s; "own" is a number of its own. */
float spot( vec3 P, vec3 v, vec2 eye, vec3 n, float s, bool plane, out float own ) {
	vec3 q = floor( P / s ), o, w = vec3( 0.0 );
	if ( plane ) { vec3 a = abs( n ); w = a.y >= max( a.x, a.z ) ? vec3( 0.0, 1.0, 0.0 ) : a.x > a.z ? vec3( 1.0, 0.0, 0.0 ) : vec3( 0.0, 0.0, 1.0 ); q *= 1.0 - w; }
	vec3 j = rnd( q + w * 7.0 + s * 3.0 ); own = j.z; o = ( ( q + 0.5 + ( j - 0.5 ) * 0.7 ) * s - P ) * ( 1.0 - w ); if ( plane ) o -= w * ( dot( o, n ) / dot( n, w ) );
	vec3 e = v + o * mat3( uCam ); vec2 d = ( e.xy / max( - e.z, 1e-3 ) - eye ) * uFocal; return 1.0 - smoothstep( uDot - 0.6, uDot + 0.6, length( d ) );
}
/** Deep blue on the ground, ice at the height of a house, gold in the tall crowns, and towards red whatever is higher still. The legend in src/ui/drone.ts has the same. */
vec3 ramp( float h ) { const vec3 A = vec3( 0.07, 0.33, 0.92 ), B = vec3( 0.14, 0.74, 1.0 ), C = vec3( 0.84, 0.97, 1.0 ), D = vec3( 1.0, 0.85, 0.42 ), E = vec3( 1.0, 0.66, 0.22 ); return h < 4.0 ? mix( A, B, smoothstep( 0.2, 4.0, h ) ) : h < 12.0 ? mix( B, C, ( h - 4.0 ) / 8.0 ) : h < 22.0 ? mix( C, D, ( h - 12.0 ) * 0.1 ) : mix( D, E, smoothstep( 22.0, 42.0, h ) ); }
/** The light itself: a curtain that stands on the ground and goes outwards. What one sees of it before the thing that lies d metres away in the direction D. */
float curtain( vec3 C, vec3 D, float d, float R ) {
	vec2 q = C.xz - uFrom; float a = max( dot( D.xz, D.xz ), 1e-6 ), b = dot( q, D.xz ), e = b * b - a * ( dot( q, q ) - R * R ); if ( e <= 0.0 ) return 0.0; float t = ( - b + sqrt( e ) ) / a; if ( t <= 0.0 || t > d ) return 0.0;
	vec3 Q = C + D * t; float h = Q.y - ground( Q.xz ); if ( h < - 2.0 ) return 0.0; h = max( h, 0.0 ); float far = exp( - t / 700.0 ); return ( 0.42 * exp( - h / 16.0 ) * ( 0.78 + 0.22 * sin( h * 5.0 ) * exp( - t / 60.0 ) ) + 0.6 * exp( - h / ( 0.4 + 0.006 * t ) ) ) * far;
}
void main() {
	vec2 uv = gl_FragCoord.xy * uOut, px = uv * uSize.xy, eye = ( uv * 2.0 - 1.0 ) * uProj.xy; ivec2 p = ivec2( px ); float raw = farness( p ); vec3 C = uCam[ 3 ].xyz, D = normalize( mat3( uCam ) * vec3( eye, - 1.0 ) );
	if ( abs( raw - uFar ) < 1e-6 ) { // the sky: night, and the net of directions
		vec2 g = vec2( atan( D.x, - D.z ), asin( clamp( D.y, - 1.0, 1.0 ) ) ) * 12.0 / 3.14159265, w = fwidth( g ), f = abs( fract( g - 0.5 ) - 0.5 ) / max( w, 1e-4 );
		float a = smoothstep( 160.0, 620.0, uFront ) * ( uBack < 0.0 ? 1.0 : 1.0 - smoothstep( 160.0, 620.0, uBack ) ), l = max( w.x > 0.4 ? 0.0 : 1.0 - f.x, 1.0 - f.y ), glow = curtain( C, D, 1e5, uFront ) + ( uBack < 0.0 ? 0.0 : 0.7 * curtain( C, D, 1e5, uBack ) );
		outColor = vec4( ( mix( vec3( 0.035, 0.105, 0.215 ), vec3( 0.008, 0.024, 0.060 ), smoothstep( 0.0, 0.6, D.y ) ) + ICE * 0.09 * clamp( l, 0.0, 1.0 ) ) * a + ICE * glow, a ); return;
	}
	float d = 1.0 / max( raw * uZ.x + uZ.y, 1e-6 ); vec2 c = vec2( p ) + 0.5; vec3 v = viewPos( c, d ), P = ( uCam * vec4( v, 1.0 ) ).xyz; float m = length( P.xz - uFrom ), in0 = uFront - m, len = length( v ), glow = curtain( C, D, len, uFront ) + ( uBack < 0.0 ? 0.0 : 0.7 * curtain( C, D, len, uBack ) );
	if ( in0 < - 4.0 || ( uBack >= 0.0 && m < uBack - 4.0 ) ) { outColor = vec4( ICE * glow, 0.0 ); return; }
	float l = dist( p - ivec2( 1, 0 ) ), r = dist( p + ivec2( 1, 0 ) ), b = dist( p - ivec2( 0, 1 ) ), t = dist( p + ivec2( 0, 1 ) ), pix = d / uFocal;
	vec3 dx = abs( l - d ) < abs( r - d ) ? v - viewPos( c - vec2( 1.0, 0.0 ), l ) : viewPos( c + vec2( 1.0, 0.0 ), r ) - v, dy = abs( b - d ) < abs( t - d ) ? v - viewPos( c - vec2( 0.0, 1.0 ), b ) : viewPos( c + vec2( 0.0, 1.0 ), t ) - v;
	vec3 N = normalize( cross( dx, dy ) ), n = mat3( uCam ) * N; float face = clamp( - dot( N, v ) / len, 0.05, 1.0 );
	// A plane goes on as it came from one side at least, across as well as up; a crown does not.
	float bend = max( min( abs( l + r - 2.0 * d ), min( abs( l - d ), abs( r - d ) ) ), min( abs( b + t - 2.0 * d ), min( abs( b - d ), abs( t - d ) ) ) ); bool plane = bend < pix * ( 0.6 + 1.4 / face );
	float s = pix * uDot * 3.15 * ( plane ? inversesqrt( face ) : 1.0 ), L = log2( max( s, 0.012 ) ), k0, k1, fine = exp2( floor( L ) ), k = max( spot( P, v, eye, n, fine * 2.0, plane, k1 ), spot( P, v, eye, n, fine, plane, k0 ) * ( 1.0 - fract( L ) ) );
	float light = back( uv ), h = max( P.y - ground( P.xz ), 0.0 ), deep = exp( - d / 1300.0 ), shade = plane ? 0.72 + 0.34 * dot( n, vec3( 0.42, 0.78, - 0.46 ) ) : 0.86; vec3 tone = ramp( h );
	// Edges of what is built, out of the picture itself, and a line for every five metres of height.
	float edge = 0.0, level = 0.0; if ( plane ) { edge = smoothstep( 0.07, 0.30, abs( back( uv + vec2( uOut.x, 0.0 ) ) - back( uv - vec2( uOut.x, 0.0 ) ) ) + abs( back( uv + vec2( 0.0, uOut.y ) ) - back( uv - vec2( 0.0, uOut.y ) ) ) ); float y = P.y * 0.2, w = pix * 0.2 * sqrt( max( 1.0 - n.y * n.y, 0.0 ) ) / face; if ( w < 0.12 && w > 1e-5 ) level = ( 1.0 - smoothstep( 0.6, 1.5, abs( fract( y - 0.5 ) - 0.5 ) / w ) ) * smoothstep( 0.03, 0.12, 1.0 - n.y * n.y ); }
	// Night; in it, blue, the ghost of the thing itself, so that between the points nothing turns brown; the points; the lines.
	vec3 col = mix( vec3( 0.030, 0.090, 0.190 ), vec3( 0.010, 0.032, 0.080 ), deep ) + deep * ( mix( vec3( 0.07, 0.20, 0.42 ), tone, 0.36 ) * shade * ( 0.16 + 1.05 * light ) + tone * ( 0.42 * edge + 0.22 * level + k * ( 0.95 + 0.45 * light ) * ( 0.72 + 0.56 * k1 ) ) );
	// The front of the light: a sharp line on whatever it touches, and behind it a glow that fades. Where reality comes back, the same the other way round.
	float thin = max( 0.16 + ( uBack >= 0.0 ? uBack : uFront ) * 0.0012, 2.4 * pix / face ), a = smoothstep( 0.0, thin * 2.0, in0 ), line = exp( - abs( in0 ) / thin ), wake = 9.0 + uFront * 0.06, after = in0 > 0.0 && uBack < 0.0 ? exp( - in0 / wake ) : 0.0, ring = in0 > 0.0 ? pow( 0.5 + 0.5 * cos( 6.2832 * in0 / ( wake * 0.42 ) ), 22.0 ) * after : 0.0; if ( uBack >= 0.0 ) { float o = m - uBack; a *= smoothstep( 0.0, thin * 2.0, o ); line = max( line * step( 0.0, o ), exp( - abs( o ) / thin ) ); after = max( after, o > 0.0 ? 0.6 * exp( - o / 12.0 ) : 0.0 ); }
	line *= smoothstep( 1.0, 6.0, m ); col += ICE * ( after * after * ( 0.30 + 0.5 * light ) + after * 0.55 * k + ring * 0.38 ); outColor = vec4( min( col, vec3( 1.0 ) ) * a + ICE * ( line + glow ), a );
}`;

export class Lidar implements Over {
  private mat: THREE.RawShaderMaterial; private l = new Float32Array(12); private from = new THREE.Vector3(); /** Seconds since the light set out, and since reality began to come back. */ private t = -1; private u = -1; private going = false; private made: Promise<void> | null = null;
  constructor(private post: PostChain, private renderer: THREE.WebGLRenderer) {
    this.mat = passMaterial('post-lidar', FRAG, { tDepth: { value: null }, tColor: { value: null }, uEmBounceTex: G.uEmBounceTex, uV: { value: null }, uCam: { value: new THREE.Matrix4() }, uL: { value: this.l } }, { transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
  }
  ready(): void { this.made ??= compileAhead(this.renderer, [this.mat]); }
  /** It is asked for, and has not been sent away again. */
  get on(): boolean { return this.going; }
  get reach(): number { return this.t < 0 ? -1 : far(this.t); }
  start(at: THREE.Vector3): void { this.from.copy(at); this.t = 0; this.u = -1; this.going = true; this.post.over = this; }
  /** Reality comes back from where the drone is now; `now`: at once. */
  end(now = false, at: THREE.Vector3 = this.from): void { if (now) { this.going = false; this.t = this.u = -1; if (this.post.over === this) this.post.over = null; return; } if (!this.going) return; this.going = false; this.from.copy(at); this.t = 1e3; this.u = 0; }
  update(dt: number): void { if (this.t < 0) return; this.t += dt; if (this.u >= 0 && far((this.u += dt)) >= FAR) this.end(true); }
  draw(passes: Passes, o: Parameters<Over['draw']>[1]): void {
    if (this.t < 0) return; const u = this.mat.uniforms, l = this.l; u.tDepth.value = o.depth; u.tColor.value = o.color; u.uV.value = o.lens; (u.uCam.value as THREE.Matrix4).copy(o.camera.matrixWorld); l[0] = 1 / o.w; l[1] = 1 / o.h; l[2] = (o.camera.projectionMatrix.elements[5] * o.h) / 2; l[3] = Math.max(1, o.h / 860); l[4] = this.from.x; l[5] = this.from.z; l[6] = this.t > 0 && far(this.t) >= FAR ? 1e6 : far(this.t); l[7] = this.u < 0 ? -1 : far(this.u); l[8] = o.lean ? 0 : o.exposure; l[9] = o.far; l[10] = o.used[0]; l[11] = o.used[1]; passes.next(this.mat, null);
  }
  dispose(): void { this.end(true); this.mat.dispose(); }
}
/** How far the light has come after so many seconds: slowly round the drone, where one can follow it, and then away over the whole campus. */
function far(t: number): number { return Math.min(FAR, 26 * t + 34 * t * t + 6 * t * t * t); }
