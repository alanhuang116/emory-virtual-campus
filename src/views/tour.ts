import './tour.css';
import type { SurfaceType } from '../core/types.ts';
import type { Text } from '../ui/host.ts';
import { pick } from '../ui/i18n.ts';
import NET from './net.json';
import { lens, type Pose } from './paint.ts';
import type { Place } from './pano.ts';
import type { Files, View } from './view.ts';

/** A place of the net (tools/views/net.mjs): what one sees there, and the places one can go to. */
export interface Stop extends Place { /** Of the described place it shows, or `w` and a number on the way. */ id: string; to: Stop[]; /** Other described places in sight. */ also: readonly string[]; files: Files; /** Six small pictures in a file of their own. */ sheet?: string; /** The four sides once more, twice as fine, for a large screen. */ sharp?: string; /** What one stands on there. */ on?: SurfaceType }
export interface Words { /** Where a way leads, for a sign and for those who do not see it. `yaw` in radians. */ way(from: Stop, to: Stop, yaw: number): { sign: string; label: string }; /** A picture did not arrive. */ missing(): void }
interface Arrow { to: Stop; yaw: number; metres: number; el: HTMLButtonElement; /** One further out: another arrow points nearly the same way. */ ring: number }
/** What is here of a place: enough to go there (`soon`), or everything. */
interface Load { soon: Promise<void>; /** `soon` has come true. */ near: boolean; all: Promise<void>; whole: boolean; done: boolean }

const EYES = 1.72, DEG = Math.PI / 180, SIDE = 96, WIDE = 0.62, SHAPE = [[48, 14], [90, 58], [74, 75], [48, 48], [22, 75], [6, 58]], line = (l: number[][]): string => `M${l.map((p) => p.map((v) => +v.toFixed(1)).join(' ')).join(' ')}Z`, svg = `<svg viewBox="0 0 96 96" aria-hidden="true"><path d="${line(SHAPE)}"/></svg>`;
/** A browser that cannot lay things into depth (WebKit on Windows) would show the arrows from above: there every corner is put in its place. */
const DEEP = matchMedia('(-webkit-transform-3d)').matches;
/** He has come here with the Tab key. */
const byKey = (e: Element): boolean => { try { return e.matches(':focus-visible'); } catch { return false; } };
const wrap = (a: number): number => a - Math.round(a / (2 * Math.PI)) * 2 * Math.PI, metres = (a: Place, b: Place): number => Math.hypot(b.x - a.x, b.z - a.z), toward = (a: { x: number; z: number }, b: { x: number; z: number }): number => Math.atan2(b.x - a.x, a.z - b.z);

let all: Stop[] | null = null;
/** All places. `first` is the start, whose pictures lie elsewhere (src/views/first.ts). */
export function stops(first: Place & { files: Files; sheet: string }): Stop[] {
  if (all) return all; const raw = NET.places as { id: string; x: number; y: number; z: number; yaw: number; to: number[]; also?: string[]; file?: string; head?: number; sharp?: string; on?: string }[], l = raw.map((p): Stop => { const o = { id: p.id, to: [], also: p.also ?? [], on: p.on as SurfaceType | undefined }; return p.file ? { ...o, x: p.x, y: p.y, z: p.z, yaw: p.yaw, files: { avif: '', webp: p.file, head: p.head }, sharp: p.sharp } : Object.assign(first, o); }); raw.forEach((p, i) => { l[i].to = p.to.map((n) => l[n]); }); return (all = l);
}

const SIDES: Text[] = [['north', '北'], ['north-east', '东北'], ['east', '东'], ['south-east', '东南'], ['south', '南'], ['south-west', '西南'], ['west', '西'], ['north-west', '西北']].map(([en, zh]) => ({ en, zh }));
/** The signs of the ways: the first place with a name that one comes to there, ahead and not at the end of another arrow. `name`: of a described place, by its id. */
export function signs(name: (id: string) => Text | null): Pick<Words, 'way'> {
  const called = (s: Stop): Text | null => (/^w\d+$/.test(s.id) ? null : name(s.id === 'start' ? 'quadrangle' : s.id)), ahead = (from: Stop, to: Stop): Text | null => {
    const far = new Map<Stop, number>([[to, 0]]), open = [to]; while (open.length) { open.sort((a, b) => far.get(a)! - far.get(b)!); const a = open.shift()!, n = a === to || (!from.to.includes(a) && Math.cos(toward(from, a) - toward(from, to)) > 0.4) ? called(a) : null; if (n) return n; for (const b of a.to) { const d = far.get(a)! + metres(a, b); if (b === from || d > 100 || d >= (far.get(b) ?? 1e9) || metres(from, b) < metres(from, a)) continue; far.set(b, d); if (!open.includes(b)) open.push(b); } } return null; // never back
  };
  return { way: (from, to, yaw) => { const n = ahead(from, to), sign = n ? pick(n) : '', side = SIDES[((Math.round((yaw * 4) / Math.PI) % 8) + 8) % 8]; return { sign, label: pick({ en: `Go on to the ${side.en}${sign && `: ${sign}`}`, zh: `向${side.zh}走${sign && `：${sign}`}` }) }; } };
}

/** From picture to picture, as in a street view: by the arrows on the ground, by a click in any direction, by W or the arrow key, or along a route. */
export class Tour {
  at: Stop; /** Called when he stands at another place. */ onArrive: ((s: Stop) => void) | null = null; /** Fetch what he may want next while nothing else is on the line. */ ahead = true;
  private el = document.createElement('div'); private tip = document.createElement('span'); private arrows: Arrow[] = []; private hot: Arrow | null = null; private loads = new Map<Stop, Load>(); private want: Stop | null = null; private last: Stop | null = null; /** While he walks on: the place after the next one. */ private then: Stop | null = null; private path: Stop[] = []; private walks = false; private onward: Stop | null = null; private stop = new AbortController(); private size = ''; private was: View['onDraw'];
  constructor(readonly stops: Stop[], private view: View, private url: (name: string) => string, private words: Words) {
    this.at = stops.find((s) => s === view.at) ?? stops[0]; if (!view.bare) this.loads.set(this.at, { soon: Promise.resolve(), near: true, all: this.at === stops[0] ? view.ahead : Promise.resolve(), whole: true, done: false }); void view.ahead.then(() => { const l = this.loads.get(stops[0]); if (l) l.done = true; this.next(); });
    this.el.className = 'vw-net'; this.tip.className = 'vw-tip'; this.el.append(this.tip); view.el.append(this.el);
    view.onStep = (way) => { this.halt(); void this.step(way); }; view.onTap = (yaw, pitch) => { const a = this.toward(yaw, pitch); if (a) { this.halt(); void this.go(a.to); } }; view.onPoint = (yaw, pitch) => this.point(this.toward(yaw, pitch)); view.onPointAway = () => this.point(null); view.onNear = () => void this.finer(); this.was = view.onDraw; view.onDraw = (p) => { this.was?.(p); this.lay(p); }; this.arrive(); if (view.pressing) void this.step(view.pressing); /* he has begun with this key and holds it still */
  }
  dispose(): void { this.stop.abort(); this.halt(); this.el.remove(); Object.assign(this.view, { onStep: null, onTap: null, onPoint: null, onPointAway: null, onNear: null, onDraw: this.was }); this.view.el.classList.remove('ways'); }

  // ---- the ways on ----
  private arrive(): void {
    const { at } = this; for (const a of this.arrows) a.el.remove(); this.hot = null; this.arrows = at.to.map((to) => { const el = document.createElement('button'), a: Arrow = { to, yaw: toward(at, to), metres: metres(at, to), el, ring: 0 }; el.type = 'button'; el.className = 'vw-go'; el.innerHTML = svg; el.onclick = () => { this.halt(); void this.go(to); }; el.onfocus = () => { if (byKey(el)) this.view.turnTo(a.yaw); this.point(a); }; el.onblur = () => this.point(null); return a; }).sort((a, b) => a.yaw - b.yaw);
    for (const a of [...this.arrows].sort((p, q) => p.metres - q.metres)) while (this.arrows.some((b) => b !== a && b.metres < a.metres && b.ring === a.ring && Math.abs(wrap(a.yaw - b.yaw)) < 0.45)) a.ring++;
    this.el.prepend(...this.arrows.map((a) => a.el)); this.tell(); this.mark(); this.el.classList.add('on'); this.view.refresh();
  }
  /** Again after the language has changed. */
  tell(): void { for (const a of this.arrows) a.el.setAttribute('aria-label', this.words.way(this.at, a.to, a.yaw).label); this.point(this.hot); }
  private mark(): void { for (const a of this.arrows) { a.el.classList.toggle('way', a.to === this.onward); a.el.classList.toggle('wait', a.to === this.want); a.el.classList.toggle('hot', a === this.hot); } this.view.el.classList.toggle('busy', !!this.want); }
  private point(a: Arrow | null): void { this.hot = a; this.view.el.classList.toggle('ways', !!a); const sign = a ? this.words.way(this.at, a.to, a.yaw).sign : ''; if (sign) this.tip.textContent = sign; this.tip.classList.toggle('on', !!sign); this.size = ''; this.mark(); this.view.refresh(); }
  /** The way that lies nearest to this direction. The sky leads nowhere. */
  private toward(yaw: number, pitch: number, most = 0.7): Arrow | null { if (pitch > 0.45 || this.view.moving) return null; let best: Arrow | null = null, low = most; for (const a of this.arrows) { const d = Math.abs(wrap(a.yaw - yaw)); if (d < low) { low = d; best = a; } } return best; }
  /** Puts the arrows on the ground. Looking up he still sees them at the lower edge. */
  private lay(e: Pose): void {
    if (this.view.moving) { this.el.classList.remove('on'); return; } const { width: w, height: h } = this.view, L = lens(e.yaw, Math.min(e.pitch, 0.1), e.fov, w, h), r = EYES / (0.6 * Math.tan((e.fov * DEG) / 2)), k = Math.min(WIDE, (r * 0.3 * w) / h) / SIDE * (r / 2.8), half = (SIDE / 2) * k;
    for (const a of this.arrows) {
      const s = Math.sin(a.yaw), c = Math.cos(a.yaw), d = r * (1 + 0.45 * a.ring), z = L.ahead([s * d, -EYES, -c * d]), on = z > 0.35 * d; a.el.style.visibility = on ? 'visible' : 'hidden'; if (on) { const o = [s * (d + half) - c * half, -EYES, -c * (d + half) - s * half], x = [c * k, 0, s * k], y = [-s * k, 0, c * k]; if (DEEP) a.el.style.transform = L.lay(o, x, y); else this.trace(a.el, SHAPE.map(([u, v]) => { const p = o.map((q, i) => q + x[i] * u + y[i] * v), g = L.f / L.ahead(p); return [w / 2 + g * L.right(p), h / 2 - g * L.up(p)]; })); }
      if (a === this.hot && this.tip.classList.contains('on')) { const v = [s * (d + half), -EYES, -c * (d + half)], q = L.f / L.ahead(v); if (!this.size) this.size = `${this.tip.offsetWidth},${this.tip.offsetHeight}`; const [tw, th] = this.size.split(',').map(Number); this.tip.style.visibility = on ? '' : 'hidden'; this.tip.style.transform = `translate(${Math.min(w - tw - 8, Math.max(8, w / 2 + q * L.right(v) - tw / 2)).toFixed(1)}px,${(h / 2 - q * L.up(v) - th - 10).toFixed(1)}px)`; }
    }
  }
  private trace(el: HTMLElement, l: number[][]): void { const [x, y] = [0, 1].map((i) => Math.min(...l.map((p) => p[i])) - 3), [w, h] = [x, y].map((v, i) => Math.max(...l.map((p) => p[i])) + 3 - v); Object.assign(el.style, { transform: `translate(${x}px,${y}px)`, width: `${w}px`, height: `${h}px` }); const g = el.firstElementChild!; g.setAttribute('viewBox', `0 0 ${w} ${h}`); g.firstElementChild!.setAttribute('d', line(l.map((p) => [p[0] - x, p[1] - y]))); }

  // ---- going ----
  /** Ahead (1) or back (-1) from where he looks; ahead along the route he follows, unless he looks straight at another way. Where nothing leads ahead he turns to the next way on. */
  async step(way: number): Promise<void> {
    const { view } = this; if (this.want || view.moving) return; const h = view.heading + (way < 0 ? Math.PI : 0), off = (a: Arrow): number => Math.abs(wrap(a.yaw - h)); let a = this.toward(h, 0, 1.15); if (way > 0) { const r = this.arrows.find((x) => x.to === this.onward); if (r && off(r) < 1.75 && (!a || off(a) > 0.35)) a = r; }
    if (a) await this.go(a.to, way > 0, undefined, () => view.pressing !== 0); else if (way > 0 && (a = this.toward(h, 0, 4))) view.turnTo(a.yaw);
  }
  /** Where one gets to from a place when one goes on in this direction. */
  private lead(at: Stop, yaw: number): Stop | null { let best: Stop | null = null, low = 1.15; for (const s of at.to) { const d = Math.abs(wrap(toward(at, s) - yaw)); if (d < low) { low = d; best = s; } } return best; }
  /** To one of the places around him. `turn`: he looks where he goes. `afoot`: he goes at the pace of his keys. The next wish counts as long as he has not set off. */
  async go(to: Stop, turn = false, reach?: number, afoot?: () => boolean): Promise<boolean> {
    const { view } = this; if (view.moving || view.taken || to === this.at) return false; this.want = to; this.mark(); view.only(to);
    try { await Promise.race([this.load(to).soon, new Promise((_, no) => setTimeout(() => no(new Error('it takes too long')), 20000))]); } catch (e) { if (this.want === to && !this.stop.signal.aborted) { this.want = null; this.mark(); console.warn('picture', to.id, e); this.words.missing(); } return false; }
    if (this.want !== to || view.moving || view.taken) return false; const from = this.at; if (turn) view.turnTo(toward(from, to)); this.point(null);
    // As long as he holds the key or follows a route he walks on without a stop, but not faster than the pictures come. The one after the next is fetched on the way.
    const after = (): Stop | null => { const n = this.path[0] ?? (turn && view.pressing > 0 ? this.lead(to, view.heading) : null); return n === from ? null : n; }; void this.load(to).all.then(() => { const n = this.at === to || (this.at === from && view.moving) ? after() : null; if (n && n !== this.then) { this.then = view.then = n; this.load(n); } }, () => undefined);
    await view.go(to, reach, () => { const n = after(); return !!n && !!this.loads.get(n)?.near && view.sees(to, view.heading); }, afoot); if (view.at !== to) return false;
    this.want = null; this.last = from; this.at = to; if (this.then === to || !(this.path.length || view.pressing > 0)) this.then = view.then = null; if (view.wants(to)) this.loads.delete(to); this.load(to); /* what was given up when he went on before */ this.arrive(); this.onArrive?.(to); this.trim(); this.next(); if (!this.path.length && view.pressing > 0) { if (view.fades) await new Promise((f) => setTimeout(f, 600)); /* or it would flicker */ if (view.pressing > 0) void this.step(1); } return true;
  }
  /** Straight to any place, without going there. Also to the one he stands at, when its pictures were never asked for (`bare`) or have not arrived: whoever comes back to this page and was at the start would look into nothing. */
  async jump(to: Stop, yaw?: number): Promise<boolean> {
    this.halt(); const here = to === this.at; if (here && this.loads.has(to)) { if (yaw !== undefined) this.view.turnTo(yaw); return true; }
    const l = this.load(to); let came = true; this.want = to; this.mark(); this.view.only(to); await l.soon.catch(() => { came = false; }); if (this.want !== to) return false; if (yaw !== undefined && !this.view.moving) this.view.pose.yaw = wrap(yaw); if (!here) return this.go(to, false, 0);
    this.want = null; this.mark(); this.view.refresh(); if (came) this.next(); else this.words.missing(); return came;
  }
  nearest(x: number, z: number): Stop { return this.stops.reduce((a, b) => (Math.hypot(b.x - x, b.z - z) < Math.hypot(a.x - x, a.z - z) ? b : a)); }

  /** Shortest way over the net. `along` (x, z, x, z, …): one that stays near this line. */
  way(from: Stop, to: Stop, along: ArrayLike<number> | null = null): Stop[] {
    const far = new Map<Stop, number>([[from, 0]]), by = new Map<Stop, Stop>(), open = new Set([from]), aside = (x: number, z: number): number => { let d = 1e9; if (along) for (let i = 0; i + 3 < along.length; i += 2) { const ax = along[i], az = along[i + 1], dx = along[i + 2] - ax, dz = along[i + 3] - az, k = Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1))); d = Math.min(d, Math.hypot(ax + dx * k - x, az + dz * k - z)); } return along ? d : 0; };
    while (open.size) { let a!: Stop, low = Infinity; for (const o of open) if (far.get(o)! < low) { low = far.get(o)!; a = o; } if (a === to) break; open.delete(a); for (const b of a.to) { const d = low + metres(a, b) * (1 + Math.min(3, aside((a.x + b.x) / 2, (a.z + b.z) / 2) / 14)) + 2; if (d < (far.get(b) ?? Infinity)) { far.set(b, d); by.set(b, a); open.add(b); } } }
    if (!by.has(to)) return []; const l = [to]; while (l[0] !== from) l.unshift(by.get(l[0])!); return l.slice(1);
  }
  /** Which arrow belongs to the route he follows; null: none. */
  guide(to: Stop | null): void { if (to !== this.onward) { this.onward = to; this.mark(); } }
  /** Goes from place to place until the last one, or until he does something himself. */
  async walk(path: Stop[]): Promise<void> { this.path = [...path]; if (this.walks) return; this.walks = true; try { for (let s; (s = this.path.shift()) && !this.stop.signal.aborted; ) { if (!(await this.go(s, true, undefined, () => true)) || this.stop.signal.aborted) break; if (this.path.length && !this.view.flows) await new Promise((f) => setTimeout(f, 650)); } } finally { this.walks = false; this.path = []; } }
  halt(): void { this.path = []; }
  /** He stands still, the screen has more points than the picture, and the line has shown that it is quick: the finer pictures of this place. */
  private async finer(): Promise<void> {
    const { at, view } = this, l = this.loads.get(at); if (!at.sharp || !l?.done || this.want || view.moving || !view.keen || (navigator as { connection?: { saveData?: boolean } }).connection?.saveData) return;
    if (this.quick()) await view.sharpen(at, this.url(at.sharp)).catch(() => undefined);
  }
  /** Did the last pictures come at more than 2.3 Mbit/s? Anything that is only an addition would take longer than one looks otherwise. Null: none has arrived yet. */
  quick(): boolean | null { const mine = new URL(this.url(''), location.href).href, r = (performance.getEntriesByType('resource') as PerformanceResourceTiming[]).filter((e) => e.encodedBodySize > 1e5 && e.name.startsWith(mine)).pop(); return r ? r.encodedBodySize / Math.max(1, r.responseEnd - r.requestStart) > 290 : null; }
  /** The pictures of the place where he is are complete. */
  settled(): Promise<unknown> { return this.loads.get(this.at)?.all.catch(() => undefined) ?? Promise.resolve(); }

  // ---- what is fetched, and what is kept ----
  private load(s: Stop, first = false): Load {
    const had = this.loads.get(s); if (had && (had.whole || first)) return had; let ok!: () => void, no!: (e: unknown) => void; const soon = new Promise<void>((a, b) => { ok = a; no = b; }), { view, url } = this, l: Load = { soon: had ? had.soon.catch(() => soon) : soon, near: !!had?.near, all: soon, whole: !first, done: false }; soon.catch(() => undefined); l.soon.then(() => { l.near = true; }, () => undefined); this.loads.set(s, l); // its small preview may still be on the way: that is broken off, and the whole one brings it
    l.all = (async () => { if (s.sheet) { await view.sheet(s, url(s.sheet)); ok(); } await view.bring(s, url, s.files, ok, first); l.done = !first; ok(); })().catch((e: unknown) => { if (this.loads.get(s) === l) this.loads.delete(s); no(e); }); return l;
  }
  /** Three places at most stay whole: this one, the last one, the next one. Of its other neighbours only the small previews. */
  private trim(): void { const near = new Set(this.at.to); for (const [s, l] of this.loads) if (s !== this.at && s !== this.last && s !== this.want && s !== this.then && (l.whole || !near.has(s))) { this.view.drop(s); this.loads.delete(s); } }
  /** When this place is complete and the line is idle: the small previews of its neighbours, so that every step begins at once, and the one that lies ahead. */
  private next(): void {
    const at = this.at, l = this.loads.get(at); if (!this.ahead || !l || (navigator as { connection?: { saveData?: boolean } }).connection?.saveData) return; const free = (): boolean => this.at === at && !this.want && !this.stop.signal.aborted && !this.view.taken;
    void l.all.then(async () => { const by = (s: Stop): number => Math.abs(wrap(toward(at, s) - this.view.pose.yaw)) + (s === this.last ? 2 : 0); for (const s of [...at.to].sort((a, b) => by(a) - by(b))) { if (!free()) return; await this.load(s, true).soon.catch(() => undefined); } await new Promise((f) => setTimeout(f, 300)); if (free()) await this.finer(); const s = this.path[0] ?? [...at.to].sort((a, b) => by(a) - by(b))[0]; if (free() && s && by(s) < 1.2) this.load(s); for (let i = 0; at.sharp && i < 4; i++) { await new Promise((f) => setTimeout(f, 2500)); if (!free()) return; await this.finer(); } /* perhaps the device had its hands full just then */ });
  }
}
