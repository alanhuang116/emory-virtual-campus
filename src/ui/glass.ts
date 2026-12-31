import { h } from './dom.ts';
import type { Lens, Seen } from './lens.ts';

/** What the picture leaves free: letters' size, the glass, the edges a notch or other things take. */
/** The inner corner of something that stands at the upper left or at the upper right while a game is played: how far it reaches toward the middle, and how low. */
export interface Corner { x: number; y: number }
export interface Room { rem: number; w: number; h: number; /** So many pixels at the top belong to buttons. */ top: number; touch: boolean; /** Nothing that moves by itself. */ calm: boolean; /** The numbers of the game, the way out of it, and with thumbs the row of buttons over that. */ left: Corner | null; right: Corner | null; bar: Corner | null }

export const ICE = '196,232,255', GOLD = '242,169,0', WARM = '255,134,64', WHITE = '255,255,255', DARK = '5,16,34', FACE = '"Open Sans", "Open Sans CN", "PingFang SC", "Microsoft YaHei UI", "Noto Sans SC", sans-serif';

/**
 * One canvas over the picture and the pens for it. Whatever moves with the picture is drawn here, so that no word and no style of the page is written while something is going on; that alone would cost a phone two milliseconds.
 * Every line and every word has a dark edge: it can be read before the sky and before a lawn.
 */
export class Glass {
  /** CSS pixels. */ w = 0; h = 0; /** The height of a letter: everything is measured in it. */ u = 16; /** What a notch takes. */ pads = { l: 0, r: 0, t: 0, b: 0 }; touch = false; calm = false; top = 0; left: Corner | null = null; right: Corner | null = null; bar: Corner | null = null; /** Something bright and busy is behind the letters: each word needs a dark ground of its own. */ plate = false;
  readonly face = h('canvas', { class: 'glass', 'aria-hidden': 'true' }); readonly c = this.face.getContext('2d')!; private d = 1; private blank = true; private seen: Seen = { x: 0, y: 0, depth: 0 };
  constructor(readonly lens: Lens) {}
  /** Clean and ready for a new picture. */
  begin(r: Room): CanvasRenderingContext2D {
    const { c, face: f } = this; this.top = r.top; this.left = r.left; this.right = r.right; this.bar = r.bar; this.calm = r.calm; if (this.blank || r.w !== this.w || r.h !== this.h || r.rem !== this.u || r.touch !== this.touch) { const d = (this.d = Math.min(r.touch ? 2 : 2.5, devicePixelRatio || 1)); this.w = r.w; this.h = r.h; this.u = r.rem; this.touch = r.touch; f.width = Math.round(r.w * d); f.height = Math.round(r.h * d); const g = f.parentElement ? getComputedStyle(f.parentElement) : null, n = (s?: string): number => parseFloat(s ?? '') || 0; this.pads = { l: n(g?.paddingLeft), r: n(g?.paddingRight), t: n(g?.paddingTop), b: n(g?.paddingBottom) }; }
    this.blank = false; c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, f.width, f.height); c.setTransform(this.d, 0, 0, this.d, 0, 0); c.lineCap = 'butt'; c.lineJoin = 'miter'; c.textBaseline = 'alphabetic'; c.globalAlpha = 1; return c;
  }
  /** Nothing on it any more. */
  wipe(): void { if (this.blank) return; this.blank = true; this.c.setTransform(1, 0, 0, 1, 0, 0); this.c.clearRect(0, 0, this.face.width, this.face.height); }
  /** Where a point of the world is on the glass; null behind the eye. One object, written anew by each call. */
  at(x: number, y: number, z: number): Seen | null { return this.lens.at(x, y, z, this.seen) ? this.seen : null; }

  /** Draws the path twice, dark below and light above. `color` as three numbers, "242,169,0". */
  ink(color: string, a: number, w = 1.4): void { const { c, plate } = this; if (a <= 0.01) return; c.lineWidth = w + (plate ? 4 : 2.4); c.strokeStyle = `rgba(${DARK},${(a * (plate ? 0.72 : 0.4)).toFixed(3)})`; c.stroke(); c.lineWidth = w; c.strokeStyle = `rgba(${color},${a.toFixed(3)})`; c.stroke(); }
  /** `y` is the line the letters stand on, `size` their height in pixels. */
  say(s: string, x: number, y: number, size: number, a = 1, align: CanvasTextAlign = 'left', color = WHITE, weight = 600): void {
    const { c } = this; if (a <= 0.01 || !s) return; c.font = `${weight} ${size.toFixed(1)}px ${FACE}`; c.textAlign = align; if (this.plate) { const w = c.measureText(s).width + size * 0.6, x0 = align === 'left' ? x - size * 0.3 : align === 'right' ? x + size * 0.3 - w : x - w / 2; c.fillStyle = `rgba(${DARK},${(a * 0.66).toFixed(3)})`; c.fillRect(x0, y - size * 1.02, w, size * 1.36); }
    c.lineWidth = Math.max(2.4, size * 0.2); c.strokeStyle = `rgba(${DARK},${(a * 0.62).toFixed(3)})`; c.strokeText(s, x, y); c.fillStyle = `rgba(${color},${a.toFixed(3)})`; c.fillText(s, x, y);
  }
  wide(s: string, size: number, weight = 600): number { this.c.font = `${weight} ${size.toFixed(1)}px ${FACE}`; return this.c.measureText(s).width; }
  /** Points where `a` (radians, 0 straight ahead, to the right) lies. */
  arrow(x: number, y: number, a: number, z: number, color: string, k: number): void { const { c } = this, s = Math.sin(a), q = -Math.cos(a), at = (u: number, v: number): [number, number] => [x + (s * u - q * v) * z, y + (q * u + s * v) * z]; c.beginPath(); c.moveTo(...at(1, 0)); c.lineTo(...at(-0.75, 0.62)); c.lineTo(...at(-0.35, 0)); c.lineTo(...at(-0.75, -0.62)); c.closePath(); c.fillStyle = `rgba(${color},${0.35 * k})`; c.fill(); this.ink(color, k, 1.4); }
}
