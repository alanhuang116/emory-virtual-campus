import { clamp, h } from './dom.ts';
import type { UIHost } from './host.ts';
import { getLang, pick, t } from './i18n.ts';
import { icon } from './icons.ts';
import { cap, kbd } from './keycaps.ts';
import { segmented, slider } from './settingspage.ts';

const FRAMES: [string, number][] = [['photo.full', 0], ['3:2', 1.5], ['16:9', 16 / 9], ['1:1', 1], ['4:5', 0.8], ['9:16', 9 / 16]];
const WIDE = 85, TELE = 12; let ratio = 0, thirds = false; // remembered while the page is open
/** iPhones and iPads hide downloads well; there a picture is handed over, to the photos or to a message. */
const apple = /iP(hone|ad|od)/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);

const TOUCH = ['pointerdown', 'pointermove', 'pointerup', 'pointercancel'] as const;

/** Photo mode: only a slim bar, the frame and, if wanted, thirds. The free camera itself belongs to the host. */
export class PhotoMode {
  readonly el: HTMLElement; private frame = h('div', { class: 'ph-frame' }); private cap = h('p', { class: 'ph-cap', 'aria-live': 'polite' }); private capT = 0; private shot: HTMLButtonElement; private busy = false; private ro: ResizeObserver; private zoom: HTMLElement; private fingers = new Map<number, [number, number]>(); /** How far apart two fingers were, and the angle of view then; 0 until there are two. */ private span = 0; private from = 50;
  constructor(private host: UIHost, touch: boolean, private on: { leave(): void; sky(): void; saved(ok: boolean): void; shutter(): void }) {
    this.zoom = slider(t('photo.zoom'), 0, 1, 0.01, this.step(host.photo.fov), (v) => `${Math.round(18 / Math.tan((WIDE * (TELE / WIDE) ** v * Math.PI) / 360) * (24 / 36))} mm`, (v) => { host.photo.fov = WIDE * (TELE / WIDE) ** v; });
    const name = (v: number) => { const k = FRAMES.find((f) => f[1] === v)![0]; return k.startsWith('photo.') ? t('photo.full') : k; }, frames = segmented(t('photo.frame'), FRAMES.map(([, v]) => [v, name(v)]), ratio, (v) => { ratio = v; say(); this.lay(); }), next = h('button', { type: 'button', class: 'tool ph-frames', onclick: () => (frames.children[(FRAMES.findIndex((f) => f[1] === ratio) + 1) % FRAMES.length] as HTMLElement).click() }), say = () => { next.textContent = name(ratio); next.setAttribute('aria-label', `${t('photo.frame')}: ${name(ratio)}`); }; say();
    const grid = h('button', { type: 'button', class: 'tool ph-grid', 'aria-pressed': String(thirds), title: t('photo.grid'), 'aria-label': t('photo.grid'), onclick: () => { thirds = !thirds; grid.setAttribute('aria-pressed', String(thirds)); this.lay(); } }, icon('grid'));
    this.shot = h('button', { type: 'button', class: 'shutter', 'aria-label': t('photo.take'), title: t('photo.take'), onclick: () => void this.take() }, h('i'));
    this.el = h('div', { class: 'photo', role: 'dialog', 'aria-label': t('photo.title'), tabindex: '-1' }, this.frame, h('div', { class: 'ph-bar', role: 'toolbar', 'aria-label': t('photo.title') },
      h('div', { class: 'ph-l' }, h('div', { class: 'ph-zoom' }, icon('search'), this.zoom), frames, next, grid), this.shot,
      h('div', { class: 'ph-r' }, h('button', { type: 'button', class: 'tool wide ph-sky', 'aria-label': t('sky.title'), onclick: () => on.sky() }, icon('sky'), h('span', null, t('hud.time'))), h('button', { type: 'button', class: 'tool wide ph-out', 'aria-label': t('photo.leave'), onclick: () => on.leave() }, icon('close'), h('span', null, t('photo.leave')), kbd('P'))), this.cap), touch ? h('p', { class: 'ph-hint' }, t('photo.hint.touch')) : h('p', { class: 'ph-hint', 'data-cap': t('photo.hint') }, cap(t('photo.hint'))));
    for (const n of TOUCH) addEventListener(n, this.pinch, true);
    this.ro = new ResizeObserver(() => this.lay()); this.ro.observe(this.el); setTimeout(() => this.hush(), 7000);
  }
  private hush(): void { this.el.querySelector('.ph-hint')?.classList.add('out'); }
  /** The slider's place for an angle of view. */
  private step(fov: number): number { return Math.log(WIDE / clamp(fov, TELE, WIDE)) / Math.log(WIDE / TELE); }
  /** Two fingers on the picture: closer or wider. Until both have left the glass they do not turn the camera, so the host is not told. */
  private pinch = (e: PointerEvent): void => {
    if (e.pointerType !== 'touch') return; const f = this.fingers, apart = () => { const [a, b] = [...f.values()]; return Math.max(20, Math.hypot(a[0] - b[0], a[1] - b[1])); };
    if (e.type === 'pointerdown') { if ((e.target as Element | null)?.closest?.('.em-ui :is(button, input, .ph-bar)')) return; f.set(e.pointerId, [e.clientX, e.clientY]); if (f.size === 2) { this.span = apart(); this.from = this.host.photo.fov; } }
    else if (e.type !== 'pointermove') { f.delete(e.pointerId); if (!f.size) this.span = 0; }
    else if (f.has(e.pointerId)) { f.set(e.pointerId, [e.clientX, e.clientY]); if (!this.span) return; e.stopPropagation(); if (f.size !== 2) return; const input = this.zoom.querySelector('input')!; input.value = String(this.step((Math.atan((Math.tan((this.from * Math.PI) / 360) * this.span) / apart()) * 360) / Math.PI)); input.dispatchEvent(new Event('input')); }
  };
  dispose(): void { for (const n of TOUCH) removeEventListener(n, this.pinch, true); this.ro.disconnect(); clearTimeout(this.capT); this.el.remove(); }
  /** What is in the picture just taken, for a few seconds. */
  private caption(): void {
    const names = [...new Set((this.host.play?.photographed(this.part())?.names ?? []).map((n) => pick(n)))].slice(0, 5); clearTimeout(this.capT); this.cap.classList.toggle('on', names.length > 0); if (!names.length) return;
    this.cap.textContent = t('photo.with', { names: names.join(getLang() === 'zh' ? '、' : ', ') }); this.capT = window.setTimeout(() => this.cap.classList.remove('on'), 8000);
  }
  /** The part of the view that will be in the picture, in fractions. */
  private part(): { w: number; h: number } { const W = this.el.clientWidth || 1, H = this.el.clientHeight || 1, r = ratio || W / H; return W / H > r ? { w: (H * r) / W, h: 1 } : { w: 1, h: W / r / H }; }
  private lay(): void { const p = this.part(); this.frame.style.width = `${p.w * 100}%`; this.frame.style.height = `${p.h * 100}%`; this.frame.classList.toggle('cut', ratio > 0); this.frame.classList.toggle('thirds', thirds); }
  async take(): Promise<void> {
    if (this.busy) return; this.busy = true; this.hush(); this.on.shutter(); this.el.classList.remove('flash'); void this.el.offsetWidth; this.el.classList.add('flash'); this.caption();
    try {
      let blob = await this.host.capture(); const p = this.part();
      if (p.w < 0.999 || p.h < 0.999) { const b = await createImageBitmap(blob), c = h('canvas'), w = Math.round(b.width * p.w), hh = Math.round(b.height * p.h); c.width = w; c.height = hh; c.getContext('2d')!.drawImage(b, (b.width - w) / 2, (b.height - hh) / 2, w, hh, 0, 0, w, hh); b.close(); blob = await new Promise<Blob>((ok, no) => c.toBlob((x) => (x ? ok(x) : no(new Error('empty picture'))), 'image/png')); }
      const d = new Date(), n = (v: number) => String(v).padStart(2, '0'); await this.give(blob, `emory-campus-${d.getFullYear()}${n(d.getMonth() + 1)}${n(d.getDate())}-${n(d.getHours())}${n(d.getMinutes())}${n(d.getSeconds())}.png`);
    } catch (e) { console.error('photo', e); this.on.saved(false); } finally { this.busy = false; }
  }
  private async give(blob: Blob, name: string): Promise<void> {
    if (apple) { const file = new File([blob], name, { type: blob.type }); if (navigator.canShare?.({ files: [file] })) try { await navigator.share({ files: [file] }); return; } catch (e) { if ((e as Error).name === 'AbortError') return; /* the visitor thought better of it */ } }
    const url = URL.createObjectURL(blob); h('a', { href: url, download: name }).click(); setTimeout(() => URL.revokeObjectURL(url), 30000); this.on.saved(true);
  }
}
