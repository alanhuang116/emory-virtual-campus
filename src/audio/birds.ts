import type { Bank } from './bank.ts';
import { Pool, put, shoot } from './chains.ts';
import type { Place } from './place.ts';
import { ease, span } from './scene.ts';

/**
 * Who sings in Atlanta, when and how: days of the year between which the species sings, how readily, metres at which it is usually heard,
 * seconds between two phrases, phrases before it falls silent, and what it likes.
 */
interface Species { takes: string; days: [number, number, number, number]; rest?: number; much: number; level: number; pause: [number, number]; phrases: [number, number]; near?: number; far?: number; like?: 'wood' | 'open' | 'pine'; time?: 'dawn' | 'dusk'; sky?: boolean }
const S: Species[] = [
  { takes: 'cardinal', days: [35, 60, 205, 240], rest: 0.2, much: 3, level: 0.9, pause: [5, 9], phrases: [4, 9] },
  { takes: 'wren', days: [20, 60, 230, 330], rest: 0.6, much: 3, level: 1, pause: [6, 11], phrases: [3, 8] },
  { takes: 'chickadee', days: [0, 1, 365, 366], much: 1.6, level: 0.5, pause: [4, 10], phrases: [2, 4], far: 45 },
  { takes: 'chickadee-song', days: [35, 60, 180, 215], much: 2, level: 0.55, pause: [7, 13], phrases: [4, 8], like: 'wood' },
  { takes: 'titmouse', days: [10, 40, 190, 225], rest: 0.25, much: 2.4, level: 0.75, pause: [4, 8], phrases: [4, 9], like: 'wood' },
  { takes: 'robin', days: [55, 75, 205, 235], much: 2.4, level: 0.8, pause: [2.2, 4], phrases: [6, 14], like: 'open', time: 'dawn' },
  { takes: 'jay', days: [0, 1, 365, 366], much: 1.2, level: 0.75, pause: [5, 16], phrases: [2, 4], near: 25, far: 90 },
  { takes: 'crow', days: [0, 1, 365, 366], much: 1.2, level: 1, pause: [4, 12], phrases: [2, 4], near: 60, far: 170, sky: true },
  { takes: 'phoebe', days: [40, 65, 190, 215], rest: 0.12, much: 1.2, level: 0.6, pause: [2.4, 5], phrases: [6, 14], like: 'open' },
  { takes: 'thrush', days: [104, 114, 195, 218], much: 2.2, level: 0.75, pause: [3, 6], phrases: [6, 12], near: 30, like: 'wood', time: 'dawn' },
  { takes: 'white-throat', days: [-90, -60, 110, 124], much: 1.1, level: 0.6, pause: [9, 17], phrases: [2, 5], like: 'wood' },
  { takes: 'vireo', days: [94, 106, 215, 242], much: 1.8, level: 0.55, pause: [1.6, 3], phrases: [10, 24], like: 'wood' },
  { takes: 'tanager', days: [103, 114, 200, 232], much: 1.2, level: 0.65, pause: [7, 13], phrases: [3, 7], like: 'wood' },
  { takes: 'chipping', days: [66, 84, 200, 228], much: 1.6, level: 0.5, pause: [7, 12], phrases: [4, 9], like: 'open', far: 60 },
  { takes: 'pine-warbler', days: [30, 52, 240, 268], much: 1.4, level: 0.5, pause: [8, 14], phrases: [4, 9], like: 'pine' },
  { takes: 'flicker', days: [38, 58, 165, 200], much: 0.8, level: 0.75, pause: [14, 28], phrases: [2, 3], near: 40, far: 130 },
  { takes: 'hawk', days: [15, 40, 150, 200], rest: 0.25, much: 0.6, level: 0.85, pause: [8, 22], phrases: [2, 3], near: 70, far: 190, sky: true },
  { takes: 'towhee', days: [55, 75, 205, 235], much: 1.4, level: 0.65, pause: [5, 9], phrases: [4, 10], like: 'wood' },
  { takes: 'pewee', days: [112, 122, 235, 262], much: 1.4, level: 0.6, pause: [7, 13], phrases: [4, 9], like: 'wood' },
  { takes: 'nighthawk', days: [120, 134, 235, 268], much: 2.5, level: 0.55, pause: [2.5, 6], phrases: [5, 12], near: 50, far: 140, time: 'dusk', sky: true },
];

interface Singer { s: Species; x: number; y: number; z: number; next: number; left: number; pitch: number; last: string }
interface Perch { air: BiquadFilterNode; g: GainNode; pan: PannerNode }
interface Voice { pan: PannerNode; x: number; y: number; z: number; until: number }
export interface Ear { x: number; y: number; z: number; /** Unit vectors in the world. */ fx: number; fy: number; fz: number; rx: number; ry: number; rz: number }

/** A few birds at a time, each in a real tree, each keeping to its song for a while. */
export class Birds {
  private singers: Singer[] = []; private voices: Voice[] = []; private wait = 1.5; private chains: Pool<Perch>; /** Head-related panning costs a little more and tells above from below. */ hrtf = true;
  constructor(private ac: BaseAudioContext, out: AudioNode, private bank: Bank, private place: Place, private random: () => number) {
    this.chains = new Pool(ac, () => { const air = ac.createBiquadFilter(), g = ac.createGain(), pan = ac.createPanner(); air.type = 'lowpass'; air.Q.value = 0.2; pan.distanceModel = 'linear'; pan.rolloffFactor = 0; air.connect(g).connect(pan).connect(out); return { air, g, pan }; });
  }
  /** For tests: who sings now. */
  get singing(): string[] { return this.singers.map((s) => s.s.takes); }
  clear(): void { this.singers.length = 0; }

  update(dt: number, want: number, day: number, sun: number, morning: boolean, ear: Ear): void {
    const now = this.ac.currentTime; this.wait -= dt;
    if (this.wait <= 0) { this.wait = 0.8 + this.random() * 1.6; if (this.singers.length < want - this.random() * 0.8) this.invite(day, sun, morning, ear, now); }
    for (let i = this.singers.length - 1; i >= 0; i--) {
      const s = this.singers[i], d = Math.hypot(s.x - ear.x, s.y - ear.y, s.z - ear.z); if (s.left <= 0 || d > (s.s.far ?? 80) * 1.7 + 25 || (want < 0.05 && this.random() < dt)) { this.singers.splice(i, 1); continue; }
      if (now >= s.next) { if (this.voices.length < 4) { s.next = now + this.sing(s, d, ear, now) + s.s.pause[0] + this.random() * (s.s.pause[1] - s.s.pause[0]); s.left--; } else s.next = now + 0.7 + this.random(); }
    }
    for (let i = this.voices.length - 1; i >= 0; i--) { const v = this.voices[i]; if (now > v.until) this.voices.splice(i, 1); else this.aim(v, ear, now, 0.06); }
  }

  private invite(day: number, sun: number, morning: boolean, ear: Ear, now: number): void {
    const p = this.place, wood = p.wide; let sum = 0; const w = S.map((s) => {
      const [a, b, c, d] = s.days, y = a < 0 && day > 200 ? day - 365 : day, song = Math.max(s.rest ?? 0, span(y, a, b, c, d)); let v = s.much * song; if (!v) return 0;
      if (s.like === 'wood') v *= 0.25 + 1.5 * wood; else if (s.like === 'open') v *= 1.4 - 0.9 * wood; else if (s.like === 'pine') v *= 0.15 + 2.2 * p.needle;
      if (s.time === 'dawn') v *= 0.3 + 1.6 * (1 - ease(sun, 0.05, 0.5)); if (s.time === 'dusk') v *= morning ? 0 : span(sun, -0.16, -0.08, 0.02, 0.14) * 3;
      if (this.singers.some((o) => o.s === s)) v *= 0.12; sum += v; return v;
    });
    if (!sum) return; let r = this.random() * sum, k = 0; while (k < S.length - 1 && (r -= w[k]) > 0) k++; const s = S[k], at = p.perch(ear.x, ear.z, s.near ?? 12, s.far ?? 80, this.random); if (!at) return;
    this.singers.push({ s, x: at.x, y: at.y + (s.sky ? 14 + 25 * this.random() : 0), z: at.z, next: now + 0.2 + this.random() * 2.5, left: s.phrases[0] + Math.floor(this.random() * (s.phrases[1] - s.phrases[0] + 1)), pitch: 0.975 + this.random() * 0.05, last: '' });
  }

  private sing(b: Singer, d: number, ear: Ear, now: number): number {
    const takes = this.bank.takes(b.s.takes); if (!takes.length) return 5; let k = takes[Math.floor(this.random() * takes.length)]; if (k === b.last && takes.length > 1 && this.random() < 0.6) k = takes[(takes.indexOf(k) + 1) % takes.length]; b.last = k;
    const shot = this.bank.shot(k); if (!shot) return 5; const rate = b.pitch * (0.995 + this.random() * 0.01), len = shot.length / rate, until = now + len + 0.1, { air, g, pan } = this.chains.take(until), model = this.hrtf ? 'HRTF' : 'equalpower';
    air.frequency.value = Math.min(15000, 15500 * Math.exp(-d / 95) + 1800); g.gain.value = Math.min(1.15, (15 / Math.max(d, 7)) ** 0.95) * b.s.level * (0.82 + this.random() * 0.3) * 1.05;
    if (pan.panningModel !== model) pan.panningModel = model; const v = { pan, x: b.x, y: b.y, z: b.z, until }; this.aim(v, ear, now, 0); shoot(this.ac, shot, rate, air, now + 0.02); this.voices.push(v); return len;
  }

  /** The listener stays at the origin looking along −z; the bird's direction is turned into that frame. */
  private aim(v: Voice, e: Ear, now: number, tc: number): void {
    const x = v.x - e.x, y = v.y - e.y, z = v.z - e.z, d = Math.hypot(x, y, z) || 1, r = (x * e.rx + y * e.ry + z * e.rz) / d, f = (x * e.fx + y * e.fy + z * e.fz) / d, u = Math.sqrt(Math.max(0, 1 - r * r - f * f)) * (y >= 0 ? 1 : -1), p = v.pan;
    if (tc) { p.positionX.setTargetAtTime(r * 2, now, tc); p.positionY.setTargetAtTime(u * 2, now, tc); p.positionZ.setTargetAtTime(-f * 2, now, tc); } else { put(p.positionX, r * 2, now); put(p.positionY, u * 2, now); put(p.positionZ, -f * 2, now); }
  }
}
