import ashlar from './ashlar.json';
import { brand } from './brand.ts';
import { h, roving, s, tx } from './dom.ts';
import type { AvatarOption } from './host.ts';
import { pick, t, type Key } from './i18n.ts';
import { icon } from './icons.ts';

/** Behind the start page while the campus is on its way: the drawing of a wall like the Quad's, and white and grey-pink Georgia marble laid into it block by block as the files arrive. Then it sinks and the campus stands there. */
export class Wall {
  readonly el: HTMLElement; private plan = h('canvas'); private c = h('canvas'); private img = new Image(); private ok = false; private shown = 0; private goal = 0; private raf = 0; private order: { b: number[]; at: number }[]; private last = 0; private drawn = false; private done: (() => void) | null = null; reduced = false;
  constructor(url: string) {
    this.el = h('div', { class: 'wall', 'aria-hidden': 'true' }, this.plan, this.c); const row = ashlar.blocks as number[][]; let r = 7; const rnd = () => (r = (r * 16807) % 2147483647) / 2147483647; this.order = row.map((b) => ({ b, at: -(b[1] + b[3]) + b[0] * 0.05 + rnd() * 34 })).sort((p, q) => p.at - q.at).map((q, i) => ({ b: q.b, at: i })); // bottom course first, left to right, a little ragged
    this.img.onload = () => { this.ok = true; this.resize(); this.go(); }; this.img.src = url; addEventListener('resize', this.resize); this.resize();
  }
  set progress(p: number) { this.goal = Math.max(this.goal, Math.min(1, p)); this.go(); }
  /** Lay what is left. Nobody waits for stones: after a moment the way is free. */
  finish(): Promise<void> { return new Promise((ok) => { this.done = ok; this.progress = 1; setTimeout(ok, 600); }); }
  private go(): void { if (!this.raf) this.raf = requestAnimationFrame((n) => this.step(n)); }
  private step(now: number): void {
    this.raf = 0; if (!this.ok) return; const dt = Math.min(0.05, (now - this.last) / 1000 || 0.016); this.last = now; const n = this.order.length, before = this.shown, left = this.goal * (n + 6) - this.shown; this.shown = this.reduced ? this.goal * (n + 6) : Math.min(this.goal * (n + 6), this.shown + Math.max(dt * 42, left * dt * 4.5));
    const g = this.c.getContext('2d')!, k = this.scale(), y0 = this.c.height - ashlar.h * k; for (let i = Math.max(0, Math.floor(before) - 6); i < Math.min(n, this.shown); i++) { const [x, y, w, hh] = this.order[i].b, a = Math.min(1, (this.shown - i) / 5), e = 1 - (1 - a) ** 2; g.clearRect(x * k, y0 + y * k - 8 * k, w * k, hh * k + 0); g.globalAlpha = e; g.drawImage(this.img, x, y, w, hh, x * k, y0 + (y - (1 - e) * 7) * k, w * k + 0.6, hh * k + 0.6); g.globalAlpha = 1; }
    if (this.shown < this.goal * (n + 6) - 0.01) this.go(); else if (this.goal >= 1 && this.done) { this.done(); this.done = null; }
  }
  private scale(): number { return Math.max(this.c.width / ashlar.w, this.c.height / ashlar.h); }
  private resize = (): void => { const d = Math.min(1.5, devicePixelRatio || 1), w = Math.round(innerWidth * d), hh = Math.round(innerHeight * d); if (this.c.width === w && this.c.height === hh && (this.drawn || !this.ok)) return; this.c.width = this.plan.width = w; this.c.height = this.plan.height = hh; const k = this.scale(), y0 = hh - ashlar.h * k, p = this.plan.getContext('2d')!; p.strokeStyle = '#aab6cb'; p.lineWidth = d; p.beginPath(); for (const [x, y, bw, bh] of ashlar.blocks as number[][]) p.rect(Math.round(x * k) + 0.5, Math.round(y0 + y * k) + 0.5, Math.round(bw * k), Math.round(bh * k)); p.stroke(); if (!this.ok) return; this.drawn = true; const n = Math.floor(this.shown); this.shown = 0; const g = this.c.getContext('2d')!; for (let i = 0; i < Math.min(n, this.order.length); i++) { const [x, y, bw, bh] = this.order[i].b; g.drawImage(this.img, x, y, bw, bh, x * k, y0 + y * k, bw * k + 0.6, bh * k + 0.6); } this.shown = n; this.go(); };
  /** The campus is there: out of the way for good, picture and all. */
  leave(): void { this.el.dataset.state = 'gone'; removeEventListener('resize', this.resize); setTimeout(() => { this.el.remove(); this.c.width = this.c.height = this.plan.width = this.plan.height = 0; }, this.reduced ? 50 : 1400); }
}

/** Head and shoulders in plain blue, seen until the picture has come and whenever it does not. */
const nobody = (): SVGElement => s('svg', { class: 'nobody', viewBox: '0 0 60 80', 'aria-hidden': 'true' }, s('ellipse', { cx: 30, cy: 33, rx: 11.5, ry: 14 }), s('path', { d: 'M4 82c0-19 9-29 26-29s26 10 26 29Z' }));
/** Millions of bytes as one would say them: 0.4, 7, 38. */
const mega = (n: number): string => { const m = n / 1e6; return m < 0.05 ? '0' : m < 9.95 ? m.toFixed(1) : String(Math.round(m)); };

export interface StartEvents { start(): void; avatar(id: string): void; credits(): void; settings(): void; tick(): void }
/** Something worth knowing while one waits; places have a title. */
export interface Fact { title?: string; text: string }
/**
 * The page is there at once and stays the same page: the blue bar, a few words, the way in. While the campus is on its way the button fills up with what has arrived and says how much that is;
 * beside it stands something worth knowing. Then the wall sinks, the living campus fills the screen, the button opens and the people come in.
 */
export class StartPage {
  readonly el: HTMLElement; private words: HTMLElement; private row = h('div', { class: 'faces', role: 'radiogroup' }); private who = h('p', { class: 'who', 'aria-live': 'polite' }); private list: AvatarOption[] = []; private chosen = ''; private go: HTMLButtonElement;
  private waiting = true; private fill: HTMLElement; private says = [tx('span', 'load.wait'), tx('span', 'load.wait')]; private pcts = [h('b'), h('b')]; private size = h('p', { class: 'st-load' }); private tell = h('p', { class: 'sr', role: 'status' }); private hint = h('p', { class: 'st-warn', role: 'note', hidden: true }); private got = { done: 0, all: 0 }; private last = false;
  private fact = h('div', { class: 'st-fact' }); private facts: Fact[] = []; private fi = 0; private timer = 0;
  constructor(private on: StartEvents, touch: boolean) {
    const key = (k: HTMLElement, l: Parameters<typeof tx>[1]) => h('span', null, k, tx('span', l)), cap = (k: string) => h('kbd', null, k), nudge = (d: number) => h('button', { type: 'button', class: 'nudge', 'data-ta': d < 0 ? 'start.previous' : 'start.next', 'aria-label': t(d < 0 ? 'start.previous' : 'start.next'), onclick: () => this.step(d) }, icon(d < 0 ? 'prev' : 'next'));
    this.fill = h('span', { class: 'go-fill', 'aria-hidden': 'true' }, this.says[1], this.pcts[1]);
    this.go = h('button', { type: 'button', class: 'btn main big go wait', 'aria-disabled': 'true', onclick: () => { if (!this.waiting) this.on.start(); } }, h('span', { class: 'go-on' }, tx('span', 'start.go'), icon('arrow')), h('span', { class: 'go-wait' }, this.says[0], this.pcts[0]), this.fill);
    this.words = h('div', { class: 'st-words' }, tx('h1', 'headline'), tx('p', 'tagline', { class: 'st-tag' }), h('div', { class: 'st-go' }, this.go, this.size), this.hint, this.tell);
    this.el = h('main', { class: 'start nobody' }, h('header', { class: 'st-bar bar' }, brand(), tx('p', 'independent', { class: 'st-note' })),
      h('div', { class: 'st-body' }, this.words, h('div', { class: 'st-side' }, this.fact, h('div', { class: 'st-people' }, h('div', { class: 'st-who' }, h('div', null, tx('h2', 'start.choose', { class: 'cap' }), this.who), h('div', { class: 'st-step' }, nudge(-1), nudge(1))), this.row))),
      h('footer', { class: 'st-foot' }, touch ? h('p') : h('p', { class: 'hints' }, key(cap('W A S D'), 'hint.walk'), key(tx('kbd', 'key.mouse'), 'hint.look'), key(cap('Shift'), 'hint.run'), key(tx('kbd', 'key.space'), 'hint.jump'), key(cap('M'), 'hint.map'), key(cap('H'), 'hint.help')), h('p', { class: 'st-links' }, h('button', { type: 'button', class: 'link', onclick: () => this.on.settings() }, tx('span', 'set.title')), h('button', { type: 'button', class: 'link', onclick: () => this.on.credits() }, tx('span', 'credits')))));
    roving(this.row, '.face'); this.row.addEventListener('wheel', (e) => { if (Math.abs(e.deltaY) > Math.abs(e.deltaX)) { this.row.scrollLeft += e.deltaY; e.preventDefault(); } }, { passive: false }); this.timer = window.setInterval(() => this.turnFact(), 7500);
  }

  // ---- while the campus is on its way ----
  /** Bytes that have arrived, and about how many it will be. */
  progress(done: number, all: number): void {
    this.got = { done, all }; if (!this.waiting) return; const p = this.last ? 1 : all ? Math.min(0.99, done / all) : 0, text = this.last ? '' : `${Math.floor(p * 100)}%`; for (const b of this.pcts) if (b.textContent !== text) b.textContent = text; this.fill.style.setProperty('--p', p.toFixed(3));
    const line = this.last ? t('load.last') : t('load.about', { a: mega(done), b: String(Math.round(all / 1e6)) }); if (this.size.textContent !== line) this.size.textContent = line;
  }
  /** Everything has arrived; now the campus is put together, which nobody can count. */
  almost(): void { if (!this.waiting || this.last) return; this.last = true; this.go.classList.add('last'); for (const e of this.says) { e.dataset.t = 'load.soon'; e.textContent = t('load.soon'); } this.progress(this.got.done, this.got.all); }
  /** The way is open. */
  open(): void { this.waiting = false; this.go.classList.remove('wait', 'last'); this.go.removeAttribute('aria-disabled'); this.tell.textContent = t('load.open'); setTimeout(() => { this.size.textContent = ''; }, 900); }
  /** One friendly sentence when something about this computer stands in the way of a smooth walk. */
  warn(key: Key): void { this.hint.replaceChildren(icon('help'), tx('span', key)); this.hint.hidden = false; }
  setFacts(f: Fact[]): void { this.facts = f; this.fi = 0; this.sayFact(); }
  private sayFact(): void { const f = this.facts[this.fi]; if (f) this.fact.replaceChildren(h('p', { class: 'cap' }, t('load.fact')), f.title ? h('h2', null, f.title) : '', h('p', { class: f.title ? 'ft-text' : 'ft-text alone' }, f.text)); }
  private turnFact(): void { if (!this.el.classList.contains('nobody')) { clearInterval(this.timer); return; } if (this.facts.length < 2) return; this.fi = (this.fi + 1) % this.facts.length; this.fact.classList.add('out'); setTimeout(() => { this.sayFact(); this.fact.classList.remove('out'); }, 300); }

  // ---- who one walks as ----
  /** Only the pictures in sight are fetched; the others come when somebody looks for them. */
  setAvatars(l: AvatarOption[], chosen: string | null): void {
    this.list = l; this.row.replaceChildren(...l.map((a) => { const p = a.portrait, pic = typeof p === 'string' ? h('img', { src: p, alt: '', loading: 'lazy', decoding: 'async', draggable: 'false', onload: (e: Event) => (e.target as HTMLElement).parentElement?.classList.add('got'), onerror: (e: Event) => (e.target as HTMLElement).remove() }) : p instanceof HTMLCanvasElement ? p : bitmap(p); return h('button', { type: 'button', class: pic instanceof HTMLCanvasElement ? 'face got' : 'face', role: 'radio', 'aria-checked': 'false', tabindex: '-1', 'data-id': a.id, 'aria-label': pick(a.label), onclick: () => this.choose(a.id) }, nobody(), pic); })); this.el.classList.toggle('nobody', !l.length);
    if (l.length) { const c = l.some((a) => a.id === chosen) ? chosen! : l[Math.floor(Math.random() * l.length)].id; this.pick(c); this.on.avatar(c); }
  }
  private choose(id: string): void { this.pick(id); this.on.avatar(id); this.on.tick(); }
  private step(d: number): void { const n = this.list.length; if (n) this.choose(this.list[(this.list.findIndex((a) => a.id === this.chosen) + d + n) % n].id); }
  private pick(id: string): void { this.chosen = id; for (const b of this.row.querySelectorAll<HTMLButtonElement>('.face')) { const on = b.dataset.id === id; b.setAttribute('aria-checked', String(on)); b.tabIndex = on ? 0 : -1; if (on) this.row.scrollTo({ left: b.offsetLeft - this.row.offsetLeft - (this.row.clientWidth - b.offsetWidth) / 2 }); } this.label(); }
  label(): void { const a = this.list.find((x) => x.id === this.chosen); this.who.textContent = a ? pick(a.label) : ''; this.words.dataset.note = t('independent'); this.row.setAttribute('aria-label', t('start.choose')); for (const b of this.row.querySelectorAll<HTMLElement>('.face')) b.setAttribute('aria-label', pick(this.list.find((x) => x.id === b.dataset.id)!.label)); this.progress(this.got.done, this.got.all); this.sayFact(); }
  /** Enter starts at once; the focus ring waits until a key has been used. */
  focus(): void { this.go.focus({ preventScroll: true }); this.go.classList.add('hush'); const wake = () => { this.go.classList.remove('hush'); removeEventListener('keydown', wake, true); this.go.removeEventListener('blur', wake); }; addEventListener('keydown', wake, true); this.go.addEventListener('blur', wake); }
}
function bitmap(b: ImageBitmap): HTMLCanvasElement { const c = h('canvas'); c.width = b.width; c.height = b.height; c.getContext('2d')!.drawImage(b, 0, 0); return c; }
