import type * as THREE from 'three';

/** Frame-cost probe. Reports GPU milliseconds (timer queries) and main-thread milliseconds per frame. */
export interface PerfSample {
  frames: number; seconds: number; fps: number;
  gpuMs: { p50: number; p95: number } | null;
  cpuMs: { p50: number; p95: number };
  draws: number; tris: number; programs: number; textures: number; geometries: number;
  size: [number, number]; gpu: string;
}
interface TimerExt { TIME_ELAPSED_EXT: number; GPU_DISJOINT_EXT: number }

export class PerfProbe {
  private gl: WebGL2RenderingContext;
  private ext: TimerExt | null;
  private pending: WebGLQuery[] = [];
  private active: WebGLQuery | null = null;
  private t0 = 0;
  private rec: { gpu: number[]; cpu: number[]; n: number } | null = null;
  lastGpuMs = 0; lastCpuMs = 0; /** The browser times the graphics card itself. Otherwise `lastGpuMs` is only roughly right, and far too long while something else is busy. */ readonly exact: boolean; private t1 = 0; private one = new Uint8Array(4);
  /** For browsers that do not time the card: the page waits after each frame until the card is through. That is right to the millisecond, but only bearable while nobody walks. */ hard = false;
  /** Every frame is timed, not only now and then: for the first moments, when the size of the picture is found. */ eager = true; private n = 0; private asking = false; private late: { gpu: number[]; cpu: number[] } = { gpu: [], cpu: [] };

  constructor(private renderer: THREE.WebGLRenderer) {
    this.gl = renderer.getContext() as WebGL2RenderingContext;
    this.ext = this.gl.getExtension('EXT_disjoint_timer_query_webgl2') as TimerExt | null; this.exact = !!this.ext;
    renderer.info.autoReset = false;
    (window as unknown as { __perf: PerfProbe }).__perf = this;
  }
  begin(): void {
    this.renderer.info.reset(); this.t0 = performance.now();
    if (this.ext && !this.active && this.pending.length < 8) { this.active = this.gl.createQuery(); this.gl.beginQuery(this.ext.TIME_ELAPSED_EXT, this.active!); }
  }
  /** From here on the card gets its orders for this frame. */ draw(): void { this.t1 = performance.now(); }
  end(): void {
    const cpu = performance.now() - this.t0; this.lastCpuMs = cpu; this.rec?.cpu.push(cpu); if (this.rec) this.rec.n++; this.keep(this.late.cpu, cpu); this.n++; if (!this.ext && this.hard) { const { gl } = this; this.renderer.setRenderTarget(null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, this.one); this.lastGpuMs = performance.now() - this.t1; this.rec?.gpu.push(this.lastGpuMs); this.keep(this.late.gpu, this.lastGpuMs); } else if (!this.ext && !this.asking && (this.eager || this.rec || this.n % 40 === 0)) this.ask();
    if (this.ext && this.active) { this.gl.endQuery(this.ext.TIME_ELAPSED_EXT); this.pending.push(this.active); this.active = null; }
    const gl = this.gl;
    while (this.ext && this.pending.length && gl.getQueryParameter(this.pending[0], gl.QUERY_RESULT_AVAILABLE)) {
      const q = this.pending.shift()!; const ms = gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6; gl.deleteQuery(q);
      if (!gl.getParameter(this.ext.GPU_DISJOINT_EXT)) { this.lastGpuMs = ms; this.rec?.gpu.push(ms); this.keep(this.late.gpu, ms); }
    }
  }
  private keep(l: number[], v: number): void { l.push(v); if (l.length > 14) l.shift(); }
  /** What the last frames took, the middle one of each; 0 when nothing is known yet. */
  recent(): { gpu: number; cpu: number } { const m = (l: number[]): number => (l.length < 5 ? 0 : [...l].sort((a, b) => a - b)[l.length >> 1]); return { gpu: m(this.late.gpu), cpu: m(this.late.cpu) }; }
  forget(): void { this.late.gpu.length = this.late.cpu.length = 0; }
  /** Safari and Firefox do not time the graphics card. There a mark is set behind a frame, and the page looks every millisecond or so whether the card has come past it. */
  private ask(): void {
    const gl = this.gl, mark = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); if (!mark) return; gl.flush(); this.asking = true; const t = performance.now();
    const look = (): void => { const ms = performance.now() - t; if (gl.isContextLost()) return; if (gl.getSyncParameter(mark, gl.SYNC_STATUS) !== gl.SIGNALED && ms < 250) { setTimeout(look, 1); return; } gl.deleteSync(mark); this.asking = false; this.lastGpuMs = ms; this.rec?.gpu.push(ms); this.keep(this.late.gpu, ms); };
    setTimeout(look, Math.max(0, this.lastGpuMs * 0.8 - 1));
  }
  /** Record every frame rendered during `ms` and summarise. */
  async sample(ms: number): Promise<PerfSample> {
    await new Promise((r) => setTimeout(r, 300)); this.rec = { gpu: [], cpu: [], n: 0 }; const t = performance.now();
    await new Promise((r) => setTimeout(r, ms));
    const rec = this.rec; this.rec = null; const s = (performance.now() - t) / 1000; const i = this.renderer.info;
    const q = (a: number[], p: number) => { const b = [...a].sort((x, y) => x - y); return b.length ? +b[Math.min(b.length - 1, Math.floor(b.length * p))].toFixed(3) : 0; };
    const dbg = this.gl.getExtension('WEBGL_debug_renderer_info');
    return {
      frames: rec.n, seconds: +s.toFixed(2), fps: Math.round(rec.n / s),
      gpuMs: rec.gpu.length ? { p50: q(rec.gpu, 0.5), p95: q(rec.gpu, 0.95) } : null, cpuMs: { p50: q(rec.cpu, 0.5), p95: q(rec.cpu, 0.95) },
      draws: i.render.calls, tris: i.render.triangles, programs: i.programs?.length ?? 0, textures: i.memory.textures, geometries: i.memory.geometries,
      size: [this.gl.drawingBufferWidth, this.gl.drawingBufferHeight], gpu: dbg ? String(this.gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL)) : 'unknown',
    };
  }
}
