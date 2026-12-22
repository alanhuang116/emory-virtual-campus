import type { QualityTier } from '../core/types.ts';
import type { App, Page } from './app.ts';
import { h, roving } from './dom.ts';
import type { AudioBus } from './host.ts';
import { getLang, t, type Key } from './i18n.ts';
import { unitsOf } from './store.ts';

type Control = HTMLElement;
/** One choice out of a few. */
export function segmented<T extends string | number>(label: string, options: [T, string][], value: T, on: (v: T) => void, cls = 'segs'): Control {
  const el = h('div', { class: cls, role: 'radiogroup', 'aria-label': label }, options.map(([v, text]) => h('button', { type: 'button', class: 'seg', role: 'radio', 'aria-checked': String(v === value), tabindex: v === value ? '0' : '-1', 'data-v': v, onclick: () => { for (const b of el.children) { const me = (b as HTMLElement).dataset.v === String(v); b.setAttribute('aria-checked', String(me)); (b as HTMLElement).tabIndex = me ? 0 : -1; } on(v); } }, text)));
  roving(el, '.seg'); return el;
}
export function slider(label: string, min: number, max: number, step: number, value: number, show: (v: number) => string, on: (v: number) => void, done?: () => void): Control {
  const out = h('output', null, show(value)), input = h('input', { type: 'range', min, max, step, 'aria-label': label, 'aria-valuetext': show(value) }); input.value = String(value);
  const paint = () => input.style.setProperty('--at', `${((Number(input.value) - min) / (max - min)) * 100}%`); paint();
  input.addEventListener('input', () => { const v = Number(input.value); out.textContent = show(v); input.setAttribute('aria-valuetext', show(v)); paint(); on(v); }); if (done) input.addEventListener('change', done); return h('div', { class: 'range' }, input, out);
}
export function toggle(label: string, value: boolean, on: (v: boolean) => void): Control { const b = h('input', { type: 'checkbox', role: 'switch', checked: value, 'aria-label': label, onchange: () => on(b.checked) }); return h('label', { class: 'check' }, b, h('i', { 'aria-hidden': 'true' })); }

export function settingsPage(app: App, setLanguage: (l: 'en' | 'zh') => void): Page {
  const s = app.settings, save = app.save.bind(app), help = h('p', { class: 'help' }), pct = (v: number) => `${Math.round(v * 100)}%`;
  const row = (key: Key, control: Control, extra?: HTMLElement) => h('div', { class: 'row' }, h('div', { class: 'row-l' }, h('span', { class: 'row-name' }, t(key)), extra ?? null), control);
  const tier = () => { const now = app.host.quality.tier; help.textContent = app.settings.quality === 'auto' ? `${t('set.autoNow', { tier: t(`set.${now}`) })}${getLang() === 'zh' ? '。' : '. '}${t('set.qualityHelp')}` : t('set.qualityHelp'); }; tier();
  const volume = (bus: AudioBus) => row(`set.${bus}`, slider(t(`set.${bus}`), 0, 1, 0.05, s.volume[bus], pct, (v) => save((q) => { q.volume[bus] = v; }), () => app.sound('tick')));
  const music = () => row('set.music', slider(t('set.music'), 0, 1, 0.05, s.music ? s.volume.music : 0, pct, (v) => save((q) => { q.music = v > 0; if (v > 0) q.volume.music = v; }), () => app.sound('tick')));
  const block = (key: Key, ...rows: (HTMLElement | null)[]) => h('section', { class: 'block' }, h('h3', null, t(key)), rows);
  const full = document.fullscreenEnabled ? row('set.full', toggle(t('set.full'), !!document.fullscreenElement, (v) => { void (v ? document.documentElement.requestFullscreen() : document.exitFullscreen()).catch(() => undefined); })) : null;
  return { el: h('div', { class: 'pg scroll' }, h('div', { class: 'sheet-wide' }, h('header', { class: 'intro' }, h('h2', { tabindex: '-1' }, t('set.title'))), h('div', { class: 'blocks' },
    block('set.picture',
      row('set.quality', segmented(t('set.quality'), (['auto', 'low', 'medium', 'high', 'ultra'] as (QualityTier | 'auto')[]).map((q) => [q, t(`set.${q}`)]), s.quality, (v) => { save((q) => { q.quality = v; }); app.sound('tick'); requestAnimationFrame(tier); }), help),
      row('set.fov', slider(t('set.fov'), 50, 90, 1, s.fov, (v) => `${v}°`, (v) => save((q) => { q.fov = v; }))),
      row('set.hud', segmented(t('set.hud'), [['full', t('set.hudFull')], ['quiet', t('set.hudQuiet')], ['off', t('off')]], s.hud, (v) => { save((q) => { q.hud = v; }); app.sound('tick'); }), h('p', { class: 'help' }, t('set.hudHelp'))),
      row('set.names', segmented(t('set.names'), [['hold', t(app.touch ? 'set.namesTouch' : 'set.namesHold')], ['always', t('set.namesAlways')]], s.names, (v) => { save((q) => { q.names = v; }); app.sound('tick'); })), full),
    block('set.sound', volume('master'), music(), volume('nature'), volume('people'), volume('steps'), volume('ui')),
    block('set.controls', row('set.sens', slider(t('set.sens'), 0.3, 2.5, 0.05, s.sensitivity, (v) => v.toFixed(2), (v) => save((q) => { q.sensitivity = v; }))), row('set.invert', toggle(t('set.invert'), s.invertY, (v) => { save((q) => { q.invertY = v; }); app.sound('tick'); }))),
    block('set.reading', row('language', segmented(t('language'), [['en', 'English'], ['zh', '中文']], s.lang, setLanguage)),
      row('set.text', slider(t('set.text'), 0.9, 1.35, 0.05, s.text, pct, (v) => save((q) => { q.text = v; }))),
      row('set.units', segmented(t('set.units'), [['m', t('set.metres')], ['ft', t('set.feet')]], unitsOf(s), (v) => { save((q) => { q.units = v; }); app.sound('tick'); })),
      row('set.motion', segmented(t('set.motion'), [['auto', t('set.motionAuto')], ['reduced', t('on')], ['full', t('off')]], s.motion, (v) => { save((q) => { q.motion = v; }); app.sound('tick'); })))))) };
}
