import type { Season } from '../core/types.ts';
import { called } from './called.ts';
import { EXTENT, type Cartographer, type View } from './cartography.ts';
import type { Place } from './content.ts';
import { group } from './content.ts';
import type { Lifted } from './dive.ts';
import { brush, clamp, h, lerp } from './dom.ts';
import type { Atlas, Building } from './geo.ts';
import { inside } from './geo.ts';
import { dist, getLang, pick } from './i18n.ts';
import { ICON, type IconName } from './icons.ts';
import { keep } from './press.ts';
import { rem } from './sizes.ts';
import { areaName, short } from './where.ts';

/** Something small that can be used or looked at. */
export type MarkKind = 'bike' | 'shuttle' | 'frisbee' | 'art';
export interface Mark { id: string; kind: MarkKind; name: string; /** Campus metres. */ x: number; y: number }
export interface Hit { place: Place | null; building: Building | null; mark?: Mark | null; /** It is the sign of the place, or its name, and not its roof. */ sign?: boolean }
export const BLUE = '#002f6c', DEEP = '#0c2340', LINK = '#0033a0', YELLOW = '#f2a900', WHITE = '#fff';
export const MARK: Record<MarkKind, { icon: IconName; color: string }> = { bike: { icon: 'bike', color: '#007dba' }, shuttle: { icon: 'transport', color: '#00482b' }, frisbee: { icon: 'frisbee', color: '#007dba' }, art: { icon: 'art', color: '#535486' } };
interface Label { text: string; x: number; y: number; font: string; color: string; w: number; h: number; dx: number; align: CanvasTextAlign }
const FONT = '"Open Sans", "PingFang SC", "Microsoft YaHei UI", "Microsoft YaHei", "Noto Sans SC", "Noto Sans CJK SC", sans-serif';

/** The big map: pan, zoom, pick, route, names that give way to each other. Paints only when something changes. */
export class MapView {
  readonly el: HTMLElement; view: View = { x: 40, y: 60, scale: 1.1 }; season: Season = 'summer'; filter: ((p: Place) => boolean) | null = null; /** Places the visitor has been to: a small tick. */ been: ReadonlySet<string> = new Set(); marks: Mark[] = []; /** Ways without steps, and the steps, when they are asked for. */ network: { free: Path2D; steps: Path2D } | null = null;
  route: Float32Array | null = null; stops: { x: number; y: number; n: number }[] = []; player: { x: number; y: number; heading: number } | null = null; selected: Hit = { place: null, building: null }; hover: Hit = { place: null, building: null }; reduced = false;
  private base = h('canvas', { class: 'map-base' }); private top = h('canvas', { class: 'map-top' }); private store: HTMLCanvasElement | null = null; private stored: { v: View; season: Season; w: number; h: number } | null = null;
  private w = 1; private hgt = 1; /** Height of the source line at the lower edge. */ private foot = 34; /** Where the buttons end: lower edge, and how far they stand in from the right. */ private tools = { low: 0, wide: 0 }; private dpr = 1; /** Size of the lettering: 1 when a rem is 16 pixels. */ private u = 1; private raf = 0; private settle = 0; private fly: { from: View; to: View; t: number; d: number } | null = null; private vel = { x: 0, y: 0 }; private pins: { p?: Place; k?: Mark; x: number; y: number; r: number; /** Its name beside it. */ text?: readonly [number, number, number, number] }[] = []; private ro: ResizeObserver; private icons = new Map<string, Path2D>();

  constructor(private atlas: Atlas, private carto: Cartographer, label: string, private on: { /** Somebody has pointed at this spot; campus metres. */ pick(hit: Hit, x: number, y: number): void; /** The map has been painted anew: what lies on it has to follow. */ move?(): void }) {
    this.el = h('div', { class: 'map-view', tabindex: '0', role: 'application', 'aria-label': label }, this.base, this.top); this.input();
    this.ro = new ResizeObserver(() => this.resize()); this.ro.observe(this.el);
  }
  dispose(): void { this.ro.disconnect(); cancelAnimationFrame(this.raf); clearTimeout(this.settle); for (const c of [this.base, this.top, this.store]) if (c) c.width = c.height = 0; this.store = null; this.w = 0; } // the memory comes back now, not some time
  /** Hands over what is painted, for the way down to a place (dive.ts). The map is empty afterwards and has to go. */
  lift(): Lifted | null {
    const { store: ground, stored: st, top: signs, view } = this; if (!ground || !st || this.w < 2) return null; const { left, top, width, height } = this.el.getBoundingClientRect(); cancelAnimationFrame(this.raf); this.ro.disconnect(); this.store = this.stored = null; this.top = h('canvas'); this.raf = -1;
    return { ground, view: st.v, w: st.w, h: st.h, signs, box: { left, top, width, height }, seen: { ...view } };
  }
  /** Pixels at the right edge that an open page covers: what is shown keeps to the rest. */
  private cover = 0; private again: (() => void) | null = null;
  setCover(px: number, keep: { x: number; y: number } | null = null): void { px = px > this.w * 0.8 ? 0 : px; if (px === this.cover) return; this.cover = px; if (this.again) this.again(); else if (keep) this.flyTo(keep.x, keep.y, this.view.scale); else this.redraw(); }
  resize(): void { const w = this.el.clientWidth, hh = this.el.clientHeight; if (w < 2 || hh < 2) return; const stage = this.el.parentElement, r = rem(); if (stage) for (const v of [81, 48, 45, 40]) stage.classList.toggle(`s${v}`, w <= v * r); const src = stage?.querySelector<HTMLElement>('.map-data'); this.foot = src ? hh - src.offsetTop : 34; const tools = stage?.querySelector<HTMLElement>('.map-tools'); this.tools = tools ? { low: tools.offsetTop + tools.offsetHeight, wide: w - this.cover - tools.offsetLeft } : { low: 0, wide: 0 }; const d = Math.min(2, devicePixelRatio || 1), u = clamp(r / 16, 0.94, 2.2); if (w === this.w && hh === this.hgt && d === this.dpr && u === this.u && this.base.width === Math.round(w * d)) { this.redraw(); return; } /* whoever watches its size is told once more at the start, and to paint the same ground twice would hold a telephone up */ this.w = w; this.hgt = hh; this.dpr = d; this.u = u; for (const c of [this.base, this.top]) { c.width = Math.round(w * this.dpr); c.height = Math.round(hh * this.dpr); } this.stored = null; this.redraw(); }
  redraw(): void { if (!this.raf) this.raf = requestAnimationFrame((t) => this.frame(t)); }
  refresh(): void { this.stored = null; this.redraw(); }

  private minScale(): number { return Math.max(0.24, Math.min(this.w / 1700, this.hgt / 1560)); }
  /** Not farther out than the whole campus, not farther off than its edge. */
  private limit(v: View): View {
    v.scale = clamp(v.scale, this.minScale(), 7); const hw = this.w / 2 / v.scale, hh = this.hgt / 2 / v.scale, m = 60, keep = (c: number, a: number, b: number, half: number) => (b - a + 2 * m <= 2 * half ? (a + b) / 2 : clamp(c, a - m + half, b + m - half));
    v.x = keep(v.x, EXTENT.x0, EXTENT.x1 + this.cover / v.scale, hw); v.y = keep(v.y, EXTENT.y0, EXTENT.y1, hh); return v;
  }
  /** Bring a spot to the middle of what can be seen. */
  flyTo(x: number, y: number, scale = Math.max(this.view.scale, 1.5), ms = 620): void { this.again = () => this.go(x + this.cover / 2 / scale, y, scale, ms); this.again(); }
  private go(x: number, y: number, scale: number, ms: number): void {
    if (this.w < 2) { this.resize(); ms = 0; } const to = this.limit({ x, y, scale }); if (this.reduced || ms <= 0) { this.view = to; this.fly = null; this.stored = null; this.redraw(); return; } this.fly = { from: { ...this.view }, to, t: performance.now(), d: ms }; this.redraw();
  }
  /** Show everything in the list, with room around it. */
  fit(pts: ArrayLike<number>, pad = 70): void {
    if (this.w < 2) this.resize(); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (let i = 0; i + 1 < pts.length; i += 2) { x0 = Math.min(x0, pts[i]); x1 = Math.max(x1, pts[i]); y0 = Math.min(y0, pts[i + 1]); y1 = Math.max(y1, pts[i + 1]); }
    this.again = () => { const w = this.w - this.cover, p = Math.min(pad, w * 0.17), k = Math.min(2.6, (w - 2 * p) / Math.max(40, x1 - x0), (this.hgt - 2 * pad) / Math.max(40, y1 - y0)); this.go((x0 + x1) / 2 + this.cover / 2 / k, (y0 + y1) / 2, k, 620); }; this.again();
  }
  zoom(f: number): void { const k = this.view.scale, to = clamp(k * f, this.minScale(), 7), o = this.cover / 2; this.go(this.view.x - o / k + o / to, this.view.y, to, 220); }
  get still(): boolean { return !this.fly; }
  /** Moves what is shown so many pixels down. */
  shift(y: number): void { const v = this.view; this.go(v.x, v.y + y / v.scale, v.scale, 260); }
  /** Where a spot is on the map now, pixels from its upper left corner. */
  spot(x: number, y: number): [number, number] { return [this.sx(x), this.sy(y)]; }
  /** What can be seen of the map: its width without what lies on it, and its height. */
  get room(): [number, number] { return [this.w - this.cover, this.hgt]; }
  /** Moved by keys or a controller there is no pointer: then a small cross in the middle points. */
  private cross = false; private touched = -1e9; private middle(): void { const [w, hh] = this.room; this.on.pick(this.pickAt(w / 2, hh / 2), ...this.toMap(w / 2, hh / 2)); }
  private toMap(px: number, py: number): [number, number] { return [this.view.x + (px - this.w / 2) / this.view.scale, this.view.y - (py - this.hgt / 2) / this.view.scale]; }
  private sx(x: number): number { return this.w / 2 + (x - this.view.x) * this.view.scale; } private sy(y: number): number { return this.hgt / 2 - (y - this.view.y) * this.view.scale; }

  private input(): void {
    const el = this.el, pts = new Map<number, { x: number; y: number }>(); let moved = 0, last = 0, pinch = 0; keep(el);
    const at = (e: MouseEvent) => { const r = el.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
    el.addEventListener('pointerdown', (e) => { if (e.button) return; if (e.pointerType !== 'mouse' && document.activeElement instanceof HTMLInputElement) document.activeElement.blur(); /* the keyboard of the phone goes */ this.cross = false; el.setPointerCapture(e.pointerId); pts.set(e.pointerId, at(e)); moved = 0; this.fly = this.again = null; this.vel.x = this.vel.y = 0; pinch = 0; last = performance.now(); });
    el.addEventListener('pointermove', (e) => {
      const q = at(e), p = pts.get(e.pointerId); if (!p) { const k = this.pickAt(q.x, q.y); if (k.place !== this.hover.place || k.building !== this.hover.building || k.mark !== this.hover.mark) { this.hover = k; el.style.cursor = k.place || k.mark || k.building?.name ? 'pointer' : k.building ? 'not-allowed' : ''; this.redraw(); } return; }
      if (pts.size === 2) { const o = [...pts.entries()].find(([id]) => id !== e.pointerId)![1], d = Math.hypot(q.x - o.x, q.y - o.y), mx = (q.x + o.x) / 2, my = (q.y + o.y) / 2; if (pinch) this.zoomAt(mx, my, d / pinch); pinch = d; moved = 99; }
      else { const dx = q.x - p.x, dy = q.y - p.y, now = performance.now(), dt = Math.max(1, now - last); last = now; moved += Math.abs(dx) + Math.abs(dy); this.view.x -= dx / this.view.scale; this.view.y += dy / this.view.scale; this.vel.x = lerp(this.vel.x, dx / dt, 0.4); this.vel.y = lerp(this.vel.y, dy / dt, 0.4); this.limit(this.view); if (moved > 4) el.classList.add('drag'); }
      pts.set(e.pointerId, q); this.redraw();
    });
    const up = (e: PointerEvent) => { this.touched = performance.now(); if (!pts.delete(e.pointerId)) return; el.classList.remove('drag'); pinch = 0; if (e.type === 'pointerup' && moved < 5) { const q = at(e); this.vel.x = this.vel.y = 0; this.on.pick(this.pickAt(q.x, q.y), ...this.toMap(q.x, q.y)); } else if (performance.now() - last > 60 || this.reduced) this.vel.x = this.vel.y = 0; this.redraw(); };
    el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up); el.addEventListener('pointerleave', () => { if (this.hover.place || this.hover.building || this.hover.mark) { this.hover = { place: null, building: null }; this.redraw(); } });
    el.addEventListener('wheel', (e) => { e.preventDefault(); const q = at(e); this.fly = this.again = null; this.zoomAt(q.x, q.y, Math.exp(-clamp(e.deltaY * (e.deltaMode ? 18 : 1), -240, 240) * 0.0016)); this.redraw(); }, { passive: false });
    el.addEventListener('dblclick', (e) => { const q = at(e), [x, y] = this.toMap(q.x, q.y); this.flyTo(x, y, this.view.scale * 1.9, 260); }); // of a mouse: a finger has asked with its first tap whether to go there
    el.addEventListener('keydown', (e) => this.key(e)); el.addEventListener('em:pan', (e) => { const d = (e as CustomEvent<{ x: number; y: number }>).detail; if (document.activeElement !== el) el.focus({ preventScroll: true }); this.cross = true; this.fly = this.again = null; this.view.x += d.x / this.view.scale; this.view.y -= d.y / this.view.scale; this.limit(this.view); this.redraw(); }); // the right stick of a gamepad
    el.addEventListener('click', (e) => { if (!e.detail && performance.now() - this.touched > 800) this.middle(); }); // a controller, or somebody who has the page read to him
  }
  /** Arrow keys and + − move the map, Enter points at its middle: as soon as the page is open, without a way through all the places first. */
  key(e: KeyboardEvent): void {
    if (e.key === 'Enter' && (document.activeElement === this.el || this.cross)) { e.preventDefault(); this.cross = true; this.middle(); return; }
    const st = 90 / this.view.scale, m: Record<string, () => void> = { ArrowLeft: () => this.go(this.view.x - st, this.view.y, this.view.scale, 160), ArrowRight: () => this.go(this.view.x + st, this.view.y, this.view.scale, 160), ArrowUp: () => this.go(this.view.x, this.view.y + st, this.view.scale, 160), ArrowDown: () => this.go(this.view.x, this.view.y - st, this.view.scale, 160), '+': () => this.zoom(1.5), '=': () => this.zoom(1.5), '-': () => this.zoom(1 / 1.5) }; if (m[e.key]) { e.preventDefault(); this.cross = true; m[e.key](); }
  }
  private zoomAt(px: number, py: number, f: number): void { const [x, y] = this.toMap(px, py), v = this.view; v.scale = clamp(v.scale * f, this.minScale(), 7); v.x = x - (px - this.w / 2) / v.scale; v.y = y + (py - this.hgt / 2) / v.scale; this.limit(v); }
  private pickAt(px: number, py: number): Hit {
    let best: (typeof this.pins)[number] | null = null, bd = 15; for (const q of this.pins) { const d = Math.hypot(q.x - px, q.y - py) - q.r + 8; if (d < bd) { bd = d; best = q; } } best ??= this.pins.find(({ text: b }) => b && px > b[0] && px < b[2] && py > b[1] && py < b[3]) ?? null; if (best?.k) return { place: null, building: null, mark: best.k, sign: true }; if (best?.p) return { place: best.p, building: this.atlas.outline.get(best.p.id) ?? null, sign: true };
    const [x, y] = this.toMap(px, py); for (const b of this.atlas.buildings) if (x >= b.box[0] && x <= b.box[2] && y >= b.box[1] && y <= b.box[3] && inside(b.ring, x, y)) return { place: b.place, building: b }; return { place: null, building: null };
  }

  private frame(now: number): void {
    this.raf = 0; if (this.w < 2) return; let again = false;
    if (this.fly) { const k = clamp((performance.now() - this.fly.t) / this.fly.d, 0, 1), e = 1 - (1 - k) ** 3, { from: a, to: b } = this.fly; this.view = { x: lerp(a.x, b.x, e), y: lerp(a.y, b.y, e), scale: Math.exp(lerp(Math.log(a.scale), Math.log(b.scale), e)) }; if (k >= 1) this.fly = null; again = true; }
    else if (Math.hypot(this.vel.x, this.vel.y) > 0.02 && !this.el.classList.contains('drag')) { this.view.x -= (this.vel.x * 16) / this.view.scale; this.view.y += (this.vel.y * 16) / this.view.scale; this.vel.x *= 0.93; this.vel.y *= 0.93; this.limit(this.view); again = true; }
    this.paintBase(); this.paintTop(); this.on.move?.(); if (again) this.redraw(); void now;
  }
  /** The ground is painted into a larger store and shifted while moving; it is redrawn sharp when the hand rests. */
  private paintBase(): void {
    const M = 1.45, v = this.view, W = Math.ceil(this.w * M), H = Math.ceil(this.hgt * M); let st = this.stored; const c = this.base.getContext('2d', { alpha: false })!;
    const covers = st && Math.abs(v.x - st.v.x) * v.scale + this.w / 2 <= ((st.w / 2) * v.scale) / st.v.scale + 1 && Math.abs(v.y - st.v.y) * v.scale + this.hgt / 2 <= ((st.h / 2) * v.scale) / st.v.scale + 1; const ratio = st ? v.scale / st.v.scale : 0;
    if (!st || st.season !== this.season || !covers || ratio > 2.2 || ratio < 0.45) { this.render(W, H); st = this.stored!; } else if (Math.abs(ratio - 1) > 1e-3) { clearTimeout(this.settle); this.settle = window.setTimeout(() => { if (!this.fly) { this.stored = null; this.redraw(); } }, 110); }
    const k = v.scale / st.v.scale, d = this.dpr; c.setTransform(1, 0, 0, 1, 0, 0); c.imageSmoothingQuality = 'medium'; const x = (this.w / 2 + (st.v.x - v.x) * v.scale - (st.w / 2) * k) * d, y = (this.hgt / 2 - (st.v.y - v.y) * v.scale - (st.h / 2) * k) * d; c.drawImage(this.store!, k === 1 ? Math.round(x) : x, k === 1 ? Math.round(y) : y, st.w * k * d, st.h * k * d);
  }
  private render(W: number, H: number): void {
    const d = this.dpr; if (!this.store) this.store = document.createElement('canvas'); if (this.store.width !== Math.round(W * d) || this.store.height !== Math.round(H * d)) { this.store.width = Math.round(W * d); this.store.height = Math.round(H * d); }
    const g = this.store.getContext('2d', { alpha: false })!; this.carto.draw(g, W, H, this.view, this.season, d); if (this.network) { const { x, y, scale: k } = this.view; g.setTransform(d * k, 0, 0, d * k, d * (W / 2 - x * k), d * (H / 2 + y * k)); g.lineCap = g.lineJoin = 'round'; const px = 1 / k; g.strokeStyle = '#fff'; g.lineWidth = 5 * px; g.stroke(this.network.free); g.strokeStyle = '#1f7a45'; g.lineWidth = 2.8 * px; g.stroke(this.network.free); g.lineCap = 'butt'; g.strokeStyle = '#fff'; g.lineWidth = 8 * px; g.stroke(this.network.steps); g.strokeStyle = '#d14124'; g.lineWidth = 6 * px; g.setLineDash([1.6 * px, 1.8 * px]); g.stroke(this.network.steps); g.setLineDash([]); g.setTransform(d, 0, 0, d, 0, 0); } this.stored = { v: { ...this.view }, season: this.season, w: W, h: H };
  }

  private paintTop(): void {
    const c = this.top.getContext('2d')!, d = this.dpr, v = this.view, s = v.scale, u = this.u; c.setTransform(d, 0, 0, d, 0, 0); c.clearRect(0, 0, this.w, this.hgt); c.lineJoin = c.lineCap = 'round';
    const outline = (b: Building | null, fill: string, stroke: string, lw: number) => { if (!b) return; c.beginPath(); for (const r of [b.ring, ...b.holes]) { r.forEach(([x, y], i) => (i ? c.lineTo(this.sx(x), this.sy(y)) : c.moveTo(this.sx(x), this.sy(y)))); c.closePath(); } if (fill) { c.fillStyle = fill; c.fill('evenodd'); } c.strokeStyle = stroke; c.lineWidth = lw; c.stroke(); };
    if (this.hover.building !== this.selected.building) outline(this.hover.building, 'rgba(0,51,160,.16)', LINK, 1.6); outline(this.selected.building, 'rgba(242,169,0,.5)', BLUE, 2.6);
    if (this.route && this.route.length >= 4) {
      const r = this.route; strokeRoute(c, r, (x) => this.sx(x), (z) => this.sy(-z), 5 * u); const ex = this.sx(r[r.length - 2]), ey = this.sy(-r[r.length - 1]); if (!this.stops.length) { c.beginPath(); c.arc(ex, ey, 7.5 * u, 0, 7); c.fillStyle = YELLOW; c.fill(); c.strokeStyle = BLUE; c.lineWidth = 2.6 * u; c.stroke(); }
    }
    this.labels(c, s);
    this.stops.forEach((q) => { const x = this.sx(q.x), y = this.sy(q.y); c.beginPath(); c.arc(x, y, 12 * u, 0, 7); c.fillStyle = BLUE; c.fill(); c.strokeStyle = WHITE; c.lineWidth = 2 * u; c.stroke(); c.fillStyle = WHITE; c.font = `700 ${12 * u}px ${FONT}`; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(String(q.n), x, y + 0.5); });
    if (this.player) { const x = this.sx(this.player.x), y = this.sy(this.player.y); const m = this.arrow(), r = m.width / 2 / d; c.save(); c.translate(x, y); c.rotate((this.player.heading * Math.PI) / 180); c.drawImage(m, -r, -r, 2 * r, 2 * r); c.restore(); }
    if (this.cross) { const [w, hh] = this.room, x = Math.round(w / 2), y = Math.round(hh / 2), a = 4 * u, b = 13 * u; for (const [col, lw] of [[WHITE, 5], [BLUE, 2]] as const) { c.beginPath(); for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { c.moveTo(x + i * a, y + j * a); c.lineTo(x + i * b, y + j * b); } c.strokeStyle = col; c.lineWidth = lw * u; c.stroke(); } }
    // North and scale, drawn on the map like on paper.
    const nice = [10, 20, 50, 100, 200, 500], ft = dist(300).includes('f') || dist(300).includes('英尺'); const opts = ft ? [50, 100, 200, 500, 1000, 2000].map((f) => f / 3.28084) : nice; const L = opts.filter((m) => m * s < 150 * u).pop() ?? opts[0], len = L * s, at = this.corner(), bx = at.x - len, by = at.y;
    c.strokeStyle = WHITE; c.lineWidth = 5; c.beginPath(); c.moveTo(bx, by - 5); c.lineTo(bx, by); c.lineTo(bx + len, by); c.lineTo(bx + len, by - 5); c.stroke(); c.strokeStyle = DEEP; c.lineWidth = 1.5; c.stroke(); this.halo(c, ft ? `${Math.round(L * 3.28084)} ${getLang() === 'zh' ? '英尺' : 'ft'}` : `${L} ${getLang() === 'zh' ? '米' : 'm'}`, bx + len / 2, by - 11 * u, `600 ${12 * u}px ${FONT}`, DEEP, 'center');
  }
  /** The visitor with his shadow, painted once for this size. */
  private me: HTMLCanvasElement | null = null; private meAt = 0;
  private arrow(): HTMLCanvasElement { const d = this.dpr, k = this.u * d; if (this.me && this.meAt === k) return this.me; const n = 2 * Math.ceil(24 * k), [e, g] = brush(n); this.meAt = k; g.setTransform(d, 0, 0, d, n / 2, n / 2); g.shadowColor = 'rgba(12,35,64,.5)'; g.shadowBlur = 8; arrow(g, 14 * this.u); return (this.me = e); }
  /** The right end of the scale: above the source line where both have no room beside each other, and left of the buttons where these reach down to it. */
  private corner(): { x: number; y: number } { const u = this.u, W = this.w - this.cover, y = this.hgt - (W < 620 * u ? this.foot + 12 * u : 24 * u); return { x: W - (y - 22 * u < this.tools.low ? this.tools.wide + 14 * u : 28 * u), y }; }
  private halo(c: CanvasRenderingContext2D, text: string, x: number, y: number, font: string, color: string, align: CanvasTextAlign = 'left'): void { c.font = font; c.textAlign = align; c.textBaseline = 'middle'; c.strokeStyle = 'rgba(255,255,255,.95)'; c.lineWidth = 3.8 * this.u; c.strokeText(text, x, y); c.fillStyle = color; c.fillText(text, x, y); }
  private glyph(n: string): Path2D { let p = this.icons.get(n); if (!p) this.icons.set(n, (p = new Path2D(ICON[(n in ICON ? n : 'other') as IconName]))); return p; }

  private labels(c: CanvasRenderingContext2D, s: number): void {
    const boxes: [number, number, number, number][] = [], free = (x0: number, y0: number, x1: number, y1: number, among = boxes) => { for (const b of among) if (x0 < b[2] && x1 > b[0] && y0 < b[3] && y1 > b[1]) return false; return true; }; const take = (x0: number, y0: number, x1: number, y1: number) => { boxes.push([x0, y0, x1, y1]); };
    const u = this.u, rem = 16 * u; const W = this.w - this.cover, end = this.corner(); take(end.x - 10.2 * rem, end.y - 1.5 * rem, W, this.hgt); if (this.cover) take(W, 0, this.w, this.hgt); for (const e of (this.el.parentElement?.children ?? []) as Iterable<HTMLElement>) if (e !== this.el && e.offsetWidth) take(e.offsetLeft - 3, e.offsetTop - 3, e.offsetLeft + e.offsetWidth + 3, e.offsetTop + e.offsetHeight + 3); const fixed = [...boxes]; // the scale, and what lies on the map: tools, layers, source line
    this.pins = []; for (const q of this.stops) { const x = this.sx(q.x), y = this.sy(q.y); take(x - 14 * u, y - 14 * u, x + 14 * u, y + 14 * u); } if (this.player) { const x = this.sx(this.player.x), y = this.sy(this.player.y); take(x - 12, y - 12, x + 12, y + 12); }
    const sel = this.selected.place, hov = this.hover.place, list = this.atlas.placesByRank().filter((p) => p === sel || !this.filter || this.filter(p)); if (sel) { list.splice(list.indexOf(sel), 1); list.unshift(sel); }
    const later: Label[] = [];
    // Bicycles, stops and sculptures, when they are switched on: small coloured squares.
    for (const k of this.marks) { const x = this.sx(k.x), y = this.sy(k.y); if (x < -20 || y < -20 || x > this.w + 20 || y > this.hgt + 20) continue; const hot = k.id === this.hover.mark?.id || k.id === this.selected.mark?.id, r = (hot ? 12 : s > 0.8 ? 9.5 : 7.5) * u; if (!hot && !free(x - r * 0.6, y - r * 0.6, x + r * 0.6, y + r * 0.6)) continue; take(x - r, y - r, x + r, y + r); this.pins.push({ k, x, y, r }); c.fillStyle = MARK[k.kind].color; c.strokeStyle = hot ? YELLOW : WHITE; c.lineWidth = hot ? 3 : 1.6; c.beginPath(); c.rect(x - r, y - r, 2 * r, 2 * r); c.stroke(); c.fill(); c.save(); const g = (r * 1.6) / 24; c.translate(x - 12 * g, y - 12 * g); c.scale(g, g); c.strokeStyle = WHITE; c.lineWidth = 2; c.stroke(this.glyph(MARK[k.kind].icon)); c.restore(); if (hot) { const font = `700 ${13.5 * u}px ${FONT}`; c.font = font; const w = c.measureText(k.name).width, left = x + r + w + 12 > W; later.push({ text: k.name, x: left ? x - r - 6 : x + r + 6, y, font, color: DEEP, w, h: 9 * u, dx: 0, align: left ? 'right' : 'left' }); take(left ? x - r - w - 8 : x, y - 9 * u, left ? x : x + r + w + 8, y + 9 * u); } }
    for (const p of list) {
      const b = this.atlas.outline.get(p.id), x = this.sx(b ? b.cx : p.x), y = this.sy(b ? b.cy : p.y); if (x < -60 || y < -30 || x > this.w + 60 || y > this.hgt + 30) continue; const strong = p === sel || p === hov, r = (strong ? 14 : s > 0.9 ? 11.5 : 9.5) * u;
      const on = strong || free(x - r, y - r, x + r, y + r); if (!on) { if (s > 0.7 && free(x - 4, y - 4, x + 4, y + 4)) { c.beginPath(); c.arc(x, y, 3.8 * u, 0, 7); c.fillStyle = BLUE; c.fill(); c.strokeStyle = WHITE; c.lineWidth = 1.6; c.stroke(); this.pins.push({ p, x, y, r: 5 }); take(x - 4, y - 4, x + 4, y + 4); } continue; }
      take(x - r - 1, y - r - 1, x + r + 1, y + r + 1); this.pins.push({ p, x, y, r }); c.beginPath(); c.arc(x, y, r, 0, 7); const full = strong || p.weight > 2; c.fillStyle = full ? BLUE : WHITE; c.fill(); c.strokeStyle = strong ? YELLOW : full ? WHITE : BLUE; c.lineWidth = strong ? 3 : full ? 1.8 : 1.35; c.stroke();
      c.save(); const k = (r * 1.24) / 24; c.translate(x - 12 * k, y - 12 * k); c.scale(k, k); c.strokeStyle = full ? WHITE : BLUE; c.lineWidth = strong ? 1.9 : 1.8; c.stroke(this.glyph(group(p.category))); c.restore(); if (this.been.has(p.id)) { const bx = x + r * 0.8, by = y + r * 0.72, q = 5 * u; c.beginPath(); c.arc(bx, by, q, 0, 7); c.fillStyle = YELLOW; c.fill(); c.beginPath(); c.moveTo(bx - q * 0.45, by + q * 0.02); c.lineTo(bx - q * 0.1, by + q * 0.4); c.lineTo(bx + q * 0.5, by - q * 0.36); c.strokeStyle = DEEP; c.lineWidth = 1.5 * u; c.stroke(); }
      const font = `${strong ? 700 : 600} ${(strong ? 14 : 12.5) * u}px ${FONT}`; c.font = font; let text = pick(p.name), w = c.measureText(text).width; if (w > 0.7 * W) w = c.measureText((text = pick(short(p)))).width; const hh = 9 * u, mid = clamp(x - w / 2, 6, Math.max(6, W - w - 6)), over = r + hh + 3; // beside its sign, the chosen one also above or below
      const spots: [number, number][] = [[x + r + 5, y], [x - r - 5 - w, y], [mid, y - over], [mid, y + over]], inside = ([a, b]: [number, number]) => a > 3 && a + w < W - 3 && b - hh > 2 && b + hh < this.hgt - 2, put = spots.slice(0, strong ? 4 : 2).find((q) => inside(q) && free(q[0] - 2, q[1] - hh, q[0] + w + 2, q[1] + hh)) ?? (strong ? spots.find((q) => inside(q) && free(q[0] - 2, q[1] - hh, q[0] + w + 2, q[1] + hh, fixed)) ?? spots.find(inside) ?? spots[2] : null);
      if (put) { take(put[0] - 2, put[1] - hh, put[0] + w + 2, put[1] + hh); this.pins[this.pins.length - 1].text = [put[0] - 2, put[1] - hh, put[0] + w + 2, put[1] + hh]; later.push({ text, x: put[0], y: put[1] + 0.5, font, color: DEEP, w, h: hh, dx: 0, align: 'left' }); }
    }
    // Other named buildings once there is room for them, then the streets.
    if (s > 0.95) for (const b of this.atlas.named) { if (b.place || b === this.hover.building) continue; const x = this.sx(b.cx), y = this.sy(b.cy); if (x < 0 || y < 0 || x > this.w || y > this.hgt) continue; const font = `500 ${11.5 * u}px ${FONT}`; c.font = font; for (const [i, line] of [wrap(pick(called(b.name)), 22)].entries()) { const w = Math.max(...line.map((q) => c.measureText(q).width)), hh = 7 * u * line.length; void i; if (x - w / 2 < 4 || x + w / 2 > W - 4 || w > Math.max(90, (b.box[2] - b.box[0]) * s * 1.7) || !free(x - w / 2 - 3, y - hh, x + w / 2 + 3, y + hh)) continue; take(x - w / 2 - 3, y - hh, x + w / 2 + 3, y + hh); line.forEach((q, j) => later.push({ text: q, x, y: y + (j - (line.length - 1) / 2) * 13.5 * u, font, color: '#48566b', w, h: 8, dx: 0, align: 'center' })); } }
    if (s > 0.62) for (const r of this.atlas.streets) {
      const n = r.anchors.length, i0 = Math.floor(n / 2); for (let j = 0, shown = 0; j < n && shown < (s > 2 ? 3 : 1); j++) { const a = r.anchors[(i0 + (j % 2 ? -(j + 1) / 2 : j / 2) + n * 4) % n], x = this.sx(a.x), y = this.sy(a.y); if (x < 30 || y < 20 || x > this.w - 30 || y > this.hgt - 20) continue; c.font = `500 ${11 * u}px ${FONT}`; const w = c.measureText(r.name).width; if (a.len * s < w * 0.8) continue; const cs = Math.abs(Math.cos(a.ang)), sn = Math.abs(Math.sin(a.ang)), hw = (w * cs) / 2 + 6, hv = (w * sn) / 2 + 6; if (!free(x - hw, y - hv, x + hw, y + hv)) continue; take(x - hw, y - hv, x + hw, y + hv); c.save(); c.translate(x, y); c.rotate(a.ang); this.halo(c, r.name, 0, 0, `500 ${11 * u}px ${FONT}`, '#5f6c80', 'center'); c.restore(); shown++; }
    }
    if (s > 0.55) for (const g of this.atlas.greens) { const x = this.sx(g.cx), y = this.sy(g.cy); if (x < 30 || y < 20 || x > this.w - 30 || y > this.hgt - 20) continue; const font = `400 ${16 * u}px "Crimson Pro", "Campus Song", Georgia, serif`, name = pick(areaName(g.name)); c.font = font; const w = c.measureText(name).width; if (g.width * s < w * 0.7 || !free(x - w / 2, y - 8, x + w / 2, y + 8)) continue; take(x - w / 2, y - 8, x + w / 2, y + 8); this.halo(c, name, x, y, font, g.water ? '#00608f' : '#00482b', 'center'); }
    for (const l of later) this.halo(c, l.text, l.x, l.y, l.font, l.color, l.align);
    if (this.hover.building && !this.hover.place && this.hover.building.name) { const b = this.hover.building; this.halo(c, pick(called(b.name)), this.sx(b.cx), this.sy(b.cy), `600 ${13 * u}px ${FONT}`, DEEP, 'center'); }
  }
}
function wrap(t: string, n: number): string[] { if (t.length <= n) return [t]; const w = t.split(' '), out = ['']; for (const x of w) { const l = out.length - 1; if ((out[l] + ' ' + x).trim().length > n && out[l]) out.push(x); else out[l] = (out[l] + ' ' + x).trim(); } return out; }
/** The visitor's mark: a blue arrow head with a white edge, pointing up. */
export function arrow(c: CanvasRenderingContext2D, r: number): void { c.beginPath(); c.moveTo(0, -r); c.lineTo(r * 0.76, r * 0.8); c.lineTo(0, r * 0.42); c.lineTo(-r * 0.76, r * 0.8); c.closePath(); c.fillStyle = LINK; c.strokeStyle = WHITE; c.lineWidth = r * 0.4; c.lineJoin = 'round'; c.stroke(); c.shadowBlur = 0; c.fill(); }
/** A route on either map, yellow with a blue edge; `p` holds x, z pairs. */
export function strokeRoute(c: CanvasRenderingContext2D, p: Float32Array, X: (x: number) => number, Y: (z: number) => number, w: number): void { c.lineJoin = c.lineCap = 'round'; c.beginPath(); for (let i = 0; i < p.length; i += 2) if (i) c.lineTo(X(p[i]), Y(p[i + 1])); else c.moveTo(X(p[i]), Y(p[i + 1])); c.strokeStyle = BLUE; c.lineWidth = w * 1.75; c.stroke(); c.strokeStyle = YELLOW; c.lineWidth = w; c.stroke(); }
