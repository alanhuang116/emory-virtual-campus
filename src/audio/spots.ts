import type { GameEvents } from '../core/types.ts';
import type { Bank } from './bank.ts';
import type { Ear } from './birds.ts';
import { Chain, Pool, shoot, TAIL } from './chains.ts';
import { clamp } from './scene.ts';

export interface At { x: number; y: number; z: number }
/** `gain` holds up to `near` metres away and falls from there. */
export interface Say { near?: number; rate?: number; /** Seconds from now. */ in?: number }

/** Single sounds with a place in the world: louder and brighter near, from the side where they happen, as late as sound is slow. */
export class Spots {
  private last = new Map<string, string>(); private chains = new Map<AudioNode, Pool<Chain>>();
  constructor(private ac: BaseAudioContext, private bank: Bank, private ear: Ear, private random: () => number) {}

  /** `at` null: with the visitor himself. Returns the seconds it lasts, 0 when nothing sounds. */
  play(kind: string, at: At | null, gain: number, out: AudioNode, o: Say = {}): number {
    const l = this.bank.takes(kind), e = this.ear, near = o.near ?? 4; if (!l.length || this.busy > 14) return 0; const dx = at ? at.x - e.x : 0, dy = at ? at.y - e.y : 0, dz = at ? at.z - e.z : 0, d = at ? Math.hypot(dx, dy, dz) : 0, v = gain * (near / Math.max(near, d)) ** 1.05; if (v < 0.012) return 0;
    let k = l[Math.floor(this.random() * l.length)]; if (k === this.last.get(kind) && l.length > 1) k = l[(l.indexOf(k) + 1) % l.length]; this.last.set(kind, k); const shot = this.bank.shot(k); if (!shot) return 0;
    const ac = this.ac, rate = (o.rate ?? 1) * (0.97 + 0.06 * this.random()), when = ac.currentTime + (o.in ?? 0) + d / 343, long = shot.length / rate; let c = this.chains.get(out); if (!c) this.chains.set(out, (c = new Pool(ac, () => new Chain(ac, out, 0.15))));
    shoot(ac, shot, rate, c.take(when + long + TAIL).set(Math.min(15000, 15500 * Math.exp(-d / 95) + 1200), v * (0.9 + 0.2 * this.random()), clamp(((dx * e.rx + dy * e.ry + dz * e.rz) / (d + 1.2)) * 0.85, -0.85, 0.85)).into, when); return long;
  }

  /** A sound that is put together on the spot: `make` gets the place it goes to and the time it begins, and says how long it lasts. */
  make(make: (ac: BaseAudioContext, out: AudioNode, at: number) => number, at: At | null, gain: number, near: number, out: AudioNode): void {
    const { ac, ear: e } = this, dx = at ? at.x - e.x : 0, dy = at ? at.y - e.y : 0, dz = at ? at.z - e.z : 0, d = at ? Math.hypot(dx, dy, dz) : 0, v = gain * (near / Math.max(near, d)) ** 1.05; if (v < 0.012 || this.busy > 14) return; let c = this.chains.get(out); if (!c) this.chains.set(out, (c = new Pool(ac, () => new Chain(ac, out, 0.15))));
    const when = ac.currentTime + 0.005 + d / 343, k = c.take(when + 4), long = make(ac, k.set(Math.min(15000, 15500 * Math.exp(-d / 95) + 1200), v, clamp(((dx * e.rx + dy * e.ry + dz * e.rz) / (d + 1.2)) * 0.85, -0.85, 0.85)).into, when); void long;
  }

  private get busy(): number { let n = 0; for (const c of this.chains.values()) n += c.busy; return n; }

  /** An animal that somebody sees calls, or goes up in fright. */
  life(kind: GameEvents['life:call']['kind'], what: GameEvents['life:call']['what'], at: At, out: AudioNode): void {
    const r = this.random, d = Math.hypot(at.x - this.ear.x, at.z - this.ear.z);
    if (kind === 'squirrel') {
      if (what === 'rustle') { this.play('rustle', at, 0.9, out, { near: 3 }); return; } let t = 0; const n = 2 + Math.floor(r() * 2); for (let i = 0; i < n; i++) { this.play('kuk', at, 0.62, out, { near: 6, in: t }); t += 0.34 + 0.2 * r(); } if (r() < 0.4) this.play('quaa', at, 0.62, out, { near: 6, in: t }); return;
    }
    if (what === 'flutter' || kind === 'pigeon' || (kind === 'dove' && d < 10)) { this.play(kind === 'pigeon' || kind === 'dove' || kind === 'crow' ? 'wings' : 'flit', at, 0.9, out, { near: 4, rate: kind === 'crow' ? 0.8 : kind === 'dove' ? 1.22 : 1 }); return; } // a dove so near does not sit and coo
    if (kind === 'dove') { this.play('dove', at, 0.5, out, { near: 14 }); return; }
    if (kind === 'robin' || kind === 'cardinal') { if (what === 'song') this.play(kind, at, 0.85, out, { near: 14 }); else this.play('flit', at, 0.9, out, { near: 4 }); return; }
    this.play(kind, at, kind === 'hawk' ? 0.95 : 0.8, out, { near: 15 });
  }
}
