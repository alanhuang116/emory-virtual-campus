import type { GameContext, WeatherId } from '../core/types.ts';
import type { Activity, Play } from '../play/contracts.ts';
import type { Sight } from '../play/drone/sight.ts';
import { landmarks, named, nextTurn, planRoute, type RoutePlan, type Way } from '../play/directions.ts';
import { PAD_KEYS } from '../player/input.ts';
import { BoardBox } from './board.ts';
import type { Corner } from './glass.ts';
import { Cell } from './cell.ts';
import { Compass } from './compass.ts';
import type { Content, Place } from './content.ts';
import { CueBox } from './cue.ts';
import { clamp, Flag, h, Said, turn, tx } from './dom.ts';
import { ExitButton } from './exit.ts';
import { FlyButton } from './fly.ts';
import type { Atlas } from './geo.ts';
import { GoalSign } from './goal.ts';
import type { Guide } from './guide.ts';
import type { Interactable, Text, UiSound } from './host.ts';
import { dist, duration, heading, pick, t, WALK_SPEED, type Key } from './i18n.ts';
import { icon, setIcon, type IconName } from './icons.ts';
import { cap } from './keycaps.ts';
import { Lesson } from './lesson.ts';
import { Lens } from './lens.ts';
import type { MiniMap } from './minimap.ts';
import { Names } from './names.ts';
import { press, type Eyes } from './press.ts';
import { rem } from './sizes.ts';
import { GestureBar, TalkBox } from './talk.ts';
import type { TouchPad } from './touch.ts';
import { short, type Where } from './where.ts';

/** What the line of keys explains to whoever has asked for help; each goes out when it has been done once. */
type Hint = 'move' | 'look' | 'sprint' | 'jump' | 'map' | 'help';
/** On a controller: the sticks by their letters, and the cross for what has no button. */
const PAD: Readonly<Record<string, string>> = { ...PAD_KEYS, 'key.mouse': 'R', 'key.space': 'A', G: '▼', P: '▲', T: '▶', H: '☰', Enter: 'B' };
const USE: Partial<Record<Interactable['kind'], IconName>> = { read: 'book', sit: 'sit', talk: 'talk' };

/** A place one has come to; without an id there is no page about it. */
export interface Arrival { id: string; name: Text; summary?: Text | null }
export interface HudOptions {
  ctx: GameContext; atlas: Atlas; content: Content; mini: MiniMap; guide: Guide; where: Where | null; play(): Play | undefined; sound(s: UiSound): void; open(id: string): void; reduced(): boolean; /** The line of keys has done its work. */ taught(): void; /** So has the first lesson. */ learnt(): void;
  /** How much of the picture a conversation covers. */ frame(above: number, below: number): void; /** What is played with. */ device(): 'mouse' | 'pad' | 'touch' | undefined; /** How warm it is, while the campus follows the real weather. */ degrees?(): string;
  /** What a finger asks for: the thing in reach (held to aim), off the bicycle or out of the game (the mouse as well), no more guidance, the big map. */ hands: { eyes: Eyes; use(): void; hold(on: boolean): void; leave(): void; end(): void; map(): void }; /** The page of games. */ games(): void; /** He wants to fly a drone. */ fly(): void;
}

/**
 * Everything on the screen while walking. What moves is drawn into two small canvases (round map, compass); the page itself is only written when a word, or whether something
 * shows, has really changed: a frame in which one style is written costs a phone 2 ms more, whatever the style.
 * With thumbs the same things stand in two columns, `news` under the top edge and `hands` at the right thumb, so that nothing can ever lie on something else.
 */
export class Hud {
  readonly el: HTMLElement; readonly lens = new Lens(); readonly talk: TalkBox; readonly gestures: GestureBar; readonly names: Names; readonly lesson: Lesson; help: 'full' | 'quiet' | 'off' = 'full'; /** The place the visitor is at. */ near: Place | null = null; /** Words that belong to the campus: under the top edge with thumbs, elsewhere without. */ readonly news = h('div', { class: 'news' });
  private ctx: GameContext; private mini: MiniMap; private guide: Guide; private touch = false; private rem = 16; /** The same for the names over the buildings. */ private em = 16; private w = 1; private hgt = 1; /** Little height, much width; and so little that nothing can hang in the view. */ private flat = false; private tiny = false; readonly sign: GoalSign; private marks; private streets; private plan: RoutePlan | null = null; private planned = -1; private compass: Compass; private top: HTMLElement; private locator: HTMLElement; private low: HTMLElement; private hands = h('div', { class: 'hands' }); private pad: TouchPad | null = null;
  private title = h('h2', { class: 'arr-name' }); private second = h('p', { class: 'arr-alt', lang: 'en' }); private line = h('p', { class: 'arr-line' }); private arrive: HTMLElement; private arriveT = 0; private here: Arrival | null = null; private said = new Map<HTMLElement, Said>();
  private prompt: HTMLElement; private promptIcon = icon('hand'); private promptText = h('span'); private promptOn = ''; private sub: HTMLElement; private subWho = h('b'); private subText = h('span'); private subT = 0; private aside = -1;
  private lead: HTMLElement; private leadIcon = icon('flag'); private leadName = h('b'); private leadInfo = h('span'); private leadT = 0; /** Kept outside the HUD, so that notices also show in photo mode. */ readonly toasts = h('div', { class: 'toasts', role: 'status', 'aria-live': 'polite' });
  private hints = h('p', { class: 'hintline' }); private hint = new Map<Hint, HTMLElement>(); private hintT = 0; private turned = 0; private keys = h('div', { class: 'keys' }); private keysT = 0; private act = ''; private busy = false; private actValue = h('b'); private leaveText = h('span'); private leave: HTMLElement; private click = tx('p', 'hud.click', { class: 'clickhint' }); private free = 0; private slow = 0; private slower = 0; private still = 0; private calm = 99; private lastHeading = 0; private at = { x: 1e9, y: 1e9 };
  private f: Record<'arrive' | 'page' | 'sub' | 'prompt' | 'lead' | 'corner' | 'hints' | 'click' | 'keys' | 'brief' | 'compass' | 'mini' | 'talking' | 'naming' | 'dark' | 'padded' | 'riding' | 'aboard' | 'arrKey' | 'asked' | 'waving' | 'carded' | 'offers' | 'said' | 'arriving' | 'led' | 'keyed' | 'thumbed' | 'aloft' | 'unpacks' | 'boarded' | 'afoot' | 'plain' | 'flies' | 'cued', Flag>; /** The numbers of a game. */ private board = new BoardBox(); /** What there is to do in it at this moment. */ private cue = new CueBox((k, pad) => this.key(k, pad)); /** The battery of the drone. */ readonly cell: Cell; /** And the button that brings it. */ readonly fly: FlyButton; /** The way out of a game. */ readonly exit: ExitButton; /** There is room for that button: with a mouse always, with thumbs where nothing goes on and nothing is asked. */ vacant = false;

  constructor(private o: HudOptions) {
    this.ctx = o.ctx; this.mini = o.mini; this.guide = o.guide; const { ctx, atlas, hands } = o; this.marks = landmarks(o.content.places, atlas.buildings, atlas.areas); this.streets = named(atlas.paths); this.compass = new Compass(atlas); const arrKey = this.key('E');
    this.arrive = h('div', { class: 'arrive', 'aria-live': 'polite' }, h('div', { class: 'arr-head' }, this.title, arrKey, icon('next', 'ico arr-more')), this.second, this.line); this.prompt = h('button', { type: 'button', class: 'prompt', tabindex: '-1', 'data-hand': 'use' }, this.key('E'), this.promptIcon, this.promptText); this.sub = h('div', { class: 'subtitle', 'aria-live': 'polite' }, h('p', null, this.subWho, this.subText)); this.leave = h('button', { type: 'button', class: 'leave', tabindex: '-1', 'data-hand': 'off' }, icon('close'), this.leaveText);
    const end = h('button', { type: 'button', class: 'ld-end', tabindex: '-1', 'data-hand': 'end', 'data-ta': 'guide.menu', 'aria-label': t('guide.menu') }, this.key('G'), tx('span', 'guide.stop'), icon('close')); this.lead = h('div', { class: 'lead' }, h('i', { class: 'ld-sign' }, this.leadIcon), h('div', { class: 'ld-text' }, this.leadName, this.leadInfo), end);
    this.cell = new Cell(() => o.play()?.button?.('battery', true), hands.eyes); this.mini.keyed(this.key('M')); this.fly = new FlyButton(this.key('F'), o.fly, hands.eyes); this.exit = new ExitButton(this.key('G'), hands.leave, hands.eyes); this.sign = new GoalSign(ctx, o.guide, this.lens, o.play); this.names = new Names(ctx, atlas, this.marks, this.lens, { open: o.open, eyes: hands.eyes }); this.talk = new TalkBox(o.play, { sound: o.sound, frame: o.frame, give: (e, x, y) => this.pad?.take(e, x, y) }); this.gestures = new GestureBar(o.play, { sound: o.sound, eyes: hands.eyes, games: o.games }); this.lesson = new Lesson({ eyes: hands.eyes, key: (k) => this.key(k), over: () => o.learnt(), point: (step) => { this.pad?.point(step); this.mini.el.firstElementChild!.classList.toggle('call', step === 'map'); /* on a narrow phone it is the only way to the map */ } });
    this.top = h('div', { class: 'hud-top' }, this.compass.el, this.lead); this.locator = h('div', { class: 'locator' }, this.arrive, this.mini.el); this.low = h('div', { class: 'hud-low' }, this.sub, this.gestures.el, this.prompt, this.click, this.lesson.el, this.cue.el, this.hints); this.el = h('div', { class: 'hud' }, this.names.el, this.sign.el, this.top, this.board.el, this.locator, this.low, this.keys, this.cell.el, this.talk.el);
    press(this.prompt, { down: () => hands.hold(true), up: () => hands.hold(false), tap: () => hands.use() }, hands.eyes); press(this.leave, { tap: () => hands.leave() }, hands.eyes); press(end, { tap: () => hands.end() }, hands.eyes); press(this.arrive, { tap: () => { const a = this.arriving; if (a) o.open(a.id); } }, hands.eyes); press(this.mini.el.firstElementChild as HTMLElement, { tap: () => hands.map() }, hands.eyes);
    const f = (el: Element, name = 'on') => new Flag(el, name), m = this.mini.el, el = this.el; this.f = { arrive: f(this.arrive), page: f(this.arrive, 'page'), sub: f(this.sub), prompt: f(this.prompt), lead: f(this.lead), corner: f(this.lead, 'turn'), hints: f(this.hints), click: f(this.click), keys: f(this.keys), brief: f(this.keys, 'brief'), compass: f(this.compass.el, 'off'), mini: f(m, 'off'), talking: f(el, 'talking'), naming: f(el, 'naming'), dark: f(el, 'dark'), padded: f(el, 'is-pad'), riding: f(el, 'riding'), aboard: f(el, 'aboard'), arrKey: f(arrKey, 'gone'), asked: f(el, 'asking'), waving: f(el, 'waving'), carded: f(el, 'carded'), offers: f(el, 'offers'), said: f(el, 'said'), arriving: f(el, 'arriving'), led: f(el, 'led'), keyed: f(el, 'keyed'), thumbed: f(el, 'thumbed'), aloft: f(el, 'aloft'), unpacks: f(el, 'unpacks'), boarded: f(el, 'boarded'), afoot: f(el, 'afoot'), plain: f(el, 'plain'), flies: f(el, 'flies'), cued: f(el, 'cued') };
    this.names.onShow = () => this.keepFree(); new ResizeObserver(() => { this.sign.under = this.top.getBoundingClientRect().bottom; this.sign.half = this.flat ? 1e4 : this.lead.offsetWidth / 2; if (this.names.shown) this.keepFree(); }).observe(this.top); this.language(); ctx.events.on('player:jump', () => this.done('jump'));
  }
  /** A key as it is called on what the visitor plays with. */
  private key(k: string, pad?: string): HTMLElement { return h('kbd', { 'data-k': k, ...(pad !== undefined ? { 'data-pad': pad } : {}) }, this.called(k, pad)); }
  private called(k: string, pad?: string): string { return (this.f?.padded.on ? pad ?? PAD[k] : undefined) ?? (k.startsWith('key.') ? t(k as Key) : cap(k)); }
  /** The keys of what one rides, flies or plays, each with what it does, but for the one that stands somewhere else already. */
  keysOf(a: Activity | null, but?: Activity['hints'][number]): HTMLElement[] { return (a?.hints ?? []).filter((q) => q !== but).map((q) => { const e = h('span', q.out ? { class: 'out' } : null, this.key(q.key, q.pad), pick(q.text)); e.hidden = q.pad === '' && this.f.padded.on; return e; }); }
  /** The visitor has taken up a controller, or it turned out what is printed on his keyboard. */
  relabel(): void { for (const e of (this.el.parentElement ?? this.el).querySelectorAll<HTMLElement>('[data-k]')) { e.textContent = this.called(e.dataset.k!, e.dataset.pad); if (e.dataset.pad === '') e.parentElement!.hidden = this.f.padded.on; /* a controller has nothing for it */ } }
  private put(el: HTMLElement, s: string): void { let q = this.said.get(el); if (!q) this.said.set(el, (q = new Said(el))); q.set(s); }
  language(): void { this.cell.language(); this.promptOn = ''; this.act = ''; this.thumbs(null); this.keysT = this.leadT = 0; this.panel(false); this.arriveT = 0; this.f.arrive.set(false); this.f.arriving.set(false); this.compass.language(); this.mini.language(); this.slow = this.slower = 0; this.at.x = 1e9; this.planned = -1; this.aside = -1; this.talk.language(); this.names.language(); this.board.language(); this.cue.language(); }
  resize(): void { this.rem = rem(); this.em = parseFloat(getComputedStyle(this.names.el).fontSize) || this.rem; this.w = this.el.clientWidth || innerWidth; this.hgt = this.el.clientHeight || innerHeight; this.mini.resize(); this.compass.resize(); this.flat = this.hgt <= 34.6 * this.rem && this.w > this.hgt; this.tiny = (this.flat && this.hgt < 22 * this.rem) || this.w < 24 * this.rem; this.sign.stem = this.flat ? 1 : 2.5; if (!this.touch) this.sign.leftLow = this.mini.el.getBoundingClientRect().top - 3 * this.rem; if (this.names.shown) this.keepFree(); }
  /** Behind the start page, too faint to be seen, everything stands there already as it will at the first step. The graphics system then prepares its programs for it, half a second of work on a weak device, while the campus is still loading. */
  rehearse(): void { const once = (): void => { this.slow = this.slower = 0; this.update(0, performance.now() / 1000, null, null, true, null); }; once(); requestAnimationFrame(() => requestAnimationFrame(once)); /* the round map is drawn in one way while it moves and in another when it has come to rest */ }
  /** Where no name may stand: the round map, the line under it, which grows with what it says, and the next corner of the way. */
  private keepFree(): void { this.names.taken = [...this.mini.el.children, ...(this.f.lead.on && !this.touch ? [this.lead] : []), ...(this.fly.on ? [this.fly.el] : [])].map((e) => e.getBoundingClientRect()).filter((r) => r.width > 0).map((r) => ({ left: r.left - 8, top: r.top, right: r.right + 8, bottom: r.bottom + 5 })); }
  /** The visitor has changed hands. Everything stays what it is and only stands somewhere else. */
  setTouch(on: boolean, pad: TouchPad | null, card: HTMLElement): void {
    this.touch = on; this.pad = on ? pad : null; this.names.touch = on; const { el, news, hands } = this, m = this.mini.el, r = m.firstElementChild!; if (on) { news.append(this.lesson.el, this.lead, card, this.arrive, this.sub); hands.append(this.gestures.el, this.keys, this.prompt); if (pad) { hands.append(pad.row, this.acts); el.append(...pad.circles, pad.bar); } el.append(news, this.fly.el, this.exit.el, this.cue.el, hands, this.talk.el); m.removeAttribute('aria-hidden'); r.setAttribute('role', 'button'); r.setAttribute('aria-label', t('hud.map')); (r as HTMLElement).dataset.ta = 'hud.map'; }
    else { el.after(this.fly.el, this.exit.el); /* beside the open menu too, where the pointer is free, and there the rest of this is gone */ this.top.append(this.lead); this.locator.prepend(this.arrive); this.low.prepend(this.sub, this.gestures.el, this.prompt); this.hints.before(this.lesson.el, this.cue.el); el.append(this.keys, this.talk.el); if (pad) for (const e of [pad.bar, ...pad.circles]) e.remove(); news.remove(); hands.remove(); m.setAttribute('aria-hidden', 'true'); r.removeAttribute('role'); r.removeAttribute('aria-label'); } this.lesson.with(on ? 'touch' : this.f.padded.on ? 'pad' : 'mouse'); this.act = ''; this.promptOn = ''; this.leadT = 0; this.thumbs(null);
  }

  // ---- what is said ----
  /** The place whose name is on the screen now; E opens its page. */
  get arriving(): Arrival | null { return this.arriveT > 0 && this.here?.id ? this.here : null; }
  /** The name of a place one has come to: six seconds, above the round map. */
  setArrival(p: Arrival | null): void { if (!p) { this.arriveT = Math.min(this.arriveT, 0.4); return; } if (this.help === 'off') return; const zh = document.documentElement.lang.startsWith('zh'); this.put(this.title, heading(p.name)); this.put(this.second, zh && p.name.en !== p.name.zh ? p.name.en : ''); this.put(this.line, pick(p.summary)); this.f.page.set(!!p.id); this.arriveT = 6; this.here = p; }
  say(who: string, line: string, seconds = clamp(1.6 + line.length * (/[一-鿿]/.test(line) ? 0.17 : 0.062), 2.6, 12)): void { this.put(this.subWho, who); this.put(this.subText, line); this.subT = seconds; }
  /** For `ms`, or with 0 until what comes back is called; `quiet` for what the visitor has not asked for. */
  toast(text: string, ic: IconName = 'check', ms = 3800, quiet = false): () => void { const el = h('div', { class: quiet ? 'toast quiet' : 'toast' }, icon(ic, ic === 'wait' ? 'ico turn' : 'ico'), h('span', null, text)), off = () => { el.classList.add('out'); setTimeout(() => el.remove(), 320); }; this.toasts.append(el); while (this.toasts.childElementCount > 3) this.toasts.firstElementChild!.remove(); if (ms) setTimeout(off, ms); return off; }
  /** Whenever somebody has asked for help, and on a first visit to the campus in pictures: the keys one needs, each until it has been used, half a minute at most. */
  teach(pictures = false): void {
    if (this.touch || this.lesson.active) return; const one = (id: Hint, k: string, l: Key) => { const el = h('span', null, this.key(k), tx('span', l)); this.hint.set(id, el); return el; };
    this.hint.clear(); this.hints.replaceChildren(...(pictures ? [one('move', 'W', 'hint.walk'), one('look', 'key.mouse', 'pic.hintLook'), one('sprint', 'Shift', 'hint.run')] : [one('move', 'W A S D', 'hint.walk'), one('look', 'key.mouse', 'hint.look'), one('sprint', 'Shift', 'hint.run'), one('jump', 'key.space', 'hint.jump')]), one('map', 'M', 'hint.map'), ...(this.f.padded.on ? [] : [one('help', 'H', 'hint.help')])); this.hintT = 30; this.turned = 0; this.f.hints.set(true);
  }
  done(id: Hint): void { const el = this.hint.get(id); if (!el || this.hintT <= 0) return; this.hint.delete(id); el.classList.add('used'); if (!this.hint.size) this.hintT = Math.min(this.hintT, 1.2); }
  /** One line for the one thing in reach. `isNamed`: the name is already on the screen, so the prompt does not repeat it. */
  private setPrompt(it: Interactable | null, read: Place | null, isNamed: boolean): void {
    const about = () => (isNamed ? t('map.read') : t('hud.read', { name: read ? heading(short(read)) : '' })); let s = ''; if (it) s = it.label ? pick(it.label) : it.kind === 'read' ? about() : t(`hud.${it.kind}` as Key); else if (read) s = about(); if (s === this.promptOn) return; this.promptOn = s;
    if (s) { this.put(this.promptText, s); setIcon(this.promptIcon, it ? USE[it.kind] ?? 'hand' : 'book'); } this.f.prompt.set(!!s); this.f.offers.set(!!s);
  }
  /** Something has been asked for: look at everything again in the next frame. */
  soon(): void { this.slow = 0; }
  get prompted(): boolean { return this.promptOn !== ''; }
  /** The mouse moves but the view does not turn: the browser has not given us the pointer. */
  loose(px: number): void { if (!this.touch) this.free += px; }

  /** `front` the building the visitor stands before, whose page can be opened; `card` the place an open walk card is about. */
  update(dt: number, now: number, it: Interactable | null, front: Place | null, locked: boolean, card: string | null): void {
    const { ctx, lens, guide, f, touch } = this, p = ctx.player, x = p.position.x, y = -p.position.z, play = this.o.play(), view = play?.talk() ?? null, talking = !!view && !view.aside, act = play?.activity() ?? null, blind = act?.view === 'blind', off = this.help === 'off' || !!act?.view, g = guide.target; if (f.plain.on !== !!act?.view) { f.plain.set(!!act?.view); this.slow = this.slower = 0; } if (act?.view) this.arriveT = 0; lens.aim(ctx.camera, this.w, this.hgt); const cam = lens.heading;
    if (f.aloft.on) { this.gestures.update(dt); this.pad?.update(); this.thumbs(play?.activity() ?? null); this.slow -= dt; if (this.slow <= 0) { this.slow = 0.2; this.hands2(); } return; }
    if (!off) { this.mini.update(x, y, cam, p.heading, now, dt); if (this.compass.shown) { let to: number | null = null; if (g) { const o = this.aim(); to = (Math.atan2(o.x - x, -o.z - y) * 180) / Math.PI; } this.compass.update(x, y, cam, to); } }
    const names = this.names.shown; const mute = talking || names || off, small = touch || this.tiny; this.sign.update(dt, this.rem, small || mute, small && !mute); this.names.update(dt, this.em, talking || !!act?.view /* they would hide his buttons, or give the answer away */, this.o.reduced()); this.gestures.update(dt); this.talk.update(dt, this.o.reduced()); this.pad?.update();
    const v = Math.hypot(p.velocity.x, p.velocity.z), moved = Math.abs(turn(cam - this.lastHeading)); this.still = v > 0.25 ? 0 : this.still + dt; this.calm = moved > 14 || v > 0.25 ? 0 : this.calm + dt; if (moved > 14) { this.lastHeading = cam; if (++this.turned > 2) this.done('look'); }
    if (this.arriveT > 0) this.arriveT -= dt; const here = this.arriveT > 0 && !talking; f.arrive.set(here); f.arriving.set(here); if (this.subT > 0) this.subT -= dt; const said = this.subT > 0 && !talking; f.sub.set(said); f.said.set(said);
    if (this.hintT > 0) { this.hintT -= dt; if (v > 0.6) this.done('move'); if (v > 3 && p.grounded) this.done('sprint'); if (this.hintT <= 0) { f.hints.set(false); this.hint.clear(); this.o.taught(); } } if (this.lesson.active) this.lesson.update(dt, !talking && !names && !off && !this.busy && (touch ? card === null : !this.gestures.open), v > 0.6 && p.mode === 'walk' && !guide.led); if (locked) this.free = 0; else if (this.free > 0) this.free = Math.max(0, this.free - dt * 40);
    this.slow -= dt; if (this.slow > 0) return; this.slow = 0.11; this.leadT -= 0.11; this.hands2();
    const b = act?.board ?? null, q = act?.cue ?? null; f.boarded.set(!!b); this.board.show(b); f.cued.set(!!q); this.cue.show(q);
    this.talk.show(talking ? view : null); if (view?.aside && view.id !== this.aside) { this.aside = view.id; this.say(pick(view.who), pick(view.line), 30); } else if (!view?.aside && this.aside >= 0) { this.aside = -1; this.subT = Math.min(this.subT, 0.25); }
    const seat = p.mode === 'sit' || p.mode === 'lawn', rest = this.help === 'quiet' && !g; f.compass.set(off || (rest && (seat || this.calm > 5))); f.mini.set(off || (rest && (seat || this.still > 9))); f.click.set(!locked && this.free > 90 && !talking); f.talking.set(talking); f.naming.set(names); f.asked.set(this.names.asked); f.waving.set(this.gestures.open); f.carded.set(card !== null);
    this.vacant = !off && !f.mini.on && !f.padded.on && (touch ? !act && !talking && !this.gestures.open && !this.names.asked : !(this.lesson.active && this.w <= 56 * this.rem));
    const told = this.riding(play), quiet = talking || told || this.gestures.open || (names && !!this.names.focus), own = this.arriving; f.hints.set(this.hintT > 0 && !this.busy); this.setPrompt(quiet || (blind && it?.kind === 'read') ? null : it, !quiet && !names && !own && !act?.view && this.still > 0.9 ? front : null, it?.kind === 'read' ? it.placeId === own?.id || it.placeId === card : front?.id === card); f.arrKey.set(!!it); if (!off) this.compass.look(x, y, cam, names || (own?.id ?? null)); this.ahead(!!g && !off);
    this.slower -= 0.11; if (this.slower > 0) return; this.slower = 0.26; const e = ctx.env, dark = e.night > (f.dark.on ? 0.35 : 0.5); if (Math.abs(x - this.at.x) + Math.abs(y - this.at.y) > 1) { this.at.x = x; this.at.y = y; this.place = this.o.where?.at(x, y, this.near) ?? ''; } if (this.mini.line(this.place, e.hour, sky(e.weather, e.night > 0.5), this.o.degrees?.()) && names) this.keepFree(); f.dark.set(dark);
  }
  private place = '';
  /** The keys are called as they are on what he has just taken up. */
  private hands2(): void { const pad = this.o.device() === 'pad'; if (pad === this.f.padded.on) return; this.f.padded.set(pad); this.relabel(); if (!this.touch) this.lesson.with(pad ? 'pad' : 'mouse'); }
  /** Whether the button of the drone shows, once in every frame. */
  offers(s: Sight | undefined, free: boolean): void { this.fly.update(s, free); if (this.fly.on === this.f.flies.on) return; this.f.flies.set(this.fly.on); if (this.names.shown) this.keepFree(); }
  /** He has sat down with a drone, or sees out of it (drone.ts): the instruments of a walker leave the glass. `busy`: nothing can be steered at this moment. */
  aloft(on: boolean, busy: boolean): void { const { f } = this; f.unpacks.set(on && busy); if (on === f.aloft.on) return; f.aloft.set(on); this.slow = this.slower = 0; if (on) { this.exit.set(null); this.gestures.close(); this.names.hide(); this.arriveT = 0; f.arrive.set(false); f.arriving.set(false); } else this.act = ''; }
  private acts = h('div', { class: 'acts' }); private actsOf: Activity['thumbs']; private actsAre = '';
  /** Where the numbers of a game end and where the way out of it begins, at the upper left and at the upper right: whoever draws on the glass keeps clear of them. The page is asked ten times a second at most. */
  corners(): readonly [left: Corner | null, right: Corner | null] {
    const now = performance.now(); if (now - this.cornersT < 100) return this.cornersAre; this.cornersT = now; const a = this.f.boarded.on ? this.board.el.getBoundingClientRect() : null, b = this.exit.on ? this.exit.el.getBoundingClientRect() : null; return (this.cornersAre = [a?.width ? { x: a.right, y: a.bottom } : null, b?.width ? { x: b.left, y: b.bottom } : null]);
  } private cornersT = -1e9; private cornersAre: readonly [Corner | null, Corner | null] = [null, null];
  /** With thumbs, for what one plays or flies: its own buttons in the place of run and jump. They are made anew only when they say something else, so that a finger on one of them keeps it. */
  private thumbs(a: Activity | null): void {
    if (this.pad) this.pad.stands = !!a?.still; const l = this.touch ? a?.thumbs : undefined; if (l === this.actsOf) return; this.actsOf = l; const lit = (): void => { for (const q of l ?? []) this.acts.querySelector(`.do-${q.id}`)?.classList.toggle('go', !!q.go); }, are = l ? `${a!.id}${a!.afoot ? 1 : 0}${l.map((q) => `${q.id}.${q.icon}.${q.hold ? 1 : 0}${q.big ? 1 : 0}.${pick(q.text)}`).join()}` : ''; if (are === this.actsAre) { lit(); return; } this.actsAre = are; this.f.thumbed.set(!!l); this.f.afoot.set(!!l && !!a?.afoot); const say = (id: string, on: boolean): void => this.o.play()?.button?.(id, on);
    for (const e of this.acts.querySelectorAll<HTMLElement>('.held')) say(e.dataset.hand!, false); /* a button that goes while a finger is on it never hears that the finger has left */ this.acts.className = `acts for-${a?.id ?? 'none'}`; this.acts.replaceChildren(...(l ?? []).map((q) => { const e = h('button', { type: 'button', class: `tb round do-${q.id}${q.big ? ' big' : ''}${q.out ? ' out' : ''}`, 'data-hand': q.id, 'aria-label': pick(q.text) }, icon(q.icon as IconName), h('span', null, pick(q.text))); press(e, q.hold ? { down: () => say(q.id, true), up: () => say(q.id, false) } : { tap: () => { say(q.id, true); say(q.id, false); } }, this.o.hands.eyes); return e; })); lit();
  }
  /** The next corner when it comes near, the goal the rest of the time. Metres are counted once a second. */
  private ahead(on: boolean): void {
    const g = this.guide.target; this.f.lead.set(on); this.f.led.set(on); if (!g || !on) return; if (this.planned !== this.guide.version) { this.planned = this.guide.version; this.leadT = 0; this.plan = this.guide.points.length >= 4 ? planRoute(this.guide.points, this.marks, { goal: g, streets: this.streets }) : null; }
    const n = this.plan && nextTurn(this.plan, this.guide.at), corner = !!n && n.way !== 'arrive' && n.in < 60; if (corner !== this.f.corner.on) { this.f.corner.set(corner); this.leadT = 0; } if (this.leadT > 0) return; this.leadT = 0.9;
    if (corner) { setIcon(this.leadIcon, n.way as Exclude<Way, 'arrive'>); this.put(this.leadName, pick(n.text)); this.put(this.leadInfo, n.in < 6 ? t('guide.now') : t('guide.in', { dist: dist(n.in) })); } else { setIcon(this.leadIcon, 'flag'); this.put(this.leadName, pick(g.name)); const m = this.guide.remaining, ride = this.ctx.player.mode === 'ride'; this.put(this.leadInfo, `${dist(m)}, ${duration(m / (ride ? 4 : WALK_SPEED))}`); }
  }
  /** What the bicycle, the disc or the shuttle can do: for ten seconds, afterwards on the help page; with thumbs only the way out of the saddle. The way out of a game has a sign of its own and stays. True while key E needs no prompt of its own: the panel shows it, or the visitor is on the move. */
  private riding(play: Play | undefined): boolean {
    const a = play?.activity() ?? null, id = a ? `${a.id}${a.hints.map((q) => q.key).join()}` : '', out = a?.hints.find((q) => q.key === 'G') ?? (a?.id === 'bike' ? a.hints.find((q) => q.key === 'E') : undefined), { f, touch } = this, sign = a && a.id !== 'bike' && !(touch && a.id === 'shuttle') ? out : undefined; this.exit.set(sign?.text ?? null);
    if (id !== this.act) { const same = id && this.act && id.startsWith(a!.id) && this.act.startsWith(a!.id); this.act = id; if (!same) this.keysT = 10; this.keys.replaceChildren(...(a ? [this.actValue, ...(touch ? (out && !sign ? [this.leave] : []) : this.keysOf(a, sign))] : [])); if (out) this.put(this.leaveText, pick(out.text)); f.riding.set(a?.id === 'bike'); f.aboard.set(a?.id === 'shuttle' && !out); } this.thumbs(a);
    if (a) { this.put(this.actValue, pick(a.value)); if (this.actValue.hidden === !!a.value) this.actValue.hidden = !a.value; } if (this.keysT > 0) this.keysT -= 0.11; this.panel(!!a && (touch ? !!((out && !sign) || a.value) : this.help !== 'off' && ((this.keysT > 0 && a.hints.length > (sign ? 1 : 0)) || !!a.value))); f.brief.set(this.keysT <= 0); this.busy = !!a; if (!a) return false; return touch ? a.id === 'bike' : a.hints.some((q) => q.key === 'E') && (this.keysT > 0 || this.still < 0.8);
  }
  /** The keys of what one rides or plays, in the corner. */
  private panel(on: boolean): void { this.f.keys.set(on); this.f.keyed.set(on); }
  private spot = { x: 0, z: 0 };
  /** The compass flag points along the route, not through walls. */
  private aim(): { x: number; z: number } { this.guide.sample(Math.min(this.guide.length, this.guide.at + 22), this.spot); return this.spot; }
}
/** The sign of the weather; at night a clear sky is a moon. */
export function sky(w: WeatherId, night: boolean): IconName { return night && w === 'clear' ? 'night' : w; }
