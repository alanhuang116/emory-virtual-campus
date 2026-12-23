// How fast is this device? Names of graphics cards say little on phones ("Apple GPU", "Mali-G57"), so a small piece of work is timed while the program is still on its way.
// Both numbers are times: how many times slower than the machine this was made on (RTX 4090, Core i9-13900KF).

/** Pixels a millisecond which that machine makes with SHADE, and rounds of `turn` it does. */
const GPU_REF = 8.3e7, CPU_REF = 460, SIDE = 512;

const RISE = '#version 300 es\nout vec2 v; out vec2 w; void main() { vec2 p = vec2( gl_VertexID == 1 ? 3.0 : - 1.0, gl_VertexID == 2 ? 3.0 : - 1.0 ); v = p; w = p * 3.1 + float( gl_InstanceID % 97 ) * 0.137; gl_Position = vec4( p, 0.0, 1.0 ); }';
/** About what a pixel of the campus costs: some reads that depend on each other, light with a power and a root. */
const SHADE = `#version 300 es
precision highp float; in vec2 v; in vec2 w; out vec4 o; uniform sampler2D t;
void main() {
  vec2 p = w; vec4 a = texture( t, p ), b = texture( t, p * 1.7 + a.xy * 0.3 ), c = texture( t, p * 0.41 + b.yz * 0.2 ), d = texture( t, p * 5.3 + c.zx * 0.1 );
  vec3 n = normalize( a.xyz + b.yzx * 0.5 - 0.6 ), l = normalize( vec3( 0.4, 0.8, 0.3 ) + c.xyz * 0.1 ), e = normalize( vec3( v, 1.4 ) ), h = normalize( l + e ); float s = max( dot( n, l ), 0.0 ), g = pow( max( dot( n, h ), 0.0 ), 8.0 + 40.0 * d.x ), f = pow( 1.0 - max( dot( e, h ), 0.0 ), 5.0 );
  vec3 q = mix( a.rgb, d.rgb, smoothstep( 0.3, 0.7, b.a ) ) * ( s + 0.2 * exp( - 2.0 * c.y ) ) + g * ( 0.04 + 0.96 * f ); vec4 r = texture( t, n.xy * 0.5 + 0.5 ), z = texture( t, q.xy ); q += r.rgb * 0.1 * sqrt( z.r + 0.01 ); o = vec4( q / ( q + 0.6 ), 0.5 );
}`;

export interface Speed { /** Times slower than the reference; NaN when it could not be measured. */ gpu: number; cpu: number; /** Name of the graphics card, as far as the browser tells it. */ name: string; /** This browser makes its programs one after the other, with Direct3D's slow compiler (Firefox on Windows): half a minute for the finer qualities. */ single: boolean; ms: number }
const rest = (ms = 0): Promise<void> => new Promise((f) => setTimeout(f, ms));

async function gpu(gl: WebGL2RenderingContext): Promise<number> {
  const make = (kind: number, src: string): WebGLShader => { const s = gl.createShader(kind)!; gl.shaderSource(s, src); gl.compileShader(s); return s; }, p = gl.createProgram()!; gl.attachShader(p, make(gl.VERTEX_SHADER, RISE)); gl.attachShader(p, make(gl.FRAGMENT_SHADER, SHADE)); gl.linkProgram(p);
  const noise = new Uint8Array(256 * 256 * 4); for (let i = 0, x = 1234567; i < noise.length; i++) { x = (Math.imul(x, 1103515245) + 12345) & 0x7fffffff; noise[i] = x >> 16; } const side = gl.getExtension('KHR_parallel_shader_compile'); for (let i = 0; i < 100; i++) { await rest(side ? 12 : 0); if (!side || gl.getProgramParameter(p, side.COMPLETION_STATUS_KHR)) break; } if (!gl.getProgramParameter(p, gl.LINK_STATUS)) return NaN;
  const tex = gl.createTexture(), out = gl.createTexture(), one = new Uint8Array(4); gl.bindTexture(gl.TEXTURE_2D, tex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, 256, 256, 0, gl.RGBA, gl.UNSIGNED_BYTE, noise); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  gl.bindTexture(gl.TEXTURE_2D, out); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, SIDE, SIDE); gl.bindFramebuffer(gl.FRAMEBUFFER, gl.createFramebuffer()); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, out, 0); gl.bindTexture(gl.TEXTURE_2D, tex); gl.useProgram(p); gl.bindVertexArray(gl.createVertexArray()); gl.viewport(0, 0, SIDE, SIDE);
  // All layers in one call, so that a slow processor does not count; and mixed, because the graphics units of phones (and Apple's) leave out whatever a later solid layer covers.
  gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
  const run = (n: number): number => { const t = performance.now(); if (n) gl.drawArraysInstanced(gl.TRIANGLES, 0, 3, n); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, one); return performance.now() - t; };
  // A card at rest runs at a fraction of its speed and needs a moment to wake up: work goes on in pieces of some 10 ms until two of them take the same time.
  run(1); await rest(); const idle = Math.min(run(0), run(0), run(0)), t0 = performance.now(); let n = 1, best = 0, last = 0;
  for (;;) { const t = run(n) - idle, rate = (n * SIDE * SIDE) / Math.max(t, 0.05), all = performance.now() - t0; if (t < 7 && n < 16384 && all < 300) { n = Math.min(16384, n * (t < 1.8 ? 4 : 2)); continue; } best = Math.max(best, rate); if ((all > 110 && rate < last * 1.06) || all > 300) break; last = rate; if (t > 22) n = Math.max(1, n >> 1); await rest(); }
  return GPU_REF / best;
}

/** Numbers and small lists, as a frame of the campus handles them: matrices times points, comparisons, a sort. */
function turn(m: Float32Array, p: Float32Array, list: { d: number; i: number }[]): number {
  let s = 0; for (let i = 0; i < 64; i++) { const x = p[i * 3], y = p[i * 3 + 1], z = p[i * 3 + 2], w = m[3] * x + m[7] * y + m[11] * z + m[15] || 1, a = (m[0] * x + m[4] * y + m[8] * z + m[12]) / w, b = (m[1] * x + m[5] * y + m[9] * z + m[13]) / w; const l = list[i]; l.d = Math.abs(a) < 1 && Math.abs(b) < 1 ? Math.hypot(x, y, z) : 1e3 + i; l.i = i; s += l.d; p[i * 3] = y; p[i * 3 + 1] = z; p[i * 3 + 2] = x; }
  if ((s & 7) === 0) list.sort((a, b) => a.d - b.d); return s;
}
function cpu(): number {
  const m = new Float32Array(16).map((_, i) => Math.sin(i * 1.7) + (i % 5 === 0 ? 1.5 : 0)), p = new Float32Array(192).map((_, i) => Math.cos(i * 2.3) * 9), list = Array.from({ length: 64 }, () => ({ d: 0, i: 0 })); let best = 0, last = 0, sum = 0; const t0 = performance.now();
  // The browser first interprets the function and translates it better and better while it runs, on a slow processor for quite a while: until two pieces go equally fast.
  for (let k = 0; ; k++) { const t = performance.now(); let n = 0, d = 0; do { for (let j = 0; j < 100; j++) sum += turn(m, p, list); n += 100; d = performance.now() - t; } while (d < 6); const rate = n / d; best = Math.max(best, rate); if (k > 3 && (rate < last * 1.05 || t + d - t0 > 160)) break; last = Math.max(last, rate); } return best && sum !== 0.5 ? (CPU_REF / best) * ((globalThis as { __slower?: number }).__slower ?? 1) : NaN; // __slower: tools/laptop.mjs plays a slower machine
}

/** Null when the browser has no WebGL 2. Takes about 0.2 s, in pieces, and leaves nothing behind. */
export async function speed(): Promise<Speed | null> {
  const t = performance.now(), gl = document.createElement('canvas').getContext('webgl2', { powerPreference: 'high-performance', antialias: false, depth: false }); if (!gl || gl.isContextLost()) return null; // Safari without a graphics card gives one that is lost from the beginning
  const e = gl.getExtension('WEBGL_debug_renderer_info'), name = String(gl.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : gl.RENDERER)); const single = !gl.getExtension('KHR_parallel_shader_compile') && /direct3d/i.test(name); let g = NaN; try { g = await gpu(gl); } catch { /* the name has to do */ } gl.getExtension('WEBGL_lose_context')?.loseContext(); return { gpu: g, cpu: cpu(), name, single, ms: performance.now() - t };
}
