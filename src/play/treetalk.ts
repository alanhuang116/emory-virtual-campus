import { part } from '../core/line.ts';
import type { GameContext, GameSystem } from '../core/types.ts';
import type { TreeDeps, TreeLook } from './treelook.ts';

/**
 * Whoever stops before a tree can look at it and hear what is known about it (treelook.ts). All of that, with the shapes of the trees that it needs, comes when he has set out on foot and stands still for the first time: before that nobody stands before a tree,
 * and the line belongs to the campus.
 */
export class TreeTalk implements GameSystem {
  readonly name = 'treetalk'; private ctx!: GameContext; look: TreeLook | null = null; private walked = 0; private still = 0; private tries = 0; private asked = false;
  constructor(private d: TreeDeps) {}
  async init(ctx: GameContext): Promise<void> { this.ctx = ctx; }
  update(dt: number): void {
    if (dt <= 0) return; if (this.look) { this.look.update(dt); return; } if (this.asked || this.tries > 2) return; const v = this.ctx.player.velocity, s = Math.hypot(v.x, v.z); if (this.walked < 10) { this.walked += Math.min(8, s) * dt; return; }
    this.still = s < 0.15 ? this.still + dt : 0; if (this.still < 0.4) return; this.asked = true; this.tries++; this.still = -8; part(() => import('./treelook.ts')).then((m) => m.TreeLook.load(this.ctx, this.d)).then((l) => { this.look = l; }, (e: unknown) => { this.asked = false; console.warn('trees', e); });
  }
  /** For whoever starts something else in the middle of it, a game or the drone: that waits (`Play.start`) for the half second in which his hand comes off the bark. */ get active(): boolean { return !!this.look && this.look.phase !== 'none'; }
  /** true: there was something to end. */ quit(): boolean { return this.look?.stop() ?? false; }
  dispose(): void { this.look?.dispose(); this.look = null; }
}
