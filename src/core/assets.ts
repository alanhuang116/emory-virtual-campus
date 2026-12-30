import * as THREE from 'three';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import MANIFEST from 'virtual:assets';
import { retry } from './line.ts';
import { gunzip } from './inflate.ts';
import type { AssetLoader } from './types.ts';

/** Size of a file nobody told us the size of (only while developing). */
const GUESS = 400_000;

/** Requests under way. A line can die without a word: when nothing has arrived for any of them for so many seconds, all are given up and asked for again. Seconds in which the page itself was busy do not count. */
const SILENT = 12, open = new Set<AbortController>(); let quiet = 0, clock = 0;
const heard = (): void => { quiet = 0; };
function listen(c: AbortController): void {
  open.add(c); if (clock) return; quiet = 0;
  clock = window.setInterval(() => { if (!open.size) { clearInterval(clock); clock = 0; } else if (++quiet > SILENT) { quiet = 0; for (const o of [...open]) o.abort(); } }, 1000);
}

/** Collects what arrives. As a rule the size is known beforehand: then there is one block from the start and nothing is ever held twice. */
class Sink {
  private all: Uint8Array | null; private parts: Uint8Array[] = []; n = 0;
  constructor(size: number) { this.all = size ? new Uint8Array(size) : null; }
  add(p: Uint8Array): void {
    if (this.all && this.n + p.byteLength <= this.all.byteLength) this.all.set(p, this.n);
    else { if (this.all) { this.parts.push(this.all.subarray(0, this.n)); this.all = null; } this.parts.push(p); }
    this.n += p.byteLength;
  }
  end(): ArrayBuffer {
    if (this.all) return (this.n === this.all.byteLength ? this.all.buffer : this.all.slice(0, this.n).buffer) as ArrayBuffer;
    const all = new Uint8Array(this.n); let o = 0; for (const p of this.parts) { all.set(p, o); o += p.byteLength; } this.parts = []; return all.buffer;
  }
}

/**
 * Loads everything under public/assets/, inflates .gz in the browser (GitHub Pages does not) and reports progress in bytes.
 * A published build knows size and content hash of every file (vite.config.ts): the hash goes into the address, so a file that has not
 * changed is never downloaded twice, not even after a new version of the site.
 */
export class Assets implements AssetLoader {
  private base: string; private ktx: KTX2Loader | null = null; private pictures = 0; private rest = 0;
  /** Bytes. */
  asked = 0; done = 0; private listeners: ((done: number, total: number, last: string) => void)[] = [];
  constructor(private renderer: THREE.WebGLRenderer, base = `${import.meta.env.BASE_URL}assets/`) { this.base = base; }
  /** Unpacks pictures side by side in workers. They keep some 20 MB each, so they go once nothing has come for a while. */
  private decoder(): KTX2Loader { return (this.ktx ??= new KTX2Loader().setTranscoderPath(`${this.base}basis/`).setWorkerLimit((navigator.hardwareConcurrency || 4) > 6 ? 4 : 2).detectSupport(this.renderer)); }
  private async picture(buf: ArrayBuffer): Promise<THREE.Texture> {
    clearTimeout(this.rest); this.pictures++;
    try {
      let k = this.decoder(); for (let n = 1; ; n++) try { await (k as unknown as { init(): Promise<void> }).init(); break; } catch (e) { // the unpacking program itself did not arrive
        if (this.ktx === k) { k.dispose(); this.ktx = null; } const next = await retry(n); if (next === 'no') throw e; if (next === 'anew') n = 0; k = this.decoder();
      }
      return await new Promise<THREE.Texture>((ok, no) => k.parse(buf, ok, no)); } finally { if (!--this.pictures) this.rest = window.setTimeout(() => { if (this.pictures) return; this.ktx?.dispose(); this.ktx = null; }, 5000); }
  }
  url(path: string): string { const m = MANIFEST[path]; return m ? `${this.base}${path}?${m[1]}` : this.base + path; }
  onProgress(fn: (done: number, total: number, last: string) => void): void { this.listeners.push(fn); }
  private tell(path: string): void { for (const l of this.listeners) l(this.done, this.asked, path); }

  /** Fetches a file. What is packed (.gz) is unpacked while it arrives. When the line breaks, the rest is asked for as soon as it is back. */
  private async get(path: string, unpack = false): Promise<ArrayBuffer> {
    const known = MANIFEST[path], size = known?.[0] ?? GUESS; this.asked += size; this.tell(path); let err: unknown = null, got = 0;
    /** What has arrived of it: bytes from the line, where they go, and whether the rest can be asked for alone. */
    let n = 0, sink: Sink | null = null, gz: WritableStreamDefaultWriter<BufferSource> | null = null, all: Promise<void> | null = null, whole = false, rest = false, slow = false; /** What the site says about its length (-1: the browser has unpacked it, so nobody can say), and the length of a whole file that was not the one on the list. */ let told = 0, other = 0;
    for (let i = 1; ; i++) {
      const stop = new AbortController(); listen(stop);
      try {
        const from = rest ? n : 0, r = await fetch(this.url(path), from ? { headers: { Range: `bytes=${from}-` }, cache: 'no-store', signal: stop.signal } : known ? { cache: i > 1 ? 'reload' : 'force-cache', signal: stop.signal } : { signal: stop.signal }); heard();
        if (r.status === 404) { err = new Error(`${path}: HTTP 404`); break; } if (r.status === 416) rest = false; if (!r.ok || !r.body) throw new Error(`${path}: HTTP ${r.status}`); const read = r.body.getReader(); let { done, value } = await read.read(); heard();
        if (!from || r.status !== 206) {
          void gz?.abort().catch(() => {}); gz = all = null; n = 0; while (!done && value!.byteLength < 2) { const q = await read.read(); if (q.done) break; const a = new Uint8Array(value!.byteLength + q.value.byteLength); a.set(value!); a.set(q.value, value!.byteLength); value = a; }
          // Some servers (vite, some networks) have already unpacked .gz files, so look at the first two bytes instead of the name.
          const plain = !r.headers.get('content-encoding'), packed = unpack && !done && value![0] === 0x1f && value![1] === 0x8b; whole = !!known && !(path.endsWith('.gz') && !plain); rest = !!known && plain; told = plain ? Number(r.headers.get('content-length')) || 0 : -1; slow = packed && typeof DecompressionStream !== 'function'; const into = (sink = new Sink(packed && !slow ? (known?.[2] ?? 0) : whole ? size : 0));
          if (packed && !slow) { const d = new DecompressionStream('gzip'), o = d.readable.getReader(); gz = d.writable.getWriter(); all = (async () => { for (;;) { const q = await o.read(); if (q.done) return; into.add(q.value); } })(); all.catch(() => {}); }
        }
        while (!done) { n += value!.byteLength; const now = Math.min(n, size); if (now > got) { this.done += now - got; got = now; this.tell(path); } if (gz) await gz.write(value as Uint8Array<ArrayBuffer>); else sink!.add(value!); ({ done, value } = await read.read()); heard(); }
        // All there, only not the file of this program's list: the site has been renewed since the page was opened. When it comes a second time it is taken as it is, for a newer tile is better than a hole.
        if (whole && n !== size) { const entire = !from && (told < 0 || told === n), again = entire && other === n; if (entire) other = n; if (entire || n > size) rest = false; if (!again) throw new Error(`${path}: ${n} bytes instead of ${size}`); }
        if (gz) { await gz.close(); await all; }
        const b = sink!.end(), out = slow ? await gunzip(new Uint8Array(b), known?.[2]) : null; this.done += size - got; this.tell(path); return out ? ((out.byteLength === out.buffer.byteLength ? out.buffer : out.slice().buffer) as ArrayBuffer) : b;
      } catch (e) { err = e; if (/decompress|decod|corrupt|incorrect/i.test(String(e))) rest = false; } finally { open.delete(stop); }
      const next = await retry(i); if (next === 'no') break; if (next === 'anew') i = 0;
    }
    void gz?.abort().catch(() => {}); this.done += size - got; this.tell(path); throw err;
  }
  async json<T>(path: string): Promise<T> { return JSON.parse(new TextDecoder().decode(await this.get(path))) as T; }
  bytes(path: string): Promise<ArrayBuffer> { return this.get(path, true); }
  async texture(path: string, o: { srgb?: boolean; repeat?: boolean; flipY?: boolean } = {}): Promise<THREE.Texture> {
    const buf = await this.get(path); let t: THREE.Texture;
    if (path.endsWith('.ktx2')) t = await this.picture(buf);
    else {
      const bmp = await createImageBitmap(new Blob([buf]), { imageOrientation: o.flipY === false ? 'none' : 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
      t = new THREE.Texture(bmp); t.flipY = false; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.needsUpdate = true;
    }
    t.colorSpace = o.srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; if (o.repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.userData.from = [path, o]; return t;
  }
  async whole<T extends THREE.Texture>(t: T): Promise<T> {
    const from = t.userData.from as [string, { srgb?: boolean; repeat?: boolean; flipY?: boolean }] | undefined, levels = t.mipmaps as unknown as { data: unknown }[] | undefined; return from && levels?.length && !levels[0].data ? ((await this.texture(...from)) as T) : t;
  }
}
