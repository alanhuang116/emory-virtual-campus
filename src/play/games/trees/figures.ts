/**
 * Figures out of seven bars, as instruments write them: on the display at the side of the hypsometer and in red light inside its eyepiece.
 * The bars of a figure are drawn as shapes, not as letters of a font: no page has to fetch one for them, and those that are dark can still be guessed.
 */
/** Which bars are lit: 1 the top, then clockwise 2, 4, 8 (the bottom), 16, 32, and 64 the one in the middle. */
const LIT: Readonly<Record<string, number>> = { '0': 63, '1': 6, '2': 91, '3': 79, '4': 102, '5': 109, '6': 125, '7': 7, '8': 127, '9': 111, '-': 64, ' ': 0 };
/** One figure is 1 high and so wide; from one to the next; half the thickness of a bar; what is left free between two bars; how far it leans. */
const WIDE = 0.52, STEP = 0.72, POINT = 0.26, HALF = 0.062, GAP = 0.022, LEAN = 0.09;
/** The two ends of every bar: x to the right, y upwards. */
const BARS: readonly (readonly [number, number, number, number])[] = [[0, 1, WIDE, 1], [WIDE, 1, WIDE, 0.5], [WIDE, 0.5, WIDE, 0], [0, 0, WIDE, 0], [0, 0.5, 0, 0], [0, 1, 0, 0.5], [0, 0.5, WIDE, 0.5]];

type Pen = CanvasRenderingContext2D;
function bar(c: Pen, i: number, x: number, y: number, h: number): void {
  const [ax, ay, bx, by] = BARS[i], flat = ay === by, a = HALF, g = GAP, put = (u: number, v: number, on: boolean): void => { const p = x + (u + (v - 0.5) * LEAN) * h, q = y - (a + v * (1 - 2 * a)) * h; if (on) c.moveTo(p, q); else c.lineTo(p, q); };
  if (flat) { const l = ax + g, r = bx - g; put(l, ay, true); put(l + a, ay + a, false); put(r - a, ay + a, false); put(r, ay, false); put(r - a, ay - a, false); put(l + a, ay - a, false); } else { const t = ay - g, b = by + g; put(ax, t, true); put(ax + a, t - a, false); put(ax + a, b + a, false); put(ax, b, false); put(ax - a, b + a, false); put(ax - a, t - a, false); } c.closePath();
}
/** How wide a number is that is `h` high. */
export function span(s: string, h: number): number { let w = 0; for (const q of s) w += q === '.' ? POINT : STEP; return (w - (STEP - WIDE)) * h; }
/** Writes a number: `x` is its left edge, `y` the line it stands on. `off`: the colour of the bars that are dark now. */
export function figures(c: Pen, s: string, x: number, y: number, h: number, on: string, off?: string): void {
  for (const lit of off ? [false, true] : [true]) {
    c.beginPath(); let p = x; for (const q of s) { if (q === '.') { if (lit) c.rect(p - 0.115 * h, y - 0.13 * h, 0.12 * h, 0.13 * h); p += POINT * h; continue; } const m = LIT[q] ?? 0; for (let i = 0; i < 7; i++) if (((m >> i) & 1) === (lit ? 1 : 0)) bar(c, i, p, y, h); p += STEP * h; }
    c.fillStyle = lit ? on : off!; c.fill();
  }
}
