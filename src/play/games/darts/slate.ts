import * as THREE from 'three';
import { ease, hump } from './flow.ts';

/** The figures as somebody writes them who keeps the score: strokes in a box 1 wide and 1.7 high, x, y, x, y … from the upper left corner. */
type Stroke = readonly number[];
const FIGURES: readonly (readonly Stroke[])[] = [
  [[0.62, 0.08, 0.2, 0.2, 0.06, 0.8, 0.2, 1.5, 0.55, 1.64, 0.86, 1.3, 0.92, 0.7, 0.78, 0.2, 0.5, 0.06]], [[0.22, 0.42, 0.56, 0.06, 0.5, 0.8, 0.46, 1.66]], [[0.1, 0.42, 0.34, 0.08, 0.74, 0.12, 0.82, 0.5, 0.5, 1.05, 0.06, 1.6, 0.5, 1.54, 0.94, 1.6]], [[0.12, 0.26, 0.5, 0.05, 0.84, 0.3, 0.72, 0.66, 0.4, 0.78, 0.82, 0.96, 0.86, 1.36, 0.5, 1.64, 0.08, 1.46]],
  [[0.6, 0.05, 0.3, 0.7, 0.06, 1.1, 0.5, 1.08, 0.96, 1.04], [0.7, 0.66, 0.66, 1.2, 0.64, 1.68]], [[0.26, 0.1, 0.2, 0.44, 0.14, 0.78, 0.54, 0.66, 0.88, 0.96, 0.82, 1.42, 0.46, 1.66, 0.06, 1.48], [0.24, 0.1, 0.56, 0.1, 0.9, 0.06]], [[0.74, 0.08, 0.36, 0.46, 0.12, 1.0, 0.16, 1.48, 0.5, 1.66, 0.84, 1.42, 0.82, 1.02, 0.5, 0.86, 0.18, 1.1]], [[0.06, 0.14, 0.5, 0.12, 0.92, 0.08, 0.66, 0.7, 0.42, 1.66], [0.26, 0.86, 0.5, 0.84, 0.74, 0.8]],
  [[0.72, 0.22, 0.4, 0.08, 0.18, 0.36, 0.44, 0.74, 0.78, 1.06, 0.8, 1.46, 0.46, 1.66, 0.12, 1.42, 0.26, 1.04, 0.6, 0.72, 0.8, 0.42, 0.72, 0.2]], [[0.8, 0.34, 0.5, 0.08, 0.18, 0.34, 0.22, 0.74, 0.54, 0.84, 0.8, 0.5, 0.8, 0.34, 0.74, 1.0, 0.6, 1.66]],
];
const STAR: Stroke = [0.5, 0, 0.79, 0.95, 0, 0.36, 1, 0.36, 0.21, 0.95, 0.5, 0];
/** The letters of the two words that stand there from the beginning, in the same box. */
const LETTERS: Readonly<Record<string, readonly Stroke[]>> = {
  D: [[0.1, 0.06, 0.12, 0.9, 0.1, 1.64], [0.1, 0.06, 0.55, 0.1, 0.92, 0.5, 0.94, 1.15, 0.6, 1.58, 0.1, 1.64]], A: [[0.04, 1.66, 0.3, 0.8, 0.5, 0.05, 0.72, 0.85, 0.96, 1.66], [0.22, 1.1, 0.8, 1.08]], R: [[0.1, 1.66, 0.1, 0.85, 0.12, 0.06, 0.6, 0.06, 0.9, 0.3, 0.8, 0.66, 0.5, 0.84, 0.12, 0.88], [0.45, 0.88, 0.7, 1.25, 0.96, 1.66]], T: [[0.04, 0.1, 0.5, 0.08, 0.96, 0.06], [0.5, 0.08, 0.49, 0.9, 0.5, 1.66]],
  S: [[0.88, 0.26, 0.55, 0.05, 0.18, 0.2, 0.16, 0.56, 0.5, 0.8, 0.84, 1.06, 0.86, 1.44, 0.5, 1.66, 0.1, 1.46]], B: [[0.12, 0.06, 0.12, 0.85, 0.12, 1.64], [0.12, 0.06, 0.6, 0.08, 0.84, 0.36, 0.6, 0.72, 0.14, 0.8], [0.14, 0.8, 0.7, 0.86, 0.94, 1.22, 0.66, 1.58, 0.12, 1.64]], E: [[0.88, 0.08, 0.14, 0.08, 0.12, 0.85, 0.12, 1.64, 0.9, 1.6], [0.14, 0.82, 0.7, 0.8]],
};
/** The slate in the frame of its door, metres and units of the drawing. */
type Colour = readonly [number, number, number];
export const SLATE = { wide: 0.27, high: 0.6755, middle: 1.79, aside: 0.185 } as const; const U = 128, V = 320, WHITE: Colour = [240, 239, 232], WIPED: Colour = [233, 232, 226], STARRY: Colour = [242, 213, 140], COLOURS: readonly Colour[] = [[143, 180, 242], [242, 154, 140]];
/** A line that is still to be drawn: points in units of the drawing, and how long it is; when the chalk passes each of its evenly spaced places, seconds, as soon as a hand draws it. */
interface Line { p: number[]; thick: number; colour: Colour; long: number; when?: Float32Array }
const TMP: [number, number] = [0, 0];
/** A hand that writes, in units of the drawing: never faster than this; so fast where the line bends about a radius of one unit, and with the third root of the radius elsewhere, as every hand does it; and so quickly it comes from rest and to rest. */
const PACE = { most: 270, bend: 76, start: 3000 } as const; /** So far before the slate the chalk waits for the first line, metres; and so high it is lifted between two of them. */ const HOVER = 0.05, LIFT = 0.016;

/**
 * Chalk on the slate of a door. Lines are laid down in crumbs, at once or bit by bit, so that a hand can lead the chalk: `pen` says where it is just now.
 * The crumbs are worked into the dots of the picture right here and not by a canvas of the page: fetching one of those took the graphics card a whole millisecond in every frame in which somebody wrote.
 */
export class Slate {
  readonly map: THREE.DataTexture; private dots: Uint8Array; private wide: number; private high: number; private seed = 7; private todo: Line[] = []; private done = 0; private air = 0; private gone = 0; private off = 0; private last: [number, number] = [64, 120];
  /** Where the chalk is, in the frame of the door; and whether it touches. */ readonly pen = new THREE.Vector3(); down = false; /** The middle of the last number, in the same frame. */ readonly middle = new THREE.Vector3();
  constructor(private k: number, private side: 1 | -1) { const w = (this.wide = U * k), h = (this.high = V * k), t = (this.map = new THREE.DataTexture((this.dots = new Uint8Array(w * h * 4)), w, h)); t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; this.wipe(); }
  private chance(): number { this.seed = (this.seed * 16807) % 2147483647; return this.seed / 2147483647; }
  /** Clean, but for what a sponge leaves behind. */
  wipe(): void { const { dots: d, k } = this; this.todo.length = 0; this.done = this.air = this.gone = 0; this.down = false; this.seed = 7; for (let i = 0; i < d.length; i += 4) { d[i] = WHITE[0]; d[i + 1] = WHITE[1]; d[i + 2] = WHITE[2]; d[i + 3] = 0; } for (let i = 0; i < 30; i++) { const a = 0.01 + 0.016 * this.chance(), w = 30 + 70 * this.chance(), x = this.chance() * 60, y = this.chance() * (V - 10); this.dab(x * k, y * k, w * k, (5 + 12 * this.chance()) * k, WIPED, a); } this.map.needsUpdate = true; }
  /** One crumb, or one wipe of the sponge: a small rectangle over what is there already, counted in dots from the upper left corner. */
  private dab(x: number, y: number, w: number, h: number, c: Colour, a: number): void {
    const { dots: d, wide, high } = this, x1 = Math.min(wide, x + w), y1 = Math.min(high, y + h), x0 = Math.max(0, x), y0 = Math.max(0, y); for (let j = Math.floor(y0); j < y1; j++) {
      const v = a * (Math.min(j + 1, y1) - Math.max(j, y0)); for (let i = Math.floor(x0); i < x1; i++) { const s = v * (Math.min(i + 1, x1) - Math.max(i, x0)), o = ((high - 1 - j) * wide + i) * 4, z = s + (d[o + 3] / 255) * (1 - s); if (z <= 0) continue; const q = s / z; for (let n = 0; n < 3; n++) d[o + n] = d[o + n] + (c[n] - d[o + n]) * q + 0.5; d[o + 3] = z * 255 + 0.5; }
    }
  }

  private add(p: number[], thick = 3.2, colour = WHITE): void { let long = 0; for (let i = 2; i < p.length; i += 2) long += Math.hypot(p[i] - p[i - 2], p[i + 1] - p[i - 1]); this.todo.push({ p, thick, colour, long: Math.max(1, long) }); }
  /** A number whose middle is at x, its upper edge at y; each figure so wide and high. */
  private number(v: number, x: number, y: number, w: number, h: number, colour = WHITE, thick = 3.2): void { this.word(String(v), x, y, w, h, colour, thick); }
  private word(l: string, x: number, y: number, w: number, h: number, colour = WHITE, thick = 3.2): void { const step = w * 1.24; let at = x - (l.length * step - (step - w)) / 2; for (const ch of l) { const up = (this.chance() - 0.5) * 3; for (const s of LETTERS[ch] ?? FIGURES[+ch]) this.add(s.map((q, i) => (i % 2 ? y + up + (q / 1.7) * h : at + q * w)), thick, colour); at += step; } }
  /** A ring drawn by hand: it does not quite close where it began. */
  private ring(x: number, y: number, r: number, thick: number, colour = WHITE): void { const p: number[] = [], a = 5.2 + this.chance() * 0.6; for (let i = 0; i <= 13; i++) { const w = a + (i / 12.6) * Math.PI * 2, q = r * (1 + (this.chance() - 0.5) * 0.05); p.push(x + Math.cos(w) * q, y + Math.sin(w) * q); } this.add(p, thick, colour); }
  /** What is on it from the beginning. Up where nobody writes any more: what is played here, and a board with a dart in it that somebody has scribbled. Under it two columns, each headed by a feather in the colour of whose it is; the totals come below, before the breast of whoever writes them. */
  head(): void {
    this.word('DARTS', 64, 15, 16, 27, WHITE, 3); this.add([18, 51, 60, 49, 111, 52], 2); this.ring(56, 97, 34, 2.4); this.ring(56, 97, 22, 1.8, COLOURS[1]); this.ring(56, 97, 11, 1.8, COLOURS[0]); this.ring(56, 97, 3.4, 2.6, STARRY); for (let i = 0; i < 8; i++) { const w = ((i + 0.5) * Math.PI) / 4, c = Math.cos(w), s = Math.sin(w); this.add([56 + c * 12, 97 + s * 12, 56 + c * 33, 97 + s * 33], 1.3); }
    this.add([60, 93, 74, 84, 90, 73], 3); this.add([90, 73, 93, 61, 104, 53, 105, 62, 115, 66, 104, 74, 90, 73], 2.4, STARRY); this.add([91, 72, 107, 62], 1.8, STARRY);
    for (const i of [0, 1]) { const x = i ? 95 : 33, c = COLOURS[i], y = 167; this.add([x - 13, y, x - 2, y], 2.4); this.add([x - 2, y, x + 5, y - 9, x + 15, y - 9, x + 11, y, x + 15, y + 9, x + 5, y + 9, x - 2, y], 3, c); this.add([x, y, x + 11, y], 2.4, c); this.add([x + 4, y - 5, x + 11, y - 5], 2, c); this.add([x + 4, y + 5, x + 11, y + 5], 2, c); } this.add([8, 189, 60, 187, 120, 190], 2.4); this.add([64, 152, 65, 230, 63, 314], 2.2); this.flush();
  }
  /** The best he has done so far, on the other door. */
  best(v: number): void { this.word('BEST', 64, 72, 15, 25, WHITE, 2.8); this.add(STAR.map((q, i) => (i % 2 ? 111 + q * 36 : 45 + q * 38)), 2.8, STARRY); this.number(v, 64, 164, 25, 52, WHITE, 3.8); this.flush(); }
  /** The next total of one of the two: the one before is struck out. The lines wait until `step` or `flush` draws them. */
  jot(col: 0 | 1, row: number, v: number): void { const x = col ? 95 : 33, y = 200 + row * 42; if (row) this.add([x - 25, y - 42 + 21, x, y - 42 + 17, x + 25, y - 42 + 11], 2.4); this.number(v, x, y, 14.5, 31); this.place(x, y + 15.5, 0, this.middle); }
  get busy(): boolean { return this.todo.length > 0; }

  /** A point of a curve through all points of a line, `t` counted in them. */
  private on(p: readonly number[], t: number, out: [number, number]): [number, number] {
    const n = p.length / 2, i = Math.min(n - 2, Math.floor(t)), u = t - i, at = (j: number, o: number): number => p[Math.min(n - 1, Math.max(0, j)) * 2 + o]; if (n < 3) { out[0] = at(i, 0) + (at(i + 1, 0) - at(i, 0)) * u; out[1] = at(i, 1) + (at(i + 1, 1) - at(i, 1)) * u; return out; }
    for (let o = 0; o < 2; o++) { const a = at(i - 1, o), b = at(i, o), d = at(i + 1, o), e = at(i + 2, o); out[o] = b + 0.5 * u * (d - a + u * (2 * a - 5 * b + 4 * d - e + u * (3 * (b - d) + e - a))); } return out;
  }
  /** Crumbs from one share of a line to another one. */
  private crumbs(l: Line, from: number, to: number): void {
    const { k } = this, n = l.p.length / 2 - 1, m = Math.max(1, Math.ceil((to - from) * l.long * 1.6 * k)); for (let j = 0; j < m; j++) { const q = this.on(l.p, (from + ((to - from) * j) / m) * n * 0.99999, TMP); for (let g = 0; g < 2; g++) { const a = 0.22 + 0.6 * this.chance(), r = l.thick * (0.3 + 0.35 * this.chance()), x = q[0] + (this.chance() - 0.5) * l.thick - r / 2; this.dab(x * k, (q[1] + (this.chance() - 0.5) * l.thick - r / 2) * k, r * k, r * k, l.colour, a); } }
  }
  /** All that is still to be drawn, at once. */
  flush(): void { for (const l of this.todo) { this.crumbs(l, this.done, 1); this.done = 0; } this.todo.length = 0; this.air = this.gone = this.off = 0; this.down = false; this.map.needsUpdate = true; }
  /** When a hand is where on this line: it sets out from rest, slows down in every bend and comes to rest at the end. */
  private timing(l: Line): Float32Array {
    const n = l.p.length / 2 - 1, m = Math.max(14, n * 7), x = new Float32Array(m + 1), y = new Float32Array(m + 1), d = new Float32Array(m + 2), v = new Float32Array(m + 1), t = new Float32Array(m + 1), { most, bend, start } = PACE; for (let i = 0; i <= m; i++) { const q = this.on(l.p, (i / m) * n * 0.99999, TMP); x[i] = q[0]; y[i] = q[1]; if (i) d[i] = Math.hypot(x[i] - x[i - 1], y[i] - y[i - 1]) || 1e-4; }
    for (let i = 1; i < m; i++) { const a = x[i] - x[i - 1], b = y[i] - y[i - 1], e = x[i + 1] - x[i], f = y[i + 1] - y[i], turn = Math.abs(Math.atan2(a * f - b * e, a * e + b * f)); v[i] = Math.min(most, bend * Math.cbrt((d[i] + d[i + 1]) / 2 / Math.max(turn, 1e-3))); } v[0] = v[1]; v[m] = v[m - 1];
    for (let g = 0; g < 3; g++) { let was = v[0]; for (let i = 1; i < m; i++) { const now = v[i]; v[i] = (was + 2 * now + v[i + 1]) / 4; was = now; } } v[0] = v[m] = 0; for (let i = 1; i <= m; i++) v[i] = Math.min(v[i], Math.sqrt(v[i - 1] ** 2 + 2 * start * d[i])); for (let i = m - 1; i >= 0; i--) v[i] = Math.min(v[i], Math.sqrt(v[i + 1] ** 2 + 2 * start * d[i + 1]));
    for (let i = 1; i <= m; i++) t[i] = t[i - 1] + (2 * d[i]) / Math.max(4, v[i - 1] + v[i]); return t;
  }
  /** The chalk goes on. Between two lines it is lifted for a moment and carried over. When a new line has just begun: how many seconds it will take, otherwise 0. */
  step(dt: number): number {
    const l = this.todo[0]; if (!l) { this.down = false; return 0; } if (this.air < 1) {
      const x = l.p[0], y = l.p[1], [x0, y0] = this.last, d = Math.hypot(x - x0, y - y0), a = (this.air = Math.min(1, this.air + dt / (this.off ? 0.2 : Math.min(0.34, 0.13 + d / 330)))), u = ease(0, 1, a); this.point(x0 + (x - x0) * u, y0 + (y - y0) * u, this.off * (1 - u) + (this.off ? 0 : LIFT * hump(0, 1, a))); this.down = false; if (a < 1) return 0; this.off = this.gone = 0; l.when = this.timing(l); return l.when[l.when.length - 1];
    }
    const w = (l.when ??= this.timing(l)), m = w.length - 1; this.gone += dt; let i = Math.max(0, Math.min(m - 1, Math.floor(this.done * m))); while (i < m - 1 && w[i + 1] < this.gone) i++; const to = this.gone >= w[m] ? 1 : (i + Math.max(0, this.gone - w[i]) / (w[i + 1] - w[i])) / m;
    if (to > this.done) this.crumbs(l, this.done, to); this.done = Math.max(this.done, to); this.down = true; this.map.needsUpdate = true; const q = this.on(l.p, this.done * (l.p.length / 2 - 1) * 0.99999, TMP); this.point(q[0], q[1], 0); if (to >= 1) { this.last[0] = q[0]; this.last[1] = q[1]; this.todo.shift(); this.done = this.air = this.gone = 0; } return 0;
  }
  /** Where the chalk has to go first: a little before the slate. */
  get start(): THREE.Vector3 { const l = this.todo[0]; if (l) { this.last[0] = l.p[0]; this.last[1] = l.p[1]; this.off = HOVER; this.air = 0; this.point(l.p[0], l.p[1], HOVER); } return this.pen; }
  private point(u: number, v: number, off: number): void { this.place(u, v, off, this.pen); }
  /** A point of the drawing in the frame of the door; `off`: so far before the slate. */
  private place(u: number, v: number, off: number, out: THREE.Vector3): void { out.set(this.side * SLATE.aside - ((u - U / 2) / U) * SLATE.wide, SLATE.middle - ((v - V / 2) / V) * SLATE.high, 0.0068 - off); }
}
