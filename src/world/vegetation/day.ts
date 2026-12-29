import * as THREE from 'three';
import { G } from '../../render/globals.ts';

/**
 * The light of the day in few numbers, worked out once a frame for everything that grows. Sky light on a surface needs nine coefficients and squares of the normal; plants ask for it only in
 * directions that look up, down or sideways, and in each of these ranges a straight line through it is as good. It costs three instructions instead of thirteen, in every program and for every corner.
 */
/** The nine functions that uEmSH is multiplied with, see emSkyIrradiance. */
const terms = (x: number, y: number, z: number): number[] => [0.886227, 1.023328 * y, 1.023328 * z, 1.023328 * x, 0.858086 * x * y, 0.858086 * y * z, 0.743125 * z * z - 0.247708, 0.858086 * x * z, 0.429043 * (x * x - y * y)];
/** The line that lies closest to the light on surfaces whose normals have these heights (weight, height), all round the compass: factors of the nine coefficients for x, y, z and the constant. */
function line(rings: readonly (readonly [number, number])[]): Float64Array {
  const M = new Float64Array(36), N = 8; let xx = 0, yy = 0, y1 = 0, one = 0; for (const [w, y] of rings) for (let i = 0; i < N; i++) {
    const r = Math.sqrt(Math.max(0, 1 - y * y)), a = (i * 2 * Math.PI) / N, x = r * Math.cos(a), z = r * Math.sin(a), t = terms(x, y, z); xx += w * x * x; yy += w * y * y; y1 += w * y; one += w; for (let k = 0; k < 9; k++) { M[k] += w * x * t[k]; M[9 + k] += w * y * t[k]; M[18 + k] += w * z * t[k]; M[27 + k] += w * t[k]; }
  }
  const det = yy * one - y1 * y1; for (let k = 0; k < 9; k++) { const a = M[9 + k], b = M[27 + k]; M[k] /= xx; M[18 + k] /= xx; M[9 + k] = (a * one - b * y1) / det; M[27 + k] = (b * yy - a * y1) / det; } return M;
}
const LINES = [line([[1, 1], [1.5, 0.88], [1, 0.6]]), line([[1, -1], [1.5, -0.88], [1, -0.6]]), line([[0.6, -0.5], [1, -0.15], [1.5, 0.1], [1, 0.35], [0.6, 0.7]])];

/** 0 to 2 sky light on what looks up, 3 to 5 down, 6 to 8 sideways, each as red, green, blue over ( x, y, z, 1 ) | 9 sunlight on level ground, density of the haze at the height of the eye | 10 sky light on level ground, how fast the haze thins out upwards | 11 where to look into the picture of the clouds. */
export const uDay = { value: Array.from({ length: 12 }, () => new THREE.Vector4()) };

/** Once a frame. `y` = height of the eye. */
export function daylight(y: number): void {
  const d = uDay.value, h = G.uEmSH.value; for (let s = 0; s < 3; s++) { const M = LINES[s]; for (let c = 0; c < 3; c++) { const v = d[s * 3 + c]; let X = 0, Y = 0, Z = 0, W = 0; for (let k = 0; k < 9; k++) { const e = c === 0 ? h[k].x : c === 1 ? h[k].y : h[k].z; X += M[k] * e; Y += M[9 + k] * e; Z += M[18 + k] * e; W += M[27 + k] * e; } v.set(X, Y, Z, W); } }
  const L = G.uEmSunDir.value, C = G.uEmSunColor.value, up = Math.max(L.y, 0), F = G.uEmFog.value, X = G.uEmCloudXf.value, k = X.x / Math.max(L.y, 0.12); d[9].set(C.r * up, C.g * up, C.b * up, F.x * Math.exp(Math.min(4, Math.max(-8, -(y - F.z) * F.y))));
  const sky = (c: 'x' | 'y' | 'z'): number => Math.max(0, h[0][c] * 0.886227 + h[1][c] * 1.023328 - h[6][c] * 0.247708 - h[8][c] * 0.429043); d[10].set(sky('x'), sky('y'), sky('z'), F.y); d[11].set(L.x * k * 900 + X.y, L.z * k * 900 + X.z, -L.x * k, -L.z * k);
}

/** Random numbers for `grain`: one at every whole number and softly from one to the next, as emNoise makes them with thirty times the instructions. Repeats after 128. */
export const tGrain = { value: grains() };
function grains(): THREE.DataTexture { const n = 128, d = new Uint8Array(n * n), r = (v: number): number => v - Math.floor(v); for (let i = 0; i < d.length; i++) { let a = r((i % n) * 0.1031), b = r(Math.floor(i / n) * 0.1031), c = a; const s = a * (b + 33.33) + b * (c + 33.33) + c * (a + 33.33); a += s; b += s; c += s; d[i] = Math.round(r((a + b) * c) * 255); } const t = new THREE.DataTexture(d, n, n, THREE.RedFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = t.minFilter = THREE.LinearFilter; t.needsUpdate = true; return t; }

/** Goes after EM_PARS. */
export const DAY = /* glsl */ `
uniform vec4 uDay[ 12 ]; uniform sampler2D tGrain; float baked = 1.0; vec3 ground = vec3( 0.2116, 0.2401, 0.1444 ); // of the last place asked about: 0 where the campus has no map of the open sky, and the colour of what lies around
vec3 skyUp( vec3 n ) { vec4 q = vec4( n, 1.0 ); return max( vec3( dot( uDay[ 0 ], q ), dot( uDay[ 1 ], q ), dot( uDay[ 2 ], q ) ), 0.0 ); }
vec3 skyDown( vec3 n ) { vec4 q = vec4( n, 1.0 ); return max( vec3( dot( uDay[ 3 ], q ), dot( uDay[ 4 ], q ), dot( uDay[ 5 ], q ) ), 0.0 ); }
vec3 skySide( vec3 n ) { vec4 q = vec4( n, 1.0 ); return max( vec3( dot( uDay[ 6 ], q ), dot( uDay[ 7 ], q ), dot( uDay[ 8 ], q ) ), 0.0 ); }
/** How much of the sky is open at a point, as emVisCoeffs: V( n ) = x + dot( yzw, n ). */
vec4 skyAt( vec3 wp ) {
	vec2 q = ( wp.xz - uEmBounceBox.xy ) * uEmBounceBox.zw, e = min( q, 1.0 - q ); vec4 a = textureLod( uEmBounceTex, q, 0.0 ); baked = uEmVisGround.w * smoothstep( 0.0, 0.02, min( e.x, e.y ) ); ground = mix( a.rgb * a.rgb, vec3( 0.70, 0.72, 0.76 ), 0.7 * uEmWeather.z );
	vec4 t = textureLod( uEmVisTex, vec3( q, min( log2( 1.0 + max( wp.y - a.a * uEmVisGround.y - uEmVisGround.x, 0.0 ) / 6.0 ) * uEmVisGround.z, 1.0 ) * 0.916667 + 0.0416667 ), 0.0 ); return mix( vec4( 0.5, 0.0, 0.5, 0.0 ), vec4( t.a, t.rgb - 0.50196 ), baked );
}
/** Light that comes back from the surroundings where they hide the sky. c = skyAt there, cloud = 1 where none hides the sun; to be multiplied by 1 - V( n ). */
vec3 thrown( vec4 c, float cloud ) { float o = clamp( c.x + c.z, 0.0, 1.0 ); return ground * ( uDay[ 9 ].rgb * ( cloud * o * ( 0.25 + 0.55 * o ) ) + uDay[ 10 ].rgb * ( 0.25 + 0.75 * o ) ); }
/** Share of the sunlight that the clouds let through. */
float clouds( vec3 wp ) { return mix( 1.0, textureLod( uEmCloudTex, wp.xz * uEmCloudXf.x + uDay[ 11 ].xy + uDay[ 11 ].zw * wp.y, 0.0 ).r, uEmCloudXf.w ); }
/** The lamps at a point so many metres above the ground: the vector to their light, as long as it is strong there, its colour, and how much of that is white. */
float lampWhite = 0.0; vec3 lampHue = vec3( 0.0 ); vec3 lamps( vec3 wp, float high ) { if ( uEmNight <= 0.0 ) return vec3( 0.0, 1e-5, 0.0 ); vec4 g = emLampMap( wp.xz ); lampHue = emLampHue( g.w ); lampWhite = clamp( g.w * 0.5 - 3.0, 0.0, 1.0 ); return emLampUp( g, max( high, 0.0 ) ) + vec3( 0.0, 1e-5, 0.0 ); }
/** The air between the eye and a point, v = from the eye to it, d = how far: rgb what the air adds, a what it lets through. */
vec4 air( vec3 v, float d ) {
	float x = clamp( v.y * uDay[ 10 ].w, - 1.5, 12.0 ), s = max( dot( v, uEmSunDir ) / d, 0.0 ), t = exp( - uDay[ 9 ].w * d / ( 1.0 + x * ( 0.5 + x * 0.0833 ) ) ); s *= s; s *= s;
	return vec4( ( uEmFogColor + uEmFogSun * ( uEmFog.w * s * ( 0.35 + 0.65 * s * s ) ) ) * ( 1.0 - t ), t );
}
/** Light of sky and surroundings on a surface: sky = sky light in the direction n, c = skyAt, back = thrown. */
vec3 around( vec3 sky, vec3 n, vec4 c, vec3 back ) { float v = clamp( c.x + dot( c.yzw, n ), 0.0, 1.0 ); return sky * min( v / max( 0.5 + 0.5 * n.y, 0.08 ), 1.15 ) + back * ( 1.0 - v ); }
#ifdef RINGS // the closer model of the foot of a trunk would have one texture too many: the same numbers reckoned out
	float grain( vec2 p ) { vec2 i = floor( p ), f = p - i, a = mod( i, 128.0 ), b = mod( i + 1.0, 128.0 ); f *= f * ( 3.0 - 2.0 * f ); return mix( mix( emHash12( a ), emHash12( vec2( b.x, a.y ) ), f.x ), mix( emHash12( vec2( a.x, b.y ) ), emHash12( b ), f.x ), f.y ); }
#else
	float grain( vec2 p ) { vec2 i = floor( p ), f = p - i; f *= f * ( 3.0 - 2.0 * f ); return textureLod( tGrain, ( i + f + 0.5 ) * 0.0078125, 0.0 ).r; }
#endif
/** Smooth step from 0 to 1 over the range 0 … 1. */
float ease( float x ) { x = clamp( x, 0.0, 1.0 ); return x * x * ( 3.0 - 2.0 * x ); }
`;
