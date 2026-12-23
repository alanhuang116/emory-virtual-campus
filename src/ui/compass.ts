import type { Atlas } from './geo.ts';
import type { Place } from './content.ts';
import { brush, clamp, Flag, h, Said, turn } from './dom.ts';
import { dist, pick, t, type Key } from './i18n.ts';
import { short } from './where.ts';

/** Half of the strip in degrees, how far away a place may be to appear on it (metres), and how many do. */
const HALF = 58, NEAR = 260, POOL = 9;
interface Pip { p: Place; x: number; y: number; /** Degrees from the line of sight. */ a: number }

/** The strip at the top edge: directions, the places around and the way to go. One canvas; the name of the place one looks at stands below it. Phones leave it out, then it costs nothing. */
export class Compass {
  readonly el: HTMLElement; /** On the screen at all. */ shown = false; private face = h('canvas'); private c = this.face.getContext('2d')!; private store = this.face; /** Both ends fade: how much of the strip stays from left to right. */ private fade = this.face; private win = h('div', { class: 'cmp-win' }, this.face); private name = h('div', { class: 'cmp-name' }); private said = new Said(this.name); private named = new Flag(this.name, 'on');
  private w = 480; private hgt = 34; private d = 1; private k = 4; private pips: Pip[] = []; private hot: Pip | null = null; private last = { cam: NaN, goal: NaN }; private dirty = true;
  constructor(private atlas: Atlas) { this.el = h('div', { class: 'compass', 'aria-hidden': 'true' }, this.win, h('div', { class: 'cmp-mark' }), this.name); }
  /** All directions side by side, drawn once. */
  resize(): void {
    this.w = this.win.clientWidth; this.hgt = this.win.clientHeight; this.shown = this.w > 0; if (!this.shown) return; const H = this.hgt, k = (this.k = this.w / (2 * HALF)), d = (this.d = Math.min(2, devicePixelRatio || 1)), from = -HALF - 4, span = 360 + 2 * HALF + 8; this.face.width = Math.round(this.w * d); this.face.height = Math.round(H * d); const [c, g] = brush(span * k * d, H * d), [e, f] = brush(this.w * d, 1), r = f.createLinearGradient(0, 0, e.width, 0); this.store = c; this.fade = e; r.addColorStop(0, 'rgba(0,0,0,0)'); r.addColorStop(0.16, '#000'); r.addColorStop(0.84, '#000'); r.addColorStop(1, 'rgba(0,0,0,0)'); f.fillStyle = r; f.fillRect(0, 0, e.width, 1);
    g.setTransform(d, 0, 0, d, 0, 0); g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'alphabetic'; const zh = document.documentElement.lang.startsWith('zh'), names: Key[] = ['dir.n', 'dir.ne', 'dir.e', 'dir.se', 'dir.s', 'dir.sw', 'dir.w', 'dir.nw'];
    for (let a = Math.ceil(from / 5) * 5; a <= from + span; a += 5) { const x = (a - from) * k, n = ((a % 360) + 360) % 360; if (n % 45 === 0) { const main = n % 90 === 0; g.font = zh ? `${main ? 600 : 400} ${H * (main ? 0.4 : 0.33)}px "PingFang SC", "Microsoft YaHei UI", "Noto Sans SC", sans-serif` : main ? `500 ${H * 0.58}px "Crimson Pro", Georgia, serif` : `600 ${H * 0.3}px "Open Sans", sans-serif`; g.fillText(t(names[n / 45]), x, H * (zh ? (main ? 0.52 : 0.49) : main ? 0.56 : 0.5)); } else { const l = n % 15 === 0; g.globalAlpha = l ? 0.95 : 0.6; g.fillRect(x - 0.6, H * (l ? 0.22 : 0.29), 1.2, H * (l ? 0.31 : 0.17)); g.globalAlpha = 1; } } this.dirty = true;
  }
  language(): void { this.pips = []; this.hot = null; this.resize(); }
  /** Which places appear, about eight times a second. `mute`: a name that stands on the screen already, or all of them. */
  look(x: number, y: number, cam: number, mute: string | true | null): void {
    if (!this.shown) return; const best: { p: Place; s: number; x: number; y: number }[] = []; for (const q of this.atlas.ranked) { const [mx, my] = this.atlas.middle(q), d = Math.hypot(mx - x, my - y); if (d < NEAR) best.push({ p: q, x: mx, y: my, s: d - q.weight * 40 }); } best.sort((a, b) => a.s - b.s); best.length = Math.min(best.length, POOL);
    this.pips = best.map((b) => ({ p: b.p, x: b.x, y: b.y, a: turn((Math.atan2(b.x - x, b.y - y) * 180) / Math.PI - cam) })); let c: Pip | null = null; for (const q of this.pips) if (Math.abs(q.a) < 8 && (!c || Math.abs(q.a) < Math.abs(c.a))) c = q; if (c && c.p.id === mute) c = null; this.hot = c; this.dirty = true;
    if (c) this.said.set(`${pick(short(c.p))}  ${dist(this.atlas.distance(c.p, x, y) + 1)}`); this.named.set(!!c && mute !== true);
  }
  /** Every frame; draws when the view has turned. `goal`: heading of the way, or null. */
  update(x: number, y: number, cam: number, goal: number | null): void {
    if (!this.shown) return; const l = this.last, a = goal === null ? 999 : clamp(turn(goal - cam), -HALF + 3, HALF - 3); if (!this.dirty && Math.abs(turn(cam - l.cam)) < 0.05 && Math.abs(a - l.goal) < 0.1) return; this.dirty = false; l.cam = cam; l.goal = a;
    const { c, d, k } = this, W = this.face.width, H = this.face.height, h1 = this.hgt, u = h1 / 2.6, mid = this.w / 2; c.setTransform(1, 0, 0, 1, 0, 0); c.globalCompositeOperation = 'source-over'; c.clearRect(0, 0, W, H); c.drawImage(this.store, Math.round(((((cam % 360) + 360) % 360) + HALF + 4) * k * d - W / 2), 0, W, H, 0, 0, W, H); c.setTransform(d, 0, 0, d, 0, 0);
    for (const q of this.pips) { const v = (q.a = turn((Math.atan2(q.x - x, q.y - y) * 180) / Math.PI - cam)); if (Math.abs(v) > HALF) continue; const r = (q === this.hot ? 0.42 : 0.28) * u; c.fillStyle = q === this.hot ? '#fff' : '#a9b9d3'; const X = mid + v * k, Y = h1 - 0.63 * u; c.beginPath(); c.moveTo(X, Y - r); c.lineTo(X + r, Y); c.lineTo(X, Y + r); c.lineTo(X - r, Y); c.fill(); }
    c.globalCompositeOperation = 'destination-in'; c.drawImage(this.fade, 0, 0, this.w, h1); c.globalCompositeOperation = 'source-over'; if (a > 900) return;
    const X = mid + a * k; c.fillStyle = '#f2a900'; c.fillRect(X - 1.5, 0.34 * h1, 3, 0.66 * h1); c.beginPath(); c.moveTo(X - 1.5, 0.4 * u); c.lineTo(X + 0.95 * u - 1.5, 0.76 * u); c.lineTo(X - 1.5, 1.12 * u); c.fill();
  }
}
