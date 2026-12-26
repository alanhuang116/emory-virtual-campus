import * as THREE from 'three';
import type { GameContext, WorldQuery } from '../core/types.ts';
import { skyOver } from '../render/bakedLight.ts';
import { G } from '../render/globals.ts';

/**
 * How much snow lies at a place, for the processor. One measure for what is heard underfoot (src/audio/steps.ts, wheels.ts) and for what feet and wheels leave behind (prints.ts), and it says what the ground shows:
 * the formulas are those of `grWinter` in terrain/shader.ts, of the lines on snow in terrain/simple.ts and, for steps, decks and other floors, of `emWeatherSurface` in render/globals.ts. Whoever changes one of them
 * changes it here too. SNOW_GLSL is the same once more, for the pixels of a print.
 */

/** What is known about the ground of a place. given: trodden or cleared by `trod` (lawns, beds, streets); paving: trodden in patches; walk: trodden along its middle, `trod` = metres from there; never: kerb faces, steep banks and water carry no snow; floor: steps, decks and terraces, on which nobody has walked. */
export const UNDER = { unknown: 0, given: 1, paving: 2, walk: 3, never: 4, floor: 5 } as const;

/** What lies at a place. */
export class Lie {
  /** Share of the place that is white; how thick the snow is there, 0 a veil … 1; how damp the rest is, because it has just melted. */ cover = 0; thick = 0; damp = 0;
  /** UNDER; how trodden, and how that changes per metre to the east and to the south; how much of the first snow its own relief takes in (the mean of what the pixels find in its texture); the open sky before the ramp of emOpen; how much of the snow stays on this slope. */ kind = 0; trod = 0; dx = 0; dz = 0; rough = 0.48; sky = 1; keeps = 1;
}

const clamp = (x: number): number => (x < 0 ? 0 : x > 1 ? 1 : x), smooth = (a: number, b: number, x: number): number => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
/** The straight ramps of the ground's programs. */
const ramp = (a: number, b: number, x: number): number => clamp(((x - a) * 1.3158) / (b - a) - 0.1579);

/** The two sorts of clouds in the ground's noise (terrain/noise.ts), at half the resolution. */
const CLOUDS = 256; let clouds: Uint8Array | null = null;
export function keepClouds(a: Uint8Array, n: number): void {
  const o = (clouds ??= new Uint8Array(CLOUDS * CLOUDS * 2)), s = n / CLOUDS, half = (s * s) / 2; for (let y = 0, k = 0; y < CLOUDS; y++) for (let x = 0; x < CLOUDS; x++) for (let c = 0; c < 2; c++) { let t = half; for (let j = 0; j < s; j++) for (let i = 0; i < s; i++) t += a[((y * s + j) * n + x * s + i) * 4 + c]; o[k++] = t / (s * s); }
}
/** One of them (0 broad, 1 finer) at a place, tiled every so many metres. */
function cloud(x: number, z: number, metres: number, c: number): number {
  if (!clouds) return 0.5; const u = (x / metres) * CLOUDS - 0.5, v = (z / metres) * CLOUDS - 0.5, i = Math.floor(u), j = Math.floor(v), f = u - i, g = v - j, W = CLOUDS - 1, a = (j & W) * CLOUDS, b = ((j + 1) & W) * CLOUDS, l = i & W, r = (i + 1) & W, p = clouds[(a + l) * 2 + c], q = clouds[(b + l) * 2 + c];
  const t = p + (clouds[(a + r) * 2 + c] - p) * f; return (t + (q + (clouds[(b + r) * 2 + c] - q) * f - t) * g) / 255;
}

/** The ground of small devices (tiers mini and low) is drawn by a shorter program, in which snow lies a little differently. */
let small = false; export function snowFor(tier: string): void { small = tier === 'mini' || tier === 'low'; }
const N = new THREE.Vector3(); /** So far over the ground begins what is not the ground itself but built on it. */ const BUILT = 0.03;

/** What lies at x, z for somebody who stands there at height y. */
export function snowAt(w: WorldQuery, x: number, y: number, z: number, o: Lie): Lie {
  const all = G.uEmWeather.value.z, rim = G.uEmRimAt.value, over = y - w.groundHeight(x, z); o.cover = o.thick = o.damp = o.trod = o.dx = o.dz = 0; o.keeps = 1; o.rough = 0.48; o.kind = over > BUILT ? UNDER.floor : UNDER.unknown;
  o.sky = skyOver(x, z, over + 0.6); if (o.kind !== UNDER.floor) { o.keeps = ramp(0.35, 0.9, w.groundNormal(x, z, N).y); ways.under(w, x, z, o); } if (all < 0.004) return o; const open = clamp(o.sky * rim.z + rim.w); if (o.kind === UNDER.never) return o;
  if (o.kind === UNDER.floor) { const p = x * 2.1, q = z * 2.1, n = 0.5 + 0.25 * (Math.sin(p + 2 * Math.sin(q * 0.7)) + Math.sin(q * 1.9 + 2 * Math.sin(p * 0.8))), k = all * 6.6 * open - n * (1.7 - all) - 0.12; o.cover = clamp(k); o.thick = clamp(k * 0.5); o.damp = (1 - o.cover) * ramp(0.1, 0.5, all * open); return o; }
  const slow = cloud(x, z, 61, 0), slow2 = cloud(x, z, 61, 1), fine = cloud(x, z, 7.3, 0), fine2 = cloud(x, z, 7.3, 1), a = all * 1.18 * o.keeps * open, trod = o.kind === UNDER.walk ? ramp(1.25, 0.35, Math.abs(o.trod + (slow - 0.5) * 1.4) + (fine - 0.5) * 0.8) : o.kind === UNDER.paving ? ramp(0.3, 0.62, slow * 0.7 + fine * 0.3) * 0.9 : o.trod;
  const d = small ? a * (1.9 - 1.3 * Math.min(trod, 1.2)) - o.rough - (fine * 0.42 + fine2 * 0.36 + slow2 * 0.22 - 0.5) * 1.6 : a * (1.9 - 1.3 * trod) - o.rough - (fine * 0.36 + fine2 * 0.26 + cloud(x, z, 1.9, 1) * 0.18 + slow2 * 0.2 - 0.5) * 1.6;
  o.cover = small ? clamp((d + 0.05) * 9) : smooth(-0.04, 0.04, d); o.thick = ramp(0, 0.45, d); o.damp = (1 - o.cover) * ramp(0.1, 0.5, a); return o;
}

const one = new Lie();
/** The mean of what a sole or a tyre touches: from x, z the way `ex`, `ez` ahead and as much behind, `wide` metres to either side. Nothing for somebody at height y who has no ground of the campus under him, but the floor of a shuttle. */
export function snowUnder(w: WorldQuery, x: number, y: number, z: number, ex: number, ez: number, wide: number, o: Lie): Lie {
  const k = wide / (Math.hypot(ex, ez) || 1); let cover = 0, thick = 0, damp = 0; const floor = w.floorHeight(x, z, y + 0.5); if (y - floor > 0.4) { snowAt(w, x, y, z, o); o.cover = o.thick = o.damp = 0; return o; } for (let i = 0; i < 6; i++) { const t = (i - 2.5) * 0.4, s = i & 1 ? k : -k; snowAt(w, x + ex * t - ez * s, floor, z + ez * t + ex * s, one); cover += one.cover; thick += one.thick * one.cover; damp += one.damp; }
  Object.assign(o, one); o.thick = cover > 0 ? thick / cover : 0; o.cover = cover / 6; o.damp = damp / 6; return o;
}

/** The same for a pixel. `from`: UNDER + the relief, and how trodden; `keeps`: the open sky times what stays on the slope; `all`: how much snow lies on the campus. Out comes: share of the place that is white, thickness, how trodden. `px`: metres per pixel. */
export const SNOW_GLSL = /* glsl */ `
uniform sampler2D uClouds;
#define RAMP( a, b, x ) clamp( ( ( x ) - ( a ) ) * ( 1.3158 / ( ( b ) - ( a ) ) ) - 0.1579, 0.0, 1.0 )
vec3 snowHere( vec2 xz, vec2 from, float keeps, float all, float px ) {
	float l = max( log2( px * 70.0 ), 0.0 ); vec2 slow = texture( uClouds, xz / 61.0 ).rg, fine = textureLod( uClouds, xz / 7.3, l ).rg;
	float kind = floor( from.x ), rough = from.x - kind; if ( kind > 4.5 ) { vec2 q = xz * 2.1; float n = 0.5 + 0.25 * ( sin( q.x + 2.0 * sin( q.y * 0.7 ) ) + sin( q.y * 1.9 + 2.0 * sin( q.x * 0.8 ) ) ), k = all * 6.6 * keeps - n * ( 1.7 - all ) - 0.12; return vec3( clamp( vec2( k, k * 0.5 ), 0.0, 1.0 ), 0.0 ); }
	float a = all * 1.18 * keeps, trod = kind > 2.5 ? RAMP( 1.25, 0.35, abs( from.y + ( slow.r - 0.5 ) * 1.4 ) + ( fine.r - 0.5 ) * 0.8 ) : kind > 1.5 ? RAMP( 0.30, 0.62, slow.r * 0.7 + fine.r * 0.3 ) * 0.9 : from.y, d, k;
	#ifdef LEAN
		d = a * ( 1.9 - 1.3 * min( trod, 1.2 ) ) - rough - ( fine.r * 0.42 + fine.g * 0.36 + slow.g * 0.22 - 0.5 ) * 1.6; k = clamp( ( d + 0.05 ) / ( 0.10 + min( px * 2.0, 0.25 ) ), 0.0, 1.0 );
	#else
		d = a * ( 1.9 - 1.3 * trod ) - rough - ( fine.r * 0.36 + fine.g * 0.26 + textureLod( uClouds, xz / 1.9, l + 1.94 ).g * 0.18 + slow.g * 0.20 - 0.5 ) * 1.6; float soft = 0.03 + min( px * 4.0, 0.30 ); k = smoothstep( - soft, soft, d );
	#endif
	return vec3( k, RAMP( 0.0, 0.45, d ), trod );
}
`;

/** Metres along an edge of the map of ways and per texel; how far the visitor may go from its middle before the next one is drawn. */
const TEXELS = 192, CELL = 0.3, HALF = (TEXELS * CELL) / 2, AWAY = 7, LAYER = 29;
const VERT = /* glsl */ `
in vec4 aMat, aMix; uniform vec4 uWin; out vec4 vMat, vMix; out vec2 vPat; out vec3 vW;
void main() { vMat = floor( aMat * 255.0 + 0.5 ); vMix = aMix; vPat = uv; vW = position; gl_Position = vec4( ( position.xz - uWin.xy ) * uWin.z, 0.5 + ( uWin.w - position.y ) * 0.002, 1.0 ); }`;
/** `grTrod` of terrain/shader.ts, before the noise that prints and steps look up for themselves. */
const FRAG = /* glsl */ `
in vec4 vMat, vMix; in vec2 vPat; in vec3 vW; uniform sampler2D tNoise; uniform float uSmall; out vec4 o;
#define RAMP( a, b, x ) clamp( ( ( x ) - ( a ) ) * ( 1.3158 / ( ( b ) - ( a ) ) ) - 0.1579, 0.0, 1.0 )
void main() {
	int code = int( vMat.x + 0.5 ), mark = code / 32, flags = int( vMat.w + 0.5 ); code -= 32 * mark; vec3 up = cross( dFdx( vW ), dFdy( vW ) ); float kind = 2.0, v = 0.0, rough = code == 4 || code == 5 ? 0.40 : code == 6 ? 0.54 : 0.48;
	if ( mark == 0 && ( ( flags & 4 ) != 0 || up.y * up.y < 0.25 * dot( up, up ) ) || code == 13 ) kind = 4.0;
	else if ( code == 0 || code == 6 || code == 7 || code > 10 && code < 14 || code > 15 ) { kind = 1.0; v = vMix.z * 0.6; }
	else if ( code == 14 ) { kind = 1.0; v = 0.05; }
	else if ( code == 4 || code == 5 ) {
		bool lane = ( flags & 8 ) != 0 && mark == 0; float n = floor( vPat.y / 64.0 + 0.5 ), y = vPat.y - 64.0 * n, wide = max( vMat.z * 0.02, 2.0 ), keep = lane ? vMat.y / 255.0 * clamp( ( n * wide * 0.5 - abs( y ) ) * 2.0 + 0.8, 0.0, 1.0 ) : 0.0, l = abs( ( fract( y / wide + n * 0.5 ) - 0.5 ) * wide + ( texture( tNoise, vW.xz / 61.0 ).r - 0.5 ) * 0.5 );
		kind = 1.0; v = 0.35 + 0.40 * exp( - ( l - 0.80 ) * ( l - 0.80 ) / 0.1089 ) * keep + 0.6 * RAMP( 0.2, 0.9, vMix.x * 2.55 );
	} else if ( code == 9 || code == 10 ) kind = 1.0 + uSmall;
	else if ( ( flags & 1 ) != 0 && ( code == 1 || code == 8 || code == 15 || ( flags & 32 ) == 0 ) ) { kind = 3.0; v = clamp( vPat.y, - 7.9, 7.9 ); }
	o = vec4( kind / 255.0, kind > 2.5 ? v / 16.0 + 0.5 : v / 1.6, rough, fract( vW.y / 0.256 ) );
}`;
interface GroundMesh extends THREE.Mesh { version: number }

/**
 * Where the ways run and how trodden they are, known only to the mesh of the ground: it is drawn once from above round the visitor, small, and comes back into the memory of the processor some pictures later without
 * anybody waiting for it. Only while snow lies, again after some steps. Until it is there, and should it ever fail, the map of surfaces has to do.
 */
export class Ways {
  private data = new Uint8Array(0); private next = new Uint8Array(0); private x = 0; private z = 0; private known = false; private holes = false; private version = -1; private busy = false; private ready = false; private asked = false; private dead = 0; private wait = 0;
  private rt: THREE.WebGLRenderTarget | null = null; private mat: THREE.ShaderMaterial | null = null; private cam = new THREE.OrthographicCamera(-HALF, HALF, HALF, -HALF, 1, 800); private stage = new THREE.Scene(); private mesh: GroundMesh | null = null; private grey = new THREE.Color(); /** Maps drawn so far. */ drawn = 0;

  /** The clouds of the ground as a picture; another one takes its place while the campus is loading. */
  get noise(): THREE.Texture | null { return (this.mesh?.userData.textures as { noise?: THREE.Texture } | undefined)?.noise ?? null; }
  /** Sets what is known about the kind of ground there. */
  under(w: WorldQuery, x: number, z: number, o: Lie): void {
    const s = w.surfaceAt(x, z); if (s === 'water') { o.kind = UNDER.never; return; } const u = (x - this.x + HALF) / CELL - 0.5, v = (z - this.z + HALF) / CELL - 0.5, i = Math.floor(u), j = Math.floor(v), T = TEXELS;
    if (this.known && i >= 0 && j >= 0 && i < T - 1 && j < T - 1) {
      const d = this.data, k = (j * T + i) * 4, f = u - i, g = v - j; let m = k + (f > 0.5 ? 4 : 0) + (g > 0.5 ? T * 4 : 0); if (d[m] === UNDER.never) for (let n = 0; n < 4; n++) { const q = k + (n & 1) * 4 + (n >> 1) * T * 4; if (d[q] && d[q] !== UNDER.never) { m = q; break; } } /* nobody stands on the face of a step or a kerb, but beside it */ const kind = d[m]; if (kind) {
        const a = d[k + 1], b = d[k + 5], c = d[k + T * 4 + 1], e = d[k + T * 4 + 5], even = d[k] === kind && d[k + 4] === kind && d[k + T * 4] === kind && d[k + T * 4 + 4] === kind, size = kind === UNDER.walk ? 16 / 255 : 1.6 / 255, zero = kind === UNDER.walk ? 8 : 0; o.kind = kind; o.rough = d[m + 2] / 255;
        o.trod = (even ? a + (b - a) * f + (c + (e - c) * f - a - (b - a) * f) * g : d[m + 1]) * size - zero; if (even) { o.dx = ((b - a) * (1 - g) + (e - c) * g) * (size / CELL); o.dz = ((c - a) * (1 - f) + (e - b) * f) * (size / CELL); } return;
      }
    }
    if (s === 'asphalt') { o.kind = UNDER.given; o.trod = 0.95; o.rough = 0.4; } else if (s === 'concrete' || s === 'brick' || s === 'stone' || s === 'metal' || s === 'wood') o.kind = UNDER.paving; else o.kind = UNDER.given;
  }

  /** How far over the height that the world gives for x, z the ground is drawn there (its triangles are coarser), metres: what lies flat on it has to lie on what one sees. 0 where nobody knows. */
  lift(w: WorldQuery, x: number, z: number): number {
    const u = (x - this.x + HALF) / CELL - 0.5, v = (z - this.z + HALF) / CELL - 0.5, i = Math.floor(u), j = Math.floor(v), T = TEXELS, d = this.data; if (!this.known || i < 0 || j < 0 || i > T - 2 || j > T - 2) return 0; let sum = 0, all = 0;
    for (let n = 0; n < 4; n++) {
      const a = i + (n & 1), b = j + (n >> 1), k = (b * T + a) * 4; if (!d[k] || d[k] === UNDER.never) continue; const g = w.groundHeight(this.x - HALF + (a + 0.5) * CELL, this.z - HALF + (b + 0.5) * CELL); let e = (d[k + 3] / 255) * 0.256 - g; e -= Math.round(e / 0.256) * 0.256; if (Math.abs(e) > 0.06) continue; // only the last quarter of a metre is known, and that is enough
      const f = (n & 1 ? u - i : 1 - u + i) * (n >> 1 ? v - j : 1 - v + j); sum += e * f; all += f;
    }
    return all > 0.3 ? sum / all : 0;
  }

  /** Snow is on its way: makes the program beside the running page. */
  prepare(ctx: GameContext): void {
    const m = (this.mesh ??= (ctx.scene.getObjectByName('ground-near') as GroundMesh | undefined) ?? null); if (this.asked || !m) return; this.asked = true; this.data = new Uint8Array(TEXELS * TEXELS * 4); this.next = new Uint8Array(TEXELS * TEXELS * 4);
    this.rt = new THREE.WebGLRenderTarget(TEXELS, TEXELS, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false }); this.mat = new THREE.ShaderMaterial({ name: 'ways', glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: FRAG, side: THREE.DoubleSide, blending: THREE.NoBlending, uniforms: { uWin: { value: new THREE.Vector4() }, tNoise: { value: null }, uSmall: { value: 0 } } });
    const r = ctx.renderer, was = r.getRenderTarget(), own = m.material; this.cam.up.set(0, 0, -1); this.cam.layers.set(LAYER); this.stage.matrixWorldAutoUpdate = false; m.material = this.mat; this.stage.children.push(m); r.setRenderTarget(this.rt); let job: Promise<unknown>;
    try { job = r.compileAsync(this.stage, this.cam); } finally { this.stage.children.length = 0; m.material = own; r.setRenderTarget(was); } void job.then(() => { this.ready = true; }, () => { this.dead = 9; });
  }
  /** Once in a frame while snow lies. */
  update(ctx: GameContext, x: number, z: number, dt: number): void {
    const m = this.mesh; this.wait -= dt; if (!this.asked) this.prepare(ctx); if (!m || !this.ready || this.busy || this.dead > 3 || this.wait > 0) return; if (this.known && Math.max(Math.abs(x - this.x), Math.abs(z - this.z)) < AWAY && !(this.holes && m.version !== this.version)) return;
    const r = ctx.renderer, u = this.mat!.uniforms, c = this.cam, y = ctx.world.groundHeight(x, z), target = r.getRenderTarget(), auto = r.autoClear, alpha = r.getClearAlpha(), { stage } = this, version = m.version; this.wait = 0.4; this.busy = true; r.getClearColor(this.grey);
    (u.uWin.value as THREE.Vector4).set(x, z, 1 / HALF, y); u.tNoise.value = this.noise; u.uSmall.value = small ? 1 : 0; c.position.set(x, y + 400, z); c.lookAt(x, y, z); c.updateMatrixWorld(); m.layers.enable(LAYER); stage.children.push(m); stage.overrideMaterial = this.mat;
    try { r.setClearColor(0, 0); r.setRenderTarget(this.rt); r.autoClear = true; r.render(stage, c); } finally { stage.children.length = 0; m.layers.disable(LAYER); r.setRenderTarget(target); r.setClearColor(this.grey, alpha); r.autoClear = auto; } this.drawn++;
    void r.readRenderTargetPixelsAsync(this.rt!, 0, 0, TEXELS, TEXELS, this.next).then(() => {
      const d = this.next; this.next = this.data; this.data = d; this.x = x; this.z = z; this.known = true; this.version = version; let none = 0; for (let j = 66; j < 126; j += 3) for (let i = 66; i < 126; i += 3) if (!d[(j * TEXELS + i) * 4]) none++; this.holes = none > 40; this.busy = false; this.dead = 0; // some of the ground round him had not arrived yet
    }, () => { this.busy = false; this.dead++; });
  }
  /** Another quality: other tiles, other programs. */
  again(): void { this.known = false; }
}
export const ways = new Ways();
