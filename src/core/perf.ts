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
  lastGpuMs = 0; lastCpuMs = 0;

  constructor(private renderer: THREE.WebGLRenderer) {
    this.gl = renderer.getContext() as WebGL2RenderingContext;
    this.ext = this.gl.getExtension('EXT_disjoint_timer_query_webgl2') as TimerExt | null;
    renderer.info.autoReset = false;
    (window as unknown as { __perf: PerfProbe }).__perf = this;
  }
  begin(): void {
    this.renderer.info.reset(); this.t0 = performance.now();
    if (this.ext && !this.active && this.pending.length < 8) { this.active = this.gl.createQuery(); this.gl.beginQuery(this.ext.TIME_ELAPSED_EXT, this.active!); }
  }
  end(): void {
    const cpu = performance.now() - this.t0; this.lastCpuMs = cpu; this.rec?.cpu.push(cpu); if (this.rec) this.rec.n++;
    if (this.ext && this.active) { this.gl.endQuery(this.ext.TIME_ELAPSED_EXT); this.pending.push(this.active); this.active = null; }
    const gl = this.gl;
    while (this.ext && this.pending.length && gl.getQueryParameter(this.pending[0], gl.QUERY_RESULT_AVAILABLE)) {
      const q = this.pending.shift()!; const ms = gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6; gl.deleteQuery(q);
      if (!gl.getParameter(this.ext.GPU_DISJOINT_EXT)) { this.lastGpuMs = ms; this.rec?.gpu.push(ms); }
    }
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
