import type { GameContext } from '../core/types.ts';
import type { Landmark } from '../play/directions.ts';
import { called } from './called.ts';
import type { Place } from './content.ts';
import { group } from './content.ts';
import { clamp, h, turn } from './dom.ts';
import type { Atlas, Building } from './geo.ts';
import { distanceTo } from './geo.ts';
import type { Text } from './host.ts';
import { dist, getLang, pick, t } from './i18n.ts';
import { icon, setIcon, type IconName } from './icons.ts';
import { kbd } from './keycaps.ts';
import type { Lens, Seen } from './lens.ts';
import { press, type Eyes } from './press.ts';
import { plain, short } from './where.ts';

/** Something with a name that can be seen: a described place, or any other building that has one on the map. */
interface Thing { id: string; place: Place | null; name: Text; rank: number; own: readonly Building[]; /** World units. */ x: number; z: number; /** Height of its roof and of its ground. */ top: number; base: number; r: number }
interface Label { el: HTMLElement; text: HTMLElement; name: HTMLElement; far: HTMLElement; stem: HTMLElement; of: Thing | null; /** Foot of the stem in the world, sliding to where the building shows best. */ x: number; z: number; tx: number; tz: number; /** On the screen now. */ sx: number; sy: number; /** So far down the wall because the round map is in the way, as it should be and as it is. */ goal: number; down: number; w: number; h: number; want: number; lift: number; flip: boolean; on: boolean; dim: boolean; put: boolean; d: number; seen: number }
/** How far away a name may be, by how well known the place is: other buildings, then importance 3, 2, 1. */
const REACH = [190, 330, 480, 720], NEARER = [1.7, 1.05, 0.8, 0.55], POOL = 16;
const flag = (el: Element, c: string, on: boolean) => { if (el.classList.contains(c) !== on) el.classList.toggle(c, on); };

/**
 * "What is that?" While N is held, names stand over the buildings like those in a drawn mountain panorama: a thin line from the roof up to the name and its
 * distance, near ones first, none across another. What stands behind something else is fainter, with a broken line. The one looked at tells more in one sentence.
 * Written each frame: three transforms per name, only while names are shown. Choosing and stacking happen twelve times a second, one ray a frame looks for walls.
 */
export class Names {
  readonly el: HTMLElement; /** With thumbs a name is touched to read more, and fewer of them have room. */ touch = false; /** Where other things stand on the screen (round map, line under it); no name comes there. */ taken: { left: number; top: number; right: number; bottom: number }[] = []; /** Called when the names are about to show. */ onShow: () => void = () => undefined; /** Where the card about one of them stands, however many lines it has. */ private low = { left: 0, top: 1e9, right: 0, bottom: 0 }; private was = false; private things: Thing[] = []; private pool: Label[] = []; private o: Seen = { x: 0, y: 0, depth: 0 }; private held = false; private always = false; /** Size of the letters when the names were measured. */ private em = 0; private left = 0; private since = 0; private slow = 0; private ray = 0; private show = false; /** What the notch of a phone takes at the left and at the right, read for this width of the screen. */ private notch = { l: 0, r: 0, w: 0 }; private fine = document.createElement('canvas').getContext('2d')!;
  private card: HTMLElement; private cName = h('b'); private cKind = icon('pin'); private cLine = h('p'); private cActs = h('p', { class: 'nc-acts' }); /** The one in the middle of the view. */ focus: Place | null = null; private cT = 0; private cards = '';
  constructor(private ctx: GameContext, atlas: Atlas, marks: readonly Landmark[], private lens: Lens, private on: { open(id: string): void; eyes: Eyes }) {
    const box = h('div', { class: 'nm-box' }); for (let i = 0; i < POOL; i++) { const name = h('b'), far = h('small'), text = h('div', { class: 'nm-t' }, name, far), stem = h('i', { class: 'nm-stem' }), el = h('div', { class: 'nm' }, stem, h('i', { class: 'nm-dot' }), text), l: Label = { el, text, name, far, stem, of: null, x: 0, z: 0, tx: 0, tz: 0, sx: 0, sy: 0, goal: 0, down: 0, w: 0, h: 0, want: 0, lift: 0, flip: false, on: false, dim: false, put: false, d: 0, seen: 0 }; press(text, { tap: () => { if (l.of?.place) this.on.open(l.of.place.id); } }, on.eyes); this.pool.push(l); box.append(el); }
    this.card = h('div', { class: 'nm-card' }, this.cKind, h('div', null, this.cName, this.cLine, this.cActs)); this.el = h('div', { class: 'names', 'aria-hidden': 'true' }, h('div', { class: 'nm-veil' }), box, this.card);
    const ground = (x: number, y: number) => ctx.world.groundHeight(x, -y), add = (id: string, place: Place | null, name: Text, rank: number, own: readonly Building[], x: number, y: number) => { const b = own[0], tall = b ? Math.max(...own.map((q) => q.h)) : 3.5, r = own.length ? Math.max(...own.flatMap((q) => q.ring.map(([u, v]) => Math.hypot(u - x, v - y)))) : 3; this.things.push({ id, place, name, rank, own, x, z: -y, top: ground(x, y) + tall, base: ground(x, y), r }); };
    for (const p of atlas.ranked) { const own = atlas.parts.get(p.id) ?? [], [x, y] = atlas.middle(p); if (own.length && own[0].place !== p) continue; add(p.id, p, short(p), p.weight, own.filter((b) => b.place === p), x, y); }
    const said = new Map(marks.map((m) => [m.id, m.name])); for (const b of atlas.named) if (!b.place) { const n = said.get(b.id); add(b.id, null, n ? plain(n) : called(b.name), 0, [b], b.cx, b.cy); }
  }
  get shown(): boolean { return this.show; }
  /** Somebody wants to know just now; otherwise they are only always there. */
  get asked(): boolean { return this.show && (this.held || this.left > 0); }
  /** The key went down or up. A short tap keeps the names for a few seconds, so that nobody has to know that it wants to be held. */
  hold(on: boolean): void { if (on) { this.held = true; this.since = performance.now(); this.left = 0; } else if (this.held) { this.held = false; this.left = performance.now() - this.since < 280 ? 4 : 0; } this.slow = 0; }
  /** From a long press: for a while. */
  peek(seconds: number): void { this.left = seconds; this.slow = 0; }
  hide(): void { this.held = false; this.left = 0; }
  set permanent(on: boolean) { this.always = on; }
  language(): void { for (const l of this.pool) this.drop(l); this.slow = 0; this.cards = ''; }

  update(dt: number, rem: number, off: boolean, reduced: boolean): void {
    if (rem !== this.em) { this.em = rem; this.language(); } if (this.left > 0) this.left -= dt; const asked = (this.held || this.left > 0) && !off, on = asked || (this.always && !off); if (on !== this.show) { this.show = on; this.notch.w = 0; if (on) this.onShow(); flag(this.el, 'on', on); if (!on) { for (const l of this.pool) if (l.on) { l.on = false; flag(l.el, 'on', false); } this.focus = null; flag(this.card, 'on', false); } this.slow = 0; } flag(this.el, 'asked', asked); if (asked !== this.was) { this.was = asked; const r = this.card.getBoundingClientRect(), H = this.lens.h; this.low = asked && !this.touch ? { left: r.left - 8, right: r.right + 8, top: Math.min(r.top - 6, r.bottom - 8.6 * rem), bottom: H } : { left: 0, top: 1e9, right: 0, bottom: 0 }; } if (!on) return;
    if (this.notch.w !== this.lens.w) { const s = getComputedStyle(this.el); this.notch = { l: parseFloat(s.paddingLeft) || 0, r: parseFloat(s.paddingRight) || 0, w: this.lens.w }; }
    this.slow -= dt; if (this.slow <= 0) { this.slow = 0.08; this.choose(asked, rem); this.stack(rem); if (asked) this.look(rem); else if (this.focus) { this.focus = null; flag(this.card, 'on', false); } }
    const e = reduced ? 1 : 1 - Math.exp(-dt * 9), g = reduced ? 1 : 1 - Math.exp(-dt * 6);
    for (const l of this.pool) {
      if (!l.of) continue; l.down += (l.goal - l.down) * e; if (!this.project(l, rem)) { if (l.on) { l.on = false; flag(l.el, 'on', false); } continue; } l.x += (l.tx - l.x) * g; l.z += (l.tz - l.z) * g; if (l.on !== l.put) { l.on = l.put; flag(l.el, 'on', l.on); } if (!l.on) { l.lift = 0; continue; }
      l.lift += (l.want - l.lift) * e; l.el.style.transform = `translate3d(${l.sx.toFixed(1)}px,${l.sy.toFixed(1)}px,0)`; l.stem.style.transform = `scaleY(${l.lift.toFixed(1)})`; l.text.style.transform = `translate(${(this.edge(l, rem) - l.sx + (l.flip ? l.w : 0)).toFixed(1)}px,${(-l.lift).toFixed(1)}px)${l.flip ? ' translateX(-100%)' : ''}`;
    }
    this.see();
  }
  /** Where the foot of the stem is on the screen. Roofs above the picture or behind the round map are named on their walls, as far down as there is a wall. */
  private project(l: Label, rem: number): boolean {
    const L = this.lens, o = this.o, th = l.of!; if (!L.at(l.x, th.top, l.z, o)) return false; l.sx = o.x; if (o.x < -20 || o.x > L.w + 20) return false; const roof = Math.max(o.y, 11 * rem), x0 = this.edge(l, rem), x1 = x0 + l.w, room = 1.25 * rem + l.h + 4; let low = roof;
    for (const k of this.taken) if (k.top < L.h * 0.35 && x0 < k.right && x1 > k.left) low = Math.max(low, k.bottom + room); l.goal = 0; if (low > roof && L.at(l.x, th.base, l.z, o)) l.goal = Math.max(0, Math.min(low, o.y - rem) - roof); if (!l.on) l.down = l.goal; l.sy = roof + l.down; return l.sy < L.h - 6 * rem;
  }
  /** Left end of a name; it never comes closer than a finger's breadth to the edge of the screen, nor under the notch. */
  private edge(l: Label, rem: number): number { const n = this.notch, a = 1.1 * rem, b = 0.4 * rem; return clamp(l.flip ? l.sx - l.w : l.sx, Math.max(a, n.l + b), this.lens.w - Math.max(a, n.r + b) - l.w); }
  private drop(l: Label): void { l.of = null; l.put = false; if (l.on) { l.on = false; flag(l.el, 'on', false); } }

  private choose(asked: boolean, rem: number): void {
    const L = this.lens, p = this.ctx.player.position, lim = L.half + 1.5, c: { t: Thing; s: number; d: number; a: number }[] = [], have = new Map(this.pool.filter((l) => l.of).map((l) => [l.of!, l]));
    for (const th of this.things) {
      const dx = th.x - L.x, dz = th.z - L.z, m = Math.hypot(dx, dz), far = Math.max(0, m - th.r); if (far > (asked ? REACH[th.rank] : REACH[th.rank] * 0.42)) continue; if (!asked && !th.place) continue; const a = turn((Math.atan2(dx, -dz) * 180) / Math.PI - L.heading), wide = m > th.r ? (Math.asin(th.r / m) * 180) / Math.PI : 180; if (Math.abs(a) - wide > lim) continue;
      const d = th.own.length ? Math.min(...th.own.map((b) => distanceTo(b.ring, p.x, -p.z))) : Math.hypot(th.x - p.x, th.z - p.z); c.push({ t: th, a, d, s: (d + 25) * NEARER[th.rank] * (have.has(th) ? 0.86 : 1) });
    }
    c.sort((a, b) => a.s - b.s); c.length = Math.min(c.length, (asked ? POOL : 7) >> (this.touch ? 1 : 0)); const keep = new Set(c.map((q) => q.t)); for (const l of this.pool) if (l.of && !keep.has(l.of)) this.drop(l);
    for (const q of c) {
      let l = have.get(q.t); if (!l || l.of !== q.t) { l = this.pool.find((x) => !x.of); if (!l) break; this.take(l, q.t, rem); } if (l.d !== q.d) { l.d = q.d; const s = q.d < 4 ? '' : dist(q.d); if (l.far.textContent !== s) l.far.textContent = s; }
      this.anchor(l, q.a, lim); if (!l.seen) { l.x = l.tx; l.z = l.tz; l.seen = 1; }
    }
  }
  private take(l: Label, th: Thing, rem: number): void { l.of = th; l.lift = 0; l.want = 0; l.seen = 0; l.d = -1; l.put = false; l.on = false; const name = pick(th.name), size = [1.02, 1.2, 1.36, 1.6][th.rank] * rem, zh = getLang() === 'zh'; l.name.textContent = name; l.el.className = `nm r${th.rank}`; this.fine.font = th.rank ? `400 ${size}px ${zh ? '"Crimson Pro CN","Campus Song"' : '"Crimson Pro"'},serif` : `600 ${0.95 * rem}px "Open Sans",sans-serif`; l.w = this.fine.measureText(name).width + 4.6 * rem; l.h = this.touch ? Math.max(40, size * 1.32) : size * 1.32; l.dim = false; l.flip = false; }
  /** A house that fills the view is named where most of it shows, not at its middle somewhere outside. */
  private anchor(l: Label, a: number, lim: number): void {
    const th = l.of!; l.tx = th.x; l.tz = th.z; if (Math.abs(a) < lim * 0.86 || !th.own.length) return; const L = this.lens; let best = 1e9;
    for (const b of th.own) for (let i = 0, j = b.ring.length - 1; i < b.ring.length; j = i++) for (const k of [0, 0.5]) { const x = b.ring[j][0] + (b.ring[i][0] - b.ring[j][0]) * k, z = -(b.ring[j][1] + (b.ring[i][1] - b.ring[j][1]) * k), v = turn((Math.atan2(x - L.x, L.z - z) * 180) / Math.PI - L.heading), s = Math.abs(v - Math.sign(a) * lim * 0.6) + (Math.abs(v) > lim * 0.86 ? 60 : 0) + Math.hypot(x - L.x, z - L.z) * 0.05; if (s < best) { best = s; l.tx = x; l.tz = z; } }
  }
  /** Near ones first; each takes the lowest step at which it touches no other name and no line runs through a name. */
  private stack(rem: number): void {
    const L = this.lens, taken = [...this.taken, this.low], list = this.pool.filter((l) => l.of && this.project(l, rem)).sort((a, b) => a.d - b.d), done: Label[] = [], top = 6.6 * rem, step = 0.72 * rem, gap = 0.35 * rem;
    for (const l of list) {
      const right = L.w - this.notch.r; l.flip = l.sx + l.w > right - 1.2 * rem ? true : l.flip && l.sx + l.w > right - 5 * rem; const x0 = this.edge(l, rem), x1 = x0 + l.w, first = 1.25 * rem; let ok = -1; const free = (up: number): boolean => {
        const y1 = l.sy - up, y0 = y1 - l.h; if (y0 < top) return false; for (const k of taken) if (x0 < k.right && x1 > k.left && y0 < k.bottom && y1 > k.top) return false; for (const q of done) { const b1 = q.sy - q.want, b0 = b1 - q.h, a0 = this.edge(q, rem), a1 = a0 + q.w; if (x0 < a1 + gap && x1 > a0 - gap && y0 < b1 + 2 && y1 > b0 - 2) return false; if (l.sx > a0 - gap && l.sx < a1 + gap && y1 < b1 && l.sy > b0) return false; if (q.sx > x0 - gap && q.sx < x1 + gap && b1 < y1 && q.sy > y0) return false; } return true;
      };
      if (l.put && free(l.want)) { let k = l.want; for (let u = first; u < l.want - 2.4 * step; u += step) if (free(u)) { k = u; break; } ok = k; } else for (let u = first; u < L.h; u += step) { if (l.sy - u - l.h < top) break; if (free(u)) { ok = u; break; } }
      l.put = ok >= 0; if (l.put) { l.want = ok; done.push(l); flag(l.el, 'flip', l.flip); }
    }
    for (const l of this.pool) if (l.of && !list.includes(l)) l.put = false;
  }
  /** The name nearest to the middle of the view says a little more. */
  private look(rem: number): void {
    if (this.touch) return; let best: Label | null = null, low = 9 * rem; for (const l of this.pool) if (l.of?.place && l.put && !l.dim) { const mid = l.sx + (l.flip ? -l.w / 2 : l.w / 2) * 0.35, d = Math.abs(mid - this.lens.w / 2) + l.d * 0.04 - (l.of.place === this.focus ? 2 * rem : 0); if (d < low) { low = d; best = l; } }
    const p = best?.of?.place ?? null; for (const l of this.pool) flag(l.el, 'hot', l === best); if (p !== this.focus) { this.focus = p; this.cT = p ? 2 : 0; } if (!p) { flag(this.card, 'on', false); return; } if (this.cT > 0 && --this.cT > 0) return;
    if (this.cards !== p.id + getLang()) { this.cards = p.id + getLang(); const g = group(p.category); setIcon(this.cKind, (g === 'other' ? 'pin' : g) as IconName); this.cName.textContent = pick(p.name); this.cLine.textContent = pick(p.summary); this.cActs.replaceChildren(h('span', null, kbd('E'), t('map.read')), h('span', null, kbd('G'), t('map.guide'))); } flag(this.card, 'on', true);
  }
  /** One ray a frame: does another house stand in between? */
  private see(): void {
    const l = this.pool[(this.ray = (this.ray + 1) % POOL)]; if (!l.of || !l.on) return; const c = this.ctx.camera.position, o = c.clone(), v = c.clone().set(l.x - c.x, l.of.top - 0.6 - c.y, l.z - c.z), len = v.length(); if (len < 3) return; const hit = this.ctx.world.raycast(o, v.multiplyScalar(1 / len), len - 1); let dim = !!hit; if (hit && l.of.own.some((b) => distanceTo(b.ring, hit.point.x, -hit.point.z) < 3)) dim = false; if (dim !== l.dim) { l.dim = dim; flag(l.el, 'dim', dim); }
  }
}
