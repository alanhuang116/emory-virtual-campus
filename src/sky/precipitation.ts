import * as THREE from 'three';
import type { GameContext, SurfaceType } from '../core/types.ts';
import { EM_LENS, EM_PARS, EM_SHARED, G } from '../render/globals.ts';
import { SHELTER_GLSL, type Shelter } from './shelter.ts';

/**
 * Falling rain and snow, anchored to the world and computed entirely in the vertex shader: every particle has a fixed place in a box that
 * repeats around the camera, so running through a shower feels like running through it.  Streaks are as long as the drop travels (relative to
 * the camera) while a shutter is open.  What is finer than about two pixels is drawn that wide and paler instead, or it would break into
 * dots.  Sheltered places stay dry: by the baked sky visibility everywhere, by a depth map seen from the falling drops on higher tiers.
 * All blending lowers the target's alpha, which tells the temporal filter not to smear them.
 */
const PERIOD = 90;                                                  // metres; every box size divides it, so offsets can wrap without a jump
const CORNERS = new Float32Array([-1, 0, 1, 0, 1, 1, -1, 0, 1, 1, -1, 1]);

const COMMON = /* glsl */ `precision highp float; precision highp int; precision highp sampler2D;
${EM_SHARED}${EM_LENS}${EM_PARS}${SHELTER_GLSL}
uniform vec3 uFall[ 4 ]; uniform vec3 uFallV[ 4 ]; uniform vec3 uCamV, uFlashC; uniform float uPix;   // displacement and velocity of four classes of drops; size of a pixel at 1 m
uvec4 pcg4( uvec4 v ) { v = v * 1664525u + 1013904223u; v.x += v.y * v.w; v.y += v.z * v.x; v.z += v.x * v.y; v.w += v.y * v.z; v ^= v >> 16u; v.x += v.y * v.w; v.y += v.z * v.x; v.z += v.x * v.y; v.w += v.y * v.z; return v; }
vec4 rnd( uint a, uint b ) { return vec4( pcg4( uvec4( a, b, a ^ 3141592653u, b + 271828u ) ) ) * 2.3283064e-10; }
vec3 around( vec3 p, vec3 box ) { return cameraPosition + mod( p - cameraPosition + box * 0.5, box ) - box * 0.5; }
`;

const RAIN_VERT = /* glsl */ `${COMMON}
in vec2 position; out vec4 vCol; out vec4 vUv; flat out float vSheet;
void main() {
	uint id = uint( gl_InstanceID ); int band = int( id % 16u ); band = band < 6 ? 0 : band < 14 ? 1 : 2; vec4 h = rnd( id, 7u ), g = rnd( id, 8u ); int c = int( h.w * 3.999 );
	vec3 box = band == 0 ? vec3( 10.0, 7.5, 10.0 ) : band == 1 ? vec3( 30.0, 15.0, 30.0 ) : vec3( 90.0, 30.0, 90.0 ), wp = around( h.xyz * box + uFall[ c ], box ), v = uFallV[ c ] - uCamV;
	vec3 to = wp - cameraPosition; float d = length( to ), open = emOpen( emVisCoeffs( wp ) ) * unsheltered( wp ), real, wide, a;
	vec3 along = v * ( band == 0 ? 0.021 : 0.034 ) * ( 0.7 + 0.6 * g.x );
	if ( band == 2 ) { real = wide = 0.9 + 1.0 * g.y; along = normalize( v ) * ( 3.0 + 2.5 * g.x ); a = 0.17; }
	else { real = ( band == 0 ? 0.0022 : 0.0075 ) * ( 0.65 + 0.8 * g.y ); wide = max( real * 1.3, uPix * d * 2.4 ); a = 1.25 * real / wide * ( band == 0 ? 1.0 : 0.85 ); }
	a *= open * smoothstep( 0.4, 1.7, d ) * ( band == 2 ? ( 1.0 - 0.75 * uEmNight ) * smoothstep( 7.0, 16.0, d ) * smoothstep( 46.0, 34.0, d ) : smoothstep( box.x * 0.5, box.x * 0.36, max( abs( to.x ), abs( to.z ) ) ) );
	vec3 side = normalize( cross( along, to ) ), p = wp + along * ( position.y - 0.5 ) + side * wide * 0.5 * position.x;
	// A drop is a lens: it shows a small, bright picture of the sky and of whatever lies behind it.  At night only lamps make it visible.
	vec3 dir = to / max( d, 1e-3 ), sky = emSkyIrradiance( vec3( 0.0, 1.0, 0.0 ) ) * 0.31831 * ( 1.0 - 0.78 * uEmNight ); float s = max( dot( dir, uEmSunDir ), 0.0 ); s *= s; s *= s;
	vCol = vec4( sky * ( 0.62 + 0.5 * dir.y ) + uEmSunColor * s * s * 0.35 * emCloudShadow( wp ) + emLampIrradiance( wp ) * 0.12 + uFlashC * 0.10, a );
	vUv = vec4( position.x, position.y, h.z * 97.0, wide ); vSheet = band == 2 ? 1.0 : 0.0;
	gl_Position = a > 0.002 ? projectionMatrix * viewMatrix * vec4( p, 1.0 ) : vec4( 0.0, 0.0, 2.0, 1.0 );
}`;
const RAIN_FRAG = /* glsl */ `precision highp float; in vec4 vCol; in vec4 vUv; flat in float vSheet; out vec4 outColor;
float h1( float n ) { return fract( sin( n * 12.9898 ) * 43758.5453 ); }
void main() {
	float a = vCol.a, e = 1.0 - vUv.x * vUv.x;
	if ( vSheet > 0.5 ) { // a distant gust: many fine streaks in one veil
		float k = ( vUv.x * 0.5 + 0.5 ) * vUv.w * 21.0, i = floor( k ), r = h1( i + vUv.z ), y = ( vUv.y - r * 0.55 ) / ( 0.30 + 0.15 * h1( i * 2.3 + vUv.z ) ), b = max( 1.0 - ( y * 2.0 - 1.0 ) * ( y * 2.0 - 1.0 ), 0.0 ); a *= smoothstep( 0.5, 0.1, abs( fract( k ) - 0.5 ) ) * b * e * ( 0.3 + 0.7 * h1( i * 1.7 + vUv.z ) );
	} else a *= e * e * smoothstep( 0.0, 0.16, vUv.y ) * smoothstep( 1.0, 0.72, vUv.y );
	if ( a < 0.002 ) discard; outColor = vec4( vCol.rgb, a );
}`;

const SNOW_VERT = /* glsl */ `${COMMON}
in vec2 position; out vec4 vCol; out vec2 vUv; flat out vec2 vSeed;
void main() {
	uint id = uint( gl_InstanceID ); int band = int( id % 8u ); band = band < 3 ? 0 : band < 6 ? 1 : 2; vec4 h = rnd( id, 21u ), g = rnd( id, 22u ); int c = int( h.w * 3.999 );
	vec3 box = band == 0 ? vec3( 6.0, 7.5, 6.0 ) : band == 1 ? vec3( 18.0, 15.0, 18.0 ) : vec3( 45.0, 30.0, 45.0 );
	float t = uEmTime * ( 0.7 + 0.9 * g.z ) + g.w * 40.0; vec3 sway = vec3( sin( t ) + 0.5 * sin( t * 2.3 + 1.0 ), 0.25 * cos( t * 1.7 ), cos( t * 0.83 ) + 0.5 * sin( t * 1.9 ) ) * 0.10;
	vec3 wp = around( h.xyz * box + uFall[ c ] + sway, box ), to = wp - cameraPosition, v = uFallV[ c ] - uCamV; float d = length( to ), open = emOpen( emVisCoeffs( wp ) ) * unsheltered( wp );
	float real = ( band == 0 ? 0.0075 : band == 1 ? 0.017 : 0.045 ) * ( 0.55 + 1.3 * g.x * g.x * g.x + 0.4 * g.y ), wide = max( real, uPix * d * 1.7 ), a = 0.95 * min( 1.0, real * real / ( wide * wide ) * 1.8 );
	a *= open * smoothstep( 0.2, 0.7, d ) * smoothstep( box.x * 0.5, box.x * 0.36, max( abs( to.x ), abs( to.z ) ) );
	vec3 dir = to / max( d, 1e-3 ), right = normalize( vec3( - dir.z, 0.0, dir.x ) + vec3( 1e-5, 0.0, 0.0 ) ), up = cross( right, dir ), smear = v * 0.010; smear -= dir * dot( smear, dir );
	float len = length( smear ), st = wide / ( wide + len ); vec3 ax = len > 1e-4 ? smear / len : up, ay = normalize( cross( ax, dir ) ); vec2 q = vec2( position.y * 2.0 - 1.0, position.x );
	vec3 p = wp + ax * q.x * ( wide + len ) * 0.5 + ay * q.y * wide * 0.5; vec3 sky = emSkyIrradiance( vec3( 0.0, 1.0, 0.0 ) ) * ( 1.0 - 0.55 * uEmNight );
	vec3 E = sky * 0.62 + sky * 0.3 * uEmWeather.z + uEmSunColor * ( 0.25 + 0.4 * max( dot( dir, uEmSunDir ), 0.0 ) ) * emCloudShadow( wp ) + emLampIrradiance( wp ) + uFlashC * 0.5;
	vCol = vec4( emAtmosphere( E * 0.31831 * 0.92, wp ), a * mix( 1.0, sqrt( st ), 0.7 ) ); vUv = q; vSeed = vec2( g.x * 6.28, real / wide );
	gl_Position = a > 0.003 ? projectionMatrix * viewMatrix * vec4( p, 1.0 ) : vec4( 0.0, 0.0, 2.0, 1.0 );
}`;
const SNOW_FRAG = /* glsl */ `precision highp float; in vec4 vCol; in vec2 vUv; flat in vec2 vSeed; out vec4 outColor;
void main() { float r = length( vUv ), w = atan( vUv.y, vUv.x ), k = 1.0 - 0.22 * vSeed.y * ( 0.5 + 0.5 * sin( w * 3.0 + vSeed.x ) + 0.3 * sin( w * 7.0 - vSeed.x ) ), a = vCol.a * smoothstep( k, k * 0.35, r ); if ( a < 0.003 ) discard; outColor = vec4( vCol.rgb, a ); }`;

/** Splashes: a square of cells that travels with the camera, each remembering the height of the ground. */
const CELLS = 20, CELL = 0.9;
const SPLASH_VERT = /* glsl */ `${COMMON}
in vec2 position; in vec4 aCell; out vec4 vCol; out vec2 vUv; flat out vec4 vRnd; flat out vec2 vT;
void main() {
	uint id = uint( gl_InstanceID ); vec4 h = rnd( id, 31u ); float rate = 2.1 + 1.6 * h.x, k = uEmTime * rate + h.y * 9.0, n = floor( k ), t = fract( k ) / rate;   // seconds since the drop hit
	vec4 g = rnd( id, 100u + uint( n ) ); vec3 wp = vec3( aCell.x + ( g.x - 0.5 ) * ${CELL.toFixed(2)}, aCell.y, aCell.z + ( g.y - 0.5 ) * ${CELL.toFixed(2)} ), to = wp - cameraPosition; float d = length( to );
	float a = aCell.w * unsheltered( wp + vec3( 0.0, 0.9, 0.0 ) ) * step( g.z, uEmWeather.w * 1.1 ) * step( t, 0.17 ) * smoothstep( ${((CELLS * CELL) / 2).toFixed(1)}, ${((CELLS * CELL) / 2 - 2.5).toFixed(1)}, max( abs( to.x ), abs( to.z ) ) );
	vec3 right = normalize( vec3( - to.z, 0.0, to.x ) ), up = normalize( cross( right, to ) ); vUv = vec2( position.x * 0.07, position.y * 0.09 - 0.008 ); vec3 p = wp + right * vUv.x + up * vUv.y + vec3( 0.0, 0.004, 0.0 );
	vec3 sky = emSkyIrradiance( vec3( 0.0, 1.0, 0.0 ) ) * 0.31831 * ( 1.0 - 0.6 * uEmNight ); vCol = vec4( sky * 0.95 + emLampIrradiance( wp ) * 0.12 + uFlashC * 0.10, a * 0.8 ); vRnd = rnd( id, 900u + uint( n ) ); vT = vec2( t, uPix * d );
	gl_Position = a > 0.01 ? projectionMatrix * viewMatrix * vec4( p, 1.0 ) : vec4( 0.0, 0.0, 2.0, 1.0 );
}`;
const SPLASH_FRAG = /* glsl */ `precision highp float; in vec4 vCol; in vec2 vUv; flat in vec4 vRnd; flat in vec2 vT; out vec4 outColor;   // vT: age, size of a pixel here
void main() { // droplets on ballistic arcs, plus the low crown in the first moments
	float a = 0.0; for ( int i = 0; i < 6; i ++ ) { vec2 r = fract( vRnd.xy * ( 3.7 + float( i ) * 1.31 ) + vRnd.zw * float( i ) ); vec2 v = vec2( ( r.x - 0.5 ) * 0.85, 0.45 + 0.5 * r.y ), p = v * vT.x - vec2( 0.0, 4.9 * vT.x * vT.x ); float R = 0.0037 + 0.0037 * r.y, W = max( R, vT.y * 1.15 ); a += step( - 0.004, p.y ) * smoothstep( W, W * 0.3, length( vUv - p ) ) * R * R / ( W * W ); }
	float rim = 0.008 + vT.x * 0.17, hgt = 0.018 * sin( min( vT.x / 0.09, 1.0 ) * 3.14159 ), w = max( 0.0035, vT.y ); a += 0.6 * 0.0035 / w * smoothstep( w, w * 0.28, abs( abs( vUv.x ) - rim * ( 1.0 + vUv.y * 12.0 ) ) ) * step( 0.0, vUv.y ) * step( vUv.y, hgt );
	a = min( a, 1.0 ) * vCol.a * smoothstep( 0.17, 0.11, vT.x ); if ( a < 0.01 ) discard; outColor = vec4( vCol.rgb, a );
}`;

/**
 * Ring waves of raindrops on standing water, for ground and water shaders.  Include after EM_PARS.
 * \`vec2 emRipples( vec2 worldXZ )\` returns the slope of the surface (dh/dx, dh/dz); use normalize( vec3( - s.x, 1.0, - s.y ) ) as normal.
 * It is zero without rain, so the call can stay in the shader; skip it where nothing is wet.
 */
export const EM_RIPPLES = /* glsl */ `
#ifndef EM_RIPPLES_INCLUDED
#define EM_RIPPLES_INCLUDED
vec2 emRipples( vec2 p ) {
	vec2 s = vec2( 0.0 ); if ( uEmWeather.w < 0.01 ) return s;
	for ( int k = 0; k < 3; k ++ ) {
		float cell = 0.17 + 0.09 * float( k ), rate = 1.35 - 0.2 * float( k ); vec2 q = p / cell + float( k ) * vec2( 0.37, 0.71 ), i = floor( q ); float h = emHash12( i + float( k ) * 31.7 ), c = uEmTime * rate + h * 13.0, t = fract( c );
		float on = step( emHash12( i + floor( c ) * 1.37 + 5.1 ), uEmWeather.w * 1.15 ); vec2 o = vec2( emHash12( i + floor( c ) * 2.13 ), emHash12( i - floor( c ) * 1.71 ) ) * 0.5 + 0.25, d = ( fract( q ) - o ) * cell; float r = length( d ), x = r - t * cell * 0.62;
		s += on * d / max( r, 1e-4 ) * sin( clamp( x * 340.0, - 12.6, 3.14 ) ) * ( 1.0 - t ) * ( 1.0 - t ) * smoothstep( cell * 0.5, cell * 0.3, r );
	}
	return s * 0.34;
}
#endif
`;

const amount = (o: THREE.Mesh, n: number) => { (o.geometry as THREE.InstancedBufferGeometry).instanceCount = n; o.visible = n > 0; };
const HARD: Partial<Record<SurfaceType, number>> = { concrete: 1, asphalt: 1, brick: 1, stone: 1, wood: 0.9, metal: 0.9, track: 0.9, water: 1, gravel: 0.5, turf: 0.35, dirt: 0.3 };

export class Precipitation {
  readonly group = new THREE.Group();
  /** Added light on drops while lightning flickers. */
  readonly flash = new THREE.Color(0, 0, 0);
  readonly rain: THREE.Mesh; readonly snow: THREE.Mesh; readonly splash: THREE.Mesh; private cells: THREE.InstancedBufferAttribute; private cellKey = new Int32Array(CELLS * CELLS * 2).fill(1 << 30); private cursor = 0;
  private u; private us;
  private base = { ...G, uFall: { value: [0, 1, 2, 3].map(() => new THREE.Vector3()) }, uFallV: { value: [0, 1, 2, 3].map(() => new THREE.Vector3(0, -8, 0)) }, uCamV: { value: new THREE.Vector3() }, uFlashC: { value: this.flash }, uPix: { value: 0.0015 } };
  private snowU = { uFall: { value: [0, 1, 2, 3].map(() => new THREE.Vector3()) }, uFallV: { value: [0, 1, 2, 3].map(() => new THREE.Vector3(0, -1, 0)) } };
  private last = new THREE.Vector3(); private seen = false; private vp = new THREE.Vector4(); private camPos = new THREE.Vector3(); private max = { rain: 0, snow: 0 };

  constructor(private ctx: Pick<GameContext, 'world' | 'camera'>, particles: number, private shelter: Shelter) {
    this.u = { ...this.base, ...shelter.uniforms }; this.us = { ...this.u, ...this.snowU };
    const make = (name: string, vert: string, frag: string, uniforms: Record<string, THREE.IUniform>, extra?: THREE.InstancedBufferAttribute) => {
      const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(CORNERS, 2)); if (extra) g.setAttribute('aCell', extra); g.instanceCount = 0; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5);
      const m = new THREE.RawShaderMaterial({ name, glslVersion: THREE.GLSL3, vertexShader: vert, fragmentShader: frag, uniforms, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor });
      const o = new THREE.Mesh(g, m); o.name = name; o.frustumCulled = false; o.matrixAutoUpdate = false; o.renderOrder = 2000; o.visible = false; o.onBeforeRender = (r, _s, cam) => { r.getCurrentViewport(this.vp); (uniforms.uPix as THREE.IUniform<number>).value = 2 / ((cam as THREE.PerspectiveCamera).projectionMatrix.elements[5] * Math.max(this.vp.w, 1)); m.uniformsNeedUpdate = true; }; this.group.add(o); return o;
    };
    this.cells = new THREE.InstancedBufferAttribute(new Float32Array(CELLS * CELLS * 4), 4); this.cells.setUsage(THREE.DynamicDrawUsage);
    this.rain = make('rain', RAIN_VERT, RAIN_FRAG, this.u); this.snow = make('snow', SNOW_VERT, SNOW_FRAG, this.us); this.splash = make('rain-splashes', SPLASH_VERT, SPLASH_FRAG, this.u, this.cells); this.group.name = 'precipitation'; this.setAmount(particles);
  }
  /** Draw a depth map of roofs and walls for the drops (higher tiers). */
  exact = false;
  setAmount(particles: number): void { this.max.rain = Math.round(9000 * particles); this.max.snow = Math.round(15000 * particles); }

  update(dt: number, rain: number, snow: number, wind: THREE.Vector3): void {
    const cam = this.ctx.camera.getWorldPosition(this.camPos), v = this.u.uCamV.value; if (dt > 0 && this.seen) { const x = (cam.x - this.last.x) / dt, y = (cam.y - this.last.y) / dt, z = (cam.z - this.last.z) / dt; if (x * x + y * y + z * z < 900) { const k = 1 - Math.exp(-dt / 0.06); v.x += (x - v.x) * k; v.y += (y - v.y) * k; v.z += (z - v.z) * k; } else v.set(0, 0, 0); } this.last.copy(cam); this.seen = true;
    amount(this.rain, Math.round(this.max.rain * Math.min(1, rain))); amount(this.snow, Math.round(this.max.snow * Math.min(1, snow))); amount(this.splash, rain > 0.02 ? CELLS * CELLS : 0);
    if (rain > 0) this.fall(this.u.uFall.value, this.u.uFallV.value, dt, wind, 0.55, 7.2, 0.75); if (snow > 0) this.fall(this.us.uFall.value, this.us.uFallV.value, dt, wind, 0.75, 0.85, 0.28);
    if (rain > 0.02) this.ground(cam);
    if (this.exact && (rain > 0.02 || snow > 0.02)) this.shelter.update(dt, this.ctx.camera, (rain > 0 ? this.u : this.us).uFallV.value[1]); else if (rain > 0 || snow > 0) this.shelter.coarse(); else this.shelter.off();
  }
  private fall(at: THREE.Vector3[], vel: THREE.Vector3[], dt: number, wind: THREE.Vector3, drag: number, speed: number, spread: number): void {
    for (let i = 0; i < 4; i++) { const a = at[i], v = vel[i], k = drag * (1.12 - i * 0.08); v.set(wind.x * k, -(speed + i * spread), wind.z * k); a.addScaledVector(v, dt); a.x %= PERIOD; a.y %= PERIOD; a.z %= PERIOD; }
  }
  /** Look up the ground under a few cells per frame; a cell is asked again only when it has moved. */
  private ground(cam: THREE.Vector3): void {
    const w = this.ctx.world, ox = Math.floor(cam.x / CELL), oz = Math.floor(cam.z / CELL), a = this.cells.array as Float32Array; let budget = 14, changed = false;
    for (let n = 0; n < CELLS * CELLS && budget > 0; n++) {
      const i = this.cursor; this.cursor = (this.cursor + 1) % (CELLS * CELLS); const cx = i % CELLS, cz = (i / CELLS) | 0, x = ox - CELLS / 2 + ((((cx - ox) % CELLS) + CELLS + CELLS / 2) % CELLS), z = oz - CELLS / 2 + ((((cz - oz) % CELLS) + CELLS + CELLS / 2) % CELLS); if (this.cellKey[i * 2] === x && this.cellKey[i * 2 + 1] === z) continue;
      this.cellKey[i * 2] = x; this.cellKey[i * 2 + 1] = z; const wx = (x + 0.5) * CELL, wz = (z + 0.5) * CELL, y = w.floorHeight(wx, wz, cam.y + 1.5); a[i * 4] = wx; a[i * 4 + 1] = y; a[i * 4 + 2] = wz; a[i * 4 + 3] = HARD[w.surfaceAt(wx, wz)] ?? 0; budget--; changed = true;
    }
    if (changed) this.cells.needsUpdate = true;
  }
}
