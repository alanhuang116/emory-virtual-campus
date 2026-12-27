import type { Season } from '../core/types.ts';
import type { Arrival } from './arrival.ts';
import { EXTENT, type Cartographer, type View } from './cartography.ts';
import { clamp, h, lerp, s, turn } from './dom.ts';
import type { Above, Flight, UIHost } from './host.ts';

/** What the open map hands over: the ground as it has just been painted, with a margin all round, and the lettering that lies over it. */
export interface Lifted {
  ground: HTMLCanvasElement; /** What stands in the middle of that picture, its pixels per metre, and its size on the page. */ view: View; w: number; h: number;
  signs: HTMLCanvasElement; /** Where on the page the map lies, and what it shows there. */ box: { left: number; top: number; width: number; height: number }; seen: View;
}

/** So many metres of the campus stand between the upper and the lower edge of the window when the campus itself takes over from the map; and so many without a map from which it could begin. */
const MEET = 230, WIDE = 620;
/** Seconds: until the dive has its speed; until it brakes, if the place is not there yet; for the lettering to go; after that it is given up. */
const RISE = 0.3, BRAKE = 0.22, WORDS = 0.16, LIMIT = 7, /** The second half of a double click is no wish to be there sooner. */ TWICE = 0.35;
/** In every second the view grows by e to the power of this: at the least, at the most, and while it waits. */
const SLOW = 2, FAST = 4, DRIFT = 0.12;
/** Seconds after the campus has taken over in which the rest of the turn is made; from one pose of the map to the next. */
const TURNS = 1.25, STEP = 1 / 30;
const smooth = (u: number): number => { u = clamp(u, 0, 1); return u * u * (3 - 2 * u); };

/**
 * The way to a place that he has chosen on the map. The map itself plunges towards the pin and turns until up is where he will look; then the campus lies under it, seen from the same point, and the map melts away over it while the
 * lens comes down (src/player/descent.ts). The first half is given to the browser in advance: it runs smoothly even while a telephone is busy with the new place.
 */
export class Dive {
  readonly el: HTMLElement; private sheet = h('div', { class: 'dv-sheet' }); private pin: HTMLElement; private runs: Animation[] = []; private flight: Flight | null = null; private phase: 'map' | 'melt' | 'fall' | 'gone' = 'map'; private melted = 0; private haste = false;
  private w: number; private hgt: number; /** Pixels per metre at the beginning, and where on the page the pin stands then. */ private s0: number; private x0: number; private y0: number; private meets: number; private speed: number; private turn: number;
  /** Whether this browser can do it at all. */
  static get can(): boolean { return typeof Element.prototype.animate === 'function'; }

  /** `size`: of the whole page; `from`: the map that is open now, null: there is none. */
  constructor(private host: UIHost, private goal: Arrival, private carto: Cartographer, private season: Season, private roof: (x: number, z: number) => number, size: [number, number], from: Lifted | null) {
    const [w, hh] = (([this.w, this.hgt] = size)), v = from?.seen, b = from?.box; this.s0 = v?.scale ?? hh / WIDE; this.x0 = v && b ? b.left + b.width / 2 + (goal.x - v.x) * v.scale : w / 2; this.y0 = v && b ? b.top + b.height / 2 - (goal.y - v.y) * v.scale : hh / 2;
    const far = Math.log(hh / this.s0 / MEET); this.meets = clamp(0.32 + 0.2 * far, 0.45, 0.8); this.speed = clamp(far / (this.meets - RISE / 2), SLOW, FAST); this.turn = (turn(goal.heading ?? 0) * Math.PI) / 180;
    const k = 0.45, m = 250, all = this.paint({ x: (EXTENT.x0 + EXTENT.x1) / 2, y: (EXTENT.y0 + EXTENT.y1) / 2, scale: k }, (EXTENT.x1 - EXTENT.x0 + 2 * m) * k, (EXTENT.y1 - EXTENT.y0 + 2 * m) * k, true); // the whole campus, coarse: for the edges, where the open map ends
    this.sheet.append(all); if (from && v && b) { this.sheet.append(this.lay(from.ground, from.view, from.w, from.h), this.lay(from.signs, v, b.width, b.height)); this.runs.push(from.signs.animate([{ opacity: 1 }, { opacity: 0 }], { duration: WORDS * 1000, fill: 'forwards' })); }
    this.pin = h('div', { class: 'dv-pin' }, h('i', { class: 'dv-ring' }), h('i', { class: 'dv-wave' }), s('svg', { class: 'th-pin', viewBox: '0 0 32 44' }, s('path', { d: 'M16 42.500C7 30 2.500 23.500 2.500 15.500a13.500 13.500 0 0 1 27 0c0 8-4.500 14.500-13.500 27Z' }), s('circle', { cx: 16, cy: 15.5, r: 5.5 })));
    this.el = h('div', { class: `dive${from ? '' : ' rises'}`, 'aria-hidden': 'true' }, this.sheet, this.pin);
  }
  private paint(v: View, w: number, hh: number, small = false): HTMLCanvasElement { const c = h('canvas'); c.width = Math.round(w); c.height = Math.round(hh); this.carto.draw(c.getContext('2d', { alpha: false })!, c.width, c.height, v, this.season, 1, small); return this.lay(c, v, c.width, c.height); }
  /** Puts a picture of the campus where it belongs: the corner of the sheet is the goal, and a metre has the length it has at the beginning. */
  private lay(c: HTMLCanvasElement, v: View, w: number, hh: number): HTMLCanvasElement {
    const f = this.s0 / v.scale, x = (v.x - this.goal.x) * this.s0 - (w * f) / 2, y = (this.goal.y - v.y) * this.s0 - (hh * f) / 2; c.removeAttribute('class'); c.style.cssText = `left:${x.toFixed(2)}px;top:${y.toFixed(2)}px;width:${(w * f).toFixed(2)}px;height:${(hh * f).toFixed(2)}px`; return c;
  }

  /** After it has been put on the page. */
  start(): void {
    const sheet: Keyframe[] = [], pin: Keyframe[] = []; for (let i = 0; i * STEP <= LIMIT; i++) { const [x, y, k, a] = this.pose(i * STEP), at = `translate3d(${x.toFixed(2)}px,${y.toFixed(2)}px,0)`; pin.push({ transform: at }); sheet.push({ transform: `${at} rotate(${(-a).toFixed(5)}rad) scale(${k.toFixed(5)})` }); }
    const o: KeyframeAnimationOptions = { duration: (sheet.length - 1) * STEP * 1000, fill: 'both' }; this.runs.unshift(this.sheet.animate(sheet, o), this.pin.animate(pin, o));
    // One picture of all this first, so that the click is answered at once; what takes longer comes behind it.
    requestAnimationFrame(() => {
      if (this.phase !== 'map') return; const q = clamp(devicePixelRatio || 1, 1, 1.5), n = Math.min(2100, Math.hypot(this.w, this.hgt) * 1.12 * q), near = this.paint({ x: this.goal.x, y: this.goal.y, scale: (this.hgt / MEET) * q }, n, n); this.sheet.append(near); // the same map as it will look when the campus takes over, sharp
      const m = this.meets, t = this.clock() / LIMIT; this.runs.push(near.animate([{ opacity: 0 }, { opacity: 0, offset: Math.max(t, (m * 0.3) / LIMIT) }, { opacity: 1, offset: Math.max(t + 0.02, (m * 0.72) / LIMIT) }, { opacity: 1 }], { duration: LIMIT * 1000, fill: 'both' }));
      if (t) this.runs[this.runs.length - 1].currentTime = t * LIMIT * 1000;
      requestAnimationFrame(() => {
        if (this.phase !== 'map') return; const { x, y, heading, up } = this.goal; this.flight = this.host.fly!(x, -y, heading, up, () => this.look(), this.roof); if (this.flight) return; this.host.teleport(x, -y, heading, up); this.gone();
      });
    });
  }
  /** Seconds since it began, by the browser's own clock for it. */
  private clock(): number { const t = this.runs[0]?.currentTime; return typeof t === 'number' ? t / 1000 : 0; }
  /** Where the goal stands on the page then, how much larger everything is than at the beginning, and what is up. */
  private pose(t: number): [x: number, y: number, k: number, yaw: number] {
    const v = this.speed, m = this.meets, u = Math.min(1, t / RISE), e = smooth(t / m); let z = v * RISE * (u ** 3 - u ** 4 / 2) + v * Math.max(0, Math.min(t, m) - RISE); if (t > m) z += DRIFT * (t - m) + (v - DRIFT) * BRAKE * (1 - Math.exp((m - t) / BRAKE));
    return [lerp(this.x0, this.w / 2, e), lerp(this.y0, this.hgt / 2, e), Math.exp(z), this.turn * smooth((t - 0.06) / (m + TURNS - 0.06))];
  }
  /** What the map shows of the campus in this frame. */
  private look(): Above {
    const [x, y, k, yaw] = this.pose(this.clock()), g = this.s0 * k, a = (this.w / 2 - x) / g, b = (this.hgt / 2 - y) / g, c = Math.cos(yaw), n = Math.sin(yaw); return { x: this.goal.x + a * c - b * n, z: -this.goal.y + a * n + b * c, metres: this.hgt / g, yaw };
  }

  /** In every frame, after the lens has its place. */
  update(): void {
    const f = this.flight; if (!f) return;
    if (this.phase === 'map' && f.ready && (this.haste || f.hasty || this.clock() >= this.meets)) { f.down(); this.phase = 'melt'; this.melted = performance.now(); this.follow(f.lens); for (const a of this.runs.splice(0, 2)) a.cancel(); if (this.haste || f.hasty) { this.el.classList.add('quick'); f.hurry(); } this.el.classList.add('melts'); return; }
    if (this.phase === 'melt') { this.follow(f.lens); if (f.over || performance.now() - this.melted > 420) this.gone(); }
  }
  /** The map lies on the campus as long as it can still be seen. */
  private follow(l: Flight['lens']): void {
    const g = this.hgt / l.metres, c = Math.cos(l.yaw), n = Math.sin(l.yaw), dx = this.goal.x - l.x, dy = this.goal.y + l.z, at = `translate3d(${(this.w / 2 + (dx * c - dy * n) * g).toFixed(2)}px,${(this.hgt / 2 - (dx * n + dy * c) * g).toFixed(2)}px,0)`; this.pin.style.transform = at; this.sheet.style.transform = `${at} rotate(${(-l.yaw).toFixed(5)}rad) scale(${(g / this.s0).toFixed(5)})`;
  }
  /** Nobody sees the map any more, and its memory comes back. */
  private gone(): void { if (this.phase === 'gone') return; this.phase = this.flight && !this.flight.over ? 'fall' : 'gone'; for (const a of this.runs) a.cancel(); this.runs = []; for (const c of this.sheet.querySelectorAll('canvas')) c.width = c.height = 0; this.el.remove(); }

  /** Metres from the upper to the lower edge of the window, once the campus can be seen: null as long as it cannot, or no longer. */
  get metres(): number | null { return this.flight && !this.flight.over && this.phase !== 'map' ? this.flight.lens.metres : null; }
  /** He stands there. */
  get over(): boolean { return this.phase === 'gone' || !!this.flight?.over; }
  /** Somebody has turned the telephone meanwhile. */
  turned(w: number, hh: number): boolean { return Math.abs(w / this.w - 1) > 0.2 || Math.abs(hh / this.hgt - 1) > 0.3; }
  /** He does not want to wait: a key, a finger. */
  hurry(): void { if (this.phase === 'map' && this.clock() < TWICE) return; this.haste = true; if (this.phase !== 'map') this.flight?.hurry(); }
  /** Something else has come in between: he stands there at once. */
  end(): void { const { phase, flight, goal: g } = this; if (phase === 'gone') return; if (flight) flight.end(); else this.host.teleport(g.x, -g.y, g.heading, g.up); this.gone(); this.phase = 'gone'; }
}
