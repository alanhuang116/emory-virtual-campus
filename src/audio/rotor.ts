import type { Bank } from './bank.ts';
import type { Ear } from './birds.ts';
import type { Forge } from './forge.ts';
import { clamp } from './scene.ts';
import { Turn } from './wheels.ts';

/** What the drone tells of itself; `DroneSystem.heard` fits. `power` 0 … 1 is how fast its blades turn, `load` how hard they work, `far` how many metres it is away; `through`: one looks out of it. */
export interface Flier { x: number; y: number; z: number; power: number; load: number; far: number; through: boolean }

/** The recording of a real one (tools/audio/drone.py); as long as it has not arrived, four computed propellers, no two of them equally fast. From beside one hears them come nearer and go away; seen through the drone they are there all the time, duller and quieter. */
export class Rotors {
  private on: { out: GainNode; pan: StereoPannerNode; turn: Turn } | null = null; private idle = 0; private was = -1;
  constructor(private ac: BaseAudioContext, private out: AudioNode, private bank: Bank, private forge: Forge, private random: () => number) {}

  update(dt: number, f: Flier | null, e: Ear): void {
    if (!f) { this.was = -1; if (!this.on) return; this.on.turn.set(0, { tc: 0.12 }); if ((this.idle += dt) > 1.2) { this.on.turn.stop(); this.on.out.disconnect(); this.on = null; } return; }
    const n = this.on ?? this.start(), d = Math.max(0.5, f.far), dx = f.x - e.x, dy = f.y - e.y, dz = f.z - e.z, toward = f.through || this.was < 0 ? 0 : clamp((this.was - f.far) / Math.max(dt, 0.02), -30, 30); this.was = f.through ? -1 : f.far; this.idle = 0;
    const rate = (0.2 + 0.8 * f.power ** 0.7) * (0.93 + 0.24 * f.load) * (1 + toward / 343);
    n.turn.set(f.through ? 0.42 * f.power * (0.5 + 0.5 * f.load) : 2.3 * f.power ** 0.6 * (0.62 + 0.38 * f.load) * (1.3 / Math.max(1.3, d)) ** 0.95, { rate, hz: f.through ? 900 + 900 * f.load : 900 + 9500 * Math.exp(-d / 55), tc: 0.09 });
    n.pan.pan.setTargetAtTime(f.through ? 0 : clamp(((dx * e.rx + dy * e.ry + dz * e.rz) / (d + 1)) * 0.85, -0.85, 0.85), this.ac.currentTime, 0.08);
  }
  private start() { const { ac } = this, out = ac.createGain(), pan = ac.createStereoPanner(); out.connect(pan).connect(this.out); return (this.on = { out, pan, turn: new Turn(ac, this.bank.loop('rotor') ?? this.forge.get('rotor'), out, this.random(), 4000) }); }
}

/** What an apparatus says for itself: pure tones that rise, fall and die away, made on the spot. */
type Tone = readonly [at: number, from: number, to: number, long: number, gain: number, shape?: OscillatorType];
const SAYS: Record<'spin' | 'link' | 'scan' | 'clear' | 'low' | 'count' | 'home', readonly Tone[]> = {
  spin: [[0, 1046, 1046, 0.09, 0.05, 'triangle'], [0.1, 1318, 1318, 0.09, 0.05, 'triangle'], [0.2, 1568, 1568, 0.16, 0.05, 'triangle']],
  link: [[0, 740, 1480, 0.11, 0.07], [0.1, 2217, 2217, 0.3, 0.045], [0.16, 2960, 2960, 0.34, 0.022]],
  scan: [[0, 168, 46, 1.3, 0.34], [0.02, 420, 3600, 1.05, 0.03], [0.05, 427, 3650, 1.05, 0.026], [0.02, 1976, 1976, 1.5, 0.05], [0.34, 1976, 1976, 1.2, 0.024], [0.68, 1976, 1976, 1, 0.011]],
  clear: [[0, 2800, 380, 0.7, 0.03], [0, 52, 124, 0.6, 0.16], [0.42, 1480, 1480, 0.4, 0.03]],
  low: [[0, 988, 988, 0.12, 0.07, 'triangle'], [0.15, 784, 784, 0.24, 0.07, 'triangle'], [0.62, 988, 988, 0.12, 0.07, 'triangle'], [0.77, 784, 784, 0.34, 0.07, 'triangle']],
  count: [[0, 1175, 1175, 0.09, 0.055, 'triangle']],
  home: [[0, 1318, 1318, 0.13, 0.06], [0.14, 988, 988, 0.3, 0.06]],
};
export function says(ac: BaseAudioContext, what: string, out: AudioNode, gain = 1): void {
  const t0 = ac.currentTime + 0.01; for (const [at, from, to, long, g, shape] of SAYS[what as keyof typeof SAYS] ?? []) {
    const o = ac.createOscillator(), a = ac.createGain(), t = t0 + at; if (shape) o.type = shape; o.frequency.setValueAtTime(from, t); if (to !== from) o.frequency.exponentialRampToValueAtTime(to, t + long);
    a.gain.setValueAtTime(0.0001, t); a.gain.linearRampToValueAtTime(g * gain, t + 0.008); a.gain.exponentialRampToValueAtTime(0.0001, t + long); o.connect(a).connect(out); o.start(t); o.stop(t + long + 0.03); o.onended = () => a.disconnect();
  }
}
