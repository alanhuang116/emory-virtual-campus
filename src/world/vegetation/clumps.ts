import * as THREE from 'three';
import type { GameContext, QualitySettings } from '../../core/types.ts';
import { EM_PARS } from '../../render/globals.ts';
import { Pool } from './pool.ts';
import { litUniforms, TRAIL } from './shaders.ts';
import { SWAY_GLSL, sway } from './sway.ts';
import { GROUND_SUN, HASH } from './turf.ts';

/**
 * Lily turf in the beds along the walls, the broad one in clumps (Liriope muscari) and the finer creeping one (Liriope spicata).  The places are planted (tools/vegetation/shrubs.py), the leaves are not stored:
 * number and seed give direction, length, bend and colour.  Near the eye a clump has dozens of arching strap leaves; with the distance they become fewer
 * and broader (the same ones, so nothing pops), then the clumps themselves are thinned the same way.
 * The soft dark ground below them and below the shrubs is drawn here as well.
 */
const BATCH = 8, CELL = 8, MIN = 8;
interface Reach { /** leaves of a clump next to the player, distance up to which they are all drawn, distance from which clumps are left out, last clumps */ leaves: number; near: number; thin: number; end: number; shade: number }
const REACH: Record<QualitySettings['tier'], Reach> = { low: { leaves: 24, near: 2.5, thin: 14, end: 60, shade: 0 }, medium: { leaves: 72, near: 2.6, thin: 30, end: 150, shade: 24 }, high: { leaves: 88, near: 3.4, thin: 45, end: 220, shade: 32 }, ultra: { leaves: 104, near: 4.2, thin: 70, end: 300, shade: 45 } };

const LEAF_VERT = (rows: number): string => /* glsl */ `
#define EM_CORE
#define ROWS ${rows}
#define VERTS ${rows * 2 - 1}
#include <common>
uniform vec4 uEye, uSpan; uniform vec3 uFoot; uniform float uMotion, uStep; in uvec4 aInst; out vec4 vCol; ${rows === 5 ? 'out vec3 vBud;' : ''}
${EM_PARS} ${SWAY_GLSL} ${TRAIL}
${GROUND_SUN} ${HASH}
void main() {
	vec3 base = uintBitsToFloat( aInst.xyz ); uint f = aInst.w, place = aInst.x ^ ( aInst.z >> 3 ); float rank = float( f & 255u ) / 255.0, size = float( ( f >> 8 ) & 63u ) / 40.0; bool slim = ( ( f >> 14 ) & 1u ) != 0u; int i = int( ( f >> 15 ) & 31u ) * ${BATCH} + gl_VertexID / VERTS, corner = gl_VertexID % VERTS;
	uvec3 h1 = pcg( uvec3( place, i, 977 ) ), h2 = pcg( h1 + 77u ), hc = pcg( uvec3( place, 4242, 7 ) ); vec3 r = LOW( h1 ), q = HIGH( h1 ), k = LOW( h2 ), u = HIGH( h2 ), c = LOW( hc ), g = HIGH( hc ); vCol = vec4( 0.0 );
	float d = distance( base + vec3( 0.0, 0.15, 0.0 ), uEye.xyz ), n = clamp( uSpan.x * pow( uSpan.y / d, 1.1 ), ${MIN}.0, uSpan.x ), keep = min( 1.0, pow( uSpan.z / d, 1.3 ) );
	float s = clamp( ( n - float( i ) ) / ( 0.25 * n ), 0.0, 1.0 ) * clamp( ( keep * 1.25 - rank ) / 0.25, 0.0, 1.0 ) * ( 1.0 - smoothstep( uSpan.w * 0.8, uSpan.w, d ) ); if ( n <= ${MIN}.01 ) s = clamp( ( keep * 1.25 - rank ) / 0.25, 0.0, 1.0 ) * ( 1.0 - smoothstep( uSpan.w * 0.8, uSpan.w, d ) );
	if ( s <= 0.02 ) { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); return; }
	// ---- which leaf: evenly round the clump, the inner ones upright, the outer ones arching to the ground; in summer some clumps carry spikes of lavender flowers
	float bloom = smoothstep( 0.4, 0.9, uEmSeason.y ), snow = uEmWeather.z, phi = 6.2831853 * ( float( i ) * 0.61803399 + c.x + ( r.x - 0.5 ) * 0.30 ), out1 = fract( float( i ) * 0.7548777 + c.y ); bool spike = i < 11 && i % 4 == 2 && c.z + 0.10 * float( i / 4 ) < ( slim ? 0.20 : 0.42 ) * bloom;
	vec2 way = vec2( cos( phi ), sin( phi ) ); float L0 = size * ( slim ? 0.23 + 0.12 * r.y : 0.31 + 0.17 * r.y ), th = mix( 0.06, 0.86, out1 ) + ( q.y - 0.5 ) * 0.30, bend = mix( 0.45, 1.85, out1 ) * ( 0.70 + 0.65 * q.x ) + 0.5 * snow; if ( spike ) { L0 = size * ( slim ? 0.27 : 0.36 ) * ( 0.85 + 0.35 * r.y ); th = 0.04 + 0.24 * q.y; bend = 0.20; }
	#if ROWS == 5
		float v = corner == 8 ? 1.0 : ( corner >> 1 ) == 0 ? 0.0 : ( corner >> 1 ) == 1 ? 0.32 : ( corner >> 1 ) == 2 ? 0.60 : 0.84, e = corner == 8 ? 0.0 : float( corner & 1 ) * 2.0 - 1.0, wide = ( corner >> 1 ) == 0 ? 0.62 : ( corner >> 1 ) == 1 ? 0.96 : ( corner >> 1 ) == 2 ? 1.0 : 0.70;
	#elif ROWS == 3
		float v = corner == 4 ? 1.0 : float( corner >> 1 ) * 0.56, e = corner == 4 ? 0.0 : float( corner & 1 ) * 2.0 - 1.0, wide = corner < 2 ? 0.75 : 1.10;
	#else
		float v = corner == 2 ? 1.0 : 0.05, e = corner == 2 ? 0.0 : float( corner ) * 2.0 - 1.0, wide = 1.55;
	#endif
	if ( spike ) wide = v < 0.5 ? 0.30 : v < 0.75 ? 1.0 : 0.85;
	vec2 off = base.xz - uFoot.xz; float close = length( off ), press = ( 1.0 - smoothstep( 0.12, 0.42, close ) ) * step( abs( base.y - uFoot.y ), 0.4 ); th += press * 0.9; way = normalize( way + off / max( close, 0.02 ) * press * 1.5 );
	// ---- an arc: the angle from the vertical grows evenly along the leaf
	bend = max( bend, 0.05 ); float a1 = th + bend * v, rad = L0 / bend * ( cos( th ) - cos( a1 ) ), up1 = L0 / bend * ( sin( a1 ) - sin( th ) ), high = size * ( slim ? 0.20 : 0.28 ), root = ( slim ? 0.13 : 0.060 ) * sqrt( r.z );
	vec3 T = vec3( way.x * sin( a1 ), cos( a1 ), way.y * sin( a1 ) ), P = base + vec3( way.x * ( root + rad * s ), max( up1 * s, - 0.02 ) + 0.006 * k.z - 0.015 * ( 1.0 - v ), way.y * ( root + rad * s ) ), V = ( uEye.xyz - P ); float y = P.y - base.y; V = normalize( V );
	float roll = ( u.x - 0.5 ) * 0.9; vec3 flat1 = vec3( - way.y, 0.0, way.x ), S = normalize( flat1 * cos( roll ) + cross( T, flat1 ) * sin( roll ) ), side = normalize( cross( T, V ) + 1e-4 ); if ( dot( S, side ) < 0.0 ) side = - side; S = normalize( mix( S, side, 0.15 + 0.60 * smoothstep( 2.0, 9.0, d ) ) );
	float thin = uEye.w * d, hw = ( slim ? 0.0027 : 0.0045 ) * ( 0.75 + 0.5 * k.x ) * pow( uSpan.x / n, 0.72 ) / sqrt( keep ); hw = max( hw, thin * ( ROWS > 2 ? 0.48 : 0.62 ) ) * mix( 0.5, 1.0, s ); if ( spike ) hw = max( slim ? 0.0042 : 0.0056, thin * 0.6 );
	P += S * ( e * hw * wide ); float amp = 0.016 * v * v * size; P += emSway( base, uEmTime ) * amp; gl_Position = projectionMatrix * ( viewMatrix * vec4( P, 1.0 ) );

	// ---- colour: dark blue-green, new leaves lighter, pale at the foot, dry tips late in the year, a few dead leaves at the bottom
	vec3 deep1 = slim ? vec3( 0.037, 0.072, 0.022 ) : vec3( 0.033, 0.070, 0.023 ), alb = deep1 * mix( vec3( 0.86, 0.96, 1.16 ), vec3( 1.26, 1.10, 0.78 ), q.z * 0.6 + g.x * 0.4 ) * ( 0.66 + 0.72 * k.y ) * ( 0.82 + 0.36 * g.y ); if ( k.y > 0.9 ) alb *= vec3( 1.35, 1.25, 1.0 );
	alb = mix( vec3( 0.090, 0.110, 0.045 ), alb, smoothstep( 0.0, 0.22, v ) ); float worn = 0.10 + 0.45 * uEmSeason.w + 0.12 * uEmSeason.z + 0.15 * uEmSeason.x; alb = mix( alb, vec3( 0.210, 0.150, 0.070 ), step( u.y, worn ) * smoothstep( 0.70, 1.0, v ) * 0.85 ); if ( out1 > 0.9 && u.z < 0.55 ) alb = vec3( 0.185, 0.128, 0.066 ) * ( 0.6 + 0.6 * k.y );
	if ( spike ) alb = mix( vec3( 0.072, 0.070, 0.052 ), mix( vec3( 0.29, 0.22, 0.42 ), vec3( 0.20, 0.13, 0.33 ), v * v ) * ( 0.8 + 0.4 * g.z ), smoothstep( 0.48, 0.64, v ) );
	#if ROWS == 5
		vBud = vec3( e, spike ? v : 0.0, d );
	#endif
	// ---- light
	vec3 L = uEmSunDir, N = normalize( cross( S, T ) ); if ( N.y < 0.0 && ! spike ) N = - N; N = normalize( N + S * ( e * 0.42 ) ); bool under = dot( N, V ) < 0.0; if ( under ) N = - N; float inside = clamp( 1.0 - y / high, 0.0, 1.0 ), wet = uEmWeather.x, white = min( snow * ( 0.25 + 0.75 * v ) * 0.95, 0.9 );
	vec4 vis = emVisCoeffs( base + vec3( 0.0, 0.35, 0.0 ) ); float sun = turfSun( P + L * 0.04 ) * emCloudShadow( base ) * mix( 1.0, exp( - inside * 1.5 / ( 0.35 + L.y ) ), 0.92 ), open = mix( 1.0, 0.16, pow( inside, 0.8 ) ), nl = dot( N, L ); alb = mix( alb * ( 1.0 - 0.14 * wet ), vec3( 0.80, 0.83, 0.88 ), white );
	vec3 E = uEmSunColor * sun, sky = emAmbientIrradiance( base + vec3( 0.0, 0.2, 0.0 ), normalize( N + vec3( 0.0, 0.7, 0.0 ) ), vis ) * open + emLampIrradiance( P ) * ( 0.3 + 0.7 * open ), H = normalize( L + V );
	vec3 col = alb * RECIPROCAL_PI * ( E * ( max( nl, 0.0 ) * 0.92 + 0.05 + max( - nl, 0.0 ) * vec3( 0.75, 0.78, 0.30 ) * ( 1.0 - white ) ) + sky ); float gloss = mix( 34.0, 70.0, wet ), fr = pow( 1.0 - max( dot( V, H ), 0.0 ), 5.0 ), fv = pow( 1.0 - max( dot( N, V ), 0.0 ), 5.0 );
	col += ( E * step( 0.0, nl ) * pow( max( dot( N, H ), 0.0 ), gloss ) * ( 0.045 + 0.9 * fr ) * mix( 2.6, 5.0, wet ) * RECIPROCAL_PI + sky * RECIPROCAL_PI * ( 0.030 + 0.16 * fv ) * ( 1.0 + wet ) * max( N.y, 0.15 ) ) * ( spike ? 0.2 : 1.0 ) * ( 1.0 - white );
	vCol = vec4( emAtmosphere( col, P ), trail( amp, base ) );
}`;
/** The flowers sit round the stalk in little whorls: near by the ribbon of the spike is cut into buds with dark gaps. */
const LEAF_FRAG = (rows: number): string => (rows === 5 ? `in vec4 vCol; in vec3 vBud; void main() { vec4 c = vCol; if ( vBud.y > 0.58 ) { float k = vBud.y * 34.0 + step( 0.0, vBud.x ) * 0.5, f = abs( fract( k ) - 0.5 ) * 2.0, w = 0.35 + 0.65 * ( 1.0 - f * f ); if ( abs( vBud.x ) > w ) discard; c.rgb *= mix( 0.55, 1.35, 1.0 - f ) * ( 1.0 - 0.35 * abs( vBud.x ) ); } gl_FragColor = c; }` : 'in vec4 vCol; void main() { gl_FragColor = vCol; }');

/** Where plants stand close together little light reaches the ground: a soft dark disc that follows it. */
const SHADE_VERT = /* glsl */ `
#define EM_CORE
#include <common>
uniform highp sampler2D tMapA; uniform vec4 uWin, uEye, uSpan; uniform float uShade; in uvec4 aInst; out vec3 vAt;
void main() {
	vec3 base = uintBitsToFloat( aInst.xyz ); vec2 e = vec2( gl_VertexID & 1, ( gl_VertexID >> 1 ) & 1 ) * 2.0 - 1.0; float R = float( aInst.w & 255u ) / 100.0; vec2 at = base.xz + e * R, m = ( at - uWin.xy ) * uWin.z; vec4 a = textureLod( tMapA, m, 0.0 ); float d = distance( base, uEye.xyz );
	vAt = vec3( e, ( 1.0 - smoothstep( uShade * 0.6, uShade, d ) ) * float( ( aInst.w >> 8 ) & 255u ) / 255.0 ); if ( a.w < 0.002 || vAt.z <= 0.01 || abs( m.x - 0.5 ) > 0.49 || abs( m.y - 0.5 ) > 0.49 ) { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); return; }
	gl_Position = projectionMatrix * ( viewMatrix * vec4( at.x, clamp( uWin.w + a.x, base.y - 0.6, base.y + 0.6 ) + 0.006, at.y, 1.0 ) ); gl_Position.z -= 0.00003 * gl_Position.w;
}`;
const SHADE_FRAG = 'in vec3 vAt; void main() { float r = length( vAt.xy ); gl_FragColor = vec4( vec3( 1.0 - vAt.z * ( 1.0 - smoothstep( 0.35, 1.0, r ) ) ), 1.0 ); }';

const leafGeometry = (rows: number, capacity: number): Pool => {
  const one: number[] = [], v = rows * 2 - 1; for (let r = 0; r < rows - 1; r++) { const o = r * 2; one.push(o, o + 1, o + 2); if (r < rows - 2) one.push(o + 2, o + 1, o + 3); } const ix = new Uint16Array(BATCH * one.length); for (let i = 0; i < BATCH; i++) ix.set(one.map((q) => q + i * v), i * one.length); return new Pool(ix, capacity, 4);
};
/** Places of clumps and of the shrubs that darken the ground, already in world metres. */
export interface Cover { n: number; x: Float32Array; z: Float32Array; kind: Uint8Array; size: Uint8Array; shrubs: { x: number; z: number; r: number }[] }
interface Cell { x: number; y: number; z: number; r: number; a: number; n: number; b: number; m: number; ready: boolean }

export class Clumps {
  private data: Uint32Array; private pos: Float32Array; private rank: Float32Array; private shade: Uint32Array; private cells: Cell[] = []; private pools: Pool[]; private dark: Pool; private meshes: THREE.Mesh[] = []; private frustum = new THREE.Frustum(); private pv = new THREE.Matrix4(); private last = new THREE.Matrix4(); private ball = new THREE.Sphere(); private e = new THREE.Vector3();
  private uEye = { value: new THREE.Vector4() }; private uSpan = { value: new THREE.Vector4() }; private uFoot = { value: new THREE.Vector3() }; private uShade = { value: 0 }; private uMotion = { value: 1 }; private reach!: Reach; enabled = true; readonly stats = { clumps: 0, tris: 0 };
  constructor(private ctx: GameContext, c: Cover, map: { uWin: THREE.IUniform; maps: { value: THREE.Texture | null }[] }) {
    // sort into cells; inside a cell by a random rank, so that far cells can draw only the first ones
    const key = (x: number, z: number): number => (Math.floor(z / CELL) + 512) * 1024 + Math.floor(x / CELL) + 512, cells = new Map<number, { a: number[]; b: number[] }>(), at = (k: number): { a: number[]; b: number[] } => { let q = cells.get(k); if (!q) cells.set(k, (q = { a: [], b: [] })); return q; }, rank = Uint8Array.from({ length: c.n }, (_, i) => { let h = Math.imul(i + 1, 2654435761); h ^= h >>> 15; h = Math.imul(h, 2246822519); return (h ^ (h >>> 13)) >>> 24; });
    for (let i = 0; i < c.n; i++) at(key(c.x[i], c.z[i])).a.push(i); c.shrubs.forEach((s, i) => at(key(s.x, s.z)).b.push(i));
    this.data = new Uint32Array(c.n * 4); this.pos = new Float32Array(this.data.buffer); this.rank = new Float32Array(c.n); this.shade = new Uint32Array(c.shrubs.length * 4); const sp = new Float32Array(this.shade.buffer); let o = 0, s = 0;
    for (const [k, q] of cells) { q.a.sort((i, j) => rank[i] - rank[j]); const a = o, b = s; for (const i of q.a) { this.pos[o * 4] = c.x[i]; this.pos[o * 4 + 2] = c.z[i]; this.rank[o] = rank[i] / 255; this.data[o * 4 + 3] = (rank[i] | (c.size[i] << 8) | (c.kind[i] << 14)) >>> 0; o++; } for (const i of q.b) { const p = c.shrubs[i]; sp[s * 4] = p.x; sp[s * 4 + 2] = p.z; this.shade[s * 4 + 3] = Math.min(255, Math.round(p.r * 115)) | (150 << 8); s++; } this.cells.push({ x: ((k % 1024) - 511.5) * CELL, y: 0, z: (Math.floor(k / 1024) - 511.5) * CELL, r: CELL * 0.75, a, n: q.a.length, b, m: q.b.length, ready: false }); }
    const u = litUniforms({ uEye: this.uEye, uSpan: this.uSpan, uFoot: this.uFoot, uMotion: this.uMotion, uStep: { value: 1 / 60 } }), add = (name: string, p: Pool, m: THREE.ShaderMaterial, order: number): void => { const o = new THREE.Mesh(p.geometry, m); o.name = m.name = name; o.frustumCulled = false; o.receiveShadow = true; o.renderOrder = order; o.matrixAutoUpdate = false; o.visible = false; o.raycast = () => {}; this.meshes.push(o); ctx.scene.add(o); };
    this.pools = [leafGeometry(5, 4000), leafGeometry(3, 9000), leafGeometry(2, 14000)]; this.pools.forEach((p, i) => add(`cover-${i}`, p, new THREE.ShaderMaterial({ vertexShader: LEAF_VERT([5, 3, 2][i]), fragmentShader: LEAF_FRAG([5, 3, 2][i]), uniforms: u, lights: true, side: THREE.DoubleSide }), -4.05 + i * 0.01));
    this.dark = new Pool(new Uint16Array([0, 1, 2, 2, 1, 3]), 3000, 4); add('cover-shade', this.dark, new THREE.ShaderMaterial({ vertexShader: SHADE_VERT, fragmentShader: SHADE_FRAG, uniforms: { tMapA: map.maps[0], uWin: map.uWin, uEye: this.uEye, uSpan: this.uSpan, uShade: this.uShade }, side: THREE.DoubleSide, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.DstColorFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }), -51);
    this.setQuality(ctx.quality);
  }
  setQuality(q: QualitySettings): void { const r = (this.reach = REACH[q.tier]); this.uSpan.value.set(r.leaves, r.near, r.thin, r.end); this.uShade.value = q.grass.density > 0 ? r.shade : 0; this.last.elements[0] = NaN; }
  /** Heights of a cell, looked up when it is first seen. */
  private settle(c: Cell): void { const w = this.ctx.world, sp = new Float32Array(this.shade.buffer); let lo = 1e9, hi = -1e9; const set = (p: Float32Array, i: number, up: number): void => { const y = w.groundHeight(p[i * 4], p[i * 4 + 2]) + up; p[i * 4 + 1] = y; lo = Math.min(lo, y); hi = Math.max(hi, y); }; for (let i = c.a; i < c.a + c.n; i++) set(this.pos, i, 0.03); for (let i = c.b; i < c.b + c.m; i++) set(sp, i, 0); c.y = (lo + hi) / 2 + 0.15; c.r = Math.hypot(CELL * 0.71, (hi - lo) / 2) + 0.5; c.ready = true; }

  update(camera: THREE.PerspectiveCamera, foot: THREE.Vector3): void {
    const R = this.reach, e = this.e.setFromMatrixPosition(camera.matrixWorld), show = (): void => this.meshes.forEach((m, i) => { m.visible = this.enabled && (i < 3 ? this.pools[i] : this.dark).geometry.instanceCount > 0; }); if (!this.enabled) { show(); return; }
    this.uEye.value.set(e.x, e.y, e.z, (2 * Math.tan((camera.fov * Math.PI) / 360)) / Math.max(1, this.ctx.renderer.domElement.height)); this.uFoot.value.copy(foot); this.uMotion.value = sway.motionVectors ? 1 : 0; this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); if (this.pv.equals(this.last)) return; this.last.copy(this.pv); this.frustum.setFromProjectionMatrix(this.pv);
    const [near, mid, far] = this.pools, dark = this.dark, src = this.data, pos = this.pos, B = this.ball, S = this.uShade.value, n = [0, 0, 0, 0], put = (p: Pool, i: number, o: number, batch: number): void => { const d = p.data, a = o * 4, b = i * 4; d[a] = src[b]; d[a + 1] = src[b + 1]; d[a + 2] = src[b + 2]; d[a + 3] = src[b + 3] | (batch << 15); }; let count = 0;
    for (const c of this.cells) {
      const flat = Math.hypot(c.x - e.x, c.z - e.z) - 5.7; if (flat > R.end) continue; if (!c.ready) this.settle(c); B.center.set(c.x, c.y, c.z); B.radius = c.r; const d0 = Math.max(0, Math.hypot(c.x - e.x, c.y - e.y, c.z - e.z) - c.r); if (d0 > R.end || !this.frustum.intersectsSphere(B)) continue;
      const lim = 1.25 * Math.min(1, (R.thin / Math.max(d0, 0.1)) ** 1.3);
      if (d0 > 20) { for (let i = c.a, z = c.a + c.n; i < z && this.rank[i] < lim && n[2] < far.capacity; i++) { put(far, i, n[2]++, 0); count++; } }
      else for (let i = c.a, z = c.a + c.n; i < z && this.rank[i] < lim; i++) {
        const d = Math.hypot(pos[i * 4] - e.x, pos[i * 4 + 1] + 0.15 - e.y, pos[i * 4 + 2] - e.z), k = d < R.near * 1.15 ? 0 : d < 20 ? 1 : 2, p = this.pools[k], leaves = Math.min(R.leaves, Math.max(MIN, R.leaves * (R.near / Math.max(d, 0.01)) ** 1.1)), b = k > 1 ? 1 : Math.ceil(leaves / BATCH - 0.01); count++; for (let j = 0; j < b && n[k] < p.capacity; j++) put(p, i, n[k]++, j);
        if (d < S && n[3] < dark.capacity) { const o = n[3]++ * 4, w = src[i * 4 + 3], size = ((w >> 8) & 63) / 40; dark.data[o] = src[i * 4]; dark.data[o + 1] = src[i * 4 + 1]; dark.data[o + 2] = src[i * 4 + 2]; dark.data[o + 3] = Math.round(((w >> 14) & 1 ? 34 : 40) * size) | (150 << 8); }
      }
      if (d0 < S) for (let i = c.b, z = c.b + c.m; i < z && n[3] < dark.capacity; i++) dark.data.set(this.shade.subarray(i * 4, i * 4 + 4), n[3]++ * 4);
    }
    near.flush(n[0]); mid.flush(n[1]); far.flush(n[2]); dark.flush(n[3]); show(); this.stats.clumps = count; this.stats.tris = n[0] * BATCH * 7 + n[1] * BATCH * 3 + n[2] * BATCH + n[3] * 2;
  }
  dispose(): void { for (const m of this.meshes) { this.ctx.scene.remove(m); m.geometry.dispose(); (m.material as THREE.Material).dispose(); } }
}
