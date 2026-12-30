import './start.css';
import { logo } from './brand.ts';
import { h, quietly, roving, s, tx } from './dom.ts';
import type { AvatarOption, Text } from './host.ts';
import { pick, t, type Key } from './i18n.ts';
import { icon } from './icons.ts';
import { kbd } from './keycaps.ts';

/** Head and shoulders in plain blue, seen until the picture has come and whenever it does not. */
const nobody = (): SVGElement => s('svg', { class: 'nobody', viewBox: '0 0 60 80', 'aria-hidden': 'true' }, s('ellipse', { cx: 30, cy: 33, rx: 11.5, ry: 14 }), s('path', { d: 'M4 82c0-19 9-29 26-29s26 10 26 29Z' }));
const WORDS = {
  way: { en: 'Loading the campus: {a} of about {b} MB', zh: '校园正在加载：{a} MB，共约 {b} MB' },
  look: { en: 'Look around, or follow an arrow. You can walk freely as soon as the campus has loaded.', zh: '先四处看看，也可以沿箭头往前；校园加载好就能自由走动。' },
  back: { en: 'Back to where you were…', zh: '正在回到刚才的位置…' }, home: { en: 'Start page', zh: '回到开始页面' },
};
/** Millions of bytes as one would say them: 0.4, 7, 38. */
const mega = (n: number): string => { const m = n / 1e6; return m < 0.05 ? '0' : m < 9.95 ? m.toFixed(1) : String(Math.round(m)); };

/** How far the living campus is: a line that fills, and in words what has arrived. */
class Way {
  readonly el: HTMLElement; private words = h('span'); private bar = h('i');
  constructor(name: string) { this.el = h('p', { class: `way ${name}` }, this.words, h('span', { class: 'way-line', 'aria-hidden': 'true' }, this.bar)); }
  set(p: number, text: string): void { this.bar.style.transform = `scaleX(${p.toFixed(3)})`; if (this.words.textContent !== text) this.words.textContent = text; }
  /** It has arrived (`gone`), or it will not come: then the line gives way to a sentence. */
  end(why = ''): void { this.el.classList.add(why ? 'over' : 'gone'); if (why) this.words.textContent = why; }
}

export interface StartEvents { start(): void; home(): void; avatar(id: string): void; credits(): void; settings(): void; tick(): void }
/** Something worth knowing while one waits; places have a title. */
export interface Fact { title?: string; text: string }
/**
 * Words in front of a picture of the campus (src/views), and the way in, which is open from the first moment: whoever takes it before the living campus has arrived looks about in the picture meanwhile.
 * A thin line tells how far it is, and beside it stands something worth knowing until the people come in.
 */
export class StartPage {
  readonly el: HTMLElement; private words: HTMLElement; private row = h('div', { class: 'faces', role: 'radiogroup' }); private who = h('p', { class: 'who', 'aria-live': 'polite' }); private list: AvatarOption[] = []; private chosen = ''; private go: HTMLButtonElement;
  private waiting = true; private way = new Way('st-way'); /** The same line at the lower edge, for whoever is in the picture already. */ readonly coming = new Way('coming'); /** Leads from there to this page. */ private home = h('button', { type: 'button', class: 'link home', hidden: true, onclick: () => this.on.home() }); private why: Key | null = null; private tell = h('p', { class: 'sr', role: 'status' }); private hint = h('p', { class: 'st-warn', role: 'note', hidden: true }); private got = { done: 0, all: 0 }; private last = false; private away = false;
  /** The two films have pages of their own (public/year, public/drone: there are also the files to keep), which lead back here. They are not kept with the campus (public/sw.js), so without a connection they are not offered. */
  private films: HTMLElement[];
  private fact = h('div', { class: 'st-fact' }); private facts: Fact[] = []; private fi = 0; private timer = 0;
  /** `stills`: a small picture out of each film. */
  constructor(private on: StartEvents, touch: boolean, stills: { film: string; drone: string }) {
    this.films = ([['film', 'year', '2:04'], ['drone', 'drone', '1:06']] as const).map(([k, page, time]) => h('a', { class: 'btn film', href: `${import.meta.env.BASE_URL}${page}/`, draggable: 'false', 'data-ta': `${k}.name`, 'aria-label': t(`${k}.name`) }, h('span', { class: 'film-still', style: { 'background-image': `url("${stills[k]}")` } }, icon('play')), h('span', { class: 'film-words' }, tx('span', `${k}.watch`, { class: 'film-all' }), tx('span', `${k}.short`, { class: 'film-word' }), h('span', { class: 'film-time' }, time))));
    const key = (k: HTMLElement, l: Parameters<typeof tx>[1]) => h('span', null, k, tx('span', l)), nudge = (d: number) => h('button', { type: 'button', class: 'nudge', 'data-ta': d < 0 ? 'start.previous' : 'start.next', 'aria-label': t(d < 0 ? 'start.previous' : 'start.next'), onclick: () => this.step(d) }, icon(d < 0 ? 'prev' : 'next'));
    this.go = h('button', { type: 'button', class: 'btn main big go', onclick: () => this.on.start() }, h('span', { class: 'go-on' }, tx('span', 'start.go'), icon('arrow')));
    this.words = h('div', { class: 'st-words' }, tx('p', 'title', { class: 'st-name' }), tx('h1', 'headline'), tx('p', 'tagline', { class: 'st-tag' }), h('div', { class: 'st-go' }, h('div', { class: 'st-in' }, this.go, h('div', { class: 'st-films' }, ...this.films)), this.way.el), this.hint, this.tell);
    this.el = h('main', { class: 'start nobody' }, h('header', { class: 'st-bar bar' }, logo(), tx('p', 'model', { class: 'st-note' })),
      h('div', { class: 'st-body' }, this.words, h('div', { class: 'st-side' }, this.fact, h('div', { class: 'st-people' }, h('div', { class: 'st-who' }, h('div', null, tx('h2', 'start.choose', { class: 'cap' }), this.who), h('div', { class: 'st-step' }, nudge(-1), nudge(1))), this.row))),
      h('footer', { class: 'st-foot' }, touch ? h('p') : h('p', { class: 'hints' }, key(kbd('W A S D'), 'hint.walk'), key(tx('kbd', 'key.mouse'), 'hint.look'), key(kbd('Shift'), 'hint.run'), key(tx('kbd', 'key.space'), 'hint.jump'), key(kbd('M'), 'hint.map'), key(kbd('H'), 'hint.help')), h('p', { class: 'st-links' }, h('button', { type: 'button', class: 'link', onclick: () => this.on.settings() }, tx('span', 'set.title')), h('button', { type: 'button', class: 'link', onclick: () => this.on.credits() }, tx('span', 'credits')))));
    roving(this.row, '.face'); this.row.addEventListener('wheel', (e) => { if (Math.abs(e.deltaY) > Math.abs(e.deltaX)) { this.row.scrollLeft += e.deltaY; e.preventDefault(); } }, { passive: false }); this.timer = window.setInterval(() => this.turnFact(), 7500); for (const n of ['online', 'offline']) addEventListener(n, () => this.offer()); this.offer();
  }

  // ---- while the campus is on its way ----
  /** Bytes that have arrived, and about how many it will be. */
  progress(done: number, all: number): void {
    this.got = { done, all }; if (!this.waiting) return; const p = this.last ? 1 : all ? Math.min(0.99, done / all) : 0;
    if (this.away) { for (const w of [this.way, this.coming]) w.set(p, t('line.down')); return; } this.way.set(p, this.last ? t('load.last') : pick(WORDS.way).replace('{a}', mega(done)).replace('{b}', String(Math.round(all / 1e6)))); this.coming.set(p, pick(this.home.hidden ? WORDS.look : WORDS.back));
  }
  /** He was out on the campus a moment ago, in this tab, and does not see this page: the line at the lower edge says that he is on his way back, and offers it. */
  returning(on: boolean): void { this.waiting ||= on; this.home.hidden = !on; this.home.textContent = pick(WORDS.home); this.coming.el.classList.toggle('back', on); if (on) { this.coming.el.classList.remove('gone'); this.coming.el.append(this.home); } this.progress(this.got.done, this.got.all); }
  /** The connection has gone (`down`), or is back. */
  line(down: boolean): void { this.away = down; this.offer(); this.progress(this.got.done, this.got.all); }
  private offer(): void { for (const f of this.films) f.hidden = this.away || navigator.onLine === false; }
  /** Everything has arrived; now the campus is put together, which nobody can count. */
  almost(): void { if (!this.waiting || this.last) return; this.last = true; for (const w of [this.way, this.coming]) w.el.classList.add('last'); this.progress(this.got.done, this.got.all); }
  /** The living campus is there. */
  open(): void { this.waiting = false; this.way.end(); this.coming.end(); this.tell.textContent = t('load.open'); }
  /** It will not come. The picture stays, and one sentence says why. */
  stay(why: Key): void { this.waiting = false; this.why = why; this.hint.hidden = true; this.relate(); }
  private relate(): void { if (this.why) for (const w of [this.way, this.coming]) w.end(t(this.why)); }
  /** The campus in pictures is what there will be (src/views/pictures.ts): one sentence says so, and whoever likes may try the living campus all the same. */
  pictures(why: Text, living: (() => void) | null): void { this.still = { why, living }; this.waiting = false; this.way.end(); if (this.home.hidden) this.coming.end(); this.label(); }
  private still: { why: Text; living: (() => void) | null } | null = null;
  private showStill(): void {
    const s = this.still, foot = this.el.querySelector('.hints'); if (!s) return; this.hint.replaceChildren(icon('locate'), h('span', null, `${pick(s.why)} `, s.living ? h('button', { type: 'button', class: 'link', onclick: s.living }, t('set.toWalk')) : null)); this.hint.hidden = false;
    const key = (k: string, l: Key) => h('span', null, k.startsWith('key.') ? h('kbd', null, t(k as Key)) : kbd(k), h('span', null, t(l))); foot?.replaceChildren(key('W', 'hint.walk'), key('Shift', 'hint.run'), key('key.mouse', 'pic.hintLook'), key('M', 'hint.map'), key('H', 'hint.help'));
  }
  /** One friendly sentence when something about this computer stands in the way of a smooth walk. */
  warn(key: Key): void { this.hint.replaceChildren(icon('help'), tx('span', key)); this.hint.hidden = false; }
  setFacts(f: Fact[]): void { this.facts = f; this.fi = 0; this.sayFact(); }
  private sayFact(): void { const f = this.facts[this.fi]; if (f) this.fact.replaceChildren(h('p', { class: 'cap' }, t('load.fact')), f.title ? h('h2', null, f.title) : '', h('p', { class: f.title ? 'ft-text' : 'ft-text alone' }, f.text)); }
  private turnFact(): void { if (!this.el.classList.contains('nobody')) { clearInterval(this.timer); return; } if (this.facts.length < 2) return; this.fi = (this.fi + 1) % this.facts.length; this.fact.classList.add('out'); setTimeout(() => { this.sayFact(); this.fact.classList.remove('out'); }, 300); }

  // ---- who one walks as ----
  /** Only the pictures in sight are fetched; the others come when somebody looks for them. */
  setAvatars(l: AvatarOption[], chosen: string | null): void {
    this.list = l; this.row.replaceChildren(...l.map((a) => { const p = a.portrait, pic = typeof p === 'string' ? h('img', { src: p, alt: '', loading: 'lazy', decoding: 'async', draggable: 'false', onload: (e: Event) => (e.target as HTMLElement).parentElement?.classList.add('got'), onerror: (e: Event) => { const i = e.target as HTMLImageElement, n = +(i.dataset.n ?? 0) + 1; if (n > 3) { i.remove(); return; } i.dataset.n = `${n}`; setTimeout(() => { i.src = p; }, 200 * 3 ** n); } }) : p instanceof HTMLCanvasElement ? p : bitmap(p); return h('button', { type: 'button', class: pic instanceof HTMLCanvasElement ? 'face got' : 'face', role: 'radio', 'aria-checked': 'false', tabindex: '-1', 'data-id': a.id, 'aria-label': pick(a.label), onclick: () => this.choose(a.id) }, nobody(), pic); })); this.el.classList.toggle('nobody', !l.length);
    if (l.length) { const c = l.some((a) => a.id === chosen) ? chosen! : l[Math.floor(Math.random() * l.length)].id; this.pick(c); this.on.avatar(c); }
  }
  private choose(id: string): void { this.pick(id); this.on.avatar(id); this.on.tick(); }
  private step(d: number): void { const n = this.list.length; if (n) this.choose(this.list[(this.list.findIndex((a) => a.id === this.chosen) + d + n) % n].id); }
  private pick(id: string): void { this.chosen = id; for (const b of this.row.querySelectorAll<HTMLButtonElement>('.face')) { const on = b.dataset.id === id; b.setAttribute('aria-checked', String(on)); b.tabIndex = on ? 0 : -1; if (on) this.row.scrollTo({ left: b.offsetLeft - this.row.offsetLeft - (this.row.clientWidth - b.offsetWidth) / 2 }); } this.label(); }
  label(): void { this.home.textContent = pick(WORDS.home); const a = this.list.find((x) => x.id === this.chosen); this.who.textContent = a ? pick(a.label) : ''; this.words.dataset.note = t('model'); this.row.setAttribute('aria-label', t('start.choose')); for (const b of this.row.querySelectorAll<HTMLElement>('.face')) b.setAttribute('aria-label', pick(this.list.find((x) => x.id === b.dataset.id)!.label)); this.progress(this.got.done, this.got.all); this.relate(); this.showStill(); this.sayFact(); }
  /** Enter starts at once; the focus ring waits until a key has been used. */
  focus(): void { quietly(this.go); }
}
function bitmap(b: ImageBitmap): HTMLCanvasElement { const c = h('canvas'); c.width = b.width; c.height = b.height; c.getContext('2d')!.drawImage(b, 0, 0); return c; }
