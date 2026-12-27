import { Flag, h, tx } from './dom.ts';
import type { Key } from './i18n.ts';
import { icon, type IconName } from './icons.ts';
import { press, type Eyes } from './press.ts';

/** What the visitor plays with; it decides what the card shows. */
export type Hands = 'mouse' | 'pad' | 'touch';
/** How one walks, a gesture, through whose eyes one looks, and the map, which also takes one anywhere at once. */
export type Step = 'go' | 'act' | 'see' | 'map';
const STEPS: readonly Step[] = ['go', 'act', 'see', 'map'], ALL = STEPS.length, KEY: Record<Step, string> = { go: 'W A S D', act: 'Q', see: 'V', map: 'M' }, SIGN: Record<Step, IconName> = { go: 'walk', act: 'wave', see: 'eye', map: 'map' };
/** The four keys that walk, and those with the arrows that do the same. */
const CROSS = 'WASD', ARROWS = ['ArrowUp', 'ArrowLeft', 'ArrowDown', 'ArrowRight'];
/** Seconds: how long he walks until that is learned, how long the tick stands, how long the last words. A step that nobody tries goes by itself; whoever has not moved yet may take his time. */
const WALKS = 1.1, TICK = 0.7, LAST = 6, PATIENCE = [45, 14, 14, 16];

/**
 * The first visit: four things and no more, one after the other, each of them learned by doing it. Nothing is held back meanwhile, they may be done in any order,
 * what he does not care for goes by itself, and one key or one touch ends all of it. The yellow line on top of the plate shows in four parts how far it has come.
 */
export class Lesson {
  readonly el: HTMLElement; private way = h('div', { class: 'ls-way' }, STEPS.map(() => h('i'))); private sign = h('div', { class: 'ls-sign' }); private words = h('div', { class: 'ls-words', role: 'status', 'aria-live': 'polite' }); private skipper: HTMLElement;
  private shown: Flag; private good: Flag; /** The step that is taught now, ALL for the last words, −1 when it is over. */ private at = -1; private known = STEPS.map(() => false); private gone = 0; private tick = 0; private left = 0; private hands: Hands = 'mouse';
  constructor(private on: { eyes: Eyes; key(k: string): HTMLElement; /** Learned, or not wanted. */ over(): void; /** What the thumbs should see. */ point(step: Step | null): void }) {
    this.skipper = h('button', { type: 'button', class: 'ls-skip', tabindex: '-1', 'data-hand': 'skip' }, tx('span', 'lesson.skip'), on.key('Enter')); this.el = h('div', { class: 'lesson' }, this.way, this.sign, this.words, this.skipper);
    this.shown = new Flag(this.el, 'on'); this.good = new Flag(this.el, 'good'); press(this.skipper, { tap: () => this.skip() }, on.eyes);
  }
  get active(): boolean { return this.at >= 0; }
  /** It can be seen, and there is something to skip. */ get open(): boolean { return this.shown.on && this.at < ALL; }
  start(): void { this.known = STEPS.map(() => false); this.gone = this.tick = 0; this.turn(0); for (const n of ['keydown', 'keyup'] as const) addEventListener(n, this.keys, true); }
  /** The keys light up under his fingers. */
  private keys = (e: KeyboardEvent): void => { const c = e.code, i = ARROWS.indexOf(c), k = i >= 0 ? CROSS[i] : c.startsWith('Key') ? c[3] : ''; if (k) this.sign.querySelector(`[data-k=${k}]`)?.classList.toggle('down', e.type === 'keydown'); };
  /** He has done it: at once when it is taught just now, otherwise it is not taught any more. */
  did(step: Step): void { const i = STEPS.indexOf(step); if (this.at < 0 || this.known[i]) return; this.known[i] = true; this.fill(i, 1); if (i === this.at) { this.good.set(true); this.tick = TICK; } }
  /** Away with it, for good. */
  skip(): void { if (this.at >= 0) this.end(); }
  private end(): void { this.at = -1; this.shown.set(false); this.on.point(null); for (const n of ['keydown', 'keyup'] as const) removeEventListener(n, this.keys, true); this.on.over(); }
  private fill(i: number, q: number): void { (this.way.children[i] as HTMLElement).style.setProperty('--q', String(q)); }
  private turn(to: number): void { this.at = to; this.tick = 0; this.good.set(false); this.left = PATIENCE[to] ?? LAST; [...this.way.children].forEach((e, i) => { e.classList.toggle('at', i === to); this.fill(i, this.known[i] ? 1 : 0); }); this.paint(); }
  /** On to the next thing he does not know yet; after the last one a word on how to go on, for whoever has tried anything. */
  private next(): void { let i = this.at + 1; while (i < ALL && this.known[i]) i++; if (i > ALL || (i === ALL && !this.known.includes(true))) this.end(); else this.turn(i); }
  /** What it shows depends on what he holds in his hands. */
  with(hands: Hands): void { if (hands === this.hands) return; this.hands = hands; if (this.at >= 0) this.paint(); }
  private paint(): void {
    const { hands, at, on } = this, step = STEPS[at] as Step | undefined, touch = hands === 'touch'; this.skipper.hidden = !step; on.point(touch && step ? step : null);
    this.sign.replaceChildren(!step ? icon('check') : touch ? icon(SIGN[step]) : step === 'go' && hands === 'mouse' ? h('div', { class: 'ls-cross' }, [...CROSS].map((k) => on.key(k))) : on.key(KEY[step]));
    this.words.replaceChildren(tx('b', `lesson.${step ?? 'end'}` as Key), tx('span', (step === 'go' || step === 'map' ? `lesson.${step}.${hands}` : step ? `lesson.${step}.how` : `lesson.end.${this.known[2] ? 'back.' : ''}${hands}`) as Key));
  }
  /** Every frame. `can`: nothing else is going on that needs his eyes or this place. `walks`: on his own feet, by his own will. */
  update(dt: number, can: boolean, walks: boolean): void {
    if (this.at < 0) return; if (!can) { if (this.tick > 0) this.next(); this.shown.set(false); return; } this.shown.set(true);
    if (this.tick > 0) { if ((this.tick -= dt) <= 0) this.next(); return; }
    if (walks && !this.known[0]) { const was = Math.floor((this.gone / WALKS) * 4); this.gone += dt; const now = Math.floor((this.gone / WALKS) * 4); if (now > 3) this.did('go'); else if (now > was) this.fill(0, (now + 0.6) / 4); }
    if (this.tick <= 0 && (this.left -= dt) <= 0) { if (this.at >= ALL) this.end(); else this.next(); }
  }
}
