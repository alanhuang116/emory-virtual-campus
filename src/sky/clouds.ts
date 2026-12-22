import * as THREE from 'three';
import { colorTarget, passMaterial, type Passes, type Uniforms } from './pass.ts';
import type { CloudNoise } from './noise.ts';

/**
 * Clouds are ray-marched into a map of the upper hemisphere, a few tiles per frame, instead of on screen. Nothing on the ground can
 * disturb the result (no ghosting behind leaves, no crawling noise), and the cost per frame is tiny. Finished maps are keyframes:
 * the dome shows a cross-fade of the last two, each shifted along the wind to where the clouds are now.
 *
 * The maps store lighting *factors* (sun, sky, ground, transmittance), not colours, so that dawn and dusk recolour without re-marching.
 */
export const CLOUD_TILE = 12288;                // metres after which the cloud field repeats
const SHADOW = 512, STRIPS = 16;                // size of the shadow map and the number of slices it is drawn in
const SHADOW_PLANE = 900;                       // must match emCloudShadow() in globals.ts

export interface CloudParams {
  /** Fraction of sky covered, 0–1. */
  cover: number;
  /** 0 = fair-weather cumulus … 1 = closed stratus deck. */
  stratus: number;
  /** Metres above ground. */
  base: number; thickness: number;
  /** Extinction of the densest parts, 1/m. */
  density: number;
  /** 0 smooth … 1 ragged edges. */
  ragged: number;
  /** 0 ordinary … 1 thunderstorm: darkest overhead, paler toward the horizon. */
  gloom: number;
}

const FIELD = /* glsl */ `
#define PI 3.14159265
uniform sampler3D tShape, tDetail; uniform sampler2D tWeather;
uniform vec4 uCloudA;  // cover, stratus, base, thickness
uniform vec4 uCloudB;  // extinction, raggedness, evolve (m), gloom
uniform vec2 uCloudOrigin; // position of the viewer in cloud space, metres
uniform vec3 uSunL;    // toward the light that shines on the clouds
float sat( float x ) { return clamp( x, 0.0, 1.0 ); }
/** Implicit cloud body: positive inside. q = cloud-space metres (xz) and height above ground (y). */
vec4 gW; float gTop;   // weather map and cloud height at the last point asked about
float body( vec3 q, out float y ) {
	vec4 w = textureLod( tWeather, q.xz / ${CLOUD_TILE.toFixed(1)}, 0.0 );
	float cover = uCloudA.x, st = uCloudA.y;
	float base = uCloudA.z + ( w.b - 0.5 ) * mix( 70.0, 260.0, st );
	float lc = sat( ( w.r - 1.0 + cover * 1.04 ) / 0.34 ), ls = sat( ( w.g - 1.0 + cover * 1.25 ) / 0.45 );
	float top = uCloudA.w * mix( ( 0.2 + 0.8 * lc ) * ( 0.6 + 0.4 * w.b ), 0.55 + 0.45 * w.a, st );
	y = ( q.y - base ) / top; gW = w; gTop = top;
	float cu = sqrt( lc ) * 1.12 - y * y * 0.9 - 0.12, sc = min( ls * 1.4, 1.2 ) - 0.35 * smoothstep( 0.55, 1.0, y );
	float edge = smoothstep( 0.0, 0.045, y ) * smoothstep( 1.12, 0.9, y );
	return mix( lc > 0.0 ? cu : - 1.0, ls > 0.0 ? sc : - 1.0, st ) * edge - ( 1.0 - edge ) * 0.6;
}
float shapeAt( vec3 q, float lod ) {
	q.y += uCloudB.z; return textureLod( tShape, q / ${(CLOUD_TILE / 4).toFixed(1)}, lod ).r * 0.66 + textureLod( tShape, q.zxy / ${(CLOUD_TILE / 13).toFixed(1)}, lod + 1.0 ).r * 0.34;
}
/** Cloud surface as an implicit function, positive inside; never smaller than implicit() − carve(). */
float implicit( vec3 q, float lod, out float y ) { float b = body( q, y ); return b <= - 0.05 ? b : b - 0.72 * ( 1.0 - shapeAt( q, lod ) ); }
/** Fine structure in two scales: billows like cauliflower on top, torn wisps near the base. */
float carve( vec3 q, float y, float lod ) {
	q.y += uCloudB.z * 2.3; float up = sat( 0.15 + y * 3.0 ), e = textureLod( tDetail, q / ${(CLOUD_TILE / 28).toFixed(1)}, lod ).r;
	q += ( e - 0.5 ) * vec3( 55.0, 38.0, - 47.0 );                                                                     // stretches the cells, so that they stop looking like balls
	float g = lod < 2.5 ? textureLod( tDetail, q.yzx / ${(CLOUD_TILE / 101).toFixed(1)}, lod + 1.2 ).r : 0.5; e = mix( 1.0 - e, e, up ) * 0.64 + mix( 1.0 - g, g, up ) * 0.36;
	return ( 1.0 - e ) * mix( 0.4, 0.62, uCloudB.y );
}
#define CARVE_MEAN 0.24
float steep() { return mix( 9.0, 3.6, uCloudB.y ); }
float coarse( vec3 q, float lod, out float y ) { return sat( ( implicit( q, lod, y ) - CARVE_MEAN ) * steep() ); }
/** Mean density while the implicit function runs linearly from a to b: exact, so the march shows no slices and needs no noise. */
float ramp( float f, float k ) { return f <= 0.0 ? 0.0 : f * k < 1.0 ? 0.5 * k * f * f : f - 0.5 / k; }
float meanDensity( float a, float b, float k ) { float d = b - a; return abs( d ) < 0.004 ? sat( 0.5 * ( a + b ) * k ) : ( ramp( b, k ) - ramp( a, k ) ) / d; }
`;

const MARCH_FRAG = /* glsl */ `${FIELD}
uniform float uSize; uniform int uSteps, uLightSteps;
const float R = 6360000.0;
float shell( float s, float h ) { float c = ( 2.0 * h + h * h / R ) / R; return R * c / ( s + sqrt( s * s + c ) ); }
float hg( float c, float g ) { return ( 1.0 - g * g ) / ( 4.0 * PI * pow( 1.0 + g * g - 2.0 * g * c, 1.5 ) ); }
/** Optical depth toward the sun; steps grow so that both the crisp edge and the whole cloud count. */
float sunDepth( vec3 q, float f, float lod, float k ) {
	float s = 0.0, t = 0.0, dt = 20.0, y, a = f;
	for ( int i = 0; i < uLightSteps; i ++ ) {
		t += dt; vec3 p = q + uSunL * t; float b = - 0.3; if ( p.y < uCloudA.z + uCloudA.w * 1.12 ) { b = implicit( p, lod + float( i ) * 0.5, y ); b -= i < 2 && b > - 0.05 ? carve( p, y, lod + float( i ) ) : CARVE_MEAN; }
		s += meanDensity( a, b, k ) * dt; a = b; dt *= 2.0; if ( p.y > uCloudA.z + uCloudA.w * 1.12 ) break;
	}
	return s * uCloudB.x;
}
void main() {
	vec2 e = gl_FragCoord.xy / uSize * 2.0 - 1.0; vec2 a = vec2( e.x + e.y, e.x - e.y ) * 0.5; vec3 d = normalize( vec3( a.x, max( 1.0 - abs( a.x ) - abs( a.y ), 0.0 ) + 1e-4, a.y ) );
	float lo = uCloudA.z - mix( 35.0, 130.0, uCloudA.y ), hi = uCloudA.z + uCloudA.w * 1.1 + mix( 35.0, 130.0, uCloudA.y ); float t = shell( d.y, lo ), t1 = min( shell( d.y, hi ), 60000.0 );
	float cs = dot( d, uSunL ), pf = 0.78 * hg( cs, 0.86 ) + 0.22 * hg( cs, - 0.12 ), pm = 0.6 * hg( cs, 0.45 ) + 0.4 * 0.0796, k = steep(), thin = ( hi - lo ) / 24.0, limb = mix( ( 1.0 + 2.0 * d.y ) * 0.4286, 0.45 + 1.5 * exp( - 3.2 * d.y ), uCloudB.w );   // limb: a closed deck looks brighter overhead than toward the horizon, a thunderstorm the other way round
	float T = 1.0, was = - 0.3, dt = 0.0; vec3 S = vec3( 0.0 );
	for ( int i = 0; i < uSteps; i ++ ) {
		if ( t > t1 || T < 0.012 ) break;
		float cstep = max( thin, t * 0.011 ), fstep = max( 7.0, cstep * 0.2 ), y; vec3 q = vec3( uCloudOrigin.x + d.x * t, t * d.y + t * t * ( 1.0 - d.y * d.y ) / ( 2.0 * R ), uCloudOrigin.y + d.z * t );
		float lod = clamp( log2( t * 0.0017 / 24.0 ), 0.0, 4.0 ), f0 = implicit( q, lod, y ), f = f0 - ( f0 > - 0.05 ? carve( q, y, lod ) : CARVE_MEAN );
		if ( f > 0.0 || was > 0.0 ) {
			float ext = meanDensity( was, f, k ) * uCloudB.x * mix( 0.4, 1.0, smoothstep( 0.0, 0.45, y ) ), tr = exp( - ext * dt );       // droplets grow with height: soft base, crisp top
			float yy = sat( y ), st = uCloudA.y, thru = 1.0;
			if ( st > 0.0 ) { // diffuse light coming down through a closed deck of uneven thickness
				float n = 0.5 * gW.r + 0.3 * gW.a + 0.35 * textureLod( tShape, vec3( q.x, q.z, 0.37 ) / 5200.0, 1.0 ).r - 0.55; thru = 1.0 / ( 1.0 + 0.10 * uCloudB.x * gTop * ( 1.0 - 0.8 * yy ) * exp( mix( 1.6, 3.4, uCloudB.y ) * n ) ) * limb;
			}
			float od = st < 1.0 ? sunDepth( q, f, lod, k ) : 0.0, deep = 1.0 - 0.45 * exp( - max( f0, 0.0 ) * 7.0 );                       // thin rims gather less multiply-scattered light
			float direct = mix( pf * exp( - od ) + pm * 0.5 * exp( - od * 0.35 ) + 0.27 * deep * ( 0.55 * exp( - od * 0.16 ) + 0.45 / ( 1.0 + od * 0.12 ) ), 0.318 * max( uSunL.y, 0.0 ) * thru, st );
			float sky = 0.318 * mix( mix( 0.32, 1.0, yy ), thru, st ), gnd = 0.318 * ( 1.0 - yy ) * ( 1.0 - yy ) * mix( 0.6, 0.35, st );
			S += T * ( 1.0 - tr ) * vec3( direct, sky, gnd ); T *= tr;
		}
		was = f; dt = f0 < 0.0 ? clamp( - f0 * 130.0, fstep, cstep ) : fstep * ( f > 0.2 ? 1.8 : 1.0 ); t += dt;     // the implicit function falls by about 1 in 130 m: walk by that distance, finely near the surface
	}
	float k1 = 1.0 / max( 1.0 - T, 1e-4 ); T = max( 0.0, ( T - 0.012 ) / 0.988 ); outColor = vec4( S * ( 1.0 - T ) * k1, T );   // what the march stopped short of counts as cloud
}`;

/** Transmittance of the cloud field along the sun ray through each point of the 900 m plane, one full tile, wrapping. */
const SHADOW_FRAG = /* glsl */ `${FIELD} uniform vec2 uSlope; uniform float uSize;
void main() {
	vec2 p = gl_FragCoord.xy / uSize * ${CLOUD_TILE.toFixed(1)}; float lo = uCloudA.z - 60.0, hi = uCloudA.z + uCloudA.w * 1.05, n = 14.0, od = 0.0, y;
	for ( float i = 0.5; i < n; i += 1.0 ) { float h = mix( lo, hi, i / n ); od += coarse( vec3( p.x + uSlope.x * ( h - ${SHADOW_PLANE.toFixed(1)} ), h, p.y + uSlope.y * ( h - ${SHADOW_PLANE.toFixed(1)} ) ), 1.5, y ); }
	od *= ( hi - lo ) / n * sqrt( 1.0 + dot( uSlope, uSlope ) ) * uCloudB.x;
	outColor = vec4( mix( exp( - od * 0.7 ), 1.0, 0.72 * smoothstep( 2.5, 7.0, length( uSlope ) ) ) );   // a low sun shines in underneath the clouds
}`;
const MIX_FRAG = 'uniform sampler2D a, b; uniform float k; uniform float uSize; void main() { vec2 u = gl_FragCoord.xy / uSize; outColor = mix( textureLod( a, u, 0.0 ), textureLod( b, u, 0.0 ), k ); }';

/** GLSL: cloud factors toward d (unit, d.y ≥ 0): rgb = light factors (sun, sky, ground), a = transmittance. */
export const CLOUD_LOOKUP = /* glsl */ `
uniform sampler2D tCloud0, tCloud1; uniform vec4 uCloudShift; uniform float uCloudMix;
vec2 hemiUv( vec3 d ) { d.y = max( d.y, 0.0 ); vec2 p = d.xz / ( abs( d.x ) + d.y + abs( d.z ) ); return vec2( p.x + p.y, p.x - p.y ) * 0.5 + 0.5; }
vec4 cloudAt( vec3 d ) {
	vec3 a = d, b = d; float y = max( d.y, 0.0 ); a.xz += uCloudShift.xy * y; b.xz += uCloudShift.zw * y;
	return mix( textureLod( tCloud0, hemiUv( a ), 0.0 ), textureLod( tCloud1, hemiUv( b ), 0.0 ), uCloudMix );
}
`;

interface Key { map: THREE.WebGLRenderTarget; shadow: THREE.WebGLRenderTarget; x: number; z: number; alt: number }
export interface CloudQuality { size: number; steps: number; lightSteps: number; tiles: number }

export class Clouds {
  readonly shadow = colorTarget(512, 512, { type: THREE.UnsignedByteType, format: THREE.RedFormat, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping });
  readonly lookup = { tCloud0: { value: null as THREE.Texture | null }, tCloud1: { value: null as THREE.Texture | null }, uCloudShift: { value: new THREE.Vector4() }, uCloudMix: { value: 0 } };
  /** Advection of the cloud field relative to the world, metres. */
  readonly drift = new THREE.Vector2();
  private keys: Key[] = []; private tile = 0; private evolve = 0; private shadowMixed = -1; private solo = false;
  private field = { tShape: { value: null as THREE.Texture | null }, tDetail: { value: null as THREE.Texture | null }, tWeather: { value: null as THREE.Texture | null }, uCloudA: { value: new THREE.Vector4() }, uCloudB: { value: new THREE.Vector4() }, uCloudOrigin: { value: new THREE.Vector2() }, uSunL: { value: new THREE.Vector3(0, 1, 0) } };
  private march: THREE.RawShaderMaterial; private shade: THREE.RawShaderMaterial; private blend: THREE.RawShaderMaterial;

  constructor(private passes: Passes, noise: CloudNoise, private q: CloudQuality) {
    this.field.tShape.value = noise.shape; this.field.tDetail.value = noise.detail; this.field.tWeather.value = noise.weather;
    const f = this.field as unknown as Uniforms;
    this.march = passMaterial('cloud-march', MARCH_FRAG, { ...f, uSize: { value: q.size }, uSteps: { value: q.steps }, uLightSteps: { value: q.lightSteps } });
    this.shade = passMaterial('cloud-shadow', SHADOW_FRAG, { ...f, uSlope: { value: new THREE.Vector2() }, uSize: { value: 512 } });
    this.blend = passMaterial('cloud-mix', MIX_FRAG, { a: { value: null }, b: { value: null }, k: { value: 0 }, uSize: { value: 512 } });
    this.setQuality(q);
  }
  get materials(): THREE.Material[] { return [this.march, this.shade, this.blend]; }
  setQuality(q: CloudQuality): void {
    this.q = q; for (const k of this.keys) { k.map.dispose(); k.shadow.dispose(); }
    this.keys = [0, 1, 2].map(() => ({ map: colorTarget(q.size, q.size), shadow: colorTarget(512, 512, { type: THREE.UnsignedByteType, format: THREE.RedFormat }), x: 0, z: 0, alt: 1500 }));
    this.march.uniforms.uSize.value = q.size; this.march.uniforms.uSteps.value = q.steps; this.march.uniforms.uLightSteps.value = q.lightSteps; this.tile = 0;
  }
  private begin(p: CloudParams, sun: THREE.Vector3, camera: THREE.Vector3): void {
    const f = this.field, k = this.keys[2]; f.uCloudA.value.set(p.cover, p.stratus, p.base, p.thickness); f.uCloudB.value.set(p.density, p.ragged, this.evolve, p.gloom);
    k.x = camera.x - this.drift.x; k.z = camera.z - this.drift.y; k.alt = p.base + p.thickness * 0.35; f.uCloudOrigin.value.set(k.x, k.z);
    f.uSunL.value.copy(sun);
  }
  private mapTile(x: number, y: number, s: number): void { this.passes.draw(this.march, this.keys[2].map, 0, 0, [x * s, y * s, s, s]); }
  private shadowStrip(i: number, n: number): void {
    if (i === 0) { const sun = this.field.uSunL.value; (this.shade.uniforms.uSlope.value as THREE.Vector2).set(sun.x, sun.z).divideScalar(Math.max(sun.y, 0.12)); }
    this.passes.draw(this.shade, this.keys[2].shadow, 0, 0, [0, (i * SHADOW) / n, SHADOW, SHADOW / n]);
  }
  /**
   * Advance by `n` small, equal pieces of work (tiles of the sky map, then strips of the shadow map). A new keyframe takes its weather, sun and wind from the arguments of the call that starts it.
   * `wind` in m/s; `dt` in seconds of cloud time.
   */
  update(dt: number, n: number, p: CloudParams, sun: THREE.Vector3, wind: THREE.Vector3, camera: THREE.Vector3): void {
    this.drift.x += wind.x * dt; this.drift.y += wind.z * dt; this.evolve += dt * 0.6;
    const g = this.q.tiles, maps = g * g, total = maps + STRIPS;
    for (let i = 0; i < n; i++) {
      if (this.tile === 0) this.begin(p, sun, camera);
      if (this.tile < maps) this.mapTile(this.tile % g, (this.tile / g) | 0, this.q.size / g); else this.shadowStrip(this.tile - maps, STRIPS);
      if (++this.tile === total) this.finish();
    }
    this.present(camera, this.tile / total);
  }
  /** The new keyframe is complete: the oldest map becomes the next canvas. After a jump there is only one map; it stays until the second is ready. */
  private finish(): void { if (this.solo) this.keys.splice(1, 0, this.keys.pop()!); else this.keys.push(this.keys.shift()!); this.solo = false; this.tile = 0; this.shadowMixed = -1; }
  private present(camera: THREE.Vector3, k: number): void {
    const a = this.keys[0], b = this.solo ? a : this.keys[1], l = this.lookup; l.tCloud0.value = a.map.texture; l.tCloud1.value = b.map.texture; l.uCloudMix.value = k;
    const x = camera.x - this.drift.x, z = camera.z - this.drift.y; l.uCloudShift.value.set((x - a.x) / a.alt, (z - a.z) / a.alt, (x - b.x) / b.alt, (z - b.z) / b.alt);
    if (Math.abs(k - this.shadowMixed) > 0.09 || this.shadowMixed < 0) { this.shadowMixed = k; const u = this.blend.uniforms; u.a.value = a.shadow.texture; u.b.value = b.shadow.texture; u.k.value = k; this.passes.draw(this.blend, this.shadow); }
  }
  /** Render a complete keyframe at once (start-up, or a jump in time). */
  snap(p: CloudParams, sun: THREE.Vector3, camera: THREE.Vector3): void {
    this.begin(p, sun, camera); for (let i = 0; i < 16; i++) this.mapTile(i % 4, i >> 2, this.q.size / 4); this.shadowStrip(0, 1);
    this.keys.unshift(this.keys.pop()!); this.solo = true; this.tile = 0; this.shadowMixed = -1; this.present(camera, 0);
  }
  /** Shift the field so that the viewer stands in a gap between the clouds which the wind keeps open for a minute. Before snap(), at start-up only: it waits for the GPU. */
  seekSun(p: CloudParams, sun: THREE.Vector3, wind: THREE.Vector3, camera: THREE.Vector3): void {
    this.begin(p, sun, camera); this.shadowStrip(0, 1); const n = SHADOW, r = this.passes.renderer, gl = r.getContext(), map = new Uint8Array(n * n * 4); r.setRenderTarget(this.keys[2].shadow); gl.readPixels(0, 0, n, n, gl.RGBA, gl.UNSIGNED_BYTE, map); r.setRenderTarget(null);
    const cell = CLOUD_TILE / n, s = (SHADOW_PLANE - camera.y) / Math.max(sun.y, 0.12), x0 = (camera.x + sun.x * s - this.drift.x) / cell, z0 = (camera.z + sun.z * s - this.drift.y) / cell, wx = wind.x / cell, wz = wind.z / cell;
    const at = (x: number, z: number) => map[((((Math.round(z) % n) + n) % n) * n + (((Math.round(x) % n) + n) % n)) * 4]; let best = -1, bx = 0, bz = 0;
    for (let ring = 0; ring < 100 && best < 235; ring++) for (let j = -ring; j <= ring; j++) for (let i = -ring; i <= ring; i += Math.abs(j) === ring ? 1 : Math.max(1, 2 * ring)) {
      let low = 255; for (let t = 0; t <= 75 && low > best; t += 25) { const x = x0 + i - wx * t, z = z0 + j - wz * t; low = Math.min(low, at(x, z), at(x + 3, z), at(x - 3, z), at(x, z + 3), at(x, z - 3)); } if (low > best) { best = low; bx = i; bz = j; }
    }
    this.drift.x -= bx * cell; this.drift.y -= bz * cell;
  }
  /** Offset for uEmCloudXf.yz: cloud-space texture coordinate of the world origin. */
  shadowOffset(out: THREE.Vector4): void { out.set(1 / CLOUD_TILE, ((-this.drift.x / CLOUD_TILE) % 1), ((-this.drift.y / CLOUD_TILE) % 1), out.w); }
}
