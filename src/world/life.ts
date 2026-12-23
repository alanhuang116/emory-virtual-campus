import type { GameContext, GameSystem, QualitySettings, QualityTier } from '../core/types.ts';
import { Air } from './life/air.ts';
import { Birds, type Census } from './life/birds.ts';
import { compileSlowly } from './life/clips.ts';
import { loadLife, type LifeData } from './life/data.ts';
import { Herd } from './life/gpu.ts';
import { Habitat, type People } from './life/habitat.ts';
import { slices } from './life/num.ts';
import { SquirrelRig } from './life/rig.ts';
import { Squirrels } from './life/squirrels.ts';

/** Birds around the visitor per tier, by kind. */
const FLOCKS: Record<QualityTier, Census> = {
  mini: { robin: 2, cardinal: 0, jay: 0, crow: 1, pigeon: 0, hawk: 0, sparrow: 0 }, low: { robin: 3, cardinal: 1, jay: 1, crow: 2, pigeon: 3, hawk: 1, sparrow: 3 }, medium: { robin: 5, cardinal: 2, jay: 2, crow: 3, pigeon: 5, hawk: 1, sparrow: 5 }, high: { robin: 6, cardinal: 2, jay: 2, crow: 4, pigeon: 6, hawk: 1, sparrow: 6 }, ultra: { robin: 8, cardinal: 2, jay: 3, crow: 5, pigeon: 8, hawk: 1, sparrow: 8 },
};
/** Animals per tier: squirrels around the visitor in autumn, and how far they are drawn (metres at the normal field of view). */
const TIER: Record<QualityTier, { squirrels: number; range: number; near: number; mid: number }> = {
  mini: { squirrels: 2, range: 30, near: 0, mid: 4 }, low: { squirrels: 8, range: 55, near: 2.2, mid: 8 }, medium: { squirrels: 14, range: 72, near: 4.4, mid: 13 }, high: { squirrels: 17, range: 85, near: 6, mid: 17 }, ultra: { squirrels: 20, range: 100, near: 8, mid: 22 },
};

/** Butterflies, bees, midges per swarm, fireflies, and moths per lamp per tier. */
const AIR: Record<QualityTier, Air['limit']> = { mini: { flies: 0, bees: 0, gnats: 0, sparks: 60, moths: 0 }, low: { flies: 2, bees: 3, gnats: 24, sparks: 150, moths: 4 }, medium: { flies: 4, bees: 6, gnats: 40, sparks: 320, moths: 7 }, high: { flies: 5, bees: 8, gnats: 52, sparks: 420, moths: 9 }, ultra: { flies: 6, bees: 10, gnats: 70, sparks: 520, moths: 12 } };

/** Seconds between the opening of the campus and the download of the animals (0.8 MB): the first picture does not need them. */
const LATER = 2;

/**
 * Animals of the campus. Every one is a small mind (squirrels.ts, birds.ts) that moves a skeleton (rig.ts) on the CPU; the graphics
 * processor gets all of them in one draw (gpu.ts). Nothing here ever blocks or pushes the visitor.
 * The programs are built with those of the campus, the animals themselves come when the visitor is inside already: a few milliseconds of work per picture, and nobody appears in plain view.
 */
export class LifeSystem implements GameSystem {
  readonly name = 'life'; private ctx!: GameContext; hab!: Habitat; herd!: Herd; data!: LifeData; squirrels!: Squirrels; birds!: Birds; air!: Air;
  /** milliseconds of an update, smoothed; taken now and then only, for the clock is not free either */ ms = 0;
  /** the animals are there */ ready = false; private job: Promise<void> | null = null; private waited = 0; private tries = 0;

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; this.hab = new Habitat(ctx); this.herd = new Herd(); this.air = new Air(this.hab); ctx.scene.add(this.herd.group, this.air.mesh); ctx.events.on('player:teleport', () => this.renew());
  }
  /** Fetches the animals and lets them loose. The system calls this itself soon after the start; pages that want them at once call it earlier. */
  load(): Promise<void> { return (this.job ??= this.bring().catch((e) => { console.warn('life', e); if (++this.tries < 4) { this.waited = -20 * this.tries; this.job = null; } })); }
  private async bring(): Promise<void> {
    const { ctx, hab, herd } = this, max = TIER.ultra.squirrels, flock = Object.values(FLOCKS.ultra).reduce((a, b) => a + b, 0), pause = slices(), [data] = await Promise.all([loadLife(ctx.assets, ctx.quality.textureScale < 1, pause), hab.trunks.load(ctx.assets, ctx.world, slices()), hab.spots.load(ctx.assets, (x, z) => ctx.world.groundHeight(x, z)).catch((e) => console.warn('life: no tables, no sparrows', e))]), M = data.meta.models;
    for (const t of [data.atlas, data.normal, data.vert, data.tri]) { await pause(true); ctx.renderer.initTexture(t); }
    await pause(true); this.herd.fill(data, max * M.squirrel.bones.length + flock * (M.robin?.bones.length ?? 0), 460, 220); this.air.fill(data); const rig = new SquirrelRig(M.squirrel), clips = await compileSlowly(rig, pause);
    await pause(true); const squirrels = new Squirrels(hab, herd, data, max, rig, clips); await pause(true); this.birds = new Birds(hab, herd, data, FLOCKS.ultra); this.squirrels = squirrels; this.data = data; this.setQuality(ctx.quality); hab.renew(false); this.ready = true;
  }
  /** Lets the animals see the people of the crowd as well: `life.people = (x, y, z, r, out) => crowd.around(x, y, z, r, out)`. */
  set people(f: People | null) { this.hab.people = f; }
  setQuality(q: QualitySettings): void { this.air.limit = AIR[q.tier]; const t = TIER[q.tier], s = this.squirrels, b = this.birds; if (!s) return; s.limit = t.squirrels; s.range = t.range; s.near = t.near; s.mid = t.mid; b.limit = FLOCKS[q.tier]; b.near = t.near * 0.8; b.mid = t.mid * 0.85; }
  /** The visitor was put somewhere else, or the picture was cut: start over around the new place. */
  renew(black = true): void { this.hab.renew(black); if (!this.ready) return; this.squirrels.renew(); this.birds.renew(); this.air.renew(); }
  /** Behaviour only; the test page runs this many times faster than life. */
  simulate(dt: number): void { if (this.hab.step(dt)) this.renew(); this.birds.update(dt); this.squirrels.update(dt); this.air.update(dt); }
  update(dt: number): void {
    dt = Math.min(dt, 0.1); if (!this.ready) { if (!this.job && (this.waited += dt) > LATER) { this.herd.rest(); this.air.mesh.visible = false; void this.load(); } return; }
    const f = this.ctx.time.frame, clock = f % 8 === 0, t = clock ? performance.now() : 0; this.simulate(dt); this.herd.begin(f); this.squirrels.draw(dt, f); this.birds.draw(dt); this.herd.end(); if (clock) this.ms += (performance.now() - t - this.ms) * 0.06;
  }
}
