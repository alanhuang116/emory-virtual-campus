import type { UIHost } from './host.ts';

/** `down` and `up` for things that are held, `tap` for things that are pressed, `click` when a keyboard, a mouse or a screen reader should do something else than `tap`. */
export interface Presses { down?(): void; up?(): void; tap?(): void; click?(): void }
export type Eyes = Pick<UIHost['controls'], 'touchLook' | 'touchLookEnd'>;
/** Gives a finger that has slid off to the picture under it, from where it came down: stick on the left, view on the right. */
export type Give = (e: PointerEvent, x: number, y: number) => void;
/** Pixels a finger may slide and still mean the button. */
const SLIDE = 10;

/**
 * A finger that comes down on this belongs to the page. Some apps show a link in a sheet that can be pulled away (LinkedIn on an iPhone): there a finger that moves down takes the sheet with it and in the end closes the campus. `touch-action: none`
 * does not keep it from that, only a touch that the page takes for itself does (tried with a real sheet in Apple's simulator). Such a touch makes no click and no double click and takes the focus from nobody, so pointer events have to do.
 * Which parts those are the style sheet says, with `touch-action: none`; what it leaves to the browser stays with it, long answers that can be pushed for instance.
 */
export function keep(el: HTMLElement | SVGElement): void {
  (el as HTMLElement).addEventListener('touchstart', (e) => { for (let n = e.cancelable ? (e.target as Element | null) : null; n; n = n === el ? null : n.parentElement) if (getComputedStyle(n).touchAction === 'none') { e.preventDefault(); return; } }, { passive: false });
}

/**
 * Something a thumb can press while the other one walks. Phones make no click of a second finger, so the finger itself is listened to; keyboards, mice and screen readers
 * still come as a click. With `eyes`, a finger that slides away turns the view as if the button were not there; with `give` it is handed over altogether, so that it can also walk.
 */
export function press(el: HTMLElement, on: Presses, eyes?: Eyes, give?: Give): void {
  let id = -1, x = 0, y = 0, far = false, own = -1e9;
  const over = (e: PointerEvent, good: boolean) => { if (e.pointerId !== id) return; id = -1; own = performance.now(); el.classList.remove('held'); on.up?.(); if (far) eyes?.touchLookEnd?.(); else if (good) on.tap?.(); own = performance.now(); /* what it did may have taken longer than the 80 ms below */ };
  el.addEventListener('pointerdown', (e) => { if (e.pointerType === 'mouse' || id >= 0) return; id = e.pointerId; x = e.clientX; y = e.clientY; far = false; try { el.setPointerCapture(id); } catch { /* it has left already */ } el.classList.add('held'); on.down?.(); });
  el.addEventListener('pointermove', (e) => { if (e.pointerId !== id) return; const dx = e.clientX - x, dy = e.clientY - y; if (!far && Math.hypot(dx, dy) < SLIDE) return; if (give) { id = -1; own = performance.now(); el.classList.remove('held'); on.up?.(); give(e, x, y); return; } far = true; x = e.clientX; y = e.clientY; eyes?.touchLook(dx, dy); });
  el.addEventListener('pointerup', (e) => over(e, true)); el.addEventListener('pointercancel', (e) => over(e, false));
  const quiet = (e: Event): void => { if (e.cancelable && performance.now() - own < 80) e.preventDefault(); }; // or its click falls on whatever has opened under the finger
  keep(el); el.addEventListener('touchend', quiet, { passive: false }); /* the word under the finger may be gone by then, together with the page it stood on, and what is not in the page any more tells nobody but itself */ el.addEventListener('touchstart', (e) => { if (e.target !== el) e.target?.addEventListener('touchend', quiet, { passive: false, once: true }); }, { passive: true });
  el.addEventListener('click', () => { if (performance.now() - own < 700) return; if (on.click ?? on.tap) (on.click ?? on.tap)!(); else { on.down?.(); on.up?.(); } });
}
/** The plate behind such buttons: nothing to press there, but a finger that slides on it means the picture. */
export function through(el: HTMLElement, give: Give): void {
  let id = -1, x = 0, y = 0; el.addEventListener('pointerdown', (e) => { if (e.pointerType === 'mouse' || (e.target as Element).closest('button')) return; id = e.pointerId; x = e.clientX; y = e.clientY; });
  el.addEventListener('pointermove', (e) => { if (e.pointerId !== id || Math.hypot(e.clientX - x, e.clientY - y) < SLIDE) return; id = -1; give(e, x, y); }); for (const n of ['pointerup', 'pointercancel'] as const) el.addEventListener(n, (e) => { if (e.pointerId === id) id = -1; });
}
