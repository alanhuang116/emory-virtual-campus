import type { Season } from '../core/types.ts';
import type { MarkerKind, Play } from '../play/contracts.ts';
import type { Cartographer } from './cartography.ts';
import { group, type Place } from './content.ts';
import { brush, Flag, h } from './dom.ts';
import type { Atlas } from './geo.ts';
import type { Guide } from './guide.ts';
import { clock, dist, getLang, t } from './i18n.ts';
import { ICON, icon, setIcon, type IconName } from './icons.ts';
import { arrow, BLUE, DEEP, MARK, strokeRoute, WHITE, YELLOW } from './mapview.ts';
import { rem } from './sizes.ts';

/** Metres from the middle to the rim; key Z goes round. */
export const RANGES = [90, 180, 360] as const;
/** Signs on the round map: what they look like, and how far away they may be. */
export const SIGN: Record<MarkerKind, { icon: IconName; mapped: number }> = { goal: { icon: 'flag', mapped: 1e9 }, bike: { icon: 'bike', mapped: 160 }, shuttle: { icon: 'transport', mapped: 260 }, frisbee: { icon: 'frisbee', mapped: 200 }, art: { icon: 'art', mapped: 120 } };
const POOL = 16, ROOM = 34;
interface Dot { icon: IconName; look: 'place' | 'first' | MarkerKind; x: number; y: number }
export const sign = (p: Place): IconName => { const g = group(p.category); return (g === 'other' ? 'pin' : g) as IconName; };

/**
 * The round map. A north-up piece of the campus is painted into a store out of sight once every few dozen metres of walking; the one canvas on the page shows it turned, with the upright signs on it.
 * Everything that moves is drawn, nothing is styled: on a phone one style written in a frame, however small, costs the browser 2 ms, this whole drawing 0.3 ms.
 */
export class MiniMap {
  readonly el: HTMLElement; season: Season = 'summer'; range: number = RANGES[0]; onZoom: ((label: string) => void) | null = null; /** Seconds from one drawing to the next; 0: every frame. */ pace = 0;
  private face = h('canvas', { class: 'mini-face' }); private c = this.face.getContext('2d')!; private store = document.createElement('canvas'); private stamps = new Map<string, HTMLCanvasElement>(); private rem = 16; private pad = 18; private d = 1; private last = { t: 0, cam: NaN, body: 0, dx: 0, dy: 0, k: 0, gx: 0, gy: 0 }; private dirty = true; private sharp = false;
  private round: HTMLElement; private where = h('span', { class: 'mini-where' }); private when = h('span', { class: 'mini-when' }); private sky = icon('clear'); private hour = h('span'); private far = h('b', { class: 'mini-range' }); private said = { where: '', hour: '' };
  private size = 200; private px = 1; private span = 0; private at = { x: 1e9, y: 1e9 }; private version = -1; private marks = -1; private drawn: Season | null = null; private due = 0; private dots: Dot[] = []; private zoom = { from: 1, t: 1, to: 0 }; private rangeT = 0; private pend = false; private hush: Flag | null = null;

  constructor(private atlas: Atlas, private carto: Cartographer, private guide: Guide, private play: () => Play | undefined) {
    this.when.append(this.sky, this.hour); this.round = h('div', { class: 'mini-round' }, h('div', { class: 'mini-disc' }), this.face, this.far);
    this.el = h('div', { class: 'mini', 'aria-hidden': 'true' }, this.round, h('p', { class: 'mini-line' }, this.where, this.when));
  }
  /** The key that opens the large map stands on the rim, as the drone's does across from it, and goes out of the way of the north and of the goal. */
  keyed(k: HTMLElement): void { this.round.append(k); this.hush = new Flag(k, 'hush'); }
  resize(): void {
    this.size = this.round.clientWidth || 200; this.rem = Math.min(rem(), this.size / 8); /* on a small map the signs stay small, however large the letters are */ this.d = Math.min(this.size < 160 ? 3 : 2, devicePixelRatio || 1); this.pad = Math.ceil(this.rem * 1.15); const w = this.size + 2 * this.pad, o = this.face; o.width = o.height = Math.round(w * this.d); o.style.width = o.style.height = `${w}px`; o.style.left = o.style.top = `${-this.pad}px`; this.scale(); this.language(); this.repaint();
  }
  /** The signs are drawn again: the letter for north belongs to the language. */
  language(): void { this.stamps.clear(); this.said.hour = ''; this.dirty = true; }
  private scale(): void { this.px = this.size / 2 / this.range; this.span = Math.ceil(this.size + 2 * ROOM); this.store.width = this.store.height = Math.round(this.span * Math.min(2, this.d)); this.dirty = true; }
  /** Next range. Going out the new picture shrinks into place; going in the old one grows first. */
  cycle(instant: boolean): void {
    const old = this.range; this.range = RANGES[(RANGES.indexOf(this.range as 90) + 1) % RANGES.length]; this.rangeT = 1.6; this.far.textContent = dist(this.range); this.far.classList.add('on'); this.onZoom?.(this.far.textContent);
    if (instant) { this.scale(); this.repaint(); } else if (this.range > old) { this.scale(); this.repaint(); this.zoom = { from: this.range / old, to: 1, t: 0 }; } else { this.zoom = { from: 1, to: old / this.range, t: 0 }; this.pend = true; }
  }
  /** The drawing got better (relief or trees arrived): paint again at the next frame. */
  repaint(): void { this.at.x = 1e9; }
  /** The line under the map, about four times a second. */
  /** True when it names another place, and so has another size. */
  line(where: string, hour: number, weather: IconName, degrees = ''): boolean { const s = this.said, other = s.where !== where; if (other) this.where.textContent = s.where = where; const c = degrees ? `${clock(hour)}\u2002${degrees}` : clock(hour); if (s.hour !== c) this.hour.textContent = s.hour = c; setIcon(this.sky, weather); return other; }
  /** x, y in campus metres; `camera` and `body` headings in degrees. */
  update(x: number, y: number, camera: number, body: number, now: number, dt: number): void {
    const play = this.play(), slack = (ROOM / this.px) * 0.88, far = Math.abs(x - this.at.x) > slack || Math.abs(y - this.at.y) > slack, stale = this.version !== this.guide.version || this.drawn !== this.season; if ((far || (stale && !this.pend)) && now - this.due > 0.05) { this.due = now; this.paint(x, y, play); } else if (this.marks !== (play?.version ?? 0)) this.gather(x, y, play);
    if (this.rangeT > 0 && (this.rangeT -= dt) <= 0) this.far.classList.remove('on'); const z = this.zoom; let zoom = 1; if (z.t < 1) { z.t = Math.min(1, z.t + dt / 0.24); const e = 1 - (1 - z.t) ** 3; zoom = z.from * (z.to / z.from) ** e; if (z.t >= 1 && this.pend) { this.pend = false; this.scale(); this.paint(x, y, play); zoom = 1; } else if (z.t >= 1) zoom = this.pend ? z.to : 1; }
    const k = this.px * zoom, g = this.guide.target, dx = (this.at.x - x) * k, dy = (y - this.at.y) * k, gx = g ? (g.x - x) * k : 0, gy = g ? (-g.z - y) * k : 0, l = this.last, moved = this.dirty || !(Math.abs(camera - l.cam) < 0.2) || Math.abs(body - l.body) > 0.8 || Math.abs(dx - l.dx) + Math.abs(dy - l.dy) + Math.abs(gx - l.gx) + Math.abs(gy - l.gy) > 0.2 || k !== l.k;
    if (moved ? !this.dirty && now - l.t < this.pace : this.sharp) return; this.sharp = !moved; this.dirty = false; l.t = now; l.cam = camera; l.body = body; l.dx = dx; l.dy = dy; l.k = k; l.gx = gx; l.gy = gy; this.draw(x, y, camera, body, k, zoom, !!g, gx, gy, !moved);
  }
  /** `snap`: nothing moves any more, so the signs settle on whole pixels and are crisp. */
  private draw(x: number, y: number, camera: number, body: number, k: number, zoom: number, goal: boolean, gx: number, gy: number, snap: boolean): void {
    const { c, d } = this, rim = this.size / 2, mid = (rim + this.pad) * d, r = (camera * Math.PI) / 180, ca = Math.cos(r), sa = Math.sin(r), W = this.face.width, half = (this.span / 2) * zoom, l = this.last, put = (s: HTMLCanvasElement, ex: number, ey: number) => { let u = mid + (ex * ca - ey * sa) * d - s.width / 2, v = mid - (ex * sa + ey * ca) * d - s.height / 2; if (snap) { u = Math.round(u); v = Math.round(v); } c.drawImage(s, u, v); };
    c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, W, W); c.save(); c.beginPath(); c.arc(mid, mid, rim * d, 0, 6.3); c.clip(); c.fillStyle = '#d9dcd3'; c.fillRect(0, 0, W, W); c.translate(mid, mid); c.rotate(-r); c.scale(d, d); c.drawImage(this.store, l.dx - half, l.dy - half, 2 * half, 2 * half); c.restore();
    const cone = this.stamp('cone', 'pin'); c.drawImage(cone, mid - cone.width / 2, mid - cone.height / 2);
    for (const q of this.dots) { const ex = (q.x - x) * k, ey = (q.y - y) * k; if (ex * ex + ey * ey < (rim - 5) * (rim - 5)) put(this.stamp(q.look, q.icon), ex, ey); }
    const me = this.stamp('me', 'pin'); c.translate(mid, mid); c.rotate(((body - camera) * Math.PI) / 180); c.drawImage(me, -me.width / 2, -me.height / 2); c.setTransform(1, 0, 0, 1, 0, 0);
    put(this.stamp('north', 'pin'), 0, rim + 0.03 * this.rem); const own = this.size * 0.37, on = (ex: number, ey: number): boolean => Math.hypot(ex * ca - ey * sa - own, ex * sa + ey * ca + own) < 1.8 * this.rem; let under = on(0, rim);
    if (goal) { const m = Math.hypot(gx, gy) || 1, q = Math.min(1, (rim - 1) / m); put(this.stamp('goal', 'flag'), gx * q, gy * q); under ||= on(gx * q, gy * q); } // outside the map it stays on the rim
    this.hush?.set(under);
  }
  /** A sign, drawn once and then only copied. */
  private stamp(look: Dot['look'] | 'me' | 'north' | 'cone', ic: IconName): HTMLCanvasElement {
    const key = look + ic, old = this.stamps.get(key); if (old) return old; const { rem, d } = this, half = look === 'cone' ? this.size / 2 : look === 'me' ? this.size * 0.075 : look === 'goal' ? rem * 0.85 + 3 : look === 'north' ? rem * 0.75 + 2.5 : rem * 0.62 + 2.5, [el, c] = brush(2 * Math.ceil(half * d)); c.setTransform(d, 0, 0, d, el.width / 2, el.width / 2); this.stamps.set(key, el);
    if (look === 'cone') { const g = c.createRadialGradient(0, 0, 0, 0, 0, half); g.addColorStop(0, 'rgba(0,51,160,.42)'); g.addColorStop(0.45, 'rgba(0,51,160,.2)'); g.addColorStop(0.78, 'rgba(0,51,160,0)'); c.fillStyle = g; c.beginPath(); c.moveTo(0, 0); c.arc(0, 0, half, -Math.PI / 2 - 0.624, -Math.PI / 2 + 0.624); c.fill(); return el; } // what lies in front: the map turns with the visitor, so the cone always opens upwards
    if (look === 'me') { c.shadowColor = 'rgba(12,35,64,.55)'; c.shadowBlur = 4 * d; arrow(c, this.size * 0.051); return el; }
    const plate = (r: number, fill: string, ring: string, w: number, square = false) => { const shape = (e: number) => { c.beginPath(); if (square) c.rect(-r - e, -r - e, 2 * (r + e), 2 * (r + e)); else c.arc(0, 0, r + e, 0, 7); }; shape(w); c.fillStyle = ring; c.fill(); shape(0); c.fillStyle = fill; c.fill(); };
    const glyph = (size: number, color: string, w: number) => { c.save(); c.scale(size / 24, size / 24); c.translate(-12, -12); c.strokeStyle = color; c.lineWidth = w; c.lineCap = c.lineJoin = 'round'; c.stroke(new Path2D(ICON[ic])); c.restore(); };
    if (look === 'north') { plate(rem * 0.75, WHITE, DEEP, 1.5); const zh = getLang() === 'zh'; c.fillStyle = BLUE; c.textAlign = 'center'; c.textBaseline = 'alphabetic'; c.font = zh ? `600 ${rem * 0.82}px "PingFang SC", "Microsoft YaHei", sans-serif` : `700 ${rem * 0.86}px "Open Sans", sans-serif`; c.fillText(t('dir.n'), 0, rem * 0.31); }
    else if (look === 'goal') { plate(rem * 0.85, YELLOW, DEEP, 2); glyph(rem * 1.15, DEEP, 2.1); }
    else if (look === 'place') { plate(rem * 0.62, WHITE, 'rgba(0,47,108,.55)', 1); glyph(rem * 0.9, BLUE, 2); }
    else { plate(rem * 0.62, look === 'first' ? BLUE : MARK[look].color, WHITE, look === 'first' ? 1.5 : 1, look !== 'first'); glyph(rem * 0.9, WHITE, 2); }
    return el;
  }
  private paint(x: number, y: number, play: Play | undefined): void {
    const c = this.store.getContext('2d', { alpha: false })!, d = this.store.width / this.span, s = this.px, half = this.span / 2; this.at.x = x; this.at.y = y; this.version = this.guide.version; this.drawn = this.season; this.carto.draw(c, this.span, this.span, { x, y, scale: s }, this.season, d, true);
    const X = (q: number) => half + (q - x) * s, Y = (q: number) => half - (q - y) * s;
    if (this.guide.points.length >= 4) strokeRoute(c, this.guide.points, X, (q) => Y(-q), 3.4); this.gather(x, y, play);
  }
  /** Signs: what can be used close by, then the best known places that leave each other room. */
  private gather(x: number, y: number, play: Play | undefined): void {
    this.marks = play?.version ?? 0; const X = (q: number) => q * this.px, Y = (q: number) => q * this.px, dots: Dot[] = [], took: [number, number][] = [], room = (px: number, py: number, r: number) => took.every(([a, b]) => Math.hypot(a - px, b - py) > r), near = (play?.markers() ?? []).filter((m) => m.kind !== 'goal').map((m) => ({ m, d: Math.hypot(m.at.x - x, -m.at.z - y) })).filter((q) => q.d < Math.min(q.m.mapped ?? SIGN[q.m.kind].mapped, this.range * 1.4)).sort((a, b) => a.d - b.d);
    for (const { m } of near) { if (dots.length >= POOL / 2) break; const u = X(m.at.x), v = Y(-m.at.z); if (!room(u, v, 13)) continue; took.push([u, v]); dots.push({ icon: SIGN[m.kind].icon, look: m.kind, x: m.at.x, y: -m.at.z }); }
    for (const p of this.atlas.ranked) { const [mx, my] = this.atlas.middle(p), e = Math.hypot(mx - x, my - y); if (e > this.range * 1.3) continue; const u = X(mx), v = Y(my); if (dots.length < POOL && room(u, v, 24)) { took.push([u, v]); dots.push({ icon: sign(p), look: p.weight > 2 ? 'first' : 'place', x: mx, y: my }); } }
    this.dots = dots; this.dirty = true;
  }
}
