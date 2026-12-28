import { keep } from '../ui/press.ts';
import { lens, painter, sharp, type Painter, type Pose } from './paint.ts';
import { fetchPano, type Place } from './pano.ts';

export type { Pose } from './paint.ts';
/** Where the pictures of a place lie. `avif`: smaller; `webp`: for browsers that do not know it. */
export interface Files { avif: string; webp?: string; /** Bytes up to the end of the small preview. */ head?: number }
export interface Wishes { /** Nothing moves that the visitor did not move. */ calm: boolean; /** Degrees, for a screen that is wider than tall. */ fov: number; sensitivity: number; invertY: boolean }

/** Metres a second on foot, as on the living campus (SPEED in src/player/motor.ts, TWICE in input.ts). From picture to picture it is six times as quick: nobody wants to look at one change for eleven seconds. */
const STROLL = 1.3, WALK = 1.95, RUN = 4.2, QUICKER = 6, TWICE = 360;
/** The same rule as in src/player/camera.ts, which cannot be imported here because it needs three.js; tools/views/check.mjs compares the two. */
const BROAD = 1.25;
export const upright = (fov: number, aspect: number): number => (aspect >= BROAD ? fov : (Math.atan(Math.tan((fov * Math.PI) / 360) * Math.pow(BROAD / Math.max(0.3, aspect), 0.44)) * 360) / Math.PI);
const clamp = (v: number, a: number, b: number): number => (v < a ? a : v > b ? b : v), wrap = (a: number): number => a - Math.round(a / (2 * Math.PI)) * 2 * Math.PI, ease = (k: number): number => k * k * k * (k * (k * 6 - 15) + 10), soft = (a: number, b: number, v: number): number => { const k = clamp((v - a) / (b - a), 0, 1); return k * k * (3 - 2 * k); };
export const mix = (a: Pose, b: Pose, k: number): Pose => ({ x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k, z: a.z + (b.z - a.z) * k, yaw: a.yaw + wrap(b.yaw - a.yaw) * k, pitch: a.pitch + (b.pitch - a.pitch) * k, fov: a.fov + (b.fov - a.fov) * k });

let known: Promise<boolean> | null = null;
/** Does this browser know AVIF? It is asked with a picture of one pixel: an iPhone from before 2022 would otherwise fetch half a megabyte in vain. */
const avif = (): Promise<boolean> => (known ??= new Promise((f) => { const i = new Image(); i.onload = () => f(i.width === 1); i.onerror = () => f(false); i.src = 'data:image/avif;base64,AAAAHGZ0eXBhdmlmAAAAAG1pZjFhdmlmbWlhZgAAANZtZXRhAAAAAAAAACFoZGxyAAAAAAAAAABwaWN0AAAAAAAAAAAAAAAAAAAAACJpbG9jAAAAAERAAAEAAQAAAAAA+gABAAAAAAAAACIAAAAjaWluZgAAAAAAAQAAABVpbmZlAgAAAAABAABhdjAxAAAAAA5waXRtAAAAAAABAAAAVmlwcnAAAAA4aXBjbwAAAAxhdjFDgQAMAAAAABRpc3BlAAAAAAAAAAEAAAABAAAAEHBpeGkAAAAAAwgICAAAABZpcG1hAAAAAAAAAAEAAQOBAgMAAAAqbWRhdBIACggYAAbICGg0IDIUH/eHhRXAACwAAACQNY44MFHqoYg='; }));

/**
 * The campus as a round picture: look about with the mouse, a finger or the arrow keys. It is there after a second, long before the living campus is, and it needs next to nothing.
 * When the living campus is ready it takes the lens over: `follow` with every frame, then `fade`.
 */
export class View {
  readonly el = document.createElement('div'); readonly pose: Pose; at: Place | null = null; /** The pictures of the place he stands at first were never asked for. */ bare = false; /** Resolves with the first thing one can see. */ readonly shown: Promise<void>; /** Resolves when what lies ahead is there in its full fineness. */ readonly ahead: Promise<void>;
  /** A finger pushes the picture (true) or turns the head as it does in the living campus (false). */ grab = false;
  /** A finger that lay on the picture when the living campus took over still turns the view: its way goes there. */ pass: ((dx: number, dy: number, touch: boolean) => void) | null = null;
  /** Whoever stands in the picture has pressed Escape. */ onLeave: (() => void) | null = null; /** W or the arrow key up, or a click while the mouse belongs to the view: go on in this direction (1 ahead, -1 back). */ onStep: ((way: number) => void) | null = null;
  /** A click or a tap on the picture, and the mouse over it (null: it has left): the direction that lies there, radians. */ onTap: ((yaw: number, pitch: number) => void) | null = null; onPoint: ((yaw: number, pitch: number) => void) | null = null; onPointAway: (() => void) | null = null; /** A finger rests on the picture. That is no tap. */ onHold: (() => void) | null = null;
  private paint: Painter; /** What each painter has got already. */ private filled = new WeakMap<Painter, Set<unknown>>(); /** The graphics system has failed once: it is not trusted again. */ private failed = false; /** Somebody has looked whether the first picture can be seen. */ private told = false; private kept = new Map<Place, { face: Map<number, Blob | HTMLCanvasElement>; far: Uint8Array | null }>(); /** What is on its way just now. */ private lines = new Map<Place, AbortController>(); /** Where he wants to go: that cannot wait for a quiet moment. */ private due: Place | null = null; /** Where he will want to go after that, if he walks on: that may not wait either. */ then: Place | null = null; private tell!: () => void; private clear!: () => void; private raf = 0; private last = 0; private dirty = true; private inside = false; private gone = false; private zoom = 1; private w = 1; private h = 1; private stop = new AbortController(); private aim: number | null = null; /** What he saw last, once he has left. */ private parting?: string | null;
  private t = 0; private drifting = true; private drift0 = 0; /** When the last picture was drawn, and how far apart pictures are here, milliseconds. */ private drew = 0; private beat = 16; private vx = 0; private vy = 0; private hands = new Map<number, [number, number]>(); private spread = 0; private quick = 0; private moved = 0; private rests = 0; private keys = new Set<string>(); /** C: he strolls. */ private slow = false; /** The key that was tapped twice and lets him run as long as it stays down; when each was pressed last. */ private runs = ''; private taps: Record<string, number> = { KeyW: -1e9, ArrowUp: -1e9 }; private move: { to: Place; /** What share of the way lies behind him. */ t: number; /** Metres that are really walked: a long way is cut short in the middle, and `near` is the share that is left. */ way: number; near: number; /** Metres a second, and seconds since he set off. */ v: number; age: number; /** At the pace of his keys. A click, or a short tap on a key, takes him there quicker. */ foot: boolean; onward: () => boolean; afoot: () => boolean; done: () => void } | null = null; /** He went on without stopping: how fast he came, and how far beyond the place. */ private flow = { v: 0, over: 0, at: -1e9 }; private led: { from: Pose; t: number; s: number } | null = null;
  constructor(parent: HTMLElement, start: Pose, public wish: Wishes, /** Without the graphics system; a number: so many pixels a picture has on each side. */ plain: boolean | number = false) {
    this.pose = { ...start }; this.shown = new Promise((f) => { this.tell = f; }); this.ahead = new Promise((f) => { this.clear = f; }); this.el.className = 'vw'; this.paint = painter(() => void this.fall(), plain); this.el.append(this.paint.el); parent.append(this.el); this.listen(); this.size(); this.wake();
  }

  // ---- pictures ----------------------------------------------------------------------------------------------------------
  /** Fetches a place and shows it while it arrives. `soon` is called as soon as one can go there: how far everything is and a small preview are here. `first`: only that much, for a place he may choose next. */
  async bring(p: Place, url: (name: string) => string, f: Files, soon?: () => void, first = false): Promise<void> {
    this.lines.get(p)?.abort(); let bad: unknown, n = 0, deep = Promise.resolve(); const jobs: Promise<void>[] = [], here = (): void => { if (p === this.at && ++n === 3) this.clear(); }; for (const [type, name] of [['image/avif', f.webp && !(await avif()) ? '' : f.avif], ['image/webp', f.webp]] as const) {
      if (!name) continue; const quit = new AbortController(), end = () => quit.abort(); this.stop.signal.addEventListener('abort', end); this.lines.set(p, quit); bad = null; jobs.length = n = 0;
      try { await fetchPano(url(name), type, { far: (b) => { deep = this.shape(p, b); }, sheet: (b) => { jobs.push(Promise.all([this.sheet(p, b), deep]).then(soon, () => undefined)); if (first) quit.abort(); }, face: (f, b) => { jobs.push(this.put(p, f, b).then(here, (e: unknown) => { bad ??= e; quit.abort(); })); } }, quit.signal, first ? f.head : 0); await Promise.all(jobs); if (!bad) return; } catch (e) { if (this.gone) return; await Promise.all(jobs); if (first && jobs.length) return; if (!bad) throw e; } // no connection: another format would not come either
      finally { this.stop.signal.removeEventListener('abort', end); if (this.lines.get(p) === quit) this.lines.delete(p); }
    }
    throw bad;
  }
  /** How many points of the screen one picture of the round would fill from side to side. The usual ones have 1024. */
  get fineness(): number { return (this.h * Math.min(devicePixelRatio || 1, 2, 1700 / this.h)) / Math.tan((this.angle * Math.PI) / 360); }
  /** Does a finer picture pay here, and can this device carry it? On a phone only somebody who looks closer sees the difference. */
  get keen(): boolean { return this.gl && this.beat < 34 && !(((navigator as { deviceMemory?: number }).deviceMemory ?? 8) < 4) && this.fineness > (matchMedia('(pointer: coarse)').matches && Math.min(innerWidth, innerHeight) < 700 ? 2300 : 1300); }
  /** He looks closer than the pictures are fine. */ onNear: (() => void) | null = null;
  /** The four sides of the place he stands in once more, twice as fine. They take their places when nothing moves; when he goes on they are not needed any more. */
  async sharpen(p: Place, url: string): Promise<void> {
    if (!(await avif()) || p !== this.at || this.lines.has(p) || this.gone || (this.paint.width?.(p) ?? 0) > 1024) return; const quit = new AbortController(), end = () => quit.abort(), jobs: Promise<void>[] = []; this.stop.signal.addEventListener('abort', end); this.lines.set(p, quit);
    try { await fetchPano(url, 'image/avif', { far() { /* known */ }, sheet() { /* there long ago */ }, face: (f, b) => { jobs.push(this.put(p, f, b, quit.signal)); } }, quit.signal); await Promise.all(jobs); } finally { if (this.lines.get(p) === quit) this.lines.delete(p); this.stop.signal.removeEventListener('abort', end); }
  }
  /** The line belongs to this place now: nothing else needs to arrive. */
  only(p: Place): void { this.due = p; for (const [o, l] of this.lines) if (o !== p) l.abort(); }
  /** Are there pictures of it missing that nothing is on its way for? */
  wants(p: Place): boolean { const k = this.kept.get(p); return !this.lines.has(p) && [0, 1, 2, 3, 4, 5].some((f) => !(k?.face.get(f) instanceof Blob)); }
  /** Is the picture that lies in this direction there, and not only its small preview? */
  sees(p: Place, yaw: number): boolean { return this.kept.get(p)?.face.get(((Math.round((yaw * 180 / Math.PI - p.yaw) / 90) % 4) + 4) % 4) instanceof Blob; }
  /** How far away things are from there, as in src/views/pano.ts; null when that has not arrived. */
  far(p: Place): Uint8Array | null { return this.kept.get(p)?.far ?? null; }
  /** Pictures of another place go to the graphics card while nothing moves: that takes some milliseconds each. */
  private async calm(p: Place, extra = false): Promise<void> { for (let i = 0; i < 200 && !this.gone && (extra || (p !== this.at && p !== this.due && p !== this.then && p !== this.move?.to)) && (this.hands.size || this.move || this.keys.size || this.vx || this.vy); i++) await new Promise((f) => setTimeout(f, 50)); }
  private keep(p: Place) { let k = this.kept.get(p); if (!k) this.kept.set(p, (k = { face: new Map(), far: null })); return k; }
  async shape(p: Place, far: Uint8Array): Promise<void> { this.keep(p).far = far; await this.calm(p); if (this.gone || this.kept.get(p)?.far !== far) return; this.paint.shape(p, far); this.dirty = true; this.wake(); }
  async put(p: Place, face: number, b: Blob | HTMLCanvasElement, extra?: AbortSignal): Promise<void> {
    await this.calm(p, !!extra); if (extra?.aborted) return; let with_ = this.paint; await with_.put(p, face, b); if (this.gone) return; this.keep(p).face.set(face, b); if (p === this.at && face === 0 && !this.told) { this.told = true; if (this.paint.works?.(p) === false) void this.fall(); } while (with_ !== this.paint) { with_ = this.paint; await with_.put(p, face, b); if (this.gone) return; }
    this.dirty = true; this.wake(); if (p === this.at && face === 0) this.tell();
  }
  /** Six small pictures side by side in one file, three over three: the first thing there is. */
  async sheet(p: Place, from: string | Blob): Promise<void> {
    const i = new Image(), src = typeof from === 'string' ? from : URL.createObjectURL(from); i.decoding = 'async'; i.src = src; try { await new Promise((ok, no) => { i.onload = ok; i.onerror = () => no(new Error(`${src} did not arrive`)); }); } finally { if (src !== from) setTimeout(() => URL.revokeObjectURL(src), 1000); } if (this.gone) return; const S = i.naturalWidth / 3, m = (S % 32) / 2 /* the margin around each, see tools/views/pack.mjs */, n = S - 2 * m;
    await Promise.all([0, 1, 2, 3, 4, 5].map((f) => { const c = document.createElement('canvas'); c.width = c.height = n; c.getContext('2d', { willReadFrequently: true })! /* in ordinary memory: what lies on the graphics card can get lost */.drawImage(i, (f % 3) * S + m, Math.floor(f / 3) * S + m, n, n, 0, 0, n, n); return this.put(p, f, c); }));
  }
  /** Forget a place. */
  drop(p: Place): void { if (p === this.at || p === this.move?.to) return; this.lines.get(p)?.abort(); this.kept.delete(p); this.paint.drop(p); }
  /** The pictures that are here for another painter, first those of the place he stands in. */
  private async fill(now: Painter, fits: () => boolean, only = false): Promise<void> {
    const l = new Set([...(this.at ? [this.at] : []), ...(this.move ? [this.move.to] : []), ...(only ? [] : this.kept.keys())]), has = this.filled.get(now) ?? new Set<unknown>(); this.filled.set(now, has);
    for (const p of l) { const k = this.kept.get(p); if (!k) continue; if (k.far && !has.has(k.far)) { has.add(k.far); now.shape(p, k.far); } for (const [f, b] of k.face) { if (this.gone || !fits()) return; if (this.kept.get(p) === k && !has.has(b)) { has.add(b); const job = now.put(p, f, b).then(() => { if (this.paint === now) { this.dirty = true; this.wake(); } }, () => undefined); if (now.gl) await job; } } }
  }
  /** The graphics system has left the page, or nothing of what it draws arrives. The browser's own means take its place in the same moment and get the pictures afterwards: as long as anything else is waited for, one looks into black. */
  private fall(): void {
    if (this.gone || !this.paint.gl) return; this.failed = true; const was = this.paint, now = (this.paint = painter(() => undefined, sharp())); console.info('pictures: the graphics system draws nothing any more, the browser does it by itself');
    now.size(this.w, this.h, devicePixelRatio || 1); this.el.style.background = 'linear-gradient(#b4c7dd,#c9d3d6 46%,#6f7d4e 54%,#4e5a35)'; /* a sky over a lawn, until the first picture is there again */ was.el.replaceWith(now.el); was.dispose(); void this.fill(now, () => this.paint === now); this.dirty = true; this.wake();
  }
  /** Back to the graphics system, when nothing else needs it any more. It takes over once it has the pictures of this place and has shown that it can draw them. */
  async regain(): Promise<void> {
    if (this.gone || this.paint.gl || this.failed) return; const was = this.paint, now: Painter = painter(() => { if (now === this.paint) this.fall(); }, false), fits = (): boolean => !this.gone && this.paint === was; if (!now.gl) { now.dispose(); return; } now.size(this.w, this.h, devicePixelRatio || 1);
    await this.fill(now, fits, true); const at = this.at; if (!fits() || !at || !now.works?.(at)) { this.failed ||= fits() && !!at; now.dispose(); return; } this.paint = now; was.el.replaceWith(now.el); this.draw(); was.dispose(); await this.fill(now, () => this.paint === now);
  }
  get gl(): boolean { return this.paint.gl; }
  /** WebGL 2 is there and draws. In Safari the question itself costs up to a second, because it opens a graphics system each time. */ get modern(): boolean { return !!this.paint.two; }
  /** Size on the page. */
  get width(): number { return this.w; } get height(): number { return this.h; }

  // ---- the visitor ---------------------------------------------------------------------------------------------------------
  /** He has left the start page and stands in the picture: keys work, and the mouse turns his head, as it will in the living campus. */
  enter(lock: boolean): void { this.inside = true; this.settle(); this.el.classList.add('in'); if (lock) try { (this.el.requestPointerLock({ unadjustedMovement: true } as PointerLockOptions) as unknown as Promise<void> | undefined)?.catch?.(() => undefined); } catch { /* then he drags */ } }
  leave(): void { this.inside = false; this.keys.clear(); this.runs = ''; this.el.classList.remove('in'); if (document.pointerLockElement === this.el) document.exitPointerLock(); }
  /** From now on his own hand holds the lens. */
  private settle(): void { this.drifting = false; this.aim = null; }
  /** Turns the view there softly, until his own hand takes it. */
  turnTo(yaw: number, pitch?: number): void { this.drifting = false; if (this.wish.calm) { this.pose.yaw = wrap(yaw); if (pitch !== undefined) this.pose.pitch = pitch; } else { this.aim = yaw; } this.refresh(); }
  /** Where he looks, or is about to look. */
  get heading(): number { return this.aim ?? this.pose.yaw; }
  /** Something that is drawn over the picture has changed. */
  refresh(): void { this.dirty = true; this.wake(); }
  /** What his fingers rest on, also after the view has let go of the keys: the living campus goes on with them. */ readonly held = new Set<string>();
  /** The living campus is ready to take over: he goes no further than to the next picture, and walks on from there by himself if he still holds the key. */ rest = false;
  /** Does he hold a key to go on (1), or back (-1)? */
  get pressing(): number { const l = this.keys; return this.rest ? 0 : l.has('KeyW') || l.has('ArrowUp') ? 1 : l.has('KeyS') || l.has('ArrowDown') ? -1 : 0; }
  /** How fast he goes, in the measure of the living campus: metres a second on foot. */
  get pace(): number { return !this.move ? 0 : this.move.foot || this.pressing ? this.gait : WALK; }
  private get gait(): number { const l = this.keys; return this.runs || l.has('ShiftLeft') || l.has('ShiftRight') ? RUN : this.slow ? STROLL : WALK; }
  /** The living campus holds the lens already. */
  get taken(): boolean { return !!this.led || this.gone; }
  /** The direction in which one looks through this point of the screen. */
  private through(x: number, y: number): [yaw: number, pitch: number] { return lens(this.pose.yaw, this.pose.pitch, this.pose.fov, this.w, this.h).away(x, y); }
  private turn(x: number, y: number): void { if (this.led) return; this.settle(); this.pose.yaw = wrap(this.pose.yaw + x); this.pose.pitch = clamp(this.pose.pitch + y, -1.45, 1.45); this.dirty = true; this.wake(); }
  /** Radians per pixel at which the picture sticks to the finger. */
  private get grip(): number { return (2 * Math.tan((this.angle * Math.PI) / 360)) / this.h; }
  private get angle(): number { return clamp(upright(this.wish.fov, this.w / this.h) * this.zoom, 18, 100); }
  private listen(): void {
    const el = this.el, { signal } = this.stop, on = <K extends keyof WindowEventMap>(t: EventTarget, k: K, f: (e: WindowEventMap[K]) => void, o: AddEventListenerOptions = {}) => t.addEventListener(k, ((e: WindowEventMap[K]) => { if (!signal.aborted) f(e); }) as unknown as EventListener, { ...o, signal }); // browsers from before 2021 do not know the signal
    on(window, 'resize', () => this.size()); on(el, 'contextmenu', (e) => e.preventDefault()); keep(el);
    on(window, 'pagehide', (e) => { if (e.persisted || this.gone) return; this.parting = this.glimpse(); this.paint.leave?.(); }); // Firefox would keep the pictures of every visit on the graphics card. What he sees is taken down first, for whoever asks for it after that
    on(el, 'pointerdown', (e) => { if (e.button || this.led) return; try { el.setPointerCapture(e.pointerId); } catch { /* it was too short */ } this.hands.set(e.pointerId, [e.clientX, e.clientY]); this.vx = this.vy = 0; this.spread = this.gap(); this.moved = 0; this.settle(); el.classList.add('held'); clearTimeout(this.rests); if (e.pointerType !== 'mouse' && this.hands.size === 1) this.rests = window.setTimeout(() => { if (this.hands.size === 1 && this.moved < 9 && this.inside && !this.led) { this.moved = 9; this.onHold?.(); } }, 450); });
    on(el, 'pointerleave', () => this.onPointAway?.());
    on(el, 'pointermove', (e) => {
      const h = this.hands.get(e.pointerId); if (!h) { if (this.onPoint && e.pointerType === 'mouse' && document.pointerLockElement !== el) this.onPoint(...this.through(e.clientX, e.clientY)); return; } const dx = e.clientX - h[0], dy = e.clientY - h[1], n = this.hands.size, now = performance.now(), dt = clamp(now - this.quick, 4, 60) / 1000; h[0] = e.clientX; h[1] = e.clientY; this.moved += Math.hypot(dx, dy); if (this.led) { if (n === 1) this.pass?.(dx, dy, e.pointerType !== 'mouse'); return; }
      if (n === 2) { const g = this.gap(); if (this.spread > 20 && g > 20) this.closer(this.spread / g); this.spread = g; }
      const head = e.pointerType !== 'mouse' && !this.grab, v = Math.hypot(dx, dy) / dt, q = clamp((v - 150) / 950, 0, 1), k = (head ? (0.004 + 0.0052 * q * q * (3 - 2 * q)) * this.wish.sensitivity : -this.grip) / n, x = dx * k, y = -dy * k * (head ? 0.8 * (this.wish.invertY ? -1 : 1) : 1);
      this.quick = now; const s = 1 - Math.exp(-dt / 0.04); this.vx += (x / dt - this.vx) * s; this.vy += (y / dt - this.vy) * s; this.turn(x, y);
    });
    const up = (e: PointerEvent): void => { if (!this.hands.delete(e.pointerId)) return; this.spread = this.gap(); if (!this.hands.size) { el.classList.remove('held'); if (performance.now() - this.quick > 60 || this.wish.calm) this.vx = this.vy = 0; else { const v = Math.hypot(this.vx, this.vy); if (v > 5) { this.vx *= 5 / v; this.vy *= 5 / v; } } if (this.moved < 9 && this.inside && e.type === 'pointerup' && !this.led) { if (document.pointerLockElement === el || !this.onTap) this.onStep?.(1); else this.onTap(...this.through(e.clientX, e.clientY)); } this.wake(); } }; on(el, 'pointerup', up); on(el, 'pointercancel', up);
    on(el, 'wheel', (e) => { if (this.led) return; e.preventDefault(); this.closer(Math.exp(clamp(e.deltaY * (e.deltaMode ? 30 : 1), -120, 120) * 0.0012)); }, { passive: false });
    on(window, 'mousemove', (e) => { if (document.pointerLockElement !== el || Math.abs(e.movementX) > 400 || Math.abs(e.movementY) > 400) return; const k = 0.0021 * this.wish.sensitivity; this.turn(e.movementX * k, -e.movementY * k * (this.wish.invertY ? -1 : 1)); });
    let had = false; document.addEventListener('pointerlockchange', () => { const l = document.pointerLockElement; if (had && !l && this.inside && !this.led) this.onLeave?.(); had = l === el; }, { signal: this.stop.signal });
    on(window, 'keydown', (e) => { if (/^(Arrow(Left|Right|Up|Down)|Key[WASD]|Shift(Left|Right))$/.test(e.code) && !e.ctrlKey && !e.metaKey && !e.altKey) this.held.add(e.code); if (!this.inside || this.led || e.ctrlKey || e.metaKey || e.altKey || /^(input|textarea|select)$/i.test((e.target as HTMLElement)?.tagName ?? '')) return; const fresh = !this.keys.has(e.code); /* or held since before he came in here */ if (/^Shift/.test(e.code)) this.keys.add(e.code); else if (e.shiftKey) this.keys.add('ShiftLeft'); if (e.code === 'KeyC' && !e.repeat) this.slow = !this.slow; if (/^(Arrow(Left|Right|Up|Down)|Key[WASD])$/.test(e.code)) { e.preventDefault(); this.keys.add(e.code); if (!e.repeat && e.code in this.taps) { if (e.timeStamp - this.taps[e.code] < TWICE) this.runs = e.code; this.taps[e.code] = e.timeStamp; } if (/Left|Right|[AD]$/.test(e.code)) this.settle(); else this.drifting = false; if (fresh && this.pressing) this.onStep?.(this.pressing); this.wake(); } });
    on(window, 'keyup', (e) => { for (const l of [this.keys, this.held]) { l.delete(e.code); if (/^Shift/.test(e.code)) { l.delete('ShiftLeft'); l.delete('ShiftRight'); } /* of two pressed together Windows reports only one */ if (e.key === 'Meta') l.clear(); /* and a Mac none that was let go beside Cmd */ } if (e.code === this.runs) this.runs = ''; }); on(window, 'blur', () => { this.keys.clear(); this.held.clear(); this.runs = ''; }); document.addEventListener('visibilitychange', () => { this.last = 0; this.wake(); }, { signal: this.stop.signal });
  }
  private gap(): number { const [a, b] = [...this.hands.values()]; return b ? Math.hypot(a[0] - b[0], a[1] - b[1]) : 0; }
  private closer(k: number): void { const was = this.keen; this.zoom = clamp(this.zoom * k, 0.5, 1.25); if (!was && this.keen) this.onNear?.(); this.dirty = true; this.wake(); }

  // ---- from place to place -------------------------------------------------------------------------------------------------
  /** The place that is seen first. */
  stand(p: Place): void { this.at = p; Object.assign(this.pose, { x: p.x, y: p.y, z: p.z }); this.dirty = true; this.wake(); }
  /** To a place whose pictures are here: past the things in between, `reach` metres of it at most, or without any movement for whoever wants none (and where there is no depth). `onward`: he will not stop there. `afoot`: he goes by himself, at the pace of his keys. */
  go(to: Place, reach = 22, onward: () => boolean = () => false, afoot: () => boolean = () => false): Promise<void> {
    return new Promise((done) => {
      const a = this.at; if (this.move || !a || to === a) { done(); return; } if (reach && !this.wish.calm && this.paint.rehearse?.(a)) this.draw(); const all = Math.max(1, Math.hypot(to.x - a.x, to.y - a.y, to.z - a.z)), way = this.fades ? 0 : Math.min(all, reach), on = way > 0 && this.flows;
      this.move = { to, t: on ? Math.min(0.5, this.flow.over / way) : 0, way, near: way / all, v: on ? this.flow.v : 0, age: on ? 1 : 0, foot: on || afoot(), onward, afoot, done }; this.wake();
    });
  }
  /** Sets off softly, stops softly, and does not stop at all as long as he goes on: what lies between the pictures is a walk and not a row of jumps. */
  private walk(m: NonNullable<View['move']>, dt: number): void {
    if (!m.way) { m.t = Math.min(1, m.t + dt / 0.35); return; } if ((m.age += dt) < 0.25) m.foot = m.afoot(); /* let go at once: that was a tap */ const on = m.onward(), top = m.foot ? Math.min(this.gait * QUICKER, m.way / 0.5) : m.way / 0.7, a = Math.max(top, m.v) / 0.22; m.v = Math.min(m.v + clamp(top - m.v, -a * dt, a * dt), on ? Infinity : Math.max(0.6, Math.sqrt(2 * a * m.way * (1 - m.t)))); const s = m.t + (m.v * dt) / m.way; m.t = Math.min(1, s); if (s >= 1 && on) this.flow = { v: m.v, over: (s - 1) * m.way, at: performance.now() };
  }
  get moving(): boolean { return !!this.move; }
  /** One place fades into the next, nothing moves. */ get fades(): boolean { return this.wish.calm || !this.paint.deep; }
  /** He has just come to a place and does not stop there. */ get flows(): boolean { return performance.now() - this.flow.at < 70; }

  // ---- the living campus takes over ------------------------------------------------------------------------------------------
  /** The lens of the living campus in this frame. The picture comes to it softly and then stays with it; what is near moves past what is far. The less there is between the two, the sooner it is there. */
  follow(e: Pose, dt: number): void { const p = this.pose, l = (this.led ??= { from: { ...p }, t: 0, s: this.wish.calm ? 0 : 0.6 * Math.min(1, Math.max(Math.hypot(e.x - p.x, e.y - p.y, e.z - p.z) / 0.5, Math.abs(wrap(e.yaw - p.yaw)) / 0.2, Math.abs(e.pitch - p.pitch) / 0.2, Math.abs(e.fov - p.fov) / 8)) }); l.t += dt; Object.assign(p, mix(l.from, e, l.t < l.s ? ease(l.t / l.s) : 1)); this.leave(); cancelAnimationFrame(this.raf); this.raf = 0; this.draw(); }
  /** How far the living lens is from what this picture shows: 0 when `follow` has arrived. */
  get arriving(): number { return this.led ? Math.max(0, this.led.s - this.led.t) : 0.6; }
  /** The living campus is seen through the picture, then alone. */
  fade(seconds: number): Promise<void> { const s = this.el.style; s.pointerEvents = 'none'; s.transition = `opacity ${seconds}s linear`; s.opacity = '0'; return new Promise((f) => setTimeout(() => { this.close(); f(); const away = (): void => { if (this.hands.size) setTimeout(away, 200); else { this.stop.abort(); this.el.remove(); } }; away(); /* the last finger must be able to leave first */ }, seconds * 1000 + 80)); }
  /** What he sees now, small (about 250 000 points, JPEG), for the moment in which he comes back to this page. Null when the browser's own means put it there. */
  glimpse(): string | null {
    if (this.parting !== undefined) return this.parting; const from = this.paint.el; if (!(from instanceof HTMLCanvasElement) || this.gone || ((from.getContext('webgl2') ?? from.getContext('webgl')) as WebGLRenderingContext | null)?.isContextLost()) return null; this.draw(); const k = Math.min(1, Math.sqrt(250e3 / Math.max(1, from.width * from.height))), c = document.createElement('canvas'); c.width = Math.round(from.width * k); c.height = Math.round(from.height * k); c.getContext('2d')!.drawImage(from, 0, 0, c.width, c.height); return c.toDataURL('image/jpeg', 0.7);
  }
  /** Nothing of it is needed any more; the page may hold on to this object, so it lets go of the graphics system. */
  private close(): void { this.gone = true; cancelAnimationFrame(this.raf); this.kept.clear(); this.paint.dispose(); this.paint.el.remove(); this.paint = painter(() => undefined, true); }
  dispose(): void { if (this.gone) return; this.stop.abort(); this.close(); this.el.remove(); this.tell(); }

  // ---- drawing -------------------------------------------------------------------------------------------------------------
  /** Asked for once: reading it in every picture would make the browser arrange the whole page again. */
  private size(): void { this.w = this.el.clientWidth || innerWidth; this.h = Math.max(1, this.el.clientHeight || innerHeight); this.paint.size(this.w, this.h, devicePixelRatio || 1); this.dirty = true; this.wake(); }
  private wake(): void { if (!this.raf && !this.gone && !this.led) this.raf = requestAnimationFrame((t) => this.step(t)); }
  /** Draws only when something has changed: the machine has the living campus to build at the same time. */
  private step(now: number): void {
    this.raf = 0; if (document.hidden) return; const dt = this.last ? clamp((now - this.last) / 1000, 0, 0.05) : 0.016 /* Safari 15 now and then gives a picture the time of the first one */, p = this.pose, m = this.move, gap = now - this.last; if (this.last && gap > 0 && gap < 400) this.beat += (gap - this.beat) * 0.015; this.last = now; let more = false;
    // Barely moving: it is a place, not a wallpaper. Seven points a second are smooth with thirty pictures, and a device that cannot do even that has the campus to build and leaves it.
    if (this.drifting && !this.wish.calm && this.at) { this.t += dt; more = true; if (this.beat > 42) this.drifting = false; else if (now - this.drew > 28) { const a = 0.05 * soft(0.5, 5, this.t) * Math.sin(this.t * 0.16); p.yaw += a - this.drift0; this.drift0 = a; this.dirty = true; } }
    if (!this.hands.size && (this.vx || this.vy)) { const T = this.grab ? 0.22 : 0.055, q = Math.exp(-dt / T), k = T * (1 - q); this.turn(this.vx * k, this.vy * k); this.vx *= q; this.vy *= q; if (Math.hypot(this.vx, this.vy) < 0.02) this.vx = this.vy = 0; more = true; }
    const l = this.keys, s = (l.has('ArrowRight') || l.has('KeyD') ? 1 : 0) - (l.has('ArrowLeft') || l.has('KeyA') ? 1 : 0); if (s) { this.turn(s * 1.5 * dt, 0); more = true; }
    if (this.aim !== null) { const d = wrap(this.aim - p.yaw); if (Math.abs(d) < 0.002) { p.yaw = wrap(this.aim); this.aim = null; } else p.yaw = wrap(p.yaw + d * (1 - Math.exp(-dt / 0.16))); more = this.dirty = true; }
    if (m && this.at) { this.walk(m, dt); const k = m.t, a = this.at, b = m.to; p.x = a.x + (b.x - a.x) * k; p.y = a.y + (b.y - a.y) * k; p.z = a.z + (b.z - a.z) * k; more = this.dirty = true; }
    const f = this.angle; if (Math.abs(p.fov - f) > 0.01) { p.fov = this.wish.calm ? f : p.fov + (f - p.fov) * (1 - Math.exp(-dt / 0.07)); this.dirty = more = true; }
    if (this.dirty) { this.drew = now; this.draw(); } if (m && m.t >= 1) { this.at = m.to; this.move = null; Object.assign(p, { x: m.to.x, y: m.to.y, z: m.to.z }); this.draw(); m.done(); } if (more) this.wake(); else this.last = 0;
  }
  private draw(): void { this.dirty = false; const m = this.move, a = this.at, p = this.pose; if (a) { if (!m) this.paint.draw(p, a); else { const b = m.to, k = m.t * m.near, q = k - m.near, d = [b.x - a.x, b.y - a.y, b.z - a.z]; this.paint.draw({ ...p, x: a.x + d[0] * k, y: a.y + d[1] * k, z: a.z + d[2] * k }, a, b, soft(m.near ? 0.32 : 0, m.near ? 0.68 : 1, m.t), { ...p, x: b.x + d[0] * q, y: b.y + d[1] * q, z: b.z + d[2] * q }); } } this.onDraw?.(p); }
  /** After every picture: for whatever is drawn over it. */ onDraw: ((p: Pose) => void) | null = null;
}
