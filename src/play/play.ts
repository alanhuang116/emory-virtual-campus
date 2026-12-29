import * as THREE from 'three';
import type { GameContext, GameSystem } from '../core/types.ts';
import type { Text } from '../ui/host.ts';
import type { Cartographer } from '../ui/cartography.ts';
import type { Atlas } from '../ui/geo.ts';
import type { Place } from '../ui/content.ts';
import type { ArtEntry, Game, Gesture, Marker, Pane, PinMap, Play, PlayerControl, PropSpots, Role, Spot3, Stage, TalkView } from './contracts.ts';
import type { InteractSystem } from './interact.ts';
import { landmarks, named, type Landmark, type Street } from './directions.ts';
import { Doors, front, onFoot, type Door } from './doors.ts';
import { PhotoEye } from './photos.ts';
import { type Outcome, Results } from './results.ts';
import { Save } from './save.ts';
import { pages, People, sound, Talk, type Voice } from './talk.ts';

/*
 * The campus never asks, it only answers (docs/GAMEPLAY.md): nothing in here starts by itself. Wiring, in src/game.ts, after `await ui.init(ctx)` (it needs the places,
 * the outlines, the footpaths and the guide of the interface):
 *
 *   const { createPlay } = await import('./play/play.ts'), play = await createPlay({
 *     ctx: this.engine.ctx, interact, player, crowd, props, guide: ui.guide, atlas: ui.atlas, places: ui.content.places, lang: getLang, calm: () => ui.reduced,
 *     route: (x0, z0, x1, z1) => ui.graph?.route(x0, z0, x1, z1, ui.settings.stepFree) ?? null, activities: [],   // bike, frisbee, shuttle: whatever has `activity`, `quit` or `markers`
 *   });
 *   interact.onTalk = (id) => play.talkTo(id); this.engine.add(play); return play;
 *
 * and in src/main.ts, after `await ui.init(…)`:  host.play = await g.play(ui);   PlaySystem updates `interact`, nobody else does.
 */

interface GuideLike { readonly target: { id: string; name: Text; x: number; z: number; cx?: number; cz?: number } | null; /** x, z pairs. */ readonly points?: Float32Array; start(t: { id: string; name: Text; x: number; z: number; cx: number; cz: number; /** x, z is in front of a door: the line goes on to it from the walkway. */ door?: boolean }): boolean; stop(): void }
export type About = NonNullable<ReturnType<Stage['about']>>;
export interface CrowdLike extends Partial<Stage> { nearest?(p: THREE.Vector3, r: number): { id: number; distance: number; x: number; z: number; role?: Role } | null; startTalk?(id: number): string }
type Activity = ReturnType<Play['activity']>;
/** What a module of activities brings along: bicycle, frisbee, shuttle, drone, games. */
export interface Pastime {
  /** A button at the right thumb, one of `activity().thumbs`, is held or let go. */ button?(id: string, down: boolean): void;
  /** The visitor wants to begin with it here and now; false: this is something else. */ start?(id: string): boolean;
  /** For the page of games: what it is called, and how well it went so far. */ readonly games?: readonly Game[];
  /** Draws over the picture; false: nothing now. See `Play.paint`. */ paint?(p: Pane, dt: number): boolean; /** See `Play.pinmap`. */ pinmap?(): PinMap | null;
  readonly name?: string; /** For the key hints; the same object as long as nothing in it changed. */ activity?(): Activity; /** Something is going on, also when `activity` has nothing to say yet: a drone takes off or lands. */ readonly active?: boolean;
  /** Get off, stop playing: true when something was going on. */ quit?(): boolean; /** That has been asked for already, and things are being put away. */ storing?(): boolean;
  /** For the maps: the stops, the game on the lawn, a bicycle left under a tree. A new array when something changed and only then; `at` may move without it. */ markers?(): readonly Marker[];
}
export interface PlayDeps {
  ctx: GameContext; interact: InteractSystem; lang: () => 'en' | 'zh'; /** Reduced motion, as the visitor has set it; without this the browser is asked. */ calm?(): boolean;
  /** Whatever exists of it; without `hold` a conversation just does not hold anybody. */ player?: Partial<PlayerControl>; /** Without it there is nobody to talk to. */ crowd?: CrowdLike; props?: Partial<PropSpots>;
  /** The line on the ground (`ui.guide`). It is only ever drawn because the visitor asked for it. */ guide?: GuideLike; /** Along the footpaths, as x, z pairs. */ route?(x0: number, z0: number, x1: number, z1: number): { points: Float32Array; length: number } | null;
  atlas?: Pick<Atlas, 'buildings' | 'areas' | 'paths'> | null; places?: readonly Place[]; activities?: readonly Pastime[];
  /** Draws the big map: a game that is going to want it has it made ready beforehand, little by little. */ carto?: Cartographer | null;
}
/** Of places.json, what only the gameplay needs. */
interface Extra { /** Works after "Look for …" and after 找. */ looks?: Text; /** What a visitor may really enter. Where the doors are is not written here but in doors.json; x and y (north) help only where that knows none. */ door?: { text: Text; x?: number; y?: number } }
/** What the parts of the gameplay share. */
export interface Core {
  readonly ctx: GameContext; readonly deps: PlayDeps; readonly calm: boolean; readonly save: Save; readonly speech: Talk; readonly interact: InteractSystem; /** Shows what has come out of a game, and waits for his answer. */ show(r: Outcome): void;
  readonly places: ReadonlyMap<string, Place>; readonly extra: ReadonlyMap<string, Extra>; readonly arts: ReadonlyMap<string, ArtEntry>; readonly marks: readonly Landmark[]; readonly streets: readonly Street[];
  rnd(): number; /** A moment later, in game time: nothing happens while the game is paused. */ later(s: number, f: () => void): void; floor(x: number, z: number): number;
  /** Metres from a point to a place: to its outline when it has one. */ apart(id: string, x: number, z: number): number; /** Places around the visitor, what they look at first; `seen`: only what is in sight, and what is in front of them from further away. */ nearPlaces(r: number, seen?: boolean): Place[];
  route(x0: number, z0: number, x1: number, z1: number): Float32Array | null; /** The main door of this place that is nearest on foot from here; null when it is not a house or its doors are not known. */ entrance(id: string): Door | null; /** Draws the way on the ground, to that door. */ lead(t: { id: string; name: Text; x: number; z: number }): boolean;
}

const T = (en: string, zh: string): Text => ({ en, zh });
const GESTURES: readonly Gesture[] = [{ id: 'wave', name: T('Wave', '挥手') }, { id: 'cheer', name: T('Cheer', '欢呼') }, { id: 'clap', name: T('Clap', '鼓掌') }, { id: 'point', name: T('Point', '指一指') }, { id: 'sit', name: T('Sit down', '坐下') }, { id: 'selfie', name: T('Selfie', '自拍') }, { id: 'drone', name: T('Drone', '无人机') }, { id: 'games', name: T('Games', '玩一玩') }];
/** Emory's own calendar, as linked in data/content/visit.json. */
const CALENDAR = 'https://www.emory.edu/events';
/** Things of which there are many. General on purpose, true on every day and on every one of them; what is a fact comes from visit.json. The boards are kiosks with arrows on one side and a map on the
 *  other, the directories either a map or arrows. No key is named here or in talk.ts: half of the visitors have none. */
const THINGS: Record<string, { name: Text; verb: Text; line: Text; link?: { text: Text; url: string } }> = {
  board: { name: T('Information kiosk', '校园信息亭'), verb: T('Read the kiosk', '看看信息亭'), line: T('Arrows to the library, the Quadrangle and the museum on one side, a map of campus on the other. What is on this week is in the university’s own calendar.', '一面写着图书馆、中央方庭和博物馆怎么走，另一面是校园地图。这周有什么活动，学校自己的日历上都有。'), link: { text: T('Open the events calendar', '打开活动日历'), url: CALENDAR } },
  directory: { name: T('Campus sign', '校园指路牌'), verb: T('Read the sign', '看看指路牌'), line: T('The way to the library, the Quadrangle, the museum and the shuttles. Your own map even knows where you are.', '图书馆、中央方庭、博物馆、校车站怎么走，上面都有。你自己那张地图还知道你现在在哪儿。') },
  phone: { name: T('Blue-light phone', '蓝灯紧急电话'), verb: T('What is this phone for?', '这部电话是做什么的？'), line: T('For emergencies: press the button and you are connected to Emory’s police. The light makes it easy to find at night.', '紧急求助用的：按下按钮，就能接通埃默里的校警。亮着蓝灯，夜里一眼就能找到。') },
  repair: { name: T('Repair stand', '自行车修理架'), verb: T('Look at the tools', '看看工具'), line: T('Tools on steel cables and a pump, for anybody with a bicycle.', '钢索上挂着工具，旁边有打气筒，骑车的人都可以用。') },
  shelter: { name: T('Shuttle stop', '校车站'), verb: T('Read the sign', '看看站牌'), line: T('Emory’s shuttles are free, and nobody asks for an ID. Where they are right now: emory.tripshot.com.', '埃默里的校车免费，上车不看证件。车开到哪儿了，可以在 emory.tripshot.com 上查。') },
};

export class PlaySystem implements GameSystem, Play, Core {
  readonly name = 'play'; readonly ctx: GameContext; readonly interact: InteractSystem; readonly save: Save; readonly speech: Talk; readonly people: People; readonly eye: PhotoEye; readonly results: Results; version = 1;
  readonly places: Map<string, Place>; extra: ReadonlyMap<string, Extra> = new Map(); arts: ReadonlyMap<string, ArtEntry> = new Map(); doors = new Doors(); marks: readonly Landmark[]; readonly streets: readonly Street[];
  private mode = 'menu'; private wait = 0; private px = 0; private pz = 0; private off: (() => void)[] = []; private jobs: { t: number; f: () => void }[] = []; private list: readonly Marker[] = []; private stale = true; private act: Activity = null; private goal: GuideLike['target'] = null; /** The door the route leads to. */ private gate: Door | null = null; private theirs: (readonly Marker[] | undefined)[] = [];

  constructor(readonly deps: PlayDeps, o: { storage?: string } = {}) {
    const { ctx } = deps; this.ctx = ctx; this.interact = deps.interact; this.save = new Save(o.storage); this.places = new Map((deps.places ?? []).map((p) => [p.id, p])); const a = deps.atlas; this.marks = landmarks(deps.places ?? [], a?.buildings ?? [], a?.areas ?? []); this.streets = named(a?.paths ?? []);
    this.speech = new Talk({ lang: deps.lang, now: () => ctx.time.now, position: ctx.player.position, player: deps.player ?? {}, calm: () => this.calm, changed: () => { this.version++; } }); this.people = new People(this); this.eye = new PhotoEye(this); this.results = new Results({ player: deps.player ?? {}, now: () => ctx.time.now, changed: () => { this.version++; } }); this.interact.busy = () => this.speech.open || this.results.open;
    const on = ctx.events, moved = () => { this.stale = true; this.version++; }; this.off.push(on.on('ui:mode', (e) => { this.mode = e.mode; if (e.mode === 'photo') void this.eye.forest(); }), on.on('ride:on', moved), on.on('ride:off', moved));
  }
  async init(_ctx?: GameContext): Promise<void> {
    const files = import.meta.glob('../../data/content/{places,art,dialogue}.json', { import: 'default' }), get = async (n: string): Promise<unknown> => { const k = Object.keys(files).find((f) => f.endsWith(`/${n}.json`)); try { return k ? await files[k]() : undefined; } catch (e) { console.warn(`content ${n}`, e); return undefined; } };
    const [doors, places, art, dialogue] = await Promise.all([Doors.load(this.ctx.assets), ...['places', 'art', 'dialogue'].map(get)] as const); this.doors = doors as Doors; onFoot((x, y, z) => this.step(x, y, z)); this.fill(places, art, dialogue);
  }
  /** The content files as they are; what makes no sense in them is left out. */
  fill(places: unknown, art: unknown, dialogue: unknown): void {
    const list = (v: unknown): Record<string, unknown>[] => ((Array.isArray(v) ? v : v && typeof v === 'object' ? Object.values(v).find(Array.isArray) ?? [] : []) as unknown[]).filter((x): x is Record<string, unknown> => !!x && typeof x === 'object'), text = (v: unknown): v is Text => !!v && typeof (v as Text).en === 'string' && typeof (v as Text).zh === 'string';
    this.extra = new Map(list(places).map((p) => { const d = p.door as Extra['door']; return [String(p.id), { ...(text(p.looks) ? { looks: p.looks } : {}), ...(d && text(d.text) ? { door: d } : {}) }]; }));
    this.arts = new Map((list(art) as unknown as ArtEntry[]).filter((a) => typeof a.id === 'string' && Number.isFinite(a.x) && Number.isFinite(a.y) && text(a.title) && text(a.about)).map((a) => [a.id, a])); this.people.use(dialogue); this.absent(); this.sights(); this.eye.prepare(); this.stale = true; this.version++;
  }

  /** A statue that does not stand there yet: nobody sends the visitor to it, speaks of it or turns left at it, and it is in no picture. Without the props nobody knows, and then all of them count. */
  private absent(): void {
    const up = this.deps.props?.sights?.(); if (!up?.length) return; const works = [...this.arts.values()].filter((a) => !up.some((s) => s.id === a.id)); this.marks = this.marks.filter((m) => { const gone = m.kind === 'thing' && works.some((a) => Math.hypot(a.x - m.x, a.y - m.y) < 3); if (gone) this.places.delete(m.id); return !gone; });
  }

  // ---- the loop -------------------------------------------------------------------------------------------------------------------
  update(dt: number): void {
    this.interact.update(dt); this.speech.update(dt, this.mode === 'play'); this.wait += dt; if (this.wait >= 0.1) { this.wait = 0; this.tick(); } for (let i = this.jobs.length - 1; i >= 0; i--) if ((this.jobs[i].t -= dt) <= 0) this.jobs.splice(i, 1)[0].f(); this.save.update(dt);
  }
  private tick(): void {
    const p = this.ctx.player.position, d = Math.hypot(p.x - this.px, p.z - this.pz), goal = this.deps.guide?.target ?? null, act = this.activity(), l = this.deps.activities; this.px = p.x; this.pz = p.z; if (d > 14) { this.speech.stop(); this.results.drop(); } // put somewhere else in the middle of a sentence
    let news = false; if (goal !== this.goal) { if (this.goal && !goal) this.arrived(this.goal, this.gate); this.goal = goal; this.gate = goal && (goal === this.meant?.goal ? this.meant.door : this.end(goal)); news = true; } if (l) for (let i = 0; i < l.length; i++) { const m = l[i].markers?.(); if (m !== this.theirs[i]) { this.theirs[i] = m; news = true; } } if (news) this.stale = true; if (news || act !== this.act) { this.act = act; this.version++; } if (this.wants && !this.going()) { const id = this.wants; this.wants = ''; this.start(id); }
  }
  later(s: number, f: () => void): void { this.jobs.push({ t: s, f }); }
  /** Of the route somebody has shown the visitor: which door, for two of them may lie one above the other. */
  private meant: { goal: GuideLike['target']; door: Door | null } | null = null;
  /** Of any other route: the door it is meant for, or else the one it happens to end at. */
  private end(g: { id: string; x: number; z: number }): Door | null {
    const l = this.deps.guide?.points, n = l?.length ?? 0, x = n > 1 ? l![n - 2] : g.x, z = n > 1 ? l![n - 1] : g.z; let best: Door | null = null, low = 12; for (const d of this.doors.of(g.id)) { const f = front(d), m = Math.hypot(f.x - g.x, f.z - g.z) < 0.5 ? 0 : Math.hypot(f.x - x, f.z - z); if (m < low) { low = m; best = d; } } return best;
  }
  /** There: the eyes go to the door for a moment, unless the visitor looks at it already, has it far behind, or cannot see it. The first movement of the mouse takes them back. */
  private arrived(g: NonNullable<GuideLike['target']>, d: Door | null): void {
    const p = this.ctx.player.position, x = d?.x ?? g.cx ?? g.x, z = d?.z ?? g.cz ?? g.z, far = Math.hypot(x - p.x, z - p.z), a = Math.abs(Math.atan2(Math.sin(Math.atan2(x - p.x, -(z - p.z)) - this.interact.heading()), Math.cos(Math.atan2(x - p.x, -(z - p.z)) - this.interact.heading())));
    if (far > (d ? 14 : 45) || far < 1 || a < 0.3 || a > 1.9 || this.calm || this.speech.open || this.hidden(x, z, far)) return; const at = { x, y: (d ? d.y : this.floor(x, z)) + 1.9, z }, till = this.ctx.time.now + 1.6; if (sound(at)) this.deps.player?.attend?.(() => (this.ctx.time.now < till ? at : null));
  }

  // ---- Core -----------------------------------------------------------------------------------------------------------------------
  rnd(): number { return Math.random(); }
  get calm(): boolean { return this.deps.calm?.() ?? matchMedia('(prefers-reduced-motion: reduce)').matches; }
  floor(x: number, z: number): number { const w = this.ctx.world, g = w.groundHeight(x, z); return Math.max(g, w.floorHeight(x, z, g + 3)); }
  apart(id: string, x: number, z: number): number { const m = this.marks.find((q) => q.id === id), p = this.places.get(id); if (m?.ring) return ringDistance(m.ring, x, -z); return p ? Math.hypot(p.x - x, -p.y - z) : Infinity; }
  nearPlaces(r: number, seen = false): Place[] {
    const p = this.ctx.player.position, h = this.interact.heading(), out: { q: Place; v: number }[] = [];
    for (const q of this.places.values()) {
      if (/-lot$|^former|rose-library/.test(q.id)) continue; const m = this.marks.find((k) => k.id === q.id), cx = m?.x ?? q.x, cz = -(m?.y ?? q.y), far = Math.hypot(cx - p.x, cz - p.z), face = far < 2 ? 1 : Math.cos(Math.atan2(cx - p.x, -(cz - p.z)) - h), reach = seen ? r + Math.max(0, face - 0.8) * 450 : r; if (far > reach + 100) continue; const d = this.apart(q.id, p.x, p.z);
      if (d <= reach && !(seen && d > 20 && this.hidden(cx, cz, d))) out.push({ q, v: d + (d < 3 ? 0 : 40 * (1 - face)) + (q.importance - 1) * 5 });
    } return out.sort((a, b) => a.v - b.v).map((x) => x.q);
  }
  /** Something else stands in front of it. Asked a few times when a conversation begins, never while walking. */
  private hidden(x: number, z: number, d: number): boolean { const c = this.ctx.player.position, o = this.eyes.set(c.x, c.y + 1.7, c.z), v = this.toward.set(x, this.floor(x, z) + 6, z).sub(o).normalize(), h = this.ctx.world.raycast(o, v, d, true); return !!h && h.distance < d - 6; }
  private eyes = new THREE.Vector3(); private toward = new THREE.Vector3();
  /** A step by the measures of the player's own feet (src/player/motor.ts), who is 0.32 m wide to each side; just enough room is a hand's breadth more. */
  private step(x: number, y: number, z: number): { x: number; y: number; z: number; room: 0 | 1 | 2 } | null {
    const w = this.ctx.world, h = w.floorHeight(x, z, y + 0.45); if (h - y > 0.3 || y - h > 0.42) return null; const p = this.toward, free = (r: number): boolean => { w.resolveCapsule(p.set(x, h, z), r, 1.75); return Math.hypot(p.x - x, p.z - z) <= 0.08; };
    const room = free(0.9) ? 2 : free(0.4) ? 1 : 0; if (room) return { x, y: h, z, room }; free(0.32); return { x: p.x, y: h, z: p.z, room };
  }
  route(x0: number, z0: number, x1: number, z1: number): Float32Array | null { return this.deps.route?.(x0, z0, x1, z1)?.points ?? null; }
  entrance(id: string): Door | null { const p = this.ctx.player.position; return this.doors.nearest(id, p.x, p.z, (a, b, c, e) => this.deps.route?.(a, b, c, e) ?? null, (d) => this.apart(id, d.x, d.z) < 6); }
  lead(t: { id: string; name: Text; x: number; z: number }): boolean { const d = this.entrance(t.id), m = this.marks.find((q) => q.id === t.id), g = this.deps.guide; if (!g?.start(d ? { ...t, ...front(d), cx: d.x, cz: d.z, door: true } : { ...t, cx: m?.x ?? t.x, cz: m ? -m.y : t.z })) return false; this.meant = { goal: g.target, door: d }; return true; }

  // ---- people and things ---------------------------------------------------------------------------------------------------------
  /** `interact.onTalk`: somebody out of the crowd. */
  talkTo(id: number): void { void this.people.with(id); }
  /** Works of art, boards, phones, doors: one prompt in reach, one look, a few lines. A work that does not stand in the world has none: nobody is asked to look closer at empty grass. */
  private sights(): void {
    for (const f of this.found.splice(0)) f(); const at = new Map((this.deps.props?.sights?.() ?? []).map((s) => [s.id, s])), add = (x: number, y: number, z: number, reach: number, weight: number, verb: Text, use: () => void) => this.found.push(this.interact.add({ x, y, z, reach, weight, label: () => verb, use }));
    for (const a of this.arts.values()) { const s = at.get(a.id); if (s) add(s.x, s.y, s.z, 3.6, 0.25, LOOK, () => void this.study(a, { x: s.x, y: s.y + Math.min(2.6, s.height * 0.6), z: s.z })); }
    for (const s of at.values()) { const t = THINGS[s.kind]; if (t && !this.arts.has(s.id)) add(s.x, s.y, s.z, 2.2, 0, t.verb, () => void this.speech.converse(thing(t.name, s.x, s.y + 1.5, s.z), async (d) => { const l = this.people.thing(s.kind) ?? t.line; if (!t.link) await d.say(l); else if ((await d.ask(l, [{ text: t.link.text, leave: true }, { text: T('Not now', '先不看了'), leave: true }])) === 0) open(t.link.url, '_blank', 'noopener'); })); }
    for (const [id, { door: g }] of this.extra) {
      const p = this.places.get(id); if (!g || !p) continue; const own = this.doors.of(id), many = new Set(own.map((d) => d.name)).size > 1, spots = own.length ? own : Number.isFinite(g.x) && Number.isFinite(g.y) ? [{ x: g.x!, y: this.floor(g.x!, -g.y!), z: -g.y!, name: null }] : [];
      for (const o of spots) add(o.x, o.y, o.z, 3, 0.05, INSIDE, () => void this.speech.converse(thing(many && o.name ? T(o.name, o.name) : p.name, o.x, o.y + 1.6, o.z, DOOR), async (d) => { const l = pages(g.text); for (let i = 0; i + 1 < l.length; i++) await d.say(l[i]); if ((await d.ask(l[l.length - 1], [{ text: T('Read more about it', '看看详细介绍'), leave: true }, { text: T('Not now', '先不看了'), leave: true }])) === 0) this.ctx.events.emit('poi:open', { id }); }));
    }
  }
  private found: (() => void)[] = [];
  /** Look closer: what it is, who made it, what to notice. */
  private async study(a: ArtEntry, at: Spot3): Promise<void> {
    const by = [a.artist, a.year].filter(Boolean).join(', '), v: Voice = { name: a.title, ...(by ? { role: a.material ? T(`${by}. ${a.material.en}`, `${by}。${a.material.zh}`) : T(by, by) } : {}), head: () => at }; await this.speech.converse(v, async (d) => { for (const x of pages(a.about)) await d.say(x); });
  }

  // ---- Play: read and used by the interface ----------------------------------------------------------------------------------------
  talk(): TalkView | null { return this.results.view ?? this.speech.view; } choose(i: number): void { if (this.results.open) this.results.choose(i); else this.speech.choose(i); }
  show(r: Outcome): void { this.speech.leave(); this.results.show(r); }
  markers(): readonly Marker[] { if (this.stale) { this.stale = false; this.list = this.gather(); } return this.list; }
  /** Racks, stops, works, whatever the activities add, and the goal of the route. */
  private gather(): Marker[] {
    const out: Marker[] = [], racks: { x: number; y: number; z: number; n: number }[] = [], g = this.goal; for (const b of this.deps.props?.bikes?.() ?? []) { const r = racks.find((q) => (q.x - b.x) ** 2 + (q.z - b.z) ** 2 < 200); if (!r) racks.push({ x: b.x, y: b.y, z: b.z, n: 1 }); else { r.x += (b.x - r.x) / ++r.n; r.z += (b.z - r.z) / r.n; } }
    for (const r of racks) out.push({ id: `bike:${Math.round(r.x)},${Math.round(r.z)}`, kind: 'bike', at: { x: r.x, y: r.y + 1.6, z: r.z }, name: T('Bicycles', '自行车') }); for (const l of this.theirs) if (l) out.push(...l);
    const s = this.deps.props?.sights?.() ?? []; if (!out.some((m) => m.kind === 'shuttle')) for (const q of s) if (q.kind === 'shelter') out.push({ id: `stop:${q.id}`, kind: 'shuttle', at: { x: q.x, y: q.y + q.height + 0.4, z: q.z }, name: THINGS.shelter.name });
    for (const q of s) { const a = this.arts.get(q.id); if (a) out.push({ id: `art:${a.id}`, kind: 'art', at: { x: q.x, y: q.y + q.height + 0.4, z: q.z }, name: a.title }); }
    if (g) { const d = this.gate, x = d?.x ?? g.x, z = d?.z ?? g.z; out.push({ id: 'goal', kind: 'goal', at: { x, y: (d ? d.y : this.floor(x, z)) + 2.6, z }, name: g.name }); } return out;
  }
  gestures(): readonly Gesture[] { return GESTURES; }
  gesture(id: Gesture['id']): void {
    if (id === 'drone') { this.start(id); return; } if (id === 'games') return; /* a page of the interface */ const p = this.ctx.player.position, c = this.deps.player, h = this.interact.heading(); if (id === 'sit') { if (/grass|turf/.test(this.ctx.world.surfaceAt(p.x, p.z))) c?.sit?.('lawn'); return; } void c?.gesture?.(id, id === 'point' ? { x: p.x + Math.sin(h) * 30, y: p.y + 1.6, z: p.z - Math.cos(h) * 30 } : undefined); if (id === 'wave' || id === 'cheer') this.deps.crowd?.noticed?.(id, { x: p.x, y: p.y, z: p.z });
  }
  activity(): Activity { const l = this.deps.activities; if (l) for (let i = 0; i < l.length; i++) { const a = l[i].activity?.(); if (a) return a; } return null; }
  /** What is in the picture, for its caption. `frame` in pixels or as parts of the view. */
  photographed(frame?: { w: number; h: number }): { names: Text[] } | null {
    if (this.act?.view === 'blind') return null; // that would tell him where he is
    const f = frame && frame.w > 0 && frame.h > 0 ? { w: frame.w > 1.001 ? Math.min(1, frame.w / innerWidth) : frame.w, h: frame.h > 1.001 ? Math.min(1, frame.h / innerHeight) : frame.h } : { w: 1, h: 1 }, names = this.eye.look(f).slice(0, 3).map((q) => q.s.name); return names.length ? { names } : null;
  }
  /** One of the buttons that `activity().thumbs` names, held or let go. */
  start(id: string): void { const now = this.going(); this.speech.leave(); this.results.drop(); this.wants = ''; if (now && (now.activity?.()?.id ?? now.name) !== id) { now.quit?.(); if (this.going()) { this.wants = id; return; } /* a drone flies home first, a bicycle has to stop */ } else if (now?.storing?.()) { this.wants = id; return; } /* the same once more, while he is still putting it away */ for (const a of this.deps.activities ?? []) if (a.start?.(id)) return; }
  private going(): Pastime | undefined { return this.deps.activities?.find((a) => a.activity?.() || a.active); }
  /** What he has asked for while something else was still going on. */ private wants = '';
  games(): readonly Game[] { return (this.deps.activities ?? []).flatMap((a) => a.games ?? []); }
  paint(p: Pane, dt: number): boolean { const l = this.deps.activities; if (l) for (let i = 0; i < l.length; i++) if (l[i].paint?.(p, dt)) return true; return false; }
  pinmap(): PinMap | null { const l = this.deps.activities; if (l) for (let i = 0; i < l.length; i++) { const m = l[i].pinmap?.(); if (m) return m; } return null; }
  button(id: string, down: boolean): void { for (const a of this.deps.activities ?? []) if (a.activity?.()) { a.button?.(id, down); return; } }
  quit(): boolean { for (const a of this.deps.activities ?? []) if (a.quit?.()) return true; return false; }
  dispose(): void { this.speech.stop(); onFoot(null); for (const f of [...this.off, ...this.found]) f(); this.save.dispose(); }
}
const LOOK = T('Look closer', '凑近看看'), INSIDE = T('What’s inside?', '里面有什么？'), DOOR = T('Entrance', '入口');
/** A thing that has something to tell, and where to look meanwhile. */
const thing = (name: Text, x: number, y: number, z: number, role?: Text): Voice => { const at = { x, y, z }; return { name, ...(role ? { role } : {}), head: () => at }; };
function ringDistance(r: readonly (readonly [number, number])[], x: number, y: number): number {
  let c = false, d = 1e9; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const ax = r[j][0], ay = r[j][1], dx = r[i][0] - ax, dy = r[i][1] - ay, l = dx * dx + dy * dy, k = l ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / l)) : 0, e = Math.hypot(ax + dx * k - x, ay + dy * k - y); if (e < d) d = e; if (r[i][1] > y !== ay > y && x < ((ax - r[i][0]) * (y - r[i][1])) / (ay - r[i][1]) + r[i][0]) c = !c; } return c ? 0 : d;
}

/** Everything that answers when the visitor touches it. Never throws: with nothing but a context it is simply quiet. */
export async function createPlay(deps: PlayDeps): Promise<PlaySystem> { const p = new PlaySystem(deps); await p.init(); return p; }
