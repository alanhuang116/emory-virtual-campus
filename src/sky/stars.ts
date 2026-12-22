import * as THREE from 'three';
import { CLOUD_LOOKUP } from './clouds.ts';
import { starMatrix } from './ephemeris.ts';
import type { Uniforms } from './pass.ts';

/** The naked-eye stars where they really stand (Yale Bright Star Catalogue), dimmed by haze, clouds and city light. One draw call, only at night. */
export class Stars {
  readonly points: THREE.Points;
  private u = { uSky: { value: new THREE.Matrix3() }, uGain: { value: 0 }, uTime: { value: 0 }, uTau: { value: new THREE.Vector3() }, uFogTau: { value: 0 }, uPx: { value: 1 } };

  constructor(data: ArrayBuffer, clouds: Uniforms) {
    const g = new THREE.BufferGeometry(), b = new THREE.InterleavedBuffer(new Int16Array(data), 4), raw = new Uint8Array(data), n = raw.length / 8, star = new Uint8Array(n * 2); for (let i = 0; i < n; i++) { star[i * 2] = raw[i * 8 + 6]; star[i * 2 + 1] = raw[i * 8 + 7]; }
    g.setAttribute('position', new THREE.InterleavedBufferAttribute(b, 3, 0, true)); g.setAttribute('star', new THREE.BufferAttribute(star, 2, false)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5);
    const m = new THREE.RawShaderMaterial({
      name: 'stars', glslVersion: THREE.GLSL3, uniforms: { ...clouds, ...this.u }, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
      vertexShader: `precision highp float; precision highp sampler2D; in vec3 position; in vec2 star; uniform mat4 viewMatrix, projectionMatrix; uniform mat3 uSky; uniform float uGain, uTime, uFogTau, uPx; uniform vec3 uTau; out vec3 vCol; flat out float vR;
${CLOUD_LOOKUP}
/** Black-body colour, luminance 1; softened, because the eye hardly sees colour in faint light. */
vec3 heat( float k ) { float t = k / 100.0; vec3 c = t <= 66.0 ? vec3( 1.0, clamp( 0.39008 * log( t ) - 0.63184, 0.0, 1.0 ), t <= 19.0 ? 0.0 : clamp( 0.54321 * log( t - 10.0 ) - 1.19625, 0.0, 1.0 ) ) : vec3( clamp( 1.29294 * pow( t - 60.0, - 0.1332 ), 0.0, 1.0 ), clamp( 1.12989 * pow( t - 60.0, - 0.07551 ), 0.0, 1.0 ), 1.0 ); c = pow( c, vec3( 2.2 ) ); c /= dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ); return mix( vec3( 1.0 ), c, 0.6 ); }
void main() {
	vec3 d = uSky * position; float m = star.x / 32.0 - 2.0, y = max( d.y, 0.0 ), am = 1.0 / ( y + 0.025 * exp( - 11.0 * y ) );
	float id = float( gl_VertexID ), twinkle = 1.0 + 0.16 * clamp( am * 0.4, 0.3, 1.6 ) * sin( uTime * ( 5.0 + fract( id * 0.7548 ) * 7.0 ) + id * 2.4 );
	vCol = heat( star.y * 160.0 ) * exp( - uTau * am - uFogTau / max( y, 0.01 ) ) * uGain * pow( 10.0, - 0.4 * m ) * twinkle * cloudAt( d ).a * smoothstep( 0.0, 0.04, d.y );
	vR = ( m < 0.5 ? 3.4 : m < 2.0 ? 2.9 : 2.4 ) * uPx; gl_PointSize = ceil( vR + 1.0 ); vec4 p = projectionMatrix * vec4( mat3( viewMatrix ) * d, 1.0 ); gl_Position = dot( vCol, vec3( 1.0 ) ) > 0.004 ? p.xyww : vec4( 0.0, 0.0, 2.0, 1.0 );
}`,
      fragmentShader: `precision highp float; in vec3 vCol; flat in float vR; out vec4 outColor; void main() { vec2 q = ( gl_PointCoord - 0.5 ) * ceil( vR + 1.0 ); outColor = vec4( vCol * exp( - dot( q, q ) * 4.2 / ( vR * vR ) * 1.6 ), 0.0 ); }`,
    });
    this.points = new THREE.Points(g, m); this.points.name = 'stars'; this.points.frustumCulled = false; this.points.matrixAutoUpdate = false; this.points.renderOrder = 1001; this.points.visible = false; const vp = new THREE.Vector4();
    this.points.onBeforeRender = (r) => { r.getCurrentViewport(vp); this.u.uPx.value = Math.max(1, vp.w / 1000); m.uniformsNeedUpdate = true; };
  }
  /** `visible` 0–1: how far the sky has darkened. */
  update(jd: number, visible: number, time: number, tau: THREE.Vector3, fogTau: number): void {
    this.points.visible = visible > 0.01 && fogTau < 3; if (!this.points.visible) return;
    starMatrix(jd, this.u.uSky.value); this.u.uGain.value = 0.42 * visible * visible; this.u.uTime.value = time; this.u.uTau.value.copy(tau); this.u.uFogTau.value = fogTau;
  }
}
