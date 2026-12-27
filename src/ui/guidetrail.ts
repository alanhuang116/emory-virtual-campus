import * as THREE from 'three';
import type { GameContext } from '../core/types.ts';
import { EM_PARS, G } from '../render/globals.ts';
import type { Guide } from './guide.ts';
import { rem } from './sizes.ts';

const N = 72, GAP = 1.15, FIRST = 1.6;
/** How bright a sign on the ground is that gives its own light: just enough to be found at night, about as bright as sunlit stone by day. */
export function glow({ env }: GameContext): number { return Math.max(0.16 + 0.3 * env.night, Math.min(1.5, (G.uEmSunColor.value.g * Math.max(0, env.lightDir.y) + G.uEmSH.value[0].y * 3) * 0.3)) / Math.max(0.35, env.exposure || 1); }

/**
 * Where the page itself hangs no sign over the goal (goal.ts: on phones, and in a window as low as one) a small yellow flag stands there in the world, of the same size from everywhere, and faint while a building
 * is in the way. One draw call, one ray in sixteen frames.
 */
class GoalFlag {
  readonly mesh: THREE.Mesh; private mat: THREE.ShaderMaterial; private show = 0; private see = 1; private seen = 1; private n = 0; private ray = new THREE.Vector3();
  constructor(private ctx: GameContext) {
    this.mat = new THREE.ShaderMaterial({
      uniforms: { uPx: { value: new THREE.Vector2(0.004, 0.004) }, uShow: { value: 0 }, uLevel: { value: 1 } }, transparent: true, depthTest: false, depthWrite: false,
      vertexShader: /* glsl */ `uniform vec2 uPx; varying vec2 vP; void main() { vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4( 0.0, 0.0, 0.0, 1.0 ); gl_Position.xy += position.xy * uPx * gl_Position.w; }`,
      fragmentShader: /* glsl */ `uniform float uShow; uniform float uLevel; varying vec2 vP;
float box( vec2 p, vec2 b, float r ) { vec2 q = abs( p ) - b + r; return length( max( q, 0.0 ) ) + min( max( q.x, q.y ), 0.0 ) - r; }
void main() {
	float e = fwidth( vP.y ) * 0.7; vec2 h = vP - vec2( 0.0, 41.0 );
	float body = min( box( h, vec2( 14.0 ), 2.0 ), min( box( vP - vec2( 0.0, 15.0 ), vec2( 1.0, 13.0 ), 0.5 ), length( vP - vec2( 0.0, 3.2 ) ) - 2.6 ) );
	float cloth = max( box( h - vec2( 0.8, 2.6 ), vec2( 5.6, 4.0 ), 0.4 ), 3.4 - length( ( h - vec2( 7.2, 2.6 ) ) * vec2( 1.0, 0.95 ) ) ), sign = min( cloth, box( h - vec2( -5.2, 0.0 ), vec2( 0.95, 8.2 ), 0.4 ) );
	vec3 col = mix( vec3( 0.86, 0.3, 0.0 ), vec3( 0.0, 0.02, 0.07 ), max( smoothstep( e, - e, sign ), smoothstep( - e, e, body ) ) ); // Emory Yellow and Emory Blue once the film curve has had them
	float a = smoothstep( e, - e, body - 1.5 ) * uShow; if ( a < 0.01 ) discard; gl_FragColor = vec4( col * uLevel, a );
}`,
    });
    this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(36, 62).translate(0, 28, 0), this.mat); this.mesh.frustumCulled = false; this.mesh.renderOrder = 60; this.mesh.visible = false; this.mesh.name = 'goal-flag'; const size = (): void => { const k = 2 * rem() / 16; this.mat.uniforms.uPx.value.set(k / Math.max(1, innerWidth), k / Math.max(1, innerHeight)); }; addEventListener('resize', size); size();
  }
  update(dt: number, at: { x: number; y: number; z: number } | null): void {
    this.show += ((at ? 1 : 0) - this.show) * Math.min(1, dt * 6); if (!at && this.show < 0.02) { this.show = 0; this.mesh.visible = false; return; } this.mesh.visible = true; const u = this.mat.uniforms;
    if (at) { this.mesh.position.set(at.x, at.y, at.z); if (++this.n % 16 === 1) { const c = this.ctx.camera.position, l = this.ray.set(at.x - c.x, at.y - c.y, at.z - c.z).length(); this.seen = l > 3 && this.ctx.world.raycast(c, this.ray.multiplyScalar(1 / l), l - 2) ? 0.5 : 1; } }
    this.see += (this.seen - this.see) * Math.min(1, dt * 5); u.uShow.value = this.show * this.see; const e = this.ctx.env; u.uLevel.value = (0.92 - 0.34 * e.night) / Math.max(0.2, e.exposure || 1); // the same yellow at any hour, a little calmer in the dark
  }
}

/** The guide in the world: a row of small yellow discs in blue rings lying on the ground ahead of the player, like inlaid stones, fading with distance. One draw call. */
export class GuideTrail {
  private mesh: THREE.InstancedMesh; private mat: THREE.ShaderMaterial; private m = new THREE.Matrix4(); private q = new THREE.Quaternion(); private up = new THREE.Vector3(0, 1, 0); private n = new THREE.Vector3(); private p = new THREE.Vector3(); private s = new THREE.Vector3(1, 1, 1); private o = { x: 0, z: 0 };
  private version = -1; private from = -1; private show = 0; private flag: GoalFlag;

  constructor(private ctx: GameContext, private guide: Guide) {
    const g = new THREE.CircleGeometry(0.17, 20).rotateX(-Math.PI / 2); this.mat = new THREE.ShaderMaterial({
      uniforms: { ...G, uAt: { value: 0 }, uShow: { value: 0 }, uLevel: { value: 1 } }, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4,
      vertexShader: /* glsl */ `attribute float along; varying float vAlong; varying vec3 vW; varying vec2 vP; void main() { vP = position.xz / 0.17; vAlong = along; vec4 w = modelMatrix * instanceMatrix * vec4( position, 1.0 ); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: /* glsl */ `${EM_PARS}
uniform float uAt; uniform float uShow; uniform float uLevel; varying float vAlong; varying vec3 vW; varying vec2 vP;
void main() {
	float d = vAlong - uAt, r = length( vP ); float a = smoothstep( 0.6, 3.0, d ) * ( 1.0 - smoothstep( 32.0, 78.0, d ) ) * uShow; if ( a < 0.01 ) discard;
	float pulse = 0.82 + 0.18 * sin( d * 0.42 - uEmTime * 2.4 ), edge = smoothstep( 1.0, 0.86, r ), ring = smoothstep( 0.6, 0.7, r );
	vec3 inlay = mix( vec3( 0.9, 0.4, 0.0 ), vec3( 0.0, 0.028, 0.15 ), ring ); vec3 col = inlay * uLevel * pulse; // Emory Yellow and Emory Blue, linear
	gl_FragColor = vec4( emAtmosphere( col, vW ), a * edge * 0.92 );
}`,
    });
    this.mesh = new THREE.InstancedMesh(g, this.mat, N); g.setAttribute('along', new THREE.InstancedBufferAttribute(new Float32Array(N), 1)); this.mesh.frustumCulled = false; this.mesh.renderOrder = 5; this.mesh.visible = false; this.mesh.name = 'guide-trail'; this.flag = new GoalFlag(ctx); const both = new THREE.Group(); both.name = 'guide'; both.add(this.mesh, this.flag.mesh); ctx.scene.add(both);
    // Both programs are made beside the walk, not in the first step of the first route; for a picture in linear light, as the game's.
    const r = ctx.renderer, was = r.getRenderTarget(), rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType }); r.setRenderTarget(rt); const done = r.compileAsync(both, ctx.camera, ctx.scene).catch(() => undefined); r.setRenderTarget(was); void done.then(() => rt.dispose());
  }
  /** `wanted`: a photograph shows the campus, not the way through it. `goal`: where the flag stands, if one is needed. */
  update(dt: number, wanted = true, goal: { x: number; y: number; z: number } | null = null): void {
    const on = this.guide.active && wanted, light = glow(this.ctx); this.flag.update(dt, on ? goal : null); this.show += ((on ? 1 : 0) - this.show) * Math.min(1, dt * 5); if (!on && this.show < 0.02) { this.mesh.visible = false; this.version = -1; return; } this.mesh.visible = true;
    const u = this.mat.uniforms; u.uAt.value = this.guide.at; u.uShow.value = this.show; u.uLevel.value = light;
    if (!on) return; const base = Math.floor(this.guide.at / GAP); if (this.version === this.guide.version && base === this.from) return; this.version = this.guide.version; this.from = base; this.lay();
  }
  /** Only on a new step of the route, at most one disc is new then, but all are set again: 72 ground queries, about 0.05 ms. */
  private lay(): void {
    const w = this.ctx.world, a = this.mesh.geometry.getAttribute('along') as THREE.InstancedBufferAttribute, y0 = this.ctx.player.position.y; let y = y0, n = 0;
    for (let i = 0; i < N; i++) { const d = (this.from + i) * GAP + FIRST; if (d > this.guide.length - 0.4) break; this.guide.sample(d, this.o); y = w.floorHeight(this.o.x, this.o.z, y + 1.4); w.groundNormal(this.o.x, this.o.z, this.n); if (Math.abs(y - w.groundHeight(this.o.x, this.o.z)) > 0.05) this.n.copy(this.up); this.q.setFromUnitVectors(this.up, this.n); this.p.set(this.o.x, y + 0.035, this.o.z); this.mesh.setMatrixAt(n, this.m.compose(this.p, this.q, this.s)); a.setX(n, d); n++; }
    this.mesh.count = n; this.mesh.instanceMatrix.needsUpdate = true; a.needsUpdate = true;
  }
}
