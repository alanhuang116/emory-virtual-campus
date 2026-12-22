import { clamp, h } from './dom.ts';
import type { UIHost } from './host.ts';
import { getLang, pick, t } from './i18n.ts';
import { icon } from './icons.ts';
import { segmented, slider } from './settingspage.ts';

const FRAMES: [string, number][] = [['photo.full', 0], ['3:2', 1.5], ['16:9', 16 / 9], ['1:1', 1], ['4:5', 0.8], ['9:16', 9 / 16]];
let ratio = 0, thirds = false; // remembered while the page is open

/** Photo mode: only a slim bar, the frame and, if wanted, thirds. The free camera itself belongs to the host. */
export class PhotoMode {
  readonly el: HTMLElement; private frame = h('div', { class: 'ph-frame' }); private cap = h('p', { class: 'ph-cap', 'aria-live': 'polite' }); private capT = 0; private shot: HTMLButtonElement; private busy = false; private ro: ResizeObserver; private zoom: HTMLElement;
  constructor(private host: UIHost, touch: boolean, private on: { leave(): void; sky(): void; saved(ok: boolean): void; shutter(): void }) {
    const wide = 85, tele = 12; this.zoom = slider(t('photo.zoom'), 0, 1, 0.01, Math.log(wide / clamp(host.photo.fov, tele, wide)) / Math.log(wide / tele), (v) => `${Math.round(18 / Math.tan((wide * (tele / wide) ** v * Math.PI) / 360) * (24 / 36))} mm`, (v) => { host.photo.fov = wide * (tele / wide) ** v; });
    const grid = h('button', { type: 'button', class: 'tool', 'aria-pressed': String(thirds), title: t('photo.grid'), 'aria-label': t('photo.grid'), onclick: () => { thirds = !thirds; grid.setAttribute('aria-pressed', String(thirds)); this.lay(); } }, icon('grid'));
    this.shot = h('button', { type: 'button', class: 'shutter', 'aria-label': t('photo.take'), title: t('photo.take'), onclick: () => void this.take() }, h('i'));
    this.el = h('div', { class: 'photo' }, this.frame, h('div', { class: 'ph-bar', role: 'toolbar', 'aria-label': t('photo.title') },
      h('div', { class: 'ph-l' }, h('div', { class: 'ph-zoom' }, icon('search'), this.zoom), segmented(t('photo.frame'), FRAMES.map(([k, v]) => [v, k.startsWith('photo.') ? t('photo.full') : k]), ratio, (v) => { ratio = v; this.lay(); }), grid), this.shot,
      h('div', { class: 'ph-r' }, h('button', { type: 'button', class: 'tool wide', onclick: () => on.sky() }, icon('sky'), h('span', null, t('hud.time'))), h('button', { type: 'button', class: 'tool wide', onclick: () => on.leave() }, icon('close'), h('span', null, t('photo.leave')), h('kbd', null, 'P')))), h('p', { class: 'ph-hint' }, t(touch ? 'photo.hint.touch' : 'photo.hint')), this.cap);
    this.ro = new ResizeObserver(() => this.lay()); this.ro.observe(this.el); setTimeout(() => this.el.querySelector('.ph-hint')?.classList.add('out'), 7000);
  }
  focus(): void { this.shot.focus({ preventScroll: true }); }
  dispose(): void { this.ro.disconnect(); clearTimeout(this.capT); this.el.remove(); }
  /** What is in the picture just taken, for a few seconds. */
  private caption(): void {
    const names = [...new Set((this.host.play?.photographed(this.part())?.names ?? []).map((n) => pick(n)))].slice(0, 5); clearTimeout(this.capT); this.cap.classList.toggle('on', names.length > 0); if (!names.length) return;
    this.cap.textContent = t('photo.with', { names: names.join(getLang() === 'zh' ? '、' : ', ') }); this.capT = window.setTimeout(() => this.cap.classList.remove('on'), 8000);
  }
  /** The part of the view that will be in the picture, in fractions. */
  private part(): { w: number; h: number } { const W = this.el.clientWidth || 1, H = this.el.clientHeight || 1, r = ratio || W / H; return W / H > r ? { w: (H * r) / W, h: 1 } : { w: 1, h: W / r / H }; }
  private lay(): void { const p = this.part(); this.frame.style.width = `${p.w * 100}%`; this.frame.style.height = `${p.h * 100}%`; this.frame.classList.toggle('cut', ratio > 0); this.frame.classList.toggle('thirds', thirds); }
  async take(): Promise<void> {
    if (this.busy) return; this.busy = true; this.on.shutter(); this.el.classList.remove('flash'); void this.el.offsetWidth; this.el.classList.add('flash'); this.caption();
    try {
      let blob = await this.host.capture(); const p = this.part();
      if (p.w < 0.999 || p.h < 0.999) { const b = await createImageBitmap(blob), c = h('canvas'), w = Math.round(b.width * p.w), hh = Math.round(b.height * p.h); c.width = w; c.height = hh; c.getContext('2d')!.drawImage(b, (b.width - w) / 2, (b.height - hh) / 2, w, hh, 0, 0, w, hh); b.close(); blob = await new Promise<Blob>((ok, no) => c.toBlob((x) => (x ? ok(x) : no(new Error('empty picture'))), 'image/png')); }
      const d = new Date(), n = (v: number) => String(v).padStart(2, '0'), url = URL.createObjectURL(blob), a = h('a', { href: url, download: `emory-campus-${d.getFullYear()}${n(d.getMonth() + 1)}${n(d.getDate())}-${n(d.getHours())}${n(d.getMinutes())}${n(d.getSeconds())}.png` }); a.click(); setTimeout(() => URL.revokeObjectURL(url), 30000); this.on.saved(true);
    } catch (e) { console.error('photo', e); this.on.saved(false); } finally { this.busy = false; }
  }
}
