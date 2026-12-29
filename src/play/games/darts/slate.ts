import * as THREE from 'three';

/** The figures as somebody writes them who keeps the score: strokes in a box 1 wide and 1.7 high, x, y, x, y … from the upper left corner. */
type Stroke = readonly number[];
const FIGURES: readonly (readonly Stroke[])[] = [
  [[0.62, 0.08, 0.2, 0.2, 0.06, 0.8, 0.2, 1.5, 0.55, 1.64, 0.86, 1.3, 0.92, 0.7, 0.78, 0.2, 0.5, 0.06]], [[0.22, 0.42, 0.56, 0.06, 0.5, 0.8, 0.46, 1.66]], [[0.1, 0.42, 0.34, 0.08, 0.74, 0.12, 0.82, 0.5, 0.5, 1.05, 0.06, 1.6, 0.5, 1.54, 0.94, 1.6]], [[0.12, 0.26, 0.5, 0.05, 0.84, 0.3, 0.72, 0.66, 0.4, 0.78, 0.82, 0.96, 0.86, 1.36, 0.5, 1.64, 0.08, 1.46]],
  [[0.6, 0.05, 0.3, 0.7, 0.06, 1.1, 0.5, 1.08, 0.96, 1.04], [0.7, 0.66, 0.66, 1.2, 0.64, 1.68]], [[0.26, 0.1, 0.2, 0.44, 0.14, 0.78, 0.54, 0.66, 0.88, 0.96, 0.82, 1.42, 0.46, 1.66, 0.06, 1.48], [0.24, 0.1, 0.56, 0.1, 0.9, 0.06]], [[0.74, 0.08, 0.36, 0.46, 0.12, 1.0, 0.16, 1.48, 0.5, 1.66, 0.84, 1.42, 0.82, 1.02, 0.5, 0.86, 0.18, 1.1]], [[0.06, 0.14, 0.5, 0.12, 0.92, 0.08, 0.66, 0.7, 0.42, 1.66], [0.26, 0.86, 0.5, 0.84, 0.74, 0.8]],
  [[0.72, 0.22, 0.4, 0.08, 0.18, 0.36, 0.44, 0.74, 0.78, 1.06, 0.8, 1.46, 0.46, 1.66, 0.12, 1.42, 0.26, 1.04, 0.6, 0.72, 0.8, 0.42, 0.72, 0.2]], [[0.8, 0.34, 0.5, 0.08, 0.18, 0.34, 0.22, 0.74, 0.54, 0.84, 0.8, 0.5, 0.8, 0.34, 0.74, 1.0, 0.6, 1.66]],
];
const STAR: Stroke = [0.5, 0, 0.79, 0.95, 0, 0.36, 1, 0.36, 0.21, 0.95, 0.5, 0];
/** The slate in the frame of its door, metres and units of the drawing. */
type Colour = readonly [number, number, number];
const WIDE = 0.27, HIGH = 0.57, U = 128, V = 270, WHITE: Colour = [240, 239, 232], WIPED: Colour = [233, 232, 226], STARRY: Colour = [242, 213, 140], COLOURS: readonly Colour[] = [[143, 180, 242], [242, 154, 140]];
/** A line that is still to be drawn: points in units of the drawing, and how long it is. */
interface Line { p: number[]; thick: number; colour: Colour; long: number }
const TMP: [number, number] = [0, 0];

/**
 * Chalk on the slate of a door. Lines are laid down in crumbs, at once or bit by bit, so that a hand can lead the chalk: `pen` says where it is just now.
 * The crumbs are worked into the dots of the picture right here and not by a canvas of the page: fetching one of those took the graphics card a whole millisecond in every frame in which somebody wrote.
 */
export class Slate {
  readonly map: THREE.DataTexture; private dots: Uint8Array; private wide: number; private high: number; private seed = 7; private todo: Line[] = []; private done = 0; private air = 0; private last: [number, number] = [64, 120];
  /** Where the chalk is, in the frame of the door; and whether it touches. */ readonly pen = new THREE.Vector3(); down = false;
  constructor(private k: number, private side: 1 | -1) { const w = (this.wide = U * k), h = (this.high = V * k), t = (this.map = new THREE.DataTexture((this.dots = new Uint8Array(w * h * 4)), w, h)); t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; this.wipe(); }
  private chance(): number { this.seed = (this.seed * 16807) % 2147483647; return this.seed / 2147483647; }
  /** Clean, but for what a sponge leaves behind. */
  wipe(): void { const { dots: d, k } = this; this.todo.length = 0; this.done = this.air = 0; this.down = false; this.seed = 7; for (let i = 0; i < d.length; i += 4) { d[i] = WHITE[0]; d[i + 1] = WHITE[1]; d[i + 2] = WHITE[2]; d[i + 3] = 0; } for (let i = 0; i < 26; i++) { const a = 0.01 + 0.016 * this.chance(), w = 30 + 70 * this.chance(), x = this.chance() * 60, y = this.chance() * 260; this.dab(x * k, y * k, w * k, (5 + 12 * this.chance()) * k, WIPED, a); } this.map.needsUpdate = true; }
  /** One crumb, or one wipe of the sponge: a small rectangle over what is there already, counted in dots from the upper left corner. */
  private dab(x: number, y: number, w: number, h: number, c: Colour, a: number): void {
    const { dots: d, wide, high } = this, x1 = Math.min(wide, x + w), y1 = Math.min(high, y + h), x0 = Math.max(0, x), y0 = Math.max(0, y); for (let j = Math.floor(y0); j < y1; j++) {
      const v = a * (Math.min(j + 1, y1) - Math.max(j, y0)); for (let i = Math.floor(x0); i < x1; i++) { const s = v * (Math.min(i + 1, x1) - Math.max(i, x0)), o = ((high - 1 - j) * wide + i) * 4, z = s + (d[o + 3] / 255) * (1 - s); if (z <= 0) continue; const q = s / z; for (let n = 0; n < 3; n++) d[o + n] = d[o + n] + (c[n] - d[o + n]) * q + 0.5; d[o + 3] = z * 255 + 0.5; }
    }
  }

  private add(p: number[], thick = 3.2, colour = WHITE): void { let long = 0; for (let i = 2; i < p.length; i += 2) long += Math.hypot(p[i] - p[i - 2], p[i + 1] - p[i - 1]); this.todo.push({ p, thick, colour, long: Math.max(1, long) }); }
  /** A number whose middle is at x, its upper edge at y; each figure so wide and high. */
  private number(v: number, x: number, y: number, w: number, h: number, colour = WHITE): void { const l = String(v), step = w * 1.24; let at = x - (l.length * step - (step - w)) / 2; for (const ch of l) { const up = (this.chance() - 0.5) * 3; for (const s of FIGURES[+ch]) this.add(s.map((q, i) => (i % 2 ? y + up + (q / 1.7) * h : at + q * w)), 3.2, colour); at += step; } }
  /** What is on it from the beginning: a dart that somebody has scribbled, and under it two columns, each headed by a feather in the colour of whose it is. The figures come below, where everybody can reach. */
  head(): void {
    this.add([24, 44, 48, 38, 72, 31], 2.4); this.add([72, 31, 78, 22, 92, 19, 88, 27, 96, 34, 81, 38, 72, 31], 2.4); this.add([75, 30, 91, 26], 2); this.add([24, 44, 14, 47], 1.6); this.add([34, 38, 36, 45], 1.8); this.add([40, 37, 42, 43], 1.8); this.add([20, 66, 62, 62, 108, 64], 2);
    for (const i of [0, 1]) { const x = i ? 95 : 33, c = COLOURS[i]; this.add([x - 13, 100, x - 2, 100], 2.4); this.add([x - 2, 100, x + 5, 91, x + 15, 91, x + 11, 100, x + 15, 109, x + 5, 109, x - 2, 100], 3, c); this.add([x, 100, x + 11, 100], 2.4, c); this.add([x + 4, 95, x + 11, 95], 2, c); this.add([x + 4, 105, x + 11, 105], 2, c); } this.add([8, 122, 60, 120, 120, 123], 2.4); this.add([64, 84, 65, 170, 63, 262], 2.2); this.flush();
  }
  /** The best he has done so far, on the other door. */
  best(v: number): void { this.add(STAR.map((q, i) => (i % 2 ? 60 + q * 40 : 43 + q * 42)), 2.8, STARRY); this.number(v, 64, 124, 25, 52); this.flush(); }
  /** The next total of one of the two: the one before is struck out. The lines wait until `step` or `flush` draws them. */
  jot(col: 0 | 1, row: number, v: number): void { const x = col ? 95 : 33, y = 132 + row * 44; if (row) this.add([x - 25, y - 44 + 21, x, y - 44 + 17, x + 25, y - 44 + 11], 2.4); this.number(v, x, y, 14.5, 31); }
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
  flush(): void { for (const l of this.todo) { this.crumbs(l, this.done, 1); this.done = 0; } this.todo.length = 0; this.air = 0; this.down = false; this.map.needsUpdate = true; }
  /** The chalk goes on. Between two lines it is lifted for a moment and carried over. Returns true when a new line has just begun. */
  step(dt: number): boolean {
    const l = this.todo[0]; if (!l) { this.down = false; return false; } if (this.air < 1) { const x = l.p[0], y = l.p[1], d = Math.hypot(x - this.last[0], y - this.last[1]); this.air = Math.min(1, this.air + dt / (0.07 + d / 420)); const u = this.air * this.air * (3 - 2 * this.air); this.point(this.last[0] + (x - this.last[0]) * u, this.last[1] + (y - this.last[1]) * u, 0.012 * Math.sin(Math.PI * this.air)); this.down = false; return this.air >= 1; }
    const to = Math.min(1, this.done + (dt * 128) / l.long); this.crumbs(l, this.done, to); this.done = to; this.down = true; this.map.needsUpdate = true; const q = this.on(l.p, to * (l.p.length / 2 - 1) * 0.99999, TMP); this.point(q[0], q[1], 0); if (to >= 1) { this.last[0] = q[0]; this.last[1] = q[1]; this.todo.shift(); this.done = this.air = 0; } return false;
  }
  /** Where the chalk has to go first. */
  get start(): THREE.Vector3 { const l = this.todo[0]; if (l) { this.last[0] = l.p[0]; this.last[1] = l.p[1]; this.point(l.p[0], l.p[1], 0.02); } return this.pen; }
  private point(u: number, v: number, off: number): void { this.pen.set(this.side * 0.185 - ((u - U / 2) / U) * WIDE, 1.8425 - ((v - V / 2) / V) * HIGH, 0.0068 - off); }
}
