import '../render/shaderCore.ts';
import * as THREE from 'three';
import { G } from '../render/globals.ts';
import { PostChain } from '../render/post.ts';
import { rehearsal, share } from '../render/share.ts';
import { SunShadows } from '../render/sunShadows.ts';
import { Assets } from './assets.ts';
import { Events } from './events.ts';
import { PerfProbe } from './perf.ts';
import { bears, begins, best, budget, closes, crawls, device, guessTier, hopeless, isTier, LEAST, lower, pace, quality, ratio, SCRIPT, type Pace } from './quality.ts';
import type { EnvironmentState, GameContext, GameSystem, PlayerState, QualitySettings, QualityTier, WorldQuery } from './types.ts';

const defaultEnv = (): EnvironmentState => ({ hour: 10.5, dayOfYear: 288, season: 'autumn', weather: 'clear', lightDir: new THREE.Vector3(0.4, 0.75, 0.3).normalize(), sunElevation: 0.8, night: 0, cloudCover: 0.2, rain: 0, snowfall: 0, wetness: 0, snowCover: 0, fog: 0, wind: new THREE.Vector3(1.2, 0, 0.6), exposure: 1 });

/** Keeps the frame rate by trading internal resolution. Changing it costs nothing (the post chain only narrows its viewports), so it moves in small, invisible steps. */
class Governor {
  scale = 1; private t = 0; private n = 0; private gpu = 0; private cpu = 0; private short = 1e9; private long = 0; private ceiling = 1; private hold = 0; private calm = 0; private stops = 0; /** For so many looks in a row a lighter quality would have been better. */ strained = 0;
  /** Why it would have been: neither the graphics unit nor the script is slow, and yet the pictures come late (the browser is busy passing orders on). */ odd = false; /** Mean time from picture to picture at the last look, ms. */ wall = 0;
  /** What a frame took the graphics unit then, at the size `at`; 0: nobody has looked yet. */ took = 0; at = 1;
  reset(scale: number, ceiling = scale): void { this.scale = scale; this.ceiling = ceiling; this.hold = 1.5; this.strained = this.calm = this.took = 0; this.odd = false; this.clear(); }
  private clear(): void { this.t = this.n = this.gpu = this.cpu = this.long = 0; this.short = 1e9; }
  /** For so many seconds it only looks on. */ rest(s: number): void { if (this.hold < s) this.hold = s; this.clear(); }
  /**
   * Returns a new scale when it should change. `turn`: a picture never takes less, however fast the machine (one turn of the screen, or more when the system saves its battery). `exact`: the browser times the graphics card.
   * Where it does not, the number is a hint: while the pictures come in time the card cannot be overworked, and it never takes longer for a picture than there is between two of them.
   */
  sample(dt: number, gpuMs: number, cpuMs: number, q: QualitySettings, turn: number, exact: boolean): number | null {
    if (dt <= 0.25) this.stops = 0; else if (++this.stops < 3) return null; else dt = Math.min(dt, 1); this.hold -= dt; if (this.hold > 0) return null; // one long pause is another window or a door that opens; three in a row are this device
    this.t += dt; this.n++; this.gpu += gpuMs; this.cpu += cpuMs; this.short = Math.min(this.short, dt); this.long = Math.max(this.long, dt); if (this.t < 0.7 || (this.n < 10 && this.t < 2.5)) return null;
    const { n } = this, g = this.gpu / n, c = this.cpu / n, w = (this.wall = (this.t / n) * 1000), even = this.long - this.short < 0.006, b = Math.max(budget(q, this.scale), turn), room = Math.max(b, c * 1.2), hint = !exact && g > 0, punctual = w < b * 1.08, load = !g ? w / (room * 1.12) : !hint ? g / (room * 0.86) : punctual ? Math.min(0.95, g / (room * 0.86)) : Math.min(g, w) / (room * 0.86); let s = this.scale; this.clear(); this.took = g; this.at = s; // where the script takes longer than the graphics unit should, fewer pixels win nothing beyond that
    const keep = !lower(LEAST, q.tier), late = keep ? Math.max(b, 1150 / q.targetFps) : b, slow = c > SCRIPT * (keep ? 1.4 : 1.1) && w > late * 1.2, odd = !slow && load <= 1 && w > late * 1.35 && !even; this.odd = odd; // what everybody is to see (LEAST) is not given up for a few late pictures: only below some 22 a second
    if (load > 1) { s = Math.max(q.minScale, this.scale * Math.max(0.78, Math.sqrt(1 / load))); this.ceiling = Math.min(q.maxScale, this.scale * 0.97); this.hold = 0.35; this.calm = -20; }
    else if ((g > 0 && load < 0.7 && !odd && !(hint && w > b * 2) /* without a graphics card the script does the drawing itself, and it only seems that there is time left */) || ((!g || (hint && punctual)) && ++this.calm > 8)) { this.calm = 0; this.ceiling = Math.min(q.maxScale, this.ceiling + 0.02); s = Math.min(this.ceiling, this.scale * 1.06); this.hold = 1.6; } // where nothing tells what the graphics unit needs, one step up is simply tried after some quiet seconds
    if (load > (keep ? 1.42 : 1.12) && this.scale <= q.minScale + 0.01) this.strained++; else if (slow) this.strained += 0.6; else if (odd) this.strained += 0.4; else this.strained = Math.max(0, this.strained - 1);
    s = Math.round(s * 50) / 50; if (Math.abs(s - this.scale) < 0.019) return null; this.scale = s; return s;
  }
}

/**
 * What this computer turned out to manage last time, so that a slow one starts gently on the next visit, and a quick one richly. `top`: more has been tried and was too much. `most`: with more than that the device has closed the page or taken the
 * graphics system from it; its speed says nothing about that. Forgotten after a week: perhaps it was only busy. Another name whenever automatic begins to choose differently: what was right before would hold everybody back for that week.
 */
const MEMORY = 'campus.auto.3', WEEK = 7 * 864e5; interface Memory { gpu: string; tier: QualityTier; at?: number; top?: boolean; most?: QualityTier }
type Store = 'localStorage' | 'sessionStorage';
const note = (key: string, v: Memory | null, store: Store = 'localStorage'): void => { try { if (v) window[store].setItem(key, JSON.stringify(v)); else window[store].removeItem(key); } catch { /* private mode */ } };
function noted(key: string, gpu: string, age: number, store: Store = 'localStorage'): Memory | null { try { const m = JSON.parse(window[store].getItem(key) ?? 'null') as Memory | null; if (m && m.gpu === gpu && isTier(m.tier) && Date.now() - (m.at ?? 0) < age) return m; } catch { /* private mode */ } return null; }
const memory = (gpu: string): Memory | null => noted(MEMORY, gpu, WEEK), firstTier = (gpu: string): QualityTier => memory(gpu)?.tier ?? guessTier(gpu), rememberTier = (gpu: string, tier: QualityTier, top = false, most = memory(gpu)?.most): void => note(MEMORY, { gpu, tier, at: Date.now(), top, most });
const DOWN: Partial<Record<QualityTier, QualityTier>> = { ultra: 'high', high: 'medium', medium: 'low', low: 'mini' };
/**
 * A telephone closes a page that wants too much, without a word, and loads it again in the same tab. So this lies in the store of the tab as long as the campus is to be seen, and goes when the visitor leaves it or looks at something else: a page that
 * finds it at the start comes back from such an end, and begins one quality lighter. Also when the visitor had chosen the quality himself: it would end like that every time, and he could not even reach the settings (`eased`).
 */
const OPEN = 'campus.open';
/** Screens of 120 Hz and more get every second or third picture: 60 to 80 even frames look the same and leave a laptop cool and quiet. Only a graphics card at its finest (`ultra` with its four samples for a pixel) draws as many as the screen can show. */
const SHORTEST = 9.5;

export class Engine {
  readonly renderer: THREE.WebGLRenderer; readonly scene = new THREE.Scene(); readonly camera = new THREE.PerspectiveCamera(62, 1, 0.12, 3500);
  readonly assets: Assets; readonly events = new Events(); readonly probe: PerfProbe; readonly shadows: SunShadows; readonly post: PostChain; readonly ctx: GameContext; readonly gpu: string;
  readonly systems: GameSystem[] = []; private gov = new Governor(); auto = true; /** Shadows and streaming follow this point. */ readonly focus = new THREE.Vector3();
  private last = 0; private running = false; private after: (() => void)[] = []; private hooks: ((dt: number) => void)[] = []; paused = false; frozenScale: number | null = null; /** What `settle` has found, for the tools: quality, ms whatever the size and for the full size, script, share of the size, what would be right. */ readonly looks: string[] = []; /** The living campus would only stumble here (`settle`). */ hopeless = false; /** The quality that the visitor had chosen himself and that has made this device close the page: automatic has taken over. */ eased: QualityTier | null = null; private fpsEma = 60; private cssW = 1; private cssH = 1;
  private faults = new Map<unknown, number>(); /** Measuring tools switch this off. */ capped = true;

  constructor(host: HTMLElement, tier: QualityTier | 'auto' = 'auto') {
    this.renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance', stencil: false, depth: true, alpha: false }); const gl = this.renderer.getContext();
    this.renderer.debug.checkShaderErrors = import.meta.env.DEV; // asking a program for its log makes the page wait for the graphics card
    share(this.renderer); this.guard();
    const dbg = gl.getExtension('WEBGL_debug_renderer_info'); this.gpu = String(dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER));
    const cut = closes() ? noted(OPEN, this.gpu, 864e5, 'sessionStorage') : null, less = cut && DOWN[cut.tier]; if (less) { rememberTier(this.gpu, less, true, less); if (tier !== 'auto') { tier = 'auto'; this.eased = cut.tier; } } this.auto = tier === 'auto'; for (const old of ['campus.auto', 'campus.auto.2']) note(old, null);
    const q = quality(tier === 'auto' ? firstTier(this.gpu) : tier);
    host.append(this.renderer.domElement); this.renderer.domElement.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none;outline:none'; this.renderer.domElement.tabIndex = -1;
    this.renderer.setPixelRatio(1); this.scene.matrixWorldAutoUpdate = true; this.camera.layers.enable(1); this.probe = new PerfProbe(this.renderer); this.assets = new Assets(this.renderer);
    this.shadows = new SunShadows(this.scene, this.renderer, q); this.post = new PostChain(this.renderer, this.scene, this.camera, q);
    const player: PlayerState = { position: new THREE.Vector3(), velocity: new THREE.Vector3(), heading: 0, mode: 'walk', grounded: true, avatar: '' };
    this.ctx = { renderer: this.renderer, scene: this.scene, camera: this.camera, quality: q, env: defaultEnv(), world: null as unknown as WorldQuery, player, assets: this.assets, events: this.events, gaze: null, time: { now: 0, dt: 0, frame: 0 } };
    this.gov.reset(q.maxScale); this.resize(); addEventListener('resize', () => this.resize()); if (typeof ResizeObserver === 'function') new ResizeObserver(() => this.resize()).observe(host); /* WebKit tells of a turned phone before the new size is there; this comes after the layout and before the picture */ document.addEventListener('visibilitychange', () => { this.last = 0; this.open(!document.hidden); });
    this.renderer.domElement.addEventListener('webglcontextlost', (e) => { e.preventDefault(); this.tell(); }); this.open(!document.hidden);
    addEventListener('pagehide', (e) => { if (e.persisted) this.open(false); else this.leave(); }); addEventListener('pageshow', (e) => { if (e.persisted) this.open(true); }); // a page that is only put aside may come back and goes on then
  }
  /** See OPEN. (While a page is being left the browser may no longer know how one points at things: so it goes without that question.) */
  private open(on: boolean): void { note(OPEN, on && !this.gone && closes() ? { gpu: this.gpu, tier: this.tier, at: Date.now() } : null, 'sessionStorage'); }
  private told = false;
  private tell(): void { if (this.gone || this.told || !this.ctx /* still being made: then the browser's word is soon enough */) return; this.told = true; this.stop(); this.open(false); document.dispatchEvent(new CustomEvent('em:gpu-lost', { detail: (): boolean => this.lighten() })); }
  /**
   * Has the browser taken the graphics system from the page? Its own word (`webglcontextlost`) comes later, and until then whatever is made is null in Safari, which three.js cannot take. So whoever is at work asks this, the page hears of it at once
   * (`em:gpu-lost`), and nothing is drawn or made any more: not even where the browser gives the system back a moment later, for much of what was sent to the old one is no longer here to be sent again (slim.ts), and the page is about to start afresh.
   */
  taken(): boolean { if (!this.told && !this.renderer.getContext().isContextLost()) return false; this.tell(); return true; }
  /** Many make something now and then while the campus stands (walls, lawns, trees that come nearer). Without a graphics system all of it comes to nothing here. */
  private guard(): void { const r = this.renderer as unknown as Record<string, (...a: unknown[]) => unknown>; for (const k of ['render', 'compile', 'setRenderTarget', 'initTexture', 'copyTextureToTexture']) { const was = r[k].bind(r); r[k] = (a, b, c, d, e, f) => (this.taken() ? new Set() /* of materials that are ready soon */ : was(a, b, c, d, e, f)); } }
  /** The graphics system has been taken from the page: automatic is to begin one quality lighter. False: there is none. */
  private lighten(): boolean { const n = DOWN[this.tier]; if (!n) return false; rememberTier(this.gpu, n, true, n); return true; }
  add<T extends GameSystem>(s: T): T { this.systems.push(s); return s; }
  onFrame(fn: (dt: number) => void): void { this.hooks.push(fn); }
  /** One of the first pictures took so many ms, with everything that the graphics card had to do for it: a device that needs so long will not get anywhere. */
  crawls(ms: number): boolean { return crawls(this.tier, ms, this.cssW, this.cssH); }
  get fps(): number { return this.fpsEma; }
  get scale(): number { return this.gov.scale; }
  get tier(): QualityTier { return this.ctx.quality.tier; }

  /** Resolves when the campus is drawn in it. `seen`: see `change`. */
  async setTier(t: QualityTier | 'auto', seen = true): Promise<void> {
    this.auto = t === 'auto'; const to = t === 'auto' ? firstTier(this.gpu) : t; if (to !== this.tier || this.changing) await this.change(to, seen); else this.open(!document.hidden);
  }
  /** Makes programs and textures ready in portions while nothing is drawn; game.ts sets it. Without it the first picture of another quality makes the page stand still, a cheap phone for ten seconds. */
  prepare: (() => Promise<unknown>) | null = null; private changing: QualityTier | null = null; /** How slow this device is, as `settle` has found. */ private pace: Pace | null = null;
  /**
   * The last picture, as a still in front of the canvas. While another quality is made ready the canvas gets another size, which clears it, and is drawn on for practice; Safari would show nothing at all for as long as that takes.
   * Returns how to take it away again: it fades, because the new picture is not quite the same.
   */
  private still(): () => void {
    const c = this.renderer.domElement, s = document.createElement('canvas'), x = this.running && !document.hidden ? s.getContext('2d') : null, { paused } = this; if (!x) return () => undefined;
    const k = Math.min(1, Math.sqrt(4e6 / (c.width * c.height))); s.width = Math.round(c.width * k); s.height = Math.round(c.height * k); try { this.paused = false; if (!this.fresh) this.draw(); x.drawImage(c, 0, 0, s.width, s.height); /* in one go: a moment later the canvas may be empty */ } catch { return () => undefined; } finally { this.paused = paused; }
    s.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;display:block;object-fit:cover;pointer-events:none;transition:opacity .25s'; c.after(s); return () => { requestAnimationFrame(() => requestAnimationFrame(() => { s.style.opacity = '0'; setTimeout(() => { s.remove(); s.width = s.height = 0; /* Safari keeps the memory of a canvas for a while */ }, 300); })); };
  }
  /** To another quality. The last picture stays until the first new one is ready; the page goes on listening. The last wish counts. `seen`: false while something else stands in front of the campus. */
  async change(t: QualityTier, seen = true): Promise<void> {
    if (this.changing) { this.changing = t; return; } const run = this.running, now = { tier: this.tier, scale: this.gov.at, gpu: this.probe.exact ? this.gov.took : 0 }, away = seen ? this.still() : null; this.changing = t; this.events.emit('quality:busy', { on: true });
    try { if (this.prepare) this.stop(); for (let made: QualityTier | null = null; made !== this.changing; ) { made = this.changing; this.apply(made); await this.prepare?.(); } } catch (e) { if (!this.taken()) throw e; } finally { this.changing = null; if (run) this.start(); this.probe.forget(); this.gov.reset(begins(this.tier, this.cssW, this.cssH, this.pace, now), this.ctx.quality.maxScale); this.post.scale = this.frozenScale ?? this.gov.scale; this.events.emit('quality:busy', { on: false }); away?.(); }
  }
  private apply(t: QualityTier): void {
    Object.assign(this.ctx.quality, quality(t)); const q = this.ctx.quality; this.open(!document.hidden); this.shadows.setQuality(q); this.post.setQuality(q); this.gov.reset(q.maxScale); this.resize();
    for (const s of this.systems) s.setQuality?.(q); this.events.emit('quality:changed', q); this.shadows.invalidate();
  }
  /** Shortest time between two pictures on this screen, ms. */ private turn = 0; /** A lighter quality has not made the late pictures come earlier: it is not the campus that holds them up. */ private deaf = false;
  /** How often this browser lets a page draw: with nothing to draw. Sixty times a second as a rule; thirty when a telephone or a laptop saves its battery. */
  private async beat(): Promise<number> {
    const run = this.running, t: number[] = []; if (run) this.stop(); await new Promise<void>((ok) => { let last = 0; const end = setTimeout(ok, 400), look = (now: number): void => { if (last) t.push(now - last); last = now; if (t.length < 9) requestAnimationFrame(look); else { clearTimeout(end); ok(); } }; requestAnimationFrame(look); });
    if (run) this.start(); t.sort((a, b) => a - b); return t.length > 3 ? Math.min(50, t[t.length >> 1]) : 0;
  }
  /**
   * Called when the campus is drawn but nobody sees it yet: finds the richest quality and the size of the picture with which this very device still moves well, so that nothing has to change under the eyes of the visitor. What
   * the speed test before has guessed is only the beginning. A frame is timed at two sizes: that tells what depends on the size and what does not. `seen` waits for so many pictures.
   * `stop`: there is something better to show than a campus that stumbles (src/main.ts). Then this ends, `hopeless`, as soon as it is clear that not even the lightest quality would do: seen twice, or at once where three times the speed would not be enough.
   */
  async settle(seen: (pictures: number) => Promise<void>, stop = false): Promise<void> {
    if (this.frozenScale !== null) return; this.turn = await this.beat(); const known = new Map<QualityTier, number | null>(); // the scale at which a quality holds its rate here, null: at none
    for (let i = 0; i < 4; i++) {
      const q = this.ctx.quality, hi = q.maxScale, lo = Math.max(q.minScale, hi * 0.6), { probe, cssW: w, cssH: h } = this, at = async (s: number): Promise<{ gpu: number; cpu: number }> => { this.gov.reset(s, hi); this.post.scale = s; probe.eager = probe.hard = true; await seen(3); probe.forget(); for (let k = 0; ; k++) { await seen(8); const r = probe.recent(); if ((r.gpu && r.cpu) || k > 3) return r; } };
      const single = !!device.speed?.single; // there another quality keeps the visitor waiting for as long again
      let a = await at(hi), b = await at(lo), s = hi, to = q.tier, poor = false;
      for (let again = false; ; again = true) {
        if (!a.gpu || !b.gpu) { probe.eager = probe.hard = false; this.gov.reset(Math.min(hi, 0.8), hi); this.post.scale = this.gov.scale; return; }
        const each = Math.max(0, (a.gpu - b.gpu) / (hi * hi - lo * lo)), fixed = Math.max(0.01, a.gpu - each * hi * hi), script = Math.min(a.cpu, b.cpu), fits = (s: number): boolean => fixed + each * s * s < Math.max(budget(q, s), this.turn, script * 1.15) * 0.76;
        s = hi; while (s > q.minScale && !fits(s)) s = Math.max(q.minScale, s - 0.02);
        const p = (this.pace = pace(q.tier, fixed, each, script, w, h)), holds = fits(s) || bears(q.tier, p, w, h), fit = best(p, w, h); poor = single ? fixed + each * q.minScale ** 2 > 1100 / q.targetFps : !holds || lower(fit, q.tier); known.set(q.tier, holds ? s : null);
        this.looks.push(`${q.tier} ${fixed.toFixed(1)} + ${each.toFixed(1)} ms, script ${script.toFixed(1)}: ${s.toFixed(2)}${holds ? '' : ' too slow'}${poor ? `, ${fit} fits` : ''}`);
        if (stop && hopeless(p, w, h, again ? 1 : 3)) { probe.eager = probe.hard = false; this.hopeless = true; return; }
        if (!poor || again) { to = poor ? (lower(fit, q.tier) ? fit : DOWN[q.tier] ?? q.tier) : best(p, w, h, 0.82); break; } // a richer one has to promise a little more: it is measured at one place only
        const c = await at(hi), d = await at(lo); if (c.gpu && d.gpu) { a = { gpu: Math.min(a.gpu, c.gpu), cpu: Math.min(a.cpu, c.cpu) }; b = { gpu: Math.min(b.gpu, d.gpu), cpu: Math.min(b.cpu, d.cpu) }; } // before anything is taken away from the visitor: was the device only busy just now?
      }
      const most = memory(this.gpu)?.most; if (!poor && most && lower(most, to)) to = most; if (poor) known.forEach((held, t) => { if (held !== null && lower(to, t) && lower(t, q.tier)) to = t; }); // what has been seen to hold here counts more than what the richer one lets expect
      probe.eager = probe.hard = false; this.gov.reset(Math.round(s * 50) / 50, hi); this.post.scale = this.gov.scale; if (!this.auto || (!poor && (single || !lower(q.tier, to)))) return;
      if (!poor && memory(this.gpu)?.top) { if (!lower(q.tier, LEAST)) return; if (lower(LEAST, to)) to = LEAST; } // something richer would hold, but more than this has been too much here within the last week
      if (known.has(to)) { if (!poor || to === q.tier || known.get(to) === null) return; const scale = known.get(to)!; rememberTier(this.gpu, to, true); await this.change(to, false); this.gov.reset(scale, this.ctx.quality.maxScale); this.post.scale = scale; return; } // it has been here before, and that was better
      rememberTier(this.gpu, to, poor); await this.change(to, false); await seen(12);
    }
  }
  resize(): void {
    const el = this.renderer.domElement.parentElement; this.cssW = Math.max(16, el?.clientWidth || innerWidth); this.cssH = Math.max(16, el?.clientHeight || innerHeight); this.applySize();
  }
  private applySize(): void {
    const r = ratio(this.ctx.quality, this.cssW, this.cssH); this.post.scale = this.frozenScale ?? this.gov.scale;
    const w = Math.max(16, Math.round(this.cssW * r)), h = Math.max(16, Math.round(this.cssH * r)); const c = this.renderer.domElement; if (w !== c.width || h !== c.height) this.renderer.setSize(w, h, false); this.post.setSize(w, h); this.camera.aspect = this.cssW / this.cssH; this.camera.updateProjectionMatrix();
  }
  start(): void { if (!this.running && !this.told) { this.running = true; this.last = 0; this.renderer.setAnimationLoop((t) => { try { this.frame(t); } catch (e) { this.fault(this, 'frame', e); } }); } }
  stop(): void { this.running = false; this.renderer.setAnimationLoop(null); }
  private gone = false;
  /** He leaves for good. Firefox would keep what lies on the graphics card, and with every reload another gigabyte, until it breaks down: so the page gives it back at once. */
  private leave(): void { this.gone = true; this.open(false); this.stop(); this.renderer.forceContextLoss(); }

  /** One part that fails must not stop the campus: it is reported once, and everything else goes on. */
  private fault(who: unknown, name: string, e: unknown): void { const n = (this.faults.get(who) ?? 0) + 1; this.faults.set(who, n); if (n === 1) { console.error(`${name} failed`, e); if (typeof reportError === 'function') reportError(e); } }

  private frame(t: number): void {
    if (this.paused) { this.last = 0; return; } // an opaque page covers the view: leave the machine alone
    if (this.taken()) return;
    if (this.capped && this.last && t - this.last < SHORTEST && (this.tier !== 'ultra' || !this.ctx.quality.msaa)) return;
    const raw = this.last ? Math.max(0, t - this.last) / 1000 : 1 / 60; this.last = t; const c = this.ctx, dt = Math.min(c.time.haste ? raw * c.time.haste : raw, 1 / 12); c.time.now = t / 1000; c.time.dt = dt; c.time.frame++; G.uEmTime.value = (G.uEmTime.value + dt) % 3600; if (raw < 0.5) this.fpsEma += (1 / Math.max(raw, 1e-3) - this.fpsEma) * 0.06;
    this.probe.begin();
    for (const s of this.systems) try { s.update(dt); } catch (e) { this.fault(s, s.name, e); }
    for (const f of this.hooks) try { f(dt); } catch (e) { this.fault(f, 'frame hook', e); }
    this.shadows.sun.color.copy(G.uEmSunColor.value); this.shadows.update(this.camera, this.focus, G.uEmSunDir.value); this.probe.draw(); this.post.render(raw);
    this.probe.end(); if (this.after.length) { const a = this.after; this.after = []; for (const f of a) f(); }
    if (this.frozenScale === null && !document.hidden) {
      const q = c.quality, s = this.gov.sample(raw, this.probe.lastGpuMs, this.probe.lastCpuMs, q, this.turn, this.probe.exact); if (s !== null) this.post.scale = s;
      // The picture stands still while another quality is made ready, so it has to be worth it.
      if (this.gov.strained >= (this.probe.exact ? 4 : device.speed?.single ? 24 : 9)) { const n = DOWN[q.tier], { odd, wall } = this.gov; this.gov.strained = 0; if (!this.auto) { if (n && wall > 40) this.events.emit('quality:strained', { tier: q.tier }); } else if (n && !(odd && this.deaf)) { rememberTier(this.gpu, n, true); this.fresh = true; const done = this.change(n); this.fresh = false; void done.then(() => { if (odd) setTimeout(() => { this.deaf = this.gov.wall > wall * 0.9; }, 6000); }); } }
    }
  }
  /**
   * Draws three corners of each of these, wherever they stand and whether they are to be seen now or not: rain, stars, the hedge round the corner. Many graphics systems finish a program only when it meets its first vertices and its
   * first target, and in the middle of a walk the picture would stand still for that.
   */
  rehearse(things: THREE.Object3D[]): void {
    if (this.taken()) return; const { scene, renderer, post } = this, root = scene as unknown as { children: THREE.Object3D[] }, { children } = root, maps = renderer.shadowMap, { render } = maps, lights: THREE.Object3D[] = [], was = things.map((o) => [o.visible, o.frustumCulled]); scene.traverseVisible((o) => { if ((o as THREE.Light).isLight) lights.push(o); });
    try { root.children = [...lights, ...things]; scene.matrixWorldAutoUpdate = false; maps.render = () => {}; rehearsal.on = true; for (const o of things) { o.visible = true; o.frustumCulled = false; } post.render(1 / 60); }
    finally { rehearsal.on = false; maps.render = render; scene.matrixWorldAutoUpdate = true; root.children = children; things.forEach((o, i) => { [o.visible, o.frustumCulled] = was[i]; }); post.reset(); }
  }
  /** What is shown now is no measure for this device: the resolution stays as it is for so many seconds. */
  rest(seconds: number): void { this.gov.rest(seconds); }
  /** A picture now, however short a time ago the last one was drawn. */
  private draw(): void { const { capped } = this; this.capped = false; try { this.frame(performance.now()); } finally { this.capped = capped; } }
  /** The canvas holds the picture that has just been drawn. */ private fresh = false;
  /** One frame outside the loop, for warming up behind the loading screen. */
  renderOnce(): void { if (!this.running) this.draw(); }
  /** PNG of the next frame at screen resolution, without the interface. */
  capture(): Promise<Blob> { return new Promise((ok, no) => this.after.push(() => this.renderer.domElement.toBlob((b) => (b ? ok(b) : no(new Error('capture failed'))), 'image/png'))); }
}
