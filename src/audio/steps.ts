import type { EnvironmentState, SurfaceType } from '../core/types.ts';
import type { Bank } from './bank.ts';
import { clamp, ease } from './scene.ts';

/** Which takes belong to which ground, how loud, and whether it gets wet or covered with snow like a pavement. */
const GROUND: Record<SurfaceType, { takes: string; gain: number; hard?: boolean; pitch?: number }> = {
  grass: { takes: 'grass', gain: 0.8 }, turf: { takes: 'grass', gain: 0.7, pitch: 1.1 }, mulch: { takes: 'mulch', gain: 0.8 }, dirt: { takes: 'dirt', gain: 0.9 }, gravel: { takes: 'gravel', gain: 0.8 }, concrete: { takes: 'concrete', gain: 1, hard: true }, brick: { takes: 'brick', gain: 1, hard: true }, asphalt: { takes: 'asphalt', gain: 1, hard: true },
  stone: { takes: 'stone', gain: 1, hard: true }, wood: { takes: 'wood', gain: 1, hard: true }, track: { takes: 'track', gain: 1, hard: true }, metal: { takes: 'metal', gain: 0.8, hard: true }, water: { takes: 'wet', gain: 1.3, pitch: 0.8 },
};

/** Footsteps: a different take every time, softer and duller when walking, with a wet or snowy layer when the ground is. */
export class Steps {
  private last = new Map<string, number>();
  /** Fallen leaves underfoot, 0–1. */ litter = 0;
  constructor(private ac: BaseAudioContext, private out: AudioNode, private bank: Bank, private env: EnvironmentState, private random: () => number) {}

  step(surface: SurfaceType, speed: number, left: boolean): void {
    const g = GROUND[surface] ?? GROUND.concrete, e = this.env, snow = surface === 'water' ? 0 : ease(e.snowCover, 0.12, 0.5), force = clamp(0.36 + 0.13 * speed, 0.35, 1.15), side = left ? -0.09 : 0.09, bright = 2600 + 1900 * speed;
    if (snow < 1) this.play(g.takes, g.gain * force * (1 - snow), side, bright * (g.hard ? 1 : 1.4), g.pitch); if (snow > 0) this.play('snow', force * snow, side, bright * 1.2);
    if (g.hard && surface !== 'wood' && e.wetness > 0.3 && snow < 0.6) this.play('wet', force * 0.75 * ease(e.wetness, 0.3, 0.9), side, 4000 + 1200 * speed); else if (!g.hard && e.wetness > 0.5 && snow < 0.4) this.play('wet', force * 0.4 * e.wetness, side, 4200);
    if (surface === 'grass' && this.litter > 0.1 && snow < 0.3 && this.random() < this.litter) this.play('mulch', force * 0.55 * this.litter, side, bright * 1.5);
  }
  jump(): void { this.play('cloth', 0.9, 0, 9000); }
  land(surface: SurfaceType, impact: number): void { const f = clamp(impact / 6, 0.25, 1.3); this.play('land', 0.8 * f, 0, 5000); this.step(surface, 2 + 4 * f, true); this.step(surface, 1.5 + 3 * f, false); }

  /** A sound at the feet of the player. */
  play(kind: string, gain: number, side: number, hz: number, pitch = 1): void {
    const l = this.bank.takes(kind); if (!l.length || gain < 0.01) return; const n = l.length; let i = Math.floor(this.random() * n); if (n > 1 && i === this.last.get(kind)) i = (i + 1 + Math.floor(this.random() * (n - 1))) % n; this.last.set(kind, i);
    const shot = this.bank.shot(l[i])!, ac = this.ac, s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain(), p = ac.createStereoPanner(), r = pitch * (0.94 + this.random() * 0.12);
    s.buffer = shot.buffer; s.playbackRate.value = r; f.type = 'lowpass'; f.Q.value = 0.1; f.frequency.value = Math.min(16000, hz); g.gain.value = gain * (0.84 + this.random() * 0.32); p.pan.value = side; s.connect(f).connect(g).connect(p).connect(this.out); s.start(0, shot.at, shot.length); s.onended = () => p.disconnect();
  }
}
