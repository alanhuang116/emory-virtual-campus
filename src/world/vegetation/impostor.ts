import * as THREE from 'three';
import { G } from '../../render/globals.ts';
import type { Kit } from './data.ts';
import { groupGeometry, startPass, stripGeometry, type Pool } from './pool.ts';
import { LEAF_BAKE_FRAG, LEAF_VERT, PAD, WOOD_BAKE_FRAG, WOOD_VERT } from './shaders.ts';

/**
 * Pictures of every plant for the distance, taken on the player's own machine from the same branches that stand near by.
 * They hold brightness, normals, wood/leaf and optical depth, not light, so they answer to the sun, and they are taken again when
 * the season changes. All plants share one scale (pixels per metre), so that big trees get big pictures. The block of a model is
 *   lower row: four views at eye level and the one from straight above · upper row: four views from 45° above
 */
interface View { col: number; row: number; R: THREE.Vector3; U: THREE.Vector3; D: THREE.Vector3; e: number }
function views(): View[] {
  const out: View[] = [], Y = new THREE.Vector3(0, 1, 0);
  for (let a = 0; a < 4; a++) { const t = (a * Math.PI) / 4, D = new THREE.Vector3(Math.cos(t), 0, Math.sin(t)); out.push({ col: a, row: 0, R: new THREE.Vector3(D.z, 0, -D.x), U: Y.clone(), D, e: 0 }); }
  for (let a = 0; a < 4; a++) { const t = (a * Math.PI) / 2, c = Math.SQRT1_2, D = new THREE.Vector3(Math.cos(t) * c, c, Math.sin(t) * c), R = new THREE.Vector3(Math.sin(t), 0, -Math.cos(t)); out.push({ col: a, row: 1, R, U: new THREE.Vector3().crossVectors(D, R), D, e: Math.PI / 4 }); }
  out.push({ col: 4, row: 2, R: new THREE.Vector3(1, 0, 0), U: new THREE.Vector3(0, 0, -1), D: new THREE.Vector3(0, 1, 0), e: Math.PI / 2 }); return out;
}
/** Block of a model in the atlas, pixels: origin, width and height of a view at eye level, height of a view from 45°. */
interface Block { x: number; y: number; w: number; h: number; d: number }
const WIDE = 4096, even = (x: number): number => Math.max(8, Math.ceil(x / 4) * 4);

export class Impostors {
  private blocks: Block[] = []; private high = 0; private atlasA: THREE.WebGLRenderTarget | null = null; private atlasB: THREE.WebGLRenderTarget | null = null; readonly uA = { value: null as THREE.Texture | null }; readonly uB = { value: null as THREE.Texture | null };
  private temp: THREE.WebGLRenderTarget | null = null; private scene = new THREE.Scene(); private cam = new THREE.OrthographicCamera(); private list = views(); private queue: number[] = []; private leaf; private wood; private down: [THREE.RawShaderMaterial, THREE.RawShaderMaterial]; private tri: THREE.Mesh; private quadScene = new THREE.Scene(); private quadCam = new THREE.Camera(); private clear = new THREE.Color();
  private uView = { value: new THREE.Vector3() }; private uFrame = { value: new THREE.Matrix3() };

  /** `scale` = pixels per metre of the pictures. */
  constructor(private renderer: THREE.WebGLRenderer, private kit: Kit, private scale: number, shared: Record<string, THREE.IUniform>, private firstPlant: number) {
    this.allocate(scale);
    const u = { ...G, ...shared, uEye: { value: new THREE.Vector4(1e5, 1e4, 1e5, 0) }, uLod: { value: new THREE.Vector4(1, 0.5, 1e9, 1) }, uView: this.uView, uFrame: this.uFrame, uTurn: { value: 1.2 } };
    const mat = (name: string, vertexShader: string, fragmentShader: string) => new THREE.ShaderMaterial({ name, glslVersion: THREE.GLSL3, vertexShader, fragmentShader, uniforms: u, side: THREE.DoubleSide, blending: THREE.NoBlending });
    const most = Math.max(...kit.models.map((m) => m.cards)) / 16 + 2; this.leaf = groupGeometry(most); this.wood = stripGeometry(1, Math.max(...kit.models.map((m) => m.tubes + m.ribbons)) + 2);
    for (const [g, m] of [[this.leaf, mat('plant-picture-leaf', LEAF_VERT({ bake: true }), LEAF_BAKE_FRAG)], [this.wood, mat('plant-picture-wood', WOOD_VERT({ strips: 1, bake: true }), WOOD_BAKE_FRAG)]] as const) { const o = new THREE.Mesh(g.geometry, m); o.frustumCulled = false; this.scene.add(o); }
    this.cam.matrixAutoUpdate = false; this.cam.matrixWorldAutoUpdate = false;
    // each pixel of the atlas is the mean of 2 × 2 (brightness, normal, cover) or 4 × 4 (depth, wood, open sky) pixels of the picture taken
    const down = (n: number) => new THREE.RawShaderMaterial({ name: `plant-picture-${n}`, glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, blending: THREE.NoBlending, uniforms: { a: { value: null }, uAt: { value: new THREE.Vector2() } }, vertexShader: 'in vec3 position; void main() { gl_Position = vec4( position.xy, 0.0, 1.0 ); }',
      fragmentShader: `precision highp float; precision highp sampler2D; uniform sampler2D a; uniform vec2 uAt; out vec4 o; void main() { ivec2 p = ivec2( gl_FragCoord.xy - uAt ) * ${n}; vec4 s = vec4( 0.0 ); for ( int j = 0; j < ${n}; j ++ ) for ( int i = 0; i < ${n}; i ++ ) s += texelFetch( a, p + ivec2( i, j ), 0 ); o = s / ${(n * n).toFixed(1)}; }` });
    this.down = [down(2), down(4)]; const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); this.tri = new THREE.Mesh(tri, this.down[0]); this.tri.frustumCulled = false; this.quadScene.add(this.tri);
  }
  /** Lay out the blocks, highest first, in rows, and tell the shaders where they are (tModel, texels 2 and 3). */
  private allocate(scale: number): void {
    this.scale = scale; const M = this.kit.models, d = this.kit.model.image.data as Float32Array, k = 2 * PAD * scale; let x = 0, y = 0, row = 0; const B: Block[] = (this.blocks = M.map((m) => ({ x: 0, y: 0, w: even(m.rb * k), h: even(Math.max(m.hb * 0.5, m.rb) * k), d: even((0.5 * m.hb + m.rb) * Math.SQRT1_2 * k) })));
    for (const b of [...B].sort((p, q) => q.h + q.d - p.h - p.d)) { const w = b.w * 5; if (x + w > WIDE) { x = 0; y += row; row = 0; } b.x = x; b.y = y; x += w; row = Math.max(row, b.h + b.d); } this.high = Math.ceil((y + row) / 8) * 8;
    B.forEach((b, i) => { d[i * 16 + 8] = b.x / WIDE; d[i * 16 + 9] = b.y / this.high; d[i * 16 + 12] = b.w / WIDE; d[i * 16 + 13] = b.h / this.high; d[i * 16 + 14] = b.d / this.high; d[i * 16 + 15] = b.w / this.high; }); this.kit.model.needsUpdate = true;
    this.atlasA?.dispose(); this.atlasB?.dispose(); const rt = (n: number, name: string) => { const t = new THREE.WebGLRenderTarget(WIDE / n, this.high / n, { depthBuffer: false, type: THREE.UnsignedByteType, format: THREE.RGBAFormat, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false, colorSpace: THREE.NoColorSpace }); t.texture.name = name; t.texture.anisotropy = 1; return t; };
    this.atlasA = rt(1, 'plant-pictures'); this.atlasB = rt(2, 'plant-depths'); this.uA.value = this.atlasA.texture; this.uB.value = this.atlasB.texture;
  }
  /** Ask for new pictures of everything. They are taken a few per frame. */
  refresh(scale = this.scale): void { if (scale !== this.scale) this.allocate(scale); this.queue = this.kit.models.map((_, i) => i); }
  /** Start the programs of this pass, see GameSystem.compile. */
  compile(): void { const r = this.renderer, t = new THREE.WebGLRenderTarget(4, 4, { count: 2 }); startPass(r, t, this.scene, this.cam); t.dispose(); [this.atlasA!, this.atlasB!].forEach((A, i) => { this.tri.material = this.down[i]; startPass(r, A, this.quadScene, this.quadCam); }); }
  get pending(): boolean { return this.queue.length > 0; }

  /** Take the pictures of up to n models. */
  step(n = 1): void {
    if (!this.queue.length) return; const r = this.renderer, wind = G.uEmWind.value.z, target = r.getRenderTarget(), auto = r.autoClear, alpha = r.getClearAlpha(); r.getClearColor(this.clear); G.uEmWind.value.z = 0;
    const W2 = 10 * Math.max(...this.blocks.map((b) => b.w)), H2 = 2 * Math.max(...this.blocks.map((b) => b.h + b.d)); this.temp ??= new THREE.WebGLRenderTarget(W2, H2, { count: 2, depthBuffer: true, type: THREE.UnsignedByteType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false }); const T = this.temp; if (T.width !== W2 || T.height !== H2) T.setSize(W2, H2); r.setClearColor(0, 0); r.autoClear = false;
    for (; n > 0 && this.queue.length; n--) {
      const i = this.queue.shift()!, m = this.kit.models[i], b = this.blocks[i], id = this.firstPlant + i; let k = 0; const L = this.leaf, W = this.wood; for (let g = 0; g * 16 < m.cards; g++) L.put(k++, id, m.card0 + g * 16); L.flush(k); k = 0; for (let g = 0; g < m.tubes + m.ribbons; g++) W.put(k++, id, m.wood0 + g * 16); W.flush(k);
      T.viewport.set(0, 0, W2, H2); r.setRenderTarget(T); r.clear();
      for (const v of this.list) {
        const hv = (v.row === 2 ? m.rb : 0.5 * m.hb * Math.cos(v.e) + m.rb * Math.sin(v.e)) * PAD, c = this.cam, far = 60; c.left = -m.rb * PAD; c.right = m.rb * PAD; c.top = hv; c.bottom = -hv; c.near = 1; c.far = 2 * far; c.updateProjectionMatrix();
        c.matrixWorld.makeBasis(v.R, v.U, v.D).setPosition(v.D.x * far, m.hb * 0.5 + v.D.y * far, v.D.z * far); c.matrixWorldInverse.copy(c.matrixWorld).invert(); this.uView.value.copy(v.D); this.uFrame.value.setFromMatrix4(c.matrixWorld);
        T.viewport.set(v.col * b.w * 2, v.row === 1 ? b.h * 2 : 0, b.w * 2, (v.row === 1 ? b.d : v.row === 2 ? b.w : b.h) * 2); r.setRenderTarget(T); r.render(this.scene, c);
      }
      const last = !this.queue.length; [this.atlasA!, this.atlasB!].forEach((A, q) => {
        const z = q + 1, x = b.x / z, y = b.y / z, w = (b.w * 5) / z, h = (b.h + b.d) / z; A.viewport.set(x, y, w, h); A.scissor.set(x, y, w, h); A.scissorTest = true; const D = this.down[q]; D.uniforms.a.value = T.textures[q]; D.uniforms.uAt.value.set(x, y); this.tri.material = D;
        A.texture.generateMipmaps = last; r.setRenderTarget(A); r.render(this.quadScene, this.quadCam); A.texture.generateMipmaps = false;
      });
    }
    r.setRenderTarget(target); r.setClearColor(this.clear, alpha); r.autoClear = auto; G.uEmWind.value.z = wind; if (!this.queue.length) { this.temp.dispose(); this.temp = null; }
  }
}
export type { Pool };
