import { Flag, h, Said } from './dom.ts';
import type { Text } from './host.ts';
import { pick } from './i18n.ts';
import { icon } from './icons.ts';
import { type Eyes, press } from './press.ts';

/**
 * The way out of a game. It stands there from the first moment to the last, for nobody remembers after ten minutes which key it was. With a mouse at the upper right, where everybody looks for it, together with its key; beside the open menu as well, where the pointer is free.
 * With thumbs under the row of buttons at the top, where none of them comes upon it by accident.
 */
export class ExitButton {
  readonly el: HTMLButtonElement; private word = h('span'); private said = new Said(this.word); private shows: Flag;
  constructor(key: HTMLElement, tap: () => void, eyes: Eyes) {
    this.el = h('button', { type: 'button', class: 'quit', tabindex: '-1', 'data-hand': 'exit' }, icon('close'), this.word, key); this.shows = new Flag(this.el, 'on');
    press(this.el, { tap }, eyes); this.el.addEventListener('mousedown', (e) => e.preventDefault()); /* it never takes the focus, or the space bar would press it once more */
  }
  get on(): boolean { return this.shows.on; }
  /** What it says; null: nothing is being played. */
  set(words: Text | null): void { this.shows.set(!!words); if (words) this.said.set(pick(words)); }
}
