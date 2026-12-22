import type { GameContext, WeatherId } from '../core/types.ts';
import type { Play } from '../play/contracts.ts';
import { landmarks, named, nextTurn, planRoute, type RoutePlan, type Way } from '../play/directions.ts';
import type { Content, Place } from './content.ts';
import { clamp, h, turn, tx } from './dom.ts';
import type { Atlas } from './geo.ts';
import { GoalSign } from './goal.ts';
import type { Guide } from './guide.ts';
import type { Interactable, Text, UiSound } from './host.ts';
import { dist, duration, heading, pick, t, WALK_SPEED, type Key } from './i18n.ts';
import { icon, setIcon, type IconName } from './icons.ts';
import { Lens } from './lens.ts';
import type { MiniMap } from './minimap.ts';
import { Names } from './names.ts';
import { GestureBar, TalkBox } from './talk.ts';
import { short, type Where } from './where.ts';

/** Half of the compass strip in degrees, and how far away a place may be to appear on it (metres). */
const HALF = 58, NEAR = 260;
/** A nearby place on the compass: `x` degrees from the line of sight, `at` pixels along the band. */
interface Pip { el: HTMLElement; p: Place | null; x: number; on: boolean; at: number }
const put = (el: HTMLElement, s: string) => { if (el.textContent !== s) el.textContent = s; };
const flag = (el: Element, c: string, on: boolean) => { if (el.classList.contains(c) !== on) el.classList.toggle(c, on); };
/** What the first line of help explains; each goes out when it has been done once. */
type Hint = 'move' | 'look' | 'sprint' | 'jump' | 'map' | 'help';

/** A place one has come to; without an id there is no page about it. */
export interface Arrival { id: string; name: Text; summary?: Text | null }
export interface HudOptions { ctx: GameContext; atlas: Atlas; content: Content; mini: MiniMap; guide: Guide; where: Where | null; touch: boolean; play(): Play | undefined; sound(s: UiSound): void; open(id: string): void; reduced(): boolean; /** The line of keys has done its work. */ taught(): void }

/** Everything on the screen while walking. Per frame it only writes a handful of transforms; text changes at most ten times a second. */
export class Hud {
  readonly el: HTMLElement; readonly lens = new Lens(); readonly talk: TalkBox; readonly gestures: GestureBar; readonly names: Names; help: 'full' | 'quiet' | 'off' = 'full'; /** The place the visitor is at. */ near: Place | null = null;
  private ctx: GameContext; private atlas: Atlas; private mini: MiniMap; private guide: Guide; private touch: boolean; private rem = 16; private sign: GoalSign; private marks; private streets; private plan: RoutePlan | null = null; private planned = -1;
  private compass: HTMLElement; private strip = h('canvas', { class: 'cmp-strip' }); private band = h('div', { class: 'cmp-band' }, this.strip); private name = h('div', { class: 'cmp-name' }); private pips: Pip[] = []; private goal = h('i', { class: 'cmp-goal' }); private win: HTMLElement; private k = 4; private winW = 480; private lastX = NaN;
  private title = h('h2', { class: 'arr-name' }); private arrKey = h('kbd', null, 'E'); private second = h('p', { class: 'arr-alt', lang: 'en' }); private line = h('p', { class: 'arr-line' }); private arrive: HTMLElement; private arriveT = 0; private here: Arrival | null = null;
  private prompt: HTMLElement; private promptKey = h('kbd', null, 'E'); private promptText = h('span'); private promptOn = ''; private sub: HTMLElement; private subWho = h('b'); private subText = h('span'); private subT = 0; private aside = -1;
  private lead: HTMLElement; private leadIcon = icon('flag'); private leadName = h('b'); private leadInfo = h('span'); private leadTurn = false; /** Kept outside the HUD, so that notices also show in photo mode. */ readonly toasts = h('div', { class: 'toasts', role: 'status', 'aria-live': 'polite' });
  private hints = h('p', { class: 'hintline' }); private hint = new Map<Hint, HTMLElement>(); private hintT = 0; private turned = 0; private keys = h('div', { class: 'keys' }); private keysT = 0; private act = ''; private busy = false; private actValue = h('b'); private click = tx('p', 'hud.click', { class: 'clickhint' }); private free = 0; private slow = 0; private slower = 0; private still = 0; private calm = 99; private lastHeading = 0; private dark = false;

  constructor(private o: HudOptions) {
    this.ctx = o.ctx; this.atlas = o.atlas; this.mini = o.mini; this.guide = o.guide; this.touch = o.touch; const ctx = o.ctx, atlas = o.atlas; this.marks = landmarks(o.content.places, atlas.buildings, atlas.areas); this.streets = named(atlas.paths);
    for (let i = 0; i < 9; i++) { const el = h('i', { class: 'cmp-pip' }); this.pips.push({ el, p: null, x: 0, on: false, at: NaN }); this.band.append(el); } this.goal.hidden = true;
    this.win = h('div', { class: 'cmp-win' }, h('div', { class: 'cmp-in' }, this.band), this.goal); this.compass = h('div', { class: 'compass', 'aria-hidden': 'true' }, this.win, h('div', { class: 'cmp-mark' }), this.name);
    this.arrive = h('div', { class: 'arrive', 'aria-live': 'polite' }, h('div', { class: 'arr-head' }, this.title, this.arrKey), this.second, this.line); this.prompt = h('div', { class: 'prompt' }, this.promptKey, this.promptText); this.sub = h('div', { class: 'subtitle', 'aria-live': 'polite' }, h('p', null, this.subWho, this.subText));
    this.lead = h('div', { class: 'lead' }, h('i', { class: 'ld-sign' }, this.leadIcon), h('div', { class: 'ld-text' }, this.leadName, this.leadInfo), h('span', { class: 'ld-end' }, this.touch ? icon('close') : h('kbd', null, 'G'), tx('span', 'guide.stop')));
    this.sign = new GoalSign(ctx, o.guide, this.lens, o.play); this.names = new Names(ctx, atlas, this.marks, this.lens, o.touch, { open: o.open }); this.talk = new TalkBox(o.play, { sound: o.sound, touch: o.touch }); this.gestures = new GestureBar(o.play, { sound: o.sound, touch: o.touch });
    this.el = h('div', { class: 'hud' }, this.names.el, this.sign.el, h('div', { class: 'hud-top' }, this.compass, this.lead), h('div', { class: 'locator' }, this.arrive, this.mini.el), h('div', { class: 'hud-low' }, this.sub, this.gestures.el, this.prompt, this.click, this.hints), this.keys, this.talk.el); this.language();
    ctx.events.on('player:jump', () => this.done('jump'));
  }
  language(): void {
    this.promptOn = ''; this.act = ''; this.keysT = 0; flag(this.keys, 'on', false); this.drawStrip(); this.arriveT = 0; flag(this.arrive, 'on', false); this.lastX = NaN; for (const p of this.pips) { p.p = null; p.at = NaN; p.el.style.visibility = 'hidden'; } this.mini.language(); this.slow = this.slower = 0; this.planned = -1; this.aside = -1; this.talk.language(); this.names.language();
  }
  resize(): void { this.rem = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16; this.mini.resize(); this.drawStrip(); for (const p of this.pips) p.at = NaN; this.sign.leftLow = this.mini.el.getBoundingClientRect().top - 3 * this.rem; }
  private drawStrip(): void {
    this.winW = this.win.clientWidth || 480; const H = this.win.clientHeight || 34, k = (this.k = this.winW / (2 * HALF)), d = Math.min(2, devicePixelRatio || 1), from = -HALF - 4, span = 360 + 2 * HALF + 8, c = this.strip; c.width = Math.round(span * k * d); c.height = Math.round(H * d); c.style.width = `${span * k}px`; c.style.height = `${H}px`;
    const g = c.getContext('2d')!; g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, span * k, H); g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'alphabetic'; const zh = document.documentElement.lang.startsWith('zh'), names: Key[] = ['dir.n', 'dir.ne', 'dir.e', 'dir.se', 'dir.s', 'dir.sw', 'dir.w', 'dir.nw'];
    for (let a = Math.ceil(from / 5) * 5; a <= from + span; a += 5) { const x = (a - from) * k, n = ((a % 360) + 360) % 360; if (n % 45 === 0) { const main = n % 90 === 0; g.font = zh ? `${main ? 600 : 400} ${H * (main ? 0.4 : 0.33)}px "PingFang SC", "Microsoft YaHei UI", "Noto Sans SC", sans-serif` : main ? `500 ${H * 0.58}px "Crimson Pro", Georgia, serif` : `600 ${H * 0.3}px "Open Sans", sans-serif`; g.fillText(t(names[n / 45]), x, H * (zh ? (main ? 0.52 : 0.49) : main ? 0.56 : 0.5)); } else { const l = n % 15 === 0; g.globalAlpha = l ? 0.95 : 0.6; g.fillRect(x - 0.6, H * (l ? 0.22 : 0.29), 1.2, H * (l ? 0.31 : 0.17)); g.globalAlpha = 1; } } this.lastX = NaN;
  }

  // ---- what is said ----
  /** The place whose name is on the screen now; E opens its page. */
  get arriving(): Arrival | null { return this.arriveT > 0 && this.here?.id ? this.here : null; }
  arriveElement(): HTMLElement { return this.arrive; }
  /** The name of a place one has come to: six seconds, above the round map. */
  setArrival(p: Arrival | null): void { if (!p) { this.arriveT = Math.min(this.arriveT, 0.4); return; } if (this.help === 'off') return; const zh = document.documentElement.lang.startsWith('zh'); put(this.title, heading(p.name)); put(this.second, zh && p.name.en !== p.name.zh ? p.name.en : ''); put(this.line, pick(p.summary)); flag(this.arrive, 'page', !!p.id); this.arriveT = 6; this.here = p; }
  say(who: string, line: string, seconds = clamp(1.6 + line.length * (/[一-鿿]/.test(line) ? 0.17 : 0.062), 2.6, 12)): void { put(this.subWho, who); put(this.subText, line); this.subT = seconds; }
  toast(text: string, ic: IconName = 'check', ms = 3800): void { const el = h('div', { class: 'toast' }, icon(ic), h('span', null, text)); this.toasts.append(el); while (this.toasts.childElementCount > 3) this.toasts.firstElementChild!.remove(); setTimeout(() => { el.classList.add('out'); setTimeout(() => el.remove(), 320); }, ms); }
  /** On the very first visit, and whenever somebody has asked for help: the keys one needs, each until it has been used, half a minute at most. */
  teach(): void { if (this.touch) return; const one = (id: Hint, k: string, l: Key) => { const el = h('span', null, h('kbd', null, k), tx('span', l)); this.hint.set(id, el); return el; }; this.hints.replaceChildren(one('move', 'W A S D', 'hint.walk'), one('look', t('key.mouse'), 'hint.look'), one('sprint', 'Shift', 'hint.run'), one('jump', t('key.space'), 'hint.jump'), one('map', 'M', 'hint.map'), one('help', 'H', 'hint.help')); this.hintT = 30; this.turned = 0; flag(this.hints, 'on', true); }
  done(id: Hint): void { const el = this.hint.get(id); if (!el || this.hintT <= 0) return; this.hint.delete(id); el.classList.add('used'); if (!this.hint.size) this.hintT = Math.min(this.hintT, 1.2); }
  /** One line for the one thing in reach. `isNamed`: the name is already on the screen, so the prompt does not repeat it. */
  private setPrompt(it: Interactable | null, read: Place | null, isNamed: boolean): void { const about = () => (isNamed ? t('map.read') : t('hud.read', { name: read ? pick(short(read)) : '' })); let s = ''; if (it) s = it.label ? pick(it.label) : it.kind === 'read' ? about() : t(`hud.${it.kind}` as Key); else if (read) s = about(); if (s === this.promptOn) return; this.promptOn = s; if (s) put(this.promptText, s); flag(this.prompt, 'on', !!s); }
  get prompted(): boolean { return this.promptOn !== ''; }
  promptElement(): HTMLElement { return this.prompt; }
  /** The plate that names the goal; on a touch screen it ends the guidance. */
  leadElement(): HTMLElement { return this.lead; }
  setTouch(): void { this.promptKey.replaceChildren(icon('hand')); this.lead.setAttribute('role', 'button'); this.lead.setAttribute('aria-label', t('key.guide')); }
  /** The mouse moves but the view does not turn: the browser has not given us the pointer. */
  loose(px: number): void { if (!this.touch) this.free += px; }

  /** `front` the building the visitor stands before, whose page can be opened; `card` the place an open walk card is about. */
  update(dt: number, now: number, it: Interactable | null, front: Place | null, locked: boolean, card: string | null): void {
    const { ctx, lens, guide } = this, p = ctx.player, x = p.position.x, y = -p.position.z, play = this.o.play(), view = play?.talk() ?? null, talking = !!view && !view.aside; lens.aim(ctx.camera, innerWidth, innerHeight); const cam = lens.heading;
    const c360 = ((cam % 360) + 360) % 360, sx = this.winW / 2 - (c360 + HALF + 4) * this.k; if (!(Math.abs(sx - this.lastX) <= 0.05)) { this.lastX = sx; this.band.style.transform = `translate3d(${sx.toFixed(1)}px,0,0)`; }
    for (const q of this.pips) { if (!q.p) continue; const [mx, my] = this.atlas.middle(q.p), a = turn((Math.atan2(mx - x, my - y) * 180) / Math.PI - cam), at = (c360 + a + HALF + 4) * this.k; q.x = a; q.on = Math.abs(a) < HALF; if (q.on && !(Math.abs(at - q.at) < 0.4)) { q.at = at; q.el.style.transform = `translate(${at.toFixed(1)}px,0)`; } }
    const g = guide.target; if (g) { const o = this.aim(), a = clamp(turn((Math.atan2(o.x - x, -o.z - y) * 180) / Math.PI - cam), -HALF + 3, HALF - 3); this.goal.style.transform = `translate3d(${(a * this.k).toFixed(1)}px,0,0)`; } if (this.goal.hidden === !!g) this.goal.hidden = !g;
    if (this.help !== 'off') this.mini.update(x, y, cam, p.heading, now, dt); const names = this.names.shown; this.sign.update(dt, this.rem, talking || names || this.help === 'off'); this.names.update(dt, this.rem, talking, this.o.reduced()); this.gestures.update(dt);
    const v = Math.hypot(p.velocity.x, p.velocity.z), moved = Math.abs(turn(cam - this.lastHeading)); this.still = v > 0.25 ? 0 : this.still + dt; this.calm = moved > 14 || v > 0.25 ? 0 : this.calm + dt; if (moved > 14) { this.lastHeading = cam; if (++this.turned > 2) this.done('look'); }
    if (this.arriveT > 0 || this.arrive.classList.contains('on')) { this.arriveT -= dt; flag(this.arrive, 'on', this.arriveT > 0 && !talking); } if (this.subT > 0) this.subT -= dt; flag(this.sub, 'on', this.subT > 0 && !talking);
    if (this.hintT > 0) { this.hintT -= dt; if (v > 0.6) this.done('move'); if (p.mode === 'sprint') this.done('sprint'); if (this.hintT <= 0) { flag(this.hints, 'on', false); this.hint.clear(); this.o.taught(); } } if (locked) this.free = 0; this.free = Math.max(0, this.free - dt * 40);
    this.slow -= dt; if (this.slow > 0) return; this.slow = 0.11;
    this.talk.show(talking ? view : null); if (view?.aside && view.id !== this.aside) { this.aside = view.id; this.say(pick(view.who), pick(view.line), 30); } else if (!view?.aside && this.aside >= 0) { this.aside = -1; this.subT = Math.min(this.subT, 0.25); }
    const seat = p.mode === 'sit' || p.mode === 'lawn', rest = this.help === 'quiet' && !g; flag(this.compass, 'off', this.help === 'off' || (rest && (seat || this.calm > 5))); flag(this.mini.el, 'off', this.help === 'off' || (rest && (seat || this.still > 9))); flag(this.click, 'on', !locked && this.free > 90 && !talking); flag(this.el, 'talking', talking); flag(this.el, 'naming', names);
    const told = this.riding(play), quiet = talking || told || this.gestures.open || (names && !!this.names.focus), own = this.arriving; flag(this.hints, 'on', this.hintT > 0 && !this.busy); this.setPrompt(quiet ? null : it, !quiet && !names && !own && this.still > 0.9 ? front : null, it?.kind === 'read' ? it.placeId === own?.id || it.placeId === card : front?.id === card); flag(this.arrKey, 'gone', this.touch || !!it); this.places(x, y); this.ahead(!!g && this.help !== 'off');
    this.slower -= 0.11; if (this.slower <= 0) { this.slower = 0.26; const e = ctx.env; this.mini.line(this.o.where?.at(x, y, this.near) ?? '', e.hour, sky(e.weather, e.night > 0.5)); const dark = e.night > (this.dark ? 0.35 : 0.5); if (dark !== this.dark) flag(this.el, 'dark', (this.dark = dark)); }
  }
  /** The next corner when it comes near, the goal the rest of the time. */
  private ahead(on: boolean): void {
    const g = this.guide.target; flag(this.lead, 'on', on); if (!g || !on) return; if (this.planned !== this.guide.version) { this.planned = this.guide.version; this.plan = this.guide.points.length >= 4 ? planRoute(this.guide.points, this.marks, { goal: g, streets: this.streets }) : null; }
    const n = this.plan && nextTurn(this.plan, this.guide.at), corner = !!n && n.way !== 'arrive' && n.in < 60; if (corner !== this.leadTurn) { this.leadTurn = corner; flag(this.lead, 'turn', corner); }
    if (corner) { setIcon(this.leadIcon, n.way as Exclude<Way, 'arrive'>); put(this.leadName, pick(n.text)); put(this.leadInfo, n.in < 6 ? t('guide.now') : t('guide.in', { dist: dist(n.in) })); } else { setIcon(this.leadIcon, 'flag'); put(this.leadName, pick(g.name)); const m = this.guide.remaining, ride = this.ctx.player.mode === 'ride'; put(this.leadInfo, `${dist(m)}, ${duration(m / (ride ? 4 : WALK_SPEED))}`); }
  }
  /** What the bicycle, the disc or the shuttle can do: for ten seconds, afterwards on the help page. True while key E needs no prompt of its own: the panel shows it, or the visitor is on the move. */
  private riding(play: Play | undefined): boolean {
    const a = play?.activity() ?? null, id = a ? `${a.id}${a.hints.map((q) => q.key).join()}` : ''; if (id !== this.act) { const same = id && this.act && id.startsWith(a!.id) && this.act.startsWith(a!.id); this.act = id; if (!same) this.keysT = 10; this.keys.replaceChildren(...(a ? [this.actValue, ...(this.touch ? [] : a.hints.map((q) => h('span', null, h('kbd', null, q.key), pick(q.text))))] : [])); }
    if (a) { put(this.actValue, pick(a.value)); this.actValue.hidden = !a.value; } if (this.keysT > 0) this.keysT -= 0.11; flag(this.keys, 'on', !!a && this.help !== 'off' && ((this.keysT > 0 && !this.touch) || !!a.value)); flag(this.keys, 'brief', this.keysT <= 0); this.busy = !!a; if (!a) return false; return this.touch ? a.id === 'bike' : a.hints.some((q) => q.key === 'E') && (this.keysT > 0 || this.still < 0.8);
  }
  private spot = { x: 0, z: 0 };
  /** The compass flag points along the route, not through walls. */
  private aim(): { x: number; z: number } { this.guide.sample(Math.min(this.guide.length, this.guide.at + 22), this.spot); return this.spot; }
  private places(x: number, y: number): void {
    const best: { p: Place; s: number; d: number }[] = []; for (const q of this.atlas.ranked) { const [mx, my] = this.atlas.middle(q), d = Math.hypot(mx - x, my - y); if (d < NEAR) best.push({ p: q, d, s: d - q.weight * 40 }); } best.sort((a, b) => a.s - b.s); const keep = best.slice(0, this.pips.length);
    for (const q of this.pips) if (q.p && !keep.some((b) => b.p === q.p)) { q.p = null; q.on = false; q.at = NaN; q.el.style.visibility = 'hidden'; } for (const b of keep) if (!this.pips.some((q) => q.p === b.p)) { const f = this.pips.find((q) => !q.p); if (f) { f.p = b.p; f.el.style.visibility = 'visible'; } }
    let c: Pip | null = null; for (const q of this.pips) if (q.p && q.on && Math.abs(q.x) < 8 && (!c || Math.abs(q.x) < Math.abs(c.x))) c = q; if (c && c.p?.id === this.here?.id && this.arriveT > 0) c = null; const d = c && keep.find((b) => b.p === c!.p); put(this.name, c?.p && d ? `${pick(short(c.p))}  ${dist(this.atlas.distance(c.p, x, y) + 1)}` : ''); flag(this.name, 'on', !!c && !this.names.shown); for (const q of this.pips) flag(q.el, 'hot', q === c);
  }
}
/** The sign of the weather; at night a clear sky is a moon. */
export function sky(w: WeatherId, night: boolean): IconName { return night && w === 'clear' ? 'night' : w; }
