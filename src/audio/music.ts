import type { GameContext } from '../core/types.ts';
import LIST from './music.json';
import { clamp } from './scene.ts';

/** One recording. All are mastered alike by tools/audio/music.py; sources and changes are in docs/credits/music.md. */
export interface Piece { id: string; file: string; title: string; author: string; licence: string; licenceUrl: string; source: string; seconds: number; bytes: number; /** Quiet enough for evening and night. */ calm: boolean; mood: string }

/** The pieces stand at -20 LUFS. This puts them behind steps and birds while the sliders are where they are at first. */
const LEVEL = 0.14, MEMORY = 'campus.music', FADE = 4, db = (v: number) => 10 ** (v / 20);

/**
 * Light music, now and then: a piece, then for a while the campus alone, then another piece. One file at a time is streamed through an audio element, and none
 * before the visitor walks on the campus; with its volume at 0 nothing is played and nothing is loaded. Runs on its own slow clock, because the map and the pages
 * stop the clock of the game. Nothing in here ever throws: a browser that refuses is asked again with the next gesture, a file that fails is passed over.
 * An app that opens links in a browser of its own can forbid the address of every sound and film in a page (LinkedIn on the iPhone, as it seems): then the file
 * is fetched here and written into the address itself (`data:`), which that rule lets pass. A `blob:` address or the file as an object do not pass.
 */
export class Music {
  readonly pieces = LIST.pieces as Piece[];
  /** Seconds of campus sounds between two pieces. */ gap: [number, number] = [40, 90];
  /** What is playing now, and a call when that changes: for a line with title and author. */ now: Piece | null = null; onChange: ((p: Piece | null) => void) | null = null;
  /** `rest` nothing plays, `start` waiting for the first sound, `play`, `leave` fading out before its end. */ state: 'rest' | 'start' | 'play' | 'leave' = 'rest';
  /** Seconds until the next step of the plan. */ left = 2.5;
  private ac: AudioContext | null = null; private el: HTMLAudioElement | null = null; private rise!: GainNode; private fall!: GainNode; private duck!: GainNode; private source: AudioNode | null = null; private piece: Piece | null = null;
  private entered = false; private refused = false; private held = false; private page = false; private talk = false; private own = 0.5; private all = 0.8; private down = 99; private grace = 0; private after = 0; private fails = 0; private still = 0; private at = -1; private turn = 0; private second = false; private last = performance.now();
  private bad = new Set<string>(); private heard: string[] = recall(); private off: (() => void)[] = [];

  constructor(private ctx: GameContext, private random: () => number = Math.random) {
    const on = ctx.events, see = () => this.seen(!document.hidden), clock = setInterval(() => { const t = performance.now(), dt = Math.min(1, (t - this.last) / 1000); this.last = t; this.step(dt); }, 250); document.addEventListener('visibilitychange', see);
    this.off.push(on.on('ui:mode', (e) => { this.page = e.mode !== 'play' && e.mode !== 'photo'; if (e.mode === 'play') this.entered = true; this.balance(); }), on.on('player:step', () => { this.entered = true; }), () => clearInterval(clock), () => document.removeEventListener('visibilitychange', see));
  }
  dispose(): void { this.stop(); for (const f of this.off) f(); this.off.length = 0; }

  /** Called once, inside the first gesture, when the mixing desk exists. */
  attach(ac: AudioContext, out: AudioNode): void {
    if (this.el) return;
    try {
      const el = new Audio(), g = () => ac.createGain(); el.preload = 'none'; this.source = ac.createMediaElementSource(el); this.rise = g(); this.fall = g(); this.duck = g(); this.duck.gain.value = LEVEL; this.source.connect(this.rise).connect(this.fall).connect(this.duck).connect(out);
      el.addEventListener('playing', () => this.sounding()); el.addEventListener('ended', () => { if (this.state === 'rest') return; this.stop(); this.left = this.rest(); }); el.addEventListener('error', () => { if (this.state !== 'rest' && el.hasAttribute('src')) this.wrong(); });
      const nav = navigator as Navigator & { audioSession?: { type: string } }; if (nav.audioSession) nav.audioSession.type = 'ambient'; // iPhone: obey the ring switch, leave other apps alone
      const key = (k: MediaSessionAction, f: () => void) => { try { navigator.mediaSession?.setActionHandler(k, f); } catch { /* not known here */ } }; key('pause', () => this.hold(true)); key('play', () => this.hold(false)); key('nexttrack', () => { if (this.state === 'play') this.leave(1); });
      this.ac = ac; this.el = el; this.balance();
    } catch (e) { console.warn('music', e); }
  }

  /** Called inside every gesture: the only moment in which some browsers let sound begin. */
  wake(): void {
    const el = this.el; if (!el || document.hidden) return; if (this.at < 0 && !el.hasAttribute('src')) el.load(); // an element touched in a gesture may be started by a clock later (Safari)
    if (this.refused) { this.refused = false; this.left = 0; this.step(0); } else if (this.state === 'play' && el.paused && !this.held && this.on) void el.play().catch(() => {});
  }
  /** The two sliders that matter, 0 to 1. At 0 the piece ends and so does its download; when music comes back or its slider moves in a pause, a piece begins soon. */
  volume(own: number, all: number): void {
    const was = this.on, moved = own !== this.own; this.own = own; this.all = all; if (!this.on) { if (was) this.grace = 1.5; return; }
    if (moved || !was) { if (this.held) this.hold(false); if (this.state === 'rest') this.left = Math.min(this.left, this.entered ? 1 : 2.5); }
  }
  private get on(): boolean { return this.own > 0 && this.all > 0; }
  /** A conversation is open. Cheap enough to be called in every frame. */
  talking(on: boolean): void { if (on !== this.talk) { this.talk = on; this.balance(); } }

  /** Decibels under the normal level: conversations, pages, bad weather, and the night, when the campus itself is quiet. */
  private balance(): void {
    if (!this.ac) return; const e = this.ctx.env, d = (this.talk ? -6 : 0) + (this.page ? -3 : 0) - 3.5 * clamp(e.rain) - (e.weather === 'storm' ? 2.5 * clamp(e.rain * 2) : 0) - 3 * clamp(e.night); if (Math.abs(d - this.down) < 0.2) return;
    const louder = d > this.down; this.down = d; this.duck.gain.setTargetAtTime(LEVEL * db(d), this.ac.currentTime, louder ? 1.2 : 0.35);
  }
  /** Evening begins with the low sun and the night ends when it rises. */
  dark(): boolean { const e = this.ctx.env; return e.sunElevation < (e.hour >= 12 ? 0.1 : -0.02); }
  /** Never the piece heard last, and rather one not heard for long. A new visitor is greeted by the first of the list. */
  pick(calm: boolean): Piece | null {
    const good = this.pieces.filter((p) => !this.bad.has(p.id) && p.id !== this.heard[0]), fit = calm ? good.filter((p) => p.calm) : good, pool = fit.length ? fit : good; if (!this.heard.length) return pool[0] ?? null;
    const w = pool.map((p) => { const i = this.heard.indexOf(p.id); return (i < 0 ? this.pieces.length : i) ** 2 * (p.calm && !calm ? 0.35 : 1); }); let r = this.random() * w.reduce((a, b) => a + b, 0); for (let i = 0; i < pool.length; i++) if ((r -= w[i]) <= 0) return pool[i]; return pool[pool.length - 1] ?? null;
  }
  private rest(): number { return this.gap[0] + (this.gap[1] - this.gap[0]) * this.random(); }

  /** The clock, four times a second. */
  step(dt: number): void {
    const el = this.el, ac = this.ac; if (!el || !ac || document.hidden) return; this.balance(); if (!this.on) { if (this.state !== 'rest' && (this.grace -= dt) <= 0) { this.stop(); this.left = 1; } return; }
    if (!this.entered || this.held) return; this.left -= dt;
    if (this.state === 'rest') { if (this.left <= 0 && !this.refused && ac.state === 'running') this.begin(); }
    else if (this.state === 'start') { if (this.left <= 0) this.fail(); } // no sound within twenty seconds: a very slow line
    else if (this.state === 'leave') { if (this.left <= 0) { this.stop(); this.left = this.after; } }
    else {
      this.still = el.currentTime === this.at ? this.still + dt : 0; this.at = el.currentTime; if (this.still > 20) { this.stop(); this.left = this.rest(); }
      else if (!this.piece!.calm && this.ctx.env.night > 0.6 && this.dark() && el.duration - el.currentTime > 25) this.leave(8); // somebody has turned the day into night
    }
  }
  private begin(): void {
    const el = this.el!, t = this.ac!.currentTime, p = this.pick(this.dark()); if (!p) { this.bad.clear(); this.left = 300; return; }
    this.piece = p; this.state = 'start'; this.left = 20; this.still = 0; for (const [g, v] of [[this.rise.gain, 0], [this.fall.gain, 1]] as const) { g.cancelScheduledValues(0); g.setValueAtTime(v, t); }
    this.second = false; this.give(p);
  }
  /** Give the element the piece and let it play: by its address, or the second time with the whole file in the address. */
  private give(p: Piece): void {
    const el = this.el!, url = this.ctx.assets.url(p.file), n = ++this.turn, waits = () => n === this.turn && this.state === 'start';
    const lost = (e: unknown) => { if (!waits()) return; if ((e as Error)?.name === 'NotAllowedError') { this.stop(); this.refused = true; } else this.wrong(); };
    if (!this.second) { el.src = url; el.play().catch(lost); return; }
    el.removeAttribute('src'); // Safari rejects first and reports the error afterwards: what it still says about the address no longer counts
    fetch(url).then((r) => { if (!r.ok) throw new Error(`${url}: ${r.status}`); return r.blob(); }).then(written).then((s) => { if (!waits()) return; el.src = s; return el.play(); }).catch(lost);
  }
  /** The element has refused: a file that is not there, a line that has broken, or a rule against its address. */
  private wrong(): void { if (this.state === 'start' && this.piece && !this.second && this.el!.error?.code === 4) { this.second = true; this.give(this.piece); } else this.fail(); }
  private sounding(): void {
    if (this.state !== 'start' || !this.piece) return; const p = this.piece; this.state = 'play'; this.fails = 0; this.lift(FADE); this.heard = [p.id, ...this.heard.filter((k) => k !== p.id)].slice(0, 20); try { localStorage.setItem(MEMORY, JSON.stringify(this.heard)); } catch { /* private window */ } this.tell(p);
  }
  private lift(seconds: number): void { const g = this.rise.gain, t = this.ac!.currentTime; g.cancelScheduledValues(0); g.setValueAtTime(0, t); g.linearRampToValueAtTime(1, t + seconds); }
  /** Fade out within some seconds; the next piece follows `after` seconds later. */
  private leave(after: number): void { this.state = 'leave'; this.left = 6; this.after = after; this.fall.gain.setTargetAtTime(0, this.ac!.currentTime, 1.2); }
  private stop(): void { const el = this.el; this.state = 'rest'; this.piece = null; if (el?.hasAttribute('src')) { el.pause(); el.removeAttribute('src'); el.load(); } this.tell(null); } // `load` without a source ends the download
  private fail(): void { if (this.piece) this.bad.add(this.piece.id); this.stop(); this.left = Math.min(300, 5 * 2 ** ++this.fails); }
  /** The pause key of a keyboard or a headset. */
  private hold(on: boolean): void { this.held = on; const el = this.el; if (!el || document.hidden) return; if (on) el.pause(); else if (this.state === 'play') void el.play().catch(() => {}); else this.left = 0; }
  /** A hidden page is silent: audio.ts takes the level down, then the piece waits where it is. */
  private seen(yes: boolean): void {
    const el = this.el; if (!el || this.state === 'rest') return; if (this.state !== 'play') { this.stop(); this.left = 2; return; }
    if (!yes) setTimeout(() => { if (document.hidden) el.pause(); }, 300); else if (!this.held && this.on) { this.lift(2.5); void el.play().catch(() => {}); }
  }
  private tell(p: Piece | null): void {
    if (p === this.now) return; this.now = p; try { if (navigator.mediaSession) navigator.mediaSession.metadata = p ? new MediaMetadata({ title: p.title, artist: p.author }) : null; this.onChange?.(p); } catch (e) { console.warn('music', e); }
  }
}

const written = (b: Blob) => new Promise<string>((ok, no) => { const r = new FileReader(); r.onload = () => ok(r.result as string); r.onerror = () => no(r.error); r.readAsDataURL(b.slice(0, b.size, 'audio/mpeg')); });

/** What was heard on earlier visits, newest first. */
function recall(): string[] { try { const l = JSON.parse(localStorage.getItem(MEMORY) ?? '[]') as unknown; return Array.isArray(l) ? l.filter((x): x is string => typeof x === 'string') : []; } catch { return []; } }
