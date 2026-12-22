import * as THREE from 'three';
import { G } from '../../render/globals.ts';
import { injectCore } from '../../render/shaderCore.ts';
import type { LifeData } from './data.ts';

const W = 256;
/** Reads geometry, instance records and bone matrices from textures. Every instance is one cluster of triangles of one animal. */
const VERT = (cluster: number, range: number): string => /* glsl */ `
uniform highp usampler2D uLVert; uniform highp usampler2D uLTri; uniform highp sampler2D uLState; uniform int uLList;
vec3 lPos, lNor; vec2 lUv; vec4 lCol; vec4 lRec; float lMat, lWet;
vec4 lState( int i ) { return texelFetch( uLState, ivec2( i & ${W - 1}, i >> 8 ), 0 ); }
vec4 lBytes( uint v ) { return vec4( v & 255u, ( v >> 8 ) & 255u, ( v >> 16 ) & 255u, v >> 24 ) / 255.0; }
void lifeVertex() {
	int rec = uLList + gl_InstanceID * 2; vec4 I = lState( rec ); lRec = lState( rec + 1 );
	int tri = int( I.x ) * ${cluster} + gl_VertexID / 3, vi = int( texelFetch( uLTri, ivec2( tri & ${W - 1}, tri >> 8 ), 0 )[ gl_VertexID % 3 ] ) * 2, base = int( I.y );
	uvec4 a = texelFetch( uLVert, ivec2( vi & ${W - 1}, vi >> 8 ), 0 ), b = texelFetch( uLVert, ivec2( ( vi + 1 ) & ${W - 1}, vi >> 8 ), 0 );
	vec4 p = vec4( vec3( a.x & 65535u, a.x >> 16, a.y & 65535u ) * ${((2 * range) / 65535).toExponential(8)} - ${range.toFixed(3)}, 1.0 );
	lUv = vec2( a.y >> 16, a.z & 65535u ) / 65535.0; vec2 o = vec2( ( a.z >> 16 ) & 255u, a.z >> 24 ) / 127.5 - 1.0; vec3 n = vec3( o, 1.0 - abs( o.x ) - abs( o.y ) ); float t = max( - n.z, 0.0 ); n.xy += mix( vec2( t ), vec2( - t ), step( 0.0, n.xy ) );
	vec4 c = lBytes( a.w ); lCol = vec4( c.rgb * c.rgb * 2.0, c.a ); lMat = float( b.z & 255u ); lWet = I.z;
	vec4 r0 = vec4( 0.0 ), r1 = r0, r2 = r0; vec4 w = lBytes( b.y );
	for ( int i = 0; i < 4; i ++ ) { if ( w[ i ] <= 0.0 ) break; int k = base + int( ( b.x >> uint( 8 * i ) ) & 255u ) * 3; r0 += w[ i ] * lState( k ); r1 += w[ i ] * lState( k + 1 ); r2 += w[ i ] * lState( k + 2 ); }
	lPos = vec3( dot( r0, p ), dot( r1, p ), dot( r2, p ) ); lNor = normalize( vec3( dot( r0.xyz, n ), dot( r1.xyz, n ), dot( r2.xyz, n ) ) + 1e-7 );
}`;

const FRAG_PARS = /* glsl */ `
uniform sampler2D uLAtlas; uniform sampler2D uLNormal; uniform float uLPhase;
in vec2 vLUv; in vec4 vLCol; flat in vec4 vLRec; flat in vec2 vLMat; float lifeThin = 0.0;
float lDither() { return fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) + uLPhase ); }
`;

export interface Drawn { model: number; lod: number; base: number }
/** Instance records of one pass: which cluster of which animal. */
class List { first: number; n = 0; max: number; constructor(first: number, max: number) { this.first = first; this.max = max; } }

/**
 * All animals of all kinds as one instanced draw without vertex attributes, plus one for their shadows.
 * The state texture holds, per bone, a 3 × 4 matrix in world space and, behind the bones, the two instance lists.
 */
export class Herd {
  readonly group = new THREE.Group(); readonly mesh: THREE.Mesh; readonly shadow: THREE.Mesh; readonly material: THREE.MeshStandardMaterial;
  /** World matrices, 12 floats per bone; write at `slot * 12`. */
  readonly bones: Float32Array; private state: THREE.DataTexture; private lists: { main: List; shadow: List }; private data: LifeData; private used = 0; readonly maxBones: number;
  private uniforms; private geo: THREE.InstancedBufferGeometry; private shGeo: THREE.InstancedBufferGeometry;
  /** Triangles sent in the last frame, for the budget. */
  triangles = 0; shadowTriangles = 0;

  constructor(data: LifeData, maxBones: number, maxClusters = 420, maxShadow = 160) {
    this.data = data; this.maxBones = maxBones; const texels = maxBones * 3 + (maxClusters + maxShadow) * 2, h = Math.ceil(texels / W); this.bones = new Float32Array(W * h * 4);
    this.state = new THREE.DataTexture(this.bones as Float32Array<ArrayBuffer>, W, h, THREE.RGBAFormat, THREE.FloatType); this.state.internalFormat = 'RGBA32F'; this.state.minFilter = this.state.magFilter = THREE.NearestFilter; this.state.generateMipmaps = false; this.state.needsUpdate = true;
    this.lists = { main: new List(maxBones * 3, maxClusters), shadow: new List(maxBones * 3 + maxClusters * 2, maxShadow) }; const { cluster, range } = data.meta;
    this.uniforms = { uLVert: { value: data.vert }, uLTri: { value: data.tri }, uLState: { value: this.state }, uLAtlas: { value: data.atlas }, uLNormal: { value: data.normal }, uLPhase: { value: 0 } };
    const geometry = (): THREE.InstancedBufferGeometry => { const g = new THREE.InstancedBufferGeometry(); g.setDrawRange(0, cluster * 3); g.instanceCount = 0; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e9); /* never read, but without it three.js falls back to flat shading */ g.setAttribute('normal', new THREE.InstancedBufferAttribute(new Float32Array(3), 3, false, 1e6)); return g; }; this.geo = geometry(); this.shGeo = geometry();
    const m = (this.material = new THREE.MeshStandardMaterial({ name: 'life', roughness: 1, metalness: 0, side: THREE.DoubleSide })); m.userData.em = { wet: 0.7, snow: 0, translucency: 0.5 }; const u = this.uniforms, first = this.lists.main.first;
    m.onBeforeCompile = (s) => {
      injectCore(s, m); Object.assign(s.uniforms, u, { uLList: { value: first } });
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${VERT(cluster, range)}\nout vec2 vLUv; out vec4 vLCol; flat out vec4 vLRec; flat out vec2 vLMat;`)
        .replace('#include <beginnormal_vertex>', 'lifeVertex(); vec3 objectNormal = lNor; vLUv = lUv; vLCol = lCol; vLRec = lRec; vLMat = vec2( lMat, lWet );').replace('#include <begin_vertex>', 'vec3 transformed = lPos;');
      s.fragmentShader = s.fragmentShader.replace('#define EM_TRANSLUCENT 0.500', '#define EM_TRANSLUCENT lifeThin').replace('#include <common>', `#include <common>\n${FRAG_PARS}`)
        .replace('#include <map_fragment>', /* glsl */ `
	int lm = int( vLMat.x + 0.5 ); bool lCard = lm == 1 || lm == 4 || lm == 6; vec2 lSide = vec2( vLUv.x, vLUv.y + ( lm == 6 && ! gl_FrontFacing ? 0.0625 : 0.0 ) ); vec4 lTex = texture( uLAtlas, lSide ); /* the lower side of a wing is painted 64 px below the upper */ float lN = lDither();
	if ( lCard ) {
		vec2 px = vLUv * vec2( textureSize( uLAtlas, 0 ) ), gx = dFdx( px ), gy = dFdy( px ); float lv = 0.5 * log2( max( dot( gx, gx ), dot( gy, gy ) ) ), k = mix( 1.0, 3.5, clamp( - lv * 0.5, 0.0, 1.0 ) );
		if ( ( lTex.a - 0.42 ) * k + 0.42 <= ( vLRec.x < 0.95 ? 0.36 + lN * 0.22 : 0.04 + lN * 0.9 ) ) discard; // no grain on what moves: the temporal filter cannot average it
	}
	if ( vLRec.y > 0.0 && lN < vLRec.y ) discard; if ( vLRec.y < 0.0 && lN >= - vLRec.y ) discard;
	diffuseColor.rgb = lTex.rgb * vLCol.rgb; if ( lm != 2 && lm != 3 ) diffuseColor.rgb *= vLRec.z; float lAo = vLCol.a; lifeThin = lm == 4 ? 0.6 : lm == 1 ? 0.3 : lm == 6 ? 0.35 : 0.0;`)
        .replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace('vec3( 1.05, 1.15, 0.55 )', 'vec3( 1.08, 1.0, 0.86 )'))
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = lm == 2 ? 0.045 : lm == 3 ? 0.44 : lm == 7 ? 0.45 : lm == 8 ? 0.46 : lm == 5 || lm == 6 ? 0.66 : 0.82;')
        // barbs and hairs are not a closed surface: they swallow about half of what a smooth skin would reflect
        .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n\tif ( lm != 2 && lm != 3 && lm != 7 ) { float lG = lm == 8 ? 0.42 : 0.55; material.specularColor *= lG; material.specularColorBlended *= lG; material.specularF90 = lG; }')
        .replace('#include <normal_fragment_begin>', /* glsl */ `
	float faceDirection = gl_FrontFacing ? 1.0 : - 1.0; vec3 normal = normalize( vNormal + vec3( 1e-5, 0.0, 1e-5 ) ); if ( lm == 6 ) normal *= faceDirection; vec3 nonPerturbedNormal = normal;`)
        .replace('#include <normal_fragment_maps>', /* glsl */ `
	if ( ! lCard && lm != 2 ) {
		vec3 q0 = dFdx( - vViewPosition ), q1 = dFdy( - vViewPosition ); vec2 s0 = dFdx( vLUv ), s1 = dFdy( vLUv ); vec3 c1 = cross( q1, normal ), c0 = cross( normal, q0 ), T = c1 * s0.x + c0 * s1.x, B = c1 * s0.y + c0 * s1.y; float d = max( dot( T, T ), dot( B, B ) ), sc = d == 0.0 ? 0.0 : inversesqrt( d );
		vec2 nt = texture( uLNormal, vLUv ).ga * 2.0 - 1.0; normal = normalize( ( T * nt.x + B * nt.y ) * sc * faceDirection + normal * sqrt( max( 1.0 - dot( nt, nt ), 0.05 ) ) );
	}`)
        .replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= lAo; reflectedLight.indirectSpecular *= lAo; reflectedLight.directDiffuse *= mix( 1.0, lAo, 0.5 );')
        .replace('#include <fog_fragment>', '#include <fog_fragment>\n\tgl_FragColor = vec4( min( max( gl_FragColor.rgb, vec3( 0.0 ) ), vec3( 40.0 ) ), vLRec.x );');
    };
    m.customProgramCacheKey = () => 'life-4';
    const depth = new THREE.ShaderMaterial({ name: 'life-depth', glslVersion: THREE.GLSL3, side: THREE.DoubleSide, uniforms: { ...G, ...u, uLList: { value: this.lists.shadow.first } }, vertexShader: `${VERT(cluster, range)}\nout vec2 vUv; flat out float vM; void main() { lifeVertex(); vUv = lUv; vM = lMat; gl_Position = projectionMatrix * viewMatrix * vec4( lPos, 1.0 ); }`,
      fragmentShader: 'uniform sampler2D uLAtlas; in vec2 vUv; flat in float vM; out vec4 o; void main() { if ( ( vM == 1.0 || vM == 4.0 || vM == 6.0 ) && texture( uLAtlas, vUv ).a < 0.4 ) discard; o = vec4( 1.0 ); }' });
    this.mesh = new THREE.Mesh(this.geo, m); this.mesh.name = 'life'; this.mesh.receiveShadow = true; this.shadow = new THREE.Mesh(this.shGeo, new THREE.MeshBasicMaterial({ name: 'life-shadow', colorWrite: false, depthWrite: false })); this.shadow.name = 'life-shadow'; this.shadow.castShadow = true; this.shadow.customDepthMaterial = depth;
    this.shadow.onBeforeRender = () => { this.shGeo.instanceCount = 0; }; this.shadow.onBeforeShadow = () => { this.shGeo.instanceCount = this.lists.shadow.n; };
    for (const o of [this.mesh, this.shadow]) { o.frustumCulled = false; o.matrixAutoUpdate = false; o.raycast = () => {}; this.group.add(o); } this.group.name = 'life';
  }
  /** Reserves a run of bones for one animal; returns its first bone. */
  reserve(n: number): number { const at = this.used; this.used += n; if (this.used > this.maxBones) throw new Error('life: too many bones'); return at; }
  /** Moves an animal without a new pose. */
  shift(slot: number, n: number, x: number, y: number, z: number): void { const S = this.bones; for (let o = slot * 12, e = o + n * 12; o < e; o += 12) { S[o + 3] += x; S[o + 7] += y; S[o + 11] += z; } }
  begin(frame: number): void { this.lists.main.n = this.lists.shadow.n = 0; this.triangles = this.shadowTriangles = 0; this.uniforms.uLPhase.value = (frame * 0.618034) % 1; }
  /** Queues one model. taa: 1 lets the temporal filter average, 0.93 makes it trust this frame (moving animals). fade: 0 solid, + dissolves in, − dissolves out. tone: brightness of the coat. */
  add(lods: [number, number, number][], lod: number, base: number, taa: number, wet: number, tone: number, fade = 0, shadow = false): void {
    const l = shadow ? this.lists.shadow : this.lists.main, [c, n, t] = lods[lod], S = this.bones; if (l.n + n > l.max) return; let o = (l.first + l.n * 2) * 4;
    for (let i = 0; i < n; i++, o += 8) { S[o] = c + i; S[o + 1] = base * 3; S[o + 2] = wet; S[o + 3] = 0; S[o + 4] = taa; S[o + 5] = fade; S[o + 6] = tone; S[o + 7] = 0; } l.n += n; if (shadow) this.shadowTriangles += t; else this.triangles += t;
  }
  end(): void { this.geo.instanceCount = this.lists.main.n; this.mesh.visible = this.lists.main.n > 0; this.state.needsUpdate = true; }
  dispose(): void { this.geo.dispose(); this.shGeo.dispose(); this.material.dispose(); (this.shadow.material as THREE.Material).dispose(); this.shadow.customDepthMaterial?.dispose(); for (const t of [this.state, this.data.vert, this.data.tri, this.data.atlas, this.data.normal]) t.dispose(); }
}
