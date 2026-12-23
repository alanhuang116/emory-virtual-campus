// Measures what the painted sky sheds on the ground, for the table in src/sky/skylight.ts. tools/sky/bake_light.mjs runs it.
//   __bake(from, to)      entries of the table as base64 of 16 bit numbers
//   __compare(n)          how far the table is from fresh measurements at n random hours, seasons and weathers
import * as THREE from 'three';
import { Assets } from '../src/core/assets.ts';
import { G } from '../src/render/globals.ts';
import { DOME_GLSL } from '../src/sky/dome.ts';
import { colorTarget, passMaterial, type Passes, type Uniforms } from '../src/sky/pass.ts';
import { attachToStage } from '../src/sky/sky.ts';
import { dark, HAZES, HEIGHTS, KINDS, type Light, MOONS, PARTS, ROWS, SkyLight, turn } from '../src/sky/skylight.ts';
import { mixWeather, WEATHER } from '../src/sky/weather.ts';
import { createStage, params } from './stage.ts';

/** One row of texels: 0–8 SH, 9–16 horizon radiance at eight azimuths, 17 clear-sky irradiance, 18 irradiance under the clouds, 19 sun transmittance at the viewer, 20 radiance around the zenith. */
const READ_FRAG = /* glsl */ `${DOME_GLSL} uniform samplerCube tCube; uniform sampler2D tShade; uniform vec2 uShadeUv; uniform int uN;
void main() {
	int k = int( gl_FragCoord.x ); vec3 s = vec3( 0.0 );
	if ( k < 9 ) {
		for ( int i = 0; i < uN; i ++ ) {
			float y = ( float( i ) + 0.5 ) / float( uN ), r = sqrt( 1.0 - y * y ), p = float( i ) * 2.39996323; vec3 d = vec3( r * cos( p ), y, r * sin( p ) );
			float b = k == 0 ? 0.282095 : k == 1 ? 0.488603 * d.y : k == 2 ? 0.488603 * d.z : k == 3 ? 0.488603 * d.x : k == 4 ? 1.092548 * d.x * d.y : k == 5 ? 1.092548 * d.y * d.z : k == 6 ? 0.315392 * ( 3.0 * d.z * d.z - 1.0 ) : k == 7 ? 1.092548 * d.x * d.z : 0.546274 * ( d.x * d.x - d.y * d.y );
			s += textureLod( tCube, d, 3.0 ).rgb * b;
		}
		s *= 6.2831853 / float( uN );
	} else if ( k < 17 ) {
		float a = float( k - 9 ) * 0.78539816; for ( int i = 0; i < 6; i ++ ) { float e = 0.012 + 0.012 * float( i ), b = a + ( mod( float( i ), 3.0 ) - 1.0 ) * 0.2; s += dome( normalize( vec3( sin( b ), e, - cos( b ) ) ), 0.0, 0.0 ) / 6.0; }
	} else if ( k < 19 ) {
		for ( int i = 0; i < uN / 4; i ++ ) { float y = sqrt( ( float( i ) + 0.5 ) / float( uN / 4 ) ), r = sqrt( 1.0 - y * y ), p = float( i ) * 2.39996323; vec3 d = vec3( r * cos( p ), y, r * sin( p ) ); s += k == 17 ? skyView( d ) : dome( d, 0.0, 0.0 ); }
		s *= 3.14159265 / float( uN / 4 );
	} else if ( k == 19 ) { s = vec3( textureLod( tShade, uShadeUv, 0.0 ).r + textureLod( tShade, uShadeUv + vec2( 0.004, 0.002 ), 0.0 ).r + textureLod( tShade, uShadeUv - vec2( 0.002, - 0.004 ), 0.0 ).r ) / 3.0; }
	else { for ( int i = 0; i < 5; i ++ ) s += dome( normalize( vec3( float( i % 3 - 1 ) * 0.3, 1.0, float( i / 3 ) * 0.4 - 0.2 ) ), 0.0, 1.0 ) / 5.0; }
	outColor = vec4( s, 1.0 );
}`;

const D = Math.PI / 180, SUNS = KINDS.length * HAZES.length * HEIGHTS.length, NIGHTS = SUNS + KINDS.length * MOONS.length, TOTAL = ROWS, load = Assets.prototype.bytes; let table: SkyLight | null = null;
Assets.prototype.bytes = async function (p: string) { if (p !== 'sky/light.bin.gz') return load.call(this, p); try { const b = await load.call(this, p); table = new SkyLight(b); return b; } catch { return new ArrayBuffer(TOTAL * PARTS * 2); } };
const stage = createStage({ ground: false }); if (!params.has('quality')) console.log('[shot] measured with the clouds of high');
const sky = await attachToStage(stage, { hour: 12, weather: 'clear' }), S = sky as any, passes = S.passes as Passes; stage.renderer.setAnimationLoop(null); // eslint-disable-line
const target = colorTarget(21, 1, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }), uv = new THREE.Vector2(), dome: Uniforms = { uD: S.numbers.uD, tSkyView: { value: S.atmosphere.view.texture }, ...S.clouds.lookup };
const read = passMaterial('sky-read', READ_FRAG, { ...dome, tCube: { value: S.mirror.src.texture }, tShade: { value: S.clouds.shadow.texture }, uShadeUv: { value: uv }, uN: { value: 512 } }), raw = new Float32Array(84), horizon = new Float32Array(24);
let seed = 7; const rnd = () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

/** Horizon( azimuth ) = far + lobe · f( toward the light ), by least squares. */
function fit(out: Light, h: Float32Array, to: THREE.Vector3): void {
  for (let c = 0; c < 3; c++) { let a = 0, b = 0, ab = 0, y = 0, yb = 0; for (let i = 0; i < 8; i++) { const t = (i * Math.PI) / 4; let s = Math.max(0, Math.sin(t) * to.x - Math.cos(t) * to.z); s *= s; s *= s; const l = s * 0.35 + s * s * s * 0.65, v = h[i * 3 + c]; a++; b += l * l; ab += l; y += v; yb += v * l; } const det = a * b - ab * ab, q = det > 1e-6 ? Math.max(0, (a * yb - ab * y) / det) : 0; out.far[c] = Math.max(0, (y - q * ab) / a); out.lobe[c] = q; }
}
/** Looks at the sky that has been painted. */
function look(out: Light): void {
  for (let i = 0; i < 6; i++) S.mirror.face(i); passes.draw(read, target); const r = stage.renderer, gl = r.getContext() as WebGL2RenderingContext; r.setRenderTarget(target); gl.readPixels(0, 0, 21, 1, gl.RGBA, gl.FLOAT, raw); r.setRenderTarget(null);
  for (let i = 0; i < 9; i++) for (let c = 0; c < 3; c++) out.sh[i * 3 + c] = raw[i * 4 + c]; for (let i = 0; i < 8; i++) for (let c = 0; c < 3; c++) horizon[i * 3 + c] = raw[(9 + i) * 4 + c]; out.clear.set(raw[68], raw[69], raw[70]); out.under.set(raw[72], raw[73], raw[74]);
}
interface State { a: number; b?: number; t?: number; alt: number; az: number; haze: number; moon?: number; moonAz?: number; phase?: number; night?: number }
/** Paints the sky for a state and measures its light, over and over until clouds, haze and light agree. */
function measure(s: State, out: Light = dark()): Light {
  const A = WEATHER[KINDS[s.a]], B = WEATHER[KINDS[s.b ?? s.a]]; sky.held = { sun: { alt: s.alt * D, az: s.az }, moon: { alt: (s.moon ?? -40) * D, az: s.moonAz ?? 0, phase: s.phase ?? 0 }, haze: s.haze, night: s.night }; sky.setWeather(KINDS[s.a], 0); S.stands = false;
  if (s.b !== undefined) mixWeather(S.now, A, B, s.t ?? 0.5); S.kinds.now.fill(0); S.kinds.now[s.a] += 1 - (s.b === undefined ? 0 : s.t ?? 0.5); if (s.b !== undefined) S.kinds.now[s.b] += s.t ?? 0.5;
  G.uEmTime.value = rnd() * 1e5; S.clouds.drift.set(rnd() * 12288, rnd() * 12288); S.clouds.evolve = rnd() * 4000; S.jump = false; S.warm = true; S.astronomy(true); S.weather(0); const cam = stage.camera.getWorldPosition(new THREE.Vector3());
  for (const _ of S.clouds.whole(S.cloudParams, S.cloudLight(), cam)); const kept = S.table; S.table = null; const l = dark(); S.lit = l; S.light = dark(); for (let i = 0; i < 6; i++) { S.shade(1); look(l); fit(l, horizon, S.usingMoon ? S.moon : S.sun); } S.table = kept;
  out.sh.set(l.sh); out.far.set(l.far); out.lobe.set(l.lobe); out.clear.copy(l.clear); out.under.copy(l.under); return out;
}
const list = (l: Light): number[] => [...l.sh, ...l.far, ...l.lobe, l.clear.x, l.clear.y, l.clear.z, l.under.x, l.under.y, l.under.z], TIMES: Record<string, number> = { clear: 3, partly: 8 };
/** One entry of the table: the mean over several places, hours of the wind and directions of the sun. */
function entry(e: number): Float64Array {
  const sum = new Float64Array(PARTS), city = e >= NIGHTS, night = e >= SUNS && !city, k = city ? e - NIGHTS : night ? ((e - SUNS) / MOONS.length) | 0 : (e / (HAZES.length * HEIGHTS.length)) | 0, n = (TIMES[KINDS[k]] ?? 3) * (night ? 2 : 1); seed = e * 7919 + 1;
  for (let i = 0; i < n; i++) {
    const az = ((i + rnd()) / n) * 2 * Math.PI, haze = city || night ? HAZES[1] : HAZES[((e / HEIGHTS.length) | 0) % HAZES.length]; let v: number[], x: THREE.Vector3;
    if (night) { const h = MOONS[(e - SUNS) % MOONS.length], again = seed, a = measure({ a: k, alt: -30, az, haze }), H = horizon.slice(); seed = again; const b = measure({ a: k, alt: -30, az, haze, moon: h, moonAz: az }), f = S.moonlight(); for (let j = 0; j < 27; j++) b.sh[j] = (b.sh[j] - a.sh[j]) / f; for (let j = 0; j < 24; j++) H[j] = (horizon[j] - H[j]) / f; b.clear.sub(a.clear).divideScalar(f); b.under.sub(a.under).divideScalar(f); fit(b, H, S.moon); v = list(b); x = S.moon; }
    else if (city) { v = list(measure({ a: k, alt: -30, az, haze })); for (let j = 0; j < PARTS; j++) sum[j] += v[j] / n; continue; }
    else { v = list(measure({ a: k, alt: HEIGHTS[e % HEIGHTS.length], az, haze, night: 0 })); x = S.sun; }
    const deck = S.clouds.deck(WEATHER[KINDS[k]], stage.camera.position); for (let j = 0; j < PARTS; j++) if (j < 33 || j > 35) v[j] /= deck; // the table holds the light per brightness of the deck
    const l = Math.hypot(x.x, x.z), sh = Float32Array.from(v.slice(0, 27)); turn(sh, x.x / l, -x.z / l); for (let j = 0; j < 27; j++) v[j] = sh[j]; for (let j = 0; j < PARTS; j++) sum[j] += v[j] / n;
  }
  return sum;
}
const lum = (r: number, g: number, b: number) => 0.2126 * r + 0.7152 * g + 0.0722 * b;
/** Light that the sky sheds on a surface with this normal, as the shaders reckon it. */
const shine = (sh: Float32Array, x: number, y: number, z: number, c: number) => 0.886227 * sh[c] + 1.023328 * (sh[3 + c] * y + sh[6 + c] * z + sh[9 + c] * x) + 0.858086 * (sh[12 + c] * x * y + sh[15 + c] * y * z + sh[21 + c] * x * z) + sh[18 + c] * (0.743125 * z * z - 0.247708) + 0.429043 * sh[24 + c] * (x * x - y * y);
Object.assign(window, {
  __total: TOTAL, __measure: measure,
  __bake: (from: number, to: number): string => { const h = new Uint16Array((Math.min(to, TOTAL) - from) * PARTS); for (let e = from; e < Math.min(to, TOTAL); e++) h.set(Array.from(entry(e), (v) => THREE.DataUtils.toHalfFloat(v)), (e - from) * PARTS); let s = ''; for (const b of new Uint8Array(h.buffer)) s += String.fromCharCode(b); return btoa(s); },
  __compare: (n: number, start = 1): object[] => {
    if (!table) throw new Error('no table yet'); const out: object[] = [], got = dark();
    for (let i = 0; i < n; i++) {
      seed = start * 1000 + i; const night = rnd() < 0.15, alt = night ? -30 : rnd() < 0.4 ? -8 + rnd() * 20 : 5 + rnd() * 73, a = (rnd() * KINDS.length) | 0, b = rnd() < 0.3 ? (rnd() * KINDS.length) | 0 : undefined, s: State = { a, b, t: 0.5, alt, az: rnd() * 6.283, haze: 0.06 + rnd() * 0.15, moon: night && rnd() < 0.7 ? 3 + rnd() * 70 : -40, moonAz: rnd() * 6.283, phase: 0 };
      const m = measure(s); S.ask = 0; S.weigh(1); table.read(got, S.kinds.lit, S.kinds.deck, alt, s.haze, S.sun, S.moon, S.usingMoon ? S.moonlight() : 0, S.ctx.env.night ** 1.5); const q = S.usingMoon ? S.moon : S.sun, l = Math.hypot(q.x, q.z), at = (L: Light, x: number, y: number, z: number) => [0, 1, 2].map((c) => shine(L.sh, x, y, z, c));
      const pair = (x: number, y: number, z: number) => { const u = at(got, x, y, z), v = at(m, x, y, z), U = lum(u[0], u[1], u[2]), V = lum(v[0], v[1], v[2]); return [+(U / V).toFixed(3), +(u[2] / u[0] / (v[2] / v[0])).toFixed(3)]; };
      out.push({ s: `${KINDS[a]}${b === undefined ? '' : '/' + KINDS[b]} ${alt.toFixed(0)}° haze ${s.haze.toFixed(2)}${S.usingMoon ? ' moon ' + s.moon!.toFixed(0) : ''}`, level: lum(at(m, 0, 1, 0)[0], at(m, 0, 1, 0)[1], at(m, 0, 1, 0)[2]), up: pair(0, 1, 0), sunny: pair(q.x / l, 0, q.z / l), away: pair(-q.x / l, 0, -q.z / l), under: +(got.under.y / m.under.y).toFixed(3), far: +(got.far[1] / Math.max(m.far[1], 1e-6)).toFixed(3) });
    }
    return out;
  },
  __ready: true,
});
