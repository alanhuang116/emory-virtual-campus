import type { Text } from '../ui/host.ts';
import type { AudioSystem } from './audio.ts';

/*
 * The voices of the campus: the people one meets, and a guide who reads the pages. Which words are recorded, by whom and how is decided in tools/voice; this file and that one share the
 * functions of the first part, so what is asked for here is what was recorded there.
 */

// ---- shared with tools/voice/lines.mjs: pure, no page, no sound ------------------------------------------------------------
export type Lang = 'en' | 'zh';
/** Two young women, two young men, an older man and an older woman (professors, staff, visitors), and the guide. */
export type Cast = 'f1' | 'f2' | 'm1' | 'm2' | 'p1' | 'p2' | 'g';
export const EVERYBODY: readonly Cast[] = ['f1', 'f2', 'm1', 'm2', 'p1', 'p2'];
/** The name of a recording: 53 bits made of the words themselves. Words that have been changed since have another name and therefore no recording: nothing wrong can ever be said. */
export function key(words: string): string {
  const s = words.trim(); let a = 0xdeadbeef, b = 0x41c6ce57; for (let i = 0; i < s.length; i++) { const c = s.charCodeAt(i); a = Math.imul(a ^ c, 2654435761); b = Math.imul(b ^ c, 1597334677); }
  a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909); b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909); return (4294967296 * (2097151 & b) + (a >>> 0)).toString(36);
}
/** Who records a line of the conversations, by its id: one woman and one man of the students, and one of the older two unless only a student would say it. `by:f1` among the tags: only this one, for it belongs to somebody with a name. */
export function cast(id: string, tags: readonly string[]): readonly Cast[] {
  const own = tags.find((t) => t.startsWith('by:')); if (own) return [own.slice(3) as Cast]; if (tags.some((t) => t === 'faculty' || t === 'staff' || t === 'visitor')) return ['p1', 'p2']; const n = parseInt(key(id).slice(-3), 36) >> 1, two: Cast[] = [n & 1 ? 'f1' : 'f2', n & 2 ? 'm1' : 'm2']; if (!tags.includes('student')) two.push(n & 4 ? 'p1' : 'p2'); return two;
}
/** Sentence by sentence. */
export const sentences = (s: string, lang: Lang): string[] => (s.match(lang === 'zh' ? /[^。！？]+[。！？]+[”’）]*/g : /[^.!?]+[.!?]+["”’)]*\s*/g) ?? [s]).map((x) => x.trim()).filter(Boolean);
/** What the guide reads on the page of a place, piece by piece: its name and lead, the story, the tip. */
export const chapters = (p: { name: Text; summary: Text; about: Text; visitorTip?: Text }, lang: Lang): string[] => [titled(p.name, p.summary, lang), ...p.about[lang].split(/\n\s*\n/), p.visitorTip?.[lang] ?? ''].map((x) => x.trim()).filter(Boolean);
/** Two or three sentences at a time: nobody reads a paragraph in the lower third of a screen. */
export function pages(t: Text): Text[] {
  const cut = (s: string, re: RegExp, max: number): string[] => { const out: string[] = []; let b = ''; for (const p of s.match(re) ?? [s]) { if (b && b.length + p.length > max) { out.push(b.trim()); b = ''; } b += p; } if (b.trim()) out.push(b.trim()); return out; }, en = cut(t.en, /[^.!?]+[.!?]+["”’)]*\s*/g, 190), zh = cut(t.zh, /[^。！？]+[。！？]+[”’）]*/g, 80), n = Math.max(en.length, zh.length), fold = (l: string[], sep: string): string[] => { if (l.length === n) return l; const o: string[] = []; for (let i = 0; i < n; i++) o.push(l.slice(Math.floor((i * l.length) / n), Math.max(Math.floor((i * l.length) / n) + 1, Math.floor(((i + 1) * l.length) / n))).join(sep)); return o; };
  const a = fold(en, ' '), b = fold(zh, ''); return a.map((x, i) => ({ en: x, zh: b[i] }));
}
/** A heading and the words under it, as one recording. */
export const titled = (name: Text, words: Text, lang: Lang): string => `${name[lang]}\n${words[lang]}`;

// ---- on the campus -------------------------------------------------------------------------------------------------------------
interface Spot { x: number; y: number; z: number }
/**
 * Whoever speaks. `head`: where the words come from, `ears`: the visitor's feet, both live; the guide has neither and is simply there.
 * `pitch`: a little higher or lower than the recording, so that two people with one voice are still two.
 */
export interface Speaker { cast: Cast; pitch?: number; head?(): Spot | null; ears?: Spot }
interface Part { file: string; seconds: number; /** Silence before it, longer than usual: words in between are only to be read. */ rest?: number }
/** `loud`: 0 … 1, fifty times a second, for the lips. */
interface Clip { sound: AudioBuffer; loud: Float32Array }
interface Mouth { tone: BiquadFilterNode; far: GainNode; pan: PannerNode }
/** Somebody is speaking, or about to. `heard`: what has been handed to the sound card, in the time of its clock. `before` and `all`: seconds that have been said, and of everything. */
interface Act { ac: BaseAudioContext; gain: GainNode; who: Speaker | null; mouth: Mouth | null; pitch: number; heard: { from: number; to: number; clip: Clip; node: AudioBufferSourceNode }[]; aimed: number; over: boolean; before: number; all: number }
/** The guide reads a page: which one, and whether he is on his way, speaks, or has nothing to say. */
export interface Telling { readonly id: string; readonly state: 'comes' | 'speaks' | 'none' }

const HZ = 50, SEATS: readonly Cast[] = [...EVERYBODY, 'g'], GONE = Symbol('gone'), wait = (ms: number) => new Promise<void>((f) => setTimeout(f, ms));
/** A line that has not come by then, in milliseconds, stays in writing: it has been read. */
const LATE = 2600;
/** Loudness of the two ways to the ear, over the level at which everything was recorded. A head in between makes somebody who stands there a little louder than he is, so both come out alike. */
const NEAR = 0.85, THERE = 0.9;
/** No sound at all in this browser. */
const DUMB = typeof AudioContext !== 'function' || typeof OfflineAudioContext !== 'function';
const small = (): boolean => typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches;
/** The lower half of a name, as it stands in the list. */
const low = (k: string): number => parseInt(k, 36) % 4294967296;
/** A file, and once more when the line was bad. Other apps forbid their pages to play an address, but a page may fetch, and decode what it has fetched. */
async function get(url: string, init: RequestInit & { priority?: string }): Promise<ArrayBuffer> {
  for (let n = 0; ; n++) try { const r = await fetch(url, init); if (r.ok) return await r.arrayBuffer(); throw r.status === 404 || r.status === 410 ? GONE : new Error(`${url}: HTTP ${r.status}`); } catch (e) { if (e === GONE || n) throw e; await wait(350); }
}
/** A context that only decodes: it needs nobody's leave, and at the rate of the files it takes half of the memory. */
function decoder(): OfflineAudioContext { try { return new OfflineAudioContext(1, 1, 24000); } catch { return new OfflineAudioContext(1, 1, 44100); } }
/** How far a mouth opens: by loudness, against the loud syllables of the same recording; pauses and breaths are 0. */
export function loudness(x: Float32Array, rate: number): Float32Array {
  const n = rate / HZ, m = Math.max(1, Math.ceil(x.length / n)), e = new Float32Array(m), out = new Float32Array(m);
  for (let i = 0; i < m; i++) { const a = Math.max(0, Math.round((i - 0.25) * n)), b = Math.min(x.length, Math.round((i + 1.25) * n)); let s = 0; for (let k = a; k < b; k++) s += x[k] * x[k]; e[i] = Math.sqrt(s / Math.max(1, b - a)); }
  const top = Float32Array.from(e).sort()[Math.floor(m * 0.92)] || 1e-6; for (let i = 0; i < m; i++) e[i] = Math.min(1, Math.max(0, 1 + (20 * Math.log10(e[i] / top + 1e-6)) / 26)) ** 1.3;
  for (let i = 0; i < m; i++) { const v = (e[Math.max(0, i - 1)] + 2 * e[i] + e[Math.min(m - 1, i + 1)]) / 4; out[i] = v < 0.06 ? 0 : v; } return out;
}

/**
 * Plays the recordings. One voice at a time: whoever begins makes the one before stop. A line without a recording, without a connection or without permission is simply not heard: nothing here throws, and nobody waits for it.
 * Nothing is fetched before the first word is to be heard: then the list of what there is, that line, and quietly what may be said next.
 */
class Voices {
  /** Where the recordings lie; tests put them elsewhere. */ root = ''; private audio: AudioSystem | null = null; private act: Act | null = null; private tale: Telling | null = null; private own: { ac: AudioContext; out: GainNode } | null = null;
  /** Until then (performance.now) nobody tries: there was no connection, or, for good, there are no recordings at all. */ private rest = 0;
  private mouths: Mouth[] = []; private ear: GainNode | null = null; private at: BaseAudioContext | null = null;
  private lists: Partial<Record<Lang, Partial<Record<Cast, Map<number, number>>>>> = {}; private asked: Partial<Record<Lang, Promise<void>>> = {}; private raw = new Map<string, Promise<ArrayBuffer>>(); private clips = new Map<string, Promise<Clip>>();
  /** Called when the guide sets out, begins, ends or finds nothing. */ readonly on = new Set<() => void>(); /** The last lines that were heard, for tests. */ readonly log: { cast: Cast; words: string; files: string[]; at: number }[] = []; /** And those that nobody has recorded, or not with that voice. */ readonly missed = new Set<string>();
  /** The game's sound (src/audio/audio.ts): its desk, its volumes, the lens as an ear. Whoever opens a page or is set down elsewhere hears nobody any more. */
  attach(a: object): void { const on = (this.audio = a as AudioSystem)['ctx']?.events; on?.on('ui:mode', () => this.stop()); on?.on('player:teleport', () => this.stop()); }

  // ---- what there is ----
  private url(f: string): string { return (this.root || `${import.meta.env.BASE_URL}voice/`) + f; }
  /** The list, once for each language: for every voice how many recordings, the lower halves of their names, their lengths in hundredths of a second. */
  private list(lang: Lang): Promise<void> {
    return (this.asked[lang] ??= get(this.url(`index.${lang}.bin`), { cache: 'no-cache' }).then((b) => {
      const v = new DataView(b), l: Partial<Record<Cast, Map<number, number>>> = {}; let at = 0;
      for (const s of SEATS) { const n = v.getUint32(at, true), m = new Map<number, number>(); at += 4; for (let i = 0; i < n; i++) m.set(v.getUint32(at + i * 4, true), v.getUint16(at + n * 4 + i * 2, true) / 100); at += n * 4 + (n + (n & 1)) * 2; l[s] = m; } this.lists[lang] = l;
    }).catch((e) => { if (e === GONE || e instanceof RangeError) this.rest = Infinity; else delete this.asked[lang]; throw e; }));
  }
  /** Might this voice say these words? As long as the list is not here: as it was meant to be recorded. */
  may(c: Cast, id: string, tags: readonly string[], words: string, lang: Lang): boolean { const l = this.lists[lang]?.[c]; return l ? l.has(low(key(words))) : cast(id, tags).includes(c); }
  /** The recordings for these words: one; or, for a way that was put together a moment ago, those of its sentences that there are. */
  private parts(c: Cast, words: string, lang: Lang): Part[] {
    const l = this.lists[lang]?.[c]; if (!l) return []; const one = (w: string): Part | null => { const k = key(w), seconds = l.get(low(k)); return seconds ? { file: `${lang}-${c}/${k}.mp3`, seconds } : null; }, all = one(words); if (all) return [all];
    const s = sentences(words, lang), out: Part[] = []; let gone = false; for (let i = 0; i < s.length; ) { let j = s.length, p: Part | null = null; while (j > i && !(p = one(s.slice(i, j).join(lang === 'zh' ? '' : ' ')))) j--; if (p) out.push(gone && out.length ? { ...(p as Part), rest: 0.55 } : p); gone = !p; i = Math.max(j, i + 1); } return out;
  }
  /** Seconds that these words take when they are spoken, if they are and if that is known. */
  length(who: Speaker, words: string, lang: Lang): number | null { const p = this.desk(true) ? this.parts(who.cast, words, lang) : []; return p.length ? p.reduce((a, b) => a + b.seconds, 0) / (who.pitch ?? 1) : null; }
  private load(p: Part, priority: 'high' | 'low'): Promise<ArrayBuffer> { let b = this.raw.get(p.file); if (!b) { b = get(this.url(p.file), { priority }); this.raw.set(p.file, b); b.catch(() => this.raw.delete(p.file)); for (const k of this.raw.keys()) if (this.raw.size > 16) this.raw.delete(k); else break; } return b; }
  /** Fetched and decoded. A phone keeps the last four. */
  private clip(p: Part): Promise<Clip> {
    let c = this.clips.get(p.file); if (c) this.clips.delete(p.file); else { c = this.load(p, 'high').then(async (b) => { this.raw.delete(p.file); const sound = await decoder().decodeAudioData(b); return { sound, loud: loudness(sound.getChannelData(0), sound.sampleRate) }; }); c.catch(() => this.clips.delete(p.file)); }
    this.clips.set(p.file, c); for (const k of this.clips.keys()) if (this.clips.size > (small() ? 4 : 10)) this.clips.delete(k); else break; return c;
  }
  /** Perhaps the next words of a conversation: fetched while the present ones are heard. */
  ahead(c: Cast, words: string, lang: Lang): void { if (this.desk(true) && !(navigator as { connection?: { saveData?: boolean } }).connection?.saveData) void this.list(lang).then(() => { for (const p of this.parts(c, words, lang)) if (!this.clips.has(p.file)) void this.load(p, 'low').catch(() => {}); }).catch(() => {}); }
  /** Is there anything to be heard at the moment: sound, a volume, recordings. */
  get able(): boolean { return !!this.desk(false); }
  /** Nobody will ever be heard: this browser has no sound, or the site no recordings. */
  get deaf(): boolean { return DUMB || this.rest === Infinity; }

  // ---- how it gets to the ear ----
  /** The game's desk, when anything may be heard at all. */
  private desk(running: boolean): { ac: BaseAudioContext; people: AudioNode; master: AudioNode; hrtf: boolean } | null {
    const a = this.audio, d = a?.['desk'], v = a?.['volume']; if (DUMB || !d || !v || performance.now() < this.rest || v.people <= 0 || v.master <= 0 || (running && (d.ac as AudioContext).state !== 'running')) return null; if (this.at !== d.ac) { this.at = d.ac; this.mouths = []; this.ear = null; }
    return { ac: d.ac, people: d.bus.people, master: d.master, hrtf: d.birds.hrtf };
  }
  /** Two are enough: one may still be fading when the other begins. */
  private mouth(d: { ac: BaseAudioContext; people: AudioNode; hrtf: boolean }): Mouth {
    let m = this.mouths.length > 1 ? this.mouths.shift()! : null; if (!m) { m = { tone: d.ac.createBiquadFilter(), far: d.ac.createGain(), pan: d.ac.createPanner() }; m.tone.type = 'lowpass'; m.tone.Q.value = 0.2; m.pan.distanceModel = 'linear'; m.pan.rolloffFactor = 0; m.tone.connect(m.far).connect(m.pan).connect(d.people); }
    this.mouths.push(m); const model = d.hrtf ? 'HRTF' : 'equalpower'; if (m.pan.panningModel !== model) m.pan.panningModel = model; return m;
  }
  /** The guide speaks beside the visitor: not from a place, and not from behind the curtain that lies over the campus while a page is open. As loud as the people are set. */
  private beside(d: { ac: BaseAudioContext; master: AudioNode }): GainNode { if (!this.ear) { this.ear = d.ac.createGain(); this.ear.gain.value = NEAR * this.audio!['gain']('people'); this.ear.connect(d.master); } return this.ear; }
  /** Where the voice comes from. On which side, the lens decides; how far away, the visitor himself: seen from behind his back he is no further from those he talks to. */
  private aim(a: Act, tc: number): void {
    const w = a.who, m = a.mouth, e = this.audio?.['ear'], h = w?.head?.(), p = w?.ears, now = a.ac.currentTime; if (!m || !e || !h || !p) return; a.aimed = now;
    const x = h.x - p.x, y = h.y - p.y - 1.6, z = h.z - p.z, d = Math.hypot(x, y, z) || 1, r = (x * e.rx + y * e.ry + z * e.rz) / d, f = (x * e.fx + y * e.fy + z * e.fz) / d, u = Math.sqrt(Math.max(0, 1 - r * r - f * f)) * (y >= 0 ? 1 : -1), to = (q: AudioParam, v: number): void => { if (tc) q.setTargetAtTime(v, now, tc); else { q.cancelScheduledValues(0); q.setValueAtTime(v, now); } };
    to(m.pan.positionX, r * 2); to(m.pan.positionY, u * 2); to(m.pan.positionZ, -f * 2); to(m.far.gain, THERE * Math.min(1, 2 / Math.max(d, 1)) ** 1.1); to(m.tone.frequency, Math.min(16000, 1600 + 17500 * Math.exp(-d / 15)) * (f < 0 && m.pan.panningModel !== 'HRTF' ? 1 + 0.45 * f : 1));
  }
  /** Every frame. */
  frame(): void { const a = this.act; if (a?.mouth && a.heard.length && a.ac.currentTime - a.aimed > 0.03) this.aim(a, 0.05); }

  // ---- speaking ----
  private begin(ac: BaseAudioContext, into: AudioNode, who: Speaker | null, mouth: Mouth | null): Act { const gain = ac.createGain(); gain.connect(into); return (this.act = { ac, gain, who, mouth, pitch: who?.pitch ?? 1, heard: [], aimed: 0, over: false, before: 0, all: 0 }); }
  /** One recording after the other; the next is fetched while this one is heard. Answers false when somebody has put a stop to it. */
  private async play(a: Act, parts: readonly Part[], gap: number, begun: () => void): Promise<boolean> {
    let at = 0, first = true; for (let i = 0; i < parts.length; i++) {
      let c: Clip; try { c = await this.clip(parts[i]); } catch (e) { if (this.act !== a) return false; if (first && i === parts.length - 1) throw e; continue; } if (this.act !== a) return false; const next = parts[i + 1]; if (next) void this.load(next, 'low').catch(() => {});
      if (first) begun(); first = false; const { ac } = a, from = Math.max(ac.currentTime + 0.03, at && at + (parts[i].rest ?? gap)), to = from + c.sound.duration / a.pitch, node = ac.createBufferSource(); node.buffer = c.sound; if (a.pitch !== 1) node.playbackRate.value = a.pitch; node.connect(a.gain); node.start(from); a.heard = [...a.heard.filter((h) => h.to > ac.currentTime - 0.5), { from, to, clip: c, node }]; at = to;
      if (!(await this.until(a, to - (next ? 1 : 0)))) return false; a.before += to - from + (next ? next.rest ?? gap : 0);
    } a.over = true; return true;
  }
  /** By the clock of the sound card, which stands still while the page is hidden or the telephone rings. */
  private async until(a: Act, t: number): Promise<boolean> { while (this.act === a) { const left = t - a.ac.currentTime; if (left <= 0) return true; if (!a.mouth && this.ear && this.audio) this.ear.gain.setTargetAtTime(NEAR * this.audio['gain']('people'), a.ac.currentTime, 0.05); await wait(Math.min(200, Math.max(15, left * 1000))); } return false; }
  /** How loud it is at this moment, as it leaves the loudspeaker; −1 when it is over. */
  private level(a: Act): () => number { const ac = a.ac as AudioContext, late = Math.min(0.4, ac.outputLatency || ac.baseLatency || 0); return () => { if (this.act !== a || a.over) return -1; const t = ac.currentTime - late; for (const h of a.heard) if (t < h.to) return t < h.from ? 0 : h.clip.loud[Math.floor((t - h.from) * a.pitch * HZ)] ?? 0; return 0; }; }
  private note(cast: Cast, words: string, p: readonly Part[]): void { this.log.push({ cast, words, files: p.map((q) => q.file), at: performance.now() }); if (this.log.length > 60) this.log.shift(); }

  /**
   * Somebody says these words. False: there will be nothing to hear. Otherwise one of the two is called, unless something else is said before that: `begun` (how long it takes, how loud it is at any moment, whether every word of it is heard), or `silent`.
   */
  say(who: Speaker, words: string, lang: Lang, begun: (seconds: number, level: () => number, whole: boolean) => void, silent: () => void): boolean {
    this.stop(); const d = this.desk(true); if (!d) return false; const mouth = who.head ? this.mouth(d) : null, a = this.begin(d.ac, mouth ? mouth.tone : this.beside(d), who, mouth), t0 = performance.now(), late = () => { if (performance.now() - t0 > LATE) throw GONE; }, file = `${lang}-${who.cast}/${key(words)}.mp3`;
    if (!this.lists[lang]) void this.load({ file, seconds: 0 }, 'high').catch(() => {}); // the very first words: list and line side by side
    void (async () => {
      await this.list(lang); if (this.act !== a) return; const p = this.parts(who.cast, words, lang); if (!p.length) { this.missed.add(`${lang}-${who.cast} ${words}`); throw GONE; } late(); a.all = p.reduce((x, y, i) => x + y.seconds / a.pitch + (i && (y.rest ?? 0.16)), 0);
      if (await this.play(a, p, 0.16, () => { late(); this.aim(a, 0); this.note(who.cast, words, p); begun(a.all, this.level(a), p[0].file === file); })) this.act = null;
    })().catch((e) => { if (e !== GONE && this.rest !== Infinity) this.rest = performance.now() + 15000; if (this.act === a) { this.act = null; a.gain.disconnect(); silent(); } }); return true;
  }
  /** Whoever speaks falls silent within a few hundredths of a second. */
  stop(): void { const a = this.act; this.act = null; if (a) { const t = a.ac.currentTime; a.gain.gain.setTargetAtTime(0, t, 0.018); for (const h of a.heard) h.node.stop(t + 0.1); setTimeout(() => a.gain.disconnect(), 160); } if (this.tale) { this.tale = null; this.turned(); } }
  /** The same for a conversation; the guide with his page goes on. */
  hush(): void { if (!this.tale) this.stop(); }

  // ---- the guide ----
  /** To be called from every touch that asks for him, where the game has no sound of its own yet. */ wake(): void { if (this.own && this.tale) void this.own.ac.resume(); }
  /** What he is reading. */ get telling(): Telling | null { return this.tale; }
  /** How far he is, 0 … 1. */ get done(): number { const a = this.act, h = a?.heard[a.heard.length - 1]; return this.tale && a?.all && h ? Math.min(1, (a.before + Math.min(h.to - h.from, Math.max(0, a.ac.currentTime - h.from))) / a.all) : 0; }
  private turned(): void { this.audio?.talking(!!this.tale); for (const f of this.on) f(); }
  /** The guide reads these paragraphs, one after the other. To be called from a touch or a key: only then a browser lets anything be heard. `volume`: how loud, where there is no game yet that knows it. */
  async tell(id: string, words: readonly string[], lang: Lang, volume = 1): Promise<void> {
    this.stop(); const me: { id: string; state: Telling['state'] } = (this.tale = { id, state: 'comes' }), mine = () => this.tale === me; let a: Act | null = null; if (this.rest !== Infinity) this.rest = 0; this.turned();
    try {
      if (DUMB || this.rest || !(volume > 0)) throw GONE; let d: { ac: BaseAudioContext; into: AudioNode } | null = null; if (this.audio) this.audio['wake'](); else { const o = (this.own ??= ((ac) => { const out = ac.createGain(); out.connect(ac.destination); document.addEventListener('visibilitychange', () => void (document.hidden ? ac.suspend() : ac.resume())); return { ac, out }; })(new AudioContext())); o.out.gain.value = NEAR * volume; void o.ac.resume(); d = { ac: o.ac, into: o.out }; } // still inside the touch
      await this.list(lang); if (!mine()) return; const p = words.flatMap((w) => this.parts('g', w, lang)); if (!p.length) throw GONE; void this.load(p[0], 'high').catch(() => {});
      for (let n = 0; !d || (d.ac as AudioContext).state !== 'running'; n++) { if (n > 30) throw GONE; const g = this.audio ? this.desk(true) : null; if (g) d = { ac: g.ac, into: this.beside(g) }; else { await wait(80); if (!mine()) return; } }
      a = this.begin(d.ac, d.into, null, null); a.all = p.reduce((x, y) => x + y.seconds, 0) + 0.55 * (p.length - 1); if (!(await this.play(a, p, 0.55, () => { me.state = 'speaks'; this.note('g', words.join('\n\n'), p); this.turned(); }))) return; this.act = null; this.tale = null; this.turned();
    } catch (e) { if (!mine()) return; if (e !== GONE) console.warn('voice', e); if (this.act === a) this.act = null; me.state = 'none'; this.turned(); await wait(2600); if (mine()) { this.tale = null; this.turned(); } }
  }
}
export const voices = new Voices(); if (typeof location === 'object' && /[?&]test\b/.test(location.search)) Object.assign(window, { __voices: voices }); // tools/voice/check.mjs
