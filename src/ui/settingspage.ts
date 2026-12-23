import { device, highest } from '../core/quality.ts';
import type { QualityTier } from '../core/types.ts';
import type { App, Page } from './app.ts';
import { clamp, h, roving } from './dom.ts';
import type { AudioBus } from './host.ts';
import { t, type Key } from './i18n.ts';
import { icon } from './icons.ts';
import { cap } from './keycaps.ts';
import { unitsOf, type Settings } from './store.ts';

type Control = HTMLElement;
/** One choice out of a few. */
export function segmented<T extends string | number>(label: string, options: [T, string][], value: T, on: (v: T) => void, cls = 'segs'): Control {
  const el = h('div', { class: cls, role: 'radiogroup', 'aria-label': label }, options.map(([v, text]) => h('button', { type: 'button', class: 'seg', role: 'radio', 'aria-checked': String(v === value), tabindex: v === value ? '0' : '-1', 'data-v': v, onclick: () => { for (const b of el.children) { const me = (b as HTMLElement).dataset.v === String(v); b.setAttribute('aria-checked', String(me)); (b as HTMLElement).tabIndex = me ? 0 : -1; } on(v); } }, text)));
  roving(el, '.seg'); return el;
}
export function slider(label: string, min: number, max: number, step: number, value: number, show: (v: number) => string, on: (v: number) => void, done?: () => void): Control {
  const out = h('output', null, show(value)), input = h('input', { type: 'range', min, max, step, 'aria-label': label, 'aria-valuetext': show(value) }); input.value = String(value);
  const paint = () => input.style.setProperty('--at', `${((Number(input.value) - min) / (max - min)) * 100}%`); paint();
  input.addEventListener('input', () => { const v = Number(input.value); out.textContent = show(v); input.setAttribute('aria-valuetext', show(v)); paint(); on(v); }); if (done) input.addEventListener('change', done); const box = h('div', { class: 'range' }, input, out); finger(box, input, min, max, step); return box;
}
/**
 * A browser sets a slider to where the finger comes down, even when the finger only wants to push the page. So under a finger the row around it listens instead (base.css takes the slider itself away from it):
 * nothing happens until the finger goes sideways, or is lifted where it came down.
 */
function finger(box: HTMLElement, input: HTMLInputElement, min: number, max: number, step: number): void {
  let id = -1, x0 = 0, v0 = 0, slides = false; const track = () => { const r = input.getBoundingClientRect(); return { left: r.left + 13, width: Math.max(1, r.width - 26) }; };
  const set = (v: number) => { const q = String(Number((clamp(Math.round((v - min) / step) * step + min, min, max)).toFixed(4))); if (q !== input.value) { input.value = q; input.dispatchEvent(new Event('input')); } };
  box.addEventListener('pointerdown', (e) => { const t = track(); if (e.target === input || id >= 0 || e.clientX < t.left - 24 || e.clientX > t.left + t.width + 24) return; id = e.pointerId; x0 = e.clientX; v0 = Number(input.value); slides = false; });
  box.addEventListener('pointermove', (e) => { if (e.pointerId !== id) return; if (!slides) { if (Math.abs(e.clientX - x0) < 5) return; slides = true; x0 = e.clientX; box.setPointerCapture(id); } set(v0 + ((e.clientX - x0) / track().width) * (max - min)); });
  const end = (e: PointerEvent) => { if (e.pointerId !== id) return; id = -1; if (e.type === 'pointercancel') return; if (!slides) { const t = track(); set(min + ((e.clientX - t.left) / t.width) * (max - min)); } input.dispatchEvent(new Event('change')); }; box.addEventListener('pointerup', end); box.addEventListener('pointercancel', end);
}
export function toggle(label: string, value: boolean, on: (v: boolean) => void): Control { const b = h('input', { type: 'checkbox', role: 'switch', checked: value, 'aria-label': label, onchange: () => on(b.checked) }); return h('label', { class: 'check' }, b, h('i', { 'aria-hidden': 'true' })); }

/** From smooth to fine. */
const ORDER: readonly QualityTier[] = ['mini', 'low', 'medium', 'high', 'ultra'];
/** By hand one may go a step beyond what suits a device by itself: the finest of all would get the page closed on a phone. In a browser that is only slow to begin, everything is open. */
const finest = (): number => (device.speed?.single ? 4 : Math.min(4, ORDER.indexOf(highest()) + 1));
/** How fine the picture is: automatic, with what that means here and now, and for everybody else two plain words. `help` says it in a sentence. */
function fineness(app: App, help: HTMLElement, take: (v: Settings['quality']) => void): Control {
  const s = app.settings, auto = () => s.quality === 'auto' || s.quality === 'pictures', at = () => ORDER.indexOf(auto() ? app.host.quality.tier : (s.quality as QualityTier)), now = h('output', { 'aria-live': 'polite' }); let told = '';
  const go = (v: Settings['quality']) => { take(v); requestAnimationFrame(paint); }, step = (d: number) => { const i = at() + d; if (i >= 0 && i <= Math.max(finest(), at())) go(ORDER[i]); }, b = (v: string, on: () => void, ...in_: (Node | string)[]) => h('button', { type: 'button', class: 'seg', 'data-v': v, onclick: on }, in_);
  const whole = b('auto', () => go('auto'), t('set.auto')), less = b('smoother', () => step(-1), icon('minus'), h('span', null, t('set.smoother'))), more = b('finer', () => step(1), h('span', null, t('set.finer')), icon('plus')), el = h('div', { class: 'finer', role: 'group', 'aria-label': t('set.quality') }, whole, less, now, more);
  function paint(): void {
    const i = at(), own = !auto(), key = `${own} ${i}`; if (key === told) return; told = key; const tier = t(`set.${ORDER[i]}`); now.textContent = tier; el.classList.toggle('own', own); whole.setAttribute('aria-pressed', String(!own)); less.setAttribute('aria-disabled', String(i <= 0)); more.setAttribute('aria-disabled', String(i >= finest()));
    help.textContent = t(own ? 'set.byHand' : 'set.autoNow', { tier }); if (device.speed?.single) help.append(h('span', { class: 'help-more' }, t('set.single')));
  }
  paint(); const again = setInterval(() => { if (el.isConnected) paint(); else clearInterval(again); }, 700); return el; // automatic may think better of it while the page is open
}

export function settingsPage(app: App, setLanguage: (l: 'en' | 'zh') => void): Page {
  const s = app.settings, save = app.save.bind(app), help = h('p', { class: 'help' }), way = h('p', { class: 'help' }, t(app.pictures ? 'set.picturesHelp' : 'set.visitHelp')), pct = (v: number) => `${Math.round(v * 100)}%`;
  const row = (key: Key, control: Control, extra?: HTMLElement) => h('div', { class: `row${/\b(segs|finer)\b/.test(control.className) ? ' choice' : control.classList.contains('check') ? ' flip' : ''}${extra ? ' told' : ''}` }, h('div', { class: 'row-l' }, h('span', { class: 'row-name' }, t(key)), extra ?? null), control);
  // Between the living campus and its pictures the page starts again: not by a slip of the arrow keys, so a button says it once more.
  const take = (v: Settings['quality']): void => { if (s.quality === v) app.host.quality.set(v); /* the address or the device had chosen */ else save((q) => { q.quality = v; }); app.sound('tick'); };
  const chosen = (v: 'auto' | 'pictures'): void => { const other = v === 'pictures'; app.sound('tick'); if (other === app.pictures) { way.textContent = t(other ? 'set.picturesHelp' : 'set.visitHelp'); return; } way.replaceChildren(`${t(other ? 'set.picturesHelp' : 'set.walkHelp')} `, h('button', { type: 'button', class: 'link', onclick: () => take(v) }, t(other ? 'set.toPictures' : 'set.toWalk'))); };
  const volume = (bus: AudioBus) => row(`set.${bus}`, slider(t(`set.${bus}`), 0, 1, 0.05, s.volume[bus], pct, (v) => save((q) => { q.volume[bus] = v; }), () => app.sound('tick')));
  const music = () => row('set.music', slider(t('set.music'), 0, 1, 0.05, s.music ? s.volume.music : 0, pct, (v) => save((q) => { q.music = v > 0; if (v > 0) q.volume.music = v; }), () => app.sound('tick')));
  const block = (key: Key, ...rows: (HTMLElement | null)[]) => h('section', { class: 'block' }, h('h3', null, t(key)), rows);
  const full = document.fullscreenEnabled ? row('set.full', toggle(t('set.full'), !!document.fullscreenElement, (v) => { void (v ? document.documentElement.requestFullscreen() : document.exitFullscreen()).catch(() => undefined); })) : null;
  return { el: h('div', { class: 'pg scroll' }, h('div', { class: 'sheet-wide' }, h('header', { class: 'intro' }, h('h2', { tabindex: '-1' }, t('set.title'))), h('div', { class: 'blocks' },
    block('set.picture',
      app.pictures ? null : row('set.quality', fineness(app, help, take), help),
      app.living || !app.pictures ? row('set.visit', segmented(t('set.visit'), [['auto', t('set.in3d')], ['pictures', t('set.pictures')]], app.pictures ? 'pictures' : 'auto', chosen), way) : null,
      row('set.fov', slider(t('set.fov'), 50, 90, 1, s.fov, (v) => `${v}°`, (v) => save((q) => { q.fov = v; }))),
      row('set.hud', segmented(t('set.hud'), [['full', t('set.hudFull')], ['quiet', t('set.hudQuiet')], ['off', t('off')]], s.hud, (v) => { save((q) => { q.hud = v; }); app.sound('tick'); }), h('p', { class: 'help' }, t('set.hudHelp'))),
      row('set.names', segmented(t('set.names'), [['hold', cap(t(app.touch ? 'set.namesTouch' : 'set.namesHold'))], ['always', t('set.namesAlways')]], s.names, (v) => { save((q) => { q.names = v; }); app.sound('tick'); })), full),
    app.silent ? null : block('set.sound', volume('master'), music(), volume('nature'), volume('people'), volume('steps'), volume('ui')),
    app.pictures ? null : block('set.controls', row('set.sens', slider(t('set.sens'), 0.3, 2.5, 0.05, s.sensitivity, (v) => v.toFixed(2), (v) => save((q) => { q.sensitivity = v; }))), row('set.invert', toggle(t('set.invert'), s.invertY, (v) => { save((q) => { q.invertY = v; }); app.sound('tick'); }))),
    block('set.reading', row('language', segmented(t('language'), [['en', 'English'], ['zh', '中文']], s.lang, setLanguage)),
      row('set.text', slider(t('set.text'), 0.9, 2, 0.05, s.text, pct, (v) => save((q) => { q.text = v; }))),
      row('set.units', segmented(t('set.units'), [['m', t('set.metres')], ['ft', t('set.feet')]], unitsOf(s), (v) => { save((q) => { q.units = v; }); app.sound('tick'); })),
      row('set.motion', segmented(t('set.motion'), [['auto', t('set.motionAuto')], ['reduced', t('on')], ['full', t('off')]], s.motion, (v) => { save((q) => { q.motion = v; }); app.sound('tick'); })))))) };
}
