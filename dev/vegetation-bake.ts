import * as THREE from 'three';
import { G } from '../src/render/globals.ts';
import { dataTexture, type Kit } from '../src/world/vegetation/data.ts';
import { groupGeometry, stripGeometry } from '../src/world/vegetation/pool.ts';
import { BARK, LEAF_VERT, WOOD_VERT } from '../src/world/vegetation/shaders.ts';

/**
 * Photographer's studio for tools/vegetation/pictures.mjs: draws one plant model with the leaves and branches of the game, from the side or from above, and writes brightness, normals,
 * depth and cover instead of light. The game itself never loads this file, it shows the finished pictures (src/world/vegetation/far.ts).
 */
/** Brightness (0.4 = mean of the leaf tile), normal in the plane of the picture, cover | depth in the crown, how much of it depends on the direction, wood, open sky. */
const LEAF_BAKE_FRAG = /* glsl */ `
precision highp sampler2DArray; uniform sampler2DArray tLeaf, tLeafN; in vec2 vUv; flat in vec4 vCut; in vec3 vT, vB, vN, vBent, vWp; flat in vec4 vGreen, vTurned, vMat; in vec4 vLight; uniform mat3 uFrame;
layout( location = 0 ) out vec4 o0; layout( location = 1 ) out vec4 o1;
void main() {
	vec4 c = texture( tLeaf, vec3( vUv, vCut.x ) ); if ( c.a * vCut.w < 0.05 + 0.84 * fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) ) ) discard; vec4 m = texture( tLeafN, vec3( vUv, vCut.x ) ); vec2 t = vec2( m.r, m.a ) * 2.0 - 1.0;
	float leaf = smoothstep( 0.02, 0.13, ( c.g - c.r ) / ( c.r + c.g + c.b + 1e-4 ) ), lum = dot( c.rgb, vec3( 0.2126, 0.7152, 0.0722 ) ); if ( vTurned.a < 0.0 ) leaf = 1.0;
	vec3 N = normalize( normalize( vT ) * t.x + normalize( vB ) * t.y + normalize( vN ) * 0.75 * sqrt( max( 1.0 - dot( t, t ), 0.05 ) ) + normalize( vBent ) * 0.8 ); vec3 v = N * uFrame;
	o0 = vec4( clamp( mix( lum * 0.70 / 0.18, lum / vGreen.a, leaf ) * 0.4, 0.0, 1.0 ), v.xy * 0.5 + 0.5, 1.0 ); o1 = vec4( vLight.y / 5.0, vLight.z / 3.0, 1.0 - leaf, vLight.x );
}`;
const WOOD_BAKE_FRAG = /* glsl */ `
#include <common>
${BARK} uniform mat3 uFrame; layout( location = 0 ) out vec4 o0; layout( location = 1 ) out vec4 o1;
void main() { vec3 alb, N, Ng; float hgt; bark( alb, hgt, N, Ng ); vec3 v = N * uFrame; o0 = vec4( clamp( dot( alb, vec3( 0.2126, 0.7152, 0.0722 ) ) / 0.18 * 0.4, 0.0, 1.0 ), v.xy * 0.5 + 0.5, 1.0 ); o1 = vec4( ( 0.25 + ( 1.0 - vLight2.x ) * 2.4 ) / 5.0, 0.0, 1.0, vLight2.x * 0.8 ); }`;

interface View { R: THREE.Vector3; U: THREE.Vector3; D: THREE.Vector3 }
/** Four views at eye level (0 to 3), four from 45 degrees above (4 to 7), one from straight above (8). */
function views(): View[] {
  const out: View[] = [], Y = new THREE.Vector3(0, 1, 0);
  for (let a = 0; a < 4; a++) { const t = (a * Math.PI) / 4, D = new THREE.Vector3(Math.cos(t), 0, Math.sin(t)); out.push({ R: new THREE.Vector3(D.z, 0, -D.x), U: Y.clone(), D }); }
  for (let a = 0; a < 4; a++) { const t = (a * Math.PI) / 2, c = Math.SQRT1_2, D = new THREE.Vector3(Math.cos(t) * c, c, Math.sin(t) * c), R = new THREE.Vector3(Math.sin(t), 0, -Math.cos(t)); out.push({ R, U: new THREE.Vector3().crossVectors(D, R), D }); }
  out.push({ R: new THREE.Vector3(1, 0, 0), U: new THREE.Vector3(0, 0, -1), D: new THREE.Vector3(0, 1, 0) }); return out;
}

export class Studio {
  readonly scene = new THREE.Scene(); readonly cam = new THREE.OrthographicCamera(); readonly list = views(); readonly leaf; readonly wood; readonly tri: THREE.Mesh; readonly quadScene = new THREE.Scene(); readonly quadCam = new THREE.Camera(); readonly clear = new THREE.Color(); readonly uView = { value: new THREE.Vector3() }; readonly uFrame = { value: new THREE.Matrix3() }; readonly Target = THREE.WebGLRenderTarget;
  /** `shared` = tables and pictures of the plants (PlantField.shared). Plant number i of the studio is model i as it was grown, standing at the origin. */
  constructor(kit: Kit, shared: Record<string, THREE.IUniform>) {
    const n = kit.models.length, t = new Uint32Array(n * 4); for (let i = 0; i < n; i++) t.set([(1700 * 16) | ((2300 * 16) << 16), (120 * 128) | (i << 24), 512 | (512 << 12), 32768 | (128 << 16)], i * 4); // see shaders.ts, tTree
    const u = { ...G, ...shared, tTree: { value: dataTexture(t, n, 1) }, uEye: { value: new THREE.Vector4(1e5, 1e4, 1e5, 0) }, uLod: { value: new THREE.Vector4(1, 0.5, 1e9, 1) }, uWide: { value: 1 }, uView: this.uView, uFrame: this.uFrame, uTurn: { value: 1.2 }, uStep: { value: 0.016 }, uMotion: { value: 0 } };
    const mat = (name: string, vertexShader: string, fragmentShader: string) => new THREE.ShaderMaterial({ name, glslVersion: THREE.GLSL3, vertexShader, fragmentShader, uniforms: u, side: THREE.DoubleSide, blending: THREE.NoBlending });
    this.leaf = groupGeometry(Math.max(...kit.models.map((m) => m.cards)) / 16 + 2); this.wood = stripGeometry(1, Math.max(...kit.models.map((m) => m.tubes + m.ribbons)) + 2);
    for (const [g, m] of [[this.leaf, mat('plant-picture-leaf', LEAF_VERT({ bake: true }), LEAF_BAKE_FRAG)], [this.wood, mat('plant-picture-wood', WOOD_VERT({ bake: true }), WOOD_BAKE_FRAG)]] as const) { const o = new THREE.Mesh(g.geometry, m); o.frustumCulled = false; this.scene.add(o); }
    this.cam.matrixAutoUpdate = false; this.cam.matrixWorldAutoUpdate = false; const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); this.tri = new THREE.Mesh(tri); this.tri.frustumCulled = false; this.quadScene.add(this.tri);
  }
}
