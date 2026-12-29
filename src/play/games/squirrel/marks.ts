import { type Glass, GOLD, ICE, WARM, WHITE } from '../../../ui/glass.ts';
import { about } from './lines.ts';
import type { Quarry } from './mind.ts';

const PI = Math.PI, clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x), smooth = (a: number, b: number, x: number): number => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

/** What is drawn round the squirrel, and nothing else: a thin arc over it that closes to a ring while it grows wary, a small roof over it when it is far away or on the run, and at the edge of the picture where it is when it is not in it. */
export class Marks {
  private k = 0; private ring = 0; private edge = 0; private run = 0; private lit = 0; private metres = -1; private far = ''; private age = 0;
  /** The distance as it is written: a new text when the number is another one, and now and then all the same, for he may have changed the language or the units meanwhile. */
  private reads(d: number): void { const n = Math.round(d); if (n !== this.metres || this.age > 0.5) { this.metres = n; this.age = 0; this.far = about(n); } }
  /** `chase`: he runs after it; `slip`: 0 … 1 of the time in which he may be too far behind; `stop`: a word beside it. */
  draw(g: Glass, q: Quarry, dt: number, chase: boolean, slip: number, heading: number, stop: string, faint = 1): boolean {
    const s = q.q, c = g.c, ease = (v: number, to: number, by: number): number => v + (to - v) * (1 - Math.exp(-by * dt)), y = s.O[1], p = g.at(s.O[0], y + 0.11, s.O[2]), x = p?.x ?? 0, sy = p?.y ?? 0, depth = p?.depth ?? 1, up = p ? (g.at(s.O[0], y + 0.41, s.O[2])?.y ?? sy - 20) : 0, size = clamp(Math.abs(sy - up) * 0.86, g.u * 0.95, g.u * 3.4), m = g.u * (g.touch ? 1.7 : 1.9);
    const seen = !!p && x > g.pads.l + m * 0.4 && x < g.w - g.pads.r - m * 0.4 && sy > g.top + m * 0.5 && sy < g.h - g.pads.b - m * 0.3; this.k = ease(this.k, seen ? 1 : 0, 10); this.edge = ease(this.edge, seen ? 0 : 1, 7); this.run = ease(this.run, chase ? 1 : 0, 6); this.ring = ease(this.ring, !chase && q.d < 16 ? 1 : 0, 5); this.lit = ease(this.lit, q.doing === 'stares' ? 1 : 0, 9); this.age += dt; if (!p && this.edge < 0.02) return true;
    if (p && this.k > 0.02) {
      const k = this.k * faint, a = this.ring * k * (1 - this.run);
      if (a > 0.02) { // the ring: a third of a turn at first, and closed when it has had enough of him
        const w = q.wary, half = 0.42 + (PI - 0.42) * w, col = w > 0.78 ? WARM : w > 0.45 ? GOLD : ICE, r = size * (1.12 - 0.1 * w); c.beginPath(); c.arc(x, sy - size * 0.1, r, -PI / 2 - half, -PI / 2 + half); g.ink(col, a * (0.62 + 0.33 * Math.max(this.lit, w)), 1.5 + 0.5 * this.lit); if (stop && this.lit > 0.05) g.say(stop, x, sy - size * 0.1 - r - g.u * 0.62, g.u * 0.94, a * this.lit, 'center', w > 0.45 ? GOLD : WHITE, 600);
      }
      const roof = Math.max(this.run, 1 - this.ring) * k; if (roof > 0.02) { // a small roof over it: where it is, also behind his own back
        const late = smooth(6.6, 9, q.d) * this.run, t = sy - size * 0.95 - g.u * 0.34, w = g.u * 0.44, col = this.run > 0.5 ? (late > 0.55 ? WARM : GOLD) : ICE; c.beginPath(); c.moveTo(x - w, t - w * 0.72); c.lineTo(x, t); c.lineTo(x + w, t - w * 0.72); g.ink(col, roof * (0.9 - 0.25 * late), 2);
        if (this.run < 0.5 || q.d > 6.5) { this.reads(q.d); g.say(this.far, x, t - w * 1.35, g.u * 0.86, roof * 0.92, 'center', this.run > 0.5 ? col : WHITE, 600); }
        if (slip > 0.02) { c.beginPath(); c.arc(x, t - w * 0.35, g.u * 1.25, -PI / 2, -PI / 2 + 2 * PI * (1 - slip)); g.ink(WARM, roof * 0.9, 1.8); }
      }
    }
    if (this.edge > 0.03) { // beside the picture, or behind him: the farther round he has to turn, the lower it stands
      let a = Math.atan2(s.O[0] - g.lens.x, -(s.O[2] - g.lens.z)) - heading; a = Math.atan2(Math.sin(a), Math.cos(a)); const e = a < 0 ? -1 : 1, back = smooth(PI * 0.42, PI * 0.95, Math.abs(a)), ex = e > 0 ? g.w - g.pads.r - m : g.pads.l + m, ey = g.h * (g.touch ? 0.4 : 0.46) + g.h * 0.13 * back, beat = g.calm ? 1 : 0.82 + 0.18 * Math.sin(performance.now() / 210); void depth; g.arrow(ex, ey, e * (PI / 2 + back * 0.75), g.u * 0.62, this.run > 0.5 ? (q.d > 7.5 ? WARM : GOLD) : ICE, this.edge * faint * (this.run > 0.5 ? beat : 0.85)); if (this.run < 0.5) { this.reads(q.d); g.say(this.far, ex - e * g.u * 1.05, ey + g.u * 0.3, g.u * 0.86, this.edge * faint * 0.9, e > 0 ? 'right' : 'left', WHITE, 600); }
    }
    return true;
  }
}
