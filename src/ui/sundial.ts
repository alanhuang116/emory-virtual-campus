import type { EnvironmentState, Season, WeatherId } from '../core/types.ts';
import { brush, clamp, h, roving, s } from './dom.ts';
import type { SkyControl } from './host.ts';
import { clock, t, type Key } from './i18n.ts';
import { icon, type IconName } from './icons.ts';
import { kbd } from './keycaps.ts';
import { keep } from './press.ts';

const D = Math.PI / 180, LAT = 33.7908, LON = -84.3243;
/** Sunrise, solar noon, sunset (Eastern clock) and declination for a day of the year. NOAA series, good to about a minute. */
export function sunDay(doy: number): { rise: number; noon: number; set: number; dec: number } {
  const g = ((2 * Math.PI) / 365) * (doy - 0.5), eq = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
  const dec = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g) - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
  const dst = doy >= 67 && doy < 305 ? 1 : 0, noon = 12 - eq / 60 - (LON + 75) / 15 + dst, H = Math.acos((Math.cos(90.833 * D) - Math.sin(LAT * D) * Math.sin(dec)) / (Math.cos(LAT * D) * Math.cos(dec))) / D / 15; return { rise: noon - H, noon, set: noon + H, dec };
}
export function sunAltitude(hour: number, d: { noon: number; dec: number }): number { return Math.asin(Math.sin(LAT * D) * Math.sin(d.dec) + Math.cos(LAT * D) * Math.cos(d.dec) * Math.cos((hour - d.noon) * 15 * D)) / D; }
/** The hour and season it really is on campus. */
export function atlantaNow(): { hour: number; season: Season } {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', hour: 'numeric', minute: 'numeric', month: 'numeric' }).formatToParts(new Date()).map((x) => [x.type, Number(x.value)])); const m = p.month; return { hour: p.hour + p.minute / 60, season: m < 3 || m === 12 ? 'winter' : m < 6 ? 'spring' : m < 9 ? 'summer' : 'autumn' };
}
function part(hour: number, alt: number, noon: number): Key { const am = ((hour - noon + 36) % 24) - 12 < 0; if (alt < -9) return 'part.night'; if (alt < -0.8) return am ? 'part.dawn' : 'part.dusk'; if (alt < 7) return 'part.golden'; const d = Math.abs(((hour - noon + 36) % 24) - 12); return d < 1.2 || (am && hour >= 12) ? 'part.midday' : am ? 'part.morning' : 'part.afternoon'; }

const R = 116, CX = 170, HY = 166, W = 340, H = 324;
const mix = (a: number[], b: number[], k: number) => a.map((v, i) => Math.round(v + (b[i] - v) * k));
const SKY: [number, number[], number[]][] = [[-14, [13, 22, 44], [27, 41, 72]], [-5, [38, 48, 88], [142, 98, 96]], [1.5, [66, 86, 126], [193, 124, 82]], [9, [58, 100, 146], [128, 150, 166]], [28, [44, 96, 152], [104, 150, 186]], [90, [36, 86, 146], [92, 142, 182]]];

const WEATHER: WeatherId[] = ['clear', 'partly', 'overcast', 'rain', 'storm', 'fog', 'snow'], SEASON: Season[] = ['spring', 'summer', 'autumn', 'winter'];

/**
 * Time and weather. The top edge of the marble ledge is the horizon: the sun runs on a circle that the horizon cuts where it does in Atlanta,
 * so long summer days and short winter days are visible in the shape itself. Drag the sun, or use the arrow keys.
 */
export class SkyPanel {
  readonly el: HTMLElement; private dial: SVGElement; private sun: SVGElement; private ringDay: SVGElement; private ringNight: SVGElement; /** The sky in the circle, a small picture behind the drawing; its edge lies under the white line. */ private dome = brush(W, HY); private ticks: SVGElement; private grip = s('circle', { class: 'dial-grip', cx: CX, r: R }); private time = h('output', { class: 'sky-time' }); private when = h('p', { class: 'sky-part' }); private read = h('div', { class: 'sky-read' }, this.time, this.when); private ends = s('g', { class: 'dial-ends' });
  private seasons: HTMLButtonElement[]; private weathers: HTMLButtonElement[]; private paces: HTMLButtonElement[]; private off = 0; private doy = -1; private dragging = false; private want: number | null = null; private lastHour = -1; private hold: { weather?: WeatherId; season?: Season; until: number } = { until: 0 }; private drawnOff = 1e9; private cut = [CX, CX]; private name = { season: h('b', { class: 'cap-on', 'aria-hidden': 'true' }), weather: h('b', { class: 'cap-on', 'aria-hidden': 'true' }) };

  constructor(private env: () => EnvironmentState, private sky: SkyControl, private on: { change(): void; close(): void; reduced(): boolean }) {
    const radio = <T extends string>(ids: T[], label: (x: T) => string, ic: (x: T) => IconName, pick: (x: T) => void, cls: string) => ids.map((id) => h('button', { type: 'button', class: cls, role: 'radio', 'aria-checked': 'false', tabindex: '-1', 'data-id': id, onclick: () => { pick(id); this.on.change(); this.refresh(true); } }, icon(ic(id)), h('span', null, label(id))));
    this.seasons = radio(SEASON, (x) => t(x), (x) => x, (x) => { this.sky.setSeason(x); this.hold = { ...this.hold, season: x, until: performance.now() + 1500 }; }, 'opt'); this.weathers = radio(WEATHER, (x) => t(x), (x) => x, (x) => { this.sky.setWeather(x, 5); this.hold = { ...this.hold, weather: x, until: performance.now() + 9000 }; }, 'opt');
    this.paces = ([['sky.still', 0], ['sky.real', 1], ['sky.fast', 60]] as [Key, number][]).map(([k, v]) => h('button', { type: 'button', class: 'seg', role: 'radio', 'aria-checked': 'false', tabindex: '-1', 'data-v': v, onclick: () => { this.sky.timeScale = v; this.on.change(); this.refresh(true); } }, t(k)));
    const group = (label: Key, cls: string, items: HTMLElement[], sel: string) => { const g = h('div', { class: cls, role: 'radiogroup', 'aria-label': t(label) }, items); roving(g, sel); return g; };
    this.ringDay = s('path', { class: 'ring-day' }); this.ringNight = s('path', { class: 'ring-night' }); this.ticks = s('g', { class: 'dial-ticks' }); this.sun = s('g', { class: 'dial-sun' }, s('circle', { r: 19, class: 'sun-hit' }), s('circle', { r: 11, class: 'sun-disc' }));
    this.dial = s('svg', { class: 'dial', viewBox: `0 0 ${W} ${H}`, role: 'slider', tabindex: '0', 'aria-label': t('sky.hour'), 'aria-valuemin': '0', 'aria-valuemax': '24' }, this.grip, this.ringNight, this.ringDay, this.ticks, s('line', { class: 'dial-line', x1: 0, x2: W, y1: HY, y2: HY }), this.ends, this.sun);
    const now = h('button', { type: 'button', class: 'link sky-now', onclick: () => { const a = atlantaNow(); this.sky.setTime(a.hour); this.sky.setSeason(a.season); this.sky.timeScale = 1; this.hold = { season: a.season, until: performance.now() + 1500 }; this.on.change(); this.refresh(true); } }, t('sky.now'));
    this.el = h('section', { class: 'ledge', role: 'dialog', 'aria-label': t('sky.title') }, h('div', { class: 'ledge-side ledge-l' }, h('h3', { class: 'cap' }, h('span', { class: 'cap-is' }, t('sky.season')), this.name.season), group('sky.season', 'opts', this.seasons, '.opt'), h('div', { class: 'pace' }, h('h3', { class: 'cap' }, t('sky.pace')), group('sky.pace', 'segs', this.paces, '.seg'))),
      h('div', { class: 'ledge-mid' }, this.dome[0], this.dial, this.read),
      h('div', { class: 'ledge-side ledge-r' }, h('h3', { class: 'cap' }, h('span', { class: 'cap-is' }, t('sky.weather')), this.name.weather), group('sky.weather', 'opts', this.weathers, '.opt'), h('div', { class: 'ledge-end' }, now, h('button', { type: 'button', class: 'btn quiet sky-x', 'aria-label': t('close'), onclick: () => this.on.close() }, icon('close'), h('span', null, t('close')), kbd('T')))));
    this.dome[0].className = 'dial-air'; this.dome[0].setAttribute('aria-hidden', 'true'); this.input(); this.off = this.shift(); this.refresh(true);
  }
  focus(): void { this.refresh(true); (this.dial as unknown as HTMLElement).focus({ preventScroll: true }); }
  /** The window has another size: on a small dial the hours are written larger. */
  resize(): void { this.refresh(true); }
  private shift(): number { return R * Math.tan(LAT * D) * Math.tan(sunDay(this.env().dayOfYear).dec); }
  private xy(hour: number, noon: number, r = R): [number, number] { const a = ((hour - noon) / 24) * 2 * Math.PI; return [CX + Math.sin(a) * r, HY - this.off - Math.cos(a) * r]; }
  private set1(hh: number): void { this.want = ((hh % 24) + 24) % 24; this.refresh(true); }
  private input(): void {
    const el = this.dial as unknown as HTMLElement; const hour = (e: PointerEvent): { hh: number; r: number } => { const b = el.getBoundingClientRect(), k = W / b.width, x = (e.clientX - b.left) * k - CX, y = (e.clientY - b.top) * k - (HY - this.off); return { hh: sunDay(this.env().dayOfYear).noon + (Math.atan2(x, -y) / (2 * Math.PI)) * 24, r: Math.hypot(x, y) }; };
    keep(el); el.addEventListener('pointerdown', (e) => { const q = hour(e); if (Math.abs(q.r - R) > 40) return; el.setPointerCapture(e.pointerId); this.dragging = true; this.set1(Math.round(q.hh * 12) / 12); });
    el.addEventListener('pointermove', (e) => { if (this.dragging) this.set1(Math.round(hour(e).hh * 12) / 12); }); const up = () => { if (this.dragging) { this.dragging = false; this.on.change(); } }; el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up);
    el.addEventListener('keydown', (e) => { const d = sunDay(this.env().dayOfYear), now = this.want ?? this.env().hour, m: Record<string, number> = { ArrowRight: now + 0.25, ArrowUp: now + 0.25, ArrowLeft: now - 0.25, ArrowDown: now - 0.25, PageUp: now + 1, PageDown: now - 1, Home: d.rise, End: d.set }; if (e.key in m) { e.preventDefault(); e.stopPropagation(); this.set1(Math.round(m[e.key] * 60) / 60); } });
  }
  /** Call every frame while open. */
  update(dt: number): void { if (this.want !== null) { this.sky.setTime(this.want); if (!this.dragging) this.want = null; } const to = this.shift(); if (Math.abs(to - this.off) > 0.05) this.off = this.on.reduced() ? to : this.off + (to - this.off) * Math.min(1, dt * 5); this.refresh(false); }

  private refresh(force: boolean): void {
    const e = this.env(), hh = this.want ?? e.hour; if (force || Math.abs(this.off - this.drawnOff) > 0.05 || e.dayOfYear !== this.doy) this.ring(e.dayOfYear); if (!force && Math.abs(hh - this.lastHour) < 1 / 180) { this.marks(e); return; } this.lastHour = hh;
    const d = sunDay(e.dayOfYear), alt = sunAltitude(hh, d), [x, y] = this.xy(hh, d.noon); this.sun.setAttribute('transform', `translate(${x.toFixed(1)} ${y.toFixed(1)})`); this.sun.classList.toggle('under', y > HY + 1); this.cut.forEach((c, i) => { const x0 = i ? c + 9 : c - 71, dx = Math.max(x0 - x, 0, x - x0 - 62), dy = Math.max(HY + 13 - y, 0, y - HY - 42); this.ends.children[i].classList.toggle('off', Math.hypot(dx, dy) < 14); }); let i = 0; while (i < SKY.length - 2 && SKY[i + 1][0] < alt) i++; const a = SKY[i], b = SKY[i + 1], k = clamp((alt - a[0]) / (b[0] - a[0]), 0, 1); this.air(`rgb(${mix(a[1], b[1], k)})`, `rgb(${mix(a[2], b[2], k)})`);
    this.time.textContent = clock(hh); this.when.textContent = t(part(hh, alt, d.noon)); const low = y > HY + 1 && y < HY + 84, over = low ? clamp((this.time.offsetWidth / (this.dial.clientWidth || W)) * W * 0.5 + 19 - Math.abs(x - CX), 0, 34) * (x > CX ? -1 : 1) : 0; this.read.style.transform = over ? `translateX(calc(var(--dw) * ${(over / W).toFixed(3)}))` : ''; /* the figures make room for the sun at night */ this.dial.setAttribute('aria-valuenow', hh.toFixed(2)); this.dial.setAttribute('aria-valuetext', `${clock(hh)}, ${this.when.textContent}`); this.marks(e);
  }
  private marks(e: EnvironmentState): void {
    const held = performance.now() < this.hold.until, wx = (held && this.hold.weather) || e.weather, se = (held && this.hold.season) || e.season, sc = this.sky.timeScale; const mark = (l: HTMLButtonElement[], f: (b: HTMLButtonElement) => boolean) => { let any = false; for (const b of l) { const on = f(b); any ||= on; if ((b.getAttribute('aria-checked') === 'true') !== on) { b.setAttribute('aria-checked', String(on)); b.tabIndex = on ? 0 : -1; } } if (!any && l[0].tabIndex < 0) l[0].tabIndex = 0; };
    const say = (e: HTMLElement, x: string) => { if (e.textContent !== x) e.textContent = x; }; say(this.name.season, t(se)); say(this.name.weather, t(wx)); mark(this.seasons, (b) => b.dataset.id === se); mark(this.weathers, (b) => b.dataset.id === wx); mark(this.paces, (b) => Number(b.dataset.v) === (sc <= 0 ? 0 : sc < 8 ? 1 : 60));
  }
  private air(top: string, low: string): void { const g = this.dome[1], cy = HY - this.off, l = g.createLinearGradient(0, cy - R, 0, HY); l.addColorStop(0, top); l.addColorStop(1, low); g.clearRect(0, 0, W, HY); g.fillStyle = l; g.beginPath(); g.arc(CX, cy, R, 0, 7); g.fill(); }
  /** The circle, its cut at the horizon, and the hours. */
  private ring(doy: number): void {
    this.doy = doy; this.drawnOff = this.off; const d = sunDay(doy), cy = HY - this.off, half = Math.sqrt(Math.max(0, R * R - this.off * this.off)), xl = CX - half, xr = CX + half, big = this.off > 0 ? 1 : 0;
    this.ringDay.setAttribute('d', `M${xl} ${HY}A${R} ${R} 0 ${big} 1 ${xr} ${HY}`); this.ringNight.setAttribute('d', `M${xr} ${HY}A${R} ${R} 0 ${1 - big} 1 ${xl} ${HY}`); this.ticks.replaceChildren();
    for (let i = 0; i < 24; i++) { const a = this.xy(i, d.noon, R - 6), b = this.xy(i, d.noon, R - (i % 3 ? 11 : 15)), under = a[1] > HY; if (Math.abs(a[1] - HY) < 3 && Math.abs(b[1] - HY) < 6) continue; this.ticks.append(s('line', { x1: a[0], y1: a[1], x2: b[0], y2: b[1], class: under ? 'u' : '' })); if (i % 3 === 0 && !under) { const q = this.xy(i, d.noon, (this.dial.clientWidth || W) < 300 ? R - 32 : R - 27); if (q[1] < HY - 8) this.ticks.append(s('text', { x: q[0], y: q[1] + 4, 'text-anchor': 'middle' }, clock(i).replace(':00', ''))); } }
    this.grip.setAttribute('cy', String(cy)); const end = (x: number, side: string, key: Key, at: number) => s('g', null, s('text', { x, y: HY + 24, 'text-anchor': side }, t(key)), s('text', { x, y: HY + 38, 'text-anchor': side, class: 'b' }, clock(at))); this.cut = [xl, xr]; this.ends.replaceChildren(end(xl - 9, 'end', 'sky.rise', d.rise), end(xr + 9, 'start', 'sky.set', d.set)); this.lastHour = -1;
  }
}
