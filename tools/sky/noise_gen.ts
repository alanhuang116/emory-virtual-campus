// Build-time generator of the tileable noise that src/sky draws clouds with. Runs on the GPU in dev/sky-noise.html;
// `node tools/sky/bake_noise.mjs` writes the result to public/assets/sky/noise.bin.gz.  All of it is computed, nothing is traced from pictures.
import * as THREE from 'three';
import { colorTarget, passMaterial, type Passes } from '../../src/sky/pass.ts';
import { CIRRUS_SIZE, DETAIL_SIZE, NOISE_STEP, SHAPE_SIZE, WEATHER_SIZE } from '../../src/sky/noise.ts';

const HASH = /* glsl */ `
uvec3 pcg( uvec3 v ) { v = v * 1664525u + 1013904223u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v ^= v >> 16u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; return v; }
vec3 rnd( ivec3 p, int per, uint seed ) { p = ( p % per + per ) % per; return vec3( pcg( uvec3( p ) + seed * uvec3( 73u, 151u, 283u ) ) ) * 2.3283064e-10; }
float perlin( vec3 x, int per, uint seed ) {
	ivec3 i = ivec3( floor( x ) ); vec3 f = fract( x ), u = f * f * f * ( f * ( f * 6.0 - 15.0 ) + 10.0 ); float s = 0.0;
	for ( int k = 0; k < 8; k ++ ) { ivec3 o = ivec3( k & 1, ( k >> 1 ) & 1, k >> 2 ); vec3 w = mix( 1.0 - u, u, vec3( o ) ); s += w.x * w.y * w.z * dot( rnd( i + o, per, seed ) * 2.0 - 1.0, f - vec3( o ) ); }
	return s;
}
/** Inverted cellular noise: 1 at feature points, falling to 0. */
float worley( vec3 x, int per, uint seed ) {
	ivec3 i = ivec3( floor( x ) ); vec3 f = fract( x ); float m = 1.0;
	for ( int k = 0; k < 27; k ++ ) { ivec3 o = ivec3( k % 3, ( k / 3 ) % 3, k / 9 ) - 1; vec3 d = vec3( o ) + rnd( i + o, per, seed ) - f; m = min( m, dot( d, d ) ); }
	return 1.0 - sqrt( m );
}
float remap( float v, float a, float b, float c, float d ) { return c + ( v - a ) / ( b - a ) * ( d - c ); }
`;

/** r = billowy cumulus shape (Perlin–Worley eroded by finer cells). */
const SHAPE_FRAG = /* glsl */ `${HASH} uniform float uSlice, uSize; uniform int uF;
void main() {
	vec3 p = vec3( gl_FragCoord.xy, uSlice + 0.5 ) / uSize; int f = uF;
	float pf = 0.0, a = 0.5; for ( int o = 0; o < 4; o ++ ) { pf += a * perlin( p * float( f << o ), f << o, uint( o ) ); a *= 0.5; }
	pf = clamp( 0.5 + pf * 1.05, 0.0, 1.0 );
	float w0 = worley( p * float( f * 2 ), f * 2, 11u ), w1 = worley( p * float( f * 4 ), f * 4, 12u ), w2 = worley( p * float( f * 8 ), f * 8, 13u );
	float bil = clamp( remap( pf, ( w0 * 0.6 + w1 * 0.28 + w2 * 0.12 ) - 1.0, 1.0, 0.0, 1.0 ), 0.0, 1.0 );
	outColor = vec4( clamp( ( bil - 0.44 ) / 0.42, 0.0, 1.0 ), 0.0, 0.0, 1.0 );
}`;
const DETAIL_FRAG = /* glsl */ `${HASH} uniform float uSlice, uSize; uniform int uF;
void main() {
	vec3 p = vec3( gl_FragCoord.xy, uSlice + 0.5 ) / uSize; int f = uF;
	outColor = vec4( worley( p * float( f ), f, 21u ) * 0.55 + worley( p * float( f * 2 ), f * 2, 22u ) * 0.3 + worley( p * float( f * 4 ), f * 4, 23u ) * 0.15, 0.0, 0.0, 1.0 );
}`;

/** Weather map over one tile: r = cumulus field and g = stratus field, both equalised so that `value > 1 − c` covers the fraction c; b = height variation; a = slow large-scale variation. */
const WEATHER_FRAG = /* glsl */ `${HASH} uniform float uSize;
float fbm( vec2 p, int f, int n, float gain, uint s ) { float v = 0.0, a = 1.0, w = 0.0; for ( int o = 0; o < n; o ++ ) { v += a * perlin( vec3( p * float( f << o ), 0.37 + float( s ) ), f << o, s + uint( o ) ); w += a * a; a *= gain; } return v / sqrt( w ); }
float cdf( float x ) { return 1.0 / ( 1.0 + exp( - 1.7 * x ) ); }
void main() {
	vec2 p = gl_FragCoord.xy / uSize;
	vec2 q = p + 0.018 * vec2( fbm( p, 5, 3, 0.55, 40u ), fbm( p, 5, 3, 0.55, 50u ) );
	float cu = fbm( q, 5, 5, 0.62, 60u ), big = fbm( p, 2, 2, 0.5, 70u ), cell = worley( vec3( q * 9.0, 0.5 ), 9, 75u );
	float st = fbm( p + 0.03 * vec2( fbm( p, 3, 2, 0.5, 80u ), fbm( p, 3, 2, 0.5, 85u ) ), 4, 5, 0.6, 90u );
	outColor = vec4( cdf( ( cu * 3.4 + ( cell - 0.52 ) * 3.0 + big * 1.4 ) / 1.25 ), cdf( st * 4.2 ), cdf( fbm( p, 7, 3, 0.6, 100u ) * 4.2 ), cdf( big * 4.2 ) );
}`;


/** Wind direction aloft (xy) and the cells in which ice forms (z): sparse, clustered, of many sizes. */
const SEED_FRAG = /* glsl */ `${HASH} uniform float uSize;
float fbm( vec2 p, int f, int n, float g, uint s ) { float v = 0.0, a = 1.0, w = 0.0; for ( int o = 0; o < n; o ++ ) { v += a * perlin( vec3( p * float( f << o ), 0.61 + float( s ) ), f << o, s + uint( o ) ); w += a * a; a *= g; } return v / sqrt( w ); }
void main() {
	vec2 p = gl_FragCoord.xy / uSize; float th = fbm( p, 2, 3, 0.45, 5u ) * 1.5 + 0.10 * fbm( p, 24, 3, 0.6, 9u );
	float patchy = smoothstep( - 0.05, 0.55, fbm( p + 0.05 * vec2( fbm( p, 4, 2, 0.5, 11u ), fbm( p, 4, 2, 0.5, 15u ) ), 4, 4, 0.6, 21u ) ), s = 0.0;
	for ( int j = 0; j < 4; j ++ ) { int f = 22 << j; float c = perlin( vec3( p * float( f ), 0.3 ), f, 31u + uint( j ) ) * 0.7 + 0.45 * perlin( vec3( p * float( f / 2 ), 0.8 ), f / 2, 41u + uint( j ) ); s += pow( max( c * 2.2 - 0.28, 0.0 ), 1.6 ) * pow( 0.86, float( j ) ); }
	outColor = vec4( cos( th ), sin( th ), s * ( 0.12 + patchy ), 1.0 );
}`;
/** Crystals fall out of the cells and are drawn out by the wind shear: a head, and a tail that spreads and fades. r = streaks, g = soft veil, b = patchiness. */
const TRAIL_FRAG = /* glsl */ `${HASH} uniform sampler2D tSeed; uniform float uSize;
float fbm( vec2 p, int f, int n, float g, uint s ) { float v = 0.0, a = 1.0, w = 0.0; for ( int o = 0; o < n; o ++ ) { v += a * perlin( vec3( p * float( f << o ), 0.61 + float( s ) ), f << o, s + uint( o ) ); w += a * a; a *= g; } return v / sqrt( w ); }
void main() {
	vec2 p = gl_FragCoord.xy / uSize, a = p; float s = 0.0, long_ = 0.0, w = 0.0; const float dt = 0.0011;
	for ( int i = 0; i < 420; i ++ ) { float t = float( i ) * dt, k = exp( - t / 0.075 ); vec4 c = textureLod( tSeed, a, log2( 1.0 + t * 44.0 ) ); s += k * c.z; long_ += exp( - t / 0.2 ) * textureLod( tSeed, a, 3.5 ).z; w += k; a -= c.xy * dt; }
	float veil = fbm( p + 0.06 * vec2( fbm( p, 3, 3, 0.5, 71u ), fbm( p, 3, 3, 0.5, 75u ) ), 3, 6, 0.62, 81u );
	outColor = vec4( s / w, long_ / 140.0, 0.5 + 0.9 * veil, 1.0 );
}`;
const LEVELS_FRAG = /* glsl */ `uniform sampler2D tSrc; uniform float uSize; void main() { vec4 c = textureLod( tSrc, gl_FragCoord.xy / uSize, 0.0 ); outColor = vec4( pow( clamp( ( c.r - 0.011 ) * 6.5, 0.0, 1.0 ), 0.8 ), pow( clamp( ( c.g - 0.008 ) * 9.0, 0.0, 1.0 ), 0.9 ), clamp( c.b, 0.0, 1.0 ), 1.0 ); }`;

export interface NoiseTargets { shape: THREE.WebGL3DRenderTarget; detail: THREE.WebGL3DRenderTarget; weather: THREE.WebGLRenderTarget; cirrus: THREE.WebGLRenderTarget }
export function generateNoise(passes: Passes): NoiseTargets {
  const volume = (size: number) => { const t = new THREE.WebGL3DRenderTarget(size, size, size, { type: THREE.UnsignedByteType, format: THREE.RGBAFormat, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }); t.texture.wrapS = t.texture.wrapT = t.texture.wrapR = THREE.RepeatWrapping; return t; };
  const flat = (size: number, o: THREE.RenderTargetOptions = {}) => colorTarget(size, size, { type: THREE.UnsignedByteType, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, ...o });
  const out = { shape: volume(SHAPE_SIZE), detail: volume(DETAIL_SIZE), weather: flat(WEATHER_SIZE), cirrus: flat(CIRRUS_SIZE) };
  for (const [rt, frag, f] of [[out.shape, SHAPE_FRAG, 5], [out.detail, DETAIL_FRAG, 4]] as const) { const m = passMaterial('noise', frag, { uSlice: { value: 0 }, uSize: { value: rt.width }, uF: { value: f } }); for (let z = 0; z < rt.depth; z++) { m.uniforms.uSlice.value = z; passes.draw(m, rt, z); } }
  passes.draw(passMaterial('weather', WEATHER_FRAG, { uSize: { value: WEATHER_SIZE } }), out.weather);
  const seed = flat(2048, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }), trail = flat(CIRRUS_SIZE, { type: THREE.HalfFloatType });
  passes.draw(passMaterial('seed', SEED_FRAG, { uSize: { value: 2048 } }), seed); passes.draw(passMaterial('trail', TRAIL_FRAG, { tSeed: { value: seed.texture }, uSize: { value: CIRRUS_SIZE } }), trail); passes.draw(passMaterial('levels', LEVELS_FRAG, { tSrc: { value: trail.texture }, uSize: { value: CIRRUS_SIZE } }), out.cirrus);
  return out;
}

/** Planar bytes; each sample minus a prediction from its neighbours (Lorenzo predictor), which gzip packs well. Must match CloudNoise in src/sky/noise.ts. */
export function packNoise(r: THREE.WebGLRenderer, n: NoiseTargets): Uint8Array {
  const parts: Uint8Array[] = []; const plane = (b: Uint8Array, s: number, depth: number, stride: number, channel: number) => {
    const o = new Uint8Array(s * s * depth), v = (x: number, y: number, z: number) => (x < 0 || y < 0 || z < 0 ? 0 : b[((z * s + y) * s + x) * stride + channel]);
    for (let z = 0, i = 0; z < depth; z++) for (let y = 0; y < s; y++) for (let x = 0; x < s; x++, i++) o[i] = (v(x, y, z) - v(x - 1, y, z) - v(x, y - 1, z) - v(x, y, z - 1) + v(x - 1, y - 1, z) + v(x - 1, y, z - 1) + v(x, y - 1, z - 1) - v(x - 1, y - 1, z - 1)) & 255; parts.push(o);
  };
  const gl = r.getContext() as WebGL2RenderingContext;
  for (const t of [n.shape, n.detail]) { const s = t.width, all = new Uint8Array(s * s * s * 4); for (let z = 0; z < s; z++) { r.setRenderTarget(t, z); gl.readPixels(0, 0, s, s, gl.RGBA, gl.UNSIGNED_BYTE, all, z * s * s * 4); } r.setRenderTarget(null); for (let i = 0; i < all.length; i += 4) all[i] = Math.round(all[i] / NOISE_STEP); plane(all, s, s, 4, 0); }
  for (const [t, channels] of [[n.weather, 4], [n.cirrus, 3]] as const) { const s = t.width, b = new Uint8Array(s * s * 4); r.readRenderTargetPixels(t, 0, 0, s, s, b); for (let c = 0; c < channels; c++) plane(b, s, 1, 4, c); }
  const out = new Uint8Array(parts.reduce((a, p) => a + p.length, 0)); let at = 0; for (const p of parts) { out.set(p, at); at += p.length; } return out;
}
