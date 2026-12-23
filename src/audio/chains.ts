import type { Shot } from './bank.ts';

/**
 * Nodes that are made once and lent out for one short sound after the other. Making them anew for every footstep, and throwing them away again, held a weak phone up
 * for two milliseconds and more at each step; now only the source itself is new, which can play no more than once and goes away by itself when it is over.
 */
export class Pool<T> {
  private all: { it: T; until: number }[] = [];
  /** `ready`: so many are made at once, for the first sounds. More follow when more sound at the same time. */
  constructor(private ac: BaseAudioContext, private make: () => T, ready = 0) { while (ready-- > 0) this.all.push({ it: make(), until: -1 }); }
  /** One that nobody uses, lent until that time of the context. */
  take(until: number): T { const now = this.ac.currentTime; let e: { it: T; until: number } | undefined; for (const x of this.all) if (x.until < now) { e = x; break; } if (!e) this.all.push((e = { it: this.make(), until })); e.until = until; return e.it; }
  /** How many are in use. */
  get busy(): number { const now = this.ac.currentTime; let n = 0; for (const x of this.all) if (x.until >= now) n++; return n; }
}

/** Seconds after the end of a sound in which its filter fades away. */
export const TAIL = 0.06;

/** What lies between a short sound and the mixing desk: how bright it is, how loud, and from which side it comes. */
export class Chain {
  readonly into: BiquadFilterNode; private g: GainNode; private p: StereoPannerNode; private hz = 0; private v = 1; private side = 0;
  constructor(ac: BaseAudioContext, out: AudioNode, q: number) { this.into = ac.createBiquadFilter(); this.g = ac.createGain(); this.p = ac.createStereoPanner(); this.into.type = 'lowpass'; this.into.Q.value = q; this.into.connect(this.g).connect(this.p).connect(out); }
  /** Written only where something changes: each value costs the page a little. */
  set(hz: number, v: number, side: number): this { if (hz !== this.hz) this.into.frequency.value = this.hz = hz; if (v !== this.v) this.g.gain.value = this.v = v; if (side !== this.side) this.p.pan.value = this.side = side; return this; }
}

/** At once and for good: whatever an earlier sound has left behind on the way is dropped. (Firefox ignores a plain `value =` as long as there is any of that.) */
export function put(p: AudioParam, v: number, now: number): void { p.cancelScheduledValues(0); p.setValueAtTime(v, now); }

/** Play a sound once. `when` in the time of the context, 0 for now. */
export function shoot(ac: BaseAudioContext, shot: Shot, rate: number, into: AudioNode, when = 0): void { const s = ac.createBufferSource(); s.buffer = shot.buffer; if (rate !== 1) s.playbackRate.value = rate; s.connect(into); s.start(when, shot.at, shot.length); }
