let known: 'gpu' | 'software' | 'none' | null = null;
/**
 * What draws the picture: a graphics unit, the processor in its place, or nothing that can do WebGL 2. Asked once; the canvas that is needed for it is given back at once.
 * Without a graphics unit the campus still runs, only slowly, so the start page says in a sentence how to change that.
 */
export function graphics(): 'gpu' | 'software' | 'none' {
  if (known) return known;
  try {
    const gl = document.createElement('canvas').getContext('webgl2'); if (!gl) return (known = 'none');
    const x = gl.getExtension('WEBGL_debug_renderer_info'), name = `${x ? gl.getParameter(x.UNMASKED_RENDERER_WEBGL) : ''} ${gl.getParameter(gl.RENDERER)}`; gl.getExtension('WEBGL_lose_context')?.loseContext();
    return (known = /swiftshader|llvmpipe|softpipe|software|basic render/i.test(name) ? 'software' : 'gpu');
  } catch { return (known = 'none'); }
}
