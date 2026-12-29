import type { Glass } from '../../../ui/glass.ts';
import { figures, span } from './figures.ts';

/** What stands in the eyepiece. The same object as long as nothing in it has changed. */
export interface Sight {
  /** What to do now, or why nothing came of it. */ line: string; /** It did not work: the line glows for a moment. */ bad: boolean;
  /** The number, its unit and the word before it. */ value: string; unit: string; word: string; /** Which of the three is being read, 3: all of them; how many have been. */ step: number; done: number;
  /** An arrow at the edge: the way to what he looks for, −1 down … 1 up; 0 none. */ way: number; /** The laser is on its way. */ busy: boolean;
}
/** Where the picture lies on the glass: middle and radius in pixels. */
export interface Round { x: number; y: number; r: number; /** The numbers stand over it, not in it. */ over: boolean }

const TAU = Math.PI * 2, RED = 'rgb(255,58,40)', HALO = 'rgba(255,44,28,.2)', DIM = 'rgba(255,58,40,.13)';
/** The circle for a glass of this size. Its middle is always that of the screen, for that is where the lens looks: a cross anywhere else would point beside what is measured. On a screen that is taller than wide the numbers stand over it, where no thumb covers them. */
export function round(w: number, h: number, pads: { t: number; b: number }): Round { const over = w < h * 0.8; return { x: w / 2, y: h / 2, r: over ? Math.min(w * 0.475, h * 0.32) : Math.min(w, h - 2 * Math.max(pads.t, pads.b)) * 0.462, over }; }

/** The picture in the eyepiece: the black round it, the edge of the lens with its breath of colour, the cross, and the red figures that stand in the light like in the real thing. */
export class Eyepiece {
  private mask: HTMLCanvasElement | null = null; private key = '';
  /** The black with its hole, made once for every size. */
  private lid(w: number, h: number, d: number, q: Round): HTMLCanvasElement {
    const key = `${w}|${h}|${d}|${q.r | 0}`; if (this.mask && key === this.key) return this.mask; this.key = key; const m = (this.mask ??= document.createElement('canvas')); m.width = Math.round(w * d); m.height = Math.round(h * d); const c = m.getContext('2d')!; c.setTransform(d, 0, 0, d, 0, 0); c.fillStyle = '#000'; c.fillRect(0, 0, w, h); c.globalCompositeOperation = 'destination-out'; c.beginPath(); c.arc(q.x, q.y, q.r, 0, TAU); c.fill(); c.globalCompositeOperation = 'source-over';
    // Towards the edge less light comes through the lens, and at the very edge it is taken apart a little: red outside, blue inside.
    const g = c.createRadialGradient(q.x, q.y, q.r * 0.6, q.x, q.y, q.r * 1.004); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(0.55, 'rgba(0,0,0,.07)'); g.addColorStop(0.82, 'rgba(0,0,0,.3)'); g.addColorStop(0.95, 'rgba(0,0,0,.72)'); g.addColorStop(1, 'rgba(0,0,0,1)'); c.fillStyle = g; c.beginPath(); c.arc(q.x, q.y, q.r + 1, 0, TAU); c.fill();
    c.lineWidth = q.r * 0.012; for (const [k, col] of [[0.972, 'rgba(255,96,64,.13)'], [0.958, 'rgba(255,190,120,.07)'], [0.944, 'rgba(90,170,255,.1)']] as const) { c.strokeStyle = col; c.beginPath(); c.arc(q.x, q.y, q.r * k, 0, TAU); c.stroke(); } return m;
  }
  /** Black, `k` of it: while the eye comes to the lens or leaves it. */
  dark(g: Glass, k: number): void { const { c } = g; c.fillStyle = `rgba(0,0,0,${k.toFixed(3)})`; c.fillRect(0, 0, g.w, g.h); }
  /** `open`: 0 … 1 of the circle; `d`: pixels of the canvas in one of the page; `keys`: what the keys do, for whoever has some. */
  draw(g: Glass, q: Round, open: number, s: Sight, d: number, keys: readonly (readonly [key: string, does: string])[]): void {
    const { c } = g, k = open < 1 ? open * (2 - open) : 1; c.save(); if (k < 1) { c.fillStyle = '#000'; c.beginPath(); c.rect(0, 0, g.w, g.h); c.arc(q.x, q.y, Math.max(0.5, q.r * k), 0, TAU, true); c.fill(); } c.drawImage(this.lid(g.w, g.h, d, q), 0, 0, g.w, g.h); c.restore(); if (k < 0.6) return; c.globalAlpha = Math.min(1, (k - 0.6) / 0.3);
    this.cross(c, q, s); this.words(g, q, s); this.keys(g, keys); c.globalAlpha = 1;
  }
  /** The keys stand where the interface has them otherwise, at the lower right, where the circle leaves room. */
  private keys(g: Glass, keys: readonly (readonly [key: string, does: string])[]): void {
    const { c, u, pads } = g, size = u * 0.9, high = size * 1.62, x = g.w - Math.max(pads.r, u * 1.4) - size * 0.5; let y = g.h - Math.max(pads.b, u * 1.4) - size * 0.6; for (let i = keys.length - 1; i >= 0; i--, y -= high * 1.32) { const [key, does] = keys[i], w = Math.max(high * 0.92, g.wide(key, size * 0.86, 700) + size * 0.9); c.lineWidth = 1.2; c.strokeStyle = 'rgba(255,255,255,.72)'; c.strokeRect(x - w, y - high * 0.72, w, high); g.say(key, x - w / 2, y + size * 0.21, size * 0.86, 0.95, 'center', '255,255,255', 700); g.say(does, x - w - size * 0.7, y + size * 0.24, size, 0.9, 'right', '255,255,255', 500); }
  }
  private cross(c: CanvasRenderingContext2D, q: Round, s: Sight): void {
    const r = q.r, x = Math.round(q.x) + 0.5, y = Math.round(q.y) + 0.5, gap = r * 0.045, far = r * 0.9; c.lineCap = 'butt'; const lines = (): void => { c.beginPath(); c.moveTo(x - far, y); c.lineTo(x - gap, y); c.moveTo(x + gap, y); c.lineTo(x + far, y); c.moveTo(x, y - far); c.lineTo(x, y - gap); c.moveTo(x, y + gap); c.lineTo(x, y + (q.over ? far : r * 0.42)); };
    lines(); c.lineWidth = 2.2; c.strokeStyle = 'rgba(255,255,255,.2)'; c.stroke(); lines(); c.lineWidth = 1; c.strokeStyle = 'rgba(0,0,0,.88)'; c.stroke();
    // In the middle a small sign of light: a point, and four corners round it while the laser is out.
    const z = r * (s.busy ? 0.03 : 0.042), l = z * 0.55, corners = (): void => { c.beginPath(); for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { c.moveTo(x + a * z, y + b * (z - l)); c.lineTo(x + a * z, y + b * z); c.lineTo(x + a * (z - l), y + b * z); } }; corners(); c.lineWidth = 4.5; c.strokeStyle = HALO; c.stroke(); corners(); c.lineWidth = 1.5; c.strokeStyle = RED; c.stroke(); c.fillStyle = HALO; c.beginPath(); c.arc(x, y, 3.6, 0, TAU); c.fill(); c.fillStyle = RED; c.beginPath(); c.arc(x, y, 1.5, 0, TAU); c.fill();
    if (s.way) { const e = y - Math.sign(s.way) * r * (s.way < 0 && !q.over ? 0.36 : 0.8), a = r * 0.05, t = Math.sign(s.way) * a, p = (): void => { c.beginPath(); for (const o of [0, 1]) { c.moveTo(x - a, e + t * (0.6 + o)); c.lineTo(x, e + t * (o - 0.4)); c.lineTo(x + a, e + t * (0.6 + o)); } }; c.lineJoin = 'miter'; p(); c.lineWidth = 5; c.strokeStyle = HALO; c.stroke(); p(); c.lineWidth = 2; c.strokeStyle = RED; c.stroke(); }
  }
  /** The number with its word and its unit, the three marks beside it, and below them the line. */
  private words(g: Glass, q: Round, s: Sight): void {
    const { c, u } = g, { r, over } = q, h = Math.max(u * 1.35, Math.min(r * 0.125, u * 2.6)), small = Math.max(12.5, Math.min(u * 0.95, r * 0.062)), y = over ? q.y - r - small * 4.05 : q.y + r * 0.6; /* over the picture there is always room for two lines, so that the number stays where it is */ if (!over) { // a band of shade at the bottom of the picture, where the figures stand
      const t = q.y + r * 0.6 - h * 1.42, f = c.createLinearGradient(0, t, 0, q.y + r); f.addColorStop(0, 'rgba(0,0,0,0)'); f.addColorStop(0.22, 'rgba(0,0,0,.42)'); f.addColorStop(0.42, 'rgba(0,0,0,.6)'); f.addColorStop(1, 'rgba(0,0,0,.66)'); c.save(); c.beginPath(); c.arc(q.x, q.y, r * 0.995, 0, TAU); c.clip(); c.fillStyle = f; c.fillRect(q.x - r, t, 2 * r, r * 2); c.restore(); }
    const w = span('888.8', h), x = q.x - w / 2, n = ' '.repeat(Math.max(0, 4 - s.value.replace('.', '').length)) + s.value; figures(c, n, x, y, h, RED, DIM); c.lineWidth = h * 0.05; c.font = `600 ${(h * 0.52).toFixed(1)}px "Open Sans", Arial, sans-serif`; c.textAlign = 'left'; c.fillStyle = RED; c.fillText(s.unit, x + w + h * 0.24, y); c.font = `600 ${small.toFixed(1)}px "Open Sans", "PingFang SC", "Microsoft YaHei UI", sans-serif`; c.textAlign = 'right'; c.fillStyle = 'rgba(255,140,120,.95)'; c.fillText(s.word, x - h * 0.75, y - h * 0.02);
    // Trunk, foot and top as three marks one over the other; those that have been read are filled.
    const mx = x - h * 0.42, a = h * 0.11; for (const [i, my] of [[2, y - h * 0.92], [0, y - h * 0.5], [1, y - h * 0.08]] as const) { c.beginPath(); c.arc(mx, my, a, 0, TAU); if (i < s.done) { c.fillStyle = RED; c.fill(); } else { c.lineWidth = 1.2; c.strokeStyle = i === s.step ? RED : 'rgba(255,58,40,.35)'; c.stroke(); if (i === s.step) { c.beginPath(); c.arc(mx, my, a * 0.4, 0, TAU); c.fillStyle = RED; c.fill(); } } }
    const base = y + small * 1.75, room = over ? g.w - u * 2.4 : 2 * Math.sqrt(Math.max(0, 1 - Math.pow((base + small * 1.2 - q.y) / r, 2))) * r - u, rows = wrapped(g, s.line, small, room); rows.forEach((t, i) => g.say(t, q.x, base + i * small * 1.34, small, 1, 'center', s.bad ? '255,214,120' : '255,255,255', 600));
  }
}
/** Breaks a line where it has to be: between words, or between two signs of Chinese that may be parted. */
function wrapped(g: Glass, s: string, size: number, room: number): string[] {
  if (g.wide(s, size) <= room) return [s]; const parts = /[\u4e00-\u9fff]/.test(s) ? s.match(/[\d.]+\s?[a-z]*|[^\d][，。、！？；]?/gi) ?? [s] : s.match(/\S+\s*/g) ?? [s]; const half = g.wide(s, size) / Math.ceil(g.wide(s, size) / room), rows: string[] = ['']; for (const p of parts) { const i = rows.length - 1, now = rows[i] + p, w = g.wide(now.trimEnd(), size); if (rows[i] && (w > room || (w > half * 1.04 && rows.length < Math.ceil(g.wide(s, size) / room)))) rows.push(p); else rows[i] = now; } return rows.map((t) => t.trim());
}
