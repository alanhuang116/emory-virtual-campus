import { ask } from './ask.ts';
import type { Season } from '../core/types.ts';
import { brush } from './dom.ts';
import type { Atlas, Building, P2 } from './geo.ts';

/** Pictures of the shading on roofs and slopes, in three sizes: for the round map, for the big one on a small device, for the big one. */
export interface Shades { small: string; half: string; full: string }
type Picture = ImageBitmap | HTMLImageElement;
/** Unpacked, 1440 metres at two pixels each are 33 MB: such a picture is fetched when it is needed and let go of afterwards. */
async function picture(url: string): Promise<Picture | null> { try { if (typeof createImageBitmap === 'function') return await createImageBitmap(await ask(url, (r) => r.blob())); const i = new Image(); i.src = url; await i.decode(); return i; } catch { console.warn('map: no shading', url); return null; } }
const drop = (p: Picture | null): null => { if (p && 'close' in p) p.close(); return null; };
/** Seconds after which a closed map gives its pictures back. */
const REST = 30;

/** Centre in campus metres (y north) and pixels per metre. */
export interface View { x: number; y: number; scale: number }

/** Colours before the relief is multiplied in; level ground comes out at 92 %. */
const C = {
  land: '#eceee6', grass: '#dae6cb', wood: '#cbdbbb', golf: '#dce7ce', pitch: '#cbe0b8', track: '#dcb9a6', water: '#aecfe6', pool: '#a3d6ea', parking: '#e5e6e6', plaza: '#f7f6f3',
  road: '#ffffff', roadCase: '#b9bfc6', service: '#f8f8f7', serviceCase: '#cbd0d3', foot: '#ffffff', footCase: '#a9b4b0', steps: '#4a6592', rail: '#868c95', stream: '#9cc3de',
  known: '#9db4d8', named: '#d9dee8', home: '#e7e5df', outline: 'rgba(12,35,64,.42)', edge: '#002f6c', shadow: 'rgba(12,35,64,.24)',
};
/** Where the vector data ends, in campus metres. */
export const EXTENT = { x0: -827, y0: -686, x1: 1018, y1: 1245 };
const RELIEF = { x0: -620, y0: -480, x1: 820, y1: 960 };
const LEVEL = 0.92;
/** The bare paper beyond the survey. */
const PAPER = (a: number): string => `rgba(${[236, 238, 230].map((v) => Math.round(v * LEVEL)).join()},${a})`;
/** Shadow reach per metre of height, toward the south-east (light from the north-west). */
const SX = 0.42, SY = -0.42;
const CELL = 48;

function trace(p: Path2D, r: P2[], dx = 0, dy = 0): void { p.moveTo(r[0][0] + dx, r[0][1] + dy); for (let i = 1; i < r.length; i++) p.lineTo(r[i][0] + dx, r[i][1] + dy); p.closePath(); }
interface Drawn { b: Building; roof: Path2D; shadow: Path2D }
type Box = [x0: number, y0: number, x1: number, y1: number];
const EMPTY = (): Box => [1e9, 1e9, -1e9, -1e9], grow = (b: Box, p: readonly P2[], m = 0): Box => { for (const [x, y] of p) { if (x - m < b[0]) b[0] = x - m; if (y - m < b[1]) b[1] = y - m; if (x + m > b[2]) b[2] = x + m; if (y + m > b[3]) b[3] = y + m; } return b; };
/** Ways are kept in pieces of this size, so that the round map does not stroke the whole campus for the hundred metres it shows. */
const PIECE = 260;

/** Draws the campus from vector data. Everything is prepared once in metres; `draw` only sets a transform and fills. */
export class Cartographer {
  private areas: { kind: string; path: Path2D; box: Box }[] = []; private lines = new Map<string, { kind: string; w: number; path: Path2D; box: Box }>(); private tunnels = new Path2D(); private bridges: { w: number; path: Path2D; box: Box }[] = [];
  private houses: Drawn[] = []; private soft: Picture | null = null; private fine: Picture | null = null; private visit = 0; private rest = 0; private cells = new Map<number, number[]>(); private crown: Record<string, HTMLCanvasElement[]> = {}; private ends: HTMLCanvasElement[] | null = null;
  private far: HTMLCanvasElement | null = null; private farSeason: Season | null = null; private farJob = 0; /** The cover that is being made just now. */ private making: { season: Season; done: Promise<void> } | null = null; /** `fine` is the picture for small devices. */ private halved = false; /** Nobody waits for the cover yet. */ private gentle = false;

  /** `lean`: a small device, on which everything takes less room. */
  constructor(private atlas: Atlas, private files: Shades | null = null, private lean: () => boolean = () => false) {
    const order = ['wood', 'grass', 'parking', 'plaza', 'pitch', 'track', 'water', 'pool'];
    for (const k of order) for (const a of atlas.areas) if (a.kind === k) { const p = new Path2D(); trace(p, a.ring); for (const h of a.holes ?? []) trace(p, h); this.areas.push({ kind: k, path: p, box: grow(EMPTY(), a.ring) }); }
    for (const l of atlas.paths) {
      if (l.pts.length < 2) continue; const path = (): Path2D => { const p = new Path2D(); p.moveTo(l.pts[0][0], l.pts[0][1]); for (let i = 1; i < l.pts.length; i++) p.lineTo(l.pts[i][0], l.pts[i][1]); return p; };
      if (l.tunnel) { this.tunnels.addPath(path()); continue; } const w = Math.round(Math.max(1.4, l.w) * 2) / 2, own = grow(EMPTY(), l.pts), key = `${l.kind}|${w}|${Math.floor((own[0] + own[2]) / 2 / PIECE)}|${Math.floor((own[1] + own[3]) / 2 / PIECE)}`; let g = this.lines.get(key); if (!g) this.lines.set(key, (g = { kind: l.kind, w, path: new Path2D(), box: EMPTY() })); g.path.addPath(path()); grow(g.box, l.pts, w / 2 + 2);
      if (l.bridge && l.kind !== 'rail') this.bridges.push({ w: w + 1.4, path: path(), box: grow(EMPTY(), l.pts, w + 2) });
    }
    for (const b of atlas.buildings) {
      const roof = new Path2D(), shadow = new Path2D(); trace(roof, b.ring); for (const h of b.holes) trace(roof, h); const l = Math.min(b.h, 45), dx = SX * l, dy = SY * l; trace(shadow, b.ring, dx, dy);
      for (let i = 0, j = b.ring.length - 1; i < b.ring.length; j = i++) { const p = b.ring[j], q = b.ring[i], a = (q[0] - p[0]) * dy - (q[1] - p[1]) * dx; const v: P2[] = [p, q, [q[0] + dx, q[1] + dy], [p[0] + dx, p[1] + dy]]; if (a < 0) v.reverse(); trace(shadow, v); }
      this.houses.push({ b, roof, shadow });
    }
  }
  /** For the round map. */
  async shade(): Promise<void> { if (this.files && !this.soft) this.soft = await picture(this.files.small); }
  /**
   * The big map has opened: now come its finer shading and the tree cover as seen from far away. `drawn` after each of them. `sparing`: the shading for small devices will do, which takes a quarter of the memory and needs nothing of the third of a second for which a
   * telephone stands still while it makes the large one smaller. The one takes the place of the other.
   */
  async open(season: Season, drawn: () => void, sparing = this.lean()): Promise<void> {
    clearTimeout(this.rest); const me = ++this.visit; this.gentle = false; if (this.files && (!this.fine || this.halved !== sparing)) { const f = await picture(sparing ? this.files.half : this.files.full); if (me !== this.visit) { drop(f); return; } if (f || !this.fine) { drop(this.fine); this.fine = f; this.halved = sparing; } drawn(); } await this.prepareFar(season); if (me === this.visit) drawn();
  }
  /** All that beforehand, while he still walks about: sparingly, and the cover of the trees so slowly that the campus goes on as smoothly as before. */
  ahead(season: Season): void { void this.open(season, () => undefined, true); this.gentle = true; }
  /** It has closed. Whoever opens it again soon finds everything as it was. */
  close(): void { clearTimeout(this.rest); this.visit++; this.rest = window.setTimeout(() => { this.fine = drop(this.fine); this.forget(); }, REST * 1000); }
  private forget(): void { this.farJob++; this.making = null; if (this.far) this.far.width = this.far.height = 0; this.far = null; this.farSeason = null; }

  private index(): void {
    const t = this.atlas.trees; if (!t || this.cells.size) return;
    for (let i = 0; i < t.n; i++) { const k = (Math.floor(t.x[i] / CELL) + 512) * 1024 + Math.floor(-t.z[i] / CELL) + 512, l = this.cells.get(k); if (l) l.push(i); else this.cells.set(k, [i]); }
  }
  /** Strips in which the paper goes from full to nothing, for the left, right, lower and upper end of the survey (north is up, so the picture of the last two begins below). */
  private paper(): HTMLCanvasElement[] {
    if (!this.ends) this.ends = [[1, 0, 1], [1, 0, 0], [0, 1, 1], [0, 1, 0]].map(([w, hh, first]) => { const n = 128, [c, g] = brush(w ? n : 1, hh ? n : 1), r = g.createLinearGradient(0, 0, w * n, hh * n); for (const [at, a] of [[0, 1], [0.35, 0.72], [1, 0]]) r.addColorStop(first ? at : 1 - at, PAPER(a)); g.fillStyle = r; g.fillRect(0, 0, n, n); return c; }); return this.ends;
  }
  /** Four tints of deciduous crown and one evergreen for the season, drawn once as small soft discs lit from the north-west. */
  private crowns(season: Season): HTMLCanvasElement[] {
    if (this.crown[season]) return this.crown[season];
    const tint: Record<Season, [string, string][]> = {
      spring: [['#c0d99c', '#a3c483'], ['#cadda6', '#adc98a'], ['#b8d497', '#9abe7d'], ['#d3e0b4', '#b7cb95']], summer: [['#aecb95', '#8bae76'], ['#b7d19c', '#93b57d'], ['#a5c48c', '#81a56e'], ['#bdd4a4', '#9aba85']],
      autumn: [['#ead9ae', '#dac48f'], ['#e8cba4', '#d6b083'], ['#dcd6b0', '#c4bb8c'], ['#e3bf9f', '#cfa07c']], winter: [['#d5cfc4', '#b3a998'], ['#d9d3c9', '#b8ae9e'], ['#d0c9bd', '#aca292'], ['#dbd6cd', '#bdb4a6']],
    };
    const make = ([light, dark]: [string, string], alpha: number): HTMLCanvasElement => { const n = 48, [c, g] = brush(n), r = n / 2 - 1.5, grad = g.createRadialGradient(n * 0.38, n * 0.36, 1, n / 2, n / 2, r); grad.addColorStop(0, light); grad.addColorStop(0.7, light); grad.addColorStop(1, dark); g.globalAlpha = alpha; g.fillStyle = grad; g.beginPath(); g.arc(n / 2, n / 2, r, 0, 7); g.fill(); return c; };
    return (this.crown[season] = [...tint[season].map((t) => make(t, season === 'winter' ? 0.42 : 0.8)), make(season === 'winter' ? ['#a3ba94', '#7f9d79'] : ['#a2be92', '#7c9f76'], 0.88)]);
  }
  private trees(c: CanvasRenderingContext2D, x0: number, y0: number, x1: number, y1: number, season: Season, min: number, from = 0, budget = Infinity): number {
    const t = this.atlas.trees; if (!t) return -1; this.index(); const sp = this.crowns(season), u0 = Math.floor(x0 / CELL), u1 = Math.floor(x1 / CELL), v0 = Math.floor(y0 / CELL), v1 = Math.floor(y1 / CELL), nu = u1 - u0 + 1, total = nu * (v1 - v0 + 1), end = performance.now() + budget;
    for (let q = from; q < total; q++) {
      const l = this.cells.get((u0 + (q % nu) + 512) * 1024 + v1 - Math.floor(q / nu) + 512); if (!l) continue;
      for (const i of l) { const r = t.r[i]; if (r < min) continue; const s = r * 2.04; c.drawImage(t.evergreen[i] > 128 ? sp[4] : sp[(i * 7 + (i >> 3)) & 3], t.x[i] - r, t.z[i] - r, s, s); }
      if (budget !== Infinity && performance.now() > end) return q + 1;
    }
    return -1;
  }
  /** Crowns alone and crowns among lines, on two small canvases: what the trees of the big map will be drawn with (UISystem.rehearse). Smaller ones a browser would paint without the graphics card. */
  sample(season: Season): HTMLCanvasElement[] {
    return [0, 1].map((lines) => { const c = document.createElement('canvas'); c.width = c.height = 300; const g = c.getContext('2d')!; if (lines) { g.lineWidth = 3; g.beginPath(); g.moveTo(9, 9); g.bezierCurveTo(90, 20, 30, 90, 150, 170); g.stroke(); } this.crowns(season).forEach((s, i) => { g.drawImage(s, 40 * i, 30, 18, 18); g.drawImage(s, 40 * i + 0.4, 80.3, 17.3, 17.3); }); return c; });
  }
  /** The whole tree cover, built in idle slices; used when zoomed out. Resolves when done. */
  prepareFar(season: Season): Promise<void> {
    if (this.farSeason === season || !this.atlas.trees) return Promise.resolve(); if (this.making?.season === season) return this.making.done; /* it goes on, whoever has asked for it */ const job = ++this.farJob, k = this.lean() ? 0.42 : 0.62, B = [-1000, -900, 1300, 1450], c = document.createElement('canvas'); c.width = Math.round((B[2] - B[0]) * k); c.height = Math.round((B[3] - B[1]) * k);
    const g = c.getContext('2d')!; g.setTransform(k, 0, 0, k, -B[0] * k, B[3] * k); let at = 0;
    const done = new Promise<void>((ok) => { const step = () => { if (job !== this.farJob) return ok(); at = this.trees(g, B[0], B[1], B[2], B[3], season, 1.6, at, this.gentle ? 4 : 5); if (at < 0) { if (this.far) this.far.width = this.far.height = 0; this.far = c; this.farSeason = season; this.making = null; ok(); } else setTimeout(step, this.gentle ? 24 : 12); }; setTimeout(step, 0); }); this.making = { season, done }; return done;
  }

  /**
   * Paint `w`×`h` CSS pixels. `turned` leaves out what only reads right with north up. The context may already carry a device-pixel scale of `dpr`.
   */
  draw(c: CanvasRenderingContext2D, w: number, h: number, v: View, season: Season, dpr = 1, small = false): void {
    const s = v.scale, hw = w / 2 / s, hh = h / 2 / s, x0 = v.x - hw, x1 = v.x + hw, y0 = v.y - hh, y1 = v.y + hh, px = 1 / s;
    const up = () => c.setTransform(dpr * s, 0, 0, -dpr * s, dpr * (w / 2 - v.x * s), dpr * (h / 2 + v.y * s)), down = () => c.setTransform(dpr * s, 0, 0, dpr * s, dpr * (w / 2 - v.x * s), dpr * (h / 2 + v.y * s));
    const within = (b: Box) => b[2] > x0 && b[0] < x1 && b[3] > y0 && b[1] < y1, areas = this.areas.filter((a) => within(a.box)), lines = [...this.lines.values()].filter((l) => within(l.box));
    c.setTransform(dpr, 0, 0, dpr, 0, 0); c.globalCompositeOperation = 'source-over'; c.globalAlpha = 1; c.fillStyle = C.land; c.fillRect(0, 0, w, h); up(); c.lineJoin = c.lineCap = 'round';
    for (const a of areas) { c.fillStyle = (C as Record<string, string>)[a.kind] ?? C.grass; c.fill(a.path, 'evenodd'); if (a.kind === 'pitch' && s > 0.8) { c.strokeStyle = 'rgba(255,255,255,.8)'; c.lineWidth = Math.max(0.25, px); c.stroke(a.path); } }
    const each = (kinds: string[], f: (l: { kind: string; w: number; path: Path2D }) => void) => { for (const l of lines) if (kinds.includes(l.kind)) f(l); };
    each(['stream'], (l) => { c.strokeStyle = C.stream; c.lineWidth = Math.max(l.w, 1.6 * px); c.stroke(l.path); });
    // Tree cover, with clear water and playing fields kept free by drawing order.
    if (this.atlas.trees) { if (s < (small ? 0.8 : 1.05) && this.far) { down(); c.drawImage(this.far, -1000, -1450, 2300, 2350); } else if (s > 0.4 || !small) { down(); this.trees(c, x0 - 12, y0 - 12, x1 + 12, y1 + 12, season, small ? (s < 0.8 ? 2.6 : 1.8) : 1.2); } up(); }
    for (const a of areas) if (a.kind === 'water' || a.kind === 'pool') { c.fillStyle = (C as Record<string, string>)[a.kind]; c.fill(a.path, 'evenodd'); }
    // Ways: all casings first, then all fills, so that junctions join.
    const casing = (l: { w: number }, extra: number) => Math.max(l.w + extra, 2.2 * px) + 1.5 * px;
    each(['service'], (l) => { c.strokeStyle = C.serviceCase; c.lineWidth = casing(l, 0); c.stroke(l.path); }); each(['foot'], (l) => { c.strokeStyle = C.footCase; c.lineWidth = Math.max(l.w, 1.5 * px) + 1.3 * px; c.stroke(l.path); }); each(['road'], (l) => { c.strokeStyle = C.roadCase; c.lineWidth = casing(l, 0); c.stroke(l.path); });
    each(['service'], (l) => { c.strokeStyle = C.service; c.lineWidth = Math.max(l.w, 1.6 * px); c.stroke(l.path); }); each(['road'], (l) => { c.strokeStyle = C.road; c.lineWidth = Math.max(l.w, 2.2 * px); c.stroke(l.path); });
    each(['foot'], (l) => { c.strokeStyle = C.foot; c.lineWidth = Math.max(l.w, 1.5 * px); c.stroke(l.path); });
    for (const b of this.bridges) if (within(b.box)) { c.strokeStyle = 'rgba(72,86,107,.6)'; c.lineCap = 'butt'; c.lineWidth = Math.max(b.w, 2 * px) + 1.4 * px; c.stroke(b.path); c.strokeStyle = C.road; c.lineWidth = Math.max(b.w, 2 * px) - 0.6; c.stroke(b.path); c.lineCap = 'round'; }
    c.lineCap = 'butt'; each(['steps'], (l) => { c.strokeStyle = C.foot; c.lineWidth = Math.max(l.w, 2 * px) + px; c.stroke(l.path); c.strokeStyle = C.steps; const d = Math.max(0.42, 1.25 * px); c.setLineDash([d, d]); c.lineWidth = Math.max(l.w, 2.4 * px); c.stroke(l.path); c.setLineDash([]); });
    each(['rail'], (l) => { c.strokeStyle = C.rail; c.lineWidth = Math.max(0.5, 1.1 * px); c.stroke(l.path); const d = Math.max(1.2, 3 * px); c.setLineDash([d * 0.3, d]); c.lineWidth = Math.max(2.6, 4 * px); c.stroke(l.path); c.setLineDash([]); }); c.lineCap = 'round';
    if (s > 1.2) { c.setLineDash([3 * px, 3 * px]); c.strokeStyle = 'rgba(72,86,107,.6)'; c.lineWidth = px; c.stroke(this.tunnels); c.setLineDash([]); }
    // Buildings. Shadows are one flat tone, so they are united by clipping nothing and painting first.
    const seen = this.houses.filter((d) => d.b.box[2] + 20 > x0 && d.b.box[0] < x1 && d.b.box[3] > y0 && d.b.box[1] - 20 < y1);
    const sh = new Path2D(); for (const d of seen) sh.addPath(d.shadow); c.fillStyle = C.shadow; c.fill(sh, 'nonzero');
    for (const d of seen) { c.fillStyle = d.b.place ? C.known : d.b.name ? C.named : C.home; c.fill(d.roof, 'evenodd'); }
    // Measured relief over everything, then crisp outlines.
    c.globalCompositeOperation = 'multiply'; const grey = `rgb(${Math.round(LEVEL * 255)},${Math.round(LEVEL * 255)},${Math.round(LEVEL * 255)})`; c.fillStyle = grey; const R = RELIEF;
    const relief = small ? this.soft : this.fine ?? this.soft; if (relief) { const big = 1e5; c.beginPath(); c.rect(-big, R.y1, 2 * big, big); c.rect(-big, R.y0 - big, 2 * big, big); c.rect(-big, R.y0, big + R.x0, R.y1 - R.y0); c.rect(R.x1, R.y0, big, R.y1 - R.y0); c.fill(); down(); c.imageSmoothingQuality = 'high'; c.drawImage(relief, R.x0, -R.y1, R.x1 - R.x0, R.y1 - R.y0); c.imageSmoothingQuality = 'low'; up(); } else { c.fillRect(x0, y0, x1 - x0, y1 - y0); }
    c.globalCompositeOperation = 'source-over'; c.strokeStyle = C.outline; c.lineWidth = Math.min(0.5, 0.8 * px); if (s > 0.5) for (const d of seen) if (!d.b.place && (d.b.area > 120 || s > 1.4)) c.stroke(d.roof);
    // What one can read about has the blue edge.
    c.strokeStyle = C.edge; c.lineWidth = Math.min(1.1, Math.max(0.5, (small ? 1.5 : 1.35) * px)); for (const d of seen) if (d.b.place) c.stroke(d.roof);
    // The survey stops somewhere; let the paper take over softly instead of ending in a cut edge.
    const E = EXTENT, f = 170, big = 1e5, [left, right, low, high] = this.paper(), wide = x1 - x0 + 2, tall = y1 - y0 + 2; c.fillStyle = PAPER(1); // beyond its end full paper, laid a pixel over the soft edge so that no seam shows
    if (x0 < E.x0 + f) { c.drawImage(left, E.x0, y0 - 1, f, tall); c.fillRect(E.x0 - big, y0 - 1, big + px, tall); } if (x1 > E.x1 - f) { c.drawImage(right, E.x1 - f, y0 - 1, f, tall); c.fillRect(E.x1 - px, y0 - 1, big, tall); } if (y0 < E.y0 + f) { c.drawImage(low, x0 - 1, E.y0, wide, f); c.fillRect(x0 - 1, E.y0 - big, wide, big + px); } if (y1 > E.y1 - f) { c.drawImage(high, x0 - 1, E.y1 - f, wide, f); c.fillRect(x0 - 1, E.y1 - px, wide, big); }
    c.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  roofPath(b: Building): Path2D | null { return this.houses.find((d) => d.b === b)?.roof ?? null; }
}
