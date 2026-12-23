import type { GameContext } from '../core/types.ts';
import type { Text } from './host.ts';
import { DOOR, type Path, type WalkGraph } from './graph.ts';

export interface Target { id: string; name: Text; /** World units. */ x: number; z: number; /** The place's own centre or its door, to face on arrival. */ cx: number; cz: number; /** x, z is where one stands before the door: the way goes on to it from the walkway. */ door?: boolean }

/**
 * Leads the player along the walkways. Public as `ui.guide`; main may draw it, or let `GuideTrail` do so (default).
 * `points` are x, z pairs in world units; `at` is how far along (metres) the player is; `version` changes with every new route.
 */
export class Guide {
  target: Target | null = null; points: Float32Array = new Float32Array(0); length = 0; at = 0; version = 0; steps = 0; stepFree = false;
  /** The player walks along it by himself: then the way is finished at its very end, before the door. Falls back when the visitor takes over and leaves the line. */ led = false;
  /** Set for one update when the player reaches the goal or the route was found again. */
  onArrive: ((t: Target) => void) | null = null; onReroute: (() => void) | null = null; onChange: (() => void) | null = null;
  private cum = new Float32Array(0); private seg = 0; private lost = 0; private wait = 0; private idle = 0; private ctx: GameContext | null = null; private graph: WalkGraph | null = null;

  bind(ctx: GameContext, graph: WalkGraph): void { this.ctx = ctx; this.graph = graph; }
  get active(): boolean { return this.target !== null; }
  get remaining(): number { return Math.max(0, this.length - this.at); }

  start(t: Target, stepFree = this.stepFree): boolean {
    const p = this.ctx?.player.position, r = p && this.graph?.route(p.x, p.z, t.x, t.z, stepFree, t.door ? DOOR : 0); if (!p || !r) return false; this.stepFree = stepFree; this.target = t; this.led = false; this.use(r); this.onChange?.(); return true;
  }
  /** As near as one can come to the goal: also when that is not where the line ends (the campus in pictures). */
  finish(): void { const t = this.target; this.stop(); if (t) this.onArrive?.(t); }
  stop(): void { if (!this.target) return; this.target = null; this.led = false; this.points = new Float32Array(0); this.length = this.at = 0; this.version++; this.onChange?.(); }
  private use(r: Path): void {
    this.points = r.points; this.steps = r.steps; const n = r.points.length / 2; this.cum = new Float32Array(n); for (let i = 1; i < n; i++) this.cum[i] = this.cum[i - 1] + Math.hypot(r.points[i * 2] - r.points[i * 2 - 2], r.points[i * 2 + 1] - r.points[i * 2 - 1]);
    this.length = this.cum[n - 1]; this.at = 0; this.seg = 0; this.lost = this.idle = 0; this.version++;
  }
  /** Point on the route `d` metres from its start; writes x, z. */
  sample(d: number, out: { x: number; z: number }): void {
    const c = this.cum, p = this.points, n = c.length; if (n < 2) return; let lo = 0, hi = n - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (c[m] <= d) lo = m; else hi = m; }
    const k = Math.min(1, Math.max(0, (d - c[lo]) / Math.max(1e-6, c[hi] - c[lo]))); out.x = p[lo * 2] + (p[hi * 2] - p[lo * 2]) * k; out.z = p[lo * 2 + 1] + (p[hi * 2 + 1] - p[lo * 2 + 1]) * k;
  }
  /** Cheap: looks only at the stretch around the last known position. */
  update(dt: number): void {
    if (!this.target || !this.ctx) return; const { x, z } = this.ctx.player.position, p = this.points, n = p.length / 2; let bd = Infinity, bs = this.seg, bt = 0;
    for (let i = Math.max(0, this.seg - 3); i < Math.min(n - 1, this.seg + 9); i++) { const ax = p[i * 2], az = p[i * 2 + 1], dx = p[i * 2 + 2] - ax, dz = p[i * 2 + 3] - az, q = dx * dx + dz * dz, t = q ? Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / q)) : 0, d = Math.hypot(ax + dx * t - x, az + dz * t - z); if (d < bd) { bd = d; bs = i; bt = t; } }
    this.seg = bs; this.at = this.cum[bs] + (this.cum[bs + 1] - this.cum[bs]) * bt; const end = Math.hypot(p[n * 2 - 2] - x, p[n * 2 - 1] - z);
    if (this.led) { const v = this.ctx.player.velocity; this.idle = Math.hypot(v.x, v.z) < 0.2 ? this.idle + dt : 0; if (bd > 3.5) this.led = false; }
    if (this.led ? end < 1 || (end < 9 && this.idle > 0.8) : end < 7 || (this.remaining < 10 && bd < 8)) { const t = this.target; this.stop(); this.onArrive?.(t); return; }
    this.wait -= dt; this.lost = bd > 16 ? this.lost + dt : 0; if (this.lost > 2.2 && this.wait <= 0) { this.wait = 4; const r = this.graph?.route(x, z, this.target.x, this.target.z, this.stepFree, this.target.door ? DOOR : 0); if (r) { this.use(r); this.onReroute?.(); } }
  }
}
