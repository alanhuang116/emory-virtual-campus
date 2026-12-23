import * as THREE from 'three';
import { colorTarget, passMaterial, type Passes, type Uniforms } from './pass.ts';
import { type CloudNoise, DECK } from './noise.ts';

/**
 * Clouds are ray-marched into a map of the upper hemisphere, not on screen. Nothing on the ground can disturb the result (no ghosting
 * behind leaves, no crawling noise), and a map lasts: the dome shifts it along the wind, and only when the clouds have changed so much
 * that a shifted picture would be wrong, the next one is painted, a tile at a time, and the sky passes into it over a few seconds.
 * A cloud seen by a phone is thus computed once in three quarters of a minute.
 *
 * The maps store lighting *factors* (sun, sky, ground, transmittance), not colours, so that dawn and dusk recolour without re-marching.
 */
export const CLOUD_TILE = 12288;                // metres after which the cloud field repeats
const GRID = 16, CELLS = GRID * GRID, STRIPS = 16, TOTAL = CELLS + STRIPS; // pieces of work: tiles of the map of the sky, then strips of the map of shadows
/** What a picture of the sky may be behind before the next has to be ready: the angle of the sun, the way of the wind as a share of the height of the clouds, the weather. */
const TURN = 0.035, WAY = 0.16, CHANGE = 0.02;
const SHADOW_PLANE = 900;                       // must match emCloudShadow() in globals.ts
const THIN = 0.55;                              // what the fine shapes and the ragged edges take away from the body of a cloud, on average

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
uniform float uCoarser; // 1 with the small noise, whose finest level is the second of the fine one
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
	q.y += uCloudB.z; return textureLod( tShape, q / ${(CLOUD_TILE / 4).toFixed(1)}, lod - uCoarser ).r * 0.66 + textureLod( tShape, q.zxy / ${(CLOUD_TILE / 13).toFixed(1)}, lod + 1.0 - uCoarser ).r * 0.34;
}
/** Cloud surface as an implicit function, positive inside; never smaller than implicit() − carve(). */
float implicit( vec3 q, float lod, out float y ) { float b = body( q, y ); return b <= - 0.05 ? b : b - 0.72 * ( 1.0 - shapeAt( q, lod ) ); }
/** Fine structure in two scales: billows like cauliflower on top, torn wisps near the base. */
float carve( vec3 q, float y, float lod ) {
	q.y += uCloudB.z * 2.3; float up = sat( 0.15 + y * 3.0 ), e = textureLod( tDetail, q / ${(CLOUD_TILE / 28).toFixed(1)}, lod - uCoarser ).r;
	q += ( e - 0.5 ) * vec3( 55.0, 38.0, - 47.0 );                                                                     // stretches the cells, so that they stop looking like balls
	float g = lod < 2.5 ? textureLod( tDetail, q.yzx / ${(CLOUD_TILE / 101).toFixed(1)}, lod + 1.2 - uCoarser ).r : 0.5; e = mix( 1.0 - e, e, up ) * 0.64 + mix( 1.0 - g, g, up ) * 0.36;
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
	float s = 0.0, t = 0.0, dt = 20.0, y, a = f, grow = uLightSteps < 4 ? 3.5 : uLightSteps < 5 ? 2.5 : 2.0;   // fewer steps are longer, or clouds would be brighter on small devices
	for ( int i = 0; i < uLightSteps; i ++ ) {
		t += dt; vec3 p = q + uSunL * t; float b = - 0.3; if ( p.y < uCloudA.z + uCloudA.w * 1.12 ) { b = implicit( p, lod + float( i ) * 0.5, y ); b -= i < 2 && b > - 0.05 ? carve( p, y, lod + float( i ) ) : CARVE_MEAN; }
		s += meanDensity( a, b, k ) * dt; a = b; dt *= grow; if ( p.y > uCloudA.z + uCloudA.w * 1.12 ) break;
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
		float lod = clamp( log2( t * 1.75 / uSize / 24.0 ), 0.0, 4.0 ), f0 = implicit( q, lod, y ), f = f0 - ( f0 > - 0.05 ? carve( q, y, lod ) : CARVE_MEAN );
		if ( f > 0.0 || was > 0.0 ) {
			float ext = meanDensity( was, f, k ) * uCloudB.x * mix( 0.4, 1.0, smoothstep( 0.0, 0.45, y ) ), tr = exp( - ext * dt );       // droplets grow with height: soft base, crisp top
			float yy = sat( y ), st = uCloudA.y, thru = 1.0;
			if ( st > 0.0 ) { // diffuse light coming down through a closed deck of uneven thickness
				float n = 0.5 * gW.r + 0.3 * gW.a + 0.35 * textureLod( tShape, vec3( q.x, q.z, 0.37 ) / 5200.0, 1.0 - uCoarser ).r - 0.55; thru = 1.0 / ( 1.0 + 0.10 * uCloudB.x * gTop * ( 1.0 - 0.8 * yy ) * exp( mix( 1.6, 3.4, uCloudB.y ) * n ) ) * limb;
			}
			float od = st < 1.0 ? sunDepth( q, f, lod, k ) : 0.0, deep = 1.0 - 0.45 * exp( - max( f0, 0.0 ) * 7.0 );                       // thin rims gather less multiply-scattered light
			float direct = mix( pf * exp( - od ) + pm * 0.5 * exp( - od * 0.35 ) + 0.27 * deep * ( 0.55 * exp( - od * 0.16 ) + 0.45 / ( 1.0 + od * 0.12 ) ), 0.318 * max( uSunL.y, 0.0 ) * thru, st );
			float sky = 0.318 * mix( mix( 0.32, 1.0, yy ), thru, st ), gnd = 0.318 * ( 1.0 - yy ) * ( 1.0 - yy ) * mix( 0.6, 0.35, st );
			S += T * ( 1.0 - tr ) * vec3( direct, sky, gnd ); T *= tr;
		}
		was = f; dt = f0 < 0.0 ? clamp( - f0 * 130.0, fstep, cstep ) : fstep * ( f > 0.2 ? 1.8 : 1.0 );     // the implicit function falls by about 1 in 130 m: walk by that distance, finely near the surface
		dt = max( dt, ( t1 - t ) * ( 0.5 + 0.5 * float( i ) / float( uSteps ) ) / float( uSteps - i ) ); t += dt;    // whoever has few steps still gets to the horizon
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

/** GLSL: cloud factors toward d (unit, d.y ≥ 0): rgb = light factors (sun, sky, ground), a = transmittance. Needs `uCloudShift` (vec4) and `uCloudMix` (float) from DOME_NUMBERS. */
export const CLOUD_LOOKUP = /* glsl */ `
uniform sampler2D tCloud0, tCloud1;
vec2 hemiUv( vec3 d ) { d.y = max( d.y, 0.0 ); vec2 p = d.xz / ( abs( d.x ) + d.y + abs( d.z ) ); return vec2( p.x + p.y, p.x - p.y ) * 0.5 + 0.5; }
vec4 cloudAt( vec3 d ) {
	vec3 a = d, b = d; float y = max( d.y, 0.0 ); a.xz += uCloudShift.xy * y; b.xz += uCloudShift.zw * y;
	vec4 c = textureLod( tCloud0, hemiUv( a ), 0.0 ); if ( uCloudMix > 0.0 ) c = mix( c, textureLod( tCloud1, hemiUv( b ), 0.0 ), uCloudMix ); return c;
}
`;

/** A finished picture of the sky and of its shadows: from where and in which light it was painted, and what weather it shows. */
interface Key { map: THREE.WebGLRenderTarget; shadow: THREE.WebGLRenderTarget; x: number; z: number; alt: number; sun: THREE.Vector3; weather: number; empty: boolean }
export interface CloudQuality {
  /** Texels across the map of the sky and across the map of shadows. */
  size: number; shadow: number; steps: number; lightSteps: number;
  /** Seconds a picture lasts in quiet weather; pieces of work in one frame while the weather or the time of day is changing. */
  life: number; rush: number;
}
/** One number that differs when the weather does. */
const kind = (p: CloudParams): number => p.cover + p.stratus + p.base * 1e-3 + p.thickness * 1e-3 + p.density * 10 + p.ragged + p.gloom;

export class Clouds {
  readonly shadow: THREE.WebGLRenderTarget;
  readonly lookup = { tCloud0: { value: null as THREE.Texture | null }, tCloud1: { value: null as THREE.Texture | null }, tCirrus: { value: null as THREE.Texture | null } };
  /** For `uCloudShift` and `uCloudMix`. */
  readonly shift = { value: new THREE.Vector4() }; readonly mix = { value: 0 };
  /** Advection of the cloud field relative to the world, metres. */
  readonly drift = new THREE.Vector2();
  /** The picture that is shown, the one the sky is passing into, and the one that is being painted. */
  private a: Key; private b: Key | null = null; private c: Key | null = null; private spare: Key | null = null;
  private tile = 0; private again = true; /** Seconds and metres of wind since painting began. */ private clock = 0; private way = 0; private k = 0; private fade = 6; private evolve = 0; private mixed = -1; private frame = 1 / 60; private rect: [number, number, number, number] = [0, 0, 0, 0];
  private field = { tShape: { value: null as THREE.Texture | null }, tDetail: { value: null as THREE.Texture | null }, tWeather: { value: null as THREE.Texture | null }, uCloudA: { value: new THREE.Vector4() }, uCloudB: { value: new THREE.Vector4() }, uCloudOrigin: { value: new THREE.Vector2() }, uSunL: { value: new THREE.Vector3(0, 1, 0) }, uCoarser: { value: 0 } };
  private march: THREE.RawShaderMaterial; private shade: THREE.RawShaderMaterial; private blend: THREE.RawShaderMaterial; private finer: CloudNoise | null = null;

  constructor(private passes: Passes, private noise: CloudNoise, private q: CloudQuality) {
    const f = this.field as unknown as Uniforms; this.shadow = colorTarget(q.shadow, q.shadow, { type: THREE.UnsignedByteType, format: THREE.RedFormat, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping });
    this.march = passMaterial('cloud-march', MARCH_FRAG, { ...f, uSize: { value: q.size }, uSteps: { value: q.steps }, uLightSteps: { value: q.lightSteps } });
    this.shade = passMaterial('cloud-shadow', SHADOW_FRAG, { ...f, uSlope: { value: new THREE.Vector2() }, uSize: { value: q.shadow } });
    this.blend = passMaterial('cloud-mix', MIX_FRAG, { a: { value: null }, b: { value: null }, k: { value: 0 }, uSize: { value: q.shadow } });
    this.wear(noise); this.a = this.make(); this.wipe(this.a); this.setQuality(q);
  }
  get materials(): THREE.Material[] { return [this.march, this.shade, this.blend]; }
  /** The picture that is shown stays until one of the new size has been painted. */
  setQuality(q: CloudQuality): void {
    this.q = q; const m = this.march.uniforms; m.uSize.value = q.size; m.uSteps.value = q.steps; m.uLightSteps.value = q.lightSteps; this.shade.uniforms.uSize.value = this.blend.uniforms.uSize.value = q.shadow;
    if (this.c && !this.fits(this.c)) { this.drop(this.c); this.c = null; } if (this.spare && !this.fits(this.spare)) { this.drop(this.spare); this.spare = null; }
    if (this.shadow.width !== q.shadow) { this.shadow.setSize(q.shadow, q.shadow); this.mixed = -1; }
  }
  /** Seconds from the first stroke of a new picture until the sky has half passed into it, when there is no time to lose: so far ahead one has to know the weather. */
  get lead(): number { return Math.min(6, (TOTAL / this.q.rush) * this.frame * 1.5); }
  /** Finer noise has arrived: the next picture is painted with it. */
  refine(n: CloudNoise): void { this.finer?.dispose(); this.finer = n; }
  private wear(n: CloudNoise): void { const f = this.field; if (n !== this.noise) this.noise.dispose(); this.noise = n; f.tShape.value = n.shape; f.tDetail.value = n.detail; f.tWeather.value = n.weather; f.uCoarser.value = n.coarser; this.lookup.tCirrus.value = n.cirrus; }

  // ---- pictures ------------------------------------------------------------------------------------------------------
  private fits(k: Key): boolean { return k.map.width === this.q.size && k.shadow.width === this.q.shadow; }
  private make(): Key { const { size, shadow } = this.q; return { map: colorTarget(size, size), shadow: colorTarget(shadow, shadow, { type: THREE.UnsignedByteType, format: THREE.RedFormat }), x: 0, z: 0, alt: 1500, sun: new THREE.Vector3(0, 1, 0), weather: 0, empty: false }; }
  private drop(k: Key): void { k.map.dispose(); k.shadow.dispose(); }
  /** Two pictures are enough as long as nothing happens. While the weather changes there is a third, so that one can be painted while the sky passes from another into the next. */
  private take(hurry: boolean): Key | null { const k = this.spare; this.spare = null; return k ?? (hurry || !this.b ? this.make() : null); }
  private put(k: Key): void { if (this.spare || !this.fits(k)) this.drop(k); else this.spare = k; }
  /** A sky without clouds. */
  private wipe(k: Key): void { this.passes.clear(k.map, 0, 1); this.passes.clear(k.shadow, 1, 1); k.empty = true; }

  private begin(k: Key, p: CloudParams, sun: THREE.Vector3, camera: THREE.Vector3): void {
    if (this.finer) { this.wear(this.finer); this.finer = null; }
    const f = this.field; f.uCloudA.value.set(p.cover, p.stratus, p.base, p.thickness); f.uCloudB.value.set(p.density, p.ragged, this.evolve, p.gloom); f.uSunL.value.copy(sun); (this.shade.uniforms.uSlope.value as THREE.Vector2).set(sun.x, sun.z).divideScalar(Math.max(sun.y, 0.12));
    k.x = camera.x - this.drift.x; k.z = camera.z - this.drift.y; k.alt = p.base + p.thickness * 0.35; k.sun.copy(sun); k.weather = kind(p); f.uCloudOrigin.value.set(k.x, k.z); this.tile = this.clock = this.way = 0; k.empty = false; if (p.cover < 0.004) { this.wipe(k); this.tile = TOTAL; }
  }
  /** Paints up to `n` pieces; neighbours go in one draw. */
  private work(k: Key, n: number): void {
    for (const r = this.rect; n > 0 && this.tile < TOTAL; ) {
      if (this.tile < CELLS) { const x = this.tile % GRID, m = Math.min(n, GRID - x), s = this.q.size / GRID; r[0] = x * s; r[1] = Math.floor(this.tile / GRID) * s; r[2] = m * s; r[3] = s; this.passes.draw(this.march, k.map, 0, 0, r); this.tile += m; n -= m; }
      else { const i = this.tile - CELLS, m = Math.min(n, STRIPS - i), s = this.q.shadow / STRIPS; r[0] = 0; r[1] = i * s; r[2] = this.q.shadow; r[3] = m * s; this.passes.draw(this.shade, k.shadow, 0, 0, r); this.tile += m; n -= m; }
    }
  }
  /** How far a picture is from what the sky should look like now: 1 = it has to be replaced. */
  private off(k: Key, p: CloudParams, sun: THREE.Vector3): number { return Math.max(k.empty ? 0 : Math.sqrt(Math.max(0, 2 - 2 * k.sun.dot(sun))) / TURN, Math.abs(k.weather - kind(p)) / CHANGE); }

  /** Advances by `dt` seconds. `wind` in m/s. A new picture takes its weather, sun and wind from the call that begins it. */
  update(dt: number, p: CloudParams, sun: THREE.Vector3, wind: THREE.Vector3, camera: THREE.Vector3): void {
    this.frame += (dt - this.frame) * 0.05; this.drift.x += wind.x * dt; this.drift.y += wind.z * dt; this.evolve += dt * 0.6; this.clock += dt; this.way += Math.hypot(wind.x, wind.z) * dt;
    if (this.b && (this.k += dt / this.fade) >= 1) { this.put(this.a); this.a = this.b; this.b = null; this.k = 0; this.mixed = -1; }
    const last = this.b ?? this.a, off = this.off(last, p, sun), hurry = off > 1, { q } = this;
    if (!this.c && !(last.empty && p.cover < 0.004) && (this.c = this.take(hurry))) { this.begin(this.c, p, sun, camera); this.again = true; }
    const c = this.c; if (c) {
      if (this.again && this.tile < TOTAL && this.off(c, p, sun) > 3) { this.begin(c, p, sun, camera); this.again = false; } // the time of day has been changed: what is painted already is worth nothing
      if (this.tile < TOTAL) { const due = TOTAL * Math.max(this.clock / (q.life - Math.min(6, q.life / 3)), this.way / (WAY * c.alt), off); this.work(c, Math.min(q.rush, Math.ceil(due) - this.tile)); }
      if (this.tile >= TOTAL && !this.b) { this.b = c; this.c = null; this.k = 0; this.fade = hurry ? Math.min(3, Math.max(0.3, this.clock)) : Math.min(6, q.life / 3); }
    }
    this.present(camera);
  }
  private present(camera: THREE.Vector3): void {
    const { a, k, lookup: l } = this, b = this.b ?? a; l.tCloud0.value = a.map.texture; l.tCloud1.value = b.map.texture; this.mix.value = k;
    const x = camera.x - this.drift.x, z = camera.z - this.drift.y; this.shift.value.set((x - a.x) / a.alt, (z - a.z) / a.alt, (x - b.x) / b.alt, (z - b.z) / b.alt);
    if (this.mixed < 0 || Math.abs(k - this.mixed) > 0.04) { this.mixed = k; const u = this.blend.uniforms; u.a.value = a.shadow.texture; u.b.value = b.shadow.texture; u.k.value = k; this.passes.draw(this.blend, this.shadow); }
  }
  /** A complete sky at once, in steps between which others may have their turn: at the start, or after a jump in time. */
  *whole(p: CloudParams, sun: THREE.Vector3, camera: THREE.Vector3): Generator<void> {
    if (this.b) { this.put(this.b); this.b = null; } const c = (this.c ??= this.take(true)!); this.begin(c, p, sun, camera); while (this.tile < TOTAL) { this.work(c, this.tile < CELLS ? GRID : 4); yield; }
    this.put(this.a); this.a = c; this.c = null; this.k = 0; this.mixed = -1; this.present(camera);
  }
  /** Shifts the field so that the viewer stands in a gap between the clouds which the wind keeps open for a minute. */
  seekSun(p: CloudParams, sun: THREE.Vector3, wind: THREE.Vector3, camera: THREE.Vector3): void {
    const { field } = this.noise; if (!field) return; const { size: n, data } = field, cell = CLOUD_TILE / n, clear = (1 - p.cover * 1.04) * 255, y = Math.max(sun.y, 0.12), x0 = camera.x - this.drift.x, z0 = camera.z - this.drift.y;
    /** How much cumulus stands at a point of the field: none below 0. */
    const at = (x: number, z: number): number => { const i = Math.floor(x / cell), j = Math.floor(z / cell); return data[((((j % n) + n) % n) * n + (((i % n) + n) % n)) * 4] - clear; };
    let best = Infinity, bx = 0, bz = 0;
    for (let ring = 0, end = n >> 1; ring < end && best > 0; ring++) for (let j = -ring; j <= ring && best > 0; j++) for (let i = -ring; i <= ring; i += Math.abs(j) === ring ? 1 : Math.max(1, 2 * ring)) {
      let most = -Infinity; for (let t = 0; t <= 75 && most < best; t += 25) for (let h = 0; h < 3; h++) { const s = (p.base + p.thickness * 0.35 * h - camera.y) / y, x = x0 + i * cell - wind.x * t + sun.x * s, z = z0 + j * cell - wind.z * t + sun.z * s; most = Math.max(most, at(x, z), at(x + 60, z), at(x - 60, z), at(x, z + 60), at(x, z - 60)); }
      if (most < best) { best = most; bx = i; bz = j; }
    }
    this.drift.x -= bx * cell; this.drift.y -= bz * cell;
  }
  /** Roughly what the clouds leave of the sun, or of the moon, around a place in the world: the walk of SHADOW_FRAG without the fine shapes, for the exposure. */
  through(at: { x: number; y: number; z: number }, sun: THREE.Vector3): number {
    const { field } = this.noise; if (!field) return 1; const { size: n, data } = field, A = this.field.uCloudA.value, D = this.field.uCloudB.value, cover = A.x, base = A.z, up = Math.max(sun.y, 0.12), x0 = at.x - this.drift.x, z0 = at.z - this.drift.y, slope = Math.hypot(sun.x, sun.z) / up; let sum = 0;
    const w = (x: number, z: number, c: number): number => { x = (x / CLOUD_TILE) * n - 0.5; z = (z / CLOUD_TILE) * n - 0.5; const i = Math.floor(x), j = Math.floor(z), f = x - i, g = z - j, t = (a: number, b: number): number => data[(((((b % n) + n) % n) * n) + (((a % n) + n) % n)) * 4 + c]; return ((t(i, j) * (1 - f) + t(i + 1, j) * f) * (1 - g) + (t(i, j + 1) * (1 - f) + t(i + 1, j + 1) * f) * g) / 255; };
    for (let k = 0; k < 5; k++) {
      let od = 0; for (let i = 0; i < 5; i++) { const h = base + A.w * (0.05 + 0.2 * i), s = (h - at.y) / up, x = x0 + sun.x * s + (k === 1 ? 70 : k === 2 ? -70 : 0), z = z0 + sun.z * s + (k === 3 ? 70 : k === 4 ? -70 : 0), b = w(x, z, 2), lc = Math.min(1, Math.max(0, (w(x, z, 0) - 1 + cover * 1.04) / 0.34)); if (lc <= 0) continue;
        const y = (h - base - (b - 0.5) * 70) / (A.w * (0.2 + 0.8 * lc) * (0.6 + 0.4 * b)); if (y < 0 || y > 1.1) continue; od += Math.min(1, Math.max(0, (Math.sqrt(lc) * 1.12 - y * y * 0.9 - 0.12 - THIN) * 3)); }
      sum += Math.exp(-od * 0.2 * A.w * Math.sqrt(1 + slope * slope) * D.x * 0.7);
    }
    return sum / 5;
  }
  /** How bright the underside of a closed deck is over a place in the world, 1 = as if it were thin air: the mean over the sky of "thru" in MARCH_FRAG. It differs threefold between thick and thin parts. */
  deck(w: CloudParams, at: { x: number; z: number }): number {
    const { field, deck } = this.noise; if (!field || w.stratus * w.cover < 0.01) return 1; const { size: n, data } = field, up = 1.6 + 1.8 * w.ragged, x0 = at.x - this.drift.x, z0 = at.z - this.drift.y, m = (v: number, k: number): number => { v = Math.floor(v) % k; return v < 0 ? v + k : v; }; let sum = 0;
    for (let i = 0; i < 40; i++) {
      const q = (i + 0.5) / 40, y = Math.sqrt(1 - q), s = Math.min((w.base + w.thickness * 0.06) / y, 9000) * Math.sqrt(q), a = i * 2.39996323, x = x0 + s * Math.cos(a), z = z0 + s * Math.sin(a);
      let u = (x / CLOUD_TILE) * n - 0.5, v = (z / CLOUD_TILE) * n - 0.5, f = u - Math.floor(u), g = v - Math.floor(v), r = 0, l = 0; for (let k = 0; k < 4; k++) { const o = (m(v + (k >> 1), n) * n + m(u + (k & 1), n)) * 4, e = (k & 1 ? f : 1 - f) * (k & 2 ? g : 1 - g); r += data[o] * e; l += data[o + 3] * e; }
      u = (x / 5200) * DECK - 0.5; v = (z / 5200) * DECK - 0.5; f = u - Math.floor(u); g = v - Math.floor(v); let d = 0; for (let k = 0; k < 4; k++) d += deck[m(v + (k >> 1), DECK) * DECK + m(u + (k & 1), DECK)] * (k & 1 ? f : 1 - f) * (k & 2 ? g : 1 - g);
      const bright = (1 - w.gloom) * (1 + 2 * y) * 0.4286 + w.gloom * (0.45 + 1.5 * Math.exp(-3.2 * y)); sum += bright / (1 + 0.094 * w.density * w.thickness * (0.55 + (0.45 * l) / 255) * Math.exp((up * (0.5 * r + 0.3 * l + 0.35 * d)) / 255 - up * 0.55));
    }
    return sum / 40;
  }
  /** Offset for uEmCloudXf.yz: cloud-space texture coordinate of the world origin. */
  shadowOffset(out: THREE.Vector4): void { out.set(1 / CLOUD_TILE, ((-this.drift.x / CLOUD_TILE) % 1), ((-this.drift.y / CLOUD_TILE) % 1), out.w); }
}
