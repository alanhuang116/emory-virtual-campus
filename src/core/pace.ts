/**
 * Long work in pieces. While the campus is being built the visitor looks about in a picture of it (src/views), and that picture stands still for as long as anything else keeps the page or the graphics card busy.
 * `await pace()` between two steps of a loop goes on at once most of the time. When a hundredth of a second has been used up it lets the browser listen and draw first; and when the last picture is overdue,
 * because the graphics card has more to do than it can manage, it waits until one has got through instead of adding to the pile. That finds the right speed on every device.
 */
let since = 0, drawn = 0, asked = 0, on = false; const box = typeof MessageChannel === 'function' ? new MessageChannel() : null, waiting: (() => void)[] = [], late: (() => void)[] = []; if (box) box.port1.onmessage = () => waiting.shift()?.();
/** To the end of the queue: input and the next picture come first. */
const turn = (): Promise<void> => { const s = (globalThis as { scheduler?: { yield?(): Promise<void> } }).scheduler; return s?.yield ? s.yield() : new Promise((f) => { if (box) { waiting.push(f); box.port2.postMessage(0); } else setTimeout(f); }); };
function beat(): void { drawn = performance.now(); for (const f of late.splice(0)) f(); if (drawn - asked < 2000) requestAnimationFrame(beat); else on = false; }
export async function pace(ms = 9): Promise<void> {
  const t = (asked = performance.now()); if (t - since < ms) return; if (typeof requestAnimationFrame !== 'function') return; if (!on) { on = true; drawn = t; requestAnimationFrame(beat); }
  await turn(); if (performance.now() - drawn > 42 && !document.hidden) await new Promise<void>((f) => { const go = (): void => { clearTimeout(k); f(); }, k = setTimeout(go, 400); late.push(go); }); since = performance.now();
}

/**
 * The same for the graphics card, which works through a queue of its own: the next portion goes out when all but the last two have been done. Small ones (`bytes`) are put together to portions of two megabytes: Firefox tells only
 * once in a picture how far the card has come.
 */
export class Portions {
  private queue: WebGLSync[] = []; private held = 0; constructor(private gl: WebGL2RenderingContext) {}
  async next(bytes = Infinity): Promise<void> {
    if ((this.held += bytes) < 2e6) { await pace(); return; } this.held = 0;
    this.ask(); await pace(); await this.until(2, 3000);
  }
  /** Until the card has done everything. Firefox makes the programs in the same queue, and whoever asks for one of them before it is ready makes the page stand still for as long. */
  async done(ms = 10e3): Promise<void> { this.held = 0; this.ask(); await this.until(0, ms); }
  private spot: WebGLFramebuffer | null = null; private points = 0;
  /**
   * A mark behind everything sent so far. While a page draws nothing its orders lie about: Chrome reports a mark after a quarter of a second then, Firefox and Safari not at all. One unseen point drawn in front of the mark, and all of
   * them report it within a hundredth of a second.
   */
  private ask(): void { const { gl } = this; this.point(); const s = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); if (s) { this.queue.push(s); gl.flush(); } }
  private point(): void {
    const { gl } = this, was = gl.getParameter(gl.DRAW_FRAMEBUFFER_BINDING) as WebGLFramebuffer | null;
    if (!this.spot) { this.spot = gl.createFramebuffer(); const b = gl.createRenderbuffer(), old = gl.getParameter(gl.RENDERBUFFER_BINDING) as WebGLRenderbuffer | null; gl.bindRenderbuffer(gl.RENDERBUFFER, b); gl.renderbufferStorage(gl.RENDERBUFFER, gl.RGBA8, 4, 4); gl.bindRenderbuffer(gl.RENDERBUFFER, old); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, this.spot); gl.framebufferRenderbuffer(gl.DRAW_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, b); }
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, this.spot); gl.clearBufferfv(gl.COLOR, 0, [++this.points & 1, 0, 0, 1]); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, was);
  }
  private async until(left: number, ms: number): Promise<void> {
    const { gl, queue } = this; let last = performance.now();
    for (const end = last + ms; queue.length > left && performance.now() < end && !document.hidden /* nobody looks: straight on */ && !gl.isContextLost(); ) {
      if (gl.clientWaitSync(queue[0], 0, 0) !== gl.TIMEOUT_EXPIRED) { gl.deleteSync(queue.shift()!); last = performance.now(); continue; }
      // The engine of Safari now and then reports the last marks only when something more is drawn behind them: another point, or the page would wait for them until the time is up.
      if (performance.now() - last > 50) { this.point(); gl.flush(); last = performance.now(); } await new Promise((f) => setTimeout(f, 3));
    }
  }
}
