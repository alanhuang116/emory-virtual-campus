const WIDE = [100, 92, 88, 78, 74, 70, 66.5, 56, 48, 45, 42.5, 40, 30], LOW = [52, 40, 34.6, 22];
const on = (el: Element, name: string, is: boolean) => { if (el.classList.contains(name) !== is) el.classList.toggle(name, is); };

/** Pixels of one rem: the visitor's own text size, what the browser is set to, and the window all have a say in it. */
export const rem = (): number => parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;

/**
 * Size classes, in rem, so that larger letters count like a smaller window: `w66` is up to 66.5 rem wide, `h34` up to 34.6 rem high, `tall` stands and is narrow,
 * `flat` lies and is low, `huge` is so small, or its letters are so large, that signs and headings must not grow with them any more (large.css). Classes and not container queries, because Safari 15 has none, and because a change inside then never asks for the size of the whole first.
 */
export function sized(el: HTMLElement, w: number, h: number, r = rem()): void {
  for (const v of WIDE) on(el, `w${Math.floor(v)}`, w <= v * r); for (const v of LOW) on(el, `h${Math.floor(v)}`, h <= v * r); on(el, 'tall', w <= 66.5 * r && h >= w); const flat = h <= 34.6 * r && w > h; on(el, 'flat', flat); on(el, 'huge', w <= (flat ? 35 : 24) * r);
}
