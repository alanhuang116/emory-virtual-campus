/** The small sounds of the game, put together on the spot. Each writes itself into `out`, begins at `at` (in the time of `ac`) and says how many seconds it lasts. */
export type Noise = (ac: BaseAudioContext, out: AudioNode, at: number) => number;

let grain: AudioBuffer | null = null;
/** One second of hiss, made once. */
function hiss(ac: BaseAudioContext): AudioBuffer { if (grain && grain.sampleRate === ac.sampleRate) return grain; const b = ac.createBuffer(1, ac.sampleRate, ac.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; return (grain = b); }
/** Up within `a` seconds and away again; `d`: after that long a third is left. */
function swell(ac: BaseAudioContext, out: AudioNode, at: number, g: number, a: number, d: number): GainNode { const v = ac.createGain(); v.gain.setValueAtTime(0, at); v.gain.linearRampToValueAtTime(g, at + a); v.gain.setTargetAtTime(0, at + a, d); v.connect(out); return v; }
/** A breath of hiss around one pitch, which may slide to another one. */
function puff(ac: BaseAudioContext, out: AudioNode, at: number, type: BiquadFilterType, f: number, q: number, g: number, a: number, d: number, to = f): void { const s = ac.createBufferSource(), b = ac.createBiquadFilter(), end = at + a + d * 6; s.buffer = hiss(ac); s.loop = true; b.type = type; b.Q.value = q; b.frequency.setValueAtTime(f, at); if (to !== f) b.frequency.exponentialRampToValueAtTime(to, end); s.connect(b).connect(swell(ac, out, at, g, a, d)); s.start(at, Math.random() * 0.8); s.stop(end); }
/** Something that is struck and hums. */
function hum(ac: BaseAudioContext, out: AudioNode, at: number, f: number, g: number, d: number, to = f): void { const o = ac.createOscillator(), end = at + 0.002 + d * 6; o.frequency.setValueAtTime(f, at); if (to !== f) o.frequency.exponentialRampToValueAtTime(to, at + d * 3); o.connect(swell(ac, out, at, g, 0.0015, d)); o.start(at); o.stop(end); }
const some = (a: number, b: number): number => a + (b - a) * Math.random();

/** The tip goes into the sisal: the board behind it gives a short dull knock. */
export const BOARDED: Noise = (ac, out, at) => { const k = some(0.92, 1.1); puff(ac, out, at, 'bandpass', 2300 * k, 0.9, 0.5, 0.0006, 0.005); puff(ac, out, at, 'lowpass', 620 * k, 0.7, 0.75, 0.001, 0.016); hum(ac, out, at, 205 * k, 0.55, 0.026, 128 * k); hum(ac, out, at, 512 * k, 0.12, 0.012); return 0.25; };
/** Into the soft ring or the cork behind it. */
export const PADDED: Noise = (ac, out, at) => { const k = some(0.9, 1.1); puff(ac, out, at, 'lowpass', 900 * k, 0.6, 0.6, 0.0015, 0.013); hum(ac, out, at, 150 * k, 0.4, 0.022, 104 * k); return 0.25; };
/** On a wire: it sings, and the dart falls. */
export const WIRED: Noise = (ac, out, at) => { const k = some(0.95, 1.06); for (const [f, g, d] of [[2870, 0.13, 0.055], [4310, 0.09, 0.04], [6650, 0.05, 0.022]]) hum(ac, out, at, f * k, g, d); puff(ac, out, at, 'highpass', 3000, 0.7, 0.35, 0.0005, 0.004); hum(ac, out, at, 240, 0.25, 0.02); return 0.4; };
/** Barrel and nylon on the paving: two or three quick knocks. */
export const FALLEN: Noise = (ac, out, at) => { const k = some(0.93, 1.08); let t = at; for (const g of [1, 0.45, 0.22]) { puff(ac, out, t, 'bandpass', 3400 * k, 1.4, 0.4 * g, 0.0005, 0.005); for (const [f, a, d] of [[2140, 0.12, 0.012], [3630, 0.1, 0.01], [5480, 0.05, 0.007]]) hum(ac, out, t, f * k, a * g, d); t += some(0.045, 0.09) * (0.5 + g); } return 0.45; };
/** The tip comes out of the fibres. */
export const PULLED: Noise = (ac, out, at) => { puff(ac, out, at, 'bandpass', 1300, 1.1, 0.34, 0.03, 0.012, 2300); puff(ac, out, at + 0.035, 'lowpass', 700, 0.7, 0.3, 0.001, 0.008); return 0.2; };
/** It hangs in its hole in the wooden shelf. */
export const HUNG: Noise = (ac, out, at) => { const k = some(0.93, 1.08); hum(ac, out, at, 930 * k, 0.16, 0.011); hum(ac, out, at, 1720 * k, 0.07, 0.007); puff(ac, out, at, 'bandpass', 2600, 1, 0.22, 0.0006, 0.005); return 0.2; };
/** The forearm goes forward. */
export const SWUNG: Noise = (ac, out, at) => { puff(ac, out, at, 'bandpass', 520, 0.8, 0.22, 0.05, 0.028, 900); return 0.3; };
/** Barrels touch in the hand. */
export const CLICKED: Noise = (ac, out, at) => { const k = some(0.94, 1.08); hum(ac, out, at, 3900 * k, 0.05, 0.008); hum(ac, out, at, 6100 * k, 0.03, 0.006); return 0.1; };
/** A stroke of chalk on slate, so many seconds long. */
export const chalked = (s: number): Noise => (ac, out, at) => { puff(ac, out, at, 'bandpass', some(2100, 2900), 1.3, 0.2, 0.012, Math.max(0.01, s * 0.45), some(1900, 2600)); hum(ac, out, at, 1150, 0.03, 0.006); return s * 3 + 0.1; };
