import './ramps.css';
import { part } from '../core/line.ts';
import './base.css';
import './pages.css';
import './hud.css';
import './large.css';
import FILES from 'virtual:assets';
import FIRST from './first.json';
import { device, lower } from '../core/quality.ts';
import type { GameContext, GameEvents, GameSystem, QualitySettings, QualityTier, Season } from '../core/types.ts';
import { Doors, front } from '../play/doors.ts';
import type { Activity, Pane } from '../play/contracts.ts';
import type { App, PageId } from './app.ts';
import { again, before, lawn, roofs, type Arrival } from './arrival.ts';
import { ask } from './ask.ts';
import { Book, langSwitch, markLang } from './book.ts';
import { Cartographer } from './cartography.ts';
import { loadContent, NOTHING, type Content, type Place, type Walk } from './content.ts';
import { Dive } from './dive.ts';
import { h, quietly, retranslate, trap, turn } from './dom.ts';
import type { DroneView, Room } from './drone.ts';
import { Atlas, type Spot } from './geo.ts';
import { WalkGraph, type NavFile } from './graph.ts';
import { Guide, type Target } from './guide.ts';
import type { GuideTrail } from './guidetrail.ts';
import type { AudioBus, Interactable, Text, UIAction, UIHost, UiSound } from './host.ts';
import { FinestCard } from './finest.ts';
import { Hud, sky } from './hud.ts';
import { clock, getLang, heading, pick, setLang, setUnits, t, type Lang } from './i18n.ts';
import { icon, type IconName } from './icons.ts';
import type { LandRing } from './landring.ts';
import { Live } from './live.ts';
import { keyboard, recap } from './keycaps.ts';
import { MapView } from './mapview.ts';
import { Menu, type MenuItem, musicRow } from './menu.ts';
import { MiniMap } from './minimap.ts';
import { PadNav } from './pad.ts';
import { PhotoMode } from './photo.ts';
import type { PinScreen } from './pinmap.ts';
import { placeSheet } from './sheet.ts';
import { rem, sized } from './sizes.ts';
import { StartPage, type Fact } from './start.ts';
import { loadSettings, read, saveSettings, unitsOf, write, type Settings } from './store.ts';
import { SkyPanel } from './sundial.ts';
import { FORCED, isTouch, TouchPad } from './touch.ts';
import { WalkCard } from './walkcard.ts';
import { Where, type NamesFile } from './where.ts';

type Screen = 'start' | 'finest' | 'play' | 'menu' | 'book' | 'pins' | 'sheet' | 'sky' | 'photo';
const MODE: Record<Screen, GameEvents['ui:mode']['mode']> = { start: 'menu', finest: 'panel', menu: 'menu', play: 'play', book: 'map', pins: 'map', sheet: 'panel', sky: 'panel', photo: 'photo' };
const BASE = `${import.meta.env.BASE_URL}assets/`;
const ANSWER: Partial<Record<UIAction, number>> = { one: 0, two: 1, three: 2, four: 3 };
/** The cross of a controller while nobody talks and no row of gestures is open; the left arm is free. */
const CROSS: Partial<Record<UIAction, UIAction>> = { down: 'guide', up: 'photo', right: 'time' };
/** The same address the game's loader uses, so that nothing is downloaded twice. */
const at = (path: string): string => (FILES[path] ? `${BASE}${path}?${FILES[path][1]}` : BASE + path);
/** Bytes that have to arrive before the first step, measured (`node tools/loading.mjs --write`). Later visits remember their own sum. */
const expect = (quality: string): number => (FIRST as Record<string, number>)[quality] ?? FIRST.medium;
/** The interface fetches its own small files before the engine exists, so the map is there when the campus is. */
const json = <T>(path: string): Promise<T> => ask(at(path), (r) => r.json() as Promise<T>, FILES[path] ? { cache: 'force-cache' } : undefined);
const maybe = <T>(path: string): Promise<T | null> => json<T>(path).catch((e: unknown) => { console.warn(`map: ${path}`, e); return null; });

export interface UIOptions { /** Use this instead of data/content (tests). */ content?: Content; /** Draw the guide line in the world; default true. */ drawGuide?: boolean }

/**
 * Everything the visitor sees that is not the campus. See host.ts for how it is mounted. The rule of docs/GAMEPLAY.md: the campus never asks, it only answers.
 * This file must stay free of three.js: it runs while three.js is still loading.
 */
export class UISystem implements GameSystem, App {
  readonly name = 'ui'; readonly el = h('div', { class: 'em-ui', 'data-screen': 'start' }); readonly guide = new Guide(); private thumbs = isTouch(); /** When the glass was touched last. */ private glass = -1e9;
  /** Played with thumbs just now, as against mouse, keys or controller. */ get touch(): boolean { return this.thumbs; }
  ctx: GameContext | null = null; content: Content = NOTHING; atlas: Atlas | null = null; carto: Cartographer | null = null; graph: WalkGraph | null = null;
  settings: Settings = loadSettings(); been: Set<string> = new Set(read<string[]>('been', [])); started = false;
  private screen: Screen = 'start'; /** The campus stands and can be walked. */ private built = false; private chosen = false; private origin: Screen = 'play'; private start: StartPage; private lang: HTMLElement; private hud: Hud | null = null; private mini: MiniMap | null = null; private trail: GuideTrail | null = null; private where: Where | null = null;
  private book: Book | null = null; private menu: Menu | null = null; private sheet: HTMLElement | null = null; private freeSheet: () => void = () => undefined; private freeSky: () => void = () => undefined; private freePhoto: () => void = () => undefined; private sky: SkyPanel | null = null; private photo: PhotoMode | null = null; private pad: TouchPad | null = null; private card = new WalkCard(); private nav: PadNav;
  private content0: Promise<Content>; private files: Promise<[Atlas, NavFile | null, NamesFile | null]>; private motion = matchMedia('(prefers-reduced-motion: reduce)'); private calm = this.still(); private byId = new Map<string, Place>(); private doors = new Doors(); private avatarsAsked = false;
  /** `near`: the place one is at; `front`: the building one stands before. */
  private near: Place | null = null; private front: Place | null = null; private it: Interactable | null = null; private named = new Set<string>(); private hush = false; /** The place he asked to be set down at, and where that was: it speaks before its neighbours until he walks on. */ private aimed: { id: string; x: number; y: number; on: boolean } | null = null; private walk: { w: Walk; at: number } | null = null;
  private slow = 0; private slower = 0; private last = 0; private acted = { a: '', t: 0 }; private played = 0; private expected = 0; private asked = 0; /** Show the keys once more when the help page closes. */ private again = false; private gone = 0; private seen = { x: 1e9, y: 1e9, a: 0 };

  /** On his way down to a place that he has chosen on the map (dive.ts); his feet have not touched the ground yet. */ private dive: Dive | null = null; private aloft = false; private ring: LandRing | null = null; /** A stop of his walk waits below: it is told when he stands there, not on the way down. */ private due = false;
  /** He is a visitor and not a tool: he may be told that there is a finer quality (finest.ts). */ tells = false; private finest: FinestCard | null = null; private freeFinest: () => void = () => undefined; /** He knew it from an earlier visit. */ private knew = false; /** He has set off, but has not been out on the campus yet. */ private leaves = false; /** He was out there a moment ago, in this tab. */ private returns = false;
  /** What one sees out of the drone (drone.ts); it comes with the first one that is let go. */ private high: DroneView | null = null; private asked2 = false; private room: Room | null = null;
  /** What a game draws over the picture. */ private pane: (Pane & { el: HTMLElement; on: boolean }) | null = null; /** The big map, while a game wants a place pointed out on it. */ private pins: PinScreen | null = null; private pinsAsked = false; /** He has to find out where he is with his own eyes. */ private get blind(): boolean { return this.host.play?.activity()?.view === 'blind'; }
  private get flown(): boolean { const s = this.host.drone; return !!s && s.phase !== 'off'; }
  /** Another quality is being made ready, and the picture stands still: the lesson waits for that. */ private turning = false; private untaught = false; /** The qualities of his own choice of which he has heard that they are too much here. */ private heavy = new Set<QualityTier>();
  /** There is a picture of the campus behind this page (src/views). Until the living campus stands the visitor may go into it (true) and come back to the start page (false). */
  early: ((inside: boolean) => void) | null = null;
  /** The campus in pictures and not the living one (src/views/pictures.ts): what only the living one can do is not offered. `living`: he may go there all the same. */
  pictures = false; living = true; /** Nothing is to be heard here: no settings for it either. */ silent = false; private tip: Text | null = null; /** He has gone on by himself: the tip can go. */ known: () => void = () => undefined;
  inPictures(why: Text, living: (() => void) | null, tip: Text): void { this.pictures = this.silent = true; this.living = !!living; this.tip = tip; this.el.classList.add('pictures'); this.start.pictures(why, living); }

  constructor(readonly host: UIHost, private opts: UIOptions = {}) {
    this.live = new Live(host.sky, () => this.ctx?.env ?? null); setLang(this.settings.lang); setUnits(unitsOf(this.settings)); this.lang = langSwitch((l) => this.setLanguage(l));
    this.start = new StartPage({ start: () => this.begin(), home: () => this.act('pause'), avatar: (id) => { this.host.setAvatar(id); this.save((s) => { s.avatar = id; }); }, credits: () => this.openPage('credits'), settings: () => this.openPage('settings'), tick: () => this.sound('tick') }, this.touch, { film: at('ui/film-year.webp'), drone: at('ui/film-drone.webp') });
    this.expected = read('bytes', 0) || expect(this.settings.quality); this.start.progress(0, this.expected);
    this.nav = new PadNav({ root: () => ({ start: this.start.el, finest: this.finest?.el, menu: this.menu?.el, book: this.book?.el, pins: this.pins?.el, sheet: this.sheet, sky: this.sky?.el })[this.screen as 'start'] ?? null, back: () => { if (this.screen !== 'start') this.act('pause'); }, tab: (d) => this.book?.turn(d) });
    this.content0 = opts.content ? Promise.resolve(opts.content) : loadContent(); this.files = this.content0.then((c) => Promise.all([Atlas.load({ json }, c), maybe<NavFile>('world/nav.json'), maybe<NamesFile>('world/names.json')])); void Doors.load({ json }).then((d) => { this.doors = d; });
  }
  /** Kept, not asked for anew: it is read in every frame. */
  get reduced(): boolean { return this.calm; }
  private still(): boolean { const m = this.settings.motion; return m === 'reduced' || (m === 'auto' && this.motion.matches); }

  // ---- life cycle -------------------------------------------------------------------------------------------------
  /** Puts the start page on the screen at once. */
  mount(parent: HTMLElement): void {
    this.el.append(this.card.el, this.start.el, this.start.coming.el, this.lang); parent.append(this.el); this.nav.run(true); this.show('start'); this.speak(); this.apply(); this.listen(); void this.content0.then((c) => { this.know(c); this.facts(); });
  }
  private listen(): void {
    keyboard(() => { recap(this.el); this.hud?.relabel(); }); this.motion.addEventListener('change', () => this.apply()); addEventListener('keydown', (e) => this.key(e)); document.addEventListener('em:gpu-lost', () => this.halt('gpu.lost')); document.addEventListener('em:line', (e) => this.line((e as CustomEvent<{ down: boolean }>).detail.down));
    addEventListener('resize', () => { this.pad?.release(); this.fit(false); }); new ResizeObserver(() => this.fit(false)).observe(this.el); // an iPhone that is turned may tell too early, and with the old numbers
    document.addEventListener('visibilitychange', () => { if (document.hidden) this.pad?.release(); }); // turned round, or put into the pocket, with a thumb still on the glass
    // Hands change: a finger brings the thumb controls, a mouse that moves or a key that walks sends them away again.
    addEventListener('pointerdown', (e) => { this.dive?.hurry(); if (e.pointerType === 'mouse') return; this.glass = performance.now(); if (!this.thumbs) this.hands(true, this.built && this.screen === 'play' && !(e.target as Element | null)?.closest?.('.em-ui') ? e : null); }, true);
    addEventListener('pointermove', (e) => { if (this.thumbs && !FORCED && e.pointerType === 'mouse' && performance.now() - this.glass > 1000 && Math.abs(e.movementX) + Math.abs(e.movementY) > 3) this.hands(false); }, { passive: true });
    for (const n of ['contextmenu', 'gesturestart', 'dragstart']) this.el.addEventListener(n, (e) => { if (n === 'gesturestart' || !(e.target as Element | null)?.closest?.('a, input, .prose')) e.preventDefault(); });
    this.el.addEventListener('scroll', (e) => { if (e.target === this.el) this.el.scrollTo(0, 0); }); // before Safari 16 there is no overflow: clip, and whatever brings something inside a page into view also moves all of this
    // A telephone's keyboard covers the page without telling it; what it covers can be pushed out from under it. Some leave the page shifted when they go.
    const v = visualViewport; v?.addEventListener('resize', () => { const px = innerHeight - v.height * v.scale; this.el.style.setProperty('--kb', `${v.scale < 1.05 && px > 120 ? Math.round(px) : 0}px`); }); addEventListener('focusout', () => setTimeout(() => { if (scrollX || scrollY) scrollTo(0, 0); }, 60));
    // The mouse while walking: normally the browser has given it to the game and there is nothing to point with.
    addEventListener('mousemove', (e) => { if (this.screen === 'play' && !this.touch && !document.pointerLockElement) this.hud?.loose(Math.abs(e.movementX) + Math.abs(e.movementY)); });
    addEventListener('pointerdown', (e) => { if (this.screen === 'play' && !e.button && document.pointerLockElement) this.confirm(); });
    addEventListener('wheel', (e) => { const h = this.screen === 'play' ? this.hud : null, b = h?.talk.open ? h.talk : h?.gestures.open ? h.gestures : null; if (!b) return; b.move(Math.sign(e.deltaY)); e.preventDefault(); e.stopPropagation(); }, { capture: true, passive: false });
  }
  private know(c: Content): void { this.content = c; for (const p of c.places) this.byId.set(p.id, p); }
  /** Bytes done and asked for so far. More is asked for while loading, so the sum of the last visit, or what the file list says, keeps the figure honest. */
  setProgress(done: number, total: number): void { this.asked = Math.max(this.asked, total); this.soft(); if (this.built) return; const all = Math.max(total, this.expected), now = performance.now(); if (now - this.told < 90 && done < all) return; this.told = now; this.start.progress(done, all); }
  /** Without a graphics unit the campus still runs, only slowly, so the start page says in a sentence how to change that. src/main.ts has asked for its name while it measured the device. */
  private soft(): void { if (this.pictures) return; const n = this.looked ? undefined : device.speed?.name; if (n === undefined) return; this.looked = true; if (/swiftshader|llvmpipe|softpipe|software|basic render/i.test(n)) this.start.warn('gpu.soft'); }
  private looked = false; private told = 0; /** The campus is gone and only the page's own reload helps. */ private stopped = false;

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; this.start.almost(); this.know(await this.content0); const [atlas, nav, names] = await this.files; this.atlas = atlas; this.graph = nav && new WalkGraph(nav); this.where = names && new Where(names, atlas); this.carto = new Cartographer(atlas, { small: at('ui/relief-small.webp'), half: at('ui/relief-half.webp'), full: at('ui/relief.webp') }, () => this.lean); if (this.graph) { this.graph.tail = (a, b, c, d) => this.doors.tail(a, b, c, d); this.guide.bind(ctx, this.graph); }
    const play = () => this.host.play, mini = (this.mini = new MiniMap(atlas, this.carto, this.guide, play)); mini.season = ctx.env.season;
    const hud = (this.hud = new Hud({ ctx, atlas, content: this.content, mini, guide: this.guide, where: this.where, play, sound: (s) => this.sound(s), open: (id) => this.openPlace(id), games: () => this.openPage('games'), fly: () => this.flies(), reduced: () => this.reduced, taught: () => write('taught', true), learnt: () => write('lesson', true), frame: (a, b) => this.host.controls.frame?.(a, b), device: () => this.host.controls.device, hands: { eyes: this.host.controls, use: () => this.act('use'), hold: (on) => this.host.controls.touchUse?.(on), leave: () => this.quits(), end: () => this.stop(true), map: () => this.act('map') }, degrees: () => this.live.degrees(unitsOf(this.settings) === 'ft') })); hud.el.inert = true; this.el.prepend(hud.el); this.hands(this.thumbs);
    this.guide.onArrive = (to) => this.arrived(to.id, to.name); this.guide.onChange = () => { const g = this.guide.target, k = this.walk; if (!g) this.host.autopilot?.(null); else if (k && k.w.stops[k.at]?.placeId !== g.id) this.leaveWalk(); /* somebody asked for another way */ };
    const on = ctx.events; on.on('poi:open', (e) => this.openPlace(e.id)); on.on('npc:talk', (e) => { if (!this.host.play?.talk()) this.say('', e.line); }); on.on('env:changed', (e) => this.season(e.season)); on.on('quality:busy', (e) => this.adjusting(e.on)); on.on('quality:strained', (e) => this.strained(e.tier)); on.on('player:teleport', () => { this.near = this.front = null; this.seen.x = 1e9; this.slower = 0.6; this.hud?.setArrival(null); }); on.on('player:land', () => { if (this.dive?.metres != null) this.touchdown(); });
    await Promise.race([this.fonts(), new Promise((ok) => setTimeout(ok, 2500))]); hud.resize(); hud.language(); hud.rehearse(); if (this.book?.current === 'map') this.book.open('map'); void this.people(); void this.shades();
  }
  private later(): void { const { ctx } = this; if (ctx && this.opts.drawGuide !== false && !this.pictures) void part(() => import('./guidetrail.ts')).then((m) => { this.trail = new m.GuideTrail(ctx, this.guide); }, (e: unknown) => console.warn('guide trail', e)); if (ctx && this.host.fly && !this.pictures) void part(() => import('./landring.ts')).then((m) => { this.ring = new m.LandRing(ctx); }, (e: unknown) => console.warn('landing ring', e)); }
  /** Shading and trees for the round map: it is complete without them, only plainer. What the big map needs beyond that comes when it is opened. */
  private async shades(): Promise<void> {
    const { atlas, carto, ctx } = this; if (!atlas || !carto || !ctx || this.shading) return; this.shading = true; const drawn = () => { this.mini?.repaint(); if (!this.started) this.hud?.rehearse(); this.book?.repaint(); }; await carto.shade(); drawn(); await atlas.loadTrees(ctx.assets, this.pictures); this.shading = false; drawn(); if (this.book?.current === 'map') void carto.open(ctx.env.season, drawn);
  }
  private shading = false;
  private fonts(): Promise<unknown> {
    const f = document.fonts, zh = getLang() === 'zh'; if (!f) return Promise.resolve(); const face = zh ? ['300 32px "Campus Song"', '400 24px "Campus Song"', '300 32px "Crimson Pro CN"', '400 14px "Open Sans CN"', '700 14px "Open Sans CN"', '500 20px "Crimson Pro"'] : ['300 32px "Crimson Pro"', '400 24px "Crimson Pro"', 'italic 300 32px "Crimson Pro"', '400 14px "Open Sans"', '700 14px "Open Sans"'];
    return Promise.all(face.map((x) => f.load(x, zh ? '北Aa' : 'Aa').catch(() => [])));
  }
  /**
   * The game calls this behind the start picture as soon as its own programs are made (src/core/types.ts). What opens while one walks is shown for a moment now, one thing after the other and too faint to be seen: the browser makes its
   * drawing programs for it, and the picture will not stand still when it really opens. Earlier would be wrong: all programs wait in one queue, and behind those of the campus a page would hold everything up for seconds.
   */
  rehearse(): void { if (!this.rehearsed && !this.started) { this.rehearsed = true; void this.backstage(); } }
  private rehearsed = false;
  private async backstage(): Promise<void> {
    const { ctx, hud, atlas, carto } = this; if (!ctx || !hud || !atlas || !carto) return; const el = h('div', { class: 'backstage', 'aria-hidden': 'true' }), seen = (): Promise<void> => new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(ok, 90)))); el.inert = true; this.el.prepend(el);
    const acts: (() => () => void)[] = [
      () => { hud.names.peek(9); hud.rehearse(); return () => { hud.names.hide(); hud.rehearse(); }; }, () => { const m = this.makeMenu(ctx); el.append(m.el); return () => m.close(); }, () => { const s = this.makeSky(ctx); el.append(s.el); return () => s.el.remove(); },
      () => { const v = new MapView(atlas, carto, '', { pick: () => undefined }); v.season = ctx.env.season; v.player = { x: 40, y: 60, heading: 40 }; el.append(v.el, ...carto.sample(ctx.env.season)); return () => { v.dispose(); el.replaceChildren(); }; },
    ]; for (const act of acts) { if (this.started) break; const end = act(); await seen(); end(); } el.remove();
  }
  /** The living campus is behind the page. Whoever is in its picture already goes on walking there without a word. */
  ready(): void {
    this.live.stand(); if (this.asked > 1e6) write('bytes', this.asked); const inside = this.screen === 'play'; if (inside) this.screen = 'start'; this.built = true; if (this.book) this.host.setPaused(true); this.start.open(); if (this.pad) this.pad.gestures = !!this.host.play; this.ctx?.events.emit('ui:mode', { mode: MODE[this.screen] }); if (inside) this.begin(); this.later();
  }
  private async people(): Promise<void> { if (this.avatarsAsked) return; this.avatarsAsked = true; try { this.start.setAvatars(await this.host.avatars(), this.settings.avatar); } catch (e) { console.warn('avatars', e); this.start.setAvatars([], null); } }
  /** The campus cannot be shown at all: say why, in plain words. */
  fail(why: 'webgl' | 'network'): void { this.halt(why === 'webgl' ? 'fail.webgl' : 'fail.net'); }
  private halt(key: 'gpu.lost' | 'fail.webgl' | 'fail.net'): void { if (!this.built && this.early) { this.start.stay(key); return; } if (this.el.querySelector('.halt')) return; const go = h('button', { type: 'button', class: 'btn main', onclick: () => location.reload() }, t('gpu.reload')); for (const c of this.el.children) (c as HTMLElement).inert = true; this.stopped = true; this.el.append(h('div', { class: 'halt', role: 'alertdialog', 'aria-label': t('title') }, h('div', null, h('header', { class: 'bar' }, h('h1', null, t('title'))), h('div', { class: 'halt-in' }, h('p', null, t(key)), h('div', { class: 'acts' }, go))))); go.focus(); }

  /** The connection has gone, or is back: on the start page the line that counts what arrives says so, on the campus one quiet line for a few seconds. */
  private line(down: boolean): void { this.start.line(down); this.unsaid(); if (down && this.built && this.hud) this.unsaid = this.hud.toast(t('line.off'), 'offline', 6000, true); }
  private unsaid: () => void = () => undefined;
  /** Another quality is being made ready, by the visitor's wish or because this one stutters: the last picture stays meanwhile, and one line says why. A change that is quick needs none, and one that has been read half stays until it can be read. */
  private adjusting(on: boolean): void {
    clearTimeout(this.wait); this.turning = on; if (!on && this.untaught) this.teach(); const { hud, host: { quality: q } } = this; if (on) { const was = q.tier; if (!this.busy) this.wait = window.setTimeout(() => { this.busy = hud?.toast(t(this.settings.quality === 'auto' && lower(q.tier, was) ? 'quality.smoother' : 'quality.busy'), 'wait', 0) ?? null; this.busyAt = performance.now(); }, 250); return; }
    if (this.busy) this.wait = window.setTimeout(() => { this.busy?.(); this.busy = null; }, Math.max(0, 2400 - performance.now() + this.busyAt));
  }
  private wait = 0; private busy: (() => void) | null = null; private busyAt = 0;
  setQuality(q: QualitySettings): void { if (this.mini) this.mini.pace = this.lean ? 1 / 16 : 0; this.finest?.say(q.tier); }
  /** He has chosen this quality himself, and it does not run smoothly here: one line says where a lighter one is, once for each. */
  private strained(tier: QualityTier): void { if (this.screen !== 'play' || this.settings.quality !== tier || this.heavy.has(tier)) return; this.heavy.add(tier); this.hud?.toast(t(this.touch ? 'quality.slow.touch' : 'quality.slow'), 'sliders', 10000); }
  /** The quality that he had chosen himself has made this device close the page, or take the graphics system from it (Engine, `eased`): the campus chooses by itself again. He hears of it as soon as he is out there. */
  ease(was: QualityTier): void { this.settings.quality = 'auto'; saveSettings(this.settings); write('finest', 'no'); write('eased', was); if (this.book?.current === 'settings') this.book.retell(); }
  /** A small device: the maps take less memory, and the round one is drawn less often. */
  private get lean(): boolean { const q = this.host.quality.tier; return q === 'mini' || q === 'low'; }
  /** What size the screen is, in letters. */
  private fit(anew = true): void { const w = this.el.clientWidth || innerWidth, h = this.el.clientHeight || innerHeight, r = rem(), now = `${w} ${h} ${r} ${devicePixelRatio}`; if (!anew && now === this.box) return; this.box = now; this.room = null; if (this.dive?.turned(w, h)) this.landed(true); sized(this.el, w, h, r); this.fresh(); this.sky?.resize(); }
  /** Size for which all this was last laid out. */ private box = '';
  /** The instruments anew, in another size or language. Behind the start page they are painted at once, so that the first step has nothing left to draw. */
  private fresh(): void { this.hud?.resize(); if (!this.started) this.hud?.rehearse(); }
  /** The visitor has taken hold of something else: thumbs on the glass (`finger`: the first of them, which works at once), or mouse and keys. */
  private hands(on: boolean, finger: PointerEvent | null = null): void {
    this.thumbs = on; const { hud } = this; if (hud) { if (on && !this.pad) { const act = (a: UIAction) => () => this.act(a); this.pad = new TouchPad(this.host, { map: act('map'), menu: act('pause'), sky: act('time'), photo: act('photo'), gesture: act('gesture'), names: () => this.hud?.names.peek(5), tap: () => { if (this.hud?.talk.open) this.hud.talk.pass(); else if (this.hud?.gestures.open) this.hud.gestures.close(); else this.pass(); } }); this.el.prepend(this.pad.el); } if (this.pad) { this.pad.release(); this.pad.gestures = !!this.host.play; } hud.setTouch(on, this.pad, this.card.el); if (!on) this.el.insertBefore(this.card.el, this.start.el); this.notices(); } this.apply(); if (finger && !this.pictures) this.pad?.take(finger);
  }
  /** Short messages stand among the other words while walking with thumbs, else in their corner above every page. */
  private notices(): void { const { hud } = this; if (hud) (this.thumbs && this.screen === 'play' ? hud.news : this.el).append(hud.toasts); }

  // ---- screens ----------------------------------------------------------------------------------------------------
  private show(to: Screen): void {
    const was = this.screen; this.screen = to; this.el.dataset.screen = to === 'play' && !this.built ? 'look' : to; if (!this.built && (was === 'play') !== (to === 'play')) { if (to !== 'play') this.start.returning(false); this.early?.(to === 'play'); } if (to !== 'menu') { this.menu?.close(); this.menu = null; } if (to !== 'play' && this.dive) this.landed(true);
    if (to !== 'finest' && this.finest) { this.freeFinest(); this.finest.el.remove(); this.finest = null; write('finest', true); } if (to !== 'book' && this.book) { if (this.dive) this.book.leave(); else this.book.dispose(); this.book = null; this.host.setPaused(false); } if (to !== 'pins' && this.pins) { this.pins.dispose(); this.pins = null; this.host.setPaused(false); } if (to !== 'sheet' && this.sheet) { this.freeSheet(); this.sheet.remove(); this.sheet = null; }
    if (to !== 'sky' && this.sky) { const el = this.sky.el; this.sky = null; this.freeSky(); el.inert = true; el.classList.add('out'); setTimeout(() => el.remove(), 260); } if (to !== 'photo' && to !== 'sky' && this.photo) { this.freePhoto(); this.photo.dispose(); this.photo = null; this.host.photo.exit(); }
    // A page that is only invisible still costs a phone a millisecond in every frame, and its pictures memory.
    this.start.el.inert = to !== 'start'; clearTimeout(this.gone); if (to !== 'start') this.gone = window.setTimeout(() => { this.start.el.hidden = true; }, 500); else if (this.start.el.hidden) { this.start.el.hidden = false; this.start.el.querySelector('.face[aria-checked=true]')?.scrollIntoView({ block: 'nearest', inline: 'center' }); }
    if (to === 'start') { const focus = () => { if (this.screen === 'start' && !this.start.el.contains(document.activeElement)) this.start.focus(); }; requestAnimationFrame(() => requestAnimationFrame(focus)); /* hidden things cannot take the focus, and it becomes visible with the next frame */ } else if (to === 'play') (document.activeElement as HTMLElement | null)?.blur?.(); this.pad?.release(); this.notices();
    if (this.hud) { this.hud.el.inert = to !== 'play' || !this.built; if (to !== 'play') { this.hud.names.hide(); this.hud.gestures.close(); this.host.controls.touchUse?.(false); } } this.nav.run(to !== 'play' && to !== 'photo'); if (to === 'play' && this.leaves) this.first(); if (to === 'play' && this.again) { this.again = false; this.help(); } if (MODE[was] !== MODE[to]) this.ctx?.events.emit('ui:mode', { mode: to === 'sky' && this.photo ? 'photo' : MODE[to] });
  }
  /** Out onto the campus. The first time ever a line of keys helps; the place where one starts needs no introduction, its name stands under the round map. */
  private begin(chosen = false): void {
    if (!this.built) { this.chosen ||= chosen; this.show(this.early ? 'play' : 'start'); this.wide(); return; } chosen ||= this.chosen; const first = !this.started; this.started = true; this.sound('start'); if (!first) { this.show('play'); return; }
    this.leaves = true; this.hush = !chosen; this.knew = read('finest', null) === true; if (this.offers) this.offer(); else this.show('play'); this.wide();
  }
  private get offers(): boolean { return this.tells && !this.pictures && this.host.quality.tier !== 'ultra' && read('finest', null) === null; }
  /** Before his first step, if he sees the campus in less than its finest quality and has never been told that there is one: which one he has, and the finest at one touch. Whatever he does then, he will not be asked again. */
  private offer(): void {
    this.show('finest'); const f = (this.finest = new FinestCard(this.host.quality.tier, { keep: () => this.show('play'), settings: () => this.openPage('settings'), take: () => {
      this.turning = true; this.show('play'); requestAnimationFrame(() => setTimeout(() => { this.turning = false; this.save((s) => { s.quality = 'ultra'; }); if (!this.turning && this.untaught) this.teach(); })); // the card has gone from the glass before the work begins
    } })); this.el.append(f.el); this.freeFinest = trap(f.el); quietly(f.take);
  }
  /** The first moment out there. */
  private first(): void {
    this.leaves = false; this.played = performance.now(); this.slower = 1.4; this.teach(); const { hud } = this, was = read<QualityTier | null>('eased', null), now = this.host.quality.tier; if (this.pictures || !hud) return;
    if (was) { write('eased', null); hud.toast(t('quality.eased', { tier: t(`set.${was}`) }), 'sliders', 12000); } else if (this.tells && this.knew && !this.returns && !hud.lesson.active && this.settings.quality === 'auto' && now !== 'ultra') hud.toast(t('finest.line', { tier: t(`set.${now}`) }), 'sliders', 9000);
  }
  /** Instead of the start page: he was out on the campus a moment ago, in this tab (src/core/here.ts). One line says so until it stands again; Escape, or the word in that line, leads to the start page all the same. */
  resume(): void { this.returns = true; this.start.returning(true); this.begin(); }
  /** The graphics system has gone and the page starts again by itself in a moment: the words of the way back stand there already. */
  leaving(): void { this.stopped = true; this.el.dataset.screen = 'look'; this.start.returning(true); }
  /** The whole glass of a phone, where the browser gives it away (on an iPhone it does not). It does so only just after a touch; when the page has come back by itself, that is the next one. */
  private wide(): void {
    const root = document.documentElement; if (!this.touch || window.innerWidth >= 1000 || document.fullscreenElement || !root.requestFullscreen) return;
    if (navigator.userActivation && !navigator.userActivation.isActive) addEventListener('pointerup', () => this.wide(), { once: true }); else void root.requestFullscreen().catch(() => undefined);
  }
  /** The very first time: four things and no more (lesson.ts), which one key ends; in pictures there is only a line of keys to show. */
  private teach(): void { if ((this.untaught = this.turning)) return; if (this.pictures) { if (!read('taught', false)) this.help(); } else if (this.hud && this.hud.help !== 'off' && !read('lesson', false)) this.hud.lesson.start(); }
  /** The keys, or where the thumbs go. Once they have been seen or used they stay away, also on the next visit; asking for help brings them back. */
  private help(): void { if (this.hud?.lesson.active) return; if (this.pictures && this.touch) { if (this.tip && this.hud) this.known = this.hud.toast(pick(this.tip), 'locate', 9000, true); write('taught', true); return; } this.hud?.teach(this.pictures); this.pad?.teach(() => write('taught', true)); }
  private enter(): void { if (this.started) this.show('play'); else this.begin(true); }
  openMenu(): void {
    const { ctx } = this; if (!this.built) { this.show('start'); return; } if (!ctx) return; this.show('menu'); this.menu?.close(); this.menu = this.makeMenu(ctx); this.el.append(this.menu.el); this.menu.open(); this.sound('open');
  }
  private makeMenu(ctx: GameContext): Menu {
    const item = (key: MenuItem['key'], ic: MenuItem['icon'], go: () => void, hint?: string): MenuItem => ({ key, icon: ic, go, ...(hint && !this.touch ? { hint } : {}) }), page = (id: PageId) => () => this.openPage(id), p = ctx.player.position, e = ctx.env, where = this.blind ? undefined : this.where?.at(p.x, -p.z); // that is what he is trying to find out
    const music = musicRow(this.settings.music, (on) => { this.save((s) => { s.music = on; }); this.sound('tick'); }, this.host.audio);
    return new Menu([item('pause.continue', 'arrow', () => this.show('play'), 'Esc'), ...(this.plays ? [{ ...item('play.exit', 'close', () => this.quits(), 'G'), text: this.plays }] : []), ...(this.blind ? [] : [item('map.title', 'map', page('map'), 'M')]), ...(this.guide.active ? [item('guide.menu', 'flag', () => { this.stop(true); this.show('play'); }, this.plays ? undefined : 'G')] : []), item('visit.title', 'visitor', page('visit')), ...(this.pictures ? [] : [item('sky.title', 'sky', () => this.openSky(), 'T'), item('photo.title', 'camera', () => this.openPhoto(), 'P'), ...(this.host.play?.games ? [item('games.title', 'games', page('games'))] : [])]), item('set.title', 'sliders', page('settings')), item('help.title', 'help', page('help'), 'H'), ...(this.pictures ? (this.living ? [item('set.toWalk', 'walk', () => this.host.quality.set('auto'))] : []) : [item('pause.character', 'student', () => this.show('start'))])],
      [this.silent ? h('span') : music.el, h('div', { class: 'menu-end' }, langSwitch((l) => this.setLanguage(l)), h('button', { type: 'button', class: 'link', onclick: page('credits') }, t('credits')))], [this.pictures ? 'pin' : sky(e.weather, e.night > 0.5), [where, this.pictures ? '' : clock(e.hour)].filter(Boolean).join(getLang() === 'zh' ? '，' : ', ')], music.free);
  }
  openPage(id: PageId, arg?: string): void {
    if (id === 'map' && this.blind) id = 'help'; // the map would tell him where he is
    if (!this.book) { if (this.screen !== 'book') this.origin = /^(sheet|sky|finest|pins)$/.test(this.screen) ? 'play' : this.screen; this.show('book'); this.book = new Book(this, (l) => this.setLanguage(l)); this.el.append(this.book.el); this.host.setPaused(this.built); /* until then it goes on being built behind the page */ this.sound('open'); } else this.sound('page');
    this.book.open(id, arg); if (id === 'help' && this.started) this.again = true; if (id === 'map' && !this.atlas?.trees) void this.shades(); // the line was down when they were asked for
  }
  /** Off the page and back to the campus, where he begins with it. */
  /** The button of the drone, on the campus or beside the open menu. The press that asks for it gives the mouse to the campus as well, so that it can be steered at once. */
  private flies(): void { if (this.screen !== 'play') { this.play('drone'); return; } if (!this.touch) this.host.controls.lock?.(); this.sound('select'); this.host.play?.start?.('drone'); }
  /** What is being played has a way out, and the key for it is G. The drone has its own. */
  /** What the key G ends, in its own words: a game, or the waiting for the shuttle. */ private get plays(): string | undefined { const q = this.host.play?.activity()?.hints.find((q) => q.key === 'G'); return q && pick(q.text); }
  /** Out of the saddle or the game, from the campus itself or from beside the open menu: back out there first, for that is where things are put away. */
  quits(): void { if (this.screen === 'pins') { this.sound('close'); this.host.play?.quit(); return; } /* that map goes with its game */ if (this.screen !== 'play') this.show('play'); else if (!this.touch) this.host.controls.lock?.(); this.sound('close'); if (!this.host.play?.quit()) this.act('use'); }
  play(id: Activity['id']): void { if (!this.started || !this.built) return; this.show('play'); this.sound('select'); this.host.play?.start?.(id); }
  /** The game has changed what the big map is wanted for. */
  pinned(): void { const m = this.host.play?.pinmap?.() ?? null; if (m) this.pins?.look(); else if (this.screen === 'pins') this.show('play'); }
  /** Asked in every frame out on the campus: does a game want a place pointed out? */
  private pinning(): void {
    const m = this.host.play?.pinmap?.(); if (!m || this.pinsAsked) return; this.pinsAsked = true; void part(() => import('./pinmap.ts')).then(({ PinScreen }) => { if (this.host.play?.pinmap?.() !== m || this.screen !== 'play') return; this.show('pins'); this.pins = new PinScreen(this, m); this.el.append(this.pins.el); this.host.setPaused(true); this.sound('open'); }).catch((e: unknown) => { console.warn('map', e); m.shut(); }).finally(() => { this.pinsAsked = false; });
  }
  openPlace(id: string): void {
    const p = this.place(id); if (!p) return; if (this.book) { this.book.open('map', id); return; } if (this.sheet) { this.freeSheet(); this.sheet.remove(); this.sheet = null; } this.origin = 'play'; this.show('sheet');
    this.sheet = placeSheet(this, p, false, () => this.close()); this.el.append(this.sheet); this.freeSheet = trap(this.sheet, this.sheet.querySelector<HTMLElement>('h2')); this.sound('open');
  }
  openSky(): void {
    const ctx = this.ctx; if (!ctx) return; this.origin = this.photo ? 'photo' : 'play'; this.show('sky'); this.sky = this.makeSky(ctx); this.el.append(this.sky.el); this.freeSky = trap(this.sky.el); this.sky.focus(); this.sound('open');
  }
  private makeSky(ctx: GameContext): SkyPanel { return new SkyPanel(() => ctx.env, this.host.sky, { change: () => this.sound('tick'), hand: () => { if (this.settings.live) this.follow(false); }, live: this.live, follow: (on) => this.follow(on), close: () => this.close(), reduced: () => this.reduced }); }
  openPhoto(): void {
    if (!this.ctx || !this.started) return; this.origin = 'play'; this.show('photo'); this.host.photo.enter(); this.photo = new PhotoMode(this.host, this.touch, { leave: () => this.close(), sky: () => this.openSky(), shutter: () => this.sound('shutter'), saved: (ok) => this.hud?.toast(t(ok ? 'photo.saved' : 'photo.failed'), ok ? 'check' : 'help') }); this.el.append(this.photo.el); this.freePhoto = trap(this.photo.el); this.sound('open');
  }
  /** One step back: out of a page to where it was opened. */
  close(): void {
    const s = this.screen; if (s === 'start' || s === 'play') return; if (s === 'pins') { this.pins?.back(); return; } this.sound('close'); if (s === 'book' || s === 'sky') { const o = this.origin; this.origin = 'play'; if (o === 'menu') this.openMenu(); else this.show(o === 'book' ? 'play' : o); } else this.show('play');
  }

  // ---- keys -------------------------------------------------------------------------------------------------------
  /** From the game's input while walking. */
  action(a: UIAction): void { this.dive?.hurry(); this.act(a); }
  /** The browser took the mouse back (Escape, or another window). */
  lockLost(): void { if (this.screen === 'play' && performance.now() - this.played > 400) this.act('pause'); }
  /** The same key may arrive from the game's input and from the page; the second one is dropped. */
  private act(a: UIAction): void {
    if (this.stopped || (this.pictures && /^(time|photo|gesture|jump)$/.test(a))) return; if (a === 'namesOff') { this.hud?.names.hold(false); return; } const now = performance.now(); if (this.acted.a === a && now - this.acted.t < 60) return; this.acted = { a, t: now }; if (this.screen === 'start' && !this.book) return; const on = this.screen;
    if (a === 'pause') { if (on === 'play') this.openMenu(); else if (on === 'menu') this.show('play'); else if (!this.book?.back()) this.close(); }
    else if (a === 'map') { if (this.book?.current === 'map' || on === 'pins') this.close(); else if (this.blind) { if (on === 'play') this.host.play?.button?.('map', true); } else if (this.started) { this.hud?.done('map'); this.hud?.lesson.did('map'); this.openPage('map'); } } else if (a === 'help') { if (this.book?.current === 'help') this.close(); else this.openPage('help'); }
    else if (!this.started || on === 'book' || on === 'pins') return; else if (a === 'time') { if (on === 'sky') this.close(); else this.openSky(); } else if (a === 'photo') { if (this.photo) this.show('play'); else this.openPhoto(); }
    else if (on === 'play' && this.hud && !this.dive) this.walking(a, this.hud);
  }
  /** What a key means while walking: first the conversation, then the gestures, then the names, then whatever is in reach. */
  private walking(a: UIAction, hud: Hud): void {
    if (this.flown) return; /* every other key belongs to the drone */ hud.soon(); if (a === 'view') hud.lesson.did('see'); else if (a === 'bell' && hud.lesson.open && this.host.controls.device === 'pad') { hud.lesson.skip(); return; }
    const n = ANSWER[a], row = { left: -1, right: 1 }[a as 'left'], col = { up: -1, down: 1 }[a as 'up'], cross = CROSS[a]; if (hud.talk.open) { if (a === 'use' || a === 'jump') hud.talk.choose(); else if (n !== undefined) hud.talk.choose(n); else if (col) hud.talk.move(col); else if (a === 'guide' && this.host.play?.activity()) this.stop(); /* the card with the result does not hold him back */ return; }
    if (hud.gestures.open && (a === 'use' || n !== undefined || row)) { if (row) hud.gestures.move(row); else hud.gestures.choose(n); return; } if (cross) { this.act(cross); return; } const f = hud.names.focus;
    if (a === 'gesture') { hud.names.hide(); hud.gestures.toggle(); if (hud.gestures.open) hud.lesson.did('act'); } else if (a === 'names') { hud.gestures.close(); if (!this.host.play?.activity()?.view) hud.names.hold(true); } else if (a === 'range') { this.mini?.cycle(this.reduced); this.sound('tick'); } else if (a === 'use') { if (f) this.openPlace(f.id); else this.use(); } else if (a === 'guide') { if (f && this.atlas) this.guideTo(this.atlas.spot(f)); else this.stop(); }
  }
  /** Enter, a click or a tap: yes to what is on the screen. */
  private confirm(): void { const hud = this.hud; if (!hud || this.dive || this.flown || this.screen !== 'play') return; if (hud.talk.open) hud.talk.choose(); else if (hud.gestures.open) hud.gestures.choose(); else this.pass(); }
  /** Something said in passing has been read. */
  private pass(): boolean { const p = this.host.play; if (!p?.talk()?.aside) return false; p.choose(0); return true; }
  private key(e: KeyboardEvent): void {
    if (e.ctrlKey || e.metaKey || e.altKey || e.repeat) return; if (e.key !== 'Shift') this.dive?.hurry(); const el = e.target as HTMLElement | null, typing = !!el && /^(input|textarea|select)$/i.test(el.tagName) && !/range|checkbox/.test((el as HTMLInputElement).type);
    if (e.key === 'Escape') { if (!e.defaultPrevented) this.act('pause'); return; } if (typing || this.screen === 'finest') return; if (this.screen === 'start') { this.setOff(e); return; }
    if (this.thumbs && !FORCED && this.screen === 'play' && /^(Key[WASDEQNMVGTPZBCHF]|Arrow|Space|Shift)/.test(e.code)) this.hands(false);
    if (this.screen === 'play') { if (e.key === 'Enter') { if (this.hud?.lesson.open) this.hud.lesson.skip(); else this.confirm(); } else if (this.hud?.gestures.open && /^Digit[5-9]$/.test(e.code)) this.hud.gestures.choose(Number(e.code[5]) - 1); return; } const a = ({ KeyM: 'map', KeyT: 'time', KeyP: 'photo', KeyH: 'help' } as Record<string, UIAction>)[e.code]; if (a) { e.preventDefault(); this.act(a); } else if (e.code === 'KeyG' && this.screen === 'menu') { if (this.plays) this.quits(); else if (this.guide.active) { this.stop(true); this.show('play'); } }
  }
  /** On the opening page: whoever presses a key to walk wants to go. The same key then counts for what lies behind the page, so that he sets off while he still holds it. */
  private setOff(e: KeyboardEvent): void {
    const go = /^(Key[WASD]|Arrow(Up|Down|Left|Right))$/.test(e.code), yes = /^(Enter|NumpadEnter|Space)$/.test(e.code) && (!e.target || e.target === document.body); if (!(go || yes) || e.defaultPrevented || this.stopped) return;
    e.preventDefault(); e.stopImmediatePropagation(); /* twice within a moment would mean: run */ this.begin(); if (go && this.screen === 'play') document.body.dispatchEvent(new KeyboardEvent('keydown', { code: e.code, key: e.key, bubbles: true }));
  }
  /** Key E: the thing in reach; else what the sign or the card on the screen offers; else the words somebody has just said are read; else the place whose walls are in front. */
  private use(): void { const it = this.it; if (it && !(it.kind === 'read' && it.placeId)) { it.use(); this.slow = 0; return; } if (!it && !this.hud?.prompted && !this.hud?.arriving && this.pass()) return; if (this.blind || this.host.taken) return; /* the page of the house at hand would give the answer away */ const id = it?.placeId ?? this.hud?.arriving?.id ?? this.front?.id; if (id) this.openPlace(id); }

  // ---- places, guidance, walks ------------------------------------------------------------------------------------
  place(id: string): Place | null { return this.byId.get(id) ?? null; }
  guideTo(to: Spot, walk = false): void { if (!this.skip(to.id)) this.leaveWalk(); if (!this.lead(to)) return; this.enter(); if (walk && this.host.autopilot) { this.guide.led = true; this.host.autopilot(this.guide.points); } }
  goal(to: Spot, from: { x: number; z: number } | undefined = this.ctx?.player.position): Target {
    const l = lawn(to.id); if (l) return { id: to.id, name: to.name, ...l }; const { graph, atlas } = this, place = this.place(to.id), b = to.building, d = from && graph && this.doors.nearest(to.id, from.x, from.z, (x0, z0, x1, z1) => graph.route(x0, z0, x1, z1, this.settings.stepFree), place && atlas ? (q) => atlas.distance(place, q.x, -q.z) < 6 : undefined);
    return d ? { id: to.id, name: to.name, ...front(d), cx: d.x, cz: d.z, door: true } : { id: to.id, name: to.name, x: to.x, z: -to.y, cx: b ? b.cx : to.x, cz: b ? -b.cy : -to.y };
  }
  private lead(to: Spot): boolean { const g = this.goal(to); if (this.guide.start(g, this.settings.stepFree) || (this.settings.stepFree && this.guide.start(g, false))) return true; this.toast(t('map.noroute')); return false; }
  /** Key G: off the bicycle first, then the route. */
  private stop(route = false): void { if (!route && this.host.play?.quit()) return; if (this.guide.active || this.walk) this.sound('close'); this.leaveWalk(); this.guide.stop(); }
  /** Whoever goes to a stop of his walk by himself, or lets himself be set down there, stays on the walk: what lies before that stop is left out. */
  private skip(id: string): boolean { const k = this.walk, i = k ? k.w.stops.findIndex((s, n) => n >= k.at && s.placeId === id) : -1; if (!k || i < 0) return false; k.at = i; return true; }
  goTo(to: Spot): void { this.travel((this.atlas && before(this, to)) ?? to, to.id); }
  /** `id`: the place whose name or icon he chose. Is it a stop of his walk, he has come there. */
  travel(to: Arrival, id = ''): void {
    const on = this.skip(id); if (on || (id && this.guide.target?.id === id)) this.guide.stop(); if (on) this.card.hide(); this.aimed = this.place(id) ? { id, x: to.x, y: to.y, on: false } : null; if (this.dive) { this.due = false; this.landed(true); }
    const d = this.above(to); if (!d) { this.host.teleport(to.x, -to.y, to.heading, to.up); this.enter(); if (on) this.atStop(); return; }
    this.due = on; this.dive = d; this.aloft = true; this.el.classList.add('flying'); this.el.append(d.el); this.sound('dive'); this.buzz(14, 0.2, 0.3, 60); this.enter(); d.start();
  }
  /** The way down to it out of the map, if this is the moment for it: the campus stands, and he does not mind things that move. */
  private above(to: Arrival): Dive | null {
    const { ctx, carto } = this; if (!ctx || !carto || !this.atlas || !this.host.fly || !this.built || this.reduced || this.pictures || this.photo || !Dive.can || (!this.started && this.offers)) return null;
    try { return new Dive(this.host, to, carto, ctx.env.season, roofs(this, to.x, to.y), [this.el.clientWidth, this.el.clientHeight], this.book?.lift() ?? null); } catch (e) { console.warn('dive', e); return null; }
  }
  /** On his way down, in every frame after the lens has its place. */
  private down(d: Dive): void {
    const seen = d.metres !== null, p = this.ctx!.player.position, w = this.ctx!.world; d.update(); if (!seen && d.metres !== null) this.ring?.lay(p.x, w.floorHeight(p.x, p.z, p.y + 0.3), p.z); this.slower = 1; if (d.over) this.landed();
  }
  /** His feet are on the ground: the ring runs out, one hears it, and a telephone or a controller lets the hands feel it. */
  private touchdown(): void { if (!this.aloft) return; this.aloft = false; this.ring?.land(); this.sound('arrive'); this.buzz(22, 0.4, 0.3, 150); }
  /** The lens is behind him: the instruments come back, and the place says its name. `cut`: something else came in between. */
  private landed(cut = false): void {
    const { dive: d, hud, due } = this; if (!d) return; this.dive = null; this.due = false; this.el.classList.remove('flying'); if (cut) { d.end(); this.aloft = false; this.ring?.hide(); if (due) this.atStop(); return; } this.touchdown(); this.seen.x = 1e9; this.slower = 0.25; this.watch(); if (due) this.atStop(); if (hud && this.near && !this.blind && !this.card.open && hud.arriving?.id !== this.near.id) hud.setArrival(this.near);
  }
  /** Something to feel, for thumbs on a glass (ms) or for hands on a controller (0…1 each, ms). */
  private buzz(glass: number, strong: number, weak: number, ms: number): void { if (this.touch) navigator.vibrate?.(glass); else this.host.controls.rumble?.(strong, weak, ms); }
  /** A place that was chosen before the campus stood, now that it can say where there is room. */
  landing(to: Arrival): Arrival { return this.atlas ? again(this, to) : to; }
  spotName(x: number, y: number): string { return this.where?.at(x, y) ?? ''; }
  private spot(id: string): Spot | null { const p = this.place(id); return p && this.atlas ? this.atlas.spot(p) : null; }
  startWalk(id: string, there: boolean): void {
    const w = this.content.walks.find((x) => x.id === id), p = this.ctx?.player.position, first = w && this.spot(w.stops[0].placeId); if (!w || !p || !first) return; this.leaveWalk(); this.guide.stop(); const near = Math.hypot(first.x - p.x, first.y + p.z) < 40;
    if (there || near) { this.walk = { w, at: 0 }; if (there) this.goTo(first); else { this.enter(); this.atStop(); } } else { this.walk = { w, at: 0 }; if (this.lead(first)) this.enter(); else this.walk = null; }
  }
  /** A walk ends without a word: with G, with another goal, or at its last stop. */
  private leaveWalk(): void { this.walk = null; this.card.hide(); }
  /** At a stop: what there is to know, and the way on, which waits until the first lines are read. */
  private atStop(): void { const k = this.walk; if (!k) return; const p = this.place(k.w.stops[k.at].placeId); if (p) { this.named.add(p.id); this.visit(p.id); } this.card.show(this, k.w, k.at); this.hud?.setArrival(null); /* one card for one place */ const n = ++k.at, next = k.w.stops[n] && this.spot(k.w.stops[n].placeId); if (next) setTimeout(() => { if (this.walk === k && k.at === n && !this.due) this.lead(next); }, 900); else this.walk = null; }
  private arrived(id: string, name: Text): void { if (this.blind) { this.leaveWalk(); return; } /* he came by while he had to find out where he is */ this.sound('arrive'); const k = this.walk; if (k && k.w.stops[k.at]?.placeId === id) { this.atStop(); return; } const p = this.place(id); if (p) { this.named.add(id); this.visit(id); } const w = p ? null : this.content.art.find((q) => q.id === id); this.hud?.setArrival(p ?? { id: '', name, summary: w && w.artist ? { en: `${w.artist}, ${w.year}`, zh: `${w.artist}，${w.year}` } : null }); }
  private visit(id: string): void { if (this.been.has(id)) return; this.been.add(id); write('been', [...this.been]); }
  /** Which described place the visitor is at: against its walls, or on its ground; and whether a building stands right in front. */
  private watch(): void {
    const { atlas, ctx, hud } = this; if (!atlas || !ctx || !hud) return; const x = ctx.player.position.x, y = -ctx.player.position.z, was = this.seen, h0 = hud.lens.heading; if (Math.abs(x - was.x) + Math.abs(y - was.y) < 0.6 && Math.abs(turn(h0 - was.a)) < 5) return; this.seen = { x, y, a: h0 }; const a = (h0 * Math.PI) / 180, ax = x + Math.sin(a) * 8, ay = y + Math.cos(a) * 8; let best: Place | null = null, low = Infinity, front: Place | null = null, close = 22;
    if (this.card.open) { const p = this.place(this.card.place); if (p && atlas.distance(p, x, y) > 28) this.card.pass(); }
    const aim = this.aimed, off = aim ? Math.hypot(aim.x - x, aim.y - y) : 0; if (aim && off < 20 && !aim.on) { aim.on = true; aim.x = x; aim.y = y; } else if (aim?.on && off > 14) this.aimed = null; const mine = this.aimed?.on ? this.aimed.id : '';
    for (const p of atlas.ranked) {
      if (p.id === mine) { low = -Infinity; best = p; } const [mx, my] = atlas.middle(p); if (Math.abs(mx - x) > 170 || Math.abs(my - y) > 170) continue; const walls = atlas.parts.has(p.id), d = atlas.distance(p, x, y), ahead = walls && d < 26 && atlas.distance(p, ax, ay) < Math.max(0.5, d - 5), own = p === this.near;
      const reach = (walls ? (ahead ? 24 : 9) : 10) + (own ? 6 : 0), v = d - p.weight * 1.5 - (ahead ? 9 : 0) + (walls ? 0 : 14) - (own ? 4 : 0); if (d < reach && v < low) { low = v; best = p; } if (ahead && d < close) { close = d; front = p; }
    }
    this.front = front; const hush = this.hush; this.hush = false; hud.near = best; if (best === this.near) return; this.near = best; ctx.events.emit('poi:near', { id: best?.id ?? null }); if (!best) return; this.visit(best.id); if (this.blind || this.named.has(best.id)) return; this.named.add(best.id); if (!hush && !this.card.open) hud.setArrival(best);
  }

  // ---- voice, language, settings ------------------------------------------------------------------------------------
  /** Subtitle for what somebody says. */
  say(who: Text | string, line: Text | string): void { this.hud?.say(pick(who), pick(line)); }
  sound(s: UiSound): void { this.host.audio?.play(s); }
  toast(text: string, ic?: IconName, ms?: number): void { this.hud?.toast(text, ic, ms); }
  setLanguage(l: Lang): void { this.settings.lang = l; saveSettings(this.settings); setLang(l); setUnits(unitsOf(this.settings)); this.speak(); this.ctx?.events.emit('lang:changed', { lang: l }); this.sound('tick'); void this.fonts().then(() => this.fresh()); }
  private speak(): void { document.documentElement.lang = getLang() === 'zh' ? 'zh-CN' : 'en'; document.title = t('title'); retranslate(this.el); markLang(this.el); this.start.label(); this.hud?.language(); this.high?.language(); this.facts(); this.book?.retell(); this.card.retell(this); if (this.menu) { this.menu.el.remove(); this.openMenu(); } }
  /** Worth knowing while one waits: how the campus was made, and what stands on it. */
  private facts(): void { const top = this.content.places.filter((p) => p.weight > 1 && pick(p.summary)).sort(() => Math.random() - 0.5).slice(0, 14).map((p): Fact => ({ title: heading(p.name), text: pick(p.summary) })), out: Fact[] = []; for (const f of (['load.f1', 'load.f2', 'load.f3', 'load.f4'] as const)) out.push({ text: t(f) }, ...top.splice(0, 2)); this.start.setFacts([...out, ...top]); }
  readonly live: Live;
  /** The hour, the day and the weather of Atlanta, from now on or not any more. Nothing jumps back when it ends. */
  follow(on: boolean): void { this.save((s) => { s.live = on; }); if (on) this.live.start(); else this.live.stop(); }
  save(change: (s: Settings) => void): void { const q = this.settings.quality; change(this.settings); saveSettings(this.settings); this.apply(); if (this.settings.quality !== q) this.host.quality.set(this.settings.quality); }
  private apply(): void {
    const s = this.settings, { hud } = this; setUnits(unitsOf(s)); this.calm = this.still(); this.el.classList.toggle('reduced', this.calm); this.el.classList.toggle('is-touch', this.touch); document.documentElement.classList.toggle('thumbs', this.touch); document.documentElement.style.setProperty('--em-text', String(s.text)); this.fit(); if (hud) { hud.help = s.hud; hud.names.permanent = s.names === 'always'; }
    if (!this.ctx) return; const c = this.host.controls; c.sensitivity = s.sensitivity; c.invertY = s.invertY; c.fov = s.fov; for (const b of Object.keys(s.volume) as AudioBus[]) this.host.audio?.setVolume(b, (b as string) === 'music' && !s.music ? 0 : s.volume[b]);
  }
  private season(s: Season): void { if (this.mini) this.mini.season = s; if (this.book?.current === 'map') void this.carto?.open(s, () => this.book?.repaint()); }

  // ---- every frame --------------------------------------------------------------------------------------------------
  update(dt: number): void {
    const { ctx, hud } = this; if (!ctx || !hud || this.screen === 'book') return; const now = performance.now() / 1000, real = Math.min(0.1, now - this.last); this.last = now; this.sky?.update(real); if (!this.started) return; if (this.dive) this.down(this.dive); this.ring?.update(dt, this.dive?.metres ?? null); if (this.screen !== 'photo') this.guide.update(dt); this.trail?.update(dt, this.screen !== 'photo', hud.sign.stands); if (this.screen !== 'play') return;
    this.slow -= real; if (this.slow <= 0) { this.slow = 0.1; this.it = this.host.interactable(); if (this.thumbs && !FORCED && this.host.controls.device === 'pad') this.hands(false); } if (this.walk && this.blind) this.leaveWalk(); /* whoever has to find out where he is is not on a walk any more */ this.slower -= real; if (this.slower <= 0) { this.slower = 0.25; this.watch(); }
    hud.update(real, now, this.it, this.host.taken ? null : this.front, this.pictures || document.pointerLockElement !== null, this.card.open ? this.card.place : null); this.above2(real, hud); this.paints(real, hud); this.pinning();
  }
  /** While he is busy with a drone: the walker's instruments give way to what its lens shows. */
  private above2(dt: number, hud: Hud): void {
    const s = this.host.drone, on = !!s && s.phase !== 'off'; hud.offers(s, !on && hud.vacant); if (!s) return; hud.aloft(on, on && s.phase !== 'fly' && s.phase !== 'home'); if (on) hud.cell.update(s); hud.el.classList.toggle('homeward', s.phase === 'home'); if (!on && !this.high) return;
    if (!this.asked2) { this.asked2 = true; const { ctx, atlas } = this; if (ctx && atlas) void part(() => import('./drone.ts')).then((m) => { this.high = new m.DroneView({ ctx, atlas, where: this.where, lens: hud.lens, sight: () => this.host.drone, sound: (x) => this.sound(x), keys: () => hud.keysOf(this.host.play?.activity() ?? null), device: () => this.host.controls.device }); hud.el.before(this.high.el); }, (e: unknown) => { this.asked2 = false; console.warn('drone view', e); }); }
    this.high?.update(dt, (this.room ??= this.free()));
  }
  /** A game draws over the picture: a scale, a sight, a circle that closes. */
  private paints(dt: number, hud: Hud): void {
    const p = this.host.play; if (!p?.paint) return; let g = this.pane; if (!g) { const ui = this, el = h('div', { class: 'pane' }); hud.el.before(el); g = this.pane = { el, on: false, lens: hud.lens, get room() { return (ui.room ??= ui.free()); }, put: (c) => el.append(c) }; } const on = p.paint(g, dt); if (on !== g.on) { g.on = on; g.el.classList.toggle('on', on); }
  }
  /** How much of the glass is free for it: with thumbs on a narrow one the row of buttons lies over its middle. */
  private free(): Room { const r = rem(), w = this.el.clientWidth || innerWidth, b = this.touch ? this.pad?.bar.getBoundingClientRect() : undefined, [left, right] = this.hud?.corners() ?? [null, null]; return { rem: r, w, h: this.el.clientHeight || innerHeight, top: b && b.width && b.left < w / 2 + 17.5 * r ? b.bottom + 0.7 * r : 0, touch: this.touch, calm: this.reduced, left, right, bar: b?.width ? { x: b.left, y: b.bottom } : null }; }
}
