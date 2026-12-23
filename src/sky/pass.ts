import * as THREE from 'three';

/** Full-screen passes into 2D, cube (face/mip) and 3D (slice) targets, without disturbing the caller's renderer state. */
const TRI = new THREE.BufferGeometry();
TRI.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));

export type Uniforms = Record<string, THREE.IUniform>;

export function passMaterial(name: string, frag: string, uniforms: Uniforms, extra: Partial<THREE.ShaderMaterialParameters> = {}): THREE.RawShaderMaterial {
  return new THREE.RawShaderMaterial({
    name, glslVersion: THREE.GLSL3, uniforms, depthTest: false, depthWrite: false, blending: THREE.NoBlending,
    vertexShader: 'in vec3 position; void main() { gl_Position = vec4( position.xy, 0.0, 1.0 ); }',
    fragmentShader: `precision highp float; precision highp int; precision highp sampler2D; precision highp sampler3D; precision highp samplerCube;\nout vec4 outColor;\n${frag}`,
    ...extra,
  });
}

/** Constant-alpha blend: target = mix( target, new, k ). Used to ease new light into textures that materials are already reading. */
export function easeBlend(m: THREE.Material): void {
  m.blending = THREE.CustomBlending; m.blendEquation = THREE.AddEquation; m.blendSrc = THREE.ConstantAlphaFactor; m.blendDst = THREE.OneMinusConstantAlphaFactor;
  m.blendSrcAlpha = THREE.ConstantAlphaFactor; m.blendDstAlpha = THREE.OneMinusConstantAlphaFactor; m.blendAlpha = 1; m.transparent = true;
}

/** Compile and link in the background (KHR_parallel_shader_compile); the main thread stays free. Resolves when all programs are ready to draw. */
export async function compileAhead(renderer: THREE.WebGLRenderer, materials: THREE.Material[]): Promise<void> {
  const scene = new THREE.Scene(); for (const m of materials) scene.add(new THREE.Mesh(TRI, m)); await renderer.compileAsync(scene, new THREE.Camera());
}

export class Passes {
  private mesh = new THREE.Mesh(TRI); private cam = new THREE.Camera(); private color = new THREE.Color(); private grey = new THREE.Color();
  constructor(readonly renderer: THREE.WebGLRenderer) { this.mesh.frustumCulled = false; this.mesh.matrixAutoUpdate = false; }

  /** `rect` limits drawing to a sub-rectangle in texels; the shader sees the same gl_FragCoord as in a full draw. */
  draw(mat: THREE.Material, target: THREE.WebGLRenderTarget | null, face = 0, mip = 0, rect?: readonly [number, number, number, number]): void {
    const r = this.renderer, auto = r.autoClear, prev = r.getRenderTarget(), pf = r.getActiveCubeFace(), pm = r.getActiveMipmapLevel();
    r.autoClear = false; this.mesh.material = mat;
    if (target) {
      const w = Math.max(1, target.width >> mip), h = Math.max(1, target.height >> mip);
      target.viewport.set(0, 0, w, h); target.scissorTest = !!rect; if (rect) target.scissor.set(rect[0], rect[1], rect[2], rect[3]);
    }
    r.setRenderTarget(target, face, mip); r.render(this.mesh, this.cam);
    if (target) { target.viewport.set(0, 0, target.width, target.height); target.scissorTest = false; }
    r.setRenderTarget(prev, pf, pm); r.autoClear = auto;
  }
  /** Fills a target with one brightness. */
  clear(target: THREE.WebGLRenderTarget, grey: number, alpha: number): void {
    const r = this.renderer, was = r.getRenderTarget(), face = r.getActiveCubeFace(), mip = r.getActiveMipmapLevel(), a = r.getClearAlpha(); r.getClearColor(this.color); r.setRenderTarget(target); r.setClearColor(this.grey.setRGB(grey, grey, grey), alpha); r.clear(true, false, false); r.setClearColor(this.color, a); r.setRenderTarget(was, face, mip);
  }
  /** One step of a chain: fills the corner w x h of a target (null: the screen) and leaves that target set. What was in it is forgotten first, so that phones do not fetch it from memory, unless the pass is `added` to it. */
  next(mat: THREE.Material, target: THREE.WebGLRenderTarget | null, w = 1, h = 1, added = false): void {
    const r = this.renderer, auto = r.autoClear; r.autoClear = false; this.mesh.material = mat; if (target) { target.scissorTest = false; target.viewport.set(0, 0, Math.ceil(w), Math.ceil(h)); }
    r.setRenderTarget(target); if (target && !added) { const gl = r.getContext() as WebGL2RenderingContext; gl.invalidateFramebuffer(gl.FRAMEBUFFER, COLOR); } r.render(this.mesh, this.cam); r.autoClear = auto;
  }
}
const COLOR = [0x8ce0]; // COLOR_ATTACHMENT0

/** Takes the colour away from a target of which only the depth is wanted. three.js always adds one: memory, and on a phone also the way to it and back with every drawing. */
export function depthOnly(r: THREE.WebGLRenderer, t: THREE.WebGLRenderTarget): THREE.WebGLRenderTarget {
  const gl = r.getContext() as WebGL2RenderingContext, was = r.getRenderTarget(), face = r.getActiveCubeFace(), mip = r.getActiveMipmapLevel(); r.setRenderTarget(t); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, null, 0);
  gl.deleteTexture((r.properties.get(t.texture) as { __webglTexture: WebGLTexture }).__webglTexture); r.setRenderTarget(was, face, mip); return t;
}

export function colorTarget(w: number, h: number, o: THREE.RenderTargetOptions = {}): THREE.WebGLRenderTarget {
  return new THREE.WebGLRenderTarget(w, h, {
    type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false,
    depthBuffer: false, stencilBuffer: false, colorSpace: THREE.NoColorSpace, ...o,
  });
}
