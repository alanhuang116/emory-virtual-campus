import { pace } from '../core/pace.ts';
import { EDGE, GRID, metres, type Place } from './pano.ts';

/** Where the lens is and where it looks: world units, radians (0 north, up positive), the vertical angle in degrees. */
export interface Pose { x: number; y: number; z: number; yaw: number; pitch: number; fov: number }
/** Puts the pictures on the screen. Two places can be seen at a time, one through the other, while one walks from the first to the second. */
export interface Painter {
  readonly el: HTMLElement; /** By the graphics system. */ readonly gl: boolean; /** And by WebGL 2, which the living campus needs too. */ readonly two?: boolean; /** Things move past one another when one takes a step. */ readonly deep?: boolean;
  size(w: number, h: number, dpr: number): void;
  /** Resolves once the picture can be drawn; rejects when the browser does not know the format. A finer picture takes the place of a coarser one. */
  put(p: Place, face: number, b: Blob | HTMLCanvasElement): Promise<void>;
  /** How far away things are, so that they move past one another when one takes a step. */ shape(p: Place, far: Uint8Array): void;
  /** `k`: how much one sees of the second place, and `from` where, if not from the same point. */ draw(e: Pose, a: Place, b?: Place | null, k?: number, from?: Pose): void;
  drop(p: Place): void; dispose(): void; /** The page is left for good: the graphics system gets everything back at once. */ leave?(): void;
  /** Draws the front picture of a place and looks at the result: is there anything to be seen? It waits for the graphics card, so it is asked once. Not there: nothing can go wrong. */ works?(p: Place): boolean;
  /** Draws a place as one sees it on the way, and compares. Where that goes wrong twice steps are done without depth from now on. Asked before a step until it is known, when everything of a place is there; what it draws nobody sees, if a picture is drawn right after it (true: that is due). */ rehearse?(p: Place): boolean; /** Points a picture of this place has from side to side. */ width?(p: Place): number;
}

/** The axes of the six pictures before the cube is turned: to the right, up, ahead. X right, Y up, Z back. */
export const AXES = [[[1, 0, 0], [0, 1, 0], [0, 0, -1]], [[0, 0, 1], [0, 1, 0], [1, 0, 0]], [[-1, 0, 0], [0, 1, 0], [0, 0, 1]], [[0, 0, -1], [0, 1, 0], [-1, 0, 0]], [[1, 0, 0], [0, 0, 1], [0, 1, 0]], [[1, 0, 0], [0, 0, -1], [0, -1, 0]]];
const DEG = Math.PI / 180;
export const turned = (v: number[], yaw: number): number[] => { const c = Math.cos(yaw * DEG), s = Math.sin(yaw * DEG); return [v[0] * c - v[2] * s, v[1], v[0] * s + v[2] * c]; };

type V3 = readonly number[];
/** The lens as numbers for the page: where a point falls (`right`, `up`, `ahead` in the lens' own directions), and the matrix that lays a flat piece of the page into the picture as if it lay on the campus. */
export function lens(yaw: number, pitch: number, fov: number, w: number, h: number) {
  const f = h / 2 / Math.tan((fov * DEG) / 2), sy = Math.sin(yaw), cy = Math.cos(yaw), sp = Math.sin(pitch), cp = Math.cos(pitch);
  const right = (v: V3): number => v[0] * cy + v[2] * sy, up = (v: V3): number => -v[0] * sy * sp + v[1] * cp + v[2] * cy * sp, ahead = (v: V3): number => v[0] * sy * cp + v[1] * sp - v[2] * cy * cp;
  const col = (v: V3): string => { const z = ahead(v); return `${(f * right(v) + (w / 2) * z).toFixed(6)},${((h / 2) * z - f * up(v)).toFixed(6)},0,${z.toFixed(9)}`; };
  /** The direction that lies at a point of the page, as yaw and pitch. */
  const away = (px: number, py: number): [yaw: number, pitch: number] => { const x = (px - w / 2) / f, y = (h / 2 - py) / f, vx = sy * cp + cy * x - sy * sp * y, vy = sp + cp * y, vz = -cy * cp + sy * x + cy * sp * y; return [Math.atan2(vx, -vz), Math.atan2(vy, Math.hypot(vx, vz))]; };
  /** `o`: its upper left corner, seen from the eye; `r`, `d`: the way of one point of the page to the right and down. */
  return { f, right, up, ahead, away, lay: (o: V3, r: V3, d: V3): string => `matrix3d(${col(r)},${col(d)},0,0,1,0,${col(o)})` };
}

/** One unit of the relief in metres. The sky, two kilometres away, is then at about seven: with numbers in the thousands Apple's graphics calculated some pixels wrongly (seen in iOS 26). */
const UNIT = 300;
const near = Float32Array.from({ length: 256 }, (_, b) => UNIT / metres(b));
/** The cube the six pictures lie on has 64 x 64 cells on each side. Which corner of the cube each corner of a cell is, and which cells meet there: at an edge of the cube they belong to two or three pictures. */
let grid: { corner: Uint16Array; round: Int32Array } | null = null;
function cells(): NonNullable<typeof grid> {
  if (grid) return grid; const G = GRID, N = G + 1, corner = new Uint16Array(6 * G * G * 4), at = new Uint16Array(N ** 3), round = new Int32Array(6 * G * G * 4 + 32).fill(-1), full = new Uint8Array(6 * G * G + 8); let n = 0, o = 0;
  for (const [r, u, d] of AXES) for (let j = 0; j < G; j++) for (let i = 0; i < G; i++) for (const [x, y] of [[i, j], [i, j + 1], [i + 1, j], [i + 1, j + 1]]) { let k = 0; for (let q = 0; q < 3; q++) k = k * N + (d[q] * G + r[q] * (2 * x - G) + u[q] * (G - 2 * y) + G) / 2; const c = (at[k] ||= ++n) - 1; round[c * 4 + full[c]++] = o >> 2; corner[o++] = c; } return (grid = { corner, round });
}
/**
 * All six pictures as a relief of small tiles, every one at its distance. Tiles of one surface join each other. Where something near stands before something far the relief is torn: joined, the two would be one long smear
 * as soon as one takes a step. Through the gap one sees the picture of the next place. `near`: one divided by the distance, which on every plane, the lawn too, changes evenly from tile to tile.
 */
export function relief(yaw: number, far: Uint8Array | null): Float32Array {
  const G = GRID, C = 6 * G * G, out = new Float32Array(C * 12), v = new Float32Array(C), { corner, round } = cells(); if (!far) v.fill(UNIT / 40);
  else for (let c = 0; c < C; c++) { const w = near[far[c]], x = c % G, y = ((c / G) | 0) % G, u = x && x < G - 1 ? side(near[far[c - 1]], w, near[far[c + 1]]) : w; v[c] = u !== w || !y || y === G - 1 ? u : side(near[far[c - G]], w, near[far[c + G]]); }
  for (let f = 0, c = 0, o = 0; f < 6; f++) {
    const [[rx, ry, rz], [ux, uy, uz], [dx, dy, dz]] = AXES[f].map((q) => turned(q, yaw)); for (let j = 0; j < G; j++) for (let i = 0; i < G; i++, c++) {
      const w = v[c]; for (let q = 0; q < 4; q++) { let e = corner[c * 4 + q] * 4, sum = 0, n = 0; for (const end = e + 4; e < end; e++) { const d = round[e]; if (d < 0) break; const b = v[d]; if (b === w || !torn(b, w)) { sum += b; n++; } } const z = n / sum, x = (2 * (i + (q >> 1))) / G - 1, y = 1 - (2 * (j + (q & 1))) / G; out[o++] = (dx + rx * x + ux * y) * z; out[o++] = (dy + ry * x + uy * y) * z; out[o++] = (dz + rz * x + uz * y) * z; }
    }
  } return out;
}
/** Do these two belong to different things? */
const torn = (a: number, b: number): boolean => Math.abs(a - b) > 0.25 * (a > b ? a : b) + 0.025 * UNIT;
/** A tile on the outline of a trunk is a little of both. It goes to the side that it resembles more. */
const side = (a: number, w: number, b: number): number => ((w - a) * (w - b) >= 0 || !torn(a, b) ? w : Math.abs(w - a) < Math.abs(w - b) ? a : b);

/** Two small programs, each as a pair for the corners and for the pixels. `P`: as exact as this graphics system can be in a pixel. */
type Pair = readonly [vertex: string, pixel: string];
const K = (0.5 / EDGE).toFixed(8), VIEW = 'uniform highp mat4 m; uniform highp vec3 a, b, c; ';
/** Seen from the point where they were taken the six pictures are a plain cube, drawn as every page draws one: nothing has to be worked out for a pixel, so nothing can go wrong there. This is all that somebody sees who stands. */
const STAND: Pair = [`attribute vec2 p; ${VIEW}varying highp vec2 q; void main() { q = vec2( p.x, - p.y ) * ${K} + 0.5; gl_Position = m * vec4( c + a * p.x + b * p.y, 1.0 ); }`, 'varying P vec2 q; vec3 look() { return texture2D( t, q, - 0.4 ).rgb; }'];
/** On the way to the next place a picture is thrown onto the relief from where it was taken. Which size of it fits follows from how large it is on the screen: left to itself the graphics system compares neighbouring pixels, and one bad number among them gives the coarsest size there is. */
const WALK: Pair = [`attribute vec3 p; ${VIEW}uniform highp vec3 o; varying highp vec4 q; void main() { gl_Position = m * vec4( p + o, 1.0 ); q = vec4( dot( p, a ) * ${K}, dot( p, b ) * - ${K}, dot( p, c ), gl_Position.w ); }`, `uniform P float l; varying P vec4 q; vec3 look() { return LOD( t, q.xy / q.z + 0.5, clamp( l + 1.5 * log2( q.w / q.z ) - 0.4, 0.0, 3.0 ) ).rgb; }`];
/** What both do with the colour: the corners darken as in the living campus (post.ts), and a grain too fine to be seen keeps the sky free of steps. */
const REST = ' void main() { P vec2 s = gl_FragCoord.xy / g.xy - 0.5; P float n = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) ); OUT = vec4( look() * ( 1.0 - 0.075 * smoothstep( 0.12, 0.75, dot( s, s ) * 1.6 ) ) + ( n - 0.5 ) / 255.0, g.z ); }';
const COMMON = 'precision P float; uniform mediump sampler2D t; uniform P vec3 g; ';
/** The same words in the language of WebGL 2 and of its forerunner; there one may choose the size of a picture only with an extension. */
const speak = (two: boolean, lod: boolean): Pair => two ? ['#version 300 es\n#define attribute in\n#define varying out\n', '#version 300 es\n#define varying in\n#define texture2D texture\n#define LOD textureLod\n#define P highp\nout highp vec4 OUT;\n']
  : ['', `${lod ? '#extension GL_EXT_shader_texture_lod : enable\n#define LOD texture2DLodEXT' : '#define LOD( t, q, l ) texture2D( t, q, - 0.4 )'}\n#ifdef GL_FRAGMENT_PRECISION_HIGH\n#define P highp\n#else\n#define P mediump\n#endif\n#define OUT gl_FragColor\n`];

interface Program { p: WebGLProgram; at: Record<string, WebGLUniformLocation | null> }
interface Shown { tex: (WebGLTexture | null)[]; wide: number[]; /** Its relief, once somebody sets out. */ buf: WebGLBuffer | null; axes: number[][][] }
class Glass implements Painter {
  readonly el = document.createElement('canvas'); readonly gl = true; readonly two: boolean; private g: WebGLRenderingContext; private lod: boolean; private stand: Program; private walk: Program | null | undefined; /** How often it has been looked at whether steps with depth look right, and whether the last look was a bad one. */ private tried = 0; private doubt = false; private all = new Map<Place, Shown>(); private m = new Float32Array(16); private fine = 0; private quad: WebGLBuffer | null; private index: WebGLBuffer | null = null; private most: number; /** Pixels of a picture for one of the screen would be its width divided by this. */ private unit = 1; private gone = false;
  constructor() {
    const o: WebGLContextAttributes = { alpha: false, antialias: false, depth: true, stencil: false, powerPreference: 'default' }, g = (this.el.getContext('webgl2', o) ?? this.el.getContext('webgl', o)) as WebGLRenderingContext | null; if (!g || g.isContextLost()) throw new Error('no WebGL'); this.g = g;
    this.two = 'texImage3D' in g; this.lod = !this.two && !!g.getExtension('EXT_shader_texture_lod'); this.stand = this.program(STAND); g.enableVertexAttribArray(0); g.enable(g.DEPTH_TEST); g.blendFunc(g.SRC_ALPHA, g.ONE_MINUS_SRC_ALPHA); g.pixelStorei(g.UNPACK_COLORSPACE_CONVERSION_WEBGL, g.NONE); g.clearColor(0.05, 0.14, 0.25, 1);
    const x = g.getExtension('EXT_texture_filter_anisotropic'); if (x) this.fine = Math.min(4, g.getParameter(x.MAX_TEXTURE_MAX_ANISOTROPY_EXT) as number); this.most = g.getParameter(g.MAX_TEXTURE_SIZE) as number; // asked for once: every question waits for the graphics card, which has the campus to build
    this.quad = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, this.quad); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, 1, -1, -1, 1, 1, 1, -1]), g.STATIC_DRAW);
    this.el.addEventListener('webglcontextlost', () => this.left()); // it is not asked to come back: whatever was made for the old one is void in the new one, and the picture stays black
  }
  /** The graphics system was taken away from the page. */ lost: (() => void) | null = null;
  private left(): void { if (!this.gone) { this.gone = true; this.lost?.(); } }
  leave(): void { this.gone = true; this.g.getExtension('WEBGL_lose_context')?.loseContext(); }
  private program([vertex, pixel]: Pair): Program {
    const g = this.g, p = g.createProgram()!, [v, f] = speak(this.two, this.lod); for (const [k, s] of [[g.VERTEX_SHADER, v + vertex], [g.FRAGMENT_SHADER, f + COMMON + pixel + REST]] as const) { const q = g.createShader(k)!; g.shaderSource(q, s); g.compileShader(q); g.attachShader(p, q); }
    g.bindAttribLocation(p, 0, 'p'); g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS)) throw new Error(`WebGL: ${g.getProgramInfoLog(p)}`); const at: Program['at'] = {}; for (const n of ['m', 'a', 'b', 'c', 'g', 'o', 'l']) at[n] = g.getUniformLocation(p, n); return { p, at };
  }
  /** What steps need, made ready with the first distances. Without it one place simply fades into the next. */
  private ready(): Program | null {
    if (this.walk !== undefined) return this.walk; try { this.walk = this.program(WALK); } catch (e) { console.info('steps without depth:', (e as Error).message); return (this.walk = null); }
    const g = this.g, G = GRID, ids = new Uint16Array(G * G * 6); for (let v = 0, q = 0; q < ids.length; v += 4) for (const d of [0, 1, 2, 2, 1, 3]) ids[q++] = v + d; /* one picture; the others have the same tiles */
    this.index = g.createBuffer(); g.bindBuffer(g.ELEMENT_ARRAY_BUFFER, this.index); g.bufferData(g.ELEMENT_ARRAY_BUFFER, ids, g.STATIC_DRAW); return this.walk;
  }
  size(w: number, h: number, dpr: number): void { const k = Math.min(dpr, 2, 1700 / h, 3000 / w), a = Math.max(1, Math.round(w * k)), b = Math.max(1, Math.round(h * k)); if (this.el.width !== a || this.el.height !== b) { this.el.width = a; this.el.height = b; } }
  private of(p: Place): Shown { let s = this.all.get(p); if (!s) { s = { tex: [], wide: [], buf: null, axes: AXES.map((a) => a.map((v) => turned(v, p.yaw))) }; this.all.set(p, s); } return s; }
  shape(p: Place, far: Uint8Array | null): void { const g = this.g; if (this.gone) return; const s = this.of(p); if (!this.ready()) return; g.bindBuffer(g.ARRAY_BUFFER, (s.buf ??= g.createBuffer())); g.bufferData(g.ARRAY_BUFFER, relief(p.yaw, far), g.STATIC_DRAW); }
  async put(p: Place, face: number, b: Blob | HTMLCanvasElement): Promise<void> {
    const s = this.of(p), g = this.g, i = b instanceof Blob ? await decode(b) : b; await pace(); if (this.gone || this.all.get(p) !== s || (s.wide[face] ?? 0) > i.width || i.width > this.most) { close(i); return; } // he has gone on, or something finer is there already
    const t = s.tex[face] ?? g.createTexture(), T = g.TEXTURE_2D, sizes = this.two || !(i.width & (i.width - 1)); /* the older WebGL makes smaller ones only of 512, 1024 … */ s.tex[face] = t; s.wide[face] = i.width; g.bindTexture(T, t); if (this.two) g.texParameteri(T, 0x813d, 3); /* the three next smaller sizes are enough for the smallest screen (TEXTURE_MAX_LEVEL) */ g.texImage2D(T, 0, g.RGB, g.RGB, g.UNSIGNED_BYTE, i); if (sizes) g.generateMipmap(T); close(i);
    g.texParameteri(T, g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE); g.texParameteri(T, g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE); g.texParameteri(T, g.TEXTURE_MIN_FILTER, sizes ? g.LINEAR_MIPMAP_LINEAR : g.LINEAR); if (this.fine) g.texParameterf(T, 0x84fe, this.fine);
  }
  draw(e: Pose, a: Place, b: Place | null = null, k = 0, from: Pose = e): void {
    const g = this.g; if (!this.gone && g.isContextLost()) this.left(); if (this.gone) return; const still = !b && this.still(e, a), w = this.el.width, h = this.el.height, m = this.m, f = 1 / Math.tan((e.fov * DEG) / 2), sy = Math.sin(e.yaw), cy = Math.cos(e.yaw), sp = Math.sin(e.pitch), cp = Math.cos(e.pitch), n = (still ? 0.15 : 1.3) / UNIT /* whoever one walks through would fill the whole picture */, d = 4000 / UNIT, x = (f * h) / w, A = (d + n) / (n - d), B = (2 * d * n) / (n - d);
    // rows: right, up, back of the lens, then the usual perspective
    m[0] = x * cy; m[4] = 0; m[8] = x * sy; m[1] = f * -sy * sp; m[5] = f * cp; m[9] = f * cy * sp; const bx = -sy * cp, by = -sp, bz = cy * cp; m[2] = A * bx; m[6] = A * by; m[10] = A * bz; m[14] = B; m[3] = -bx; m[7] = -by; m[11] = -bz; m[12] = m[13] = m[15] = 0;
    this.unit = h * f * EDGE; g.viewport(0, 0, w, h); g.disable(g.BLEND); g.depthFunc(g.LESS); g.clear(g.COLOR_BUFFER_BIT | g.DEPTH_BUFFER_BIT); if (still) { this.one(e, a, 1); return; }
    // On the way. The first place stands before the second one and fades away, so that one sees the second one through its gaps at once; what both do not know shows the first one as it was. What is in front is marked first, or one would see the far side of it through the near one.
    g.disable(g.DEPTH_TEST); this.one(a, a, 1); g.enable(g.DEPTH_TEST); if (b) this.one(from, b, 1); if (k >= 1) return; g.clear(g.DEPTH_BUFFER_BIT); if (k > 0) { g.colorMask(false, false, false, false); this.one(e, a, 1); g.colorMask(true, true, true, true); g.depthFunc(g.LEQUAL); g.enable(g.BLEND); } this.one(e, a, 1 - k);
  }
  private still(e: { x: number; y: number; z: number }, p: Place): boolean { return Math.abs(p.x - e.x) + Math.abs(p.y - e.y) + Math.abs(p.z - e.z) <= 0.002; }
  private one(e: { x: number; y: number; z: number }, p: Place, k: number): void {
    const s = this.all.get(p), g = this.g; if (!s) return; const x = p.x - e.x, y = p.y - e.y, z = p.z - e.z, off = !this.still(e, p) && this.ready(); if (off && !s.buf) this.shape(p, null);
    const { p: prog, at } = off || this.stand; g.useProgram(prog); g.bindBuffer(g.ARRAY_BUFFER, off ? s.buf : this.quad); if (!off) g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0); g.uniformMatrix4fv(at.m, false, this.m); g.uniform3f(at.g, this.el.width, this.el.height, k); if (off) g.uniform3f(at.o, x / UNIT, y / UNIT, z / UNIT);
    for (let i = 0; i < 6; i++) { const t = s.tex[i]; if (!t) continue; g.bindTexture(g.TEXTURE_2D, t); const [r, u, d] = s.axes[i]; g.uniform3fv(at.a, r); g.uniform3fv(at.b, u); g.uniform3fv(at.c, d); if (!off) g.drawArrays(g.TRIANGLE_STRIP, 0, 4); else { g.uniform1f(at.l, Math.log2(s.wide[i] / this.unit)); g.vertexAttribPointer(0, 3, g.FLOAT, false, 0, i * GRID * GRID * 48); g.drawElements(g.TRIANGLES, GRID * GRID * 6, g.UNSIGNED_SHORT, 0); } }
  }
  /** Every place has something light and something dark in it. */
  works(p: Place): boolean {
    this.draw({ x: p.x, y: p.y, z: p.z, yaw: p.yaw * DEG, pitch: 0, fov: 60 }, p); if (this.gone) return false; const g = this.g, w = this.el.width, px = new Uint8Array(w * 4); let lo = 255, hi = 0;
    for (const y of [0.3, 0.5, 0.7]) { g.readPixels(0, Math.floor(this.el.height * y), w, 1, g.RGBA, g.UNSIGNED_BYTE, px); for (let i = 1; i < px.length; i += 4) { lo = Math.min(lo, px[i]); hi = Math.max(hi, px[i]); } } return hi - lo > 12 && !g.isContextLost();
  }
  get deep(): boolean { return this.walk !== null && !this.doubt; }
  /** From a finger's breadth beside the place it must look the same as from the place itself. In iOS 26 the way far things are drawn once was full of noise, then empty. A first drawing may get lost there as well, so a bad look only makes this one step a fade, and the next step looks again. */
  rehearse(p: Place): boolean {
    const s = this.all.get(p), g = this.g; if (this.tried > 1 || this.gone || !this.walk || !s?.buf || [0, 1, 2, 3].some((f) => !s.tex[f])) return false; const w = this.el.width, rows = (x: number): Uint8Array[] => { this.draw({ x: p.x + x, y: p.y, z: p.z, yaw: p.yaw * DEG, pitch: 0, fov: 60 }, p); return [0.35, 0.55, 0.8].map((y) => { const b = new Uint8Array(w * 4); g.readPixels(0, Math.floor(this.el.height * y), w, 1, g.RGBA, g.UNSIGNED_BYTE, b); return b; }); };
    const a = rows(0), b = rows(0.01); let sum = 0; a.forEach((l, r) => l.forEach((v, i) => { sum += Math.abs(v - b[r][i]); })); const off = sum / (w * 9); this.doubt = !this.gone && off > 9; this.tried = this.doubt ? this.tried + 1 : 2; if (this.doubt && this.tried > 1) { this.walk = null; console.info(`steps without depth: on the way everything looks different here (${off.toFixed(0)} of 255)`); } return true;
  }
  width(p: Place): number { return this.all.get(p)?.wide[0] ?? 0; }
  drop(p: Place): void { const s = this.all.get(p); if (!s) return; for (const t of s.tex) if (t) this.g.deleteTexture(t); this.g.deleteBuffer(s.buf); this.all.delete(p); }
  /** One thing in each frame: this is the moment of his first steps on the living campus. Taking the whole system back at once (WEBGL_lose_context) would make them wait for the graphics card, up to 0.4 s. Whoever has held this forgets it, then the browser takes the rest back. */
  dispose(): void { this.gone = true; const g = this.g, l = [...this.all.values()].flatMap((s) => [...s.tex.map((t) => () => g.deleteTexture(t ?? null)), () => g.deleteBuffer(s.buf)]), next = (): void => { const f = l.shift(); if (f) { f(); requestAnimationFrame(next); } else this.el.width = this.el.height = 1; }; this.all.clear(); next(); }
}

async function decode(b: Blob): Promise<ImageBitmap | HTMLImageElement> {
  if (typeof createImageBitmap === 'function') { try { return await createImageBitmap(b, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); } catch { /* an older browser does not know the wishes */ } try { return await createImageBitmap(b); } catch { /* or it needs the way through an image */ } }
  return await load(new Image(), b);
}
/** Unpacked before it is shown, so that nothing stutters. The browser may keep one waiting for ever when its graphics system has just gone: then it is shown as it is. */
const unpacked = (i: HTMLImageElement): Promise<unknown> => Promise.race([Promise.resolve(i.decode?.()).catch(() => undefined), new Promise((f) => setTimeout(f, 500))]);
async function load(i: HTMLImageElement, b: Blob): Promise<HTMLImageElement> { const u = URL.createObjectURL(b); try { await new Promise((ok, no) => { i.onload = ok; i.onerror = () => no(new Error('unknown picture format')); i.src = u; }); await unpacked(i); return i; } finally { if (!i.isConnected) setTimeout(() => URL.revokeObjectURL(u), 1000); } }
const close = (i: ImageBitmap | HTMLImageElement | HTMLCanvasElement): void => { if ('close' in i) i.close(); };

interface Tile { el: HTMLElement; /** Its corner, the way to its right and the way down, before the cube is turned. */ o: number[]; r: number[]; d: number[]; on: boolean }
interface Six { el: HTMLElement; tile: (Tile[] | null)[]; wide: number[]; src: (string | null)[] }
/**
 * Without WebGL: the six pictures stand around the visitor by the browser's own means. One place fades into the next, nothing moves past anything.
 * Every picture is cut into sixteen tiles, and each tile is put on the screen by a matrix of its own. The browser could do both by itself (perspective, preserve-3d), but one without a graphics card then loses pieces of the picture,
 * and that is the usual reason for being without WebGL.
 */
class Box implements Painter {
  readonly el = document.createElement('div'); readonly gl = false; private all = new Map<Place, Six>(); private w = 1; private h = 1; /** Side of a picture on the page: as many points as it has pixels, more would only cost memory. */ private W: number;
  constructor(pixels: number) { this.W = Math.round(pixels / Math.max(1, Math.min(3, devicePixelRatio || 1))); this.el.className = 'vw-box'; this.el.style.overflow = 'hidden'; }
  size(w: number, h: number): void { this.w = w; this.h = h; }
  shape(): void { /* a box has no depth */ }
  async put(p: Place, face: number, b: Blob | HTMLCanvasElement): Promise<void> {
    const s = this.of(p), url = b instanceof Blob ? URL.createObjectURL(b) : b.toDataURL('image/jpeg', 0.9), i = new Image(); try { await new Promise((ok, no) => { i.onload = ok; i.onerror = () => no(new Error('unknown picture format')); i.src = url; }); await unpacked(i); } catch (e) { URL.revokeObjectURL(url); throw e; }
    if (this.all.get(p) !== s || (s.wide[face] ?? 0) >= i.naturalWidth) { URL.revokeObjectURL(url); return; } s.wide[face] = i.naturalWidth; const old = s.src[face]; s.src[face] = url;
    for (const t of (s.tile[face] ??= this.tiles(s.el, face))) t.el.style.backgroundImage = `url(${url})`; if (old) setTimeout(() => URL.revokeObjectURL(old), 1000);
  }
  /** Each piece overlaps the next by a point, or the background would shine through. */
  private tiles(box: HTMLElement, face: number): Tile[] {
    const W = this.W, n = 4, t = W / n, D = W / 2 / EDGE, [r, u, d] = AXES[face], l: Tile[] = [];
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const el = document.createElement('div'), a = (x * t - W / 2) / D, b = (W / 2 - y * t) / D; el.style.cssText = `position:absolute;left:0;top:0;width:${t + (x < n - 1 ? 1 : 0)}px;height:${t + (y < n - 1 ? 1 : 0)}px;transform-origin:0 0;visibility:hidden;will-change:transform;background:${-x * t}px ${-y * t}px/${W}px ${W}px no-repeat`;
      box.append(el); l.push({ el, o: [0, 1, 2].map((q) => d[q] + r[q] * a + u[q] * b), r: r.map((v) => v / D), d: u.map((v) => -v / D), on: false });
    }
    return l;
  }
  private of(p: Place): Six { let s = this.all.get(p); if (!s) { const el = document.createElement('div'); el.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%;overflow:hidden'; s = { el, tile: [], wide: [], src: [] }; this.el.append(el); this.all.set(p, s); } return s; }
  draw(e: Pose, a: Place, b: Place | null = null, k = 0): void {
    for (const [p, s] of this.all) { const on = p === a ? 1 : p === b ? k : 0; s.el.style.visibility = on > 0 ? '' : 'hidden'; s.el.style.opacity = String(on); s.el.style.zIndex = p === b ? '1' : '0'; if (on > 0) this.one(e, p, s); else for (const l of s.tile) for (const t of l ?? []) if (t.on) { t.on = false; t.el.style.visibility = 'hidden'; } }
  }
  private one(e: Pose, p: Place, s: Six): void {
    const { w, h } = this, { f, right, up, ahead, lay } = lens(e.yaw - p.yaw * DEG, e.pitch, e.fov, w, h), tx = w / 2 / f, ty = h / 2 / f, W = this.W / 4 + 1;
    for (const l of s.tile) for (const t of l ?? []) {
      const [ox, oy, oz] = [right(t.o), up(t.o), ahead(t.o)], [rx, ry, rz] = [right(t.r), up(t.r), ahead(t.r)], [dx, dy, dz] = [right(t.d), up(t.d), ahead(t.d)]; let out = 31; // is it beyond one side of the screen with all its corners?
      for (let q = 0; q < 4; q++) { const i = q & 1 ? W : 0, j = q & 2 ? W : 0, x = ox + rx * i + dx * j, v = oy + ry * i + dy * j, z = oz + rz * i + dz * j; out &= (x > z * tx ? 1 : 0) | (x < -z * tx ? 2 : 0) | (v > z * ty ? 4 : 0) | (v < -z * ty ? 8 : 0) | (z < 1e-3 ? 16 : 0); }
      if (t.on !== !out) { t.on = !out; t.el.style.visibility = out ? 'hidden' : 'inherit'; } if (!out) t.el.style.transform = lay(t.o, t.r, t.d);
    }
  }
  drop(p: Place): void { const s = this.all.get(p); if (!s) return; s.el.remove(); for (const u of s.src) if (u) URL.revokeObjectURL(u); this.all.delete(p); }
  dispose(): void { for (const p of [...this.all.keys()]) this.drop(p); }
}

/** So many pixels on each side has a picture that the browser's own means put on this screen. */
export const sharp = (): number => (matchMedia('(pointer: coarse)').matches ? 1024 : 2048);
/** The best this browser can do. `lost` is called when it takes that back. `plain`: by the browser's own means at once, and how many pixels its pictures have. */
export function painter(lost: () => void, plain: boolean | number = false): Painter { if (!plain) try { const g = new Glass(); g.lost = lost; return g; } catch (e) { console.info('pictures without WebGL:', (e as Error).message); } return new Box(Number(plain) > 1 ? Number(plain) : 1024); }
