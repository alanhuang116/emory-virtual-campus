/**
 * Faces: eight shapes that are added up (tools/characters/build_people.py makes them from the scans).  Lips follow a stretch of talk that was spelled out once, sound by sound;
 * everybody who speaks is somewhere else in it.  A smile, raised brows and narrowed eyes come from what somebody is doing.
 */
export const enum Mien { Open, Wide, Round, Press, Teeth, Smile, Brow, Frown }
export const MIENS = 8;

/** Lips for each sound: open, wide, round, pressed together, teeth on the lip; and how long it lasts in hundredths of a second. */
const SOUNDS: Record<string, number[]> = {
  a: [0.52, 0.16, 0, 0, 0, 12], e: [0.26, 0.42, 0, 0, 0, 9], i: [0.14, 0.58, 0, 0, 0, 8], y: [0.1, 0.6, 0, 0, 0, 8], o: [0.34, 0, 0.62, 0, 0, 12], u: [0.12, 0, 0.8, 0, 0, 10], w: [0.05, 0, 0.9, 0, 0, 6], r: [0.12, 0, 0.35, 0, 0.1, 6],
  m: [0, 0, 0, 0.9, 0, 8], b: [0, 0, 0, 1, 0, 6], p: [0, 0, 0, 1, 0, 7], f: [0.04, 0.1, 0, 0, 0.9, 8], v: [0.04, 0.1, 0, 0, 0.8, 6], s: [0.05, 0.3, 0, 0, 0.35, 8], z: [0.05, 0.3, 0, 0, 0.3, 7], c: [0.08, 0.1, 0.3, 0, 0.3, 7], j: [0.08, 0, 0.4, 0, 0.25, 7],
  t: [0.1, 0.2, 0, 0, 0.15, 5], d: [0.12, 0.2, 0, 0, 0.1, 5], n: [0.14, 0.2, 0, 0, 0, 6], l: [0.2, 0.2, 0, 0, 0, 6], h: [0.24, 0.1, 0, 0, 0, 5], k: [0.18, 0.15, 0, 0, 0, 5], g: [0.18, 0.12, 0, 0, 0, 5], x: [0.1, 0.25, 0, 0, 0.3, 9], q: [0.1, 0, 0.4, 0, 0, 6],
};
const TALK = `so the lab moved to thursday, which is fine by me. i mean, we still have to finish the poster before noon, but most of it is there. did you see the leaves on the quad this morning? it was beautiful, really.
 anyway, i was thinking we could grab a coffee first, and then walk over together. my roommate said the line was not that long. oh, and bring the book, would you? the blue one. we need it for the last two pages, maybe three.
 no, i have not heard back from him yet. he usually answers by friday. but you know what, it is going to work out, it always does. how was your weekend, by the way?`;
const RATE = 50, CHANNELS = 5;

/** Sampled fifty times a second; neighbouring sounds run into each other, as lips cannot jump. Without `pauses` one word follows the other: a voice that is really heard brings its own. */
const spell = (pauses: boolean): Float32Array => {
  const at: number[][] = []; let seed = 7; const rnd = (): number => (seed = (seed * 16807) % 2147483647) / 2147483647; let loud = 1;
  for (const c of TALK) {
    if (c === ' ' || c === '\n') { loud = 0.72 + rnd() * 0.5; continue; } if (c === ',' || c === '.' || c === '?') { for (let i = !pauses ? 0 : c === ',' ? 0.24 + rnd() * 0.2 : 0.5 + rnd() * 0.7; i > 0; i -= 1 / RATE) at.push([0, 0, 0, 0, 0]); continue; }
    const s = SOUNDS[c]; if (!s) continue; for (let i = (s[5] / 100) * (0.8 + rnd() * 0.4); i > 0; i -= 1 / RATE) at.push([s[0] * loud, s[1] * loud, s[2] * loud, s[3], s[4]]);
  }
  const n = at.length, out = new Float32Array(n * CHANNELS), K = [0.06, 0.12, 0.2, 0.24, 0.2, 0.12, 0.06]; for (let i = 0; i < n; i++) for (let c = 0; c < CHANNELS; c++) { let v = 0; for (let k = 0; k < 7; k++) v += K[k] * at[(i + k - 3 + n) % n][c]; out[i * CHANNELS + c] = v; } return out;
}, track = spell(true); let words: Float32Array | null = null;

/** The lips `t` seconds into the talk, `w` 0 … 1 as loud, added to `out` from `o` on. */
function lips(track: Float32Array, t: number, w: number, out: Float32Array, o: number): void {
  const n = track.length / CHANNELS, x = (t * RATE) % n, i = Math.floor(x), f = x - i, a = i * CHANNELS, b = ((i + 1) % n) * CHANNELS; for (let c = 0; c < CHANNELS; c++) out[o + c] += (track[a + c] * (1 - f) + track[b + c] * f) * w;
}

/** What is in one face now; eased, so that nothing jumps. */
export class Face {
  /** 0 … 1: how much of the voice is there; the rest are the shapes of the same name. */ private voice = 0; private smile = 0; private brow = 0; private frown = 0; private open = 0; /** Radians for the jaw bone. */ jaw = 0; /** For test pages: these eight weights and nothing else. */ pin: readonly number[] | null = null;
  /** A voice that is really heard: how loud it is at this moment, 0 … 1, below 0 once it is over. As long as it is there the mouth opens with it, and is shut when it is silent. */ follow: (() => number) | null = null; private real = 0; private said = 0;
  /** `at`: where in the talk they are, seconds. Eight weights go to `out` from `o` on; `jaws`: what each of them does to the jaw. */
  show(dt: number, speaking: boolean, at: number, smile: number, brow: number, frown: number, open: number, jaws: readonly number[] | undefined, out: Float32Array, o: number): void {
    const k = 1 - Math.exp(-6 * dt); const q = this.follow ? this.follow() : -1; if (q < 0) this.follow = null; else { this.real = 1; this.said += q > 0.05 ? dt : 0; } if (q < 0 && (speaking || this.voice < 0.02)) this.real = 0; this.voice += ((q >= 0 ? q : speaking ? 1 : 0) - this.voice) * (1 - Math.exp((q >= 0 ? -36 : -14) * dt)); this.smile += (smile - this.smile) * k; this.brow += (brow - this.brow) * k; this.frown += (frown - this.frown) * k; this.open += (open - this.open) * k * 1.4;
    for (let i = 0; i < MIENS; i++) out[o + i] = 0; if (this.voice > 0.01) { if (this.real) { lips((words ??= spell(false)), this.said, this.voice, out, o); out[o + Mien.Open] = out[o + Mien.Open] * 0.6 + 0.26 * this.voice; } else lips(track, at, this.voice, out, o); } const s = this.smile; out[o + Mien.Open] = Math.max(out[o + Mien.Open], this.open); const glad = Math.max(0, s - 0.55); out[o + Mien.Wide] = out[o + Mien.Wide] * (1 - 0.5 * s) + glad * 0.55; out[o + Mien.Teeth] += glad * 0.3; out[o + Mien.Smile] = s * 1.55 * (1 - 0.35 * out[o + Mien.Round]); out[o + Mien.Brow] = Math.max(0, this.brow); out[o + Mien.Frown] = Math.max(this.frown, -this.brow, glad * 0.5);   // whoever is really glad shows teeth and narrows the eyes
    if (this.pin) for (let i = 0; i < MIENS; i++) out[o + i] = this.pin[i]; let j = 0; for (let i = 0; i < MIENS; i++) j += out[o + i] * (jaws ? jaws[i] : JAWS[i]); this.jaw = j;
  }
}
/** The jaw of somebody whose face is not here yet. */
const JAWS = [0.24, 0.05, 0.055, 0, -0.03, 0, 0, 0];
