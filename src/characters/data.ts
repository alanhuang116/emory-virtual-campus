import * as THREE from 'three';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { retry } from '../core/line.ts'; import type { AssetLoader } from '../core/types.ts';
import { fingers } from './fingers.ts';

/** File formats of public/assets/characters (written by tools/characters). */

export type Gender = 'm' | 'f';
export interface Tint { mean: [number, number, number]; lum: number; stored?: number }
export interface Outfit { top?: string; bottom?: string; shoes?: string; hair?: string; accent?: string; bag?: string }
export interface PersonInfo {
  id: string; gender: Gender; role: 'student' | 'faculty' | 'staff' | 'visitor'; /** Of whoever a visitor can be. */ label?: { en: string; zh: string };
  /** For which air these clothes are, see clothes.ts. */ wear?: ('warm' | 'mild' | 'cool' | 'cold')[]; /** The same person in other clothes: whose face it is; and a number for each face, the same in all their clothes. */ of?: string; face: number;
  /** Made for the rain; worn for nothing else than this; what one can play or practise in them. */ rain?: boolean; only?: 'rain' | 'sport'; sport?: string[];
  outfits: Outfit[]; tints: Record<string, Tint>; hair: boolean; bags: string[]; player: boolean; /** Where they work, if it is not everywhere. */ zone?: string; /** Vertices and indices of the light and of the distant mesh. */ mesh: [number, number]; far: [number, number]; /** Sizes of the distant, the light and the near files. */ farBytes: number; bytes: number; nearBytes: number;
  /** Range of body height scale. */
  height: [number, number]; pace: number; runner?: boolean; /** A skirt or long tunic: not cross-legged on the grass. */ skirt?: boolean;
}
export interface PeopleManifest { people: PersonInfo[]; /** Colours of the pictures of what is carried. */ bags: Record<'backpack' | 'kit', Record<string, Tint>>; /** Most vertices and indices in any near file, and most vertices that move with a face. */ near: [number, number, number] }
/** Files per person: a distant body (levels 2 and 3), a light one for some metres away (level 1), the fine one (levels 0 and 1, its mesh in a file of its own) for somebody who stands close and for the visitor's own figure. */
export type FileSet = '.far' | '' | '.near';
/** [first index, index count] per level of detail; cards are cut-out hair and lashes. */
export interface LodRange { opaque: [number, number]; cards: [number, number] }
export interface MeshData { position: Uint16Array; normal: Int16Array; uv: Uint16Array; joints: Uint8Array; weights: Uint8Array; index: Uint32Array; vertices: number; lods: LodRange[]; parts: Record<string, LodRange[]>; /** First vertex and number of those that show the small picture of a distant body (not its bags). */ far?: [number, number]; /** What the first `vertices` of a fine mesh do in every shape of the face. */ face?: { vertices: number; jaw: number[]; data: Uint8Array } }
export interface PartHead { id: string; vertices: number; indices: number; lods: LodRange[];
  /** Things carried, fitted to this body: bag name → levels of detail. */
  parts?: Record<string, LodRange[]>; far?: [number, number]; /** How many vertices move with the face, and how far each shape turns the jaw (radians). */ face?: { vertices: number; jaw: number[] }; streams: Record<string, number>; tex: Record<string, number>; chunks?: [number, number][] }
export interface PersonHead extends PartHead { gender?: Gender; levels?: number[]; tints: Record<string, Tint> }

/** Tells which files the browser has kept from an earlier visit (public/sw.js): they cost nothing, and without a connection they are all there is. */
export async function kept(assets: AssetLoader): Promise<(path: string) => boolean> {
  try { if (typeof caches === 'undefined' || !(await caches.has('campus'))) return () => false; const l = new Set((await (await caches.open('campus')).keys()).map((r) => r.url)); return (p) => l.has(new URL(assets.url(p), location.href).href); } catch { return () => false; }
}

/** Container: [u32 header length][JSON][chunks]. */
export class Container<H extends { chunks?: [number, number][] }> {
  readonly head: H; private base: number;
  constructor(private buf: ArrayBuffer, private name = 'file') {
    try { const n = new Uint32Array(buf, 0, 1)[0]; this.head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))) as H; this.base = 4 + n; } catch (e) { throw new Error(`${name}: not a container (${buf.byteLength} bytes): ${(e as Error).message}`); }
  }
  chunk(i: number): Uint8Array { const c = this.head.chunks?.[i]; if (!c || this.base + c[0] + c[1] > this.buf.byteLength) throw new Error(`${this.name}: part ${i} is missing (${this.buf.byteLength} bytes)`); return new Uint8Array(this.buf, this.base + c[0], c[1]); }
}

/** Eight shapes, an offset and a change of the normal for each. */
export const FACE_BYTES = 48;
let decoders = false;
/** Unpacks a mesh on a worker, so that somebody arriving never costs a frame. */
export async function decodeMesh(c: Container<PartHead>, /** Whose hands these are, if it is a person seen from near. */ g?: Gender): Promise<MeshData> {
  if (!decoders) { decoders = true; try { MeshoptDecoder.useWorkers(1); } catch { /* without workers it is done here */ } }
  const h = c.head, n = h.vertices, get = (name: string, stride: number, count = n, mode = 'ATTRIBUTES'): Promise<Uint8Array> => MeshoptDecoder.decodeGltfBufferAsync(count, stride, c.chunk(h.streams[name]), mode);
  const [pos, nrm, uv, joints, weights, index, face] = await Promise.all([get('pos', 8), get('nrm', 4), get('uv', 4), get('joints', 4), get('weights', 4), get('index', 4, h.indices, 'TRIANGLES'), h.face ? get('face', FACE_BYTES, h.face.vertices) : null]);
  const m: MeshData = { position: new Uint16Array(pos.buffer), normal: new Int16Array(nrm.buffer), uv: new Uint16Array(uv.buffer), joints, weights, index: new Uint32Array(index.buffer), vertices: n, lods: h.lods, parts: h.parts ?? {}, far: h.far, face: h.face && face ? { ...h.face, data: face } : undefined };
  if (!h.face && !h.far) soften(m); if (g) fingers(m, g); return m;
}
/** A coarse body kept only some of the corners for which the light in its creases was worked out. One that lies under a collar would darken all skin around it, and the few of an eyeball lie behind the lids. */
function soften(m: MeshData): void {
  const P = m.position, I = m.index, s = new Float32Array(m.vertices), c = new Uint16Array(m.vertices);
  for (let i = 0; i < I.length; i += 3) { const a = I[i], b = I[i + 1], d = I[i + 2], x = P[a * 4 + 3] & 255, y = P[b * 4 + 3] & 255, z = P[d * 4 + 3] & 255; s[a] += y + z; s[b] += x + z; s[d] += x + y; c[a] += 2; c[b] += 2; c[d] += 2; }
  for (let v = 0; v < m.vertices; v++) { const o = v * 4 + 3, w = P[o], least = w >> 12 === 2 ? 170 : c[v] ? (s[v] / c[v]) * 0.8 : 0; if ((w & 255) < least) P[o] = (w & 0xff00) | least; }
}

// --- animation ------------------------------------------------------------------------------------------------------------------------------

export interface Clip {
  name: string; g: Gender; kind: 'move' | 'loop' | 'once' | 'seat'; start: number; frames: number; fps: number; duration: number;
  /** Ground speed in m/s this cycle was walked at, and the phase at which the right heel lands (the left one lands at 0). */
  speed: number; right: number; /** Share of the cycle each foot stays on the ground. */ down?: number;
  /** Pelvis offset along the facing direction at the first and last frame. */
  travel: [number, number];
  /** Of somebody who was recorded together with others or a ball: where their axes lay (x, z, degrees). */ room?: [number, number, number]; /** Where they go in it: x, z, heading ten times a second. */ path?: number[]; /** The foot meets a ball: second, x, z, direction, speed (m/s). */ kick?: number[]; /** Where the ball of two of them is, for each frame: place, long axis, and whose it is (0 … 1). */ track?: number[];
}
export const BONE_COUNT = 38;

export class AnimSet {
  readonly bones: string[]; readonly parent: Int8Array; readonly joints: Record<Gender, Float32Array>; readonly blink: number;
  readonly clips: Clip[]; private byName = new Map<string, Clip>();
  /** frames × (38 quaternions + pelvis position), as stored; whoever wants to see it as a texture has to make one. */
  frames: Int16Array; frameCount: number; readonly channels: number; readonly qScale: number; readonly pScale: number;

  /** `gently`: the movements themselves are unpacked by `late`. */
  constructor(buf: ArrayBuffer, gently = false) {
    const n = new Uint32Array(buf, 0, 1)[0], h = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))) as { bones: string[]; parent: number[]; joints: Record<Gender, number[][]>; quant: number; pos: number; frames: number; channels: number; step: number[]; blink: number; clips: (Partial<Clip> & { name: string; g: Gender; kind: Clip['kind']; start: number; frames: number; fps: number })[] };
    this.bones = h.bones; this.parent = Int8Array.from(h.parent); this.joints = { m: Float32Array.from(h.joints.m.flat()), f: Float32Array.from(h.joints.f.flat()) }; this.blink = h.blink;
    this.frameCount = h.frames; this.channels = h.channels; this.qScale = 1 / h.quant; this.pScale = 1 / h.pos;
    this.frames = new Int16Array(h.frames * h.channels); this.work = this.unpack(h, buf, 4 + n); if (!gently) while (!this.work.next().done);
    this.clips = h.clips.map((c) => ({ speed: 0, right: 0.5, travel: [0, 0], ...c, duration: (c.frames - 1) / c.fps } as Clip)); for (const c of this.clips) this.byName.set(c.g + c.name, c);
  }
  private work: Generator<void>;
  private *unpack(h: { frames: number; channels: number; step: number[]; quant: number; clips: { start: number; frames: number }[] }, buf: ArrayBuffer, at: number): Generator<void> {
    const F = h.frames, C = h.channels, use = h.step.flatMap((s, k) => (s ? [k] : [])), N = use.length, lo = new Uint8Array(buf, at, F * N), hi = new Uint8Array(buf, at + F * N, F * N), out = this.frames, Q = h.quant * h.quant;
    for (let j = 0; j < N; j++) {   // channel by channel, inside each clip: the change of the change from frame to frame, zigzag
      const k = use[j], st = h.step[k]; for (const c of h.clips) { let v = 0, s = 0; for (let i = 0, o = j * F + c.start, p = c.start * C + k; i < c.frames; i++, o++, p += C) { const z = lo[o] | (hi[o] << 8), e = (z >>> 1) ^ -(z & 1); if (i) { s += e; v += s; } else v = e; out[p] = v * st; } } yield;
    }
    for (let f = 0; f < F; f++) { for (let o = f * C, e = o + BONE_COUNT * 4; o < e; o += 4) out[o + 3] = Math.sqrt(Math.max(0, Q - out[o] * out[o] - out[o + 1] * out[o + 1] - out[o + 2] * out[o + 2])); if ((f & 255) === 255) yield; }   // w is positive and follows from the others
  }
  /** A file for later: unpacked a little at a time, so that no picture has to wait for it. */
  static async late(assets: AssetLoader, f: string): Promise<AnimSet> { const a = new AnimSet(await assets.bytes(f), true); for (;;) { const t = performance.now(); let r = a.work.next(); while (!r.done && performance.now() - t < 2) r = a.work.next(); if (r.done) return a; await new Promise((ok) => setTimeout(ok, 15)); } }
  /** Movements that came later, from a file of the same kind: from now on they are here as well. */
  add(o: AnimSet): void {
    if (o.channels !== this.channels || o.pScale !== this.pScale) throw new Error('movements of another kind'); const f = new Int16Array(this.frames.length + o.frames.length); f.set(this.frames); f.set(o.frames, this.frames.length); for (const c of o.clips) { const d = { ...c, start: c.start + this.frameCount }; this.clips.push(d); this.byName.set(d.g + d.name, d); } this.frames = f; this.frameCount += o.frameCount;
  }
  static async load(assets: AssetLoader, f = 'characters/anim.bin.gz'): Promise<AnimSet> { const b = await assets.bytes(f); try { return new AnimSet(b); } catch (e) { throw new Error(`${f}: not readable (${b.byteLength} bytes): ${(e as Error).message}`); } }
  clip(g: Gender, name: string): Clip { const c = this.byName.get(g + name); if (!c) throw new Error(`no clip ${name}/${g}`); return c; }
  bone(name: string): number { return this.bones.indexOf(name); }
}

// --- textures ---------------------------------------------------------------------------------------------------------------------------------

export interface Mips { width: number; height: number; levels: Uint8Array[] }
/** What a map holds decides which block format it becomes on the GPU. */
export type MapKind = 'rgb' | 'rgba' | 'xy';
interface Target { basis: number; format: number; gl: number; glLinear: number; block: number }

/** Does the browser take this format in an array of textures? Firefox knows two-channel BC5 but refuses it there, so the driver is asked and not only the list of extensions. */
function inArrays(renderer: THREE.WebGLRenderer, format: number): boolean {
  const gl = renderer.getContext() as WebGL2RenderingContext, t = gl.createTexture(); for (let i = 0; i < 8 && gl.getError(); i++); gl.bindTexture(gl.TEXTURE_2D_ARRAY, t); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 1, format, 4, 4, 1); const ok = gl.getError() === gl.NO_ERROR;
  gl.bindTexture(gl.TEXTURE_2D_ARRAY, null); gl.deleteTexture(t); renderer.resetState(); return ok;
}

/**
 * Basis (KTX2) → GPU blocks, on worker threads.  Own small transcoder instead of KTX2Loader because we want half-size BC1 for
 * opaque colour, two-channel BC5 for normals, and single layers of an array texture.  Each worker needs 18 MB, so they only live while there is something to do.
 */
export class Transcoder {
  private workers: { w: Worker; busy: number }[] = []; private jobs = new Map<number, { ok: (m: Mips) => void; no: (e: Error) => void }>(); private next = 1; private boot: Promise<void> | null = null; private open = 0; private timer: ReturnType<typeof setTimeout> | undefined;
  readonly targets: Record<MapKind, Target>; readonly compressed: boolean;
  /** `many`: how many pictures at a time. */
  constructor(renderer: THREE.WebGLRenderer, private assets: AssetLoader, private many: () => number = () => 2) {
    const e = renderer.extensions, s3tc = e.has('WEBGL_compressed_texture_s3tc') && e.has('WEBGL_compressed_texture_s3tc_srgb'), rgtc = e.has('EXT_texture_compression_rgtc') && inArrays(renderer, 0x8dbd), etc = e.has('WEBGL_compressed_texture_etc');
    // basis: index into basis_universal's transcoder_texture_format
    const RAW: Target = { basis: 13, format: THREE.RGBAFormat, gl: 0, glLinear: 0, block: 4 };
    if (s3tc) this.targets = {
      rgb: { basis: 2, format: THREE.RGB_S3TC_DXT1_Format, gl: 0x8c4c, glLinear: 0x83f0, block: 8 }, rgba: { basis: 3, format: THREE.RGBA_S3TC_DXT5_Format, gl: 0x8c4f, glLinear: 0x83f3, block: 16 },
      xy: rgtc ? { basis: 5, format: THREE.RED_GREEN_RGTC2_Format, gl: 0x8dbd, glLinear: 0x8dbd, block: 16 } : { basis: 3, format: THREE.RGBA_S3TC_DXT5_Format, gl: 0x83f3, glLinear: 0x83f3, block: 16 },
    }; else if (etc) this.targets = {
      rgb: { basis: 0, format: THREE.RGB_ETC2_Format, gl: 0x9275, glLinear: 0x9274, block: 8 }, rgba: { basis: 1, format: THREE.RGBA_ETC2_EAC_Format, gl: 0x9279, glLinear: 0x9278, block: 16 }, xy: { basis: 1, format: THREE.RGBA_ETC2_EAC_Format, gl: 0x9278, glLinear: 0x9278, block: 16 },
    }; else this.targets = { rgb: RAW, rgba: RAW, xy: RAW };
    this.compressed = s3tc || etc;
  }
  /** GLSL that turns a sample of an 'xy' map into the two numbers, whatever format it ended up in. */
  get xySwizzle(): string { return this.targets.xy.format === THREE.RED_GREEN_RGTC2_Format ? 'rg' : 'ra'; }

  /** A part of the decoder, from the address three's own loader uses, so that it is downloaded once. */
  private async program<T>(kind: 'js' | 'wasm', read: (r: Response) => Promise<T>): Promise<T> {
    for (let n = 1; ; n++) try { const r = await fetch(`${this.assets.url('basis/')}basis_transcoder.${kind}`); if (!r.ok) throw new Error(`basis_transcoder.${kind}: ${r.status}`); return await read(r); } catch (e) { const next = await retry(n); if (next === 'no') throw e; if (next === 'anew') n = 0; }
  }
  private async start(): Promise<void> {
    const [js, wasm] = await Promise.all([this.program('js', (r) => r.text()), this.program('wasm', (r) => r.arrayBuffer())]);
    const url = URL.createObjectURL(new Blob([js, `;(${workerMain.toString()})();`], { type: 'text/javascript' })), n = this.many();
    for (let i = 0; i < n; i++) {
      const w = new Worker(url), slot = { w, busy: 0 }; w.postMessage({ wasm: wasm.slice(0) });
      w.onmessage = (e: MessageEvent<{ id: number; error?: string; width: number; height: number; levels: Uint8Array[] }>) => { slot.busy--; const j = this.jobs.get(e.data.id)!; this.jobs.delete(e.data.id); if (e.data.error) j.no(new Error(e.data.error)); else j.ok(e.data); };
      this.workers.push(slot);
    }
    URL.revokeObjectURL(url);
  }
  async decode(file: Uint8Array, kind: MapKind): Promise<Mips> {
    this.open++; clearTimeout(this.timer);
    try {
      await (this.boot ??= this.start().catch((e) => { this.boot = null; throw e; })); const w = this.workers.reduce((a, b) => (b.busy < a.busy ? b : a)), id = this.next++, copy = file.slice(); w.busy++;
      return await new Promise<Mips>((ok, no) => { this.jobs.set(id, { ok, no }); w.w.postMessage({ id, file: copy, format: this.targets[kind].basis }, [copy.buffer]); });
    } finally { if (--this.open === 0) this.timer = setTimeout(() => this.dispose(), 5000); }
  }
  dispose(): void { clearTimeout(this.timer); for (const w of this.workers) w.w.terminate(); this.workers = []; this.boot = null; }
}

/** Runs in the worker, after basis_transcoder.js. Serialised with toString(), so it must not use anything from outside. */
function workerMain(): void {
  /* eslint-disable @typescript-eslint/no-explicit-any */
  const S = self as any; let ready: Promise<any>;
  S.onmessage = async (e: any) => {
    if (e.data.wasm) { ready = new Promise((ok) => { const m: any = { wasmBinary: e.data.wasm, onRuntimeInitialized: () => { m.initializeBasis(); ok(m); } }; S.BASIS(m); }); return; }
    const { id, file, format } = e.data; let k: any;
    try {
      const M = await ready; k = new M.KTX2File(file); if (!k.isValid() || !k.startTranscoding()) throw new Error('bad KTX2 file');
      const levels: Uint8Array[] = []; for (let l = 0; l < k.getLevels(); l++) { const d = new Uint8Array(k.getImageTranscodedSizeInBytes(l, 0, 0, format)); if (!k.transcodeImage(d, l, 0, 0, format, 0, -1, -1)) throw new Error('transcode failed'); levels.push(d); }
      S.postMessage({ id, width: k.getWidth(), height: k.getHeight(), levels }, levels.map((d) => d.buffer));
    } catch (err) { S.postMessage({ id, error: String((err as Error)?.message ?? err) }); } finally { if (k) { k.close(); k.delete(); } }
  };
}

/** Bytes go to the GPU as they are; through three's own bookkeeping, so that it knows. */
function plain(renderer: THREE.WebGLRenderer, gl: WebGL2RenderingContext): void {
  const s = renderer.state as unknown as { pixelStorei(name: number, value: number | boolean): void }; s.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); s.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); s.pixelStorei(gl.UNPACK_ALIGNMENT, 4); s.pixelStorei(gl.UNPACK_ROW_LENGTH, 0); s.pixelStorei(gl.UNPACK_SKIP_PIXELS, 0); s.pixelStorei(gl.UNPACK_SKIP_ROWS, 0);
}

/** Whole rows of a texture of numbers, also of one that is drawn into. */
export function writeRows(r: THREE.WebGLRenderer, texture: THREE.Texture, width: number, row: number, rows: number, data: Uint32Array | Float32Array, kind: 'uint' | 'float'): void {
  const gl = r.getContext() as WebGL2RenderingContext, t = (r.properties.get(texture) as { __webglTexture?: WebGLTexture }).__webglTexture; if (!t || rows <= 0) return;
  r.state.activeTexture(gl.TEXTURE0); r.state.bindTexture(gl.TEXTURE_2D, t); plain(r, gl); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, row, width, rows, kind === 'uint' ? gl.RGBA_INTEGER : gl.RGBA, kind === 'uint' ? gl.UNSIGNED_INT : gl.FLOAT, data, 0); r.state.unbindTexture();
}

/** Numbers that shaders look up by their place, four to a texel, written in whole rows and never read back: meshes, lists of what to draw, the state of the crowd. */
export class RowTexture {
  readonly texture: THREE.DataTexture;
  constructor(private renderer: THREE.WebGLRenderer, readonly width: number, readonly height: number, private kind: 'uint' | 'float' = 'uint') {
    const t = (this.texture = new THREE.DataTexture(null, width, height, kind === 'uint' ? THREE.RGBAIntegerFormat : THREE.RGBAFormat, kind === 'uint' ? THREE.UnsignedIntType : THREE.FloatType)); t.internalFormat = kind === 'uint' ? 'RGBA32UI' : 'RGBA32F'; t.minFilter = t.magFilter = THREE.NearestFilter; t.generateMipmaps = false; t.source.dataReady = false; t.needsUpdate = true; renderer.initTexture(t);
  }
  /** `data` begins with the first of these rows. */
  write(row: number, rows: number, data: Uint32Array | Float32Array): void { writeRows(this.renderer, this.texture, this.width, row, rows, data, this.kind); }
  dispose(): void { this.texture.dispose(); }
}

/** One 2D array texture whose layers arrive one at a time. Nothing is kept in main memory. */
export class LayerTexture {
  readonly texture: THREE.CompressedArrayTexture | THREE.DataArrayTexture; private levels: number;
  constructor(private renderer: THREE.WebGLRenderer, private tc: Transcoder, readonly kind: MapKind, readonly size: number, readonly layers: number, readonly srgb: boolean, anisotropy: number) {
    const t = tc.targets[kind]; this.levels = 0; while (size >> this.levels >= 4 && (size >> this.levels) % 4 === 0) this.levels++;   // whole blocks only: down to 4×4, or 12×12 for sizes like 1536
    const mips = Array.from({ length: this.levels }, (_, l) => ({ data: new Uint8Array(0), width: size >> l, height: size >> l }));
    if (tc.compressed) this.texture = new THREE.CompressedArrayTexture(mips as unknown as THREE.CompressedTextureMipmap[], size, size, layers, t.format as THREE.CompressedPixelFormat);
    else { this.texture = new THREE.DataArrayTexture(null, size, size, layers); this.texture.format = THREE.RGBAFormat; (this.texture as unknown as { mipmaps: unknown[] }).mipmaps = mips; }
    const x = this.texture as THREE.Texture; x.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; x.minFilter = THREE.LinearMipmapLinearFilter; x.magFilter = THREE.LinearFilter; x.wrapS = x.wrapT = THREE.ClampToEdgeWrapping; x.anisotropy = anisotropy; x.generateMipmaps = false;
    x.source.dataReady = false; x.needsUpdate = true; renderer.initTexture(x);
  }
  /** Fill one layer, or with `quarter` 0 … 3 a fourth of it. Larger images than the place are accepted: their top levels are skipped. */
  set(layer: number, m: Mips, quarter = -1): void {
    const gl = this.renderer.getContext() as WebGL2RenderingContext, p = this.renderer.properties.get(this.texture) as { __webglTexture?: WebGLTexture }, t = this.tc.targets[this.kind]; if (!p.__webglTexture) return;
    this.renderer.state.activeTexture(gl.TEXTURE0); this.renderer.state.bindTexture(gl.TEXTURE_2D_ARRAY, p.__webglTexture);
    const part = quarter < 0 ? this.size : this.size >> 1, skip = Math.max(0, Math.log2(m.width / part)), n = Math.min(quarter < 0 ? this.levels : this.levels - 1, m.levels.length - skip);
    for (let l = 0; l < n; l++) {
      const d = m.levels[l + skip], s = part >> l, x = quarter > 0 && quarter & 1 ? s : 0, y = quarter > 1 ? s : 0;
      if (this.tc.compressed) gl.compressedTexSubImage3D(gl.TEXTURE_2D_ARRAY, l, x, y, layer, s, s, 1, this.srgb ? t.gl : t.glLinear, d);
      else { plain(this.renderer, gl); gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, l, x, y, layer, s, s, 1, gl.RGBA, gl.UNSIGNED_BYTE, d); }
    }
    this.renderer.state.unbindTexture();
  }
  dispose(): void { this.texture.dispose(); }
}
