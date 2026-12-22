import * as THREE from 'three';
import { EM_PARS, G } from '../../render/globals.ts';
import type { LifeData } from './data.ts';
import type { Habitat } from './habitat.ts';
import { clamp, cos, ease1, len2, sin, smooth, wrap } from './num.ts';

/** Tiles of the atlas, in the order of the shader. */
const TILES = ['swallowtail', 'fritillary', 'sulphur', 'moth_body', 'bee'] as const, BODY = 3, BEE = 4, WING = 1, SIDE = 3, GNAT = 4, SPARK = 5, MOTH = 6, W = 12, TAU = Math.PI * 2;
/** Most of each; the arrays are made for this. */
const FLIES = 6, BEES = 10, MOVING = FLIES * 3 + BEES, SWARMS = 3, SWARM = 70, SPARKS = 520, BOX = 64, LAMPS = 4, SWIRL = 12, MOTHS = LAMPS * SWIRL;

/** Butterflies: tile, tint, metres from tip to tip, beats a second, speed, share of gliding, and how common each is in spring, summer and autumn. */
interface Wing { tile: number; tint: [number, number, number]; span: number; hz: number; v: number; glide: number; when: [number, number, number] }
const KINDS: Wing[] = [
  { tile: 0, tint: [1, 1, 1], span: 0.105, hz: 6, v: 2.3, glide: 0.45, when: [4, 5, 1.5] },
  { tile: 1, tint: [1, 1, 1], span: 0.078, hz: 8.5, v: 2.1, glide: 0.3, when: [0.5, 3, 4] },
  { tile: 2, tint: [0.90, 0.80, 0.115], span: 0.066, hz: 9.5, v: 2.5, glide: 0.08, when: [2, 2.5, 5] },
  { tile: 2, tint: [0.92, 0.92, 0.84], span: 0.049, hz: 10.5, v: 1.7, glide: 0.05, when: [4, 1.5, 0.5] },
];

const VERT = /* glsl */ `
precision highp sampler3D;
${EM_PARS}
uniform vec4 uTile[ ${TILES.length} ]; uniform vec2 uRoot[ ${TILES.length} ]; uniform vec4 uSwarm[ ${SWARMS} ]; uniform vec4 uLamp[ ${LAMPS} ]; uniform vec2 uSpark; uniform float uPix; // pixel: size of one at a metre
in vec4 aA, aB, aC; out vec2 vUv; out vec4 vCol; out vec3 vW; flat out float vK;
/* a moth about its lamp: loops that never close, in towards the light and out again */
vec3 moth( vec3 L, vec3 r, float t ) {
	vec3 a = r * 43.0; float w = r.z * r.z, far = 0.23 + ( 0.10 + 0.55 * w ) * ( 0.5 + 0.5 * sin( t * ( 0.5 + 0.7 * r.x ) + a.x ) ) + 0.035 * sin( t * 9.0 + a.y ), th = ( r.x < 0.5 ? 1.0 : -1.0 ) * ( t * ( 2.2 + 1.8 * r.y ) * ( 1.15 - 0.62 * w ) + 0.8 * sin( t * 1.3 + a.z ) ) + a.y;
	return L + vec3( sin( th ) * far, ( 0.10 + 0.32 * r.y ) * sin( t * ( 1.6 + 1.9 * r.z ) + a.z ) + 0.06 * sin( t * 7.3 + a.x ), cos( th ) * far );
}
void main() {
	float kind = mod( aB.x, 8.0 ), size = aA.w, t = uEmTime; int tile = int( aB.x / 8.0 ); vec2 q = position.xy; vec3 c = aA.xyz, p = c, r = aB.yzw; vK = kind; vUv = q; vCol = vec4( 0.0 ); gl_Position = vec4( 0.0, 0.0, 2.0, 1.0 ); vW = c;
	if ( kind < ${SIDE + 0.5} ) { // wings and bodies
		if ( size <= 0.0 ) return;
		float sy = sin( r.x ), cy = cos( r.x ), sp = sin( r.y ), cp = cos( r.y ); vec3 left = vec3( cy, 0.0, - sy ), ahead = vec3( sy * cp, sp, cy * cp ), up = cross( ahead, left ), n = vec3( 0.0, 1.0, 0.0 ), sun = uEmSunColor * aC.a; vec2 root = uRoot[ tile ]; vec4 T = uTile[ tile ], vis = emVisCoeffs( c ); sun *= emCloudShadow( c );
		if ( kind < ${SIDE - 0.5} ) {
			float m = kind < ${WING + 0.5} ? 1.0 : - 1.0, sf = sin( r.z ), cf = cos( r.z ), x = ( q.x - 0.02 ) * size; vec3 out_ = left * m * cf + up * sf; n = up * cf - left * m * sf; p = c + out_ * x + ahead * ( root.y - q.y * root.x ) * size;
			bool below = dot( n, cameraPosition - c ) < 0.0; if ( below ) { T.x += T.z + ${(8 / 2048).toFixed(8)}; n = - n; }
			// thin as they are, wings let a good part of the light through
			float s = dot( n, uEmSunDir ); vCol.rgb = ( sun * ( max( s, 0.0 ) + 0.42 * max( - s, 0.0 ) ) + emAmbientIrradiance( c, n, vis ) + 0.42 * emAmbientIrradiance( c, - n, vis ) ) * 0.29;
		} else { // a body: its picture turns about the long axis to face the eye
			vec3 s = cross( ahead, c - cameraPosition ); s = normalize( s.y < 0.0 ? - s : s + 1e-6 ); p = c + ahead * ( q.x - root.y ) * size + s * ( 0.42 - q.y ) * root.x * size; vCol.rgb = ( sun * ( 0.35 + 0.4 * max( dot( s, uEmSunDir ), 0.0 ) ) + emAmbientIrradiance( c, s, vis ) ) * 0.318;
		}
		vCol.rgb *= aC.rgb; vCol.a = 1.0; vUv = T.xy + q * T.zw;
	} else if ( kind < ${GNAT + 0.5} ) { // dancing midges: loops of their own, and the whole dance bobs
		vec4 S = uSwarm[ int( size ) ]; if ( S.w <= 0.0 || aC.x > S.w ) return;
		vec3 w = 1.1 + 2.3 * r.yzx, a = r * 40.0; float bob = 0.16 * sin( t * 2.6 + r.x * 1.4 ) * sin( t * 0.7 );
		p = S.xyz + ( vec3( sin( t * w.x + a.x ), 1.5 * sin( t * w.y + a.y ), sin( t * w.z + a.z ) ) * 0.42 + vec3( sin( t * w.y * 2.7 + a.z ), 1.3 * sin( t * w.z * 3.3 + a.x ), sin( t * w.x * 2.9 + a.y ) ) * 0.16 ) * ( 0.55 + 0.75 * r.z ) + vec3( 0.0, bob, 0.0 );
		vec3 v = p - cameraPosition; float d = length( v ), real = 0.0021, wide = max( real, uPix * d * 0.95 ), f = max( dot( v / d, uEmSunDir ), 0.0 ); f *= f; f *= f;
		// wings and hairs glow when the low sun stands behind them, otherwise they are dark specks
		vec4 vis = emVisCoeffs( p ); vCol = vec4( uEmSunColor * emCloudShadow( p ) * ( 0.04 + 0.30 * f + 0.75 * f * f * f ) * ( 0.3 + 1.1 * r.z * r.z ) + emAmbientIrradiance( p, vec3( 0.0, 1.0, 0.0 ), vis ) * 0.05, min( 1.0, 2.6 * real * real / ( wide * wide ) + 0.12 ) * smoothstep( 0.5, 1.2, d ) * smoothstep( 0.0, 0.25, S.w - aC.x + 0.1 ) );
		vec3 R = normalize( cross( v, vec3( 0.0, 1.0, 0.0 ) ) ), U = cross( R, v / d ); q = q * 2.0 - 1.0; vUv = q; p += ( R * q.x + U * q.y ) * wide * 1.4;
	} else if ( kind > ${MOTH - 0.5} ) { // moths: pale spots smeared along their way, bright close to the lamp
		vec4 L = uLamp[ int( size ) ]; if ( L.w <= 0.0 || aC.x > L.w ) return; p = moth( L.xyz, r, t ); vec3 m = p - moth( L.xyz, r, t - 0.012 ), v = p - cameraPosition, l = p - L.xyz; float d = length( v ), s = fract( r.y * 7.3 ), real = 0.0055 + 0.0065 * s * s, wide = max( real, uPix * d * 1.15 ); v /= d;
		vec3 U = m - v * dot( m, v ); float len = length( U ); U /= max( len, 1e-5 ); vec3 R = cross( v, U ); q = q * 2.0 - 1.0; vUv = q; /* wings beat too fast to be seen, only their flicker is left */
		vCol = vec4( uEmLampColor * uEmNight * min( 15.0 / dot( l, l ), 9.0 ) * 0.12 * ( 0.55 - 0.45 * dot( normalize( l ), v ) ) + emAmbientIrradiance( p, vec3( 0.0, 1.0, 0.0 ), emVisCoeffs( p ) ) * 0.1, min( 1.0, 1.6 * real / wide * real / wide ) * wide / ( wide + 0.35 * len ) * smoothstep( 0.4, 1.0, d ) );
		p += U * q.y * ( wide + 0.5 * len ) + R * q.x * wide * ( 0.55 + 0.45 * abs( sin( t * 57.0 + r.x * 90.0 ) ) );
	} else { // fireflies: dark for five seconds, then a flash of half a second while they swoop up
		if ( aC.x > uSpark.x ) return;
		vec3 box = vec3( ${BOX}.0, 1.0, ${BOX}.0 ); float T = 5.0 + 1.7 * r.x, u = fract( t / T + r.y ) * T; if ( u > 0.78 ) return;
		float g = smoothstep( 0.0, 0.14, u ) * smoothstep( 0.78, 0.42, u ), k = u / 0.78, h = 6.2832 * fract( r.z * 7.0 + floor( t / T + r.y ) * 0.38 ); p = c + vec3( sin( t * 0.11 + r.x * 30.0 ), 0.0, sin( t * 0.09 + r.z * 30.0 ) ) * 2.0; p.xz = cameraPosition.xz + mod( p.xz - cameraPosition.xz + box.xz * 0.5, box.xz ) - box.xz * 0.5;
		vec4 vis = emVisCoeffs( p ); float ground = emEnv.a * uEmVisGround.y + uEmVisGround.x; vec3 soil = emEnv.rgb; if ( soil.g < soil.r * 1.02 ) return; // over lawns and under trees, not over streets and roofs
		p.y = ground + 0.45 + 1.1 * r.z * r.z + uSpark.y * r.x + 0.42 * k * k - 0.10 * sin( k * 3.14159 ); p.xz += vec2( sin( h ), cos( h ) ) * 0.34 * k; vec3 v = p - cameraPosition; float d = length( v ), wide = max( 0.042, uPix * d * 5.0 );
		vCol = vec4( vec3( 0.60, 1.0, 0.10 ) * g * 0.75 * min( 1.0, 0.0022 / ( wide * wide ) + 0.16 ), g * smoothstep( 1.2, 3.0, d ) ); vec3 R = normalize( cross( v, vec3( 0.0, 1.0, 0.0 ) ) ), U = cross( R, v / d ); q = q * 2.0 - 1.0; vUv = q; p += ( R * q.x + U * q.y ) * wide;
	}
	vW = p; gl_Position = projectionMatrix * viewMatrix * vec4( p, 1.0 );
}`;
const FRAG = /* glsl */ `
precision highp sampler3D;
${EM_PARS}
uniform sampler2D uAtlas; in vec2 vUv; in vec4 vCol; in vec3 vW; flat in float vK; out vec4 o;
void main() {
	if ( vK < ${SIDE + 0.5} ) { vec4 t = texture( uAtlas, vUv ); float a = smoothstep( 0.12, 0.7, t.a ) * vCol.a; if ( vK > ${SIDE - 0.5} ) a = t.a; if ( a < 0.01 ) discard; o = vec4( emAtmosphere( t.rgb * vCol.rgb, vW ) * a, a ); return; }
	float r = dot( vUv, vUv ); if ( r > 1.0 ) discard;
	if ( vK < ${GNAT + 0.5} ) { float a = vCol.a * smoothstep( 1.0, 0.25, r ); o = vec4( emAtmosphere( vCol.rgb, vW ) * a, a ); return; }
	if ( vK > ${MOTH - 0.5} ) { float a = vCol.a * exp( - r * 2.6 ) * ( 1.0 - r ); o = vec4( emAtmosphere( vCol.rgb, vW ) * a, a ); return; } // soft all the way: next to a lamp anything harder turns into a white chip
	float g = exp( - r * 34.0 ) * 5.0 + exp( - r * 7.0 ) * 0.55; g *= ( 1.0 - r ) * ( 1.0 - r ) * vCol.a; o = vec4( vCol.rgb * g, min( 0.7, g ) ); // light, not matter; the lowered alpha only tells the temporal filter to believe this frame
}`;

/** A butterfly or a bee. */
class Fly {
  /** 0 not there, 1 in the air, 2 sitting */ state = 0; kind = 0; x = 0; y = 0; z = 0; a = 0; pitch = 0; v = 0; vy = 0; tx = 0; ty = 0; tz = 0; down = false; /** where it belongs for a while */ hx = 0; hz = 0; t = 0; wait = 0; veer = 0; rise = 0; ph = 0; glide = false; flap = 0; age = 0; life = 0; lit = 1; lamp = 1; look = 0; size = 1; leave = false; vx = 0; vz = 0;
}

/**
 * What flies and is smaller than a bird: butterflies and bees over lawns and beds on warm days, midges dancing in the low sun, fireflies at dusk in June and July.
 * One draw. Butterflies and bees are moved here; midges and fireflies live entirely in the vertex shader.
 */
export class Air {
  readonly mesh: THREE.Mesh; readonly flies = Array.from({ length: FLIES }, () => new Fly()); readonly bees = Array.from({ length: BEES }, () => new Fly());
  /** wanted at most, set by the quality tier */ limit = { flies: 4, bees: 6, gnats: 40, sparks: 320, moths: 7 };
  private buf: Float32Array; private ib: THREE.InstancedInterleavedBuffer; private geo = new THREE.InstancedBufferGeometry(); private range = { start: 0, count: MOVING * W }; private size: number[] = TILES.map(() => 0); private uniforms; private spawnT = 0; private beeT = 0; private swarmT = 0; private swarms = Array.from({ length: SWARMS }, () => new THREE.Vector4(0, 0, 0, 0)); private full = new Float64Array(SWARMS); private stale = true; private lamps = Array.from({ length: LAMPS }, () => new THREE.Vector4(0, 0, 0, 0)); /** which lamp, −1 none */ private lit = new Int32Array(LAMPS).fill(-1); private lampT = 0;
  constructor(readonly hab: Habitat) {
    this.buf = new Float32Array((MOVING + MOTHS + SWARMS * SWARM + SPARKS) * W); const B = this.buf, rnd = hab.rnd;
    for (let i = 0, o = MOVING * W; i < MOTHS; i++, o += W) { B[o + 3] = Math.floor(i / SWIRL); B[o + 4] = MOTH; B[o + 5] = rnd(); B[o + 6] = rnd(); B[o + 7] = rnd(); B[o + 8] = ((i % SWIRL) + 0.5) / SWIRL; }
    for (let s = 0, o = (MOVING + MOTHS) * W; s < SWARMS; s++) for (let i = 0; i < SWARM; i++, o += W) { B[o + 3] = s; B[o + 4] = GNAT; B[o + 5] = rnd(); B[o + 6] = rnd(); B[o + 7] = rnd(); B[o + 8] = (i + 0.5) / SWARM; }
    for (let i = 0, o = (MOVING + MOTHS + SWARMS * SWARM) * W; i < SPARKS; i++, o += W) { B[o] = rnd() * BOX; B[o + 2] = rnd() * BOX; B[o + 3] = 1; B[o + 4] = SPARK; B[o + 5] = rnd(); B[o + 6] = rnd(); B[o + 7] = rnd(); B[o + 8] = (i + 0.5) / SPARKS; }
    const g = this.geo; g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); this.ib = new THREE.InstancedInterleavedBuffer(B, W); this.ib.setUsage(THREE.DynamicDrawUsage); for (const [k, at] of [['aA', 0], ['aB', 4], ['aC', 8]] as const) g.setAttribute(k, new THREE.InterleavedBufferAttribute(this.ib, 4, at)); g.instanceCount = 1; /* one without size, for the program's sake */
    this.uniforms = { uAtlas: { value: null as THREE.Texture | null }, uTile: { value: TILES.map(() => new THREE.Vector4()) }, uRoot: { value: TILES.map(() => new THREE.Vector2()) }, uSwarm: { value: this.swarms }, uLamp: { value: this.lamps }, uSpark: { value: new THREE.Vector2(0, 0.6) }, uPix: { value: 0.0012 } };
    const m = new THREE.ShaderMaterial({ name: 'life-air', glslVersion: THREE.GLSL3, uniforms: { ...G, ...this.uniforms }, vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor });
    this.mesh = new THREE.Mesh(g, m); this.mesh.name = 'life-air'; this.mesh.frustumCulled = false; this.mesh.matrixAutoUpdate = false; this.mesh.renderOrder = 2; this.mesh.raycast = () => {};
  }
  fill(data: LifeData): void {
    const [aw, ah] = data.meta.atlas, I = data.meta.insects, u = this.uniforms; this.size = TILES.map((k) => I[k][4]); u.uAtlas.value = data.atlas; TILES.forEach((k, i) => { const t = I[k]; u.uTile.value[i].set(t[0] / aw, t[1] / ah, t[2] / aw, t[3] / ah); u.uRoot.value[i].set(t[3] / t[2], t[5]); });
  }
  /** Lamps with moths. */
  get lamplit(): number { let n = 0; for (const l of this.lamps) if (l.w > 0) n++; return n; }
  /** How many there are of each: butterflies, bees, swarms of midges, share of fireflies that flash. */
  get census(): [number, number, number, number] { let a = 0, b = 0, c = 0; for (const f of this.flies) if (f.state) a++; for (const f of this.bees) if (f.state) b++; for (const s of this.swarms) if (s.w > 0) c++; return [a, b, c, this.uniforms.uSpark.value.x]; }
  renew(): void { for (const f of this.flies) f.state = 0; for (const f of this.bees) f.state = 0; for (let i = 0; i < SWARMS; i++) { this.swarms[i].w = 0; this.full[i] = 0; } for (let i = 0; i < LAMPS; i++) { this.lamps[i].w = 0; this.lit[i] = -1; } this.lampT = 0; this.spawnT = this.beeT = this.swarmT = 0; this.stale = true; }

  update(dt: number): void {
    const H = this.hab, env = H.ctx.env, el = env.sunElevation * 57.3, L = this.limit, calm = 1 - smooth((env.wind.length() - 4.5) / 5), dry = 1 - clamp(env.rain * 4 + env.snowfall * 4, 0, 1), sunny = H.warm * smooth((el - 3) / 6) * calm * dry; let moving = false;
    // butterflies and bees
    if ((this.spawnT -= dt) < 0) { this.spawnT = 0.35; const want = Math.round(L.flies * sunny); let n = 0, free: Fly | null = null; for (const f of this.flies) if (f.state) n++; else free ??= f; if (free && n < want) this.arrive(free, false); }
    if ((this.beeT -= dt) < 0) { this.beeT = 0.4; const want = Math.round(L.bees * sunny * (env.season === 'autumn' ? 0.7 : 1)); let n = 0, free: Fly | null = null; for (const f of this.bees) if (f.state) n++; else free ??= f; if (free && n < want) this.arrive(free, true); }
    for (let i = 0; i < FLIES; i++) { const f = this.flies[i]; if (f.state) { this.flutter(f, dt, sunny); moving = true; } this.drawFly(f, i * 3); }
    for (let i = 0; i < BEES; i++) { const f = this.bees[i]; if (f.state) { this.buzz(f, dt, sunny); moving = true; } this.drawBee(f, FLIES * 3 + i); }
    // midges, where the low sun shines past the visitor's head onto a lawn
    const low = H.warm > 0.3 && dry > 0.5 ? smooth((15 - el) / 5) * smooth((el + 0.5) / 1.5) * calm * (1 - smooth((env.cloudCover - 0.55) * 4)) : 0; let swarms = 0;
    for (let i = 0; i < SWARMS; i++) { const s = this.swarms[i], d = len2(s.x - H.fx, s.z - H.fz), aim = low > 0.25 && this.full[i] > 0 && d < 26 ? L.gnats / SWARM : 0; s.w += clamp(aim - s.w, -dt * 0.35, dt * 0.35); if (s.w <= 0) this.full[i] = 0; else swarms++; }
    if ((this.swarmT -= dt) < 0) { this.swarmT = 0.5; if (low > 0.25) for (let i = 0; i < (L.gnats > 30 ? SWARMS : 2); i++) if (!this.full[i]) { this.gather(i); break; } }
    // fireflies: from the middle of May to the middle of August, most around midsummer, only in the hour after sunset
    const day = env.dayOfYear, spark = smooth((day - 138) / 22) * (1 - smooth((day - 200) / 26)) * (H.dusk * smooth((-el - 1.5) / 3) + 0.14 * smooth((-el - 8) / 6)) * dry * calm; this.uniforms.uSpark.value.x = Math.min(1, spark) * (L.sparks / SPARKS);
    this.uniforms.uPix.value = (2 * Math.tan((H.ctx.camera.fov * Math.PI) / 360)) / Math.max(400, H.ctx.renderer.domElement.height || 900); const moths = this.lure(dt, smooth((day - 112) / 35) * (1 - smooth((day - 262) / 32)) * smooth((-el - 4) / 5) * dry * calm);
    this.geo.instanceCount = spark > 0.01 ? MOVING + MOTHS + SWARMS * SWARM + SPARKS : swarms ? MOVING + MOTHS + SWARMS * SWARM : moths ? MOVING + MOTHS : moving ? MOVING : 0; this.mesh.visible = this.geo.instanceCount > 0;
    if (moving || this.stale) { const u = this.ib.updateRanges; if (!u.length) u.push(this.range); this.ib.needsUpdate = true; this.stale = moving; }
  }
  /** Moths belong to the lamps nearest to the visitor; as one falls behind, they appear at another. */
  private lure(dt: number, on: number): boolean {
    const H = this.hab, L = H.spots.lamps, V = this.lamps; let any = false, free = -1; for (let i = 0; i < LAMPS; i++) { const v = V[i], j = this.lit[i]; if (j < 0) { free = i; continue; } const aim = on > 0.05 && len2(v.x - H.fx, v.z - H.fz) < 34 ? (on * this.limit.moths * (0.3 + 0.7 * wrap01(j * 0.0618))) / SWIRL : 0; v.w += clamp(aim - v.w, -dt * 0.5, dt * 0.5); if (v.w <= 0 && !aim) { v.w = 0; this.lit[i] = -1; } else any = true; }
    if (on > 0.05 && free >= 0 && (this.lampT -= dt) < 0) { this.lampT = 0.5; let best = -1, d2 = 28 * 28; for (let k = 0; k < L.length; k += 3) { const e = (L[k] - H.fx) ** 2 + (L[k + 2] - H.fz) ** 2; if (e < d2 && !this.lit.includes(k)) { d2 = e; best = k; } } if (best >= 0) { this.lit[free] = best; V[free].set(L[best], L[best + 1], L[best + 2], 0.001); any = true; } } return any;
  }
  /** Something for the eye in a beam of evening sun: 5 to 13 m off, within 50 degrees of the sun. */
  private gather(i: number): void {
    const H = this.hab, l = H.ctx.env.lightDir, a = Math.atan2(l.x, l.z) + (H.rnd() + H.rnd() - 1) * 0.9, d = H.between(4.5, 13), x = H.fx + sin(a) * d, z = H.fz + cos(a) * d, y = H.height(x, z) + H.between(1.45, 2.1); if (!H.soft(x, z) || H.shade(x, y, z) || l.y < 0.005) return; for (let k = 0; k < SWARMS; k++) if (this.full[k] && len2(this.swarms[k].x - x, this.swarms[k].z - z) < 3.5) return;
    if (!H.may(4) || H.ray(x, y, z, l.x, l.y, l.z, 70)) return; this.swarms[i].set(x, y, z, 0.001); this.full[i] = 1;
  }
  /** One comes from somewhere: beds are tried first, then lawns in the sun. */
  private arrive(f: Fly, bee: boolean): void {
    const H = this.hab, W2 = H.ctx.world; for (let i = 0; i < 6; i++) {
      const a = Math.atan2(H.gx, H.gz) + (H.rnd() + H.rnd() - 1) * 1.9, d = bee ? H.between(2.5, 12) : H.between(7, 19), x = H.fx + sin(a) * d, z = H.fz + cos(a) * d, s = W2.surfaceAt(x, z); if (i < 4 ? s !== 'mulch' : !H.soft(x, z)) continue; const y = H.height(x, z); if (Math.abs(y - H.fy) > 5 || H.shade(x, y + 0.5, z)) continue;
      const e = H.ctx.env, k = e.season === 'summer' ? 1 : e.season === 'autumn' ? 2 : 0; f.kind = 0; if (!bee) { let sum = 0; for (const q of KINDS) sum += q.when[k]; let r = H.rnd() * sum; for (let j = 0; j < KINDS.length; j++) if ((r -= KINDS[j].when[k]) < 0) { f.kind = j; break; } }
      if (H.trunks.near(x, z, 0.9, NEAR)) continue; f.hx = x; f.hz = z; f.x = x + H.between(-1, 1); f.z = z + H.between(-1, 1); const g = H.height(f.x, f.z); if (Math.abs(g - y) > 0.5) continue; f.y = g + (bee ? H.between(0.2, 0.7) : H.between(0.6, 1.8)); f.a = H.rnd() * TAU; f.tx = f.x; f.ty = f.y; f.tz = f.z;
      if (!bee && H.fresh < 2 && H.sees(f.x, f.y, f.z, 0.3)) { // in plain view nobody comes out of thin air: it flies in from the side
        const b = Math.atan2(H.gx, H.gz) + (H.rnd() < 0.5 ? -1 : 1) * H.between(1, 1.4), r = H.between(5, 11), u = H.cx + sin(b) * r, v = H.cz + cos(b) * r, g = H.height(u, v); if (Math.abs(g - y) > 3 || H.sees(u, g + 1.2, v, 0.3) || !H.may(3) || H.hits(u, g + 1.2, v, f.tx, f.ty, f.tz)) return; f.x = u; f.y = g + 1.2; f.z = v; f.a = Math.atan2(f.tx - u, f.tz - v);
      }
      f.state = 1; f.t = f.wait = 0; f.v = f.vy = f.vx = f.vz = 0; f.age = 0; f.life = H.between(35, 110); f.down = f.leave = false; f.lit = f.lamp = 1; f.look = 0; f.ph = H.rnd(); f.size = H.between(0.88, 1.1); return;
    }
  }
  /** In the sun or not? The crowns are asked for nothing, walls now and then. */
  private sun(f: Fly, dt: number): void { const H = this.hab, l = H.ctx.env.lightDir; if ((f.look -= dt) < 0) { f.look = H.between(0.4, 0.8); f.lamp = H.shade(f.x, f.y, f.z) ? 0.12 : l.y > 0.02 && H.may(4) && H.ray(f.x, f.y + 0.03, f.z, l.x, l.y, l.z, 60) ? 0 : 1; } f.lit += (f.lamp - f.lit) * ease1(dt * 6); }

  private flutter(f: Fly, dt: number, sunny: number): void {
    const H = this.hab, K = KINDS[f.kind], dv = len2(f.x - H.px, f.z - H.pz); f.age += dt; this.sun(f, dt); if (dv > 34 && !H.sees(f.x, f.y, f.z, 0.2)) { f.state = 0; return; } if (f.age > f.life || sunny < 0.12) f.leave = true;
    const near = dv < (H.speed > 0.3 ? 1.9 : 0.8) || H.passer(f.x, f.z, 1.1) >= 0;
    if (f.state === 2) { // sitting: wings closed over the back, opened to the sun now and then
      f.wait -= dt; f.t += dt; const u = f.t * 0.42 + f.ph, w = u - Math.floor(u), open = w < 0.5 ? sin(w * TAU) : 0; f.flap += (1.47 - 1.25 * open * open - f.flap) * ease1(dt * 9); f.pitch += (0.18 - f.pitch) * ease1(dt * 8); if (f.wait < 0 || near || f.leave) { f.state = 1; f.t = 0; f.vy = 0.9; f.v = 0.5; f.down = false; this.aim(f, near); } return;
    }
    const dx = f.tx - f.x, dz = f.tz - f.z, d = len2(dx, dz); if (near && f.t > 0.2 && !f.leave) this.aim(f, true); f.t -= dt;
    if (f.t < 0) { f.t = H.between(0.16, 0.5); f.veer = d > 0.7 ? (H.rnd() + H.rnd() - 1) * 1.7 : 0; f.rise = f.down && d < 1 ? 0 : H.between(-0.5, 0.55); f.glide = !f.down && H.rnd() < K.glide; this.feel(f, Math.atan2(dx, dz) + f.veer); }
    const turn = wrap(Math.atan2(dx, dz) + f.veer - f.a); f.a += clamp(turn, -8 * dt, 8 * dt); const v = K.v * (0.45 + 0.55 * Math.max(0, cos(turn))) * (d < 0.8 ? clamp(d / 0.8, 0.14, 1) : 1) * (f.leave ? 1.25 : 1); f.v += (v - f.v) * ease1(dt * 4);
    // every stroke lifts the light body a little, in between it sinks: that is what makes a butterfly dance
    f.ph += dt * K.hz * (f.glide ? 0.12 : f.vy > 0.2 ? 1.12 : 0.92); const beat = f.ph * TAU, want = clamp((f.ty - f.y) * 2.2 + f.rise * (d > 0.6 ? 1 : 0.2), -1.1, 1.3); f.vy += (want - f.vy) * ease1(dt * 5); f.x += sin(f.a) * f.v * dt; f.z += cos(f.a) * f.v * dt; f.y += f.vy * dt; const g = H.height(f.x, f.z) + 0.03; if (g - f.y > 0.25) { /* a bank: back, and another goal */ f.x -= sin(f.a) * f.v * dt; f.z -= cos(f.a) * f.v * dt; f.a = wrap(f.a + 2.4); f.v *= 0.4; f.hx = f.x; f.hz = f.z; this.aim(f, false); } else if (f.y < g) f.y = g; const aim = f.glide ? 0.30 + 0.06 * sin(beat) : 0.32 + 1.02 * cos(beat); f.flap += (aim - f.flap) * ease1(dt * 60); f.pitch += (0.22 + clamp(f.vy * 0.25, -0.2, 0.3) - f.pitch) * ease1(dt * 6);
    if (f.down && d < 0.10 && f.y - f.ty < 0.05) { f.state = 2; f.wait = H.between(4, 13); f.t = 0; f.ph = H.rnd(); f.y = f.ty; f.v = 0; return; } if (d < 0.35 && !f.down) { if (f.leave) { if (!H.sees(f.x, f.y, f.z, 0.2) || dv > 26) { f.state = 0; return; } } this.aim(f, false); }
  }
  /** A wall ahead: turns round and flies along it, away from it. */
  private feel(f: Fly, dir: number): void {
    const H = this.hab; if (!H.may(3)) return; const far = 0.35 + f.v * 0.5, h = H.ray(f.x, f.y + 0.03, f.z, sin(dir), 0, cos(dir), far); if (!h || Math.abs(h.normal.y) > 0.8) return; let nx = h.normal.x, nz = h.normal.z; const l = len2(nx, nz) || 1, s = (nx * sin(dir) + nz * cos(dir) > 0 ? -1 : 1) / l; nx *= s; nz *= s; const side = nz * sin(dir) - nx * cos(dir) > 0 ? 1 : -1, r = H.between(1.2, 2.2);
    f.veer = 0; f.tx = f.x + nx * r + nz * side * r; f.tz = f.z + nz * r - nx * side * r; f.ty = Math.max(f.y, H.height(f.tx, f.tz) + 0.4); f.down = false; const a = Math.atan2(f.tx - f.x, f.tz - f.z); if (h.distance < 0.35) f.a = wrap(f.a + clamp(wrap(a - f.a), -1.5, 1.5));
  }
  /** Next goal: a place to sit, a turn over the bed, or away from the visitor. */
  private aim(f: Fly, scared: boolean): void {
    const H = this.hab; if (!H.may(3)) return; const a = scared || f.leave ? Math.atan2(f.x - H.px, f.z - H.pz) + H.between(-0.8, 0.8) : H.rnd() * TAU, r = f.leave ? H.between(8, 14) : scared ? H.between(3, 6) : 3.4 * Math.sqrt(H.rnd()), x = scared || f.leave ? f.x + sin(a) * r : f.hx + sin(a) * r, z = scared || f.leave ? f.z + cos(a) * r : f.hz + cos(a) * r, soft = H.soft(x, z), g = H.height(x, z), down = !scared && !f.leave && soft && H.rnd() < 0.42, y = down ? g + (H.ctx.world.surfaceAt(x, z) === 'grass' ? 0.055 : 0.028) : g + (f.leave ? H.between(2.5, 5) : scared ? H.between(1, 2.2) : H.between(0.35, 1.7));
    if (H.trunks.near(x, z, 0.5, NEAR) || H.earth(f.x, f.y + 0.06, f.z, x, y + 0.08, z) || H.hits(f.x, f.y + 0.06, f.z, x, y + 0.08, z)) return; if (scared) { f.hx = x; f.hz = z; } f.tx = x; f.ty = y; f.tz = z; f.down = down;
  }
  /** A bee hangs in front of something, then darts to the next. */
  private buzz(f: Fly, dt: number, sunny: number): void {
    const H = this.hab, dv = len2(f.x - H.px, f.z - H.pz); f.age += dt; this.sun(f, dt); if (dv > 15 && (dv > 22 || !H.sees(f.x, f.y, f.z, 0.1)) || (f.leave && dv > 11)) { f.state = 0; return; } if (f.age > f.life || sunny < 0.12) f.leave = true;
    if ((f.wait -= dt) < 0) { const far = f.leave || H.rnd() < 0.14, a = H.rnd() * TAU, r = far ? H.between(2, 4.5) : H.between(0.12, 0.8), x = (far ? f.x : f.tx) + sin(a) * r, z = (far ? f.z : f.tz) + cos(a) * r, y = H.height(x, z) + (f.leave ? 2.5 : H.between(0.07, 0.42)); if (H.soft(x, z) && !H.trunks.near(x, z, 0.4, NEAR) && !H.earth(f.x, f.y + 0.06, f.z, x, y + 0.06, z) && H.may(4) && !H.hits(f.x, f.y, f.z, x + sin(a) * 0.15, y, z + cos(a) * 0.15) && len2(x - H.px, z - H.pz) > 0.7) { f.tx = x; f.ty = y; f.tz = z; f.wait = H.between(0.5, 3.2); } else f.wait = 0.1; }
    f.t += dt; const j = 0.018, k = 34, c = 9.5, ax = (f.tx + j * sin(f.t * 9 + f.ph * 9) - f.x) * k - f.vx * c, az = (f.tz + j * sin(f.t * 7.7 + f.ph * 5) - f.z) * k - f.vz * c, ay = (f.ty + j * sin(f.t * 8.3) - f.y) * k - f.vy * c, m = Math.min(1, 16 / (Math.sqrt(ax * ax + ay * ay + az * az) + 1e-6)); f.vx += ax * m * dt; f.vy += ay * m * dt; f.vz += az * m * dt; const fast = 3.6 / Math.max(3.6, Math.sqrt(f.vx * f.vx + f.vy * f.vy + f.vz * f.vz)); f.vx *= fast; f.vy *= fast; f.vz *= fast; f.x += f.vx * dt; f.y += f.vy * dt; f.z += f.vz * dt; const sp = len2(f.vx, f.vz); if (sp > 0.12) f.a += wrap(Math.atan2(f.vx, f.vz) - f.a) * ease1(dt * 14); else f.a += 0.7 * sin(f.t * 1.3 + f.ph * 7) * dt; f.pitch += (0.16 - clamp(sp * 0.12, 0, 0.3) - f.pitch) * ease1(dt * 8); const g = H.height(f.x, f.z) + 0.03; if (g - f.y > 0.25) { f.x -= f.vx * dt; f.z -= f.vz * dt; f.vx *= -0.5; f.vz *= -0.5; f.tx = f.x; f.tz = f.z; f.ty = f.y + 0.3; } else if (f.y < g) f.y = g;
  }
  private drawFly(f: Fly, slot: number): void {
    const B = this.buf, o = slot * W; if (!f.state) { B[o + 3] = B[o + W + 3] = B[o + 2 * W + 3] = 0; return; } const K = KINDS[f.kind], grow = smooth(f.age / 0.7), s = (K.span / 2) * f.size * grow, bob = f.state === 1 && !f.glide ? 0.012 * sin(f.ph * TAU + 0.6) : 0;
    for (let i = 0; i < 3; i++) { const p = o + i * W, side = i === 2; B[p] = f.x; B[p + 1] = f.y + bob; B[p + 2] = f.z; B[p + 3] = side ? this.size[BODY] * (K.span / 0.095) * f.size * grow : s; B[p + 4] = i + 1 + 8 * (side ? BODY : K.tile); B[p + 5] = f.a; B[p + 6] = f.pitch; B[p + 7] = f.flap; B[p + 8] = side ? 1 : K.tint[0]; B[p + 9] = side ? 1 : K.tint[1]; B[p + 10] = side ? 1 : K.tint[2]; B[p + 11] = f.lit; }
  }
  private drawBee(f: Fly, slot: number): void { const B = this.buf, o = slot * W; if (!f.state) { B[o + 3] = 0; return; } B[o] = f.x; B[o + 1] = f.y; B[o + 2] = f.z; B[o + 3] = this.size[BEE] * f.size * smooth(f.age / 0.5); B[o + 4] = SIDE + 8 * BEE; B[o + 5] = f.a; B[o + 6] = f.pitch; B[o + 7] = 0; B[o + 8] = B[o + 9] = B[o + 10] = 1; B[o + 11] = f.lit; }
  dispose(): void { this.geo.dispose(); (this.mesh.material as THREE.Material).dispose(); }
}
const NEAR: number[] = [], wrap01 = (x: number): number => x - Math.floor(x);
