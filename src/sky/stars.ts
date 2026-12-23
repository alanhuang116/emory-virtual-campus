import * as THREE from 'three';
import { EM_LENS, EM_SHARED } from '../render/globals.ts';
import { CLOUD_LOOKUP } from './clouds.ts';
import { DOME_NUMBERS } from './dome.ts';
import { starMatrix } from './ephemeris.ts';
import type { Uniforms } from './pass.ts';

/**
 * The naked-eye stars where they really stand (Yale Bright Star Catalogue), dimmed by haze, clouds and city light. One draw call, only at night. 
 * Small squares and not points, and numbers from 0 to 1 instead of whole ones: otherwise browsers on Windows translate the program once more when it is drawn for the first time, and the picture stands still at the first dusk.
 */
export class Stars {
  readonly points: THREE.Mesh<THREE.InstancedBufferGeometry>;
  /** How far the sky has darkened, squared; size of a point; a pixel of the picture. */
  private u = { uSky: { value: new THREE.Matrix3() }, uStar: { value: new THREE.Vector4(0, 1, 0, 0) } }; private full = false;

  /** The catalogue may arrive later than the sky. */
  fill(data: ArrayBuffer): void {
    const g = this.points.geometry, b = new THREE.InstancedInterleavedBuffer(new Int16Array(data), 4), raw = new Uint8Array(data), n = raw.length / 8, star = new Uint8Array(n * 2); for (let i = 0; i < n; i++) { star[i * 2] = raw[i * 8 + 6]; star[i * 2 + 1] = raw[i * 8 + 7]; }
    g.setAttribute('aPlace', new THREE.InterleavedBufferAttribute(b, 3, 0, true)); g.setAttribute('aStar', new THREE.InstancedBufferAttribute(star, 2, true)); g.instanceCount = n; this.full = true;
  }
  constructor(sky: Uniforms) {
    const g = new THREE.InstancedBufferGeometry(); g.setIndex([0, 1, 2, 2, 1, 3]); g.instanceCount = 0; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5);
    const m = new THREE.RawShaderMaterial({
      name: 'stars', glslVersion: THREE.GLSL3, uniforms: { ...sky, ...this.u }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
      vertexShader: `precision highp float; precision highp int; precision highp sampler2D; in vec3 aPlace; in vec2 aStar; uniform mat3 uSky; uniform vec4 uStar; out vec3 vCol; out vec2 vQ; flat out float vR;
${EM_SHARED}${EM_LENS}${DOME_NUMBERS}${CLOUD_LOOKUP}
/** Black-body colour, luminance 1; softened, because the eye hardly sees colour in faint light. */
vec3 heat( float k ) { float t = k / 100.0; vec3 c = t <= 66.0 ? vec3( 1.0, clamp( 0.39008 * log( t ) - 0.63184, 0.0, 1.0 ), t <= 19.0 ? 0.0 : clamp( 0.54321 * log( t - 10.0 ) - 1.19625, 0.0, 1.0 ) ) : vec3( clamp( 1.29294 * pow( t - 60.0, - 0.1332 ), 0.0, 1.0 ), clamp( 1.12989 * pow( t - 60.0, - 0.07551 ), 0.0, 1.0 ), 1.0 ); c = pow( c, vec3( 2.2 ) ); c /= dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ); return mix( vec3( 1.0 ), c, 0.6 ); }
void main() {
	vec3 d = uSky * aPlace; vec2 star = aStar * 255.0; float m = star.x / 32.0 - 2.0, y = max( d.y, 0.0 ), am = 1.0 / ( y + 0.025 * exp( - 11.0 * y ) );
	float id = float( gl_InstanceID ), twinkle = 1.0 + 0.16 * clamp( am * 0.4, 0.3, 1.6 ) * sin( uEmTime * ( 5.0 + fract( id * 0.7548 ) * 7.0 ) + id * 2.4 );
	vCol = heat( star.y * 160.0 ) * exp( - uAirTau * am - uFogSky.x / max( y, 0.01 ) ) * uStar.x * pow( 10.0, - 0.4 * m ) * twinkle * cloudAt( d ).a * smoothstep( 0.0, 0.04, d.y );
	vR = ( m < 0.5 ? 3.4 : m < 2.0 ? 2.9 : 2.4 ) * uStar.y; vQ = ( vec2( gl_VertexID & 1, gl_VertexID >> 1 ) - 0.5 ) * ( vR + 1.5 ); vec4 p = projectionMatrix * vec4( mat3( viewMatrix ) * d, 1.0 ); p.xy += vQ * uStar.zw * p.w; gl_Position = dot( vCol, vec3( 1.0 ) ) > 0.004 ? p.xyww : vec4( 0.0, 0.0, 2.0, 1.0 );
}`,
      fragmentShader: `precision highp float; in vec3 vCol; in vec2 vQ; flat in float vR; out vec4 outColor; void main() { outColor = vec4( vCol * exp( - dot( vQ, vQ ) * 4.2 / ( vR * vR ) * 1.6 ), 0.0 ); }`,
    });
    this.points = new THREE.Mesh(g, m); this.points.name = 'stars'; this.points.frustumCulled = false; this.points.matrixAutoUpdate = false; this.points.renderOrder = 1001; this.points.visible = false; const vp = new THREE.Vector4();
    this.points.onBeforeRender = (r) => { r.getCurrentViewport(vp); const s = this.u.uStar.value; s.y = Math.max(1, vp.w / 1000); s.z = 2 / vp.z; s.w = 2 / vp.w; m.uniformsNeedUpdate = true; };
  }
  /** `visible` 0–1: how far the sky has darkened. */
  update(jd: number, visible: number, fogTau: number): void {
    this.points.visible = this.full && visible > 0.01 && fogTau < 3; if (!this.points.visible) return;
    starMatrix(jd, this.u.uSky.value); this.u.uStar.value.x = 0.42 * visible * visible;
  }
}
