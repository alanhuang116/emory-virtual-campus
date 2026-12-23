import * as THREE from 'three';
import { EM_PARS, G } from '../../render/globals.ts';
import { lawnBlades } from '../lawn.ts';
import type { PlantField } from './plants.ts';
import { startPass } from './pool.ts';
import { COMMON } from './shaders.ts';

/**
 * What the trees of the campus have dropped: one picture of the core area from above, drawn again when the season changes.
 *   colour: square root of the mean colour of the fallen leaves, alpha = amount / 3 (1 = below the crown of one tree at the height of autumn)
 *           In spring and summer lawns and walks are clean but for petals (known by their blue, see lawnDrop) and pine straw, in winter some brown oak leaves are left.
 *   kinds:  share of pine needles, of oak leaves, of lobed leaves (maple, tulip poplar, sweetgum), of small smooth ones
 * The ground and the grass read the first through lawnDrop() in src/world/lawn.ts, the loose leaves round the player read both.
 */
const VERT = /* glsl */ `
#define EM_CORE
#include <common>
${EM_PARS} ${COMMON} uniform vec4 uBox, uKinds[ 24 ]; out vec2 vQ; flat out vec4 vTone, vKind;
void main() {
	loadPlant( gl_InstanceID ); vec2 q = vec2( gl_VertexID & 1, ( gl_VertexID >> 1 ) & 1 ) * 2.0 - 1.0; float R = P.m0.w * P.sc.x; loadSeason( 0.5, 0.75 ); vec4 kind = uKinds[ P.sp ];
	float gone = clamp( 1.0 - S.amount, 0.0, 1.0 ), full = min( P.H / 9.0, 1.0 ), much = ( uEmSeason.z * ( 0.35 + 1.7 * gone ) + uEmSeason.w * dot( kind, vec4( 0.0, 0.30, 0.10, 0.10 ) ) + uEmSeason.x * 0.008 + uEmSeason.y * 0.012 ) * full; bool bract = kind.w > 2.5; if ( bract ) kind.w = 1.0; vec3 c = mix( S.turned * 1.20, vec3( 0.235, 0.150, 0.080 ), 0.30 );
	if ( kind.x > 0.5 ) { much = 0.80 + 0.30 * uEmSeason.z; c = vec3( 0.168, 0.094, 0.047 ); } else if ( kind.w > 1.5 ) { much = 0.30; c = vec3( 0.185, 0.105, 0.052 ); kind.w = 1.0; } else if ( dot( kind, vec4( 1.0 ) ) < 0.5 ) much = 0.0;
	if ( S.bloom > 0.15 ) { much = 0.34 * S.bloom; c = flowerTint( P.sp, P.seed ); kind = bract ? vec4( 0.0, 0.0, 1.0, 0.0 ) : vec4( 0.0, 0.0, 0.0, 1.0 ); } // petals, large ones count as lobed leaves
	vQ = q * 2.4; vTone = vec4( c, much ); vKind = kind; vec2 at = P.pos.xz + q * ( R * 2.4 + 0.9 ) + vec2( 0.10, 0.06 ) * R; // the wind of autumn comes from the north-west
	gl_Position = vec4( ( at - uBox.xy ) * uBox.z * 2.0 - 1.0, 0.0, 1.0 ); if ( much <= 0.0 ) gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 );
}`;
const FRAG = /* glsl */ `
in vec2 vQ; flat in vec4 vTone, vKind; layout( location = 0 ) out vec4 o0; layout( location = 1 ) out vec4 o1;
void main() { float r = length( vQ ), w = vTone.a * ( 0.92 * ( 1.0 - smoothstep( 0.55, 1.30, r ) ) + 0.08 * ( 1.0 - smoothstep( 1.0, 2.4, r ) ) ); o0 = vec4( vTone.rgb * w, w ); o1 = vKind * w; }`;
const DONE = /* glsl */ `
precision highp float; precision highp sampler2D; uniform sampler2D a, b; layout( location = 0 ) out vec4 o0; layout( location = 1 ) out vec4 o1;
void main() { ivec2 p = ivec2( gl_FragCoord.xy ); vec4 s = texelFetch( a, p, 0 ), k = texelFetch( b, p, 0 ); float w = max( s.a, 1e-4 ); o0 = vec4( sqrt( clamp( s.rgb / w, 0.0, 1.0 ) ), min( s.a / 3.0, 1.0 ) ); o1 = clamp( k / w, 0.0, 1.0 ); }`;

/** Leaf shapes of a species: needles, oak, lobed, small; in the last place 2 = large leathery leaves all the year (magnolia), 3 = small ones and in spring large petals (dogwood); all zero = drops nothing. */
const KINDS: Record<string, [number, number, number, number]> = { white_oak: [0, 1, 0, 0], willow_oak: [0, 0, 0, 1], red_maple: [0, 0, 1, 0], sugar_maple: [0, 0, 1, 0], tulip: [0, 0, 1, 0], sweetgum: [0, 0, 1, 0], beech: [0, 0, 0, 1], dogwood: [0, 0, 0, 3], crape: [0, 0, 0, 1], cherry: [0, 0, 0, 1], magnolia: [0, 0, 0, 2], pine: [1, 0, 0, 0], cedar: [1, 0, 0, 0] };

export class FallenMap {
  readonly uKind = { value: null as THREE.Texture | null }; private rt: THREE.WebGLRenderTarget; private temp: THREE.WebGLRenderTarget | null = null; private last = new THREE.Vector4(-9); private stage = new THREE.Scene(); private cam = new THREE.Camera(); private mesh: THREE.Mesh; private done: THREE.Mesh; private clear = new THREE.Color(); private uBox = { value: new THREE.Vector4() }; private calm = 0;

  /** `count` = how many of the first plants of the field stand in the box (x0, z0, size). */
  constructor(private renderer: THREE.WebGLRenderer, field: PlantField, shared: Record<string, THREE.IUniform>, count: number, box: [number, number, number], private size = 1024) {
    this.uBox.value.set(box[0], box[1], 1 / box[2], 0); const kinds = Array.from({ length: 24 }, (_, i) => new THREE.Vector4(...(KINDS[field.kit.species[i]?.name ?? ''] ?? [0, 0, 0, 0])));
    const g = new THREE.InstancedBufferGeometry(); g.setIndex([0, 1, 2, 2, 1, 3]); g.instanceCount = count; const o = { glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false } as const;
    this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: 'fallen', vertexShader: VERT, fragmentShader: FRAG, uniforms: { ...G, ...shared, uBox: this.uBox, uKinds: { value: kinds }, uEye: { value: new THREE.Vector4() }, uLod: { value: new THREE.Vector4(1, 0.5, 1e9, 1) } }, side: THREE.DoubleSide, transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, ...o }));
    const t = new THREE.BufferGeometry(); t.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); this.done = new THREE.Mesh(t, new THREE.RawShaderMaterial({ name: 'fallen-done', vertexShader: 'in vec3 position; void main() { gl_Position = vec4( position.xy, 0.0, 1.0 ); }', fragmentShader: DONE, uniforms: { a: { value: null }, b: { value: null } }, blending: THREE.NoBlending, ...o }));
    for (const m of [this.mesh, this.done]) m.frustumCulled = false; this.stage.matrixWorldAutoUpdate = false;
    this.rt = this.sheet(); lawnBlades.uLawnDropBox.value.copy(this.uBox.value);
  }
  private sheet(): THREE.WebGLRenderTarget { const t = new THREE.WebGLRenderTarget(this.size, this.size, { count: 2, type: THREE.UnsignedByteType, format: THREE.RGBAFormat, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, depthBuffer: false, colorSpace: THREE.NoColorSpace }); lawnBlades.uLawnDrop.value = t.textures[0]; this.uKind.value = t.textures[1]; return t; }
  /** Pixels along a side; the picture is drawn again with the next frame. */
  resize(size: number): void { if (size === this.size) return; this.size = size; this.dispose(); this.temp = null; this.rt = this.sheet(); this.last.set(-9, 0, 0, 0); }
  /** Start the programs, see GameSystem.compile. */
  compile(): void { const c = this.stage.children, t = new THREE.WebGLRenderTarget(4, 4, { count: 2, type: THREE.HalfFloatType }); for (const [m, to] of [[this.mesh, t], [this.done, this.rt]] as const) { c.length = 0; c.push(m); startPass(this.renderer, to, this.stage, this.cam); } c.length = 0; t.dispose(); }
  /** True when the picture was drawn again. */
  update(): boolean {
    const s = G.uEmSeason.value; if (Math.abs(s.x - this.last.x) + Math.abs(s.y - this.last.y) + Math.abs(s.z - this.last.z) + Math.abs(s.w - this.last.w) < 0.02) { if (this.temp && ++this.calm > 90) { this.temp.dispose(); this.temp = null; } return false; } this.last.copy(s); this.calm = 0;
    const r = this.renderer, target = r.getRenderTarget(), auto = r.autoClear, alpha = r.getClearAlpha(); r.getClearColor(this.clear); r.setClearColor(0, 0); r.autoClear = true;
    const T = (this.temp ??= new THREE.WebGLRenderTarget(this.size, this.size, { count: 2, type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false, depthBuffer: false, colorSpace: THREE.NoColorSpace })), u = (this.done.material as THREE.RawShaderMaterial).uniforms;
    const show = (m: THREE.Mesh, to: THREE.WebGLRenderTarget): void => { this.stage.children.length = 0; this.stage.children.push(m); r.setRenderTarget(to); r.render(this.stage, this.cam); }; show(this.mesh, T); u.a.value = T.textures[0]; u.b.value = T.textures[1]; show(this.done, this.rt); this.stage.children.length = 0;
    r.setRenderTarget(target); r.setClearColor(this.clear, alpha); r.autoClear = auto; return true;
  }
  dispose(): void { this.rt.dispose(); this.temp?.dispose(); }
}
