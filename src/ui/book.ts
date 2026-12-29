import type { App, Page, PageId } from './app.ts';
import { brand } from './brand.ts';
import type { Lifted } from './dive.ts';
import { h, trap, tx } from './dom.ts';
import { getLang, t, type Key, type Lang } from './i18n.ts';
import { creditsPage } from './creditspage.ts';
import { gamesPage } from './gamespage.ts';
import { helpPage } from './helppage.ts';
import { icon, type IconName } from './icons.ts';
import { mapPage } from './mappage.ts';
import { settingsPage } from './settingspage.ts';
import { visitPage } from './visitpage.ts';

const TABS: [PageId, Key, IconName][] = [['map', 'map.title', 'map'], ['visit', 'visit.title', 'visitor'], ['games', 'games.title', 'games'], ['settings', 'set.title', 'sliders'], ['help', 'help.title', 'help']];

/** EN / 中文. Each language is always written in itself. */
export function langSwitch(on: (l: Lang) => void): HTMLElement {
  const el = h('div', { class: 'lang', role: 'group', 'aria-label': 'Language / 语言' }, ([['en', 'EN', 'English'], ['zh', '中文', '中文']] as [Lang, string, string][]).map(([l, text, name]) => h('button', { type: 'button', lang: l === 'zh' ? 'zh-CN' : 'en', 'data-l': l, 'aria-label': name, 'aria-pressed': String(getLang() === l), onclick: () => { if (getLang() !== l) on(l); } }, text))); return el;
}
export function markLang(root: ParentNode): void { for (const b of root.querySelectorAll<HTMLElement>('.lang button')) b.setAttribute('aria-pressed', String(b.dataset.l === getLang())); }

/** The guidebook: one opaque page at a time under the blue bar with its tabs. */
export class Book {
  readonly el: HTMLElement; current: PageId | null = null; private page: Page | null = null; private body = h('div', { class: 'bk-body' }); private tabs = h('nav', { class: 'bk-tabs' }); private free: () => void = () => undefined;
  /** Where nothing can be played, in the campus in pictures, there is no page about it. */ private list = TABS;
  constructor(private app: App, private setLanguage: (l: Lang) => void) {
    if (!app.host.play?.games) this.list = TABS.filter((x) => x[0] !== 'games'); this.tabs.append(...this.list.map(([id, key, ic]) => h('button', { type: 'button', 'data-id': id, 'data-ta': key, 'aria-label': t(key), onclick: () => app.openPage(id) }, icon(ic), tx('span', key))));
    this.el = h('section', { class: 'book', role: 'dialog', 'aria-modal': 'true', tabindex: '-1' }, h('header', { class: 'bk-bar bar' }, brand(), this.tabs, h('div', { class: 'bk-end' }, langSwitch(setLanguage), h('button', { type: 'button', class: 'btn quiet bk-close', 'data-ta': 'close', 'aria-label': t('close'), onclick: () => app.close() }, tx('span', 'close'), h('kbd', null, 'Esc'), icon('close')))), this.body); this.el.addEventListener('keydown', (e) => { if (e.target === this.el) this.page?.key?.(e); });
  }
  open(id: PageId, arg?: string): void {
    const first = this.current === null; this.page?.dispose?.(); this.current = id; this.el.setAttribute('aria-label', t(id === 'credits' ? 'credits' : TABS.find((x) => x[0] === id)![1]));
    for (const b of this.tabs.children) { const on = (b as HTMLElement).dataset.id === id; if (on) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current'); }
    this.page = { map: () => mapPage(this.app, arg), visit: () => visitPage(this.app, arg), games: () => gamesPage(this.app), settings: () => settingsPage(this.app, this.setLanguage), help: () => helpPage(this.app), credits: () => creditsPage() }[id]();
    this.body.replaceChildren(this.page.el); if (first) this.free = trap(this.el, null); else if (!this.el.contains(document.activeElement)) this.el.focus({ preventScroll: true });
  }
  /** The page to the left or right of the open one (shoulder buttons of a gamepad). */
  turn(d: number): void { const l = this.list, i = l.findIndex((x) => x[0] === this.current), n = l.length; this.app.openPage(l[(i + d + n) % n][0]); }
  /** Rebuilds the page in the new language, showing the same thing. */
  retell(): void { markLang(this.el); if (this.current) this.open(this.current, this.page?.state?.()); }
  repaint(): void { this.page?.paint?.(); }
  back(): boolean { return this.page?.back?.() ?? false; }
  /** The map as it is painted, if it is open: whoever takes it lets the book `leave`. */
  lift(): Lifted | null { return this.page?.lift?.() ?? null; }
  /** Like `dispose`, but the bar and the list slide off the picture that lies under them by now. */
  leave(): void { const { el } = this; this.page?.dispose?.(); this.page = null; this.current = null; this.free(); el.inert = true; el.classList.add('leaving'); setTimeout(() => el.remove(), 460); }
  dispose(): void { this.page?.dispose?.(); this.page = null; this.current = null; this.free(); this.el.remove(); }
}
