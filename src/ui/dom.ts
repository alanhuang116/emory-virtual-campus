import type { Key } from './i18n.ts';
import { rich, t } from './i18n.ts';

type Child = Node | string | number | null | undefined | false | Child[];
type Props = Record<string, unknown>;
const SVG = 'http://www.w3.org/2000/svg';
/** Safari knows `inert` since 15.5; before that a rule in base.css at least takes the fingers away from what is not to be pressed. */
if (typeof HTMLElement === 'function' && !('inert' in HTMLElement.prototype)) Object.defineProperty(HTMLElement.prototype, 'inert', { configurable: true, get(this: HTMLElement) { return this.hasAttribute('inert'); }, set(this: HTMLElement, on: boolean) { this.toggleAttribute('inert', !!on); } });

function apply(el: Element, p: Props | null | undefined): void {
  if (!p) return;
  for (const [k, v] of Object.entries(p)) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2).toLowerCase(), v as EventListener);
    else if (k === 'class') el.setAttribute('class', String(v));
    else if (k === 'style' && typeof v === 'object') { for (const [a, b] of Object.entries(v as Record<string, string>)) (el as HTMLElement).style.setProperty(a, b); }
    else if (k === 'text') el.textContent = String(v);
    else if (k === 'value' && 'value' in el) (el as HTMLInputElement).value = String(v);
    else if (k === 'checked') (el as HTMLInputElement).checked = !!v;
    else el.setAttribute(k, v === true ? '' : String(v));
  }
}
function add(el: Element, c: Child[]): void { for (const x of c) { if (x === null || x === undefined || x === false) continue; if (Array.isArray(x)) add(el, x); else el.append(x instanceof Node ? x : String(x)); } }
/** Small element builder: h('button', { class: 'btn', onclick }, 'Text', child). Text is always set as text, never as HTML. */
export function h<K extends keyof HTMLElementTagNameMap>(tag: K, p?: Props | null, ...c: Child[]): HTMLElementTagNameMap[K] { const el = document.createElement(tag); apply(el, p); add(el, c); return el; }
export function s(tag: string, p?: Props | null, ...c: Child[]): SVGElement { const el = document.createElementNS(SVG, tag); apply(el, p); add(el, c); return el; }

/** Text that follows the language without being rebuilt. */
export function tx<K extends keyof HTMLElementTagNameMap>(tag: K, key: Key, p?: Props | null): HTMLElementTagNameMap[K] { const el = h(tag, p); el.dataset.t = key; say(el, key); return el; }
function say(el: HTMLElement, key: Key): void { const v = t(key); if (v.includes('*')) el.replaceChildren(...rich(v)); else el.textContent = v; }
export function retranslate(root: ParentNode): void {
  for (const el of root.querySelectorAll<HTMLElement>('[data-t]')) say(el, el.dataset.t as Key);
  for (const el of root.querySelectorAll<HTMLElement>('[data-ta]')) { const v = t(el.dataset.ta as Key); el.setAttribute('aria-label', v); if (el.title) el.title = v; }
}

const FOCUSABLE = 'button:not([disabled]),a[href],input:not([disabled]),select,textarea,[tabindex]:not([tabindex="-1"])';
/** What Tab reaches; with `all` also the unchosen members of radio groups, which only arrow keys and a pad reach. */
export function focusables(root: Element, all = false): HTMLElement[] { return [...root.querySelectorAll<HTMLElement>(FOCUSABLE)].filter((e) => (all || e.tabIndex >= 0) && (e.offsetParent !== null || e === document.activeElement)); }
/** Keeps Tab inside `root`; returns a function that lets go and gives the focus back. */
export function trap(root: HTMLElement, first?: HTMLElement | null): () => void {
  const before = document.activeElement as HTMLElement | null;
  const key = (e: KeyboardEvent) => {
    if (e.key !== 'Tab') return; const f = focusables(root); if (!f.length) return; const a = document.activeElement as HTMLElement, i = f.indexOf(a);
    if (e.shiftKey && (i <= 0 || !root.contains(a))) { e.preventDefault(); f[f.length - 1].focus(); } else if (!e.shiftKey && (i === f.length - 1 || !root.contains(a))) { e.preventDefault(); f[0].focus(); }
  };
  root.addEventListener('keydown', key); (first ?? root).focus({ preventScroll: true });
  return () => { root.removeEventListener('keydown', key); if (before?.isConnected) before.focus({ preventScroll: true }); };
}
/** The focus goes to this button, so that Enter presses it; the ring round it waits until a key has been used. */
export function quietly(b: HTMLElement): void { b.focus({ preventScroll: true }); b.classList.add('hush'); const wake = () => { b.classList.remove('hush'); removeEventListener('keydown', wake, true); b.removeEventListener('blur', wake); }; addEventListener('keydown', wake, true); b.addEventListener('blur', wake); }
/** Names in Chinese quotation marks are not torn apart at the end of a line. */
export const whole = (s: string): Child[] => s.split(/(“[^”]{1,8}”)/).map((x, i) => (i % 2 ? h('span', { class: 'nb' }, x) : x));
/** Arrow keys inside a row or column of buttons (radio groups, tabs). */
export function roving(group: HTMLElement, sel: string, pickOnMove = true): void {
  group.addEventListener('keydown', (e) => {
    const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; const all = [...group.querySelectorAll<HTMLElement>(sel)], i = all.indexOf(document.activeElement as HTMLElement);
    const to = e.key === 'Home' ? 0 : e.key === 'End' ? all.length - 1 : d && i >= 0 ? (i + d + all.length) % all.length : -1; if (to < 0 || i < 0) return; e.preventDefault(); e.stopPropagation(); all[to].focus(); if (pickOnMove) all[to].click();
  });
}
/** A small picture painted by the processor and only copied afterwards. For soft edges, shadows and glows: painted by the graphics card, each kind of them needs a program of its own, 50 to 250 ms at its first use. */
export function brush(w: number, hh = w): [HTMLCanvasElement, CanvasRenderingContext2D] { const c = document.createElement('canvas'); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(hh)); return [c, c.getContext('2d', { willReadFrequently: true })!]; }
export const clamp = (v: number, a: number, b: number): number => (v < a ? a : v > b ? b : v);
export const lerp = (a: number, b: number, k: number): number => a + (b - a) * k;
/** Signed difference between two headings, −180…180. */
export const turn = (a: number): number => ((((a + 180) % 360) + 360) % 360) - 180;
/** A class of an element that is only written when it changes. What it is now is remembered here: asking the page costs more than all our arithmetic. */
export class Flag { private is = false; constructor(private el: Element, private name: string) {} get on(): boolean { return this.is; } set(on: boolean): void { if (on !== this.is) { this.is = on; this.el.classList.toggle(this.name, on); } } }
/** The text of an element, written only when it changes. */
export class Said { private s = ''; constructor(private el: HTMLElement) {} set(s: string): void { if (s !== this.s) this.el.textContent = this.s = s; } }
