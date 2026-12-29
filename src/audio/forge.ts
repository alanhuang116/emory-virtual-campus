/**
 * Loops that are computed instead of downloaded: tyres on every ground, the freewheel, a diesel engine, the four blades of a small drone. They are made beside the page (forge.worker.ts), or when one is needed before that.
 * Everything wraps round, filters included, so none of them has a join.
 */
const SR = 24000;
export const LOOPS = ['hum', 'diesel', 'knock', 'tick-1', 'tick-2', 'tick-3', 'grit', 'bricks', 'grass', 'rotor'] as const;
export type Loop = (typeof LOOPS)[number];
/** Metres a second at which the freewheel of each loop turns, and metres of brick pavement or beats a second in the others. */
export const TICKS = [1.7, 3.4, 6.8], BRICK = 0.2, BRICKS_AT = 4, IDLE = 650;
/** Teeth of the freewheel, metres round the wheel. */
const TEETH = 18, ROUND = 2.12;

type Wave = Float32Array;
const wave = (seconds: number): Wave => new Float32Array(Math.round(seconds * SR));
/** A one-pole filter that goes round twice: the second time it is in the state it had at the end, so the loop stays a loop. */
function low(y: Wave, hz: number): Wave { const a = 1 - Math.exp((-2 * Math.PI * hz) / SR); let s = 0; for (let k = 0; k < 2; k++) for (let i = 0; i < y.length; i++) { s += a * (y[i] - s); if (k) y[i] = s; } return y; }
function high(y: Wave, hz: number): Wave { const l = low(y.slice(), hz); for (let i = 0; i < y.length; i++) y[i] -= l[i]; return y; }
/** To −26 dB, like the recorded loops. */
function level(y: Wave, rms = 0.05): Wave { let s = 0; for (const v of y) s += v * v; const k = rms / Math.sqrt(s / y.length + 1e-12); for (let i = 0; i < y.length; i++) y[i] *= k; return y; }

/** Adds a short sound of `n` seconds at `at` seconds, round the end if need be. */
function put(y: Wave, at: number, n: number, f: (t: number) => number): void { const i0 = Math.round(at * SR), m = Math.round(n * SR), l = y.length; for (let i = 0; i < m; i++) y[(i0 + i) % l] += f(i / SR); }

const MAKE = {
  /** Rubber on a road. */
  hum(r: () => number): Wave { const y = wave(2.6); for (let i = 0; i < y.length; i++) y[i] = r() - 0.5; return level(high(low(low(y, 2600), 5200), 130)); },
  /** Sand and small stones under the tread. */
  grit(r: () => number): Wave { const y = wave(2.3); for (let k = 0; k < 1500; k++) { const g = Math.exp(1.05 * (r() + r() + r() - 1.5)), d = 0.0001 + 0.0003 * r(); put(y, r() * 2.3, 0.0022, (t) => (r() - 0.5) * g * Math.exp(-t / d)); } return level(high(y, 900)); },
  /** Blades and leaves that brush past: many soft strokes. */
  grass(r: () => number): Wave { const y = wave(2.9); for (let k = 0; k < 330; k++) { const n = 0.018 + 0.045 * r(), g = Math.exp(1.2 * (r() + r() - 1)); put(y, r() * 2.9, n, (t) => (r() - 0.5) * g * Math.sin((Math.PI * t) / n) ** 2); } return level(high(low(y, 5200), 650)); },
  /** One small blow for every brick. */
  bricks(r: () => number): Wave { const every = BRICK / BRICKS_AT, y = wave(26 * every); for (let k = 0; k < 26; k++) { const g = 0.55 + 0.75 * r(), f = 190 + 70 * r(); put(y, (k + 0.16 * r()) * every, 0.03, (t) => g * (Math.sin(2 * Math.PI * f * t) * Math.exp(-t / 0.0065) + (r() - 0.5) * Math.exp(-t / 0.0016))); } return level(y); },
  /** A joint between two slabs, once, with silence after it. */
  knock(r: () => number): Wave { const y = wave(0.12); put(y, 0.002, 0.1, (t) => Math.min(1, t / 0.001) * (Math.sin(2 * Math.PI * 128 * t) * Math.exp(-t / 0.016) + 0.5 * Math.sin(2 * Math.PI * 310 * t) * Math.exp(-t / 0.006) + 0.5 * (r() - 0.5) * Math.exp(-t / 0.0022))); return level(y, 0.09); },
  /** The pawls fall into the teeth, two turns of the wheel; no two teeth sound alike, and each turn repeats the last. */
  tick(r: () => number, v: number): Wave { const n = 2 * TEETH, every = ROUND / TEETH / v, y = wave(n * every), g = Array.from({ length: TEETH }, () => 0.62 + 0.5 * r()), p = Array.from({ length: TEETH }, () => 0.97 + 0.06 * r()), w = 2 * Math.PI;
    for (let k = 0; k < n; k++) { const q = p[k % TEETH], a = g[k % TEETH] * (0.93 + 0.14 * r()); put(y, k * every, 0.02, (t) => a * Math.min(1, t / 0.0001) * (Math.sin(w * 2750 * q * t) * Math.exp(-t / 0.0021) + 0.8 * Math.sin(w * 4300 * q * t) * Math.exp(-t / 0.0013) + 0.55 * Math.sin(w * 6250 * q * t) * Math.exp(-t / 0.0009) + 0.4 * Math.sin(w * 1060 * t) * Math.exp(-t / 0.004))); } let m = 0; for (const s of y) m = Math.max(m, Math.abs(s)); for (let i = 0; i < y.length; i++) y[i] *= 0.4 / m; return y; },
  /** Four propellers of two blades each: every one a tone of its own with many others above it, none quite steady, so that together they beat; and the air they cut. */
  rotor(r: () => number): Wave { const n = 2 * SR, y = wave(2), w = 2 * Math.PI, N = 512, h = low(high(Float32Array.from({ length: n }, () => r() - 0.5), 900), 5200), sum = [0, 0, 0, 0];
    for (const [q, f] of [357, 366, 375, 389].entries()) { const one = new Float32Array(N + 1); for (let k = 1; k < 17; k++) { const a = (k ** -0.85) * (0.65 + 0.7 * r()), p = w * r(); for (let i = 0; i <= N; i++) one[i] += a * Math.sin((w * k * i) / N + p); } const m = 1 + q, b = 0.14 + 0.1 * r(), p = w * r(), v = 1 + Math.floor(3 * r()), s = w * r(); sum[q] = p; for (let i = 0; i < n; i++) { const t = i / n, c = (f * t + b * Math.sin(w * m * t + p) + 4) % 1, x = c * N, j = x | 0; y[i] += (one[j] + (one[j + 1] - one[j]) * (x - j)) * (1 + 0.16 * Math.sin(w * v * t + s)) + h[i] * 2.6 * (1 + 0.6 * Math.sin(w * 2 * c)); } } return level(low(y, 6500)); },
  /** Six cylinders, four strokes, eight working cycles at idle: each cylinder has its own strength. */
  diesel(r: () => number): Wave { const every = 120 / IDLE / 6, y = wave(48 * every), g = [1, 0.86, 1.1, 0.92, 1.06, 0.9], w = 2 * Math.PI;
    for (let k = 0; k < 48; k++) { const a = g[k % 6] * (0.95 + 0.1 * r()), f = 58 + 5 * r(); put(y, k * every + 0.0012 * r(), 0.11, (t) => a * Math.min(1, t / 0.002) * (Math.sin(w * f * t) * Math.exp(-t / 0.026) + 0.55 * Math.sin(w * 2.1 * f * t + 1) * Math.exp(-t / 0.015) + 0.28 * Math.sin(w * 4.6 * f * t) * Math.exp(-t / 0.008) + 0.42 * (r() - 0.5) * Math.exp(-t / 0.0026))); } return level(y); },
};

/** One loop, ten milliseconds on a desk and sixty on a telephone. */
export function shape(name: Loop, r: () => number): Wave { const i = name.startsWith('tick') ? Number(name[5]) - 1 : -1; return i >= 0 ? MAKE.tick(r, TICKS[i]) : MAKE[name as 'hum'](r); }

export class Forge {
  private kept = new Map<Loop, AudioBuffer>(); private asked = false;
  constructor(private random: () => number) {}
  get(name: Loop): AudioBuffer { return this.kept.get(name) ?? this.keep(name, shape(name, this.random)); }
  private keep(name: Loop, y: Wave): AudioBuffer { const b = new AudioBuffer({ length: y.length, numberOfChannels: 1, sampleRate: SR }); b.getChannelData(0).set(y); this.kept.set(name, b); return b; }
  /** All of them, made beside the page: else the first ride, or the first car that passes, begins with a jolt. */
  prepare(): void {
    if (this.asked) return; this.asked = true;
    try { const w = new Worker(new URL('./forge.worker.ts', import.meta.url), { type: 'module', name: 'sounds' }); let left = LOOPS.length; w.onmessage = (e: MessageEvent<{ name: Loop; y: Wave }>) => { if (!this.kept.has(e.data.name)) this.keep(e.data.name, e.data.y); if (!--left) w.terminate(); }; w.onerror = () => w.terminate(); } catch { /* then each is made when it is needed */ }
  }
}
