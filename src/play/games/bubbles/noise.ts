/** The sounds of a bottle of soap water, put together on the spot and all of them soft. Each writes itself into `out`, begins at `at` (in the time of `ac`) and says how many seconds it lasts. */
export type Noise = (ac: BaseAudioContext, out: AudioNode, at: number) => number;

let grain: AudioBuffer | null = null;
function hiss(ac: BaseAudioContext): AudioBuffer { if (grain && grain.sampleRate === ac.sampleRate) return grain; const b = ac.createBuffer(1, ac.sampleRate, ac.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; return (grain = b); }
function swell(ac: BaseAudioContext, out: AudioNode, at: number, g: number, a: number, d: number): GainNode { const v = ac.createGain(); v.gain.setValueAtTime(0, at); v.gain.linearRampToValueAtTime(g, at + a); v.gain.setTargetAtTime(0, at + a, d); v.connect(out); return v; }
function puff(ac: BaseAudioContext, out: AudioNode, at: number, type: BiquadFilterType, f: number, q: number, g: number, a: number, d: number, to = f): void { const s = ac.createBufferSource(), b = ac.createBiquadFilter(), end = at + a + d * 6; s.buffer = hiss(ac); s.loop = true; b.type = type; b.Q.value = q; b.frequency.setValueAtTime(f, at); if (to !== f) b.frequency.exponentialRampToValueAtTime(to, end); s.connect(b).connect(swell(ac, out, at, g, a, d)); s.start(at, Math.random() * 0.8); s.stop(end); }
function hum(ac: BaseAudioContext, out: AudioNode, at: number, f: number, g: number, d: number, to = f): void { const o = ac.createOscillator(), end = at + 0.002 + d * 6; o.frequency.setValueAtTime(f, at); if (to !== f) o.frequency.exponentialRampToValueAtTime(to, at + d * 3); o.connect(swell(ac, out, at, g, 0.0015, d)); o.start(at); o.stop(end); }
const some = (a: number, b: number): number => a + (b - a) * Math.random();

/** A bubble of radius r (m) breaks: the film claps together, the air in it sounds for an instant. The larger it was, the lower. */
export const popped = (r: number): Noise => (ac, out, at) => { const f = Math.min(5200, 46 / Math.max(0.008, r)) * some(0.9, 1.12); puff(ac, out, at, 'bandpass', 5200, 0.6, 0.16, 0.0004, 0.0022); hum(ac, out, at, f, 0.1, 0.0045 + r * 0.05, f * 0.72); return 0.12; };
/** One breath through rounded lips. It goes on until it is told to stop, five seconds at most: one sound that lasts, and not many short ones, for only so many can be heard at the same time and somebody's steps are among them. */
export class Breath {
  private v: GainNode | null = null; private ac: BaseAudioContext | null = null; private s: AudioBufferSourceNode | null = null; private from = 0; private k = 0;
  /** It begins, so loud (0 … 1). */
  blows(k: number): Noise { return (ac, out, at) => { this.stop(); const v = ac.createGain(), s = ac.createBufferSource(), b = ac.createBiquadFilter(), h = ac.createBiquadFilter(), t = ac.createGain(); s.buffer = hiss(ac); s.loop = true; b.type = 'bandpass'; b.frequency.value = 1050; b.Q.value = 0.7; h.type = 'highpass'; h.frequency.value = 3600; h.Q.value = 0.5; t.gain.value = 0.2; s.connect(b).connect(v); s.connect(h).connect(t).connect(v); v.connect(out); v.gain.setValueAtTime(0, at); v.gain.linearRampToValueAtTime(LOUD * k, at + 0.12); s.start(at, Math.random() * 0.8); s.stop(at + 5.6); this.v = v; this.ac = ac; this.s = s; this.from = at + 0.12; this.k = k; return 5.6; }; }
  /** Harder or softer now. */ loud(k: number): void { const { v, ac } = this; if (!v || !ac || Math.abs(k - this.k) < 0.06 || ac.currentTime < this.from) return; this.k = k; v.gain.setTargetAtTime(LOUD * k, ac.currentTime, 0.08); }
  stop(): void { const { v, ac, s } = this; this.v = this.s = null; if (!v || !ac || !s) return; const t = Math.max(ac.currentTime, this.from); v.gain.setTargetAtTime(0, t, 0.055); s.stop(t + 0.45); }
}
const LOUD = 0.1;
/** Air in, through the mouth. */
export const drawnIn: Noise = (ac, out, at) => { puff(ac, out, at, 'bandpass', 1500, 0.9, 0.05, 0.22, 0.05, 2100); return 0.55; };
/** The ring goes into the liquid; and it comes out again, and a drop falls back. */
export const DIPPED: Noise = (ac, out, at) => { hum(ac, out, at, some(520, 640), 0.07, 0.022, some(860, 980)); puff(ac, out, at, 'lowpass', 1500, 0.8, 0.07, 0.004, 0.018); hum(ac, out, at + 0.07, some(700, 820), 0.045, 0.014, 1250); return 0.35; };
export const LIFTED: Noise = (ac, out, at) => { puff(ac, out, at, 'bandpass', 1900, 0.9, 0.035, 0.03, 0.03, 1200); hum(ac, out, at + 0.13, some(980, 1150), 0.06, 0.013, 1700); if (Math.random() < 0.6) hum(ac, out, at + some(0.24, 0.34), some(1100, 1300), 0.035, 0.011, 1900); return 0.6; };
/** The cap turns on its thread. */
export const TWISTED: Noise = (ac, out, at) => { for (let i = 0; i < 5; i++) puff(ac, out, at + 0.04 + i * some(0.045, 0.06), 'bandpass', some(2300, 2900), 1.6, 0.05, 0.004, 0.008); puff(ac, out, at, 'bandpass', 1300, 0.7, 0.03, 0.09, 0.07, 1700); return 0.7; };
export const UNCAPPED: Noise = (ac, out, at) => { hum(ac, out, at, 640, 0.1, 0.012, 980); puff(ac, out, at, 'bandpass', 2600, 0.9, 0.08, 0.001, 0.008); return 0.2; };
/** The wand taps on the rim, and drops fly off it. */
export const SHAKEN: Noise = (ac, out, at) => { puff(ac, out, at, 'bandpass', 900, 0.8, 0.05, 0.05, 0.03, 1500); puff(ac, out, at + 0.19, 'bandpass', 900, 0.8, 0.045, 0.05, 0.03, 1500); for (let i = 0; i < 4; i++) hum(ac, out, at + some(0.12, 0.42), some(1500, 2600), 0.02, 0.006); return 0.7; };
export const SHEATHED: Noise = (ac, out, at) => { hum(ac, out, at, 1850, 0.06, 0.012); hum(ac, out, at, 3100, 0.025, 0.007); hum(ac, out, at + 0.05, 620, 0.04, 0.02, 880); return 0.25; };
