import { h } from './dom.ts';

/**
 * What is printed on the keys. The campus goes by where a key lies: W A S D is a cross under the left hand everywhere, but on a French keyboard Z Q S D is printed there, and its M lies beside the L.
 * So the four that walk are called by what is printed on them, and every other key keeps its letter, wherever that lies, unless the key with this letter already walks or does something else.
 */
type Board = Readonly<Record<string, string>>;
const WALK = /^Key[WASD]$/, OWN = /^Key[EMVPTHGNZQBCF]$/, US: Board = {}, FRENCH: Board = { KeyQ: 'A', KeyW: 'Z', KeyA: 'Q', KeyZ: 'W', KeyM: ',', Semicolon: 'M' }, GERMAN: Board = { KeyY: 'Z', KeyZ: 'Y' };

/** A first guess by the visitor's language. Canada writes French on the American keyboard, Switzerland on the German one. */
function guess(l: string): Board { return /^(fr(?!-(ca|ch))|nl-be)/i.test(l) ? FRENCH : /^(de|cs|sk|sl|hu|hr|bs|lb|(fr|it)-ch)\b/i.test(l) ? GERMAN : US; }
let board = guess(navigator.languages?.[0] ?? navigator.language ?? ''), sure = false; const seen: Record<string, string> = {}, tell: (() => void)[] = [];
const on = (b: Board, code: string): string => b[code] ?? (/^Key[A-Z]$/.test(code) ? code[3] : ''), printed = (code: string): string => on(board, code);
const lies = (letter: string): string => Object.keys(board).find((c) => board[c] === letter) ?? (printed(`Key${letter}`) === letter ? `Key${letter}` : '');
function set(b: Board): void { if (JSON.stringify(b) === JSON.stringify(board)) return; board = b; for (const f of tell) f(); }

/** The single capitals in a text, as they are called on this keyboard: "W A S D" is "Z Q S D" in France. */
export const cap = (text: string): string => (board === US ? text : text.replace(/\b[A-Z]\b/g, (k) => { const own = `Key${k}`, at = lies(k); return !WALK.test(own) && (at === own || (at && !WALK.test(at) && !OWN.test(at))) ? k : printed(own) || k; }));
/** A key in a text or a list. It follows when it turns out what keyboard this is. */
export const kbd = (k: string): HTMLElement => h('kbd', { 'data-cap': k }, cap(k));
export function recap(root: ParentNode): void { for (const e of root.querySelectorAll<HTMLElement>('[data-cap]')) e.textContent = cap(e.dataset.cap!); }

/** Everybody else listens to where a key lies, so a letter that lies elsewhere here is passed on as the key it is meant to be. Programs that type for somebody often say only the letter; for them it is the same. */
function through(e: KeyboardEvent): void {
  const el = e.target as HTMLInputElement | null; if (!e.isTrusted || e.ctrlKey || e.metaKey || e.altKey || !e.key || (el && /^(input|textarea|select)$/i.test(el.tagName ?? '') && !/range|checkbox|radio/.test(el.type))) return;
  const l = e.key.length === 1 ? e.key.toUpperCase() : '', own = `Key${l}`, { code } = e; if (/^[A-Z]$/.test(l)) learn(code, l);
  const to = code ? (OWN.test(own) && code !== own && !WALK.test(code) && !OWN.test(code) ? own : '') : /^[A-Z]$/.test(l) ? own : /^\d$/.test(l) ? `Digit${l}` : l === ' ' ? 'Space' : e.key === 'Shift' ? 'ShiftLeft' : /^Arrow/.test(e.key) ? e.key : ''; if (!to) return;
  e.stopImmediatePropagation(); if (!(el ?? window).dispatchEvent(new KeyboardEvent(e.type, { key: e.key, code: to, location: e.location, repeat: e.repeat, shiftKey: e.shiftKey, bubbles: true, cancelable: true, composed: true }))) e.preventDefault();
}
/** Where the browser does not tell what is printed, the first letters that are pressed do. */
function learn(code: string, letter: string): void { if (sure || !code || printed(code) === letter) return; seen[code] = letter; set([US, FRENCH, GERMAN].find((b) => Object.keys(seen).every((c) => on(b, c) === seen[c])) ?? { ...board, ...seen }); }

/** `change` is called when the keys turn out to be called otherwise than they have been so far. */
export function keyboard(change: () => void): void {
  tell.push(change); addEventListener('keydown', through, true); addEventListener('keyup', through, true);
  const k = (navigator as unknown as { keyboard?: { getLayoutMap?(): Promise<Iterable<[string, string]>> } }).keyboard; // Chrome and Edge know
  void k?.getLayoutMap?.().then((m) => { const all = [...m].map(([c, v]): [string, string] => [c, v.toUpperCase()]), latin = all.filter(([, v]) => /^[A-Z]$/.test(v)); if (latin.length > 20) { sure = true; const b = Object.fromEntries(all.filter(([c, v]) => /^[!-~]$/.test(v) && on(US, c) !== v && (/^Key/.test(c) || /^[A-Z]$/.test(v)))); set(Object.keys(b).length ? b : US); } else if (all.length > 20) { sure = true; set(US); /* Russian, Greek, Hebrew: the Latin letters stand on the same keys as in America */ } }).catch(() => undefined);
}
