import './base.css';
import './pages.css';
import './hud.css';
import FILES from 'virtual:assets';
import type { GameContext, GameEvents, GameSystem, QualitySettings, Season } from '../core/types.ts';
import { Doors, front } from '../play/doors.ts';
import type { App, PageId } from './app.ts';
import { Book, langSwitch, markLang } from './book.ts';
import { Cartographer } from './cartography.ts';
import { loadContent, NOTHING, type Content, type Place, type Walk } from './content.ts';
import { h, retranslate, trap } from './dom.ts';
import { Atlas, type Spot } from './geo.ts';
import { WalkGraph, type NavFile } from './graph.ts';
import { Guide, type Target } from './guide.ts';
import type { GuideTrail } from './guidetrail.ts';
import type { AudioBus, Interactable, Text, UIAction, UIHost, UiSound } from './host.ts';
import { Hud, sky } from './hud.ts';
import { clock, getLang, heading, pick, setLang, setUnits, t, type Lang } from './i18n.ts';
import { icon } from './icons.ts';
import { Menu, type MenuItem, musicRow } from './menu.ts';
import { MiniMap } from './minimap.ts';
import { PadNav } from './pad.ts';
import { PhotoMode } from './photo.ts';
import { placeSheet } from './sheet.ts';
import { graphics } from './graphics.ts';
import { StartPage, Wall, type Fact } from './start.ts';
import { loadSettings, read, saveSettings, unitsOf, write, type Settings } from './store.ts';
import { SkyPanel } from './sundial.ts';
import { isTouch, TouchPad } from './touch.ts';
import { WalkCard } from './walkcard.ts';
import { Where, type NamesFile } from './where.ts';

type Screen = 'start' | 'play' | 'menu' | 'book' | 'sheet' | 'sky' | 'photo';
const MODE: Record<Screen, GameEvents['ui:mode']['mode']> = { start: 'menu', menu: 'menu', play: 'play', book: 'map', sheet: 'panel', sky: 'panel', photo: 'photo' };
const BASE = `${import.meta.env.BASE_URL}assets/`;
const ANSWER: Partial<Record<UIAction, number>> = { one: 0, two: 1, three: 2, four: 3 };
/** The same address the game's loader uses, so that nothing is downloaded twice. */
const at = (path: string): string => (FILES[path] ? `${BASE}${path}?${FILES[path][1]}` : BASE + path);
/** Bytes that have to arrive before the first step, judged by the file list of this build: everything but the variants for other machines, and a dozen people and the nearest houses out of many. Later visits remember their own sum. */
function expect(low: boolean): number { let n = 4.2e6; for (const p in FILES) if (/^(world|props|sky|basis|vegetation|ground|buildings|characters)\/(?!near\/|p\/|portraits\/)/.test(p) && !(low ? p.replace(/(?=\.)/, '_half') in FILES : /_(half|low)\./.test(p))) n += FILES[p][0]; return n > 5e6 ? n : 40e6; }
/** The interface fetches its own small files before the engine exists, so the map is there when the campus is. */
async function json<T>(path: string): Promise<T> { for (let i = 0; ; i++) try { const r = await fetch(at(path), FILES[path] ? { cache: i ? 'reload' : 'force-cache' } : undefined); if (!r.ok) throw new Error(`${path}: HTTP ${r.status}`); return (await r.json()) as T; } catch (e) { if (i > 1) throw e; await new Promise((ok) => setTimeout(ok, 500 * 2 ** i)); } }
const maybe = <T>(path: string): Promise<T | null> => json<T>(path).catch((e: unknown) => { console.warn(`map: ${path}`, e); return null; });

export interface UIOptions { /** Use this instead of data/content (tests). */ content?: Content; /** Draw the guide line in the world; default true. */ drawGuide?: boolean }

/**
 * Everything the visitor sees that is not the campus. See host.ts for how it is mounted. The rule of docs/GAMEPLAY.md: the campus never asks, it only answers.
 * This file must stay free of three.js: it runs while three.js is still loading.
 */
export class UISystem implements GameSystem, App {
  readonly name = 'ui'; readonly el = h('div', { class: 'em-ui', 'data-screen': 'start' }); readonly guide = new Guide(); readonly touch = isTouch();
  ctx: GameContext | null = null; content: Content = NOTHING; atlas: Atlas | null = null; carto: Cartographer | null = null; graph: WalkGraph | null = null;
  settings: Settings = loadSettings(); been: Set<string> = new Set(read<string[]>('been', [])); started = false;
  private screen: Screen = 'start'; /** The campus stands and can be walked. */ private built = false; private chosen = false; private origin: Screen = 'play'; private wall: Wall; private start: StartPage; private lang: HTMLElement; private hud: Hud | null = null; private mini: MiniMap | null = null; private trail: GuideTrail | null = null; private where: Where | null = null;
  private book: Book | null = null; private menu: Menu | null = null; private sheet: HTMLElement | null = null; private freeSheet: () => void = () => undefined; private sky: SkyPanel | null = null; private photo: PhotoMode | null = null; private pad: TouchPad | null = null; private card = new WalkCard(); private nav: PadNav;
  private content0: Promise<Content>; private files: Promise<[Atlas, NavFile | null, NamesFile | null]>; private motion = matchMedia('(prefers-reduced-motion: reduce)'); private byId = new Map<string, Place>(); private doors = new Doors(); private avatarsAsked = false;
  /** `near`: the place one is at; `front`: the building one stands before. */
  private near: Place | null = null; private front: Place | null = null; private it: Interactable | null = null; private named = new Set<string>(); private hush = false; private walk: { w: Walk; at: number } | null = null;
  private slow = 0; private slower = 0; private last = 0; private acted = { a: '', t: 0 }; private played = 0; private expected = 0; private asked = 0; /** Show the keys once more when the help page closes. */ private again = false;

  constructor(readonly host: UIHost, private opts: UIOptions = {}) {
    setLang(this.settings.lang); setUnits(unitsOf(this.settings)); this.wall = new Wall(`${BASE}ui/ashlar.webp`); this.lang = langSwitch((l) => this.setLanguage(l));
    this.start = new StartPage({ start: () => this.begin(), avatar: (id) => { this.host.setAvatar(id); this.save((s) => { s.avatar = id; }); }, credits: () => this.openPage('credits'), settings: () => this.openPage('settings'), tick: () => this.sound('tick') }, this.touch);
    this.expected = read('bytes', 0) || expect(this.settings.quality === 'low'); this.start.progress(0, this.expected);
    this.nav = new PadNav({ root: () => ({ start: this.start.el, menu: this.menu?.el, book: this.book?.el, sheet: this.sheet, sky: this.sky?.el })[this.screen as 'start'] ?? null, back: () => { if (this.screen !== 'start') this.act('pause'); }, tab: (d) => this.book?.turn(d) });
    this.content0 = opts.content ? Promise.resolve(opts.content) : loadContent(); this.files = this.content0.then((c) => Promise.all([Atlas.load({ json }, c), maybe<NavFile>('world/nav.json'), maybe<NamesFile>('world/names.json')])); void Doors.load({ json }).then((d) => { this.doors = d; });
  }
  get reduced(): boolean { return this.settings.motion === 'reduced' || (this.settings.motion === 'auto' && this.motion.matches); }

  // ---- life cycle -------------------------------------------------------------------------------------------------
  /** Puts the start page on the screen at once, in front of a wall that grows with what has arrived. */
  mount(parent: HTMLElement): void {
    this.el.append(this.card.el, this.start.el, this.wall.el, this.lang); parent.append(this.el); this.nav.run(true); this.speak(); this.apply(); this.listen(); void this.content0.then((c) => { this.know(c); this.facts(); });
    requestAnimationFrame(() => setTimeout(() => { if (graphics() === 'software') this.start.warn('gpu.soft'); })); // after the first picture
  }
  private listen(): void {
    this.motion.addEventListener('change', () => this.apply()); addEventListener('keydown', (e) => this.key(e)); addEventListener('resize', () => this.hud?.resize()); document.addEventListener('em:gpu-lost', () => this.halt('gpu.lost'));
    // The mouse while walking: normally the browser has given it to the game and there is nothing to point with.
    addEventListener('mousemove', (e) => { if (this.screen === 'play' && !this.touch && !document.pointerLockElement) this.hud?.loose(Math.abs(e.movementX) + Math.abs(e.movementY)); });
    addEventListener('pointerdown', (e) => { if (this.screen === 'play' && !e.button && document.pointerLockElement) this.confirm(); });
    addEventListener('wheel', (e) => { const h = this.screen === 'play' ? this.hud : null, b = h?.talk.open ? h.talk : h?.gestures.open ? h.gestures : null; if (!b) return; b.move(Math.sign(e.deltaY)); e.preventDefault(); e.stopPropagation(); }, { capture: true, passive: false });
  }
  private know(c: Content): void { this.content = c; for (const p of c.places) this.byId.set(p.id, p); }
  /** Bytes done and asked for so far. More is asked for while loading, so the sum of the last visit, or what the file list says, keeps the figure honest. */
  setProgress(done: number, total: number): void { this.asked = Math.max(this.asked, total); if (this.built) return; const all = Math.max(total, this.expected), now = performance.now(); this.wall.progress = Math.min(0.96, done / all); if (now - this.told < 90 && done < all) return; this.told = now; this.start.progress(done, all); }
  private told = 0;

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; this.wall.progress = 1; this.start.almost(); this.know(await this.content0); const [atlas, nav, names] = await this.files; this.atlas = atlas; this.graph = nav && new WalkGraph(nav); this.where = names && new Where(names, atlas); this.carto = new Cartographer(atlas); if (this.graph) this.guide.bind(ctx, this.graph);
    const play = () => this.host.play, mini = (this.mini = new MiniMap(atlas, this.carto, this.guide, play)); mini.season = ctx.env.season;
    const hud = (this.hud = new Hud({ ctx, atlas, content: this.content, mini, guide: this.guide, where: this.where, touch: this.touch, play, sound: (s) => this.sound(s), open: (id) => this.openPlace(id), reduced: () => this.reduced, taught: () => write('taught', true) })); this.el.prepend(hud.el); this.el.append(hud.toasts);
    if (this.touch) { hud.setTouch(); const p = hud.promptElement(), hold = (on: boolean) => () => this.host.controls.touchUse?.(on); p.addEventListener('click', () => this.act('use')); p.addEventListener('pointerdown', hold(true)); for (const n of ['pointerup', 'pointercancel', 'pointerleave']) p.addEventListener(n, hold(false)); hud.leadElement().addEventListener('click', () => this.act('guide')); mini.el.firstElementChild!.addEventListener('click', () => this.act('map')); hud.arriveElement().addEventListener('click', () => { const a = hud.arriving; if (a) this.openPlace(a.id); }); }
    this.guide.onArrive = (to) => this.arrived(to.id, to.name); this.guide.onChange = () => { const g = this.guide.target, k = this.walk; if (!g) this.host.autopilot?.(null); else if (k && k.w.stops[k.at]?.placeId !== g.id) this.leaveWalk(); /* somebody asked for another way */ };
    const on = ctx.events; on.on('poi:open', (e) => this.openPlace(e.id)); on.on('npc:talk', (e) => { if (!this.host.play?.talk()) this.say('', e.line); }); on.on('env:changed', (e) => this.season(e.season)); on.on('player:teleport', () => { this.near = this.front = null; this.slower = 0.6; });
    this.apply(); await Promise.race([this.fonts(), new Promise((ok) => setTimeout(ok, 2500))]); hud.resize(); hud.language(); if (this.book?.current === 'map') this.book.open('map');
  }
  /** Relief and trees for the map come after everything else; the map is complete without them, only plainer. */
  private async later(): Promise<void> {
    const { atlas, carto, ctx } = this; if (!atlas || !carto || !ctx) return; if (this.opts.drawGuide !== false) void import('./guidetrail.ts').then((m) => { this.trail = new m.GuideTrail(ctx, this.guide); });
    const drawn = () => { this.mini?.repaint(); this.book?.repaint(); }; await carto.loadRelief(at('ui/relief.webp')); drawn(); await atlas.loadTrees(ctx.assets); drawn(); await carto.prepareFar(ctx.env.season); drawn();
  }
  private fonts(): Promise<unknown> {
    const f = document.fonts, zh = getLang() === 'zh'; if (!f) return Promise.resolve(); const face = zh ? ['300 32px "Campus Song"', '400 24px "Campus Song"', '300 32px "Crimson Pro CN"', '400 14px "Open Sans CN"', '700 14px "Open Sans CN"', '500 20px "Crimson Pro"'] : ['300 32px "Crimson Pro"', '400 24px "Crimson Pro"', 'italic 300 32px "Crimson Pro"', '400 14px "Open Sans"', '700 14px "Open Sans"'];
    return Promise.all(face.map((x) => f.load(x, zh ? '北Aa' : 'Aa').catch(() => [])));
  }
  /** The campus is built and the opening flight runs: the wall sinks, the campus fills the screen, the button opens. */
  async ready(): Promise<void> {
    if (this.asked > 1e6) write('bytes', this.asked); if (this.touch) { this.pad = new TouchPad(this.host, { map: () => this.act('map'), menu: () => this.act('pause'), sky: () => this.act('time'), photo: () => this.act('photo'), gesture: () => this.act('gesture'), names: () => this.hud?.names.peek(5), tap: () => this.confirm(), off: () => { if (!this.host.play?.quit()) this.act('use'); } }); this.el.prepend(this.pad.el); }
    this.wall.reduced = this.reduced; await this.wall.finish(); this.wall.leave(); this.built = true; this.start.open(); this.ctx?.events.emit('ui:mode', { mode: MODE[this.screen] }); if (this.screen === 'start') this.show('start'); void this.people(); void this.later();
  }
  private async people(): Promise<void> { if (this.avatarsAsked) return; this.avatarsAsked = true; try { this.start.setAvatars(await this.host.avatars(), this.settings.avatar); } catch (e) { console.warn('avatars', e); this.start.setAvatars([], null); } }
  /** The campus cannot be shown at all: say why, in plain words. */
  fail(why: 'webgl' | 'network'): void { this.halt(why === 'webgl' ? 'fail.webgl' : 'fail.net'); }
  private halt(key: 'gpu.lost' | 'fail.webgl' | 'fail.net'): void { if (this.el.querySelector('.halt')) return; const go = h('button', { type: 'button', class: 'btn main', onclick: () => location.reload() }, t('gpu.reload')); this.el.append(h('div', { class: 'halt', role: 'alertdialog', 'aria-label': t('title') }, h('div', null, h('header', { class: 'bar' }, h('h1', null, t('title'))), h('div', { class: 'halt-in' }, h('p', null, t(key)), go)))); go.focus(); }

  setQuality(_q: QualitySettings): void { /* the interface costs the same on every tier */ }

  // ---- screens ----------------------------------------------------------------------------------------------------
  private show(to: Screen): void {
    const was = this.screen; this.screen = to; this.el.dataset.screen = to; if (to !== 'menu') { this.menu?.close(); this.menu = null; }
    if (to !== 'book' && this.book) { this.book.dispose(); this.book = null; this.host.setPaused(false); } if (to !== 'sheet' && this.sheet) { this.freeSheet(); this.sheet.remove(); this.sheet = null; }
    if (to !== 'sky' && this.sky) { const el = this.sky.el; this.sky = null; el.classList.add('out'); setTimeout(() => el.remove(), 260); } if (to !== 'photo' && to !== 'sky' && this.photo) { this.photo.dispose(); this.photo = null; this.host.photo.exit(); }
    this.start.el.inert = to !== 'start'; if (to === 'start') { const focus = () => { if (this.screen === 'start' && !this.start.el.contains(document.activeElement)) this.start.focus(); }; requestAnimationFrame(() => requestAnimationFrame(focus)); /* hidden things cannot take the focus, and it becomes visible with the next frame */ } else if (to === 'play') { (document.activeElement as HTMLElement | null)?.blur?.(); this.pad?.release(); }
    if (this.hud) { this.hud.el.inert = to !== 'play'; if (to !== 'play') { this.hud.names.hide(); this.hud.gestures.close(); this.host.controls.touchUse?.(false); } } this.nav.run(to !== 'play' && to !== 'photo'); if (to === 'play' && this.again) { this.again = false; this.help(); } if (MODE[was] !== MODE[to]) this.ctx?.events.emit('ui:mode', { mode: to === 'sky' && this.photo ? 'photo' : MODE[to] });
  }
  /** Out onto the campus. The first time ever a line of keys helps; the place where one starts needs no introduction, its name stands under the round map. */
  private begin(chosen = false): void {
    if (!this.built) { this.chosen ||= chosen; this.show('start'); return; } chosen ||= this.chosen; const first = !this.started; this.started = true; this.sound('start'); this.show('play'); if (!first) return; this.played = performance.now(); this.slower = 1.4; this.hush = !chosen; if (!read('taught', false)) this.help();
    if (this.touch && window.innerWidth < 1000) void document.documentElement.requestFullscreen?.().catch(() => undefined);
  }
  /** The keys, or where the thumbs go. Once they have been seen or used they stay away, also on the next visit; asking for help brings them back. */
  private help(): void { this.hud?.teach(); this.pad?.teach(() => write('taught', true)); }
  private enter(): void { if (this.started) this.show('play'); else this.begin(true); }
  openMenu(): void {
    const { ctx } = this; if (!ctx) return; const item = (key: MenuItem['key'], ic: MenuItem['icon'], go: () => void, hint?: string): MenuItem => ({ key, icon: ic, go, ...(hint && !this.touch ? { hint } : {}) }), page = (id: PageId) => () => this.openPage(id), p = ctx.player.position, e = ctx.env, where = this.where?.at(p.x, -p.z); this.show('menu'); this.menu?.close();
    const music = musicRow(this.settings.music, (on) => { this.save((s) => { s.music = on; }); this.sound('tick'); }, this.host.audio);
    this.menu = new Menu([item('pause.continue', 'arrow', () => this.show('play'), 'Esc'), item('map.title', 'map', page('map'), 'M'), ...(this.guide.active ? [item('guide.menu', 'flag', () => { this.stop(true); this.show('play'); }, 'G')] : []), item('visit.title', 'visitor', page('visit')), item('sky.title', 'sky', () => this.openSky(), 'T'), item('photo.title', 'camera', () => this.openPhoto(), 'P'), item('set.title', 'sliders', page('settings')), item('help.title', 'help', page('help'), 'H'), item('pause.character', 'student', () => this.show('start'))],
      [music.el, h('div', { class: 'menu-end' }, langSwitch((l) => this.setLanguage(l)), h('button', { type: 'button', class: 'link', onclick: page('credits') }, t('credits')))], [sky(e.weather, e.night > 0.5), [where, clock(e.hour)].filter(Boolean).join(getLang() === 'zh' ? '，' : ', ')], music.free);
    this.el.append(this.menu.el); this.menu.open(); this.sound('open');
  }
  openPage(id: PageId, arg?: string): void {
    if (!this.book) { if (this.screen !== 'book') this.origin = this.screen === 'sheet' || this.screen === 'sky' ? 'play' : this.screen; this.show('book'); this.book = new Book(this, (l) => this.setLanguage(l)); this.el.append(this.book.el); this.host.setPaused(true); this.sound('open'); } else this.sound('page');
    this.book.open(id, arg); if (id === 'help' && this.started) this.again = true;
  }
  openPlace(id: string): void {
    const p = this.place(id); if (!p) return; if (this.book) { this.book.open('map', id); return; } if (this.sheet) { this.freeSheet(); this.sheet.remove(); this.sheet = null; } this.origin = 'play'; this.show('sheet');
    this.sheet = placeSheet(this, p, false, () => this.close()); this.el.append(this.sheet); this.freeSheet = trap(this.sheet, this.sheet.querySelector<HTMLElement>('h2')); this.sound('open');
  }
  openSky(): void {
    const ctx = this.ctx; if (!ctx) return; this.origin = this.photo ? 'photo' : 'play'; this.show('sky'); this.sky = new SkyPanel(() => ctx.env, this.host.sky, { change: () => this.sound('tick'), close: () => this.close(), reduced: () => this.reduced }); this.el.append(this.sky.el); this.sky.focus(); this.sound('open');
  }
  openPhoto(): void {
    if (!this.ctx || !this.started) return; this.origin = 'play'; this.show('photo'); this.host.photo.enter(); this.photo = new PhotoMode(this.host, this.touch, { leave: () => this.close(), sky: () => this.openSky(), shutter: () => this.sound('shutter'), saved: (ok) => this.hud?.toast(t(ok ? 'photo.saved' : 'photo.failed'), ok ? 'check' : 'help') }); this.el.append(this.photo.el); this.sound('open');
  }
  /** One step back: out of a page to where it was opened. */
  close(): void {
    const s = this.screen; if (s === 'start' || s === 'play') return; this.sound('close'); if (s === 'book' || s === 'sky') { const o = this.origin; this.origin = 'play'; if (o === 'menu') this.openMenu(); else this.show(o === 'book' ? 'play' : o); } else this.show('play');
  }

  // ---- keys -------------------------------------------------------------------------------------------------------
  /** From the game's input while walking. */
  action(a: UIAction): void { this.act(a); }
  /** The browser took the mouse back (Escape, or another window). */
  lockLost(): void { if (this.screen === 'play' && performance.now() - this.played > 400) this.act('pause'); }
  /** The same key may arrive from the game's input and from the page; the second one is dropped. */
  private act(a: UIAction): void {
    if (a === 'namesOff') { this.hud?.names.hold(false); return; } const now = performance.now(); if (this.acted.a === a && now - this.acted.t < 60) return; this.acted = { a, t: now }; if (this.screen === 'start' && !this.book) return; const on = this.screen;
    if (a === 'pause') { if (on === 'play') this.openMenu(); else if (on === 'menu') this.show('play'); else if (!this.book?.back()) this.close(); }
    else if (a === 'map') { if (this.book?.current === 'map') this.close(); else if (this.started) { this.hud?.done('map'); this.openPage('map'); } } else if (a === 'help') { if (this.book?.current === 'help') this.close(); else this.openPage('help'); }
    else if (!this.started || on === 'book') return; else if (a === 'time') { if (on === 'sky') this.close(); else this.openSky(); } else if (a === 'photo') { if (this.photo) this.show('play'); else this.openPhoto(); }
    else if (on === 'play' && this.hud) this.walking(a, this.hud);
  }
  /** What a key means while walking: first the conversation, then the gestures, then the names, then whatever is in reach. */
  private walking(a: UIAction, hud: Hud): void {
    const n = ANSWER[a]; if (hud.talk.open) { if (a === 'use' || a === 'jump') hud.talk.choose(); else if (n !== undefined) hud.talk.choose(n); return; } if (hud.gestures.open && (a === 'use' || n !== undefined)) { hud.gestures.choose(n); return; } const f = hud.names.focus;
    if (a === 'gesture') { hud.names.hide(); hud.gestures.toggle(); } else if (a === 'names') { hud.gestures.close(); hud.names.hold(true); } else if (a === 'range') { this.mini?.cycle(this.reduced); this.sound('tick'); } else if (a === 'use') { if (f) this.openPlace(f.id); else this.use(); } else if (a === 'guide') { if (f && this.atlas) this.guideTo(this.atlas.spot(f)); else this.stop(); }
  }
  /** Enter, a click or a tap: yes to what is on the screen. */
  private confirm(): void { const hud = this.hud; if (!hud || this.screen !== 'play') return; if (hud.talk.open) hud.talk.choose(); else if (hud.gestures.open) hud.gestures.choose(); else this.pass(); }
  /** Something said in passing has been read. */
  private pass(): boolean { const p = this.host.play; if (!p?.talk()?.aside) return false; p.choose(0); return true; }
  private key(e: KeyboardEvent): void {
    if (e.ctrlKey || e.metaKey || e.altKey || e.repeat) return; const el = e.target as HTMLElement | null, typing = !!el && /^(input|textarea|select)$/i.test(el.tagName) && !/range|checkbox/.test((el as HTMLInputElement).type);
    if (e.key === 'Escape') { if (!e.defaultPrevented) this.act('pause'); return; } if (typing || this.screen === 'start') return;
    if (this.screen === 'play') { if (e.key === 'Enter') this.confirm(); else if (this.hud?.gestures.open && /^Digit[56]$/.test(e.code)) this.hud.gestures.choose(Number(e.code[5]) - 1); return; } const a = ({ KeyM: 'map', KeyT: 'time', KeyP: 'photo', KeyH: 'help' } as Record<string, UIAction>)[e.code]; if (a) { e.preventDefault(); this.act(a); }
  }
  /** Key E: the thing in reach, else the words somebody has just said, else the place whose name is on the screen or whose walls are in front. */
  private use(): void { const it = this.it; if (it && !(it.kind === 'read' && it.placeId)) { it.use(); this.slow = 0; return; } if (!it && this.pass()) return; const id = it?.placeId ?? this.hud?.arriving?.id ?? this.front?.id; if (id) this.openPlace(id); }

  // ---- places, guidance, walks ------------------------------------------------------------------------------------
  place(id: string): Place | null { return this.byId.get(id) ?? null; }
  guideTo(to: Spot, walk = false): void { this.leaveWalk(); if (!this.lead(to)) return; this.enter(); if (walk && this.host.autopilot) { this.guide.led = true; this.host.autopilot(this.guide.points); } }
  goal(to: Spot, from: { x: number; z: number } | undefined = this.ctx?.player.position): Target {
    const { graph, atlas } = this, place = this.place(to.id), b = to.building, d = from && graph && this.doors.nearest(to.id, from.x, from.z, (x0, z0, x1, z1) => graph.route(x0, z0, x1, z1, this.settings.stepFree), place && atlas ? (q) => atlas.distance(place, q.x, -q.z) < 6 : undefined);
    return d ? { id: to.id, name: to.name, ...front(d), cx: d.x, cz: d.z, door: true } : { id: to.id, name: to.name, x: to.x, z: -to.y, cx: b ? b.cx : to.x, cz: b ? -b.cy : -to.y };
  }
  private lead(to: Spot): boolean { const g = this.goal(to); if (this.guide.start(g, this.settings.stepFree) || (this.settings.stepFree && this.guide.start(g, false))) return true; this.toast(t('map.noroute')); return false; }
  /** Key G: off the bicycle first, then the route. */
  private stop(route = false): void { if (!route && this.host.play?.quit()) return; if (this.guide.active || this.walk) this.sound('close'); this.leaveWalk(); this.guide.stop(); }
  goTo(to: Spot): void { const v = this.graph && this.atlas?.vantage(to, this.graph), p = v || { x: to.x, y: to.y, heading: undefined }; if (this.guide.target?.id === to.id) this.guide.stop(); this.host.teleport(p.x, -p.y, p.heading); this.enter(); }
  private spot(id: string): Spot | null { const p = this.place(id); return p && this.atlas ? this.atlas.spot(p) : null; }
  startWalk(id: string, there: boolean): void {
    const w = this.content.walks.find((x) => x.id === id), p = this.ctx?.player.position, first = w && this.spot(w.stops[0].placeId); if (!w || !p || !first) return; this.leaveWalk(); this.guide.stop(); const near = Math.hypot(first.x - p.x, first.y + p.z) < 40;
    if (there || near) { if (there) this.goTo(first); else this.enter(); this.walk = { w, at: 0 }; this.atStop(); } else { this.walk = { w, at: 0 }; if (this.lead(first)) this.enter(); else this.walk = null; }
  }
  /** A walk ends without a word: with G, with another goal, or at its last stop. */
  private leaveWalk(): void { this.walk = null; this.card.hide(); }
  /** At a stop: what there is to know, and the way on, which waits until the first lines are read. */
  private atStop(): void { const k = this.walk; if (!k) return; const p = this.place(k.w.stops[k.at].placeId); if (p) { this.named.add(p.id); this.visit(p.id); } this.card.show(this, k.w, k.at); k.at++; const next = k.w.stops[k.at] && this.spot(k.w.stops[k.at].placeId); if (next) setTimeout(() => { if (this.walk === k) this.lead(next); }, 900); else this.walk = null; }
  private arrived(id: string, name: Text): void { this.sound('arrive'); const k = this.walk; if (k && k.w.stops[k.at]?.placeId === id) { this.atStop(); return; } const p = this.place(id); if (p) { this.named.add(id); this.visit(id); } const w = p ? null : this.content.art.find((q) => q.id === id); this.hud?.setArrival(p ?? { id: '', name, summary: w && w.artist ? { en: `${w.artist}, ${w.year}`, zh: `${w.artist}，${w.year}` } : null }); }
  private visit(id: string): void { if (this.been.has(id)) return; this.been.add(id); write('been', [...this.been]); }
  /** Which described place the visitor is at: against its walls, or on its ground; and whether a building stands right in front. */
  private watch(): void {
    const { atlas, ctx, hud } = this; if (!atlas || !ctx || !hud) return; const x = ctx.player.position.x, y = -ctx.player.position.z, a = (hud.lens.heading * Math.PI) / 180, ax = x + Math.sin(a) * 8, ay = y + Math.cos(a) * 8; let best: Place | null = null, low = Infinity, front: Place | null = null, close = 22;
    if (this.card.open) { const p = this.place(this.card.place); if (p && atlas.distance(p, x, y) > 28) this.card.hide(); }
    for (const p of atlas.ranked) {
      const [mx, my] = atlas.middle(p); if (Math.abs(mx - x) > 170 || Math.abs(my - y) > 170) continue; const walls = atlas.parts.has(p.id), d = atlas.distance(p, x, y), ahead = walls && d < 26 && atlas.distance(p, ax, ay) < Math.max(0.5, d - 5), own = p === this.near;
      const reach = (walls ? (ahead ? 24 : 9) : 10) + (own ? 6 : 0), v = d - p.weight * 1.5 - (ahead ? 9 : 0) + (walls ? 0 : 14) - (own ? 4 : 0); if (d < reach && v < low) { low = v; best = p; } if (ahead && d < close) { close = d; front = p; }
    }
    this.front = front; const hush = this.hush; this.hush = false; hud.near = best; if (best === this.near) return; this.near = best; ctx.events.emit('poi:near', { id: best?.id ?? null }); if (!best) return; this.visit(best.id); if (this.named.has(best.id)) return; this.named.add(best.id); if (!hush && !this.card.open) hud.setArrival(best);
  }

  // ---- voice, language, settings ------------------------------------------------------------------------------------
  /** Subtitle for what somebody says. */
  say(who: Text | string, line: Text | string): void { this.hud?.say(pick(who), pick(line)); }
  sound(s: UiSound): void { this.host.audio?.play(s); }
  toast(text: string): void { this.hud?.toast(text); }
  setLanguage(l: Lang): void { this.settings.lang = l; saveSettings(this.settings); setLang(l); setUnits(unitsOf(this.settings)); this.speak(); this.ctx?.events.emit('lang:changed', { lang: l }); this.sound('tick'); void this.fonts().then(() => this.hud?.resize()); }
  private speak(): void { document.documentElement.lang = getLang() === 'zh' ? 'zh-CN' : 'en'; document.title = t('title'); retranslate(this.el); markLang(this.el); this.start.label(); this.hud?.language(); this.facts(); this.book?.retell(); this.card.retell(this); if (this.menu) { this.menu.el.remove(); this.openMenu(); } }
  /** Worth knowing while one waits: how the campus was made, and what stands on it. */
  private facts(): void { const top = this.content.places.filter((p) => p.weight > 1 && pick(p.summary)).sort(() => Math.random() - 0.5).slice(0, 14).map((p): Fact => ({ title: heading(p.name), text: pick(p.summary) })), out: Fact[] = []; for (const f of (['load.f1', 'load.f2', 'load.f3', 'load.f4'] as const)) out.push({ text: t(f) }, ...top.splice(0, 2)); this.start.setFacts([...out, ...top]); }
  save(change: (s: Settings) => void): void { const q = this.settings.quality; change(this.settings); saveSettings(this.settings); this.apply(); if (this.settings.quality !== q) this.host.quality.set(this.settings.quality); }
  private apply(): void {
    const s = this.settings, { hud } = this; setUnits(unitsOf(s)); this.el.classList.toggle('reduced', this.reduced); this.el.classList.toggle('is-touch', this.touch); this.wall.reduced = this.reduced; const text = String(s.text); if (document.documentElement.style.getPropertyValue('--em-text') !== text) { document.documentElement.style.setProperty('--em-text', text); hud?.resize(); } if (hud) { hud.help = s.hud; hud.names.permanent = s.names === 'always'; }
    if (!this.ctx) return; const c = this.host.controls; c.sensitivity = s.sensitivity; c.invertY = s.invertY; c.fov = s.fov; for (const b of Object.keys(s.volume) as AudioBus[]) this.host.audio?.setVolume(b, (b as string) === 'music' && !s.music ? 0 : s.volume[b]);
  }
  private season(s: Season): void { if (this.mini) this.mini.season = s; void this.carto?.prepareFar(s).then(() => this.mini?.repaint()); }

  // ---- every frame --------------------------------------------------------------------------------------------------
  update(dt: number): void {
    const { ctx, hud } = this; if (!ctx || !hud || this.screen === 'book') return; const now = performance.now() / 1000, real = Math.min(0.1, now - this.last); this.last = now; this.sky?.update(real); if (!this.started) return; if (this.screen !== 'photo') this.guide.update(dt); this.trail?.update(dt, this.screen !== 'photo'); if (this.screen !== 'play') return;
    this.slow -= real; if (this.slow <= 0) { this.slow = 0.1; this.it = this.host.interactable(); } this.slower -= real; if (this.slower <= 0) { this.slower = 0.25; this.watch(); this.pad?.ride(this.host.play?.activity()?.id === 'bike'); }
    hud.update(real, now, this.it, this.front, document.pointerLockElement !== null, this.card.open ? this.card.place : null);
  }
}
