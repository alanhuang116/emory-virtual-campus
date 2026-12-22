import type { GameContext, GameSystem, QualitySettings, QualityTier } from '../core/types.ts';
import { Birds, type Census } from './life/birds.ts';
import { loadLife, type LifeData } from './life/data.ts';
import { Herd } from './life/gpu.ts';
import { Habitat, type People } from './life/habitat.ts';
import { Squirrels } from './life/squirrels.ts';

/** Birds around the visitor per tier, by kind. */
const FLOCKS: Record<QualityTier, Census> = {
  low: { robin: 3, cardinal: 1, jay: 1, crow: 2, pigeon: 4, hawk: 1 }, medium: { robin: 5, cardinal: 2, jay: 2, crow: 3, pigeon: 7, hawk: 1 }, high: { robin: 6, cardinal: 2, jay: 2, crow: 4, pigeon: 9, hawk: 1 }, ultra: { robin: 8, cardinal: 2, jay: 3, crow: 5, pigeon: 12, hawk: 1 },
};
/** Animals per tier: squirrels around the visitor in autumn, and how far they are drawn (metres at the normal field of view). */
const TIER: Record<QualityTier, { squirrels: number; range: number; near: number; mid: number }> = {
  low: { squirrels: 8, range: 55, near: 2.2, mid: 8 }, medium: { squirrels: 14, range: 72, near: 4.4, mid: 13 }, high: { squirrels: 17, range: 85, near: 6, mid: 17 }, ultra: { squirrels: 20, range: 100, near: 8, mid: 22 },
};

/**
 * Animals of the campus. Every one is a small mind (squirrels.ts, birds.ts) that moves a skeleton (rig.ts) on the CPU; the graphics
 * processor gets all of them in one draw (gpu.ts). Nothing here ever blocks or pushes the visitor.
 */
export class LifeSystem implements GameSystem {
  readonly name = 'life'; private ctx!: GameContext; hab!: Habitat; herd!: Herd; data!: LifeData; squirrels!: Squirrels; birds!: Birds;
  /** milliseconds of an update, smoothed; taken now and then only, for the clock is not free either */ ms = 0;

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; this.hab = new Habitat(ctx); [this.data] = await Promise.all([loadLife(ctx.assets, ctx.quality.textureScale < 1), this.hab.trunks.load(ctx.assets, ctx.world)]);
    const max = TIER.ultra.squirrels, flock = Object.values(FLOCKS.ultra).reduce((a, b) => a + b, 0), M = this.data.meta.models; this.herd = new Herd(this.data, max * M.squirrel.bones.length + flock * (M.robin?.bones.length ?? 0), 460, 220); this.squirrels = new Squirrels(this.hab, this.herd, this.data, max); this.birds = new Birds(this.hab, this.herd, this.data, FLOCKS.ultra); ctx.scene.add(this.herd.group); this.setQuality(ctx.quality);
    ctx.events.on('player:teleport', () => { this.squirrels.renew(); this.birds.renew(); });
  }
  /** Lets the animals see the people of the crowd as well: `life.people = (x, y, z, r, out) => crowd.around(x, y, z, r, out)`. */
  set people(f: People | null) { this.hab.people = f; }
  setQuality(q: QualitySettings): void { const t = TIER[q.tier], s = this.squirrels; if (!s) return; s.limit = t.squirrels; s.range = t.range; s.near = t.near; s.mid = t.mid; const b = this.birds; b.limit = FLOCKS[q.tier]; b.near = t.near * 0.8; b.mid = t.mid * 0.85; }
  /** Behaviour only; the test page runs this many times faster than life. */
  simulate(dt: number): void { this.hab.step(dt); this.birds.update(dt); this.squirrels.update(dt); }
  update(dt: number): void {
    const f = this.ctx.time.frame, clock = f % 8 === 0, t = clock ? performance.now() : 0; dt = Math.min(dt, 0.1); this.simulate(dt); this.herd.begin(f); this.squirrels.draw(dt, f); this.birds.draw(dt); this.herd.end(); if (clock) this.ms += (performance.now() - t - this.ms) * 0.06;
  }
}
