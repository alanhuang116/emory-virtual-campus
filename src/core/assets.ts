import * as THREE from 'three';
import { GLTFLoader, type GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import MANIFEST from 'virtual:assets';
import type { AssetLoader } from './types.ts';

/** Size of a file nobody told us the size of (only while developing). */
const GUESS = 400_000;

/**
 * Loads everything under public/assets/, inflates .gz in the browser (GitHub Pages does not) and reports progress in bytes.
 * A published build knows size and content hash of every file (vite.config.ts): the hash goes into the address, so a file that has not
 * changed is never downloaded twice, not even after a new version of the site.
 */
export class Assets implements AssetLoader {
  private base: string; private gl: GLTFLoader; private ktx: KTX2Loader;
  /** Bytes. */
  asked = 0; done = 0; private listeners: ((done: number, total: number, last: string) => void)[] = [];
  constructor(renderer: THREE.WebGLRenderer, base = `${import.meta.env.BASE_URL}assets/`) {
    this.base = base; this.ktx = new KTX2Loader().setTranscoderPath(`${base}basis/`).detectSupport(renderer);
    this.gl = new GLTFLoader().setKTX2Loader(this.ktx).setMeshoptDecoder(MeshoptDecoder);
  }
  url(path: string): string { const m = MANIFEST[path]; return m ? `${this.base}${path}?${m[1]}` : this.base + path; }
  onProgress(fn: (done: number, total: number, last: string) => void): void { this.listeners.push(fn); }
  private tell(path: string): void { for (const l of this.listeners) l(this.done, this.asked, path); }

  private async get(path: string): Promise<ArrayBuffer> {
    const size = MANIFEST[path]?.[0] ?? GUESS; this.asked += size; this.tell(path); let err: unknown, got = 0;
    for (let i = 0; i < 4; i++) {
      try {
        const r = await fetch(this.url(path), MANIFEST[path] ? { cache: i ? 'reload' : 'force-cache' } : undefined); if (r.status === 404) { err = new Error(`${path}: HTTP 404`); break; } if (!r.ok || !r.body) throw new Error(`${path}: HTTP ${r.status}`);
        // A server that declares .gz as a transfer coding has it inflated by the browser already; then the length says nothing.
        const parts: Uint8Array[] = [], read = r.body.getReader(); let n = 0;
        for (;;) { const { done, value } = await read.read(); if (done) break; parts.push(value); n += value.byteLength; const now = Math.min(n, size); if (now > got) { this.done += now - got; got = now; this.tell(path); } }
        if (MANIFEST[path] && n !== size && !(path.endsWith('.gz') && r.headers.get('content-encoding'))) throw new Error(`${path}: ${n} bytes instead of ${size}`);
        this.done += size - got; this.tell(path); if (parts.length === 1 && parts[0].byteLength === parts[0].buffer.byteLength) return parts[0].buffer as ArrayBuffer;
        const all = new Uint8Array(n); let o = 0; for (const p of parts) { all.set(p, o); o += p.byteLength; } return all.buffer;
      } catch (e) { err = e; }
      await new Promise((f) => setTimeout(f, 400 * 2 ** i));
    }
    this.done += size - got; this.tell(path); throw err;
  }
  async json<T>(path: string): Promise<T> { return JSON.parse(new TextDecoder().decode(await this.get(path))) as T; }
  async bytes(path: string): Promise<ArrayBuffer> {
    const buf = await this.get(path), h = new Uint8Array(buf, 0, Math.min(2, buf.byteLength));
    // Some servers (vite, some CDNs) already inflate .gz files, so look at the magic number instead of the name.
    if (!(h[0] === 0x1f && h[1] === 0x8b)) return buf;
    return new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  }
  async gltf(path: string): Promise<GLTF> { return this.gl.parseAsync(await this.get(path), this.base + path.slice(0, path.lastIndexOf('/') + 1)); }
  async texture(path: string, o: { srgb?: boolean; repeat?: boolean; flipY?: boolean } = {}): Promise<THREE.Texture> {
    const buf = await this.get(path); let t: THREE.Texture;
    if (path.endsWith('.ktx2')) t = await new Promise<THREE.Texture>((ok, no) => this.ktx.parse(buf, ok, no));
    else {
      const bmp = await createImageBitmap(new Blob([buf]), { imageOrientation: o.flipY === false ? 'none' : 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
      t = new THREE.Texture(bmp); t.flipY = false; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.needsUpdate = true;
    }
    t.colorSpace = o.srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; if (o.repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
  }
}
