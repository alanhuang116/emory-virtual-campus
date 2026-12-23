import * as THREE from 'three';

// What the graphics card holds need not lie in the page's memory a second time. On a phone these copies decide whether the page survives.
// After a lost graphics context the whole page starts again (src/core/engine.ts), so nothing here is ever needed twice.

type Level = { data: ArrayBufferView | null; width: number; height: number };

/** Lets go of a picture's own data. Only for pictures that are on the card and that nobody reads, fills up or sends again. */
export function drop(t: THREE.Texture): void {
  const levels = t.mipmaps as unknown as Level[] | undefined, image = t.source.data as (Level & { close?: () => void }) | null; if (levels) for (const l of levels) l.data = null;
  if (typeof ImageBitmap !== 'undefined' && image instanceof ImageBitmap) { const { width, height } = image; t.source.data = { width, height, data: null }; image.close(); } else if (image && 'data' in image) image.data = null;
}
/** The same, as soon as the card has the picture. */
export function slim<T extends THREE.Texture>(t: T): T { t.onUpdate = () => { t.onUpdate = null; drop(t); }; return t; }
/** Vertices and indices that never change: gone from memory once they are on the card. Whoever needs its box or sphere works them out before. */
export function slimGeometry<T extends THREE.BufferGeometry>(g: T): T {
  for (const a of [g.index, ...Object.values(g.attributes)] as THREE.BufferAttribute[]) a?.onUpload?.(function (this: THREE.BufferAttribute) { this.array = new (this.array.constructor as new (n: number) => THREE.TypedArray)(0); }); return g; // empty, not null: three.js still asks for its kind
}
/** Sets how sharp a picture stays at a flat angle. `needsUpdate` would send all of it to the card again. */
export function setAnisotropy(r: THREE.WebGLRenderer, t: THREE.Texture, n: number): void {
  if (t.anisotropy === n) return; t.anisotropy = n; const on = (r.properties.get(t) as { __webglTexture?: WebGLTexture }).__webglTexture, e = r.extensions.get('EXT_texture_filter_anisotropic') as EXT_texture_filter_anisotropic | null; if (!on || !e) return;
  const gl = r.getContext() as WebGL2RenderingContext, x = t as unknown as Record<string, boolean>, kind = x.isCompressedArrayTexture || x.isDataArrayTexture ? gl.TEXTURE_2D_ARRAY : x.isData3DTexture ? gl.TEXTURE_3D : gl.TEXTURE_2D;
  r.state.bindTexture(kind, on); gl.texParameterf(kind, e.TEXTURE_MAX_ANISOTROPY_EXT, Math.max(1, Math.min(n, r.capabilities.getMaxAnisotropy())));
}
