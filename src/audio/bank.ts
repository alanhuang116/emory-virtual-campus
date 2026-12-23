import { ask } from '../ui/ask.ts';
import META from './sounds.json';

/** The sound files (built by tools/audio/build.py): each holds several sounds, short ones side by side, loops with a margin at both ends. */
export type Pack = keyof typeof META;
export interface Shot { buffer: AudioBuffer; at: number; length: number }
interface PackInfo { file: string; rate: number; burst: number; items: Record<string, number[]> }
const INFO = META as unknown as Record<Pack, PackInfo>;
/** A browser that can play nothing of all this (Safari before 14.1): then nothing is fetched, and the campus stays quiet. */
export const MUTE = typeof AudioContext !== 'function' || typeof OfflineAudioContext !== 'function';
/** Seconds over which the end of a loop flows into its beginning. */
const SEAM = 0.2;

export class Bank {
  private asked = new Map<Pack, Promise<boolean>>(); private shots = new Map<string, Shot>(); private loops = new Map<string, AudioBuffer>(); private kinds = new Map<string, string[]>();
  /** `lean`: a small device; then sounds are kept at a lower rate, and fewer takes of each. */
  constructor(private url: (path: string) => string, private lean: () => boolean = () => false) {}

  /** Fetch and decode once. Resolves false when that fails: a missing sound is never an error for the visitor. */
  load(name: Pack): Promise<boolean> { if (MUTE) return Promise.resolve(false); let p = this.asked.get(name); if (!p) { p = this.get(name).catch((e) => { console.warn(`sound ${name}`, e); return false; }); this.asked.set(name, p); } return p; }
  shot(name: string): Shot | null { return this.shots.get(name) ?? null; }
  loop(name: string): AudioBuffer | null { return this.loops.get(name) ?? null; }
  /** All takes of one sound: `concrete` gives concrete-1, concrete-2 … */
  takes(kind: string): readonly string[] { return this.kinds.get(kind) ?? []; }

  private async get(name: Pack): Promise<boolean> {
    const p = INFO[name], url = this.url(p.file), init: RequestInit & { priority?: string } = { priority: 'low' }; if (url.includes('?')) init.cache = 'force-cache';
    const bytes = await ask(url, (r) => r.arrayBuffer(), init);
    // An offline context decodes without asking for permission to play, and at the file's own rate, which saves a third of the memory.
    const lean = this.lean(), takes = !lean ? 99 : name === 'birds' ? 1 : 4, buffer = await quiet(lean ? Math.min(p.rate, 22050) : p.rate).decodeAudioData(bytes), x = buffer.getChannelData(0), sr = buffer.sampleRate; let peak = 0, found = p.burst;
    for (let i = 0, n = Math.min(x.length, Math.round(0.25 * sr)); i < n; i++) { const a = Math.abs(x[i]); if (a > peak) { peak = a; found = i / sr; } } const off = peak > 0.2 ? found - p.burst : 0;
    for (const [k, v] of Object.entries(p.items)) {
      if (v.length === 3) { this.loops.set(k, cut(x, sr, v[0] + off, v[1] + off)); continue; } const kind = k.replace(/-\d+$/, ''), l = this.kinds.get(kind), at = Math.max(0, v[0] + off - 0.002), length = v[1] + 0.02; if ((l?.length ?? 0) >= takes) continue;
      this.shots.set(k, lean ? { buffer: piece(x, sr, at, length), at: 0, length } : { buffer, at, length }); if (l) l.push(k); else this.kinds.set(kind, [k]);
    }
    return true;
  }
}

/** A context that only decodes, at the rate asked for where the browser can do that. */
function quiet(rate: number): OfflineAudioContext { try { return new OfflineAudioContext(1, 1, rate); } catch { return new OfflineAudioContext(1, 1, 44100); } }
function piece(x: Float32Array, sr: number, at: number, length: number): AudioBuffer { const a = Math.round(at * sr), n = Math.max(1, Math.min(x.length - a, Math.round(length * sr))), b = new AudioBuffer({ length: n, numberOfChannels: 1, sampleRate: sr }); b.getChannelData(0).set(x.subarray(a, a + n)); return b; }
/** One turn of a loop in a buffer of its own. The sound goes on for a while after `to` and is then the same as after `from`: fading from one to the other leaves no join at all. */
function cut(x: Float32Array, sr: number, from: number, to: number): AudioBuffer {
  const a = Math.round(from * sr), n = Math.round((to - from) * sr), m = Math.round(SEAM * sr), b = new AudioBuffer({ length: n, numberOfChannels: 1, sampleRate: sr }), y = b.getChannelData(0); y.set(x.subarray(a, a + n));
  for (let i = 0; i < m; i++) { const w = i / m; y[i] = x[a + i] * w + (x[a + n + i] ?? 0) * (1 - w); } return b;
}
