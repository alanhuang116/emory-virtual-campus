import { clamp, h, quietly, s } from './dom.ts';
import { t } from './i18n.ts';
import { icon } from './icons.ts';
import { rem } from './sizes.ts';

/** What stands on the card. */
export interface Words { title: string; /** What the ground there is called, and how far it is on foot. */ name: string; far: string; go: string }

/** The question on the map: a pin where he would stand, and beside it whether he wants to be there. It goes along with the map and stays in the part of it that can be seen. */
export class There {
  readonly el = h('div', { class: 'there' }); private card: HTMLElement | null = null; private x = 0; private y = 0; private w = 0; private hgt = 0; private above = true; private at = ''; private asks = false; private tall = 0; private left = 0; private moved = false; private right = 0; private low = 0; private size = ''; private under: { el: HTMLElement; x0: number; y0: number; x1: number; y1: number; off: boolean }[] = [];
  /** `where`: a spot of the campus in pixels of the map; `room`: how much of the map can be seen; `still`: it is not on its way somewhere; `shift`: moves it so many pixels down; `around`: what else lies on the map, and gives way to the card. */
  constructor(private map: { where(x: number, y: number): [number, number]; room(): [number, number]; still(): boolean; shift(y: number): void; around(): HTMLElement[] }) {}
  get open(): boolean { return this.asks; }
  /** Campus metres. */
  ask(x: number, y: number, w: Words, go: () => void, no: () => void): void {
    const yes = h('button', { type: 'button', class: 'btn main', onclick: go }, icon('teleport'), h('span', null, w.go)); this.x = x; this.y = y; this.at = '';
    this.card = h('div', { class: 'th-card', role: 'group', 'aria-label': `${w.title} ${w.name} ${w.far}` }, h('div', { class: 'th-in' }, h('b', null, w.title), h('p', null, w.name, w.far && w.name ? ' · ' : '', h('span', { class: 'nb' }, w.far)), h('div', { class: 'th-acts' }, yes, h('button', { type: 'button', class: 'btn', onclick: no }, t('tele.no')))), h('i', { class: 'th-beak' }));
    this.el.replaceChildren(h('i', { class: 'th-ring' }), s('svg', { class: 'th-pin', viewBox: '0 0 32 44', 'aria-hidden': 'true' }, s('path', { d: 'M16 42.500C7 30 2.500 23.500 2.500 15.500a13.500 13.500 0 0 1 27 0c0 8-4.500 14.500-13.500 27Z' }), s('circle', { cx: 16, cy: 15.5, r: 5.5 })), this.card); this.asks = true; this.show(3.5); quietly(yes);
  }
  /** Nobody can stand there: says why, and goes away by itself. */
  refuse(x: number, y: number, why: string): void {
    this.x = x; this.y = y; this.asks = false; this.card = h('div', { class: 'th-card th-why', role: 'status' }, h('div', { class: 'th-in' }, why.match(/[^。.]+[。.]*/g)!.map((s) => h('span', null, s.trim()))), h('i', { class: 'th-beak' })); this.el.replaceChildren(s('svg', { class: 'th-no', viewBox: '0 0 32 32', 'aria-hidden': 'true' }, s('circle', { cx: 16, cy: 16, r: 11 }), s('path', { d: 'M8.500 23.500 23.500 8.500' })), this.card); this.show(1.5);
    this.left = window.setTimeout(() => { if (!this.asks) this.close(); }, 1600 + why.length * (/[\u4e00-\u9fff]/.test(why) ? 130 : 45));
  }
  private show(tall: number): void { clearTimeout(this.left); this.tall = tall; this.size = ''; this.above = true; this.follow(); }
  /** Again whenever the map has another size: the telephone turned in the middle of the question. */
  private measure(W: number, H: number): void {
    const c = this.card!, s = getComputedStyle(this.el), px = (v: string) => parseFloat(v) || 0; this.right = px(s.paddingRight); this.low = px(s.paddingBottom); /* the notch and the home bar */ this.free(); this.under = this.map.around().map((el) => ({ el, x0: el.offsetLeft, y0: el.offsetTop, x1: el.offsetLeft + el.offsetWidth, y1: el.offsetTop + el.offsetHeight, off: false }));
    c.classList.toggle('tight', H < 15 * rem()); /* a small phone shows little of the map */ c.style.maxWidth = ''; if (c.offsetWidth > W - this.right - 16) c.style.maxWidth = `${W - this.right - 16}px`; this.w = c.offsetWidth; this.hgt = c.offsetHeight; this.at = ''; this.moved = false;
  }
  /** Whatever had to give way is there again. */
  private free(): void { for (const u of this.under) if (u.off) u.el.classList.remove('aside'); this.under = []; }
  close(): void { this.asks = false; clearTimeout(this.left); this.free(); if (!this.card) return; this.card = null; this.el.replaceChildren(); }
  /** The map has moved. */
  follow(): void {
    if (!this.card) return; const [px, py] = this.map.where(this.x, this.y), all = this.map.room(), size = all.join(); if (size !== this.size) { this.size = size; this.measure(all[0], all[1]); } const W = all[0] - this.right, H = all[1] - this.low, r = rem(), { w, hgt } = this, tall = this.tall * r, low = (this.asks ? 0.9 : 1.5) * r, over = tall + hgt + 6 - py, under = py + low + hgt + 6 - H; if (this.above ? over > 0 && under < Math.max(0, over) : under > 0 && over < Math.max(0, under)) this.above = !this.above; const miss = Math.max(0, this.above ? over : under); if (miss && this.asks && !this.moved && this.map.still()) { this.moved = true; this.map.shift(this.above ? miss + 8 : -miss - 8); }
    const dx = clamp(px - w / 2, 8, Math.max(8, W - w - 8)) - px, at = `translate3d(${px.toFixed(1)}px,${py.toFixed(1)}px,0)|${dx.toFixed(1)}|${this.above}`; if (at === this.at) return; this.at = at; this.el.style.transform = at.split('|')[0]; const c = this.card, dy = clamp(this.above ? -tall - hgt : low, 6 - py, Math.max(6, H - 6 - hgt) - py); c.style.transform = `translate3d(${dx.toFixed(1)}px,${dy.toFixed(1)}px,0)`;
    const x0 = px + dx - 4, x1 = x0 + w + 8, y0 = py + Math.min(dy, -tall) - 4, y1 = py + Math.max(dy + hgt, low) + 4; for (const u of this.under) { const off = u.x0 < x1 && u.x1 > x0 && u.y0 < y1 && u.y1 > y0; if (off !== u.off) { u.off = off; u.el.classList.toggle('aside', off); } }
    c.classList.toggle('below', !this.above); c.style.setProperty('--beak', `${clamp(-dx, 1.2 * r, w - 1.2 * r).toFixed(1)}px`);
  }
}
