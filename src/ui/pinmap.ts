import type { PinMap } from '../play/contracts.ts';
import type { App } from './app.ts';
import { h } from './dom.ts';

/** The big map, on which a place has to be pointed out: the visitor puts a pin on it, says that this is his answer, and sees where it really was. */
export class PinScreen {
  readonly el = h('section', { class: 'pins', role: 'dialog', 'aria-modal': 'true', tabindex: '-1' });
  constructor(private app: App, private map: PinMap) {}
  /** Something on it has changed. */ look(): void {}
  /** One step back: to the campus, for another look. */ back(): void { if (!this.map.result) { this.map.shut(); this.app.pinned(); } }
  dispose(): void { this.el.remove(); }
}
