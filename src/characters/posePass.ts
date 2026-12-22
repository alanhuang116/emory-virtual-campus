import * as THREE from 'three';
import { BONE_COUNT, RowTexture, type AnimSet, type Clip, type Gender } from './data.ts';
import { Limbs } from './limbs.ts';
import { POSE_WIDTH, TINT_SLOTS } from './people.ts';
import { blend, Pose, sample, Skeleton, turn } from './pose.ts';

/**
 * What the simulation writes for each person every frame (floats, one row per person).  FA and FB are frame numbers in the animation
 * texture, MIX fades from A to B; OVER is a third frame laid over the bones of MASK; the rest are small procedural turns in radians.
 */
export const S = {
  X: 0, Y: 1, Z: 2, YAW: 3, FA: 4, FB: 5, MIX: 6, SCALE: 7, OVER: 8, OVERW: 9, MASK: 10, FEMALE: 11, LOOK_YAW: 12, LOOK_PITCH: 13, EYE_YAW: 14, EYE_PITCH: 15,
  BLINK: 16, JAW: 17, ROOT_A: 18, ROOT_B: 19, LEAN: 20, TWIST: 21, ROLL: 22, /** 1 + row of a pose that was solved on the CPU, 0: solved by the shader. */ DIRECT: 23,
} as const;
const HEAD = 6;
export const STATE_WIDTH = HEAD + TINT_SLOTS, STATE_FLOATS = STATE_WIDTH * 4, TINT_OFFSET = HEAD * 4;
/** Bones an overlay may move: 1 right arm (phone), 2 left arm (umbrella), 3 both arms and a little of the chest (gestures), 4 everything above the hips. */
export const enum Mask { None, RightArm, LeftArm, Arms, Upper }

/** Somebody whose hands have to be in an exact place: posed on the CPU, a few people at a time. */
export interface Exact { row: number; /** Changes the pose before it is solved. */ body(p: Pose): void; /** Moves the hands and feet of the solved one. */ arms(p: Pose, l: Limbs): void; /** Yaw, pitch and roll added to the head. */ readonly nod: ArrayLike<number>; /** 0 … 1: take back what the body does to the direction of the head. */ readonly keen: number }
const EXACT = 10, MATRICES = BONE_COUNT * 12;

const maskOf = (bone: number, id: number): number => {
  const left = bone >= 10 && bone < 20, right = bone >= 20 && bone < 30;
  if (id === 1) return right ? (bone === 20 ? 0.6 : 1) : 0; if (id === 2) return left ? (bone === 10 ? 0.6 : 1) : 0; if (id === 3) return left || right ? 1 : bone === 2 || bone === 3 ? 0.35 : bone === 4 || bone === 5 ? 0.6 : 0; return id === 4 && bone > 0 && bone < 30 ? 1 : 0;
};

const FRAG = (anim: AnimSet): string => /* glsl */ `
precision highp float; precision highp int; precision highp sampler2D; precision highp isampler2D;
uniform isampler2D uAnim; uniform sampler2D uState; uniform sampler2D uExact; uniform vec3 uJoint[ ${BONE_COUNT * 2} ];
const int PARENT[ ${BONE_COUNT} ] = int[ ${BONE_COUNT} ]( ${Array.from(anim.parent).join(', ')} );
const float MASK[ ${BONE_COUNT * 5} ] = float[ ${BONE_COUNT * 5} ]( ${Array.from({ length: BONE_COUNT * 5 }, (_, i) => maskOf(i % BONE_COUNT, Math.floor(i / BONE_COUNT)).toFixed(2)).join(', ')} );
out vec4 o; vec4 s1, s2, s3, s4, s5; bool two, over; int maskAt;
vec4 mul( vec4 a, vec4 b ) { return vec4( a.w * b.xyz + b.w * a.xyz + cross( a.xyz, b.xyz ), a.w * b.w - dot( a.xyz, b.xyz ) ); }
vec3 rot( vec4 q, vec3 v ) { vec3 t = 2.0 * cross( q.xyz, v ); return v + q.w * t + cross( q.xyz, t ); }
vec4 lerpQ( vec4 a, vec4 b, float k ) { return normalize( mix( a, dot( a, b ) < 0.0 ? - b : b, k ) ); }
vec4 raw( int f, int b ) { return vec4( texelFetch( uAnim, ivec2( ( f & 31 ) * ${BONE_COUNT + 1} + b, f >> 5 ), 0 ) ); }
vec4 at( float f, int b ) { int i = int( f ); return lerpQ( raw( i, b ), raw( i + 1, b ), f - float( i ) ); }
vec3 rootAt( float f ) { int i = int( f ); return mix( raw( i, ${BONE_COUNT} ).xyz, raw( i + 1, ${BONE_COUNT} ).xyz, f - float( i ) ) * ${anim.pScale}; }
vec4 euler( float p, float y, float r ) { vec3 c = cos( vec3( p, y, r ) * 0.5 ), s = sin( vec3( p, y, r ) * 0.5 ); return vec4( c.y * s.x * c.z + s.y * c.x * s.z, s.y * c.x * c.z - c.y * s.x * s.z, c.y * c.x * s.z - s.y * s.x * c.z, c.y * c.x * c.z + s.y * s.x * s.z ); }
vec4 local( int b ) {
	vec4 q = at( s1.x, b ); if ( two ) q = lerpQ( q, at( s1.y, b ), s1.z ); if ( over ) { float m = MASK[ maskAt + b ]; if ( m > 0.0 ) q = lerpQ( q, at( s2.x, b ), m * s2.y ); }
	if ( b > 0 && b < 10 ) {
		float yaw = 0.0, pitch = 0.0, roll = 0.0;
		if ( b < 4 ) { pitch = s5.x * 0.33; yaw = s5.y * 0.33; roll = s5.z * 0.33; if ( b == 3 ) { yaw += s3.x * 0.12; pitch += s3.y * 0.1; } } else if ( b == 4 ) { yaw = s3.x * 0.36; pitch = s3.y * 0.35; } else if ( b == 5 ) { yaw = s3.x * 0.44; pitch = s3.y * 0.5; }
		else if ( b == 6 ) pitch = s4.y * 0.22; else if ( b == 7 ) pitch = s4.x * ${anim.blink.toFixed(4)} + s3.w * 0.5 + 0.03; else { yaw = s3.z; pitch = s3.w; }
		q = mul( euler( pitch, yaw, roll ), q );
	}
	return q;
}
void main() {
	ivec2 c = ivec2( gl_FragCoord.xy ); if ( c.x >= ${BONE_COUNT * 3} ) { o = texelFetch( uState, ivec2( c.x - ${BONE_COUNT * 3} + ${HEAD}, c.y ), 0 ); return; }
	int part = c.x / ${BONE_COUNT}, b = c.x - part * ${BONE_COUNT}; vec4 s0 = texelFetch( uState, ivec2( 0, c.y ), 0 ); s1 = texelFetch( uState, ivec2( 1, c.y ), 0 ); s2 = texelFetch( uState, ivec2( 2, c.y ), 0 ); s3 = texelFetch( uState, ivec2( 3, c.y ), 0 ); s4 = texelFetch( uState, ivec2( 4, c.y ), 0 ); s5 = texelFetch( uState, ivec2( 5, c.y ), 0 ); if ( s5.w > 0.5 ) { o = texelFetch( uExact, ivec2( c.x, int( s5.w ) - 1 ), 0 ); return; }
	two = s1.z > 0.002; over = s2.y > 0.002; maskAt = int( s2.z ) * ${BONE_COUNT}; int g = s2.w > 0.5 ? ${BONE_COUNT} : 0;
	vec4 q = local( b ); vec3 t = uJoint[ g + b ]; t -= rot( q, t );
	for ( int u = PARENT[ b ], k = 0; u >= 0 && k < 14; u = PARENT[ u ], k ++ ) { vec4 p = local( u ); vec3 j = uJoint[ g + u ]; t = rot( p, t - j ) + j; q = mul( p, q ); }
	vec3 r = rootAt( s1.x ) + vec3( 0.0, 0.0, s4.z ); if ( two ) r = mix( r, rootAt( s1.y ) + vec3( 0.0, 0.0, s4.w ), s1.z ); t += r - uJoint[ g ];
	vec4 y = vec4( 0.0, sin( s0.w * 0.5 ), 0.0, cos( s0.w * 0.5 ) ); q = mul( y, q ); t = rot( y, t ) * s1.w + s0.xyz;
	vec3 a = q.xyz + q.xyz, xx = q.xyz * a.x, yy = q.yyz * vec3( a.y, a.z, a.z ), w = q.www * a;   // rows of the rotation matrix
	vec3 m = part == 0 ? vec3( 1.0 - yy.x - yy.z, xx.y - w.z, xx.z + w.y ) : part == 1 ? vec3( xx.y + w.z, 1.0 - xx.x - yy.z, yy.y - w.x ) : vec3( xx.z - w.y, yy.y + w.x, 1.0 - xx.x - yy.x );
	o = vec4( m * s1.w, part == 0 ? t.x : part == 1 ? t.y : t.z );
}`;

/** Turns the state of everybody into skinning matrices: one small off-screen draw, no skeleton work on the CPU. */
export class PosePass {
  readonly state: Float32Array; readonly texture: THREE.Texture; readonly gpu: boolean;
  private stateTex: RowTexture; private rt: THREE.WebGLRenderTarget | null = null; private scene = new THREE.Scene(); private cam = new THREE.Camera(); private mat: THREE.RawShaderMaterial | null = null; private keep = new THREE.Vector4();
  /** Who is posed on the CPU in this frame. */ readonly exact: Exact[] = []; private solved = new Float32Array(MATRICES * EXACT); private exactTex: RowTexture; private were: number[] = [];
  private one: { a: Pose; b: Pose; m: Skeleton; f: Skeleton; lm: Limbs; lf: Limbs; masks: Float32Array[]; row: Float32Array } | null = null; private onesKey = -1; private frames: Record<string, THREE.Matrix4> = {}; private mat4 = new THREE.Matrix4();
  private tex: RowTexture | null = null; private poses: Float32Array | null = null;

  constructor(private renderer: THREE.WebGLRenderer, private anim: AnimSet, readonly rows: number) {
    this.state = new Float32Array(STATE_FLOATS * rows); this.stateTex = new RowTexture(renderer, STATE_WIDTH, rows, 'float'); this.exactTex = new RowTexture(renderer, BONE_COUNT * 3, EXACT, 'float');
    this.gpu = renderer.extensions.has('EXT_color_buffer_float') && !new URLSearchParams(globalThis.location?.search ?? '').has('cpuposes');
    if (this.gpu) {
      this.rt = new THREE.WebGLRenderTarget(POSE_WIDTH, rows, { type: THREE.FloatType, format: THREE.RGBAFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false, stencilBuffer: false, generateMipmaps: false }); this.texture = this.rt.texture;
      const J: THREE.Vector3[] = []; for (const g of ['m', 'f'] as Gender[]) for (let b = 0; b < BONE_COUNT; b++) J.push(new THREE.Vector3().fromArray(anim.joints[g], b * 3));
      this.mat = new THREE.RawShaderMaterial({ name: 'people-poses', glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, uniforms: { uAnim: { value: anim.texture }, uState: { value: this.stateTex.texture }, uExact: { value: this.exactTex.texture }, uJoint: { value: J } }, vertexShader: 'in vec3 position; void main() { gl_Position = vec4( position.xy, 0.0, 1.0 ); }', fragmentShader: FRAG(anim) });
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); const q = new THREE.Mesh(g, this.mat); q.frustumCulled = false; this.scene.add(q);
    } else {
      this.tex = new RowTexture(renderer, POSE_WIDTH, rows, 'float'); this.texture = this.tex.texture; this.poses = new Float32Array(POSE_WIDTH * rows * 4);
    }
  }

  /** Start making the program, without waiting for it. */
  compile(): void { if (!this.rt) return; const r = this.renderer, was = r.getRenderTarget(), face = r.getActiveCubeFace(), mip = r.getActiveMipmapLevel(); r.setRenderTarget(this.rt); r.compile(this.scene, this.cam); r.setRenderTarget(was, face, mip); }
  /** Solve rows 0 … count − 1. */
  run(count: number): void {
    if (count <= 0) return; this.exactly(); if (!this.gpu) { const d = this.poses!; for (let r = 0; r < count; r++) this.solve(r, d, r * POSE_WIDTH * 4); this.tex!.write(0, count, d); return; }
    this.stateTex.write(0, count, this.state); const r = this.renderer, was = r.getRenderTarget(), face = r.getActiveCubeFace(), mip = r.getActiveMipmapLevel(), auto = r.autoClear, sh = r.shadowMap.autoUpdate; r.autoClear = false; r.shadowMap.autoUpdate = false;
    this.rt!.viewport.set(0, 0, POSE_WIDTH, count); r.setRenderTarget(this.rt); r.render(this.scene, this.cam); r.setRenderTarget(was, face, mip); r.autoClear = auto; r.shadowMap.autoUpdate = sh;
  }

  private exactly(): void {
    const s = this.state, L = this.exact, was = this.were; for (const r of was) s[r * STATE_FLOATS + S.DIRECT] = 0; was.length = 0; let n = 0; if (L.length === 0) return;
    for (const e of L) { if (n >= EXACT) break; const r = this.solver.row; this.solve(e.row, r, 0, e); for (let i = 0, o = n * MATRICES; i < MATRICES; i++) this.solved[o + i] = r[i]; s[e.row * STATE_FLOATS + S.DIRECT] = ++n; was.push(e.row); } this.onesKey = -1; if (this.gpu) this.exactTex.write(0, n, this.solved);
  }
  private get solver() { const A = this.anim; return (this.one ??= this.make(A)); }
  private make(A: AnimSet) { const m = new Skeleton(A, 'm'), f = new Skeleton(A, 'f'); return { a: new Pose(), b: new Pose(), m, f, lm: new Limbs(A, 'm', m), lf: new Limbs(A, 'f', f), masks: [0, 1, 2, 3, 4].map((id) => Float32Array.from({ length: BONE_COUNT }, (_, b) => maskOf(b, id))), row: new Float32Array(POSE_WIDTH * 4) }; }
  /** The same solution on the CPU, for machines that cannot render to float textures, and where the game asks for a hand or a head. */
  private solve(row: number, out: Float32Array, w: number, exact: Exact | null = null): void {
    const A = this.anim, c = this.solver, s = this.state, o = row * STATE_FLOATS, sk = s[o + S.FEMALE] > 0.5 ? c.f : c.m, kept = exact ? 0 : s[o + S.DIRECT]; if (kept > 0) { const q = (kept - 1) * MATRICES; for (let i = 0; i < MATRICES; i++) out[w + i] = this.solved[q + i]; out.set(s.subarray(o + TINT_OFFSET, o + STATE_FLOATS), w + MATRICES); return; }
    const get = (f: number, p: Pose): Pose => { const k = A.clips.find((q) => f >= q.start && f < q.start + q.frames)!; return sample(A, k, Math.min(0.99999, (f - k.start) / (k.frames - 1)), p); };
    const p = get(s[o + S.FA], c.a); p.root[2] += s[o + S.ROOT_A]; if (s[o + S.MIX] > 0.002) { const q = get(s[o + S.FB], c.b); q.root[2] += s[o + S.ROOT_B]; blend(p, q, s[o + S.MIX]); } if (s[o + S.OVERW] > 0.002) blend(p, get(s[o + S.OVER], c.b), s[o + S.OVERW], c.masks[s[o + S.MASK]]);
    let ly = s[o + S.LOOK_YAW], lp = s[o + S.LOOK_PITCH]; if (exact) { exact.body(p); const h = exact.nod; if (exact.keen > 0) { sk.solve(p); const D = sk.D, x = D[20], y = D[21], z = D[22], v = D[23], fx = 2 * (x * z + y * v), fy = 2 * (y * z - x * v), fz = 1 - 2 * (x * x + y * y); ly -= Math.max(-1.6, Math.min(1.6, Math.atan2(fx, fz))) * exact.keen; lp -= Math.max(-0.9, Math.min(0.9, Math.atan2(-fy, Math.hypot(fx, fz)))) * exact.keen; } ly += h[0]; lp += h[1]; turn(p, 5, 0, 0, h[2]); }
    const L = s[o + S.LEAN] / 3, T = s[o + S.TWIST] / 3, R = s[o + S.ROLL] / 3; turn(p, 1, L, T, R); turn(p, 2, L, T, R); turn(p, 3, L + lp * 0.1, T + ly * 0.12, R); turn(p, 4, lp * 0.35, ly * 0.36); turn(p, 5, lp * 0.5, ly * 0.44);
    turn(p, 6, s[o + S.JAW] * 0.22, 0); turn(p, 7, s[o + S.BLINK] * A.blink + s[o + S.EYE_PITCH] * 0.5 + 0.03, 0); turn(p, 8, s[o + S.EYE_PITCH], s[o + S.EYE_YAW]); turn(p, 9, s[o + S.EYE_PITCH], s[o + S.EYE_YAW]); sk.solve(p); if (exact) exact.arms(p, sk === c.f ? c.lf : c.lm); sk.write(out, w);
    const k = s[o + S.SCALE], cy = Math.cos(s[o + S.YAW]) * k, sy = Math.sin(s[o + S.YAW]) * k, N = BONE_COUNT * 4;
    for (let i = w; i < w + N; i++) { const x = out[i], y = out[i + N], z = out[i + 2 * N]; out[i] = cy * x + sy * z; out[i + N] = y * k; out[i + 2 * N] = cy * z - sy * x; }
    for (let i = w + 3; i < w + N; i += 4) { out[i] += s[o]; out[i + N] += s[o + 1]; out[i + 2 * N] += s[o + 2]; } out.set(s.subarray(o + TINT_OFFSET, o + STATE_FLOATS), w + N * 3);
  }
  /** The matrix that carries one bone's rest-pose points into the world, solved on the CPU (once per person and frame). */
  private bone(row: number, bone: number, frame: number, refresh: () => void): THREE.Matrix4 {
    const key = frame * 256 + row, o = this.solver; if (this.onesKey !== key) { this.onesKey = key; refresh(); this.solve(row, o.row, 0); }
    const r = o.row, a = bone * 4, b = a + BONE_COUNT * 4, c = b + BONE_COUNT * 4; return this.mat4.set(r[a], r[a + 1], r[a + 2], r[a + 3], r[b], r[b + 1], r[b + 2], r[b + 3], r[c], r[c + 1], r[c + 2], r[c + 3], 0, 0, 0, 1);
  }
  hand(row: number, g: Gender, side: 'left' | 'right', frame: number, refresh: () => void, out: THREE.Matrix4): THREE.Matrix4 { return out.multiplyMatrices(this.bone(row, this.anim.bone(side === 'left' ? 'L Hand' : 'R Hand'), frame, refresh), (this.frames[g + side] ??= palm(this.anim, g, side))); }
  eyes(row: number, g: Gender, frame: number, refresh: () => void, out: THREE.Vector3): THREE.Vector3 { const J = this.anim.joints[g], l = this.anim.bone('LEye') * 3, r = this.anim.bone('REye') * 3; return out.set((J[l] + J[r]) / 2, (J[l + 1] + J[r + 1]) / 2, (J[l + 2] + J[r + 2]) / 2).applyMatrix4(this.bone(row, this.anim.bone('Head'), frame, refresh)); }
  dispose(): void { this.rt?.dispose(); this.mat?.dispose(); this.stateTex.dispose(); this.exactTex.dispose(); this.tex?.dispose(); }
}

/** Where a thing is held, in rest-pose coordinates: origin in the palm, +Y along the fingers, +Z out of the palm. */
export function palm(a: AnimSet, g: Gender, side: 'left' | 'right'): THREE.Matrix4 {
  const J = a.joints[g], at = (n: string): THREE.Vector3 => new THREE.Vector3().fromArray(J, a.bone(`${side === 'left' ? 'L' : 'R'} ${n}`) * 3), hand = at('Hand'), mid = at('Mid1'), index = at('Index1'), y = mid.clone().sub(hand).normalize(), across = index.clone().sub(mid), z = y.clone().cross(across).multiplyScalar(side === 'left' ? 1 : -1).normalize(), x = y.clone().cross(z);
  return new THREE.Matrix4().makeBasis(x, y, z).setPosition(hand.lerp(mid, 0.85).addScaledVector(z, 0.028));
}
