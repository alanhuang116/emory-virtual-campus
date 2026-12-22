import { h, tx } from './dom.ts';
import type { UIHost } from './host.ts';
import { t } from './i18n.ts';
import { icon, type IconName } from './icons.ts';

/** `?touch` in the address shows the thumb controls on any machine. */
export const isTouch = (): boolean => /[?&]touch\b/.test(location.search) || (typeof matchMedia === 'function' && matchMedia('(hover: none) and (pointer: coarse)').matches);
export interface TouchEvents { map(): void; menu(): void; sky(): void; photo(): void; gesture(): void; /** The picture was pressed and held: what is that building? */ names(): void; /** A short tap that did not move. */ tap(): void; /** Get off the bicycle. */ off(): void }

/** Thumb controls: a stick that appears where the left thumb lands, looking with the right, and a few buttons. */
export class TouchPad {
  readonly el: HTMLElement; private base = h('div', { class: 'stick' }, h('i')); private move = -1; private look = -1; private ox = 0; private oy = 0; private lx = 0; private ly = 0; private hold = 0; private far = 0; private t0 = 0; private left: HTMLElement; private right: HTMLElement;
  constructor(private host: UIHost, on: TouchEvents) {
    const b = (ic: IconName, label: string, go: () => void, cls = 'tb') => h('button', { type: 'button', class: cls, 'aria-label': label, onclick: go }, icon(ic)), field = h('div', { class: 'tfield' }); this.left = h('div', { class: 'thumb l used' }, icon('walk'), tx('span', 'touch.move')); this.right = h('div', { class: 'thumb r used' }, icon('locate'), tx('span', 'touch.look'));
    this.el = h('div', { class: 'touch' }, field, this.left, this.right, this.base, h('div', { class: 'tbar' }, b('map', t('hud.map'), on.map, 'tb to-map'), b('sky', t('hud.time'), on.sky), b('camera', t('hud.photo'), on.photo), host.play ? b('wave', t('hud.gesture'), on.gesture) : null, b('menu', t('hud.menu'), on.menu)), b('jump', t('touch.jump'), () => host.controls.jump(), 'tb jump'),
      host.controls.bell ? b('bell', t('touch.bell'), () => host.controls.bell?.(), 'tb bell') : null, h('button', { type: 'button', class: 'tb off', onclick: on.off }, icon('walk'), tx('span', 'touch.off')));
    field.addEventListener('pointerdown', (e) => {
      field.setPointerCapture(e.pointerId); this.far = 0; this.t0 = performance.now(); clearTimeout(this.hold); this.hold = window.setTimeout(() => { if (this.far < 9) on.names(); }, 450);
      if (e.clientX < innerWidth * 0.45 && this.move < 0) { this.move = e.pointerId; this.ox = e.clientX; this.oy = e.clientY; this.base.style.transform = `translate(${e.clientX}px,${e.clientY}px)`; this.push(0, 0); } else if (this.look < 0) { this.look = e.pointerId; this.lx = e.clientX; this.ly = e.clientY; }
    });
    field.addEventListener('pointermove', (e) => {
      if (e.pointerId === this.move) { this.far = Math.max(this.far, Math.hypot(e.clientX - this.ox, e.clientY - this.oy)); if (this.far > 5) this.base.classList.add('on'); if (this.far > 24) this.left.classList.add('used'); this.push(e.clientX - this.ox, e.clientY - this.oy); }
      else if (e.pointerId === this.look) { this.far += Math.hypot(e.clientX - this.lx, e.clientY - this.ly); if (this.far > 40) this.right.classList.add('used'); this.host.controls.touchLook(e.clientX - this.lx, e.clientY - this.ly); this.lx = e.clientX; this.ly = e.clientY; }
    });
    for (const n of ['pointerup', 'pointercancel'] as const) field.addEventListener(n, (e) => { clearTimeout(this.hold); if (n === 'pointerup' && this.far < 9 && performance.now() - this.t0 < 350) on.tap(); if (e.pointerId === this.move) this.release(); if (e.pointerId === this.look) this.look = -1; });
  }
  /** On the very first visit, and after the help page: where the thumbs go. Each circle leaves when its thumb has been there, at the latest after twenty seconds. */
  teach(done: () => void): void { for (const e of [this.left, this.right]) e.classList.remove('used'); setTimeout(() => { for (const e of [this.left, this.right]) e.classList.add('used'); done(); }, 20000); }
  /** On the bicycle the thumb finds a bell and the way off beside the button that jumps. */
  ride(on: boolean): void { this.el.classList.toggle('riding', on); }
  release(): void { clearTimeout(this.hold); this.move = this.look = -1; this.base.classList.remove('on'); this.host.controls.touchMove(0, 0, false); }
  private push(dx: number, dy: number): void { const R = 52, d = Math.hypot(dx, dy), k = d > R ? R / d : 1; (this.base.firstElementChild as HTMLElement).style.transform = `translate(${dx * k}px,${dy * k}px)`; const run = d > R * 1.5; this.base.classList.toggle('run', run); this.host.controls.touchMove(d < 6 ? 0 : (dx * k) / R, d < 6 ? 0 : (-dy * k) / R, run); }
}
